"""Custodian entry point for a pre-authorized, separately pinned external test."""

import argparse
import json
from pathlib import Path

import numpy as np
from window_freeze import digest, evaluate_external
from window_sweep import observe


def evaluate(frozen, lock, panel, pins, pin_lock):
    if digest(pins) != pin_lock:
        raise ValueError("The preregistered panel changed")
    result = evaluate_external(frozen, lock, panel, pins)
    # Descriptive secondary endpoints cannot alter the locked primary test.
    counts = dict(continuous=0, restored=0, empty=0, early=0, none=0)
    for game, clips in panel.items():
        for x in clips:
            state = observe(dict(g=game, key="", x=np.asarray(x, float), passed=False))["state"]
            counts[state] += 1
    den = counts["restored"] + counts["continuous"]
    result["replication"] = dict(
        states=counts,
        hidden_rate=counts["restored"] / den if den else None,
        retrieval={
            model: sum(g["scores"][model]["hits"] for g in result["games"].values())
            for model in ("history", "geometry")
        },
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("frozen", "panel", "pins"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--lock", required=True)
    p.add_argument("--pin-lock", required=True)
    args = p.parse_args()
    frozen = json.loads(args.frozen.read_text())
    pins = json.loads(args.pins.read_text())
    if digest(frozen) != args.lock or digest(pins) != args.pin_lock:
        p.error("Confirm the two recorded digests before reading the panel")
    result = evaluate(frozen, args.lock, json.loads(args.panel.read_text()), pins, args.pin_lock)
    print(json.dumps(result, allow_nan=False, indent=2))
