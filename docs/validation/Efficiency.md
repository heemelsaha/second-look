# Does the timeline help analysts find a gap?

This is a prospective protocol. No participants have been enrolled. A timed run uses only the existing tracking diagrams. It cannot establish that a different pass would improve the outcome.

## Keep three panels separate

1. Two unexposed basketball reviewers and an adjudicator complete [independent review](WL1-review.md). Lock the 200 reference answers without model overlays. Do not train on them.
2. A different group of analysts takes the timed study. Use only the 150 random cases from the panel. Exclude the 50 enriched cases from this experiment.
3. The [external forecast test](WL1.md) needs independently pinned new games and separate authorization. Neither group sees those games.

## Before collecting any responses

Register the participant count, assignment seed, exclusions and target measures with a custodian. Four participants are a minimum feasibility pilot, not a powered efficacy trial. Recruit in multiples of four. Record familiarity with the clips and exclude previously exposed readers before randomization. Keep compensation, instructions, break policy and display size consistent.

After the private WL1 pack is built, run the following locally.

```sh
uv run --locked python scripts/efficiency.py --readers 4 --seed 20419
```

The default folder is artifacts/local/window-lab/efficiency. Creating a pack refuses to overwrite an existing folder. Save a digest of design.json before enrollment. Keep the assignment key, reviewer IDs and reference answers separate. Hand each authorized participant only the matching offline HTML file. Keep downloaded answers and all HTML private.

Each reader sees every clip once in two blocks of 75. The order of conditions and the clip half assigned to each condition are counterbalanced. Every clip appears in both conditions across readers. Clip order within each block is shuffled. Do not let readers inspect the source or consult each other. The display conceals the model until the first vote. It is not a security boundary.

## Task

Start a trial only when ready. Watch the half-speed sequence, then report whether all direct catch-and-shoot opportunities ever disappeared. Record Yes, No or Unsure. Watch the same replay again. In the assisted condition a count of model-qualified options appears at each frame. In the plain condition the replay is unchanged. Give a final response. There is no correctness feedback. Save frequently between trials and take a break between blocks. If interrupted mid-trial, record the interruption with the custodian. Browser elapsed time includes inactive tabs. Do not silently trim slow trials.

## Analysis

Keep the original files and their hashes. Place R001.json through R004.json in the design directory for a four-reader run. The reference is the locked adjudication export from the separate independent panel.

```sh
uv run --locked python scripts/efficiency.py --adjudication /path/to/locked-reference.json
```

Primary measures are within-reader changes in median seconds to final answer and final accuracy. Report both together. A faster reader with lower accuracy is a trade-off. Report misses among adjudicated gaps, undecided answers, changed votes, first-vote accuracy and pairwise agreement as secondary measures. Reference uncertainty excludes a case from accuracy only. A reader's uncertainty counts as a missed correct response. Timing includes both views and both responses.

The scorer rejects missing schedules, missing cases, order changes and invalid timers. It returns assisted minus plain contrasts, with descriptive 95% intervals from 10,000 reader resamples. These intervals describe reader variation on this fixed clip set. They cannot support a claim about new games. Treat incomplete panels as incomplete and preserve their files. Report carryover, interruptions and attrition alongside any results.

## Confidence and versioning

For new packets, ask readers to select confidence from 1 (low) to 5 (high) before the final vote. Report their within-reader change in mean confidence alongside accuracy. A higher rating alone does not show improved judgement. Legacy files without this field can still be scored as a complete legacy cohort. Never mix versions. Use a new folder such as `--folder artifacts/local/window-lab/efficiency-v2` for both preparation and scoring. Retain the original packets.
