"""The traceability matrix names only functions and tests that exist, and covers every equation."""

import re
from pathlib import Path

import umt_beam

HERE = Path(__file__).parent
TEXT = (HERE.parent / "docs" / "umt_beam_traceability.md").read_text()


def rows(part):
    return [[c.strip() for c in line.strip("|").split("|")] for line in part.splitlines()
            if re.match(r"\| \d", line)]


def test_every_equation_of_both_documents_appears_once():
    jmps, spec = TEXT.split("## B. ")
    for part, last in ((jmps, 66), (spec, 27)):
        seen = []
        for row in rows(part):
            first, _, end = row[0].partition("-")
            seen += range(int(first), int(end or first) + 1)
        assert sorted(seen) == list(range(1, last + 1))


def test_the_matrix_names_functions_and_tests_that_exist():
    tests = "".join(p.read_text() for p in HERE.glob("test_umt_beam_*.py"))
    for part in TEXT.split("## B. "):
        for row in rows(part):
            assert len(row) == 5, row
            for name in re.findall(r"`([\w.]+)`", row[3]):
                thing = umt_beam
                for piece in name.split("."):
                    thing = getattr(thing, piece)
            for name in re.findall(r"`(\w+)`", row[4]):
                assert f"def {name}(" in tests, name
            if "Not implemented" == row[2][:15]:
                assert not row[3] and not row[4], row
            elif row[2].startswith("Implemented") or row[2].startswith("Reduced"):
                assert row[3] and row[4], row


def test_the_matrix_and_the_program_name_the_same_documents():
    for digest in umt_beam.MANUSCRIPTS.values():
        assert digest in TEXT
