"""The three public pages share one style, resolve their links and repeat saved results only."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGES = ["index.html", "decision.html", "unthrown.html"]


@pytest.fixture
def site(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import build_site

    return build_site


def visible(page):
    html = (ROOT / "docs" / page).read_text().split("<script>")[0]
    return re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(style|title).*?</\1>", " ", html))


def test_overview_is_generated_from_saved_results(site):
    assert site.overview() == (ROOT / "docs/index.html").read_text()
    f = site.facts()
    at = f["horizons"]["15"]
    assert (f["plays"], f["openings"], at["lost"], at["covered"]) == (692, 664, 101, 51)
    assert (f["same"], f["known"], f["reopened"], f["unknown"]) == (46, 206, 13, 230)
    assert f["clips"]["10"] == {"total": 70, "new": 40, "old": 33, "random": 10.6}
    assert (f["event"]["events"], f["event"]["n"]) == (74, 609)
    events = site.first_events()
    assert [e[1] for e in events] == [415, 152, 42, 33, 4, 18]
    assert events[0][1] == at["active"] and events[1][1] == at["lost"] + at["covered"]
    assert sum(e[1] for e in events[2:]) == at["stopped"]
    assert all(low < mean < high for _, _, mean, low, high in events)
    for m in f["models"].values():
        assert min(m["metrics"], key=m["metrics"].get) == "average"


@pytest.mark.parametrize("page", PAGES)
def test_links_menu_and_wording(page):
    html = (ROOT / "docs" / page).read_text()
    links = re.findall(r'(?:href|src)="([^"#]+)"', html) + re.findall(r'url\("([^"]+)"\)', html)
    for link in links:
        assert link.startswith("https://") or (ROOT / "docs" / link).is_file(), link
    assert [html.count(f'href="{p}"') >= 1 for p in PAGES] == [True] * 3
    assert html.count("aria-current=page") == 1
    assert "\u2014" not in html.split("const data=")[0]


def test_overview_titles_are_plain(site):
    assert f"<h1>{site.TITLE}</h1>" in (ROOT / "docs/index.html").read_text()
    assert site.TITLE in (ROOT / "README.md").read_text().splitlines()[0]
    assert "?" not in visible("index.html")


@pytest.mark.parametrize("page", PAGES[1:])
def test_interactive_pages_carry_the_shared_style(site, page):
    template = (ROOT / "src/rotate/screens" / page).read_text()
    assert site.share_style(template, page) == template
    marker = "const data="
    built = (ROOT / "docs" / page).read_text()
    assert built.split(marker)[0] == template.split(marker)[0]
    assert built.split(";\nconst ", 1)[1] == template.split(";\nconst ", 1)[1]


def test_public_export_holds_four_pages_and_redirects(site, tmp_path):
    target = tmp_path / "public"
    site.export(target)
    pages = {p.name for p in target.glob("*.html")}
    assert pages == set(PAGES) | {"sensitivity.html", "replay.html"} | {f"{name}.html" for name in site.RETIRED}
    for name in site.RETIRED:
        assert "url=index.html" in (target / f"{name}.html").read_text()
    for page in PAGES:
        html = (target / page).read_text()
        for font in re.findall(r'url\("([^"]+)"\)', html):
            assert (target / font).is_file()
