"""Prof. Basaran's chapter on unified mechanics theory, read section by section.

The agent answers questions about UMT from this text, never from memory: asked
for the second law of UMT from memory, it wrote an entropy inequality, while the
chapter's law is (1 - Phi) F dt = m dv (Eq. 4.35). The chapter is about 45,000
words, so rather than carrying it in every message the agent sees its table of
contents and reads only what a question needs.

Sections longer than SPLIT_WORDS are opened in parts of about PART_WORDS, cut at
paragraph breaks: Section 4.3.1 alone is 16,600 words, and before the split the
agent received only its opening when it asked for it, and answered questions on
Boltzmann's paper from memory. Each part is listed with its pages, the equations
it holds and the authors it cites, so the agent can open the one it needs.

The text is agent/reference/basaran_chapter4.md, built from his manuscript by
scripts/build_umt_reference.py: every section starts with '## 4.x.y Title', and
'[p. N]' marks where printed page N of his PDF begins.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REFERENCE = Path(__file__).resolve().parent / "reference" / "basaran_chapter4.md"
_HEADING = re.compile(r"^## (4\.\d+(?:\.\d+)?) (.*)$", re.M)
_PAGE = re.compile(r"^\[p\. (\d+)\]\s*$", re.M)
# an equation's own number follows its closing $ or ``` (a mention elsewhere does not)
_EQUATION_LABEL = re.compile(r"(?:\$|```)\s*\((4\.\d+)[a-z]?\)")
_CITED = re.compile(r"\b([A-Z][a-zA-Z’'\-]+(?: et al\.?)?)\s*[\(\[,]?\s*(1[6-9]\d\d|20[0-3]\d)")
_WORD = re.compile(r"[a-z0-9]+")

SPLIT_WORDS = 1_800
PART_WORDS = 1_200
# more text than one tool answer should carry; the agent can ask again for more
MAX_CHARS = 60_000


@dataclass(frozen=True)
class Section:
    number: str  # "4.2.1", or "4.3.1-p3" for the third part of a long section
    title: str
    text: str  # heading line included
    first_page: int
    last_page: int
    parts: tuple = ()  # the numbers of its parts, when the section is opened in parts

    @property
    def words(self) -> int:
        return len(self.text.split())

    @property
    def pages(self) -> str:
        if self.first_page == self.last_page:
            return f"p. {self.first_page}"
        return f"pp. {self.first_page}-{self.last_page}"


def _page_at(text: str, offset: int, before: int) -> int:
    """The page in force at offset: the last '[p. N]' before it, else `before`."""
    marks = [int(m.group(1)) for m in _PAGE.finditer(text, 0, offset)]
    return marks[-1] if marks else before


def _last_page(body: str, first: int) -> int:
    marks = [int(m.group(1)) for m in _PAGE.finditer(body)]
    return max(marks) if marks else first


def _split(number: str, title: str, body: str, first: int) -> list:
    """The parts of a long section, cut at paragraph breaks."""
    chunks, current, size = [], [], 0
    for paragraph in re.split(r"\n\s*\n", body):
        current.append(paragraph)
        size += len(paragraph.split())
        if size >= PART_WORDS:
            chunks.append("\n\n".join(current))
            current, size = [], 0
    if current:
        if chunks and size < PART_WORDS // 3:  # a short tail joins the part before
            chunks[-1] += "\n\n" + "\n\n".join(current)
        else:
            chunks.append("\n\n".join(current))
    parts, page = [], first
    for i, chunk in enumerate(chunks, start=1):
        start = page
        # a chunk opening with a page mark starts on that page
        lead = _PAGE.match(chunk.strip())
        if lead:
            start = int(lead.group(1))
        end = _last_page(chunk, start)
        heading = f"## {number} {title} (part {i} of {len(chunks)}, {('p. ' + str(start)) if start == end else f'pp. {start}-{end}'})"
        parts.append(Section(f"{number}-p{i}", title, heading + "\n\n" + chunk.strip(), start, end))
        page = end
    return parts


@lru_cache(maxsize=4)
def _load(path: Path = REFERENCE):
    text = path.read_text()
    starts = list(_HEADING.finditer(text))
    sections, units = {}, {}
    for here, after in zip(starts, starts[1:] + [None]):
        end = after.start() if after else len(text)
        number, title = here.group(1), here.group(2).strip()
        whole = text[here.start() : end].strip()
        first = _page_at(text, here.start(), 1)
        last = _last_page(whole, first)
        body = whole.split("\n", 1)[1] if "\n" in whole else ""
        if len(whole.split()) > SPLIT_WORDS:
            parts = _split(number, title, body, first)
            for part in parts:
                units[part.number] = part
            sections[number] = Section(number, title, whole, first, last, tuple(p.number for p in parts))
        else:
            sections[number] = Section(number, title, whole, first, last)
            units[number] = sections[number]
    return sections, units


def sections(path: Path = REFERENCE) -> dict:
    """Every section of the chapter, by number ('4.2.1'), in the chapter's order."""
    return _load(path)[0]


def units(path: Path = REFERENCE) -> dict:
    """Everything that can be opened: short sections whole, long ones by part."""
    return _load(path)[1]


_NOT_AUTHORS = {"Eq", "Equation", "Figure", "Fig", "Table", "Section", "Breslau", "Ff", "Vol", "No"}


def _describe(part: Section) -> str:
    """What a part holds, for the contents: equations, authors cited, first sentence."""
    references = [int(n) for n in re.findall(r"^(\d+)\. ", part.text, re.M)]
    if len(references) > 10:  # a stretch of the reference list
        return f"references {references[0]}-{references[-1]}"
    bits = []
    labels = sorted({int(n.split(".")[1]) for n in _EQUATION_LABEL.findall(part.text)})
    if labels:
        low, high = f"4.{labels[0]}", f"4.{labels[-1]}"
        bits.append(f"Eqs. ({low})-({high})" if low != high else f"Eq. ({low})")
    cited, names = [], set()
    for name, year in _CITED.findall(part.text):
        name = re.sub(r"[’']s$", "", name)
        if len(name) > 2 and name not in _NOT_AUTHORS and name not in names:
            names.add(name)
            cited.append(f"{name} ({year})")
    if cited:
        bits.append("cites " + ", ".join(cited[:6]))
    for line in part.text.split("\n")[1:]:
        prose = re.sub(r"\$[^$]*\$", "", line).strip(" *>#")
        if not line.lstrip().startswith(("$", "```", "[p.")) and len(re.findall(r"[A-Za-z]{3,}", prose)) >= 6:
            bits.append(f'begins "{" ".join(prose.split()[:14])}..."')
            break
    return "; ".join(bits)


def table_of_contents(path: Path = REFERENCE) -> str:
    """One line per section (pages, length), and one per part of a long section."""
    found, opened = sections(path), units(path)
    lines = []
    for s in found.values():
        indent = "  " * (s.number.count(".") - 1)
        lines.append(f"{indent}{s.number} {s.title} ({s.pages}, {s.words:,} words)")
        if s.parts:
            lines.append(f"{indent}  in {len(s.parts)} parts, opened one by one:")
            for number in s.parts:
                part = opened[number]
                lines.append(f"{indent}    {number} ({part.pages}): {_describe(part)}")
    return "\n".join(lines)


def read(numbers, path: Path = REFERENCE) -> dict:
    """The text of the requested sections or parts, in the order asked, within MAX_CHARS.

    A long section asked for by its plain number comes back as the list of its
    parts, so that the caller opens the ones it needs. An unknown number is
    answered with the list of the real ones.
    """
    found, opened = sections(path), units(path)
    wanted = [str(n).strip().lstrip("§").rstrip(".") for n in numbers]
    unknown = [n for n in wanted if n not in opened and n not in found]
    if unknown:
        return {"error": f"no section {', '.join(unknown)} in the chapter", "sections": list(opened)}
    texts, used, cut, in_parts = {}, 0, [], {}
    for number in wanted:
        if number not in opened:  # a long section: say how it is split
            in_parts[number] = [
                f"{p} ({opened[p].pages}): {_describe(opened[p])}" for p in found[number].parts
            ]
            continue
        body = opened[number].text
        if used + len(body) > MAX_CHARS:
            cut.append(number)
            continue
        texts[number] = body
        used += len(body)
    out = {"sections": texts}
    if in_parts:
        out["in_parts"] = in_parts
        out["note"] = "these sections are long: open the parts you need by their numbers"
    if cut:
        out["not_included"] = f"too long to send with the others; ask for {', '.join(cut)} separately"
    return out


def _flat(text: str) -> str:
    """Lower-case words only: emphasis marks dropped, so **w**ahrscheinlichkeit is one word."""
    return " ".join(_WORD.findall(text.replace("*", "").lower()))


def search(query: str, limit: int = 5, path: Path = REFERENCE) -> list:
    """The sections or parts that discuss the query, best first, each with its page.

    Plain word matching, no model. A unit holding the whole phrase ranks first;
    then units holding more of the query's words; then those where the words
    are densest, so that a short section on the topic beats a long one that
    mentions it in passing.
    """
    tokens = _WORD.findall(query.replace("*", "").lower())
    words = [w for w in tokens if len(w) > 2] or tokens
    phrase = " ".join(tokens)
    scored = []
    for unit in units(path).values():
        body = unit.text.split("\n", 1)[1] if "\n" in unit.text else unit.text
        flat = _flat(body)
        counts = [flat.count(w) for w in words]
        if not any(counts):
            continue
        density = sum(counts) / max(len(flat.split()), 200)
        scored.append(((bool(phrase) and phrase in flat), sum(1 for c in counts if c), density, unit, body))
    scored.sort(key=lambda item: item[:3], reverse=True)
    results = []
    for has_phrase, distinct, density, unit, body in scored[:limit]:
        # where in the original text the match is, whatever formatting sits between its words
        pattern = r"[\W_]*".join(re.escape(w) for w in (tokens if has_phrase else words[:1]))
        hit = re.search(pattern, body.replace("*", ""), re.I) if pattern else None
        if hit is None:
            hit = min(
                (m for m in (re.search(re.escape(w), body, re.I) for w in words) if m),
                key=lambda m: m.start(),
                default=None,
            )
        at = hit.start() if hit else 0
        clean = body.replace("*", "")
        snippet = " ".join(clean[max(0, at - 150) : at + 250].split())
        results.append(
            {
                "section": unit.number,
                "title": unit.title,
                "page": _page_at(clean, at, unit.first_page),
                "words_matched": f"{distinct} of {len(words)}",
                "snippet": snippet,
            }
        )
    return results
