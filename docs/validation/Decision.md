# What does waiting cost after a ball screen?

[Replay one second](https://heemelsaha.github.io/second-look/replay.html) · [Download aggregate results](../../artifacts/validation/decision.json) · [Try the Python example](../../examples/04_scenarios.ipynb)

**These seven games do not establish a scoring penalty for waiting.** The association reverses when we change the time allowed for an early pass. Recent movement helps us forecast when options will disappear. That still leaves the basketball decision open.

This exploratory follow-up uses the same seven development games as [WL1](WL1.md). The original thresholds, primary forecast and [submitted results](OR1.md) remain unchanged. Public animations use invented positions. The scoring chart uses aggregate game results.

## Compare passing and holding

Start with the first confirmed opening on each of 664 screens. At each cutoff, compare a first pass by then with continued observed control through the cutoff. Remove other early stops, including possible shots or changes of control. The outcome is eventual points on the same chance. Different rows contain different plays and answer different questions.

| Cutoff | Passed | Held | Excluded | Raw pass / hold | Adjusted pass / hold | Adjusted difference | Range after omitting each game and refitting |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.20 s | 18 | 642 | 4 | 0.94 / 0.88 | 1.04 / 0.91 | +0.13 | +0.03 to +0.24 |
| 0.40 s | 46 | 606 | 12 | 0.65 / 0.90 | 0.65 / 0.92 | −0.26 | −0.35 to −0.19 |
| 0.60 s | 92 | 551 | 21 | 0.75 / 0.92 | 0.74 / 0.94 | −0.20 | −0.26 to −0.13 |

In each whole-game fold, fit separate ridge regressions for the two groups on the other games. The opening frame supplies distances to the basket, handler position and pressure, sorted receiver separation, lane and release measures, and elapsed frames. Standardize on training rows, use penalty 20 and constrain scores to 0–4. A logistic model with penalty 10 estimates pass probability p from the same covariates. Average both predictions over the same held game with weights p(1−p), then give games equal weight. The low-support counts below 5% pass probability were 570, 294 and 35. The earliest estimate is particularly weak.

This adjustment cannot resolve unmeasured differences in play design, remaining shot clock, player skill or intent. Early stops change eligibility. The fitted values are associations. Neither the table nor the replay tells us what would have happened had a particular player passed instead.

## Do the predictions beat simple alternatives?

At 0.60 seconds, the observed-group model changed mean squared error by −0.0038 against the training mean. The descriptive 95% game resampling range was −0.0378 to +0.0298. Both shorter cutoffs had higher error than the mean.

A second model scores all four possible targets using receiver geometry at the opening. Train and evaluate only on the known destinations of 88 completed passes by 0.60 seconds. Error on the selected destination rose by 0.0371 against the mean. This selection excludes failed passes. We have no outcomes for the unchosen receivers, so we withhold rankings.

The replay chart refits the points model at each of 16 times among plays still observed. The group shrinks from 664 to 551. The model lost to the training mean at every time on average. An increasing average among remaining plays does not establish that waiting helped. Bootstrap ranges throughout resample seven paired game scores 10,000 times without retraining. The deletion ranges above separately refit the models. Overlapping training sets and repeated exploration limit inference.

## What changed when every option disappeared?

Among the 551 fully observed cases, 98 had a gap, including 25 with a later return. On the first empty frame, 55 failed the lane test for a previously available receiver and 46 failed the release-time test. Three had both. None failed the six-foot check on that frame. The three-frame rule also depends on earlier failures.

To separate movements, replay all 32 subsets of five groups from opening to first gap. Moving groups follow their observed paths. Others remain at their opening locations. Preserve pre-opening history and recompute every lane, velocity, pressure and confirmation state. Allocate the change in whether a gap occurs by its observed time using exact Shapley contributions averaged over all group orders.

| Component | Mean contribution to gap indicator |
|---|---:|
| Gap persists with everyone stationary | 0.092 |
| Handler | 0.202 |
| Four receivers together | 0.237 |
| Defender nearest the handler at opening | 0.114 |
| Other defenders across the court centreline from the handler | 0.055 |
| Remaining defenders | 0.300 |

The stationary contribution reflects detector memory and changed velocity estimates. These are simulated contributions that can be negative on individual plays. Group sizes differ. Proximity and court side are observable proxies. They cannot establish a named help assignment, rotation or blame.

## A second, continuous measure of availability

For each supported prefix, run 100 joint scenarios. Use [WL1 movement physics](WL1.md), a receiver moving at capped velocity, 20 lane checkpoints, five ball speeds from 42.4 to 63.6 ft/s, uniform reaction delay of 0.12–0.20 seconds, acceleration of 14–22 ft/s² and a triangular 0.50/0.80/1.10 second release. A defender entering a four-foot radius before release rules out the catch-and-shoot option. Assume isotropic Gaussian error from each radial 90% bound, correlated at 0.98 per frame. Six aligned frames with valid bounds are required. The joint frequencies describe this physical scenario, without calibration to actual passing success.

Of 664 openings, 588 had support at the opening. At 513 of those, fewer than half of draws retained any option. The acceleration assumption is demanding and the simulator has no confirmation delay. Treat this disagreement as a reason to review the model. At the later forecast landmark, 520 of 609 cases had support. Adding any-option, best release and best lane frequencies to the seven history features changed Brier error from 0.06660 to 0.06621. The paired difference range of −0.00329 to +0.00262 includes zero. Keep the original forecast.

## Reproduce or audit

From a clean checkout, run the following with Python 3.11–3.14, uv and Node.js.

```sh
uv sync --locked --no-editable
uv run --locked --no-editable python scripts/decision_study.py
uv run --locked --no-editable python scripts/replay_lab.py
node scripts/check_replay.cjs
uv run --locked --no-editable pytest -q
```

For the full computation, first create the seven-game development cache as described in [WL1](WL1.md). Run `uv run --locked python scripts/decision_study.py --rebuild`, then regenerate the replay. To inspect one actual play privately, run `uv run --locked python scripts/private_replay.py`. The first supported restored case illustrates a gap by construction. Keep the resulting HTML under artifacts/local/window-lab private.

For an independent reproduction, record the commit, OS, Python and dependency versions, commands, test counts, sample counts, discrepancies and elapsed time before comparing results. No external reproduction has been recorded.

## Pending validation

After building the original private panel, run `uv run --locked python scripts/frame_panel.py`. Supply only the resulting blind.html to three to five separately authorized, unexposed readers. Keep key.json sealed. No recruitment or sharing has occurred. Each reader marks whether any receiver is available on each frame. Save complete votes independently. Lock files and identities with a custodian before scoring.

Run `uv run --locked python scripts/frame_panel.py --independent A.json B.json C.json` with three to five distinct files. Report pairwise agreement and pooled kappa, empty-frame and clip-level precision and recall, and first closure and reopening absolute timing errors against strict majority. Unresolved frames stay unknown. An observed majority gap suffices for a positive clip. Timing excludes unresolved clips and requires matching event types. The 150 random and 50 challenge cases stay separate. There is no estimate of opening time before the clip begins.

Use separate participants for [timed analysis](Efficiency.md). Follow the [locked new-game protocol](WL1.md) only with separately authorized inputs. The external scorer adds the hidden-gap rate and top-ten retrieval counts as descriptive comparisons. The primary success rule is unchanged. Do not pool these studies with development evidence.
