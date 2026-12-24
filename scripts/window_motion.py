"""Phase 3. Acceleration-limited interception scenarios on observed pass attempts."""

import numpy as np
from pass_study import attempts, fit, read, standardize
from window_data import GAMES, data_root, save
from window_sweep import metrics

from rotate.screens.unthrown import estimate


from second_look.opportunity import arrival, bounded, motion

__all__ = ["arrival", "bounded", "motion"]


def main():
    root = data_root()
    data = []
    exclusions = {}
    for game in GAMES:
        events, frames, canon, _ = read(root, game)
        rows, exclusions[game] = attempts(events, frames, canon)
        data.extend((x, y, game) for x, y in rows)
    x, y, g = map(np.asarray, zip(*data, strict=True))
    z = estimate(x)["score"][:, 0].mean(1)
    inputs = {"mean": np.empty((len(y), 0)), "original": z[:, None]}
    outside = {}
    for name, kwargs in dict(
        motion={},
        static_target=dict(lead=False),
        instant=dict(reaction=0),
        slow=dict(reaction=0.28),
        lower_accel=dict(accel=12),
        higher_accel=dict(accel=24),
    ).items():
        result = motion(x, **kwargs)
        valid = result["valid"]
        outside[name] = int((~valid).sum())
        margin = np.where(valid, result["seconds"].clip(-1, 1), -1)
        inputs[name] = np.column_stack([margin.mean(1), valid.mean(1)])
    inputs["combined"] = np.column_stack([z, inputs["motion"]])
    scores = {}
    for name, features in inputs.items():
        p = np.zeros(len(g))
        for game in GAMES:
            train = g != game
            a = standardize(features, train)
            b = fit(a[train], y[train], 10)
            p[~train] = (b[0] + a[~train] @ b[1:]).clip(0, 1)
        scores[name] = metrics(y, p, g)
        print(name, scores[name]["brier"])
    save(
        "motion",
        dict(
            scores=scores,
            invalid_targets=outside,
            n=len(g),
            failures=int((1 - y).sum()),
            excluded=exclusions,
        ),
    )


if __name__ == "__main__":
    main()
