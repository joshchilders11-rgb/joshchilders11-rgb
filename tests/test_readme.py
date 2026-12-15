"""The profile README is generated. Faults caught: a README edited by hand or left stale, a card
whose picture is missing, a link that is not a full GitHub address, and a result sentence that
no longer matches the one the project itself prints."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

CARDS = json.loads((ROOT / "cards.json").read_text())


def test_readme_on_disk_is_what_the_builder_writes():
    assert (ROOT / "README.md").read_text() == build.readme(CARDS)


def test_intro_is_the_first_line_and_contact_is_printed():
    text = build.readme(CARDS)
    assert text.splitlines()[1] == CARDS["intro"]
    assert CARDS["contact"] in text


def test_each_card_has_its_picture_title_result_and_link():
    text = build.readme(CARDS)
    assert len(CARDS["cards"]) == 3
    for c in CARDS["cards"]:
        assert (ROOT / c["image"]).exists() and c["image"].startswith("images/")
        for key in ("title", "result", "link", "image", "alt"):
            assert c[key] and c[key] in text, (c["title"], key)
        assert re.fullmatch(r"https://github\.com/joshchilders11-rgb/[a-z0-9-]+", c["link"])


def test_tracker_is_listed_as_in_progress_in_plain_text_with_no_link():
    # The tracker repo is private, so a link to it would give visitors a 404.
    text = build.readme(CARDS)
    p = CARDS["in_progress"]
    assert "link" not in p
    assert f"**{p['title']}** (in progress, not yet public)." in text
    assert "nc-datacenter-tracker" not in text
    assert "nc-datacenter-tracker" not in json.dumps(CARDS)


def test_no_relative_links_and_no_dashes_used_as_punctuation():
    text = build.readme(CARDS)
    for target in re.findall(r"\]\(([^)]+)\)", text):
        assert target.startswith("https://"), target
    assert "—" not in text and "–" not in text


def test_missing_value_stops_the_build():
    broken = json.loads(json.dumps(CARDS))
    broken["cards"][0]["result"] = None
    with pytest.raises(ValueError):
        build.readme(broken)


# The script that prints each project's sentence is fixed here, never read from cards.json,
# so editing the data file cannot make the tests run a different program.
ONE_LINE = {"nc-coal-plant-proximity": "src/readme_tables.py",
            "nc-datacenter-construction-detection": "src/build_readme.py"}


def test_cards_name_only_the_known_one_line_scripts():
    for c in CARDS["cards"]:
        if "one_line_script" in c:
            assert ONE_LINE.get(c["link"].rsplit("/", 1)[1]) == c["one_line_script"]


@pytest.mark.parametrize("name", sorted(ONE_LINE))
def test_result_sentence_matches_the_project_when_it_is_checked_out_next_door(name):
    card = next(c for c in CARDS["cards"] if c["link"] == f"https://github.com/joshchilders11-rgb/{name}")
    repo = (ROOT.parent / name).resolve()
    script = (repo / ONE_LINE[name]).resolve()
    assert script.is_relative_to(repo)
    if not script.exists():
        pytest.skip("project repository is not checked out next to this one")
    out = subprocess.run([sys.executable, str(script), "--one-line"], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == card["result"]
