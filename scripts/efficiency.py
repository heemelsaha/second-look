"""Prepare a balanced offline reader study or score a completed panel."""

import argparse
import hashlib
import json
import os
import random
from itertools import combinations
from pathlib import Path

import numpy as np
from window_data import WORK, load
from window_review import PACK, agreement
from window_sweep import observe


def design(ids, readers, seed):
    """Balance both block order and which half receives assistance."""
    if readers < 4 or readers % 4 or len(ids) % 2 or len(set(ids)) != len(ids) or len(ids) < 2:
        raise ValueError("Need a multiple of four readers and an even number of unique cases")
    rng = random.Random(seed)
    ids = sorted(ids)
    rng.shuffle(ids)
    assignment = list(range(readers))
    rng.shuffle(assignment)
    plans = {}
    for i, arm in enumerate(assignment):
        order = []
        for block in range(2):
            side = block ^ (arm % 2)
            cases = ids[side::2]
            rng.shuffle(cases)
            assisted = bool(block ^ ((arm // 2) % 2))
            order.extend((k, assisted) for k in cases)
        plans[f"R{i + 1:03}"] = order
    return plans


def prepare(folder, readers, seed):
    os.umask(0o077)
    key = json.loads((PACK / "private-key.json").read_text())
    raw = (PACK / "review.html").read_text().split("const clips=")[1].split(", fields=")[0]
    clips = {c["id"]: c["x"] for c in json.loads(raw)}
    lookup = {}
    for r in load():
        a = observe(r)
        if a["state"] not in ("restored", "empty", "continuous"):
            continue
        x = r["x"][a["start"] : a["start"] + 16].copy()
        if x[:, :, 0].mean() > 0:
            x[:, :, 0] *= -1
        if x.tobytes() in lookup:
            raise ValueError("Ambiguous clip")
        lookup[x.tobytes()] = a["live"][:16].sum(1).tolist()
    plans = design([k for k, v in key.items() if v["sample"] == "random"], readers, seed)
    folder.mkdir(parents=True, exist_ok=False)
    template = Path(__file__).with_suffix(".html").read_text()
    for reader, plan in plans.items():
        trials = []
        for k, aid in plan:
            frames = clips[k]
            counts = lookup[np.asarray(frames, float).tobytes()] if aid else None
            trials.append(dict(id=k, x=frames, counts=counts))
        html = template.replace("/*TRIALS*/[]", json.dumps(trials)).replace(
            "/*READER*/''", json.dumps(reader)
        )
        (folder / f"{reader}.html").write_text(html)
    (folder / "design.json").write_text(json.dumps(dict(seed=seed, plans=plans)))


def score(plans, records, truth):
    if set(plans) != set(records) or len(plans) < 4:
        raise ValueError("Missing or extra participant")
    confidence = any("confidence" in a for answers in records.values() for a in answers)
    rows = {}
    for reader, plan in plans.items():
        responses = records[reader]
        if len(plan) != len(responses):
            raise ValueError("Incomplete block")
        for (k, aid), a in zip(plan, responses, strict=True):
            if (
                a["id"] != k
                or a["aid"] is not aid
                or k not in truth
                or truth[k] not in ("Y", "N", "?")
            ):
                raise ValueError("Schedule or reference mismatch")
            if any(a[f] not in ("Y", "N", "?") for f in ("initial", "final")):
                raise ValueError("Invalid response")
            if not 0 < a["initial_ms"] <= a["total_ms"] < float("inf"):
                raise ValueError("Invalid timer")
            if confidence and (
                type(a.get("confidence")) is not int or a["confidence"] not in range(1, 6)
            ):
                raise ValueError("Invalid confidence")
            rows[reader, k] = a
    result = {}
    for aid, label in [(False, "plain"), (True, "assisted")]:
        by_reader = {}
        for reader in plans:
            group = [a for (r, k), a in rows.items() if r == reader and a["aid"] == aid]
            known = [a for a in group if truth[a["id"]] != "?"]
            if not known:
                raise ValueError("No adjudicated trials")
            positive = [a for a in known if truth[a["id"]] == "Y"]
            by_reader[reader] = dict(
                seconds=float(np.median([a["total_ms"] / 1000 for a in group])),
                accuracy=sum(a["final"] == truth[a["id"]] for a in known) / len(known),
                initial_accuracy=sum(a["initial"] == truth[a["id"]] for a in known) / len(known),
                changed=sum(a["initial"] != a["final"] for a in group) / len(group),
                uncertain=sum(a["final"] == "?" for a in group) / len(group),
                missed=sum(a["final"] != "Y" for a in positive),
                positives=len(positive),
                adjudicated=len(known),
                n=len(group),
            )
            if confidence:
                by_reader[reader]["confidence"] = float(np.mean([a["confidence"] for a in group]))
        pairs = []
        for k in {k for _, k in rows}:
            votes = [
                a["final"] == "Y"
                for (_, j), a in rows.items()
                if j == k and a["aid"] == aid and a["final"] != "?"
            ]
            pairs.extend(combinations(votes, 2))
        result[label] = dict(
            readers=by_reader,
            pair_count=len(pairs),
            pair_agreement=agreement(pairs).get("agreement"),
        )
    changes = {}
    for metric in ["seconds", "accuracy", "initial_accuracy", "changed", "uncertain"] + (
        ["confidence"] if confidence else []
    ):
        delta = np.array(
            [
                result["assisted"]["readers"][r][metric] - result["plain"]["readers"][r][metric]
                for r in sorted(plans)
            ]
        )
        draws = np.random.default_rng(20419).choice(delta, (10000, len(delta))).mean(1)
        changes[metric] = dict(
            mean=float(delta.mean()), interval=np.quantile(draws, [0.025, 0.975]).tolist()
        )
    return dict(arms=result, assisted_minus_plain=changes)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--readers", type=int, default=4)
    p.add_argument("--seed", type=int, default=20419)
    p.add_argument("--adjudication", type=Path)
    p.add_argument("--folder", type=Path, default=WORK / "efficiency")
    args = p.parse_args()
    if not args.adjudication:
        prepare(args.folder, args.readers, args.seed)
    else:
        design_file = json.loads((args.folder / "design.json").read_text())
        plans = design_file["plans"]
        truth = {k: a["gap"] for k, a in json.loads(args.adjudication.read_text()).items()}
        files = {r: (args.folder / f"{r}.json").read_bytes() for r in plans}
        data = {r: json.loads(raw) for r, raw in files.items()}
        if any(d["reader"] != r for r, d in data.items()):
            raise ValueError("Wrong participant")
        output = score(plans, {r: d["responses"] for r, d in data.items()}, truth)
        output["hashes"] = {r: hashlib.sha256(raw).hexdigest() for r, raw in files.items()}
        output["reference"] = hashlib.sha256(args.adjudication.read_bytes()).hexdigest()
        print(json.dumps(output, allow_nan=False, indent=2))
