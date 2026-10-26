"""Prof. Basaran's chapter on unified mechanics theory, read section by section.

The agent answers questions about UMT from this text, never from memory: asked
for the second law of UMT from memory, it wrote an entropy inequality, while the
chapter's law is (1 - Phi) F dt = m dv (Eq. 4.35). The chapter is about 45,000
words, so rather than carrying it in every message the agent sees its table of
contents and reads only the sections a question needs.

The text is agent/reference/basaran_chapter4.md, built from his manuscript by
scripts/build_umt_reference.py; every section starts with '## 4.x.y Title'.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REFERENCE = Path(__file__).resolve().parent / "reference" / "basaran_chapter4.md"
_HEADING = re.compile(r"^## (4\.\d+(?:\.\d+)?) (.*)$", re.M)
_WORD = re.compile(r"[a-z0-9]+")

# more text than one tool answer should carry; the agent can ask again for more
MAX_CHARS = 60_000


@dataclass(frozen=True)
class Section:
    number: str
    title: str
    text: str  # the whole section, its heading line included

    @property
    def words(self) -> int:
        return len(self.text.split())


@lru_cache(maxsize=4)
def sections(path: Path = REFERENCE) -> dict:
    """Every section of the chapter, by number ('4.2.1'), in the chapter's order."""
    text = path.read_text()
    starts = list(_HEADING.finditer(text))
    found = {}
    for here, after in zip(starts, starts[1:] + [None]):
        body = text[here.start() : after.start() if after else len(text)].strip()
        found[here.group(1)] = Section(here.group(1), here.group(2).strip(), body)
    return found


def table_of_contents(path: Path = REFERENCE) -> str:
    """One line per section: number, title and length, for the agent's instruction."""
    lines = []
    for s in sections(path).values():
        depth = s.number.count(".") - 1
        lines.append(f"{'  ' * depth}{s.number} {s.title} ({s.words:,} words)")
    return "\n".join(lines)


def read(numbers, path: Path = REFERENCE) -> dict:
    """The text of the requested sections, in the order asked, within MAX_CHARS.

    An unknown number is answered with the list of the ones that exist, so the
    caller can correct itself instead of guessing what the chapter says.
    """
    available = sections(path)
    wanted = [str(n).strip().lstrip("§").rstrip(".") for n in numbers]
    unknown = [n for n in wanted if n not in available]
    if unknown:
        return {"error": f"no section {', '.join(unknown)} in the chapter", "sections": list(available)}
    texts, used, cut = {}, 0, []
    for number in wanted:
        body = available[number].text
        if used + len(body) > MAX_CHARS:
            room = MAX_CHARS - used
            if room < 2_000:
                cut.append(number)
                continue
            body = body[:room] + "\n\n[... section cut here; ask for it again on its own to read the rest]"
        texts[number] = body
        used += len(body)
    out = {"sections": texts}
    if cut:
        out["not_included"] = f"too long to send with the others; ask for {', '.join(cut)} separately"
    return out


def search(query: str, limit: int = 5, path: Path = REFERENCE) -> list:
    """Sections that mention the words of the query, best first, with a snippet each.

    Plain word matching, no model: a section scores one point per occurrence of
    each query word, and a section holding the whole phrase ranks above all others.
    """
    words = [w for w in _WORD.findall(query.lower()) if len(w) > 2] or _WORD.findall(query.lower())
    phrase = " ".join(_WORD.findall(query.lower()))
    scored = []
    for s in sections(path).values():
        flat = " ".join(_WORD.findall(s.text.lower()))
        score = sum(flat.count(w) for w in words)
        has_phrase = bool(phrase) and phrase in flat
        if score:
            scored.append((has_phrase, score, s))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    results = []
    for has_phrase, score, s in scored[:limit]:
        lower = s.text.lower()
        at = lower.find(query.lower()) if has_phrase else min(
            (lower.find(w) for w in words if lower.find(w) >= 0), default=0
        )
        start = max(0, at - 150)
        snippet = " ".join(s.text[start : at + 250].split())
        results.append({"section": s.number, "title": s.title, "matches": score, "snippet": snippet})
    return results
