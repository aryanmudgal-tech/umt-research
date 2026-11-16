"""Pictures of a solution, drawn on the server and handed to the professor as links.

The Playground shows only text, so the agent solves the problem again and draws
it with the drawing code he can ask for (scripts/plot_umt.py). The pictures go to
a Google Drive whose owner has allowed it (agent/drive_graphs.py), in a folder of
their own; without that permission, or if Drive refuses them, they go to a Cloud
Storage bucket of his project, where a link opens a picture for his Google account
and for no one else: the bucket is not public.

pictures() returns what the chat is told, text() the words he reads: the links
are written here, so no model retypes one.
"""

import importlib.util
import json
import re
import tempfile
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from agent import drive_graphs
from tools.umt import problem

ROOT = Path(__file__).resolve().parents[1]
DRAWING = ROOT / "scripts" / "plot_umt.py"
PROJECT = "gen-lang-client-0841593868"
BUCKET = f"umt-plots-{PROJECT}"
# The account that owns the project. A browser with several accounts signed in opens a storage
# link with the first of them, and was refused (2026-11-06); naming his account opens it with his.
ACCOUNT = "cemalbasaran1@gmail.com"
LINK = "https://storage.cloud.google.com/{bucket}/{name}?authuser={account}"


@lru_cache(maxsize=1)
def _drawing():
    """scripts/plot_umt.py, loaded the first time a picture is asked for: most chats draw nothing."""
    spec = importlib.util.spec_from_file_location("plot_umt", DRAWING)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _cloud_storage():
    """Saves a picture in the bucket as the agent's own Google identity."""
    from google.cloud import storage

    bucket = storage.Client(project=PROJECT).bucket(BUCKET)
    return lambda path, name: bucket.blob(name).upload_from_filename(str(path), content_type="image/png")


def _folder(title):
    """Where one request's pictures go: by date, then time, title and a token, so no two requests share one."""
    now = datetime.now(timezone.utc)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] or "problem"
    return f"{now:%Y-%m-%d}/{now:%H%M%S}-{slug}-{uuid.uuid4().hex[:8]}"


def pictures(description, upload=None, drive=None, solve=problem.solve):
    """{"title", "passed", "notes", "place", "pictures": [{"shows", "link"}]}, or {"error"} saying why there are none.

    The notes of the solution's report go back to the model, which never sees the report of a plot, so that it
    can answer a question about the result in words: live, asked why a curve differed from the paper, it solved
    the problem again only to read them.

    solve(description) gives the solution to draw, with every check of its report; the agent passes one
    that keeps the problems it has just solved, so that a plot of one is not solved a second time.
    drive(title, [(shows, path)]) saves them in a Google Drive first, when given
    (drive_graphs.save). upload(path, name) saves one picture in the bucket, by
    default the project's, where they go without a Drive or when it refuses them.
    """
    out = solve(description)
    if "error" in out:
        return {"error": out["error"]}
    if not out["fields"]["maps"] and not out["fields"].get("sn") and not out["fields"].get("curve"):
        return {"error": "this analysis keeps no stress or TSI over the body, so there is nothing to draw: "
                         "pictures are made for static, fatigue and S-N solutions"}
    described = json.loads(description) if isinstance(description, str) else description
    title = described.get("title") or "UMT finite element solution"
    refused = None
    with tempfile.TemporaryDirectory() as drawn:
        saved = _drawing().draw_all(out["fields"], title, Path(drawn))
        if drive:
            try:
                return {"title": title, "passed": out["passed"], "notes": out["notes"], **drive(title, saved)}
            except drive_graphs.NotSetUp:
                pass
            except drive_graphs.Lapsed as exc:
                refused = str(exc)
            except Exception as exc:  # the pictures still reach him, from the bucket, with the reason
                refused = f"{type(exc).__name__}: {exc}"
        folder = _folder(title)
        found = []
        try:
            upload = upload or _cloud_storage()
            for shows, path in saved:
                name = f"{folder}/{path.name}"
                upload(path, name)
                found.append({"shows": shows, "link": LINK.format(bucket=BUCKET, name=name, account=ACCOUNT)})
        except Exception as exc:  # the model gets a sentence, and offers the code instead
            return {"error": f"the pictures were drawn but could not be saved for the user to open: "
                             f"{type(exc).__name__}: {exc}"}
    kept = {"title": title, "passed": out["passed"], "notes": out["notes"], "place": "bucket", "pictures": found}
    return {**kept, "drive_refused": refused} if refused else kept


def text(out):
    """The words and links the professor reads, fixed: no model writes them."""
    head = f"**Pictures of this problem**: {out['title']}, drawn from the solver's solution, with the checks of its report."
    if out.get("place") == "drive":
        head += (f" They are in the Google Drive of {out['account']}, in a folder of their own inside the folder "
                 f"{drive_graphs.GRAPHS}: {out['folder']}")
    else:
        if out.get("drive_refused"):
            head += f" Google Drive did not take them ({out['drive_refused']}), so they are in the project's storage."
        head += (f" Each link opens one picture for the Google account of this agent's project, {ACCOUNT}; "
                 "the pictures are not public.")
    lines = [head, ""]
    lines += [f"{number}. {picture['shows']}: {picture['link']}" for number, picture in enumerate(out["pictures"], 1)]
    if not out["passed"]:
        lines += ["", "**NOT VERIFIED**: these pictures show a result that failed a check in its report."]
    return "\n".join(lines)
