"""Build the agent's copy of Prof. Basaran's chapter on unified mechanics theory.

From the repository root:

    .venv-deploy/bin/python scripts/build_umt_reference.py

Converts reference_sources/Basaran-Chap4(3e).docx to Markdown with pandoc, so
the equations come through as LaTeX; puts every numbered section heading in the
one form the agent's reader splits on ('## 4.2.1 Title'); and replaces each
figure, which the agent cannot see, with the written description kept in
reference_sources/chapter4_figures.json. The output,
agent/reference/basaran_chapter4.md, is committed: run this again only when the
chapter or a description changes. Needs pypandoc_binary, which .venv-deploy has.
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "reference_sources" / "Basaran-Chap4(3e).docx"
FIGURES = REPO / "reference_sources" / "chapter4_figures.json"
OUTPUT = REPO / "agent" / "reference" / "basaran_chapter4.md"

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
            f"the figure, not the author's text):* {entry['description']}"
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


def main() -> int:
    import pypandoc

    figures = json.loads(FIGURES.read_text())
    markdown = pypandoc.convert_file(str(SOURCE), "gfm+tex_math_dollars", extra_args=["--wrap=none"])
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(tidy(markdown, figures))
    headings = re.findall(r"^## (4\.\S+) ", OUTPUT.read_text(), re.M)
    print(f"wrote {OUTPUT.relative_to(REPO)}: {len(headings)} sections ({', '.join(headings)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
