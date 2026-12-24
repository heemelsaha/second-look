"""Exploratory timing associations and movement contrasts on the seven pinned games."""

import argparse
import json
from math import comb
import numpy as np
from window_data import GAMES, ROOT, load
from window_sweep import observe
from rotate.screens.unthrown import estimate, mask
from second_look.opportunity import scenarios

DEST = ROOT / "artifacts/validation/decision.json"
GROUPS = ["handler", "receivers", "ball_nearest", "far_side", "other_defence"]


def features(x):
    e = estimate(x[-6:])
    now = x[-1]
    dist = np.linalg.norm(abs(now[:5]) - [40.75, 0], axis=1)
    return np.r_[
        dist[0],
        abs(now[0, 1]),
        np.linalg.norm(now[5:] - now[0], axis=1).min(),
        np.sort(dist[1:]),
        np.sort(e["gap"][0]),
        np.sort(e["score"][0]),
        np.sort(e["margin"][0]),
        len(x) / 25,
    ]


def predict(x, y, test, penalty=20):
    mean = x.mean(0)
    sd = np.maximum(x.std(0), 1e-6)
    z = (x - mean) / sd
    b = np.linalg.solve(z.T @ z + penalty * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return y.mean() + (test - mean) / sd @ b


def intervals(delta):
    a = np.asarray(delta)
    draws = np.random.default_rng(4123).choice(a, (10000, len(a))).mean(1)
    return dict(
        mean=float(a.mean()),
        interval=np.quantile(draws, [0.025, 0.975]).tolist(),
        positive=int((a > 0).sum()),
    )


def timing(rows, h, games=GAMES):
    # Pass starts on first unobserved frame. Hold requires observing through h.
    usable = [(r, s) for r, s in rows if r["passed"] or len(r["x"]) - s > h]
    a = np.array([len(r["x"]) - s <= h for r, s in usable])
    x = np.stack([features(r["x"][: s + 1]) for r, s in usable])
    y = np.array([r["points"] for r, s in usable])
    g = np.array([r["g"] for r, s in usable])
    folds = []
    for game in games:
        te = g == game
        tr = ~te
        if min(a[tr].sum(), (~a[tr]).sum()) < 5:
            raise ValueError("Insufficient arm support")
        # Logistic ridge fitted only on training games.
        z = (x - x[tr].mean(0)) / np.maximum(x[tr].std(0), 1e-6)
        z = np.column_stack((np.ones(len(z)), z))
        b = np.zeros(z.shape[1])
        reg = np.diag([0] + [10] * x.shape[1])
        for _ in range(20):
            p = 1 / (1 + np.exp(np.clip(-z @ b, -40, 40)))
            w = p[tr] * (1 - p[tr])
            step = np.linalg.solve((z[tr].T * w) @ z[tr] + reg, z[tr].T @ (a[tr] - p[tr]) - reg @ b)
            b += step
            if np.linalg.norm(step) < 1e-9:
                break
        p = 1 / (1 + np.exp(np.clip(-z[te] @ b, -40, 40)))
        overlap = p * (1 - p)
        m = []
        for arm in [False, True]:
            use = tr & (a == arm)
            m.append(predict(x[use], y[use], x[te]).clip(0, 4))
        pred = np.where(a[te], m[1], m[0])
        folds.append(
            dict(
                n=int(te.sum()),
                pass_n=int(a[te].sum()),
                low=int((p < 0.05).sum()),
                hold=float(np.average(m[0], weights=overlap)),
                early=float(np.average(m[1], weights=overlap)),
                difference=float(np.average(m[1] - m[0], weights=overlap)),
                mse=float(np.mean((pred - y[te]) ** 2)),
                baseline=float(np.mean((y[tr].mean() - y[te]) ** 2)),
            )
        )
    # Refit both stages after deleting each game to expose training-set sensitivity.
    deletion = (
        [
            timing([(r, s) for r, s in rows if r["g"] != omit], h, [g for g in games if g != omit])[
                "contrast"
            ]["mean"]
            for omit in games
        ]
        if len(games) == 7
        else []
    )
    return dict(
        delete_game=deletion,
        frames=h,
        excluded=len(rows) - len(a),
        n=len(a),
        passes=int(a.sum()),
        raw_pass=float(y[a].mean()),
        raw_hold=float(y[~a].mean()),
        games=folds,
        contrast=intervals([f["difference"] for f in folds]),
        mse_change=intervals([f["mse"] - f["baseline"] for f in folds]),
    )


def explain(x, start, end):
    """Replay actual displacement for every coalition since first opening."""
    ref = x[start]
    nearest = np.linalg.norm(ref[5:] - ref[0], axis=1).argmin() + 5
    groups = np.array([0, 1, 1, 1, 1] + [3 if p[1] * ref[0, 1] < 0 else 4 for p in ref[5:]])
    groups[nearest] = 2
    keys = np.arange(32)
    moving = (keys[:, None] >> groups) & 1
    sims = np.broadcast_to(x[: end + 1], (32, end + 1, 10, 2)).copy()
    sims[:, start + 1 :] = np.where(moving[:, None, :, None], sims[:, start + 1 :], ref)
    ok = mask(estimate(sims))
    live = np.zeros((32, 4), bool)
    loss = np.zeros(32, bool)
    for t in range(2, ok.shape[1]):
        run = ok[:, t - 2 : t + 1]
        live = (live | run.all(1)) & run.any(1)
        if t + 5 > start:
            loss |= ~live.any(1)
    if not loss[-1]:
        raise ValueError("Reference gap missing")
    v = loss.astype(float)
    effects = []
    for j in range(5):
        bit = 1 << j
        effects.append(
            sum(
                (v[k + bit] - v[k]) / (5 * comb(4, k.bit_count())) for k in range(32) if not k & bit
            )
        )
    return np.r_[v[0], effects]


def receiver(x):
    e = estimate(x[-6:])
    d = np.linalg.norm(abs(x[-1, 1:5]) - [40.75, 0], axis=1)
    return np.column_stack([d, e["score"][0], e["gap"][0], e["margin"][0], e["flight"][0]])


def options(rows):
    # Fit only on known completed destinations. Score every eligible candidate before observing choice.
    games = np.array([r["g"] for r, s in rows])
    x = np.stack([receiver(r["x"][: s + 1]) for r, s in rows])
    dest = np.array(
        [
            "SABC".find(r["target"] or "-") if r["passed"] and len(r["x"]) - s <= 15 else -1
            for r, s in rows
        ]
    )
    y = np.array([r["points"] for r, s in rows])
    errors = []
    for g in GAMES:
        tr = (games != g) & (dest >= 0)
        te = (games == g) & (dest >= 0)
        if not te.any():
            raise ValueError("No observed destinations")
        scores = predict(x[tr, dest[tr]], y[tr], x[te]).clip(0, 4)
        observed = scores[np.arange(len(scores)), dest[te]]
        errors.append(float(np.mean((observed - y[te]) ** 2 - (y[tr].mean() - y[te]) ** 2)))
    return dict(completed=int((dest >= 0).sum()), mse_change=intervals(errors))


def trajectory(rows):
    """Refit at each time among chances still under observation. Predict factual points."""
    curve = []
    for t in range(16):
        risk = [(r, s) for r, s in rows if len(r["x"]) > s + t]
        x = np.stack([features(r["x"][: s + t + 1]) for r, s in risk])
        y = np.array([r["points"] for r, s in risk])
        g = np.array([r["g"] for r, s in risk])
        values = np.zeros(len(y))
        delta = []
        for game in GAMES:
            te = g == game
            values[te] = predict(x[~te], y[~te], x[te]).clip(0, 4)
            delta.append(float(np.mean((values[te] - y[te]) ** 2 - (y[~te].mean() - y[te]) ** 2)))
        curve.append(
            dict(
                frame=t,
                n=len(y),
                observed=float(y.mean()),
                predicted=float(values.mean()),
                mse_change=intervals(delta),
            )
        )
    return curve


def run():
    rows = []
    effects = []
    reasons = []
    chance = []
    forecasts = []
    for r in load():
        o = observe(r)
        if o["state"] == "none":
            continue
        s = o["start"]
        rows.append((r, s))
        x = r["x"]
        if (
            s < len(r["err"])
            and np.isfinite(r["err"][s - 5 : s + 1]).all()
            and (r["err"][s - 5 : s + 1] >= 0).all()
        ):
            result = scenarios(
                x[s - 5 : s + 1], r["err"][s - 5 : s + 1], seed=int(r["key"][:12], 16)
            )
            chance.append(result["any"])
        if "y" in o and s + 5 < len(r["err"]):
            err = r["err"][s : s + 6]
            if np.isfinite(err).all() and (err >= 0).all():
                q = scenarios(x[s : s + 6], err, seed=int(r["key"][:12], 16))
                forecasts.append(
                    (r["g"], o["y"], [*o["features"], q["any"], max(q["usable"]), max(q["lane"])])
                )
        if len(o["live"]) < 16:
            continue
        loss = np.flatnonzero(~o["live"][:16].any(1))
        if len(loss):
            t = int(loss[0])
            effects.append(explain(x, s, s + t))
            e = estimate(x[: s + t + 1])
            last = o["live"][t - 1]
            reasons.append(
                [
                    bool((last & (e[k][-1] <= limit)).any())
                    for k, limit in [("gap", 6), ("score", 0.5), ("margin", 1e-10)]
                ]
            )
    result = []
    ids, y, z = map(np.asarray, zip(*forecasts, strict=True))
    for game in GAMES:
        te = ids == game
        err = []
        for width in (7, 10):
            p = predict(z[~te, :width], y[~te], z[te, :width], penalty=10).clip(0, 1)
            err.append(float(np.mean((p - y[te]) ** 2)))
        result.append(err)
    result = np.array(result)
    return dict(
        forecast=dict(
            n=len(y),
            history=float(result[:, 0].mean()),
            augmented=float(result[:, 1].mean()),
            change=intervals(result[:, 1] - result[:, 0]),
        ),
        openings=len(rows),
        curve=trajectory(rows),
        timing=[timing(rows, h) for h in (5, 10, 15)],
        options=options(rows),
        movement=dict(
            n=len(effects),
            credits=dict(
                zip(["stationary"] + GROUPS, np.mean(effects, axis=0).tolist(), strict=True)
            ),
            overlap=dict(
                zip(["spacing", "lane", "release"], np.sum(reasons, axis=0).tolist(), strict=True)
            ),
        ),
        scenarios=dict(
            supported=len(chance),
            mean=float(np.mean(chance)),
            below_half=sum(v < 0.5 for v in chance),
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rebuild", action="store_true")
    if p.parse_args().rebuild:
        DEST.write_text(json.dumps(run(), allow_nan=False, indent=2) + "\n")
    d = json.loads(DEST.read_text())
    assert d["openings"] == 664 and abs(sum(d["movement"]["credits"].values()) - 1) < 1e-8
    for a in d["timing"]:
        assert a["n"] + a["excluded"] == 664 and sum(g["pass_n"] for g in a["games"]) == a["passes"]
    print("Decision analysis checked")
