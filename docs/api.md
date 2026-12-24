# Second Look for Python

Use Python 3.11–3.14. In a checkout, run `uv sync --locked`. To install a local wheel in another environment, run `python -m pip install /path/to/second_look-0.14.0rc1-py3-none-any.whl`. A public package index release is pending.

## Learn with invented clips

1. [Inspect passing windows](../examples/01_windows.ipynb) and compare retrospective results with a forecast.
2. [Import tracking records](../examples/02_import.ipynb) and check the effect of an early pass.
3. [Explore uncertainty](../examples/03_uncertainty.ipynb) with the saved development aggregates.

Run `uv run --locked pytest -q tests/unit/test_extension.py` to execute all code cells. For an interactive session use `uv run --with jupyterlab jupyter lab examples` from the checkout. The notebooks contain no provider trajectories. The third uses the [WL1 aggregates](../artifacts/validation/wl1.json).

```python
from pathlib import Path
import json
from second_look import analyze

clip = json.loads(Path("docs/study_b/pass-demo.json").read_text())[0]
play = analyze(clip)
print(play.next_interruption())
print(play.offensive_resilience()["counts"])
```

## Import a clip

Frame zero is the ball screen. Map the handler H, screener S, other receivers A/B/C and defenders h/s/a/b/c at that instant. Keep those ten identities fixed. Supply one period of consecutive frames with elapsed time at 25 Hz. Trim to possession control and include the pass frame only if you explicitly supply its source frame ID. The first pass is an exclusive boundary. Coordinates must already represent a basketball court. Normalized soccer coordinates need conversion first.

```python
from second_look.tracking import from_records, from_kloppy

roles = dict(zip("HSABChsabc", ["p1","p2","p3","p4","p5","p6","p7","p8","p9","p10"]))
settings = dict(roles=roles, units="m", origin="center", attack="right", clip_id="screen01")
# records is a long table in frame order, one mapping per player per frame.
screen = from_records(records, **settings)
# Alternatively use a sliced Kloppy TrackingDataset.
screen = from_kloppy(dataset, **settings)
result = analyze(screen).passing_windows()
```

| Input | Meaning |
|---|---|
| records | Iterable of mappings with period_id, frame_id, timestamp, player_id, x and y. For pandas use df.to_dict("records"). |
| timestamp | Elapsed seconds or timedelta within the period. Tolerance is 2 ms against the first timestamp. |
| units | ft or m. Converted to feet. |
| origin | center by default. corner assumes lower left on a 28 × 15 metre court. |
| attack | left or right. Right attacks reflect on the long axis. |
| pass_frame | Optional integer in original frame numbering. Must fall within the supplied clip. |
| return | Validated Screen with centre-origin left-half coordinates and zero-based local frame indices. |

Missing players, duplicate IDs, frame gaps, unsupported rates and bounds violations raise errors. Check units yourself because plausible numbers can be mislabeled. The adapter consumes [Kloppy frames](https://kloppy.pysport.org/reference/domain/models/tracking/frame/). It does not load provider files, select the screen or infer player roles. Run `uv run --with kloppy==3.19.1 python examples/kloppy_check.py` to exercise Kloppy domain objects.

## Interpret the analysis

| Call | Interpretation |
|---|---|
| passing_windows() | Receiver intervals, start inclusive, end exclusive. A missing end means observation stopped. Requires eight pre-pass frames. |
| forecast() | First-confirmation score for the original outlet. |
| next_interruption() | At five intervals after first confirmation, estimates the chance of observing a gap in the next ten samples. Read scores only when state is available. Other states are no_confirmation, stopped_before_forecast and already_empty. |
| offensive_resilience(frames=15) | Full timeline with open counts and duration summaries. A pass can leave follow-up incomplete. |
| interruption_stability(errors_ft, seed=20419) | Retrospective check using a frame × 10 matrix of radial 90th-percentile error radii in feet in HSABChsabc order. |
| movement_checks() | Retrospective movement sensitivity when the first expiry leaves no outlet. |

Do not use retrospective summaries as forecasting inputs. Scores describe a geometry rule on seven development games and cannot determine a player's best action. Keep real tracking, generated HTML and individual outputs private.

## Simulate uncertain passing windows

[Open tutorial 4 in Colab](https://colab.research.google.com/github/heemelsaha/second-look/blob/main/examples/04_scenarios.ipynb) or [read the notebook](../examples/04_scenarios.ipynb). The online notebook installs from the current public main branch if needed. Use the locked checkout for exact reproduction.

Call `second_look.opportunity.scenarios(x, radial90, draws=100, seed=42)`. Supply 6 or more consecutive 25 Hz frames in feet, shape (frames, 10, 2), ordered H, S, A, B, C and five defenders. Use centre origin and aligned radial 90% position errors in feet with shape (frames, 10). Only the last six frames enter the velocity calculation. Invalid or missing errors raise ValueError. Use multiples of five draws for balanced ball speeds.

The output contains four-element arrays for clear lane frequency, usable catch-and-release frequency and mean flight seconds under keys `lane`, `usable` and `flight`. The scalar `any` measures at least one usable receiver in a shared draw. See [assumptions and diagnostics](validation/Decision.md).
