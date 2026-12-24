# Second Look · Competing-Risks Modeling of How Fast Passing Windows Close After a Ball Screen

**[Watch the video](https://youtu.be/bK1Tc5x0Kwc)** · [Try the pass-or-hold exercise](https://heemelsaha.github.io/second-look/decision.html) · [Explore the results](docs/validation/OR1.md)

Pause the video at frame 18 of the opening play. A is open on the wing. Easy pass, right?

Now rewind three frames. For 0.12 seconds, **nobody was open**. Watch only the first opening and the final freeze frame and you’d miss the gap.

That’s game 188630 in Spain’s Liga ACB. **How often does a freeze frame show an open pass after every option briefly disappeared?**

## What counts as open?

I used SkillCorner tracking from seven Liga ACB games. I followed all four teammates after 692 ball screens. Every 0.04 seconds, I asked three questions about each receiver.

- Is the nearest defender more than six feet away?
- Can a direct pass beat all five defenders, given how they’re moving?
- Is there time to catch and shoot before pressure arrives? I allow 0.8 seconds for the release.

Three consecutive checks have to agree before I open or close a window. The ball handler can switch targets without a gap as long as someone stays open.

![A second possession showing the gap between C losing the opening and A becoming available.](docs/figures/play.gif)

*Another real possession, from game 114243, at half speed. C is open in the corner from 0.28 to 0.40 seconds. Nobody qualifies again until A at 0.64, then B at 1.12. The handler passes to A at 1.80 and A makes the three.*

## How often did the freeze frame miss a gap?

Of the 692 plays, 664 had an opening. I could follow 551 for the full 0.60 seconds after that first opening. At the pause, 73 had no option left and 478 had someone open.

**On 25 of those 478 plays (5.2%), every option had disappeared before a teammate got open again.** All seven games had at least one such play. On the other 453, someone was open at every frame.

## Could I see it coming?

I paused earlier, 0.20 seconds after the first opening. On 609 plays someone was still open. Would I see every option disappear in the next 0.40 seconds? I trained on six games and tested on the seventh, giving each game a turn.

- **Forecasting a gap.** Adding the last few frames to current spacing and passing lanes cut average Brier error by 15.3%, from 0.07924 to 0.06709. It helped in every game.
- **Picking ten clips per game.** Current geometry alone found 39 interruptions in 70 clips. Adding history found 37. Two clips is a small edge.
- **Predicting points.** I couldn’t beat the other games’ average.

The [forecast](docs/validation/OR2.md) counts gaps observed before play stopped. On 81 plays observation ended early without a recorded gap. I used all seven games during development, so these exploratory results still need testing on new games.

## Could tracking noise create a gap?

I simulated small shifts in player positions. On plays that looked continuously open, simulated drift changed the call about **one time in five**. Among plays that passed my stability check, that fell to **one in fifty**.

The trade-off was coverage. Of 425 plays with enough tracking information, 200 needed another look. Only 26 of 66 interrupted plays passed. These simulations measure sensitivity to assumed errors. An analyst still needs to check the film.

## What happened to the first receiver?

![First opening outcomes for 664 plays by 0.60 seconds.](docs/figures/openings.svg)

The chart follows the first window on 664 plays. On 152 the window closed first, and on 101 of those nobody else was open at that instant. A pass came first on 79 plays. The competing-risks model treats passing as a separate event because we can’t see how long the window would have lasted.

I could follow 136 of the 152 closures to the pause. I looked for a replacement window to a different teammate. Just 20 had a new one. Only six of the new ones offered at least 0.10 seconds more time without a worse lane. The Bayesian estimate was 16.1% of closures for a fresh option, with a 95% range of 4.8% to 34.5% for a similar game.

For predicting the first event, regression beat the Bayesian model in all seven games (log loss 0.913 against 0.969). For finding first-window closures, time to pressure found 46 closing windows in 70 clips. Ranking by chains, where one teammate's opening leads to another's, found 16. In a [separate offset simulation](docs/validation/RS1.md), early loss flags repeated 56.5% of the time.

## How I’d use it

Pick ten clips using current geometry. Pause when the first teammate opens. Ask the player who they’d pass to, then [replay frame by frame](https://heemelsaha.github.io/second-look/unthrown.html) to see when the lane disappears. A gap tells me where to rewind. It can’t tell me whether the player made the right read.

[Follow-up research](docs/validation/WL1.md) covers 27 sensitivity checks, movement simulations and pass value. Independent validation is pending.

[Replay lab](https://heemelsaha.github.io/second-look/replay.html) · [Timing study](docs/validation/Decision.md) · [Python tutorials](docs/api.md)

## Run it

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) first.

```sh
git clone https://github.com/heemelsaha/second-look.git
cd second-look
uv sync
uv run second-look-pass docs/study_b/pass-demo.json review.html --illustrative
uv run second-look-decide docs/study_b/pass-demo.json pause.html --illustrative --pause 12
uv run second-look-review docs/study_b/pass-demo.json --forecast expanded
```

Open `review.html` for the replay and `pause.html` for the pass-or-hold exercise.

These check the published results without the tracking data:

```sh
uv run python scripts/resilience_study.py
uv run python scripts/selective_study.py
uv run python scripts/wait_study.py
uv run python scripts/outlet_study.py
uv run python scripts/race_study.py
uv run python scripts/pass_study.py
uv run python scripts/reliability_study.py
```

Add `--data DATA` to rebuild them from the SkillCorner files. `uv run python scripts/readme_figures.py --data DATA` redraws both figures. The [folder layout](https://github.com/heemelsaha/second-look/blob/main/docs/reproduction.md) is documented.

For your own tracking, `second-look-import` turns a CSV in feet or metres into a clip that every command can read. The [format](docs/validation/RS1.md#use-with-local-clips) and the [Python functions](docs/validation/OR1.md) are short.

See [forecasts and drift](docs/validation/OR2.md), [windows](docs/validation/PT1.md), [waiting](docs/validation/WT1.md), [other options](docs/validation/LO1.md), [models](docs/validation/BR1.md) and [tracking error](docs/validation/RS1.md).

Tracking data © SkillCorner, not included here. Code under the [MIT licence](LICENSE.md).
