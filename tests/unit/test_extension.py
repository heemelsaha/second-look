import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["01_windows", "02_import", "03_uncertainty", "04_scenarios"])
def test_tutorial(name):
    nb = json.loads((ROOT / f"examples/{name}.ipynb").read_text())
    cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert cells and not any(c["outputs"] for c in cells)
    program = "\n\n".join("".join(c["source"]) for c in cells)
    subprocess.run([sys.executable, "-c", program], cwd=ROOT, check=True, timeout=60)


def test_explorer(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from window_explorer import render

    assert render() == (ROOT / "docs/sensitivity.html").read_text()
    assert "sensitivity.html" in (ROOT / "docs/index.html").read_text()


def test_efficiency(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from efficiency import design, score

    ids = list("abcdefgh")
    plans = design(ids, 4, 12)
    assert sorted(a[0][1] for a in plans.values()) == [False, False, True, True]
    for k in ids:
        assert sum(assist for plan in plans.values() for j, assist in plan if j == k) == 2
    assert all(sorted(k for k, _ in plan) == ids for plan in plans.values())
    refs = {k: "Y" if i % 2 else "N" for i, k in enumerate(ids)}
    answers = {
        r: [
            dict(
                id=k,
                aid=a,
                initial="N",
                final=refs[k],
                initial_ms=1500,
                total_ms=3000 if a else 4000,
            )
            for k, a in plan
        ]
        for r, plan in plans.items()
    }
    result = score(plans, answers, refs)
    assert result["assisted_minus_plain"]["seconds"]["mean"] == -1
    assert result["arms"]["plain"]["pair_agreement"] == 1
    answers["R001"].pop()
    with pytest.raises(ValueError):
        score(plans, answers, refs)
    with pytest.raises(ValueError):
        design(ids, 3, 0)


def test_custodian_lock(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from external_check import evaluate

    with pytest.raises(ValueError, match="preregistered"):
        evaluate({}, "no", {}, {}, "unregistered")
