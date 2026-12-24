"""Synthetic fixtures only. No development game or reviewer record required."""

from importlib import import_module
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture(autouse=True)
def path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts"))


def clip(seed=1):
    x = np.array(
        [[2, 0], [10, 0], [20, 0], [30, 0], [40, 0], [1, 15], [2, 15], [3, 15], [4, 15], [5, 15]]
    )
    return x + np.random.default_rng(seed).normal(0, 0.01, (25, 10, 2))


def test_signal_parity_and_memory():
    s = import_module("window_sweep")
    from rotate.screens.unthrown import estimate, mask

    x = clip()
    x[9:15, 5:9] = x[9:15, 1:5]
    ok, m = s.signals(x)
    e = estimate(x)
    np.testing.assert_array_equal(ok, mask(e))
    np.testing.assert_allclose(
        m,
        np.minimum.reduce([e["gap"] - 6, e["margin"] / 0.2, (e["score"] - 0.5) / 0.1]).clip(-3, 3),
    )
    flags = np.array([1, 1, 1, 0, 0, 0, 1], bool)[:, None].repeat(4, axis=1)
    assert s.confirmed(flags, 3)[:, 0].tolist() == [False, False, True, True, True, False, False]
    assert np.array_equal(s.confirmed(flags, 1), flags)


def test_prefix_ignores_future():
    s = import_module("window_sweep")
    x = clip()
    a = s.observe(dict(x=x, key="a", passed=True, g="1"))
    x[13:, 5:9] = x[13:, 1:5]
    b = s.observe(dict(x=x, key="a", passed=False, g="1"))
    assert a["features"] == b["features"] and not a["y"] and b["y"]


def test_scenarios():
    s = import_module("window_draws")
    x = clip()
    e = np.ones((len(x), 10))
    d = s.simulate(x, e, 3, 10)
    np.testing.assert_array_equal(d["any"], s.simulate(x, e, 3, 10)["any"])
    assert (d["receiver"].max(1) <= d["any"]).all()
    np.testing.assert_allclose(d["any"] + d["none"], 1)
    e[-1, 0] = np.nan
    assert s.simulate(x, e, 3, 10) is None


def test_arrival_and_catch():
    m = import_module("window_motion")
    d = np.array([12.0, 0.0])
    v = np.array([6.0, 0.0])
    assert m.arrival(d, v) < m.arrival(d, -v)
    assert m.arrival(d * 0.1, v) == 0
    assert m.arrival(d * 0.2, v) == pytest.approx(0.15)
    with pytest.raises(ValueError):
        m.motion(clip(), speed=0)
    x = clip()
    x[-1, 1, 0] += 1
    a = m.motion(x)
    assert a["catch"][0, 0] > x[-1, 1, 0]
    np.testing.assert_allclose(np.linalg.norm(a["catch"] - x[-1, 0], axis=1), 53 * a["flight"])


def test_state_paths():
    s = import_module("window_states")
    matrix = s.transitions([[0] * 6 + [2, 3, 2, 4], [1] * 6 + [5]])
    np.testing.assert_allclose(matrix.sum(2), 1)
    f = s.forecast(matrix, 0)
    assert 0 < f["recover"] <= f["gap"] <= 1
    assert 0 <= f["gap_200ms"] <= f["gap"]
    assert f["end"].sum() == pytest.approx(1)
    assert s.forecast(matrix, 4)["gap"] == 0


def test_review_guardrails():
    r = import_module("window_review")
    with pytest.raises(ValueError):
        r.validate({"p": {}}, {"p": dict.fromkeys(r.FIELDS, "")})
    assert r.agreement([]) == {"n": 0}
    assert r.agreement([(True, True), (False, False)])["kappa"] == 1
    with pytest.raises(ValueError):
        r.validate({"p": {}}, {"p": dict(dict.fromkeys(r.FIELDS, "N"), first="3")})


def test_external_guardrails():
    f = import_module("window_freeze")
    frozen = f.freeze([dict(x=clip(), key="a", g="dev", passed=False)])
    lock = f.digest(frozen)
    panel = {str(i + 100): [clip(i * 100 + j + 10).tolist() for j in range(10)] for i in range(7)}
    pins = {g: f.digest(rows) for g, rows in panel.items()}
    assert not f.evaluate_external(frozen, lock, panel, pins)["meets_rule"]
    from external_check import evaluate
    result = evaluate(frozen, lock, panel, pins, f.digest(pins))
    assert sum(result["replication"]["states"].values()) == 70
    assert not result["meets_rule"]
    with pytest.raises(ValueError):
        f.evaluate_external(frozen, "changed", panel, pins)
    panel["100"][0] = clip().tolist()
    with pytest.raises(ValueError):
        f.evaluate_external(frozen, lock, panel, pins)
    pins["100"] = f.digest(panel["100"])
    with pytest.raises(ValueError):
        f.evaluate_external(frozen, lock, panel, pins)
    panel[f.GAMES[0]] = panel.pop("100")
    with pytest.raises(ValueError):
        f.evaluate_external(frozen, lock, panel, {k: f.digest(v) for k, v in panel.items()})


def test_value_prior_is_fold_safe():
    v = import_module("window_value")
    g = np.array(list("aabbcc"))
    q = np.array([1, 1, 1, 0, 1, 0])

    def prior(y):
        return v.shooter_prior(g, np.array(["player"] * 6), np.ones(6), y, "a")

    p = prior(q)
    q[:2] = 0
    np.testing.assert_allclose(p, prior(q))
    assert v.options(clip(), 7.0).shape == (4, 10)


def test_transition_tilt_is_normalized_and_blind_to_test_sequence():
    s = import_module("window_states")
    train = [dict(features=[i, i % 2], seq=[0] * 6 + [2 if i % 2 else 1, 4]) for i in range(8)]
    base = s.transitions([r["seq"] for r in train])
    a = s.conditioned(train, [dict(features=[2, 1])], base)
    b = s.conditioned(train, [dict(features=[2, 1], seq=[0, 4])], base)
    np.testing.assert_allclose(a, b)
    np.testing.assert_allclose(a.sum(-1), 1)
    assert np.all(a[0][base == 0] == 0)


def test_scenario_joint_uncertainty():
    s = import_module("window_draws")
    x = clip()
    x[:, 5:9] = x[:, 1:5]
    d = s.simulate(x, np.zeros((len(x), 10)), 12, 10)
    assert d["none"][-1] == 1


def test_rank_metrics_handle_ties():
    s = import_module("window_sweep")
    y = np.array([1.0, 0.0] * 7)
    scores = s.metrics(y, np.full(14, 0.5), np.repeat(s.GAMES, 2))
    assert scores["average_precision"] == 0.5
    assert scores["intercept_slope"] is None
    assert scores["precision"][10] == 0.5


def test_review_uncertainty_and_separate_challenge():
    r = import_module("window_review")
    key = {
        i: dict(sample=g, first=None, pred=dict.fromkeys(r.FIELDS, False), frequency=[0.0] * 4)
        for i, g in enumerate(("random", "challenge"))
    }
    a = {i: dict.fromkeys(r.FIELDS, "N") for i in key}
    b = {0: dict(a[0], gap="?"), 1: dict(a[1], gap="Y")}
    out = r.report(key, a, b, a)
    assert out["random"]["gap"]["uncertain"] == 1
    assert out["random"]["gap"]["reviewers"]["n"] == 0
    assert out["challenge"]["gap"]["reviewers"]["agreement"] == 0
    assert out["random"]["brier"] == 0
    assert out["random"]["calibrated_n"] == 4


def test_published_aggregates():
    results = import_module("window_results")
    import json

    report = json.loads(results.REPORT.read_text())
    results.check_public(report)
    report["sweep"]["reference"]["counts"]["empty"] += 1
    with pytest.raises(ValueError):
        results.check_public(report)
