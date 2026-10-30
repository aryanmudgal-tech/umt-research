"""Offline tests for writing LaTeX as Unicode text (agent/plain_math.py).

The Playground page the professor reads does not typeset mathematics, so the
agent's equations are rewritten as text before they reach him. The tests hold
the rewrite to the equations he was sent as raw LaTeX, to every equation in the
three documents the agent quotes from, and to the beam report. No API calls.
"""

import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from agent import plain_math as pm  # noqa: E402

REFERENCE = REPO_ROOT / "agent" / "reference"


@pytest.mark.parametrize(
    "latex, text",
    [
        # the two equations of the professor's screenshot, as the agent wrote them
        (
            r"F_{12} = \ F_{21} = \frac{dU_{21}}{du_{21}} = \ \frac{d}{du_{21}}\ \left\lbrack"
            r" {\frac{1}{2}k}_{21}\left\lbrack 1 - \Phi\right\rbrack u_{21}^{2} \right\rbrack \tag{4.37}",
            "F₁₂ = F₂₁ = dU₂₁/du₂₁ = d/du₂₁ [½k₂₁[1 − Φ]u₂₁²]\u2003\u2003(4.37)",
        ),
        (
            r"F_{12} = F_{21} = \lbrack k_{21}(1 - \Phi)\rbrack \cdot u_{21} \tag{4.38}",
            "F₁₂ = F₂₁ = [k₂₁(1 − Φ)] · u₂₁\u2003\u2003(4.38)",
        ),
        (r"(1 - \Phi)\ F\ dt\  = \ mdv", "(1 − Φ) F dt = mdv"),
        (r"\Phi=1-e^{-m_s\Delta s/R}", "Φ = 1 − e^(−mₛΔs/R)"),
        # Lee & Basaran (2022), Eq. (30): the denominator ρT is bracketed
        (
            r"\phi = \phi_{cr}\left(1 - \exp\left(\frac{-m_s\int_{t_0}^{t}\phi f_v"
            r"\frac{\sigma^{\mu}:\dot\varepsilon^{\mu}_{P}}{\rho T}\,dt}{R}\right)\right)",
            "ϕ = ϕ_cr(1 − exp((−mₛ∫ₜ₀ᵗϕfᵥ(σ^μ:ε̇_P^μ)/(ρT) dt)/R))",
        ),
        # the FEA note's equation of motion: bold matrices, dots for time derivatives
        (
            r"\mathbf{M}\ddot{\mathbf{d}} + \mathbf{C}_{c}\dot{\mathbf{d}} + \mathbf{K}_{k}\mathbf{d} = \mathbf{f}_{\mathrm{ext}}",
            "𝐌𝐝̈ + 𝐂_c 𝐝̇ + 𝐊ₖ𝐝 = 𝐟ₑₓₜ",
        ),
        (r"S_c = k_B \ln\left(\frac{N!}{(N-n)!\,n!}\right)", "S_c = k_B ln(N!/((N − n)! n!))"),
        (r"s=\frac{N_Ak_B}{m_s}\ln w", "s = (N_A k_B/mₛ) ln w"),
        (r"\phi_{cr} = \frac{\phi}{\text{Factor of safety}}", "ϕ_cr = ϕ/(Factor of safety)"),
        (r"\begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix}", "[1\u2003−1; −1\u20031]"),
    ],
)
def test_equations_read_as_text(latex, text):
    assert pm.to_unicode(latex) == text


def test_a_fraction_followed_by_a_factor_is_bracketed_whole():
    out = pm.to_unicode(r"T_{n+1} = T_n - \frac{T_n - T_0}{\tau_{eq}}\Delta t")
    assert out == "Tₙ₊₁ = Tₙ − ((Tₙ − T₀)/τ_eq)Δt"


def test_a_sign_is_not_spaced_like_a_minus():
    assert pm.to_unicode(r"a = -b + (-c)") == "a = −b + (−c)"
    assert pm.to_unicode(r"\varepsilon_{P,n+1}") == "ε_(P,n+1)"  # a subscript stays compact


# ------------------------------------------------------------------- replies


def test_a_reply_has_its_math_rewritten_and_its_words_left_alone():
    reply = (
        "Where $U_{21}$ is the strain energy and $\\Phi$ the TSI:\n\n"
        "$$F_{12} = k_{21}(1 - \\Phi)u_{21} \\tag{4.38}$$\n\n"
        "(Eq. (4.38), Section 4.2.2, p. 18)"
    )
    assert pm.render(reply) == (
        "Where U₂₁ is the strain energy and Φ the TSI:\n\n"
        "F₁₂ = k₂₁(1 − Φ)u₂₁\u2003\u2003(4.38)\n\n"
        "(Eq. (4.38), Section 4.2.2, p. 18)"
    )


def test_markdown_characters_in_the_math_are_escaped():
    # without the escapes, the underscores of φ_cr and m_s would turn the text between them italic
    assert pm.render(r"$\phi_{cr}$ and $m_{sJ}$ and $Q^{*}$") == r"ϕ\_cr and m\_sJ and Q\*"


def test_dollar_amounts_code_and_plain_text_are_left_alone():
    text = "It costs $20 to $40 a month. Use `$x_1$` here.\n\n```\n$$a_b$$\n```"
    assert pm.render(text) == text


def test_other_math_delimiters_are_rewritten_too():
    assert pm.render(r"\(k_{21}\) and \[u_{21}^{2}\]") == "k₂₁ and u₂₁²"
    assert pm.render("```math\n\\Phi_k = 1 - e^{-x}\n```") == "Φₖ = 1 − e⁻ˣ"


def test_a_multi_line_equation_keeps_its_lines_apart():
    out = pm.render("$$\\begin{aligned} a &= b \\\\ c &= d \\end{aligned}$$")
    assert out == "a = b  \nc = d"


def test_the_beam_report_comes_out_with_no_latex_left():
    report = (REPO_ROOT / "evals" / "fixtures" / "report_soil_pass.md").read_text()
    out = pm.render(report)
    assert "$" not in out
    assert not re.search(r"\\(frac|left|right|mathrm|text)\b", out)
    # every line outside the math, the results tables among them, comes through unchanged
    marked = pm._MATH.sub("\x00", report)  # each equation, however many lines, becomes one mark
    plain = [line for line in marked.splitlines() if line.strip() and "\x00" not in line]
    assert plain and all(line in out.splitlines() for line in plain)


# ---------------------------------------------------------------- documents


def _math_spans():
    for name in ("basaran_chapter4.md", "lee_basaran_2022.md", "fea_note.md", "fem_formulation.md"):
        text = (REFERENCE / name).read_text()
        for groups in re.findall(r"```[ \t]*math[ \t]*\n(.*?)```|\$\$(.*?)\$\$|\$([^$\n]+?)\$", text, re.S):
            yield next(g for g in groups if g)


def test_every_equation_in_the_four_documents_converts_cleanly():
    spans = list(_math_spans())
    assert len(spans) > 1_900
    for latex in spans:
        out = pm.to_unicode(latex)
        assert "\\" not in out, (latex, out)
        assert not re.search(r"[\x00-\x08]", out), (latex, out)
        # no LaTeX command comes out as its bare name (\epsilon as "epsilon")
        for word in re.findall(r"[A-Za-z]{3,}", out):
            if word not in pm.FUNCTIONS and re.search(r"\\" + word + r"(?![A-Za-z])", latex):
                assert re.search(r"\\(?:text|mathrm|operatorname|mathit)\{[^}]*" + word, latex), (latex, out)
