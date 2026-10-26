"""Offline tests for reading Prof. Basaran's UMT chapter (agent/umt_reference.py).

The agent answers UMT questions from this text, so the tests hold the text to
the manuscript: every section present, the laws as the chapter writes them, and
every figure either described or marked as not described. No API calls.
"""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent import umt_reference as ref  # noqa: E402

EXPECTED = [
    "4.0", "4.1", "4.2", "4.2.1", "4.2.2", "4.3", "4.3.1", "4.3.2", "4.3.3", "4.3.4",
    "4.4", "4.4.1", "4.4.2", "4.5", "4.5.1", "4.5.2", "4.5.3", "4.5.4", "4.5.5",
    "4.6", "4.6.1", "4.6.2", "4.6.3", "4.6.4", "4.6.5",
    "4.7", "4.7.1", "4.7.2", "4.7.3", "4.7.4", "4.7.5", "4.7.6", "4.7.7", "4.7.8", "4.8",
]
TEXT = ref.REFERENCE.read_text()


def test_every_section_of_the_chapter_is_there_in_order():
    assert list(ref.sections()) == EXPECTED


def test_the_second_law_is_the_chapters():
    second = ref.sections()["4.2.1"]
    assert second.title == "Second Law of Unified Mechanics Theory"
    assert r"(1 - \Phi)\ F\ dt\  = \ mdv$ (4.35)" in second.text
    assert "(4.36)" in second.text


def test_the_third_law_is_the_chapters():
    third = ref.sections()["4.2.2"]
    assert "(4.37)" in third.text and "(4.38)" in third.text
    assert "Hooke" in third.text


def test_the_finite_element_section_is_the_note_he_shared():
    assert ref.sections()["4.7"].title == "Galilean-Invariant Derivation of the Finite Element Weak Form"
    assert "M\\ddot" in ref.sections()["4.7.4"].text or "\\ddot{\\mathbf{d}}" in ref.sections()["4.7.4"].text


def test_no_raw_image_or_layout_tag_is_left():
    assert "<img" not in TEXT and "<figure>" not in TEXT
    assert "$`" not in TEXT  # GitHub's math fences were turned into plain $...$


def test_every_figure_is_described_or_says_it_is_not():
    described = re.findall(r"\*Figure (4\.\d+(?: \([ab]\))?), described in words", TEXT)
    not_described = re.findall(r"\*Figure (4\.\d+): an image that could not be described", TEXT)
    assert len(described) == 21  # Figures 4.1-4.20, with 4.5 in two parts
    assert not_described == []
    assert [f for f in described if "(" not in f] == [f"4.{n}" for n in range(1, 21) if n != 5]
    # each description says it is a description, not the author's text
    assert TEXT.count("a description written from the figure, not the author's text") == 21


def test_the_table_of_contents_lists_every_section_with_its_length():
    toc = ref.table_of_contents()
    section_lines = [line for line in toc.splitlines() if re.match(r"\s*4\.\d+(\.\d+)? ", line)]
    assert len(section_lines) == len(EXPECTED)
    assert "4.2.1 Second Law of Unified Mechanics Theory (" in toc
    assert "  4.2.1" in toc and not toc.startswith(" ")  # subsections indented


def test_reading_returns_the_sections_asked_for():
    out = ref.read(["4.2.1", "§4.2.2"])
    assert list(out["sections"]) == ["4.2.1", "4.2.2"]
    assert out["sections"]["4.2.1"].startswith("## 4.2.1 Second Law")


def test_an_unknown_section_lists_the_real_ones():
    out = ref.read(["4.9"])
    assert "no section 4.9" in out["error"]
    assert "4.2.1" in out["sections"] and "4.3.1-p1" in out["sections"]


# ---------------------------------------------------------- long sections


def test_long_sections_are_opened_in_parts_and_short_ones_whole():
    long = [s.number for s in ref.sections().values() if s.parts]
    assert {"4.1", "4.3.1", "4.3.3", "4.3.4"} <= set(long)
    assert "4.2.1" not in long
    assert all(ref.units()[p].words <= ref.PART_WORDS * 2 for s in long for p in ref.sections()[s].parts)


def test_no_text_is_lost_in_the_split():
    for section in ref.sections().values():
        if not section.parts:
            continue
        joined = " ".join(" ".join(ref.units()[p].text.split("\n", 1)[1].split()) for p in section.parts)
        whole = " ".join(section.text.split("\n", 1)[1].split())
        assert joined == whole, section.number


def test_a_long_section_asked_for_whole_lists_its_parts_instead():
    out = ref.read(["4.3.1"])
    assert out["sections"] == {}
    listed = out["in_parts"]["4.3.1"]
    assert listed[0].startswith("4.3.1-p1 (pp. 21-22)") and len(listed) == len(ref.sections()["4.3.1"].parts)
    assert "open the parts you need" in out["note"]


def test_too_much_at_once_is_held_back_and_says_so():
    every_part = list(ref.sections()["4.3.1"].parts)
    out = ref.read(every_part)
    assert sum(len(text) for text in out["sections"].values()) <= ref.MAX_CHARS
    assert out["not_included"].startswith("too long to send")


def test_the_contents_describe_each_part():
    toc = ref.table_of_contents()
    assert "4.3.1 On the Relationship" in toc and "(pp. 21-56," in toc
    assert "in 14 parts" in toc
    assert "4.1-p2 (pp. 3-5): Eqs. (4.1)-(4.4); cites Valanis (1971)" in toc
    assert "4.8-p1 (pp. 102-104): references 1-64" in toc


# ------------------------------------------------------------------ pages


def test_sections_carry_the_printed_pages_of_the_pdf():
    found = ref.sections()
    assert found["4.0"].pages == "p. 1"
    assert found["4.2.1"].pages == "pp. 16-18"
    assert found["4.4"].first_page == 70  # the professor's question set cites pp. 70-72
    assert found["4.6"].first_page == 86
    assert found["4.8"].last_page == 110


def test_every_printed_page_is_marked_once_in_order():
    pages = [int(n) for n in re.findall(r"^\[p\. (\d+)\]$", TEXT, re.M)]
    assert pages == list(range(1, 111))


def test_search_says_which_page_a_match_is_on():
    hit = ref.search("Figure 4. 20 Comparison between the predictions and test data")[0]
    assert hit["section"] == "4.5.5" and hit["page"] == 85


@pytest.mark.parametrize(
    "query, section",
    [
        ("second law of unified mechanics theory", "4.2.1"),
        ("third law", "4.2.2"),
        ("Galilean invariance", "4.7.5"),
        ("Coulomb friction coefficient", "4.5.2"),
        ("Planck w probability of a microstate misreported", "4.3.2"),
        ("Naderi fatigue fracture entropy", "4.1-p5"),
    ],
)
def test_search_finds_the_section_a_question_is_about(query, section):
    hits = ref.search(query)
    assert section in [h["section"] for h in hits[:2]], hits
    assert all(h["snippet"] for h in hits)


def test_search_for_nothing_in_the_chapter_finds_nothing():
    assert ref.search("zxqv") == []
