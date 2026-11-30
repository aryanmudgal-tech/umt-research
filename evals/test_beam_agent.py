"""Offline tests for the agent deployed on Agent Platform (beam_agent/).

The solver has its own tests (evals/test_umt_*.py), so these test the wiring
around it: the agent has no tool but the UMT solver, the documents and the
calculator; the solver's report reaches the user word for word without a model
call; a description the solver cannot read goes back to the model; two solutions
never overlap; and the deployment ships nothing of the old beam pipeline and
stays on the cheap settings. No API calls.
"""

import asyncio
import importlib.util
import json
import subprocess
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

from beam_agent import agent as beam  # noqa: E402

AGENT_DIR = REPO_ROOT / "beam_agent"
SPEC = importlib.util.spec_from_file_location("agent_platform_deploy", REPO_ROOT / "deploy" / "agent_platform.py")
deploy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deploy)
BEAM = {
    "title": "DP600 bar",
    "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064},
    "material": {"E": 210e9, "nu": 0.3, "density": 7894},
    "supports": "simply supported",
    "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}],
    "analysis": {"type": "static"},
}


@pytest.fixture(autouse=True)
def nothing_solved_yet():
    """Each test starts with no solutions kept from another."""
    beam._SOLVED.clear()
    yield
    beam._SOLVED.clear()


@pytest.fixture(autouse=True)
def no_drive_owner(monkeypatch):
    """No test reaches Google Drive: without a fake one, the pictures go to the (faked) bucket."""
    def not_set_up(title, saved):
        raise beam.drive_graphs.NotSetUp("no Drive owner in the tests")

    monkeypatch.setattr(beam.drive_graphs, "save", not_set_up)


def context(**state):
    return SimpleNamespace(state=dict(state))


def run(coro):
    return asyncio.run(coro)


# ------------------------------------------------------------- the agent


def test_the_agent_has_only_the_umt_solver_its_code_the_documents_and_the_calculator():
    assert beam.root_agent.name == "umt_beam_engineer"
    names = sorted(tool.__name__ for tool in beam.root_agent.tools)
    assert names == ["calculate", "open_drive_file", "open_drive_folder", "plot_code", "plot_pictures",
                     "read_umt_reference", "search_umt_reference", "show_code", "solve_umt"]
    assert beam.root_agent.before_model_callback is beam.hand_over_report


def test_the_old_beam_pipeline_is_gone_from_the_agent():
    source = (AGENT_DIR / "agent.py").read_text()
    for gone in ("run_pipeline", "analyze_brief", "show_full_report", "chat_report", "tools.fem", "Galerkin"):
        assert gone not in source, gone


@pytest.mark.parametrize("word", ["Euler", "Bernoulli", "Timoshenko", "ACI", "reinforc", "concrete", "cost analysis"])
def test_the_instruction_offers_no_other_mechanics(word):
    rules = beam.INSTRUCTION.split("Contents of the four documents")[0]
    assert word not in rules


def test_the_instruction_forbids_other_mechanics_and_keeps_what_the_documents_say():
    rules = beam.INSTRUCTION
    assert "ALL MECHANICS HERE IS UNIFIED MECHANICS THEORY" in rules
    assert "Do not use, write out or offer Newtonian mechanics" in rules
    assert "report what the document says" in rules


def test_the_instruction_has_the_professors_standing_choices():
    assert "Phi_c = 0 and sigma_v0 = 0" in beam.INSTRUCTION
    assert "simply supported" in beam.INSTRUCTION


def test_the_instruction_says_to_read_the_values_before_solving():
    # the gap that had an analysis refuse "take the values from Paper 161"
    assert "Read the values from the documents first" in beam.INSTRUCTION
    assert "Do not ask for a value a document gives" in beam.INSTRUCTION
    assert '"sources"' in beam.INSTRUCTION
    assert "only if you read that value there in this conversation" in beam.INSTRUCTION


def test_the_agent_models_a_beam_in_3d_unless_asked_for_2d():
    rules = beam.INSTRUCTION
    assert '"model": always "3d" for a round bar, rectangular bar or pipe, unless the user asks for "2d"' in rules
    examples = [json.loads(line) for line in rules.splitlines() if line.startswith('{"title"')]
    assert [example["model"] for example in examples] == ["3d", "3d"]


def test_the_agent_knows_a_pipe_and_models_it_in_3d():
    rules = beam.INSTRUCTION
    assert '{"type": "pipe", "length": L, "outer_diameter": D, "thickness": t}' in rules
    assert '"model": always "3d" for a round bar, rectangular bar or pipe' in rules
    assert '"wall" those through its wall' in rules and '"inner surface" and "outer surface"' in rules


def test_the_instruction_never_passes_itself_off_as_his_documents():
    # a live answer quoted the instruction's own sentence about beams as "Formulation, Section 6, p. 4"
    rules = beam.INSTRUCTION
    assert "These instructions are not one of his documents" in rules
    assert "never present a sentence of these instructions as his words" in rules


def test_the_agent_makes_an_sn_curve_on_a_specimen_in_uniform_stress():
    rules = beam.INSTRUCTION
    assert "STRESS AMPLITUDE AGAINST CYCLES" in rules and '"type": "sn_curve"' in rules
    assert '{"type": "bar", "length": L, "area": A} in "1d"' in rules and "no \"loads\"" in rules
    assert "read off Fig. 17, which are approximate" in rules


def test_a_question_about_a_result_is_answered_from_its_notes_without_solving_again():
    assert "answer in a few sentences from the notes of its report or of its pictures" in beam.INSTRUCTION


def test_the_agent_makes_the_entropy_of_vacancies_and_never_scales_it():
    rules = beam.INSTRUCTION
    assert "ENTROPY OF VACANCIES AGAINST TEMPERATURE" in rules and '"type": "vacancy_entropy"' in rules
    assert "no shape, supports or loads" in rules and "never scale the curve to match" in rules


def test_an_axial_specimen_in_3d_is_never_held_as_a_cantilever():
    # live, a held end gave 358 MPa under a nominal 300 and a failed finer mesh
    assert 'takes "supports": "axial", never "cantilever"' in beam.INSTRUCTION
    assert '"axial" (a specimen pulled along its axis, its section free to contract)' in beam.INSTRUCTION


def test_the_agent_leaves_the_choice_of_reading_to_the_professor():
    # live, the agent told him as a fact that Lee & Basaran (2022) uses reading B
    rules = beam.INSTRUCTION
    assert "Do not say which reading Lee & Basaran (2022) uses" in rules and "the choice is his" in rules


def test_the_worked_examples_in_the_instruction_solve():
    # a broken example would teach the model the wrong form
    examples = [json.loads(line) for line in beam.INSTRUCTION.splitlines() if line.startswith('{"title"')]
    assert len(examples) == 2
    for example in examples:
        assert beam.problem.solve(example)["passed"] is True


def test_the_instruction_shows_how_to_describe_a_problem():
    for words in ('"shape"', '"round bar"', '"analysis"', '"fatigue"', '"parameters"'):
        assert words in beam.INSTRUCTION, words


def test_the_instruction_is_handed_over_as_written():
    # given as a function, so ADK does not read the braces in the chapter's
    # LaTeX titles as {name} templates to fill from session state
    assert callable(beam.root_agent.instruction)
    assert beam.root_agent.instruction() == beam.INSTRUCTION
    assert r"$\left( \mathbf{\Phi} \right)$" in beam.INSTRUCTION


def test_the_instruction_carries_the_contents_of_all_four_documents_and_the_rule_on_memory():
    assert "Never answer a question about UMT from memory" in beam.INSTRUCTION
    assert "4.2.1 Second Law of Unified Mechanics Theory (" in beam.INSTRUCTION
    assert "4.7.8 Multi-Scale Matching and TSI Evolution (" in beam.INSTRUCTION
    assert "paper-3.7 Comparison between different entropy generation mechanisms (p. 8, " in beam.INSTRUCTION
    assert "note-4 Finite Element Discretization (" in beam.INSTRUCTION
    assert "fem-6 Finite-element discretization (pp. 4-5, " in beam.INSTRUCTION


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
        "the formulation (sections fem-N) gives the same derivation with numbered equations",
    ):
        assert rule in rules, rule
    # the contents carry the parts of long sections, the printed pages and how to cite each document
    assert "4.3.1-p1 (pp. 21-22)" in rules and "Section 4.2.1, p. 16" in rules
    assert '"Lee & Basaran (2022), Eq. (30), Section 3.7, p. 8"' in rules
    assert '"Formulation, Eq. (14), Section 6, p. 5"' in rules


def test_the_reading_tools_give_the_chapters_second_law_and_the_papers_tsi():
    out = beam.read_umt_reference(["4.2.1", "paper-3.7"])
    assert "(4.35)" in out["sections"]["4.2.1"] and "$$ (30)" in out["sections"]["paper-3.7"]
    assert beam.search_umt_reference("second law of unified mechanics theory")["results"][0]["section"] == "4.2.1"
    assert "error" in beam.read_umt_reference(["9.9"])


def test_the_instruction_allows_only_numbers_from_a_result_a_document_or_the_calculator():
    assert "Never state a number that did not come from a solution" in beam.INSTRUCTION
    assert "Do not compute, estimate, convert or round anything in your head" in beam.INSTRUCTION


def test_the_calculator_tool_does_the_arithmetic():
    # the chapter quiz's spring: k (1 - Phi) u, Eq. (4.38)
    assert beam.calculate("200 * 0.01 * (1 - 0.25)")["value"] == 1.5
    assert "error" in beam.calculate("__import__('os')")


# ------------------------------------------------------------- the solver


def test_a_description_reaches_the_solver_and_its_report_comes_back():
    out = run(beam.solve_umt(json.dumps(BEAM)))
    assert out["passed"] is True
    assert "Formulation, Eq. (14)" in out["report"] and "0.03" in out["report"]


def test_a_description_the_solver_cannot_read_comes_back_for_the_model_to_correct():
    out = run(beam.solve_umt(json.dumps({**BEAM, "supports": "welded"})))
    assert "welded" in out["error"] and "report" not in out


def test_a_value_the_cited_document_does_not_print_goes_back_to_the_model():
    # as in a live answer, where m_s = 0.05585 was cited to the chapter, which prints 55.84
    described = {**BEAM, "parameters": {"ms": 0.05585}, "sources": {"ms": "Chapter 4, Table 4.1, p. 81"}}
    out = run(beam.solve_umt(json.dumps(described)))
    assert "report" not in out
    assert "ms = 0.05585" in out["error"] and "Chapter 4, Table 4.1, p. 81" in out["error"]


def test_a_value_the_cited_document_prints_is_solved():
    described = {**BEAM, "parameters": {"ms": 0.05585}, "sources": {"ms": "Lee & Basaran (2022), Table 1, p. 4"}}
    assert run(beam.solve_umt(json.dumps(described)))["passed"] is True


def test_a_value_not_from_the_documents_is_solved_if_it_says_so():
    described = {**BEAM, "parameters": {"R": 8.3145}, "sources": {"R": "not from the documents"}}
    assert run(beam.solve_umt(json.dumps(described)))["passed"] is True


def test_a_solver_that_raises_gives_a_sentence_not_a_crash(monkeypatch):
    def broken(problem):
        raise MemoryError("out of memory")

    monkeypatch.setattr(beam.problem, "solve", broken)
    out = run(beam.solve_umt("{}"))
    assert "out of memory" in out["error"]


def test_two_solutions_never_overlap(monkeypatch):
    lock = threading.Lock()
    running, most = [0], [0]

    def slow(problem):
        with lock:
            running[0] += 1
            most[0] = max(most[0], running[0])
        time.sleep(0.2)
        with lock:
            running[0] -= 1
        return {"passed": True, "report": "R"}

    monkeypatch.setattr(beam.problem, "solve", slow)

    async def both():
        return await asyncio.gather(beam.solve_umt("a"), beam.solve_umt("b"))

    assert [o["passed"] for o in run(both())] == [True, True]
    assert most[0] == 1


# ------------------------------------------------------------- the code


def test_the_model_is_told_what_code_was_shown_but_never_given_it():
    out = beam.show_code("all")
    assert out["asked"] == "all" and "tools/umt/fem.py" in out["files"]
    assert "def stiffness" not in json.dumps(out)


def test_a_part_of_the_code_that_does_not_exist_goes_back_to_the_model():
    out = beam.show_code("the meaning of life")
    assert "error" in out
    assert beam.hand_over_report(callback_context=context(), llm_request=request_after("show_code", out)) is None


@pytest.mark.parametrize("asked", ["all", "contents", "fem.py", "Eq. (11)", "Body.stiffness"])
def test_the_code_reaches_the_professor_character_for_character(asked):
    request = request_after("show_code", beam.show_code(asked))
    response = beam.hand_over_report(callback_context=context(), llm_request=request)
    assert response.content.parts[0].text == beam.source_code.show(asked)["text"]


def test_asked_to_write_code_the_professor_is_told_why_he_gets_the_tested_code():
    # a model-written note, tried live, called K_k a tangent stiffness weakened by Phi_c: only fixed words go out
    out = beam.show_code("Eq. (9)", instead_of_new_code=True)
    response = beam.hand_over_report(callback_context=context(), llm_request=request_after("show_code", out))
    assert response.content.parts[0].text == beam.INSTEAD_OF_NEW_CODE + "\n\n" + beam.source_code.show("Eq. (9)")["text"]


def test_the_model_cannot_write_anything_above_the_code():
    import inspect

    assert list(inspect.signature(beam.show_code).parameters) == ["part", "instead_of_new_code"]


def test_the_instruction_lists_what_each_part_of_the_code_computes():
    assert beam.source_code.GUIDE in beam.INSTRUCTION
    assert 'Use "contents" only when' in beam.INSTRUCTION


def test_the_instruction_hands_over_the_code_and_never_writes_any():
    rules = beam.INSTRUCTION
    assert "call show_code" in rules
    assert 'show_code with "all"' in rules
    assert "Never write, retype or change code yourself" in rules
    assert "instead_of_new_code" in rules


# ------------------------------------------------------------- plots and pictures


def test_asked_for_a_plot_the_professor_gets_the_drawing_code_and_his_problem_exactly():
    out = beam.plot_code(json.dumps(BEAM))
    assert out["files"] == ["scripts/plot_umt.py"]
    assert "def draw_map" not in json.dumps(out)  # the model is told what was shown, never given the code
    response = beam.hand_over_report(callback_context=context(), llm_request=request_after("plot_code", out))
    assert response.content.parts[0].text == beam.source_code.plot(json.dumps(BEAM))["text"]
    assert (REPO_ROOT / "scripts/plot_umt.py").read_text() in response.content.parts[0].text


@pytest.mark.parametrize("described, words", [
    ({**BEAM, "supports": "welded"}, "welded"),
    ({**BEAM, "analysis": {"type": "fatigue", "frequency": 30}}, "micro_yield"),
    ({**BEAM, "parameters": {"ms": 0.05585}, "sources": {"ms": "Chapter 4, Table 4.1, p. 81"}}, "not printed"),
])
def test_a_plot_of_a_problem_that_cannot_be_set_up_goes_back_to_the_model(described, words):
    out = beam.plot_code(json.dumps(described))
    assert words in out["error"]
    assert beam.hand_over_report(callback_context=context(), llm_request=request_after("plot_code", out)) is None


def test_asked_for_pictures_the_professor_gets_the_links_exactly(monkeypatch):
    saved = []
    monkeypatch.setattr(beam.plot_links, "_cloud_storage", lambda: lambda path, name: saved.append(name))
    out = run(beam.plot_pictures(json.dumps(BEAM)))
    assert out["passed"] is True and len(out["pictures"]) == len(saved) == 4
    response = beam.hand_over_report(callback_context=context(), llm_request=request_after("plot_pictures", out))
    assert response.content.parts[0].text == beam.plot_links.text(out)
    for name in saved:
        assert f"https://storage.cloud.google.com/{beam.plot_links.BUCKET}/{name}" in response.content.parts[0].text


def test_with_a_drive_owner_the_pictures_go_to_the_drive(monkeypatch):
    def kept(title, saved):
        return {"place": "drive", "account": "owner@example.com", "folder": "https://drive.google.com/drive/folders/f1",
                "pictures": [{"shows": shows, "link": f"https://drive.google.com/file/d/p{n}/view"}
                             for n, (shows, _) in enumerate(saved, 1)]}

    monkeypatch.setattr(beam.drive_graphs, "save", kept)
    out = run(beam.plot_pictures(json.dumps(BEAM)))
    assert out["place"] == "drive" and len(out["pictures"]) == 4
    response = beam.hand_over_report(callback_context=context(), llm_request=request_after("plot_pictures", out))
    assert "https://drive.google.com/drive/folders/f1" in response.content.parts[0].text


def test_a_plot_of_the_problem_just_solved_is_drawn_from_that_solution(monkeypatch):
    # in 3d a solution takes about a minute, and the plot was solving it all over again
    solved = []
    real = beam.problem.solve
    monkeypatch.setattr(beam.problem, "solve", lambda description: solved.append(1) or real(description))
    monkeypatch.setattr(beam.plot_links, "_cloud_storage", lambda: lambda path, name: None)
    run(beam.solve_umt(json.dumps(BEAM)))
    written_again = json.dumps({**BEAM, "shape": {"diameter": 0.0064, "length": 0.025, "type": "round bar"},
                                "loads": [{"type": "uniform", "per_length": 98800.0, "direction": "-y"}]}, indent=2)
    out = run(beam.plot_pictures(written_again))
    assert out["passed"] is True and len(out["pictures"]) == 4
    assert len(solved) == 1
    run(beam.plot_pictures(json.dumps({**BEAM, "loads": [{"type": "uniform", "per_length": 50000, "direction": "-y"}]})))
    assert len(solved) == 2  # another problem is solved afresh


def test_only_a_few_solutions_are_kept_and_none_that_failed():
    for load in range(1, beam.KEPT_SOLUTIONS + 3):
        beam._solve(json.dumps({**BEAM, "loads": [{"type": "uniform", "per_length": 1000.0 * load, "direction": "-y"}]}))
    beam._solve(json.dumps({**BEAM, "supports": "welded"}))
    assert len(beam._SOLVED) == beam.KEPT_SOLUTIONS
    assert all("error" not in out for out in beam._SOLVED.values())


@pytest.mark.parametrize("described, words", [
    ({**BEAM, "supports": "welded"}, "welded"),
    ({**BEAM, "analysis": {"type": "vibration"}}, "nothing to draw"),
    ({**BEAM, "parameters": {"ms": 0.05585}, "sources": {"ms": "Chapter 4, Table 4.1, p. 81"}}, "not printed"),
])
def test_no_pictures_goes_back_to_the_model_with_the_reason(monkeypatch, described, words):
    monkeypatch.setattr(beam.plot_links, "_cloud_storage", lambda: lambda path, name: None)
    out = run(beam.plot_pictures(json.dumps(described)))
    assert words in out["error"]
    assert beam.hand_over_report(callback_context=context(), llm_request=request_after("plot_pictures", out)) is None


def test_pictures_that_cannot_be_saved_go_back_to_the_model(monkeypatch):
    def refused():
        raise PermissionError("403")

    monkeypatch.setattr(beam.plot_links, "_cloud_storage", refused)
    out = run(beam.plot_pictures(json.dumps(BEAM)))
    assert "could not be saved" in out["error"]
    assert beam.hand_over_report(callback_context=context(), llm_request=request_after("plot_pictures", out)) is None


def test_the_instruction_sends_plots_to_the_pictures_or_the_drawing_code_and_never_draws_or_fills_in_a_distribution():
    rules = beam.INSTRUCTION
    assert "call plot_pictures" in rules and "call plot_code instead" in rules and "offer the code" in rules
    assert "Never draw a plot, a map or a profile of a result with text characters" in rules
    assert '"Along the span" table' in rules and "Never fill in values between its rows" in rules
    assert "except in what show_code and plot_code show" in rules


def test_the_agent_knows_its_graphs_go_to_his_drive_folder():
    # live on 2026-11-30, asked to put graphs in "UMT agent graphs", it said its Drive access was read-only
    rules = beam.INSTRUCTION
    assert "GRAPHS IN HIS GOOGLE DRIVE" in rules and 'inside his folder "UMT agent graphs"' in rules
    assert "never say that you cannot write to his Drive or that your Drive access is read-only" in rules
    assert 'if he names another folder, say that the pictures go to "UMT agent graphs"' in rules
    assert '"UMT agent graphs"' in beam.plot_pictures.__doc__


def test_a_picture_from_the_professor_goes_to_the_model_with_his_words():
    figure = types.Part(inline_data=types.Blob(mime_type="image/png", data=b"\x89PNG\r\n\x1a\n"))
    request = LlmRequest(contents=[types.Content(role="user", parts=[types.Part(text="Solve the beam shown."), figure])])
    assert beam.hand_over_report(callback_context=context(), llm_request=request) is None
    assert request.contents[0].parts[1].inline_data.mime_type == "image/png"  # left as it came


def test_the_instruction_says_how_to_read_a_picture():
    rules = beam.INSTRUCTION
    assert "READING A FIGURE" in rules
    assert "never guess a value it does not show" in rules
    assert '"the figure"' in rules


def test_the_instruction_opens_a_drive_file_before_saying_anything_about_it():
    rules = beam.INSTRUCTION
    assert "call open_drive_folder" in rules and "open it with open_drive_file" in rules
    assert "never answer from its name alone" in rules
    assert "if more than one file could fit, ask which" in rules
    assert "never by their ids" in rules  # a live answer listed them with their ids


def test_a_picture_from_his_drive_reaches_the_model_inside_the_answer(monkeypatch):
    from google.adk.flows.llm_flows import functions

    picture = types.Part(inline_data=types.Blob(mime_type="image/png", data=b"\x89PNG\r\n\x1a\n"))
    monkeypatch.setattr(beam.drive_files, "open_file", lambda file: {"opened": "beam.png", "kind": "picture",
                                                                     "picture": picture})
    out = run(beam.open_drive_file("https://drive.google.com/file/d/1pictureOfTheBeam/view"))
    # what ADK does with a tool's answer: the picture goes to the model as a part, the rest as the answer
    answer, parts = functions._extract_multimodal_parts(out)
    assert answer == {"opened": "beam.png", "kind": "picture"}
    assert [p.inline_data.data for p in parts] == [b"\x89PNG\r\n\x1a\n"]
    # and the model, not a fixed text, answers after it
    assert beam.hand_over_report(callback_context=context(), llm_request=request_after("open_drive_file", answer)) is None


def test_drive_that_cannot_be_reached_goes_back_to_the_model_as_a_sentence(monkeypatch):
    def unreachable(link):
        raise ConnectionError("no route")

    monkeypatch.setattr(beam.drive_files, "list_folder", unreachable)
    out = run(beam.open_drive_folder("https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOp"))
    assert out == {"error": "Google Drive could not be reached: ConnectionError: no route"}


def test_a_value_read_from_a_picture_is_not_taken_for_a_document():
    described = {**BEAM, "sources": {"length": "the figure"}}
    assert beam._miscited(json.dumps(described)) == []
    assert beam.problem.solve(described)["passed"] is True


# ------------------------------------------------------------- hand over


def request_after(name, response):
    part = types.FunctionResponse(name=name, response=response)
    return LlmRequest(contents=[types.Content(role="user", parts=[types.Part(function_response=part)])])


def test_after_a_solution_the_report_is_handed_over_without_a_model_call():
    request = request_after("solve_umt", {"passed": True, "report": "**Checked.** 0.0324 mm"})
    response = beam.hand_over_report(callback_context=context(), llm_request=request)
    assert response.content.parts[0].text == "**Checked.** 0.0324 mm"


def test_a_failed_solution_goes_to_the_professor_too_with_its_warning():
    request = request_after("solve_umt", {"passed": False, "report": "**NOT VERIFIED: finer mesh failed.**"})
    response = beam.hand_over_report(callback_context=context(), llm_request=request)
    assert "NOT VERIFIED" in response.content.parts[0].text


def test_an_unreadable_description_goes_back_to_the_model():
    request = request_after("solve_umt", {"error": "the description needs its supports"})
    assert beam.hand_over_report(callback_context=context(), llm_request=request) is None


def test_an_ordinary_turn_goes_to_the_model():
    question = LlmRequest(contents=[types.Content(role="user", parts=[types.Part(text="Why is the TSI so high?")])])
    assert beam.hand_over_report(callback_context=context(), llm_request=question) is None
    assert beam.hand_over_report(callback_context=context(), llm_request=LlmRequest(contents=[])) is None


def test_after_any_other_tool_the_model_answers():
    request = request_after("calculate", {"value": 1.5})
    assert beam.hand_over_report(callback_context=context(), llm_request=request) is None


# ------------------------------------------------------------ deployment


def test_the_deployment_stays_on_the_cheap_settings():
    config = json.loads((AGENT_DIR / ".agent_engine_config.json").read_text())
    # Agent Platform's default is one instance kept on all the time, at 4 CPUs
    assert config["min_instances"] == 0
    assert config["max_instances"] == 1
    # 2 CPUs and 8Gi for 3d solutions (Aryan, 2026-11-11), billed only while a request runs
    assert config["resource_limits"] == {"cpu": "2", "memory": "8Gi"}
    assert "extra_packages" not in config  # the deploy script stages what ships: see below


def test_the_description_of_the_agent_is_not_the_old_one():
    config = json.loads((AGENT_DIR / ".agent_engine_config.json").read_text())
    assert "unified mechanics theory" in config["description"].lower()
    assert "beam analyses" not in config["description"]


def test_only_the_umt_code_ships(tmp_path):
    packages = deploy.stage(tmp_path)
    assert sorted(Path(p).name for p in packages) == ["agent", "scripts", "tools"]
    shipped = {str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file()}
    for gone in ("tools/fem", "tools/rc_design", "tools/cost", "tools/drawings", "agent/run_phase1.py",
                 "agent/orchestrator.py", "agent/verifier.py", "agent/gates.py", "agent/chat_report.py"):
        assert not any(name.startswith(gone) for name in shipped), gone
    assert not any("__pycache__" in name for name in shipped)
    assert "tools/umt/problem.py" in shipped and "agent/reference/fem_formulation.md" in shipped
    # the code the professor can ask for is all on the server
    assert {path for path, _ in beam.source_code.FILES} <= shipped
    scripts = {name for name in shipped if name.startswith("scripts/")}
    assert "agent/source_code.py" in shipped and scripts == {"scripts/solve_umt.py", "scripts/plot_umt.py"}
    assert {"agent/plot_links.py", "agent/drive_files.py", "agent/drive_graphs.py"} <= shipped


def test_the_agent_runs_from_what_ships_alone(tmp_path):
    # imported outside the repository, so anything left out, or anything of the old code, would show
    deploy.stage(tmp_path)
    (tmp_path / "beam_agent").mkdir()
    (tmp_path / "beam_agent" / "__init__.py").write_text((AGENT_DIR / "__init__.py").read_text())
    (tmp_path / "beam_agent" / "agent.py").write_text((AGENT_DIR / "agent.py").read_text())
    probe = (
        "import sys, json\n"
        "from beam_agent import agent as a\n"
        "out = a.problem.solve(%r)\n"
        "code = a.source_code.show('all')\n"
        "drawing = a.source_code.plot(%r)\n"
        "old = sorted(m for m in sys.modules if m.split('.')[0] in ('sympy', 'mpmath', 'PyNite', 'matplotlib') "
        "or m.startswith(('tools.fem', 'tools.cost', 'tools.drawings', 'tools.rc_design')))\n"
        "saved = []\n"
        "pictures = a.plot_links.pictures(%r, upload=lambda path, name: saved.append(open(path, 'rb').read(8)))\n"
        "print(json.dumps({'passed': out.get('passed'), 'files': len(code['files']), 'drawing': drawing['files'], "
        "'old': old, 'pictures': len(pictures['pictures']), 'png': sorted(set(s.hex() for s in saved))}))\n"
    ) % (json.dumps(BEAM), json.dumps(BEAM), json.dumps(BEAM))
    done = subprocess.run([sys.executable, "-c", probe], cwd=tmp_path, capture_output=True, text=True, timeout=120,
                          env={"PYTHONPATH": str(tmp_path), "HOME": str(tmp_path), "PATH": "/usr/bin:/bin"})
    assert done.returncode == 0, done.stderr[-2000:]
    # matplotlib is loaded only when a picture is asked for, and the server draws from what ships
    assert json.loads(done.stdout.strip().splitlines()[-1]) == {
        "passed": True, "files": len(beam.source_code.FILES), "drawing": ["scripts/plot_umt.py"], "old": [],
        "pictures": 4, "png": ["89504e470d0a1a0a"]}


def test_the_deployed_solver_is_the_tested_solver():
    pins = {}
    for line in (AGENT_DIR / "requirements.txt").read_text().splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, pinned = line.split("==")
            pins[name.split("[")[0].lower()] = pinned
    for package in ("numpy", "scipy", "google-genai", "google-api-core", "matplotlib", "google-cloud-storage"):
        assert pins[package.lower()] == version(package), package
    for gone in ("sympy", "mpmath", "pynitefea", "rich"):  # the old solver's; they would only slow the boot
        assert gone not in pins, gone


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
    report = "Solved:\n\n$$K_k d = f$$\n\n| Midspan | 0.0324 mm |"
    response = beam.hand_over_report(callback_context=context(), llm_request=request_after("solve_umt", {"report": report}))
    assert response.content.parts[0].text == "Solved:\n\nKₖ d = f\n\n| Midspan | 0.0324 mm |"
