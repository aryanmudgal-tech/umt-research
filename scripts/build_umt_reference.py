"""Build the agent's copy of Prof. Basaran's chapter on unified mechanics theory.

From the repository root:

    .venv-deploy/bin/python scripts/build_umt_reference.py

Converts reference_sources/Basaran-Chap4(3e).docx to Markdown with pandoc, so
the equations come through as LaTeX; puts every numbered section heading in the
one form the agent's reader splits on ('## 4.2.1 Title'); replaces each figure,
which the agent cannot see, with the written description kept in
reference_sources/chapter4_figures.json; and marks where each printed page of
reference_sources/Basaran-Chap4(3e).pdf begins ('[p. 59]'), so that answers can
cite pages as the professor does. The output, agent/reference/basaran_chapter4.md,
is committed: run this again only when the chapter or a description changes.

It also converts his standalone note on the finite element weak form,
reference_sources/FEAGemini.docx, to agent/reference/fea_note.md, numbering its
sections note-1, note-2, ... (Section 4.7 of the chapter is a shorter, later
version of the same derivation). The Lee & Basaran (2022) paper is not built
here: agent/reference/lee_basaran_2022.md was transcribed once from its PDF.

Needs pypandoc_binary and pypdf, which .venv-deploy has.
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "reference_sources" / "Basaran-Chap4(3e).docx"
PDF = REPO / "reference_sources" / "Basaran-Chap4(3e).pdf"
FIGURES = REPO / "reference_sources" / "chapter4_figures.json"
OUTPUT = REPO / "agent" / "reference" / "basaran_chapter4.md"
NOTE_SOURCE = REPO / "reference_sources" / "FEAGemini.docx"
NOTE_OUTPUT = REPO / "agent" / "reference" / "fea_note.md"

NOTE_HEADER = """# Note: Galilean-Invariant Derivation of the Finite Element Weak Form based on Unified Mechanics Theory

Prof. Cemal Basaran's standalone note (FEAGemini.docx), converted for the agent to
read. Section 4.7 of Chapter 4 is a shorter, later version of the same derivation;
where the two differ, both are his. Equations are LaTeX; the note has no equation
numbers and no page numbers, so cite its section titles.
"""

# '4.2.1. Second Law ...', '**4.4 Experimental ...**', '# 4.6.2 The ...', '**4. 5 Dynamic ...**'
NUMBERED = re.compile(
    r"^(?:#+\s*)?(?:\*\*)?\s*4\.\s?(\d+)(?:\.(\d+))?\.?\s+(?:\*\*)?\s*([A-Z].*?)\s*(?:\*\*)?\s*$"
)
IMAGE = re.compile(r'<img src="(?:\./)?media/(image\d+\.\w+)"[^>]*/>|!\[[^\]]*\]\((?:\./)?media/(image\d+\.\w+)\)')

HEADER = """# Chapter 4: Unified Mechanics Theory

Prof. Cemal Basaran's book on unified mechanics theory, Chapter 4 (3rd edition),
converted from his manuscript for the agent to read. Equations are LaTeX, with the
book's equation numbers. Figures are replaced by written descriptions, marked as
such: they describe what each figure shows and are not the author's words.

## 4.0 Introduction
"""


def figure_block(entry: dict) -> str:
    if entry["description"]:
        return (
            f"> *Figure {entry['figure']}, described in words (a description written from "
            f"the figure, not the author's text; values read off the plot are approximate):* "
            f"{entry['description']}"
        )
    return (
        f"> *Figure {entry['figure']}: an image that could not be described; its caption "
        "and the surrounding text say what it shows.*"
    )


def tidy(markdown: str, figures: dict) -> str:
    markdown = markdown.replace("$``$", "")  # empty equations in the manuscript
    markdown = re.sub(r"\$`(.+?)`\$", r"$\1$", markdown, flags=re.S)  # GitHub's $`x`$ to plain $x$
    seen = []

    def replace_image(match):
        name = match.group(1) or match.group(2)
        seen.append(name)
        return figure_block(figures[name])

    markdown = IMAGE.sub(replace_image, markdown)
    missing = sorted(set(k for k in figures if not k.startswith("_")) - set(seen))
    if missing:
        sys.exit(f"figures described but not found in the chapter: {missing}")

    lines = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped in ("<figure>", "</figure>"):
            continue
        heading = NUMBERED.match(stripped) if len(stripped) < 300 and "\\times" not in stripped else None
        if heading:
            major, minor, title = heading.groups()
            number = f"4.{major}" + (f".{minor}" if minor else "")
            lines.append(f"## {number} {title.strip('* ').rstrip('.')}")
        elif stripped.startswith("#"):
            lines.append(f"**{stripped.lstrip('# ').strip()}**")  # an unnumbered sub-heading
        else:
            lines.append(line)
    body = "\n".join(lines)
    # the manuscript opens with 'Chapter 4' and the title on lines of their own
    body = re.sub(r"\A\s*Chapter 4\s*\n+\s*Unified Mechanics Theory\s*\n", "", body)
    return HEADER + "\n" + body.strip() + "\n"


_MATH = re.compile(r"\$\$.*?\$\$|\$[^$]*\$", re.S)
_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"}


def words(text: str) -> list:
    """Lower-case words of text, equations left out, as both sources share them."""
    for ligature, letters in _LIGATURES.items():
        text = text.replace(ligature, letters)
    return re.findall(r"[a-z]{2,}", _MATH.sub(" ", text).lower())


def mark_pages(markdown: str, pages: list) -> str:
    """Put '[p. N]' before the first line that starts on each printed page.

    A line is placed on the first page, from the last one placed, whose text
    holds a run of seven of its words; lines with too few words, mostly
    equations, keep the page before them. The pages only ever move forward, and
    a short heading right before a page's first line is moved onto that page.
    """
    page_text = [" ".join(words(page)) for page in pages]
    current, out = 1, ["[p. 1]"]
    for line in markdown.splitlines():
        found = None
        tokens = words(line)
        for start in (0, 8, 16):
            key = " ".join(tokens[start : start + 7])
            if len(key.split()) < 7:
                break
            for page in range(current, min(current + 4, len(pages)) + 1):
                if key in page_text[page - 1]:
                    found = page
                    break
            if found:
                break
        if found and found > current:
            # a heading just before the first line of a page opens that page
            at = len(out)
            while at > 0 and not out[at - 1].strip():
                at -= 1
            if at > 0 and out[at - 1].startswith(("## ", "**")) and len(words(out[at - 1])) < 7:
                at -= 1
            else:
                at = len(out)
            out.insert(at, f"[p. {found}]")
            current = found
        out.append(line)
    return "\n".join(out)


def page_of(markdown: str, needle: str) -> int:
    """The page marked before the first line containing needle."""
    page = 1
    for line in markdown.splitlines():
        marker = re.fullmatch(r"\[p\. (\d+)\]", line.strip())
        if marker:
            page = int(marker.group(1))
        elif needle in line:
            return page
    raise ValueError(f"{needle!r} is not in the chapter")


# Places the printed PDF puts on known pages: if the page marks drift, the build stops.
PAGE_ANCHORS = {
    "## 4.2 Laws of Unified Mechanics Theory": 16,
    "**Figure 4 3**": 15,
    "## 4.4 Experimental Verification Example": 70,
    "**Figure 4. 15**": 81,
    "**Figure 4. 20**": 85,
    "## 4.6 Rigorous Lagrangian Derivation": 86,
}


def build_note(pypandoc) -> str:
    """The FEA note as Markdown, its headings numbered note-1, note-2, ..."""
    markdown = pypandoc.convert_file(str(NOTE_SOURCE), "gfm+tex_math_dollars", extra_args=["--wrap=none"])
    markdown = markdown.replace("$``$", "")
    markdown = re.sub(r"\$`(.+?)`\$", r"$\1$", markdown, flags=re.S)
    lines, count = [], 0
    for line in markdown.splitlines():
        stripped = line.strip()
        title = stripped.lstrip("#").strip().strip("*").strip()
        # a real heading is short words only; a heading-styled sentence of the body is not
        if stripped.startswith("#") and "$" not in title and "**" not in title and len(title.split()) <= 9 and not title.endswith((",", " by")):
            count += 1
            lines.append(f"## note-{count} {title}")
        elif stripped.startswith("#"):
            lines.append(stripped.lstrip("#").strip())  # body text in a heading style
        else:
            lines.append(line)
    return NOTE_HEADER + "\n" + "\n".join(lines).strip() + "\n"


def main() -> int:
    import pypandoc

    figures = json.loads(FIGURES.read_text())
    from pypdf import PdfReader

    markdown = pypandoc.convert_file(str(SOURCE), "gfm+tex_math_dollars", extra_args=["--wrap=none"])
    pages = [page.extract_text() or "" for page in PdfReader(str(PDF)).pages]
    tidied = tidy(markdown, figures)
    header, body = tidied.split("## 4.0 Introduction\n", 1)
    built = header + "## 4.0 Introduction\n" + mark_pages(body, pages) + "\n"
    wrong = {needle: (page_of(built, needle), page) for needle, page in PAGE_ANCHORS.items()
             if page_of(built, needle) != page}
    if wrong:
        sys.exit(f"page marks drifted (found, expected): {wrong}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(built)
    headings = re.findall(r"^## (4\.\S+) ", OUTPUT.read_text(), re.M)
    print(f"wrote {OUTPUT.relative_to(REPO)}: {len(headings)} sections ({', '.join(headings)})")
    NOTE_OUTPUT.write_text(build_note(pypandoc))
    notes = re.findall(r"^## (note-\d+) (.*)$", NOTE_OUTPUT.read_text(), re.M)
    print(f"wrote {NOTE_OUTPUT.relative_to(REPO)}: " + "; ".join(f"{n} {t}" for n, t in notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
