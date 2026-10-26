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
    assert len(described) == 14  # Figures 4.1, 4.2 and 4.4-4.14, with 4.5 in two parts
    assert sorted(not_described, key=lambda f: float(f[2:])) == [
        "4.3", "4.15", "4.16", "4.17", "4.18", "4.19", "4.20"
    ]
    # each description says it is a description, not the author's text
    assert TEXT.count("a description written from the figure, not the author's text") == 14


def test_the_table_of_contents_lists_every_section_with_its_length():
    toc = ref.table_of_contents()
    assert len(toc.splitlines()) == len(EXPECTED)
    assert "4.2.1 Second Law of Unified Mechanics Theory (" in toc
    assert "  4.2.1" in toc and not toc.startswith(" ")  # subsections indented


def test_reading_returns_the_sections_asked_for():
    out = ref.read(["4.2.1", "§4.2.2"])
    assert list(out["sections"]) == ["4.2.1", "4.2.2"]
    assert out["sections"]["4.2.1"].startswith("## 4.2.1 Second Law")


def test_an_unknown_section_lists_the_real_ones():
    out = ref.read(["4.9"])
    assert "no section 4.9" in out["error"]
    assert out["sections"] == EXPECTED


def test_a_request_too_long_for_one_answer_is_cut_and_says_so():
    longest = max(ref.sections().values(), key=lambda s: len(s.text))
    assert len(longest.text) > ref.MAX_CHARS  # the Boltzmann translation in 4.3.1
    out = ref.read([longest.number])
    assert len(out["sections"][longest.number]) <= ref.MAX_CHARS + 200
    assert "section cut here" in out["sections"][longest.number]
    both = ref.read([longest.number, "4.2.1"])
    assert "4.2.1" in both["not_included"]


@pytest.mark.parametrize(
    "query, section",
    [
        ("second law of unified mechanics theory", "4.2.1"),
        ("third law", "4.2.2"),
        ("Galilean invariance", "4.7.5"),
        ("Coulomb friction coefficient", "4.5.2"),
    ],
)
def test_search_finds_the_section_a_question_is_about(query, section):
    hits = ref.search(query)
    assert section in [h["section"] for h in hits[:2]], hits
    assert all(h["snippet"] for h in hits)


def test_search_for_nothing_in_the_chapter_finds_nothing():
    assert ref.search("zxqv") == []
