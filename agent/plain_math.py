"""LaTeX in a chat reply, rewritten as Unicode text that any page can show.

The Playground page the professor chats on renders markdown but not
mathematics: $$F_{12} = k_{21}(1 - \\Phi)u_{21}$$ reached him as raw LaTeX, with
the underscores of the subscripts read as italics. Each math span ($...$,
$$...$$, \\(...\\), \\[...\\] and ```math blocks) becomes plain text written with
Unicode symbols, F₁₂ = k₂₁(1 − Φ)u₂₁, and only the math is touched: the words
around it, and every number, stay as the model or the pipeline wrote them.

Fractions are written inline (a/b, with brackets where needed), sub- and
superscripts with Unicode's small digits and letters where every character has
one and as _x or ^(xy) where not, bold symbols in Unicode bold, and accents
(a dot for a time derivative, a bar, a tilde) as combining marks. An equation
number given by \\tag stays at the end in brackets.
"""

import re

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "varpi": "ϖ", "rho": "ρ",
    "varrho": "ϱ", "sigma": "σ", "varsigma": "ς", "tau": "τ", "upsilon": "υ", "phi": "ϕ",
    "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π",
    "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}

SYMBOLS = {
    "partial": "∂", "nabla": "∇", "infty": "∞", "cdot": "·", "times": "×", "div": "÷",
    "pm": "±", "mp": "∓", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠", "ne": "≠",
    "approx": "≈", "cong": "≅", "equiv": "≡", "sim": "∼", "simeq": "≃", "propto": "∝",
    "ll": "≪", "gg": "≫", "to": "→", "rightarrow": "→", "leftarrow": "←", "Rightarrow": "⇒",
    "Leftarrow": "⇐", "Longrightarrow": "⟹", "longrightarrow": "⟶", "leftrightarrow": "↔",
    "Leftrightarrow": "⇔", "iff": "⇔", "implies": "⟹", "mapsto": "↦",
    "int": "∫", "iint": "∬", "iiint": "∭", "oint": "∮", "sum": "∑", "prod": "∏",
    "ldots": "…", "cdots": "⋯", "dots": "…", "vdots": "⋮", "ddots": "⋱",
    "circ": "∘", "bullet": "•", "otimes": "⊗", "oplus": "⊕", "in": "∈", "notin": "∉",
    "subset": "⊂", "subseteq": "⊆", "cup": "∪", "cap": "∩", "forall": "∀", "exists": "∃",
    "prime": "′", "ell": "ℓ", "hbar": "ℏ", "degree": "°", "angle": "∠", "perp": "⊥",
    "parallel": "∥", "star": "⋆", "ast": "∗", "emptyset": "∅", "neg": "¬", "wedge": "∧",
    "vee": "∨", "langle": "⟨", "rangle": "⟩", "lbrack": "[", "rbrack": "]", "lbrace": "{",
    "rbrace": "}", "vert": "|", "lvert": "|", "rvert": "|", "Vert": "‖", "lVert": "‖",
    "rVert": "‖", "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉",
    "aleph": "ℵ", "Re": "ℜ", "Im": "ℑ", "therefore": "∴", "because": "∵",
}
SYMBOLS.update(GREEK)

# words set upright, as written
FUNCTIONS = {
    "exp", "ln", "log", "lg", "sin", "cos", "tan", "cot", "sec", "csc", "sinh", "cosh", "tanh",
    "coth", "arcsin", "arccos", "arctan", "det", "max", "min", "lim", "sup", "inf", "arg",
    "dim", "ker", "deg", "gcd", "Pr", "tr", "Tr", "sgn",
}

SPACES = {",": " ", ":": " ", ";": " ", "!": "", " ": " ", "quad": "\u2003", "qquad": "\u2003\u2003",
          "enspace": " ", "thinspace": " ", "medspace": " ", "thickspace": " ", "space": " "}

# commands that only size a delimiter or set a style, dropped
SIZING = {"left", "right", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr",
          "biggl", "biggr", "Biggl", "Biggr", "middle", "displaystyle", "textstyle",
          "scriptstyle", "limits", "nolimits", "nonumber", "notag", "label"}

ACCENTS = {"dot": "\u0307", "ddot": "\u0308", "dddot": "\u20db", "hat": "\u0302", "widehat": "\u0302",
           "tilde": "\u0303", "widetilde": "\u0303", "bar": "\u0304", "overline": "\u0305",
           "vec": "\u20d7", "acute": "\u0301", "grave": "\u0300", "breve": "\u0306",
           "check": "\u030c", "underline": "\u0332"}

TEXT_ARG = {"text", "textrm", "textit", "textbf", "mathrm", "mathit", "operatorname", "mbox",
            "textnormal", "mathsf", "texttt", "mathtt", "rm"}

_SUP = dict(zip("0123456789+-−=()niaeoxhklmpstjrbcdfguvwyzTAB*′βγδθφϕχ",
                "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱᵃᵉᵒˣʰᵏˡᵐᵖˢᵗʲʳᵇᶜᵈᶠᵍᵘᵛʷʸᶻᵀᴬᴮ*′ᵝᵞᵟᶿᵠᵠᵡ"))
_SUB = dict(zip("0123456789+-−=()aehijklmnoprstuvxβγρφϕχ",
                "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓᵦᵧᵨᵩᵩᵪ"))
# a script inside a script (the t₀ of an integral's limit) keeps its small form
_SUP.update({c: c for c in set(_SUP.values())})
_SUB.update({c: c for c in set(_SUB.values())})


def _styled(base: int, lower: int, greek_upper: int = 0, greek_lower: int = 0) -> dict:
    out = {chr(ord("A") + i): chr(base + i) for i in range(26)}
    out.update({chr(ord("a") + i): chr(lower + i) for i in range(26)})
    if greek_upper:
        out.update({chr(0x391 + i): chr(greek_upper + i) for i in range(25) if i != 17})
        out.update({chr(0x3B1 + i): chr(greek_lower + i) for i in range(25)})
    return out


_BOLD = _styled(0x1D400, 0x1D41A, 0x1D6A8, 0x1D6C2)
_BOLD.update({str(d): chr(0x1D7CE + d) for d in range(10)})
_BOLD.update({"ϵ": "𝛜", "ϕ": "𝛟", "ϑ": "𝛝", "ϱ": "𝛠", "ϖ": "𝛡"})
_SCRIPT = _styled(0x1D49C, 0x1D4B6)
_SCRIPT.update({"B": "ℬ", "E": "ℰ", "F": "ℱ", "H": "ℋ", "I": "ℐ", "L": "ℒ", "M": "ℳ", "R": "ℛ",
                "e": "ℯ", "g": "ℊ", "o": "ℴ"})
_DOUBLE = _styled(0x1D538, 0x1D552)
_DOUBLE.update({"C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ"})
_STYLES = {"mathbf": _BOLD, "boldsymbol": _BOLD, "bm": _BOLD, "pmb": _BOLD, "mathbfit": _BOLD,
           "mathcal": _SCRIPT, "mathscr": _SCRIPT, "mathbb": _DOUBLE}

_FRACTIONS = {("1", "2"): "½", ("1", "3"): "⅓", ("2", "3"): "⅔", ("1", "4"): "¼", ("3", "4"): "¾",
              ("1", "5"): "⅕", ("1", "6"): "⅙", ("1", "8"): "⅛"}

_RELATIONS = set("=<>≤≥≠≈≅≡∼≃∝≪≫→←⇒⇐⟹⟶↔⇔↦∈∉⊂⊆")

# as in LaTeX, the spaces after a command's name only end the name: \Delta S is ΔS
_TOKEN = re.compile(r"\\([A-Za-z]+)\s*|\\(.)|(\s+)|(.)", re.S)


class _Parser:
    def __init__(self, latex: str):
        self.tokens = []
        for m in _TOKEN.finditer(latex):
            if m.group(1):
                self.tokens.append(("cmd", m.group(1)))
            elif m.group(2) is not None:
                self.tokens.append(("cmd", m.group(2)))
            elif m.group(3):
                self.tokens.append(("space", " "))
            else:
                self.tokens.append(("char", m.group(4)))
        self.i = 0
        self.environments = []

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else (None, None)

    def take(self):
        token = self.peek()
        self.i += 1
        return token

    def skip_space(self):
        while self.peek()[0] == "space":
            self.i += 1

    def group_text(self) -> str:
        """The raw characters of a {...} argument, for \\begin{...} and \\text{...}."""
        self.skip_space()
        if self.peek() != ("char", "{"):
            kind, value = self.take()
            return value or ""
        self.take()
        depth, out = 1, []
        while self.i < len(self.tokens):
            kind, value = self.take()
            if (kind, value) == ("char", "{"):
                depth += 1
            elif (kind, value) == ("char", "}"):
                depth -= 1
                if depth == 0:
                    break
            out.append(value if kind != "cmd" else ("\\" + value))
        return "".join(out)

    def sequence(self, stop=("}",)) -> str:
        out = []
        while self.i < len(self.tokens):
            kind, value = self.peek()
            if kind == "char" and value in stop:
                break
            out.append(self.atom_with_scripts())
        return "".join(out)

    def argument(self) -> str:
        """One argument: a {...} group, or the next single token."""
        self.skip_space()
        kind, value = self.peek()
        if kind is None:
            return ""
        if (kind, value) == ("char", "{"):
            self.take()
            inner = self.sequence()
            self.take()  # the closing brace
            return inner
        return self.atom()

    def atom_with_scripts(self) -> str:
        base = self.atom()
        sub = sup = None
        while True:
            # a script may follow a space: k_{21} ^{2}
            save = self.i
            self.skip_space()
            kind, value = self.peek()
            if kind == "char" and value in ("_", "^"):
                self.take()
                script = self.argument().strip()
                if value == "_":
                    sub = script if sub is None else sub + script
                else:
                    sup = script if sup is None else sup + script
                continue
            self.i = save
            break
        if sub is not None:
            base += _script(sub, _SUB, "_")
        if sup is not None:
            base += _script(sup, _SUP, "^")
        return base

    def atom(self) -> str:
        kind, value = self.take()
        if kind is None:
            return ""
        if kind == "space":
            return " "
        if kind == "char":
            if value == "{":
                inner = self.sequence()
                self.take()
                return inner
            if value == "&":  # a column break: wide in a matrix, so 1 & -1 does not read as 1 − 1
                return "\u2003" if self.matrix() else " "
            if value == "-":
                return "−"
            if value == "~":
                return " "
            if value == "\\":  # a stray backslash at the very end
                return ""
            if value == "'":
                return "′"
            if value in _RELATIONS:
                return f" {value} "
            return value
        return self.command(value)

    def matrix(self) -> bool:
        return bool(self.environments) and (self.environments[-1].endswith("matrix") or self.environments[-1] == "array")

    def command(self, name: str) -> str:
        if name == "\\":  # a line break
            return ";" if self.matrix() else "\n"
        if name in SPACES:
            return SPACES[name]
        if name in ("mspace", "hspace", "vspace", "kern", "mkern", "hskip"):
            self.group_text()
            return " "
        if name in SIZING:
            if name in ("label",):
                self.group_text()
            return ""
        if name in ("frac", "dfrac", "tfrac", "cfrac"):
            return _fraction(self.argument(), self.argument())
        if name == "sqrt":
            self.skip_space()
            root = ""
            if self.peek() == ("char", "["):
                self.take()
                root = self.sequence(stop=("]",))
                self.take()
            inner = self.argument()
            mark = {"3": "∛", "4": "∜"}.get(root.strip(), _script(root, _SUP, "^") + "√" if root else "√")
            return mark + _bracket(inner)
        if name in ACCENTS:
            inner = self.argument()
            mark = ACCENTS[name]
            if len(inner) == 1:
                return inner + mark
            if name in ("overline", "bar", "widetilde", "widehat", "underline"):
                return "".join(c + mark if not c.isspace() else c for c in inner)
            return f"({inner}){mark}"
        if name in _STYLES:
            table = _STYLES[name]
            return "".join(table.get(c, c) for c in self.argument())
        if name in TEXT_ARG:
            return _plain_text(self.group_text()) if name != "rm" else ""
        if name in ("boxed", "fbox", "mathop", "mathbin", "mathrel", "mathord", "underbrace", "overbrace"):
            return self.argument()
        if name == "tag":
            return "\u2003\u2003(" + _plain_text(self.group_text()) + ")"
        if name == "begin":
            env = self.group_text().strip("*")
            self.environments.append(env)
            if env in ("array", "tabular"):
                self.group_text()  # the column layout
            return {"pmatrix": "(", "bmatrix": "[", "Bmatrix": "{", "vmatrix": "|", "Vmatrix": "‖",
                    "cases": "{ "}.get(env, "")
        if name == "end":
            env = self.group_text().strip("*")
            if self.environments:
                self.environments.pop()
            return {"pmatrix": ")", "bmatrix": "]", "Bmatrix": "}", "vmatrix": "|", "Vmatrix": "‖"}.get(env, "")
        if name in FUNCTIONS:  # ln W, but ln(x) and max_i
            kind, value = self.peek()
            joined = kind == "char" and value in "([{^_" or kind == "cmd" and value in SIZING | {"lbrack", "lbrace"}
            return " " + name + ("" if joined or kind is None else " ")  # d ln Γ, not dln Γ
        if name in SYMBOLS:
            symbol = SYMBOLS[name]
            return f" {symbol} " if symbol in _RELATIONS else symbol
        if len(name) == 1 and not name.isalpha():  # \{ \} \% \$ \# \& \_ \|
            return {"|": "‖"}.get(name, name)
        return name  # an unknown command: its name is the best guess at what it shows


def _plain_text(raw: str) -> str:
    """The words of a \\text{...} argument, any $math$ inside it converted."""
    return re.sub(r"\$([^$]*)\$", lambda m: to_unicode(m.group(1)), raw).replace("\\", "")


def _simple(text: str) -> bool:
    """True when text reads as one unit next to a slash: x, 2, k₂₁, dU₂₁, N!"""
    text = text.strip()
    if not text:
        return True
    if re.search(r"[\s+−\-=/·×,:∫∑]", text):
        return False
    depth = 0
    for c in text:  # a bracket that closes before the end means two things side by side
        depth += c in "([{"
        depth -= c in ")]}"
    return depth == 0 or (text[0] in "([{" and text[-1] in ")]}")


def _wrapped(text: str) -> bool:
    """True when the whole text sits inside one pair of brackets: (1 − Φ), [a + b]."""
    if len(text) < 2 or text[0] not in "([{" or text[-1] not in ")]}":
        return False
    depth = 0
    for n, c in enumerate(text):
        depth += c in "([{"
        depth -= c in ")]}"
        if depth == 0 and n < len(text) - 1:
            return False
    return True


def _bracket(text: str) -> str:
    """Text ready to stand next to a slash or a root sign, bracketed only if it needs it."""
    text = text.strip()
    return text if _simple(text) or _wrapped(text) else f"({text})"


def _factors(text: str) -> int:
    """How many letters multiply in a term once its scripts are set aside: ρT is 2, τ_eq is 1."""
    bare = re.sub(r"[_^]\(?\x03[^\x04]*\x04\)?", "", text)
    return sum(1 for c in bare if c.isalpha() and c not in "".join(_SUB.values()) + "".join(_SUP.values()))


def _fraction(top: str, bottom: str) -> str:
    """a/b, with brackets where a reader could misjudge what is over what.

    Marked with \x01...\x02 so that a fraction followed directly by another
    factor can be bracketed whole once the rest of the expression is known.
    """
    top, bottom = top.strip(), bottom.strip()
    if (top, bottom) in _FRACTIONS:
        return _FRACTIONS[(top, bottom)]
    under = _bracket(bottom)
    differential = re.match(r"[d∂δΔ]", bottom) and _factors(bottom) <= 2
    if under == bottom and _factors(bottom) > 1 and not differential:  # ρT, not dx
        under = f"({bottom})"
    return f"\x01{_bracket(top)}/{under}\x02"


def _close_fractions(text: str) -> str:
    """Bracket a fraction when a factor follows it directly: ((Tₙ − T₀)/τ)Δt."""
    inner = re.compile(r"\x01([^\x01\x02]*)\x02")
    # what follows: a factor straight after, or a function after a space (… /mₛ ln w)
    factor = re.compile(rf"\x01|{_OPERAND_START}| (?:{'|'.join(sorted(FUNCTIONS))})\b")
    while "\x01" in text:
        text = inner.sub(lambda m: f"({m.group(1)})" if factor.match(text, m.end()) else m.group(1), text)
    return text


def _script(text: str, table: dict, mark: str) -> str:
    text = re.sub(r"[\s\x03\x04]+", "", text)  # a script within a script is written out with it
    if not text:
        return ""
    if all(c in table for c in text):
        return "".join(table[c] for c in text)
    # \x03...\x04 marks a written-out script: no spaces are put inside it later,
    # and one is put after it when a letter follows, so N_A k_B does not run together
    if len(text) == 1 or (mark == "_" and re.fullmatch(r"[A-Za-z0-9]+", text)):
        return f"{mark}\x03{text}\x04"
    return f"{mark}(\x03{text}\x04)"


def to_unicode(latex: str) -> str:
    """One LaTeX expression as Unicode text."""
    parser = _Parser(latex)
    out = []
    while parser.i < len(parser.tokens):
        out.append(parser.sequence(stop=()))
        if parser.i < len(parser.tokens):  # an unmatched closing brace
            parser.take()
    text = _close_fractions("".join(out))
    lines = [re.sub(r"[ \t]{2,}", " ", line).strip() for line in text.split("\n")]
    text = "\n".join(line for line in lines if line)
    text = re.sub(r"([(\[{])[ \t]+", r"\1", text)
    text = re.sub(r"[ \t]+([)\]}])", r"\1", text)
    text = re.sub(r"[ \t\u2003]+;", ";", text)
    text = re.sub(r"[ \t]+(?=\u2003)|(?<=\u2003)[ \t]+", "", text)
    text = re.sub(r"\x04(?=[^\W_])", "\x04 ", text)
    # a binary minus, plus or product gets spaces; a sign (after a bracket or an =) does not;
    # nothing inside a written-out script (\x03...\x04) is touched
    pieces = re.split(r"(\x03[^\x04]*\x04)", text)
    text = "".join(piece[1:-1] if piece.startswith("\x03") else _BINARY.sub(r" \1 ", piece) for piece in pieces)
    return re.sub(r"[\x01-\x04]", "", text)


_OPERAND_END = r"[\w)\]}′!*\u0300-\u036f\u20d0-\u20ff]"
_OPERAND_START = r"[\w(\[{√∫∑∏∂∇½⅓⅔¼¾⅕⅙⅛∛∜|‖]"
_BINARY = re.compile(rf"(?<={_OPERAND_END})[ \t]*([+−±∓·×])[ \t]*(?={_OPERAND_START})")


def _escape(text: str) -> str:
    """Keep markdown from reading the converted math as emphasis, code or table cells."""
    return re.sub(r"([*_`|~\\])", r"\\\1", text)


_MATH = re.compile(
    r"\$\$(?P<display>.+?)\$\$"
    r"|\\\[(?P<bracket>.+?)\\\]"
    r"|\\\((?P<paren>.+?)\\\)"
    # pandoc's rule for $...$: no space just inside the dollars, no digit just after
    r"|(?<![\\$\w])\$(?P<inline>[^\s$](?:[^$\n]*?[^\s$\\])?)\$(?![\d$])",
    re.S,
)
_CODE = re.compile(r"(```.*?```|`[^`\n]+`)", re.S)
_MATH_FENCE = re.compile(r"```[ \t]*math[ \t]*\n(.*?)```", re.S)


def render(text: str) -> str:
    """A markdown reply with every math span rewritten as Unicode text; code left alone."""
    pieces = _CODE.split(text)
    for n, piece in enumerate(pieces):
        if n % 2 == 0:  # outside code
            pieces[n] = _MATH.sub(_replace, piece)
        elif _MATH_FENCE.fullmatch(piece):  # a ```math block is an equation, not code
            pieces[n] = _display(to_unicode(_MATH_FENCE.fullmatch(piece).group(1)))
    return "".join(pieces)


def _replace(match) -> str:
    kind = match.lastgroup
    converted = to_unicode(match.group(kind))
    if kind == "inline" or kind == "paren":
        return _escape(converted.replace("\n", " "))
    return _display(converted)


def _display(converted: str) -> str:
    """A displayed equation, its lines kept apart by markdown hard breaks."""
    return "  \n".join(_escape(line) for line in converted.split("\n"))
