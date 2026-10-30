"""Offline tests for reading Prof. Basaran's writing on UMT (agent/umt_reference.py).

The agent answers UMT questions from these texts - his book chapter, Lee &
Basaran (2022), his FEA note and the Galilean-invariant finite element
formulation - so the tests hold each text to its source: every section present,
the laws and equations as printed, and every figure either described or marked
as not described. No API calls.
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


# ------------------------------------------------- the paper and the note

PAPER = ref.PAPER.read_text()
PAPER_SECTIONS = [
    "paper-abstract", "paper-1", "paper-2", "paper-3", "paper-3.1", "paper-3.2", "paper-3.3",
    "paper-3.4", "paper-3.5", "paper-3.6", "paper-3.6.1", "paper-3.7", "paper-4", "paper-5",
    "paper-back", "paper-refs",
]


def test_every_section_of_the_paper_is_there_in_order():
    assert list(ref.sections(ref.PAPER)) == PAPER_SECTIONS
    assert ref.sections(ref.PAPER)["paper-3.6.1"].title == "Calculating entropy due to micro-plasticity"


def test_every_page_of_the_paper_is_marked_once_in_order():
    pages = [int(n) for n in re.findall(r"^\[p\. (\d+)\]$", PAPER, re.M)]
    assert pages == list(range(1, 13))
    assert ref.sections(ref.PAPER)["paper-3.7"].pages == "p. 8"


def test_every_equation_of_the_paper_is_there_once_in_order():
    assert [int(n) for n in re.findall(r"\$\$ \((\d+)\)$", PAPER, re.M)] == list(range(1, 34))


def test_the_minus_signs_the_pdf_text_drops_are_in_the_equations():
    # the PDF's text layer prints (1 - phi) as "(1  phi)" and 10^-13 as "10  13"
    assert re.search(r"\d  +\d|\(1  ", PAPER) is None
    assert r"(1 - \phi)F\,dt = d(mv)$$ (3)" in PAPER
    assert r"\phi = \phi_{cr}\left[1 - \exp\left(-\Delta s\frac{m_s}{R}\right)\right]$$ (5)" in PAPER
    assert r"\exp\left(\frac{-m_s\int_{t_0}^{t}\phi f_v\frac{\sigma^{\mu}:\dot\varepsilon^{\mu}_{P}}{\rho T}" in PAPER
    assert r"C_{v,\,398K} = 2.35\times10^{-13}" in PAPER
    assert r"\Delta S_T = -\int_{t_0}^{t}" in PAPER


def test_the_papers_figures_are_described_and_its_tables_given():
    described = re.findall(r"^> \*Fig\. (\d+), described in words", PAPER, re.M)
    assert [int(n) for n in described] == list(range(1, 18))
    assert PAPER.count("a description written from the figure, not the authors' text") == 17
    for table in ("**Table 1.**", "**Table 2.**", "**Table 3.**"):
        assert table in PAPER
    assert "| Microscopic yield stress | 260 MPa |" in PAPER


def test_the_note_has_its_sections_and_no_page_numbers():
    note = ref.sections(ref.NOTE)
    assert list(note) == [f"note-{n}" for n in range(1, 10)]
    assert all(s.first_page == 0 and s.pages == "" for s in note.values())
    assert note["note-4"].title == "Finite Element Discretization"


FORMULATION = ref.FORMULATION.read_text()


def test_every_section_of_the_formulation_is_there_in_order():
    found = ref.sections(ref.FORMULATION)
    assert list(found) == [f"fem-{n}" for n in range(12)] + ["fem-final", "fem-refs"]
    assert found["fem-6"].title == "Finite-element discretization"
    assert found["fem-6"].pages == "pp. 4-5"
    assert found["fem-11"].title == "Friction against an external support requires relative velocity"


def test_every_page_of_the_formulation_is_marked_once_in_order():
    assert [int(n) for n in re.findall(r"^\[p\. (\d+)\]\s*$", FORMULATION, re.M)] == list(range(1, 11))


def test_every_equation_of_the_formulation_is_there_once_in_order():
    assert [int(n) for n in re.findall(r"\$\$\s*\((\d{1,2})\)", FORMULATION)] == list(range(1, 22))


@pytest.mark.parametrize(
    "number, printed",
    [
        (1, r"\mathcal{L}_{\text{cons}} = \frac{1}{2}\rho_0 |\dot{\mathbf{u}}|^2 - (1 - \Phi_k) W_0(\boldsymbol{\epsilon})"),
        (7, r"\rho_0 \ddot{\mathbf{u}} = \mathrm{Div}_0\, \boldsymbol{\sigma}_{\text{tot}} + \mathbf{b}_0"),
        (9, r"\mathbf{M} = \int_{\Omega_0} \rho_0 \mathbf{N}^T \mathbf{N}\, dV_0"),
        (11, r"\mathbf{K}_k = \int_{\Omega_0} \mathbf{B}^T g_k \mathbf{C}_0 \mathbf{B}\, dV_0"),
        (14, r"\mathbf{M}\ddot{\mathbf{d}} + \mathbf{f}_{\text{elastic}} + \mathbf{f}_{\text{diss}} = \mathbf{f}_{\text{ext}}"),
        (21, r"\dot{\Phi}_c = \frac{\alpha}{\rho_0}(1 - \Phi_c)^2 \Sigma^{\text{ref}}_{\text{micro},0}"),
    ],
)
def test_the_central_equations_of_the_formulation_are_as_printed(number, printed):
    line = next(l for l in FORMULATION.splitlines() if l.rstrip().endswith(f"$$ ({number})"))
    assert printed in line


def test_the_formulation_says_the_mass_is_not_degraded_and_keeps_section_11():
    assert "The physical mass matrix $\\mathbf{M}$ is not multiplied by $1 - \\Phi_c$." in FORMULATION
    assert "internal material damping must not resist uniform rigid translation" in FORMULATION
    assert "Friction against an external support" in FORMULATION
    assert "must not be added a second time" in FORMULATION


@pytest.mark.parametrize(
    "value, source",
    [
        (0.05585, "Lee & Basaran (2022), Table 1, p. 4"),  # printed as 55.85 g/mol
        (210e9, "Lee & Basaran (2022), Table 2, p. 7"),  # printed as 210000 MPa
        (7894.0, "Paper 161, Table 2"),
        (0.1, "Lee & Basaran (2022), Section 3.6"),  # printed as 10%
        (8.314, "Chapter 4, Section 4.4, p. 70"),
        (55.84e-3, "Chapter 4, Table 4.1, p. 81"),
    ],
)
def test_a_value_cited_to_a_document_is_found_there_whatever_its_unit(value, source):
    assert ref.cited_value_is_printed(value, source) is True


@pytest.mark.parametrize(
    "value, source",
    [
        (0.05585, "Chapter 4, Table 4.1, p. 81"),  # the chapter prints 55.84: seen in a live answer
        (8.3145, "Chapter 4, Section 4.4, p. 70"),  # the chapter prints 8.314: seen in the same answer
        (123.456, "Lee & Basaran (2022), Table 2, p. 7"),
    ],
)
def test_a_value_a_document_does_not_print_is_caught(value, source):
    assert ref.cited_value_is_printed(value, source) is False


@pytest.mark.parametrize("source", ["assumed by the user", "the request", "not from the documents", "a handbook"])
def test_a_source_that_names_no_document_cannot_be_checked(source):
    assert ref.cited_value_is_printed(100.0, source) is None


def test_the_contents_cover_all_four_documents_and_how_to_cite_each():
    toc = ref.table_of_contents()
    blocks = toc.split("\n\n")
    assert len(blocks) == 4
    assert blocks[0].startswith("Prof. Basaran's book chapter") and 'Section 4.2.1, p. 16"' in blocks[0]
    assert blocks[1].startswith("Lee & Basaran (2022), Predicting high cycle fatigue life")
    assert "paper-3.7 Comparison between different entropy generation mechanisms (p. 8, " in blocks[1]
    assert "  paper-3.1 Configurational" in blocks[1] and "    paper-3.6.1 Calculating" in blocks[1]
    assert "Eqs. (31)-(33)" in blocks[1]
    assert blocks[2].startswith("Prof. Basaran's note") and "cite its section titles" in blocks[2]
    assert "note-4 Finite Element Discretization (" in blocks[2] and "p." not in blocks[2].split("\n", 1)[1]
    assert blocks[3].startswith("Galilean-invariant UMT finite-element formulation")
    assert 'cite as "Formulation, Eq. (14), Section 6, p. 5"' in blocks[3]
    assert "fem-6 Finite-element discretization (pp. 4-5, " in blocks[3]


def test_reading_takes_sections_from_any_document():
    out = ref.read(["paper-3.7", "note-4", "4.2.1", "fem-7"])
    assert list(out["sections"]) == ["paper-3.7", "note-4", "4.2.1", "fem-7"]
    assert "$$ (30)" in out["sections"]["paper-3.7"]
    assert "$$ (17)" in out["sections"]["fem-7"]
    assert "paper-3.7" in ref.read(["3.7"])["sections"]  # the error lists the real numbers


@pytest.mark.parametrize(
    "query, section",
    [
        ("volume fraction of micro-defects", "paper-3.6"),
        ("DP600 material parameters", "paper-3.6.1"),
        ("order of magnitude of each entropy generation mechanism", "paper-3.7"),
        ("two-node element", "note-9"),
        ("sliding block contact interface", "fem-11"),
        ("uniform rigid translation", "fem-8"),
    ],
)
def test_search_finds_the_paper_the_note_and_the_formulation(query, section):
    # the note, Section 4.7 and the formulation repeat each other's words, so they rank together
    assert section in [h["section"] for h in ref.search(query)[:3]]


def test_search_results_name_their_document_and_page():
    hit = ref.search("DP600 material parameters")[0]
    assert hit["document"] == "Lee & Basaran (2022)" and hit["page"] == 7
    note_hit = next(h for h in ref.search("two-node element") if h["section"] == "note-9")
    assert note_hit["document"] == "FEA note" and "page" not in note_hit
