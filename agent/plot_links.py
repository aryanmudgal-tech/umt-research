"""Pictures of a solution, drawn on the server and handed to the professor as links.

The Playground shows only text, so the agent solves the problem again, draws it
with the drawing code he can ask for (scripts/plot_umt.py), and saves the
pictures in a Cloud Storage bucket of his project. A link opens a picture for
his Google account, and for no one else: the bucket is not public.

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


def pictures(description, upload=None):
    """{"title", "passed", "pictures": [{"shows", "link"}]}, or {"error"} saying why there are none.

    upload(path, name) saves one picture; by default, in the bucket.
    """
    out = problem.solve(description)
    if "error" in out:
        return {"error": out["error"]}
    if not out["fields"]["maps"]:
        return {"error": "this analysis keeps no stress or TSI over the body, so there is nothing to draw: "
                         "pictures are made for static and fatigue solutions"}
    described = json.loads(description) if isinstance(description, str) else description
    title = described.get("title") or "UMT finite element solution"
    folder = _folder(title)
    found = []
    with tempfile.TemporaryDirectory() as drawn:
        saved = _drawing().draw_all(out["fields"], title, Path(drawn))
        try:
            upload = upload or _cloud_storage()
            for shows, path in saved:
                name = f"{folder}/{path.name}"
                upload(path, name)
                found.append({"shows": shows, "link": LINK.format(bucket=BUCKET, name=name, account=ACCOUNT)})
        except Exception as exc:  # the model gets a sentence, and offers the code instead
            return {"error": f"the pictures were drawn but could not be saved for the user to open: "
                             f"{type(exc).__name__}: {exc}"}
    return {"title": title, "passed": out["passed"], "pictures": found}


def text(out):
    """The words and links the professor reads, fixed: no model writes them."""
    lines = [
        f"**Pictures of this problem**: {out['title']}. The solver solved it again, with the same checks, and "
        f"drew it. Each link opens one picture for the Google account of this agent's project, {ACCOUNT}; "
        "the pictures are not public.",
        "",
    ]
    lines += [f"{number}. {picture['shows']}: {picture['link']}" for number, picture in enumerate(out["pictures"], 1)]
    if not out["passed"]:
        lines += ["", "**NOT VERIFIED**: these pictures show a result that failed a check in its report."]
    return "\n".join(lines)
