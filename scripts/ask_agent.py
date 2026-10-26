"""Ask the beam agent a set of questions on this machine, before any redeploy.

From the repository root:

    .venv/bin/python scripts/ask_agent.py reference_sources/chapter4_quiz.md --mode by-part
    .venv/bin/python scripts/ask_agent.py reference_sources/chapter4_quiz.md --mode one-message

Runs beam_agent/ here, not the deployed copy, with Gemini reached through Agent
Platform in the professor's project, so a change can be tried before it is
shipped. It signs in as the active gcloud account, renewing its token as it
goes. Questions come from a file laid out like the chapter quiz: 'Part X - ...'
headers, then numbered questions. --mode one-message sends the whole file in a
single message, as the professor's first test did; by-part sends each part as
its own conversation; by-question sends each question as its own conversation.

Answers, and the chapter sections the agent opened for each, go to results/
(which git ignores). This calls Gemini: a few cents a question.
"""

import argparse
import asyncio
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PROJECT = "gen-lang-client-0841593868"


def platform_credentials():
    """Credentials for the active gcloud account that renew themselves before they lapse."""
    import google.auth
    from google.oauth2.credentials import Credentials

    class GcloudCredentials(Credentials):
        def refresh(self, request):
            self.token = subprocess.check_output(["gcloud", "auth", "print-access-token"], text=True).strip()
            self.expiry = datetime.datetime.utcnow() + datetime.timedelta(minutes=45)

    credentials = GcloudCredentials(token=None, quota_project_id=PROJECT)
    credentials.refresh(None)
    google.auth.default = lambda *a, **k: (credentials, PROJECT)


def parts(text: str) -> list:
    """[(header, body, [question numbers])] from a quiz file laid out in parts."""
    pieces = re.split(r"(?m)^(?=Part [A-Z] )", text.strip())
    found = []
    for piece in pieces:
        if not piece.strip():
            continue
        header = piece.strip().splitlines()[0]
        numbers = [int(n) for n in re.findall(r"(?m)^(\d+)\. \[", piece)]
        found.append((header, piece.strip(), numbers))
    return found


def questions(text: str) -> list:
    """[(number, text)] for every numbered question in the file."""
    out = []
    for header, body, numbers in parts(text):
        blocks = re.split(r"(?m)^(?=\d+\. \[)", body)
        for block in blocks:
            match = re.match(r"(\d+)\. \[", block)
            if match:
                out.append((int(match.group(1)), f"({header})\n\n" + block.strip()))
    return out


async def ask(runner, user, message: str) -> dict:
    from google.genai import types

    session = await runner.session_service.create_session(app_name=runner.app_name, user_id=user)
    calls, reply = [], ""
    started = time.monotonic()
    async for event in runner.run_async(
        user_id=user, session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=message)]),
    ):
        for part in (event.content.parts or []) if event.content else []:
            if part.function_call:
                calls.append({"tool": part.function_call.name, "args": dict(part.function_call.args or {})})
            if part.text and event.is_final_response():
                reply += part.text
    return {"reply": reply, "opened": calls, "seconds": round(time.monotonic() - started, 1)}


async def main_async(args) -> int:
    from google.adk.runners import InMemoryRunner

    from beam_agent.agent import root_agent

    text = Path(args.questions).read_text()
    runner = InMemoryRunner(agent=root_agent, app_name="quiz")
    if args.mode == "one-message":
        jobs = [("all", "here are questions - answer each\n\n" + text)]
    elif args.mode == "by-part":
        jobs = [(header, "Answer each of these questions.\n\n" + body) for header, body, _ in parts(text)]
    else:
        jobs = [(f"Q{n}", body) for n, body in questions(text)]
    results = []
    for label, message in jobs:
        print(f"asking {label} ...", flush=True)
        result = await ask(runner, "quiz", message)
        result["label"] = label
        opened = [c["args"].get("sections") or c["args"].get("query") for c in result["opened"]]
        print(f"  {result['seconds']} s, {len(result['reply']):,} characters, opened {opened}", flush=True)
        results.append(result)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = REPO / "results" / f"quiz-{args.mode}-{stamp}"
    out.parent.mkdir(exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    out.with_suffix(".md").write_text("\n\n---\n\n".join(f"# {r['label']}\n\n{r['reply']}" for r in results))
    print(f"wrote {out.with_suffix('.md').relative_to(REPO)} and .json")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("questions")
    parser.add_argument("--mode", choices=["one-message", "by-part", "by-question"], default="by-part")
    args = parser.parse_args()
    os.environ.update(
        GOOGLE_GENAI_USE_ENTERPRISE="1", GOOGLE_CLOUD_PROJECT=PROJECT, GOOGLE_CLOUD_LOCATION="us-central1"
    )
    os.environ.pop("GOOGLE_API_KEY", None)
    sys.path.insert(0, str(REPO))
    platform_credentials()
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    sys.exit(main())
