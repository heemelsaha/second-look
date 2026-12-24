"""Build an offline replay from the public synthetic fixture and aggregate tables only."""

import json
from pathlib import Path
import numpy as np
from rotate.screens.unthrown import positions
from second_look.opportunity import scenarios
from window_sweep import observe

ROOT = Path(__file__).resolve().parents[1]


def build():
    clips = []
    for c in json.loads((ROOT / "docs/study_b/pass-demo.json").read_text()):
        x = positions(c["frames"])
        o = observe(dict(x=x, g="fixture", key=c["id"], passed=False))
        start = o["start"]
        frames = []
        for i in range(start, start + 26):
            m = scenarios(x[i - 5 : i + 1], np.full((6, 10), 0.25), seed=20419)
            frames.append(
                dict(
                    x=x[i].tolist(),
                    live=o["live"][i - start].tolist(),
                    p=m["usable"].tolist(),
                    lane=m["lane"].tolist(),
                )
            )
        clips.append(dict(name=c["id"], frames=frames))
    report = json.loads((ROOT / "artifacts/validation/decision.json").read_text())
    timing = report["timing"]
    return (
        Path(__file__)
        .with_suffix(".html")
        .read_text()
        .replace("/*CASES*/[]", json.dumps(clips))
        .replace("/*RESULTS*/[]", json.dumps(timing))
        .replace("/*CURVE*/[]", json.dumps(report["curve"]))
    )


if __name__ == "__main__":
    (ROOT / "docs/replay.html").write_text(build())
