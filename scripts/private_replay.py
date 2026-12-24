"""Render one local, fully supported restored case with held-game predictions."""

import json
import numpy as np
from window_data import WORK, load
from window_sweep import observe
from second_look.opportunity import scenarios
from decision_study import features, predict
from pathlib import Path


def build():
    rows = [(r, observe(r)) for r in load()]
    rows = [(r, o) for r, o in rows if o["state"] != "none"]
    for r, o in rows:
        s = o["start"]
        err = r["err"][s - 5 : s + 16]
        if (
            o["state"] == "restored"
            and err.shape == (21, 10)
            and np.isfinite(err).all()
            and (err >= 0).all()
        ):
            break
    else:
        raise ValueError("No supported case")
    frames = []
    curve = []
    x = r["x"].copy()
    if x[:, :, 0].mean() > 0:
        x[:, :, 0] *= -1
    for t in range(16):
        i = s + t
        m = scenarios(x[i - 5 : i + 1], err[t : t + 6], seed=20419)
        frames.append(
            dict(
                x=x[i].tolist(),
                live=o["live"][t].tolist(),
                p=m["usable"].tolist(),
                lane=m["lane"].tolist(),
            )
        )
        tr = [
            (e, a["start"] + t)
            for e, a in rows
            if e["g"] != r["g"] and len(e["x"]) > a["start"] + t
        ]
        train = np.stack([features(e["x"][: j + 1]) for e, j in tr])
        y = np.array([e["points"] for e, j in tr])
        pred = predict(train, y, features(x[: i + 1])).clip(0, 4)
        curve.append(dict(observed=float(y.mean()), predicted=float(pred), n=len(tr)))
    page = Path(__file__).with_name("replay_lab.html").read_text()
    page = (
        page.split('<section><div class="line">')[0]
        + "<script>"
        + page.split("<script>")[1].split("const buttons=")[0]
        + "go(0)</script></html>"
    )
    page = page.replace(
        "/*CASES*/[]", json.dumps([dict(name="Private replay", frames=frames)])
    ).replace("/*CURVE*/[]", json.dumps(curve))
    return (
        page.replace(" · illustration", " · observed")
        .replace("Illustrative ten-player", "Observed ten-player")
        .replace("Illustrative sequences", "Private development clip")
        .replace("Assumed 0.25 ft position error", "Provider position error")
        .replace("One second", "0.60 seconds")
        .replace("one second", "0.60 seconds")
        .replace('max="25"', 'max="15"')
        .replace("Math.min(n,25)", "Math.min(n,15)")
        .replace("t===25", "t===15")
        .replace(
            "How does scoring change as the handler waits?",
            f"Chance outcome · {r['points']} points",
        )
        .replace(
            "Seven-game averages at the selected replay time. Vertical scale runs from 0.80 to 1.00 points. Each later group excludes plays that already ended or passed. The averages describe different groups.",
            "Orange shows a forecast for this play using six other games. Green shows the mean of those training plays. The simpler mean performed better overall. The outcome is revealed for retrospective review only.",
        )
        .replace("Observed (green)", "Training mean (green)")
        .replace("100-500*(d[k]-.8)", "100-23*d[k]")
        .replace("Average predicted and observed points", "Prediction and training mean")
        .replace("<nav>SECOND LOOK / REPLAY LAB", "<nav>PRIVATE / DO NOT DISTRIBUTE")
        .replace('href="index.html"', 'href="../../../docs/index.html"')
        .replace(">Study overview", ">Study overview")
    )


if __name__ == "__main__":
    page = build()
    with (WORK / "observed.html").open("x") as f:
        f.write(page)
