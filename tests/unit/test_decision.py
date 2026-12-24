"""Public fixtures only."""

import json
from pathlib import Path
import numpy as np
import pytest
from rotate.screens.unthrown import positions
from second_look.opportunity import scenarios

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def path(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def example():
    return positions(json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())[0]["frames"])


def test_motion():
    x = example()[:19]
    err = np.full(x.shape[:2], 0.25)
    a = scenarios(x, err)
    b = scenarios(x[-6:], err[-6:])
    assert (a["usable"] <= a["lane"]).all() and 0 < max(a["usable"]) <= a["any"] <= 1
    np.testing.assert_array_equal(a["usable"], b["usable"])
    for bad in [-err, err * np.nan, err[:-1]]:
        with pytest.raises(ValueError):
            scenarios(x, bad)
    with pytest.raises(ValueError):
        scenarios(x, err, draws=7)


def test_decomposition():
    from decision_study import explain, features, receiver

    x = example()
    assert sum(explain(x, 7, 15)) == pytest.approx(1)
    with pytest.raises(ValueError):
        explain(x, 7, 9)
    for fn in (features, receiver):
        np.testing.assert_allclose(fn(x), fn(-x))


def test_frame_votes():
    from frame_panel import score

    key = {"a": dict(sample="random", live=[1] * 8 + [0] * 3 + [1] * 5)}
    vote = {"a": "1111111110001111"}
    a = score(key, [vote, vote, {"a": "?" * 16}])["random"]
    assert a["timing"]["closure"]["mae_ms"] == 40 and a["gap"]["recall"] == 1
    b = score(key, [vote, {"a": "?" * 16}, {"a": "?" * 16}])["random"]
    assert b["unresolved_frames"] == 16 and b["gap"]["n"] == 0
    with pytest.raises(ValueError):
        score(key, [vote, vote])
    with pytest.raises(ValueError):
        score(key, [vote, vote, {"a": "1"}])


def test_saved():
    from decision_study import DEST
    import replay_lab

    d = json.loads(DEST.read_text())
    assert [a["passes"] for a in d["timing"]] == [18, 46, 92]
    assert d["movement"]["n"] == 98 and d["forecast"]["n"] == 520
    for a in d["timing"]:
        assert len(a["games"]) == len(a["delete_game"]) == 7
        assert sum(f["n"] for f in a["games"]) == a["n"]
        assert a["contrast"]["mean"] == pytest.approx(
            np.mean([f["early"] - f["hold"] for f in a["games"]])
        )
    assert replay_lab.build() == (ROOT / "docs/replay.html").read_text()


def test_confidence():
    from efficiency import score, design

    ids = list("abcd")
    plans = design(ids, 4, 123)
    answers = {
        r: [
            dict(
                id=k, aid=a, initial="Y", final="Y", initial_ms=1, total_ms=2, confidence=3 + int(a)
            )
            for k, a in plan
        ]
        for r, plan in plans.items()
    }
    truth = dict.fromkeys(ids, "Y")
    assert score(plans, answers, truth)["assisted_minus_plain"]["confidence"]["mean"] == 1
    answers["R001"][0]["confidence"] = 0
    with pytest.raises(ValueError):
        score(plans, answers, truth)
