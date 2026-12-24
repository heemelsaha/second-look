"""Independent three-to-five reader panel. Clips and all responses stay private."""

import argparse
import json
import hashlib
from pathlib import Path
from itertools import combinations
import numpy as np
from window_review import PACK, agreement
from window_data import WORK, load
from window_sweep import observe


def build(folder):
    raw = (PACK / "review.html").read_text().split("const clips=")[1].split(", fields=")[0]
    clips = json.loads(raw)
    lookup = {}
    for r in load():
        o = observe(r)
        if o["state"] not in ("continuous", "restored", "empty"):
            continue
        x = r["x"][o["start"] : o["start"] + 16].copy()
        if x[:, :, 0].mean() > 0:
            x[:, :, 0] *= -1
        if x.tobytes() in lookup:
            raise ValueError("Ambiguous sample")
        lookup[x.tobytes()] = o["live"][:16].any(1).astype(int).tolist()
    old = json.loads((PACK / "private-key.json").read_text())
    key = {
        c["id"]: dict(sample=old[c["id"]]["sample"], live=lookup[np.array(c["x"], float).tobytes()])
        for c in clips
    }
    folder.mkdir(mode=0o700, exist_ok=False)
    (folder / "key.json").write_text(json.dumps(key))
    (folder / "blind.html").write_text(
        Path(__file__).with_suffix(".html").read_text().replace("/*DATA*/[]", raw)
    )


def transitions(v, event):
    return [i for i in range(1, len(v)) if v[i - 1] == 1 - event and v[i] == event]


def score(key, readers):
    if not 3 <= len(readers) <= 5:
        raise ValueError("Three to five independent reviewers required")
    for a in readers:
        if set(a) != set(key) or any(
            not isinstance(v, str) or len(v) != 16 or set(v) - set("01?") for v in a.values()
        ):
            raise ValueError("Expected 16 votes per case")
    out = {}
    for group in ("random", "challenge"):
        pairs = []
        frames = []
        clips = []
        timing = {}
        unknown = 0
        for k, record in key.items():
            if record["sample"] != group:
                continue
            consensus = []
            for i, pred in enumerate(record["live"]):
                votes = [a[k][i] for a in readers if a[k][i] != "?"]
                pairs.extend((a == "1", b == "1") for a, b in combinations(votes, 2))
                majority = next((v for v in (0, 1) if votes.count(str(v)) > len(readers) / 2), None)
                consensus.append(majority)
                if majority is None:
                    unknown += 1
                else:
                    frames.append((pred == 0, majority == 0))
            if 0 in consensus or None not in consensus:
                clips.append((0 in record["live"], 0 in consensus))
            if None in consensus:
                continue
            for event, name in enumerate(("closure", "reopening")):
                ref = transitions(consensus, event)
                sim = transitions(record["live"], event)
                stat = timing.setdefault(name, dict(reference=0, model=0, errors=[]))
                stat["reference"] += bool(ref)
                stat["model"] += bool(sim)
                if ref and sim:
                    stat["errors"].append(abs(ref[0] - sim[0]) * 40)
        for v in timing.values():
            errors = v.pop("errors")
            v.update(matched=len(errors), mae_ms=float(np.mean(errors)) if errors else None)
        out[group] = dict(
            pairwise=agreement(pairs),
            empty_frame=agreement(frames),
            gap=agreement(clips),
            unresolved_frames=unknown,
            timing=timing,
        )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=WORK / "panel")
    p.add_argument("--independent", nargs="+", type=Path)
    args = p.parse_args()
    if not args.independent:
        build(args.folder)
    else:
        data = [f.read_bytes() for f in args.independent]
        hashes = [hashlib.sha256(a).hexdigest() for a in data]
        if len(set(hashes)) != len(data):
            p.error("Repeated response file")
        print(
            json.dumps(
                dict(
                    hashes=hashes,
                    results=score(
                        json.loads((args.folder / "key.json").read_text()),
                        [json.loads(a) for a in data],
                    ),
                ),
                indent=2,
            )
        )
