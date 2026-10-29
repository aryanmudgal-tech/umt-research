"""Offline tests for the agent deployed on Agent Platform (beam_agent/).

The pipeline is faked, so these test the wiring around it: the brief reaches
the pipeline untouched, the report reaches the user word for word without a
model call, two analyses never overlap, and the deployment stays on the cheap
settings. No API calls.
"""

import asyncio
import json
import sys
import threading
import time
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace

import pytest
from google.adk.models.llm_request import LlmRequest
from google.genai import types

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from agent.run_phase1 import RunOutcome  # noqa: E402
from beam_agent import agent as beam  # noqa: E402

AGENT_DIR = REPO_ROOT / "beam_agent"
REPORT = (REPO_ROOT / "evals" / "fixtures" / "report_soil_pass.md").read_text()
GATE = {"passed": True, "checks": [{"name": "equation_equilibrium", "status": "pass", "passed": True, "detail": ""}]}
VERDICT = {"refuted": False, "checks": [], "reasoning": "", "model": "m"}


def fake_pipeline(seen=None):
    def run_pipeline(brief, out_dir):
        if seen is not None:
            seen.append(brief)
        report = Path(out_dir) / "report.md"
        report.write_text(REPORT)
        return RunOutcome(code=0, passed=True, lines=[], report_path=report, gate=GATE, verdict=VERDICT)

    return run_pipeline


def context(**state):
    return SimpleNamespace(state=dict(state))


def run(coro):
    return asyncio.run(coro)


# ------------------------------------------------------------- the agent


def test_the_agent_has_its_report_and_reading_tools_and_the_hand_over():
    assert beam.root_agent.name == "umt_beam_engineer"
    names = sorted(tool.__name__ for tool in beam.root_agent.tools)
    assert names == ["analyze_brief", "calculate", "read_umt_reference", "search_umt_reference", "show_full_report"]
    assert beam.root_agent.before_model_callback is beam.hand_over_report


def test_the_instruction_is_handed_over_as_written():
    # given as a function, so ADK does not read the braces in the chapter's
    # LaTeX titles as {name} templates to fill from session state
    assert callable(beam.root_agent.instruction)
    assert beam.root_agent.instruction() == beam.INSTRUCTION
    assert r"$\left( \mathbf{\Phi} \right)$" in beam.INSTRUCTION


def test_the_instruction_carries_the_contents_of_all_three_documents_and_the_rule_on_memory():
    assert "Never answer a question about UMT from memory" in beam.INSTRUCTION
    assert "4.2.1 Second Law of Unified Mechanics Theory (" in beam.INSTRUCTION
    assert "4.7.8 Multi-Scale Matching and TSI Evolution (" in beam.INSTRUCTION
    assert "paper-3.7 Comparison between different entropy generation mechanisms (p. 8, " in beam.INSTRUCTION
    assert "note-4 Finite Element Discretization (" in beam.INSTRUCTION


def test_the_instruction_carries_the_rules_for_answering_from_the_documents():
    rules = beam.INSTRUCTION
    for rule in (
        "Never state what a document says about something you have not read in this conversation",
        "Say which document an answer comes from",
        "Keep the source's strength of claim",
        "Never invent assumptions, reasons, conditions or numbers the documents do not give",
        "is a choice for that example",
        "never combine values from different figures",
        "check that every term has the same units",
        "Where a document's notation departs from standard usage",
        "Section 4.7 of the chapter is a shorter, later version of the FEA note's derivation",
    ):
        assert rule in rules, rule
    # the contents carry the parts of long sections, the printed pages and how to cite each document
    assert "4.3.1-p1 (pp. 21-22)" in rules and "Section 4.2.1, p. 16" in rules
    assert '"Lee & Basaran (2022), Eq. (30), Section 3.7, p. 8"' in rules


def test_the_reading_tools_give_the_chapters_second_law_and_the_papers_tsi():
    out = beam.read_umt_reference(["4.2.1", "paper-3.7"])
    assert "(4.35)" in out["sections"]["4.2.1"] and "$$ (30)" in out["sections"]["paper-3.7"]
    assert beam.search_umt_reference("second law of unified mechanics theory")["results"][0]["section"] == "4.2.1"
    assert "error" in beam.read_umt_reference(["9.9"])


def test_the_instruction_allows_only_numbers_from_a_result_a_document_or_the_calculator():
    assert "Never state a number that did not come from an analysis result" in beam.INSTRUCTION
    assert "Do not compute, estimate, convert or round anything in your head" in beam.INSTRUCTION
    assert "EXACTLY as the user wrote it" in beam.INSTRUCTION


def test_the_calculator_tool_does_the_arithmetic():
    # the chapter quiz's spring: k (1 - Phi) u, Eq. (4.38)
    assert beam.calculate("200 * 0.01 * (1 - 0.25)")["value"] == 1.5
    assert "error" in beam.calculate("__import__('os')")


# --------------------------------------------------------- analyze_brief


def test_the_brief_reaches_the_pipeline_untouched(monkeypatch):
    seen = []
    monkeypatch.setattr(beam, "run_pipeline", fake_pipeline(seen))
    brief = "# 25 m beam on soil\n\nE = 30 GPa, k = 1.0e7 N/m^2 ...\n"
    out = run(beam.analyze_brief(brief, context()))
    assert seen == [brief]
    assert out["verified"] is True


def test_the_summary_and_the_full_report_are_kept_for_the_hand_over(monkeypatch):
    monkeypatch.setattr(beam, "run_pipeline", fake_pipeline())
    ctx = context()
    out = run(beam.analyze_brief("brief", ctx))
    assert ctx.state[beam.SUMMARY_KEY] == out["summary"]
    assert out["summary"].startswith("**Verified.**")
    assert "| Midspan deflection | 3.015 mm downward | x = 12.5 m |" in out["summary"]
    assert ctx.state[beam.REPORT_KEY] == REPORT


def test_a_pipeline_that_raises_gives_a_sentence_not_a_crash(monkeypatch):
    def broken(brief, out_dir):
        raise RuntimeError("all orchestrator models failed: 503 UNAVAILABLE")

    monkeypatch.setattr(beam, "run_pipeline", broken)
    ctx = context()
    out = run(beam.analyze_brief("brief", ctx))
    assert out["verified"] is False
    assert out["summary"].startswith("**The analysis stopped before it finished.**")
    assert "503 UNAVAILABLE" in out["summary"]
    assert ctx.state[beam.SUMMARY_KEY] == out["summary"]


def test_two_analyses_never_overlap(monkeypatch):
    lock = threading.Lock()
    running, most = [0], [0]

    def slow(brief, out_dir):
        with lock:
            running[0] += 1
            most[0] = max(most[0], running[0])
        time.sleep(0.2)
        with lock:
            running[0] -= 1
        return fake_pipeline()(brief, out_dir)

    monkeypatch.setattr(beam, "run_pipeline", slow)

    async def both():
        return await asyncio.gather(
            beam.analyze_brief("a", context()), beam.analyze_brief("b", context())
        )

    outs = run(both())
    assert [o["verified"] for o in outs] == [True, True]
    assert most[0] == 1


def test_show_full_report_says_whether_there_is_one():
    assert beam.show_full_report(context()) == {"available": False}
    assert beam.show_full_report(context(**{beam.REPORT_KEY: "R"})) == {"available": True}


# ------------------------------------------------------------- hand over


def request_after(name):
    response = types.FunctionResponse(name=name, response={"ok": True})
    return LlmRequest(contents=[types.Content(role="user", parts=[types.Part(function_response=response)])])


@pytest.mark.parametrize(
    "tool, key", [("analyze_brief", "beam_summary"), ("show_full_report", "beam_report")]
)
def test_after_a_report_tool_the_text_is_handed_over_without_a_model_call(tool, key):
    ctx = context(beam_summary="SUMMARY 3.015 mm", beam_report="FULL REPORT")
    response = beam.hand_over_report(callback_context=ctx, llm_request=request_after(tool))
    assert response is not None
    assert response.content.parts[0].text == ctx.state[key]


def test_an_ordinary_turn_goes_to_the_model():
    ctx = context(beam_summary="S", beam_report="R")
    question = LlmRequest(contents=[types.Content(role="user", parts=[types.Part(text="Why is the shear so high?")])])
    assert beam.hand_over_report(callback_context=ctx, llm_request=question) is None
    assert beam.hand_over_report(callback_context=ctx, llm_request=LlmRequest(contents=[])) is None


def test_with_no_report_yet_the_model_answers():
    ctx = context()
    assert beam.hand_over_report(callback_context=ctx, llm_request=request_after("show_full_report")) is None


# ------------------------------------------------------------ deployment


def test_the_deployment_stays_on_the_cheap_settings():
    config = json.loads((AGENT_DIR / ".agent_engine_config.json").read_text())
    # Agent Platform's default is one instance kept on all the time, at 4 CPUs
    assert config["min_instances"] == 0
    assert config["max_instances"] == 1
    assert config["resource_limits"] == {"cpu": "1", "memory": "2Gi"}
    assert config["extra_packages"] == ["../agent", "../tools"]


def test_the_deployed_solver_is_the_tested_solver():
    pins = {}
    for line in (AGENT_DIR / "requirements.txt").read_text().splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, pinned = line.split("==")
            pins[name.split("[")[0].lower()] = pinned
    for package in ("numpy", "scipy", "sympy", "mpmath", "PyNiteFEA", "google-genai", "google-api-core"):
        assert pins[package.lower()] == version(package), package


# ------------------------------------------------------------- LaTeX repair


def test_latex_commands_that_arrived_as_control_characters_are_put_back():
    # as in the first live answer that quoted the chapter
    garbled = "dt \right]_i  s = \x0crac{N_A}{m_s}  \\quad \text{(Eq. 4.233)}  \x08eta  \x0bec{u}  \x07lpha"
    assert beam.repair_latex(garbled) == (
        "dt \\right]_i  s = \\frac{N_A}{m_s}  \\quad \\text{(Eq. 4.233)}  \\beta  \\vec{u}  \\alpha"
    )


def test_ordinary_text_is_left_alone():
    text = "Line one\r\nLine two\n\tindented 3 items\n$$(1 - \\Phi) F dt = m dv$$"
    assert beam.repair_latex(text) == text


def test_the_repair_runs_on_every_reply_and_only_when_needed():
    from google.adk.models.llm_response import LlmResponse

    reply = LlmResponse(content=types.Content(role="model", parts=[types.Part(text="\x0crac{1}{2}")]))
    fixed = beam.repair_reply(callback_context=context(), llm_response=reply)
    assert fixed.content.parts[0].text == "\\frac{1}{2}"
    clean = LlmResponse(content=types.Content(role="model", parts=[types.Part(text="\\frac{1}{2}")]))
    assert beam.repair_reply(callback_context=context(), llm_response=clean) is None
    assert beam.root_agent.after_model_callback is beam.repair_reply


# ------------------------------------------------------- equations as text


def test_a_reply_reaches_the_playground_with_its_equations_as_text():
    # as in the professor's screenshot, where the LaTeX of Eq. (4.38) arrived raw
    from google.adk.models.llm_response import LlmResponse

    text = "Simplified form:\n\n$$F_{12} = F_{21} = \\lbrack k_{21}(1 - \\Phi)\\rbrack \\cdot u_{21} \\tag{4.38}$$"
    reply = LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))
    fixed = beam.repair_reply(callback_context=context(), llm_response=reply)
    assert fixed.content.parts[0].text == "Simplified form:\n\nF₁₂ = F₂₁ = [k₂₁(1 − Φ)] · u₂₁  (4.38)"


def test_a_handed_over_report_has_its_equations_as_text():
    ctx = context(beam_report="Governing equation:\n\n$$E I \\, v'''' + k \\, v = q$$\n\n| Midspan | 3.015 mm |")
    response = beam.hand_over_report(callback_context=ctx, llm_request=request_after("show_full_report"))
    assert response.content.parts[0].text == "Governing equation:\n\nE I v′′′′ + k v = q\n\n| Midspan | 3.015 mm |"
