"""Write the Overview from saved results and share one stylesheet with the interactive pages."""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCREENS = ROOT / "src/rotate/screens"
REPO = "https://github.com/heemelsaha/second-look"
NAME = "Second Look"
TITLE = "Competing-Risks Modeling of How Fast Passing Windows Close After a Ball Screen"
PAGES = {"index.html": "Overview", "decision.html": "Pass or hold", "unthrown.html": "Replay"}
RETIRED = ("film", "guide", "help", "spacing", "timing")


def saved(name):
    return json.loads((ROOT / f"artifacts/validation/{name}.json").read_text())


def menu(current):
    links = "".join(
        f'<a href="{page}"{" aria-current=page" if page == current else ""}>{label}</a>'
        for page, label in PAGES.items()
    )
    return (
        f'<div class="top"><div class="wrap"><a class="mark" href="index.html">{NAME}</a>'
        f'<nav class="menu" id="menu" aria-label="Pages">{links}</nav></div></div>'
    )


def table(head, rows):
    top = "".join(f'<th scope="col">{h}</th>' for h in head)
    body = "".join(
        f'<tr><th scope="row">{r[0]}</th>' + "".join(f"<td>{v}</td>" for v in r[1:]) + "</tr>"
        for r in rows
    )
    return (
        f'<div class="scroll"><table><thead><tr>{top}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def card(title, body, unit="", note="", control="", wide=False):
    unit = f'<span class="unit">{unit}</span>' if unit else ""
    note = f'<p class="note">{note}</p>' if note else ""
    return (
        f'<article class="card{" wide" if wide else ""}"><div class="card-head"><div>{unit}'
        f"<h3>{title}</h3></div>{control}</div>{body}{note}</article>"
    )


def chapter(number, title, cards, lead="", link=""):
    lead = f'<p class="lead">{lead}</p>' if lead else ""
    anchor = title.lower().replace(" ", "-")
    return (
        f'<section class="chapter" id="{anchor}"><header><span>{number:02}</span>'
        f"<h2>{title}</h2>{link}</header>"
        f'{lead}<div class="cards">{"".join(cards)}</div></section>'
    )


def bars(rows, total):
    """Rows of (label, value, shown, highlighted)."""
    return "".join(
        f"<div><p><span>{label}</span><b>{shown}</b></p>"
        f'<div class="bar"><i{" class=hot" if hot else ""} style="width:{100 * v / total:.2f}%">'
        "</i></div></div>"
        for label, v, shown, hot in rows
    )


def best(values, spec):
    low = min(values)
    return [f'<span class="best">{v:{spec}}</span>' if v == low else f"{v:{spec}}" for v in values]


def facts():
    """Every count on the page, read or summed from the saved aggregates."""
    lo, pt, rs = saved("lo1"), saved("pt1"), saved("rs1")["games"]
    or1, or2, budget = saved("or1"), saved("or2"), saved("outlet-budget")["totals"]
    totals = {
        k: sum(g["totals"][k] for g in pt["games"].values())
        for k in ("plays", "had_window", "had_expiry", "no_target", "later_same")
    }
    reopened = sum(g["totals"]["first_reopened_pass"] for g in pt["games"].values())
    known = totals["had_expiry"] - totals["no_target"]
    same = totals["later_same"]
    clips = {}
    for k in ("5", "10", "20"):
        clips[k] = dict(
            total=int(k) * len(rs),
            new=sum(g["prediction"]["expanded"]["hits"][k] for g in rs.values()),
            old=sum(g["prediction"]["count"]["hits"][k] for g in rs.values()),
            random=round(budget[k]["random_expectation"], 1),
        )
    return dict(
        plays=totals["plays"],
        openings=totals["had_window"],
        games=len(rs),
        horizons=lo["horizons"],
        known=known,
        unknown=totals["no_target"],
        same=same,
        reopened=reopened,
        closed_catch=same - reopened,
        someone_else=known - same,
        clips=clips,
        rs=rs,
        paths=or1["horizons"]["15"],
        models=or1["models"],
        event=or2["next_event"],
    )


def first_events():
    """First event within 0.60 seconds of an opening: label, plays, estimate and 95% range."""
    labels = (
        "Still open",
        "Opening closed",
        "Pass to that player",
        "Pass to another player",
        "Other pass",
        "Other event",
    )
    group = saved("br1")["groups"]["all"]
    at = 2  # rows are 0.20, 0.40, 0.60, 0.80 and 1.00 seconds
    counts = [round(v * group["n"]) for v in group["incidence"][at]]
    if sum(counts) != group["n"]:
        raise ValueError("First events do not add up")
    low, high = (bound[at] for bound in group["bounds"])
    return list(zip(labels, counts, group["mean"][at], low, high, strict=True))


def stack(horizons, n):
    kinds = (
        ("active", "kept", "Still open"),
        ("covered", "other", "Closed, another option open"),
        ("lost", "none", "Closed, no option open"),
        ("stopped", "lost", "Not known"),
    )
    rows = []
    for frame in ("10", "15", "20"):
        h = horizons[frame]
        if sum(h[k] for k, _, _ in kinds) != n:
            raise ValueError("Openings do not add up")
        parts = "".join(
            f'<span class="{css}" style="width:{100 * h[k] / n:.2f}%" title="{label}">{h[k]}</span>'
            for k, css, label in kinds
        )
        rows.append(f'<span>{int(frame) / 25:.2f} s</span><div class="bar">{parts}</div>')
    legend = "".join(f'<li><i class="{css}"></i>{label}</li>' for _, css, label in kinds)
    return f'<div class="stack">{"".join(rows)}</div><ul class="legend">{legend}</ul>'


def overview():
    f = facts()
    at = f["horizons"]["15"]
    closed = at["lost"] + at["covered"]
    ten = f["clips"]["10"]
    event, paths = f["event"], f["paths"]
    tiles = (
        ("Plays with an opening", f["openings"], f"of {f['plays']} eligible plays"),
        ("First opening closed", closed, "within 0.60 seconds"),
        ("No other option", f"{at['lost']} of {closed}", "when the first one closed"),
        ("Caught it anyway", f"{f['same']} of {f['known']}", "by the first player to close"),
        ("Forecast", f"{ten['new']} of {ten['total']}", "picks where every option closed"),
    )
    tiles = "".join(f"<div><dt>{a}</dt><dd>{b}<small>{c}</small></dd></div>" for a, b, c in tiles)

    windows = chapter(
        1,
        "Passing windows",
        [
            card(
                "The first opening over time",
                stack(f["horizons"], f["openings"]),
                f"{f['openings']} plays, time since the opening",
                "Not known means a pass or the end of tracking came first.",
                wide=True,
            ),
            card(
                "First event after an opening",
                table(
                    ["Within 0.60 seconds", "Plays", "Estimate", "95% range"],
                    [
                        [label, count, f"{mean:.1%}", f"{100 * low:.1f}–{high:.1%}"]
                        for label, count, mean, low, high in first_events()
                    ],
                ),
                f"{f['openings']} plays, Bayesian competing-risks model",
                "A regression on spacing and timing forecast these events better "
                "in all seven games.",
                wide=True,
            ),
            card(
                "Next catch after an opening closed",
                '<div class="bars">'
                + bars(
                    [
                        ("Another player", f["someone_else"], f["someone_else"], False),
                        ("Same player, still closed", f["closed_catch"], f["closed_catch"], True),
                        ("Same player, open again", f["reopened"], f["reopened"], True),
                    ],
                    f["known"],
                )
                + "</div>",
                f"{f['known']} plays with a known completion",
                f"Another {f['unknown']} plays had no known completion.",
            ),
            card(
                "Passing options through 0.60 seconds",
                '<div class="bars">'
                + bars(
                    [
                        ("Always one open", paths["continuous"], paths["continuous"], False),
                        ("None open at the end", paths["empty"], paths["empty"], True),
                        ("Lost, then back", paths["restored"], paths["restored"], True),
                    ],
                    paths["complete"],
                )
                + "</div>",
                f"{paths['complete']} plays tracked the full time",
            ),
        ],
        "A player is open with six feet of space, a clear lane past moving defenders, "
        "and time to catch and shoot before pressure arrives.",
        '<a href="unthrown.html">Replay →</a>',
    )

    def clip_rows(c):
        return bars(
            [
                ("New forecast", c["new"], f"{c['new']} of {c['total']}", True),
                ("Earlier model", c["old"], f"{c['old']} of {c['total']}", False),
                ("Random picks", c["random"], f"{c['random']} of {c['total']}", False),
            ],
            c["total"],
        )

    views = {k: clip_rows(c) for k, c in f["clips"].items()}
    buttons = "".join(
        f'<button type="button" data-clips="{k}" '
        f'aria-pressed="{str(k == "10").lower()}">{k}</button>'
        for k in views
    )
    by_game = []
    for game, g in f["rs"].items():
        old, new = (g["prediction"][m] for m in ("count", "expanded"))
        by_game.append([game, old["n"], *best([old["log"], new["log"]], ".3f")])
    forecast = chapter(
        2,
        "Forecast",
        [
            card(
                "Plays where every option closed",
                f'<div class="bars" id="clips" aria-live="polite">{views["10"]}</div>',
                "Clips picked per game",
                "The forecast picks clips at the moment of the first opening.",
                f'<div class="seg" role="group" aria-label="Clips per game">{buttons}</div>',
            ),
            card(
                "Forecast error by game",
                table(["Game", "Plays", "Earlier", "New"], by_game),
                "Log loss, lower is better",
            ),
        ],
    )

    m = event["metrics"]
    labels = (
        ("average", "Average of other games"),
        ("geometry", "Current spacing"),
        ("history", "Spacing and recent history"),
    )
    errors = best([m[k]["error"] for k, _ in labels], ".4f")
    clips = 10 * f["games"]
    folds = []
    for game, h in event["folds"]["history"].items():
        g = event["folds"]["geometry"][game]
        folds.append([game, f"{h['events']} of {h['n']}", *best([g["error"], h["error"]], ".3f")])
    interruptions = chapter(
        3,
        "Interruptions",
        [
            card(
                "Forecast of the next interruption",
                table(
                    ["Uses", "Error", f"Found in {clips} clips"],
                    [
                        [label, e, m[k]["hits"]]
                        for (k, label), e in zip(labels, errors, strict=True)
                    ],
                ),
                "Brier error, lower is better",
            ),
            card(
                "Interruption error by game",
                table(["Game", "Interrupted", "Spacing", "History"], folds),
                "Brier error, lower is better",
            ),
        ],
        f"Every option closed within the next 0.40 seconds on {event['events']} of "
        f"{event['n']} plays.",
    )

    names = (
        ("points", "Points", ".3f"),
        ("quality", "Shot quality", ".1f"),
        ("shot", "Shot attempt", ".4f"),
        ("turnover", "Turnover", ".4f"),
        ("free_throw", "Free throws", ".4f"),
    )
    scores = []
    for key, label, spec in names:
        model = f["models"][key]
        values = [model["metrics"][k] for k in ("average", "now", "history")]
        scores.append([label, model["n"], *best(values, spec)])
    outcomes = []
    for key, label in (("lost_full", "No other option"), ("covered_full", "Another option open")):
        o = at[key]
        outcomes.append([label, o["n"], o["points"], f"{o['points'] / o['n']:.2f}"])
    scoring = chapter(
        4,
        "Scoring",
        [
            card(
                "Scoring forecast error",
                table(["Outcome", "Plays", "Average", "Spacing", "History"], scores),
                "Lower is better",
                "The average of the other games was the best forecast for every outcome.",
            ),
            card(
                "Points after the first opening closed",
                table(["At closing", "Plays", "Points", "Per play"], outcomes),
                "Plays tracked for 0.60 seconds",
                "These are averages, not proof that a closed opening costs points.",
            ),
        ],
        link='<a href="decision.html">Pass or hold →</a>',
    )
    css = (SCREENS / "site.css").read_text()
    data = json.dumps(views, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE} · {NAME}</title>
<meta name="description"
 content="Passing options after a ball screen in {f["games"]} Liga ACB games.">
<style>
{css}h1{{max-width:24em;line-height:1.2;text-wrap:balance}}.context{{flex-basis:100%}}
</style></head><body>
<div class="band">{menu("index.html")}
<div class="wrap"><div class="head"><div><h1>{TITLE}</h1>
<span class="context">{f["games"]} games · Liga ACB 2025–26</span></div></div>
<dl class="tiles">{tiles}</dl></div></div>
<main class="wrap">
{windows}
{forecast}
{interruptions}
<p class="lead"><a href="replay.html">Replay the first second</a> · <a href="sensitivity.html">Explore all 27 settings and forecast uncertainty</a></p>
{scoring}
<p class="lead">I used all seven games while building these measures, so results on new games
are not known.</p>
</main>
<footer class="wrap"><span>Heemel Saha</span><span>Data from SkillCorner</span>
<a href="{REPO}">Code on GitHub</a></footer>
<script>
const clips={data};
const buttons=document.querySelectorAll('[data-clips]');
buttons.forEach(b=>b.onclick=()=>{{
 document.getElementById('clips').innerHTML=clips[b.dataset.clips];
 buttons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
}});
</script></body></html>
"""


def share_style(text, page):
    """Refresh the stylesheet and menu inside an interactive template."""
    css = (SCREENS / "site.css").read_text()
    text, styles = re.subn(
        r"(?s)<style>.*?</style>", lambda _: f"<style>\n{css}</style>", text, count=1
    )
    text, menus = re.subn(
        r'(?s)<div class="top">.*?</nav></div></div>', lambda _: menu(page), text, count=1
    )
    if (styles, menus) != (1, 1):
        raise ValueError(f"Missing style or menu in {page}")
    return text


def export(target):
    """Write only the public pages, with old addresses pointing at the Overview."""
    (target / "fonts").mkdir(parents=True)
    for page in (*PAGES, "sensitivity.html", "replay.html"):
        (target / page).write_bytes((ROOT / "docs" / page).read_bytes())
    for font in sorted((ROOT / "docs/fonts").iterdir()):
        (target / "fonts" / font.name).write_bytes(font.read_bytes())
    for old in RETIRED:
        (target / f"{old}.html").write_text(
            f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{NAME}</title>'
            '<meta http-equiv="refresh" content="0;url=index.html">'
            '<a href="index.html">Overview</a></html>\n'
        )
    (target / ".nojekyll").touch()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="also write the public site to a new folder")
    args = parser.parse_args()
    (ROOT / "docs/index.html").write_text(overview())
    for page in ("decision.html", "unthrown.html"):
        path = SCREENS / page
        path.write_text(share_style(path.read_text(), page))
    if args.export:
        export(args.export)


if __name__ == "__main__":
    main()
