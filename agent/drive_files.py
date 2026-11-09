"""Pictures and documents from the professor's Google Drive, opened for the model to see.

He shares a folder with the agent's Google identity (AGENT_ADDRESS) and pastes its
link, or a file's. list_folder() names what is in it; open_file() fetches one file
and hands it to the model as it is: a picture, a PDF, or a Google Doc, Slides or
Sheet exported as a PDF with its pictures. A Word file, which the model cannot
read, comes as its text and the pictures in it. Only Google Drive and Docs links
are followed, so the agent cannot be sent to any other site.

The file reaches the model inside the tool's answer: ADK moves a Part holding the
bytes out of the result and into the function response, where the model sees it.
"""

import io
import json
import re
import zipfile
from functools import lru_cache
from urllib.parse import parse_qs, urlparse

from google.genai import types

PROJECT = "gen-lang-client-0841593868"
AGENT_ADDRESS = "service-83244058244@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
FILES = "https://www.googleapis.com/drive/v3/files"
SCOPE = "https://www.googleapis.com/auth/drive.readonly"
# One file's bytes at most, sent with every later model call of the chat: a figure is far smaller.
LARGEST = 7 * 1024 * 1024
TEXT = 100_000  # characters of a text or Word file

FOLDER = "application/vnd.google-apps.folder"
PICTURES = {"image/png", "image/jpeg", "image/webp", "image/heic", "image/heif"}
WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
# Google's own files have no bytes of their own: Drive exports them, as PDFs so the pictures come too.
EXPORTED = {
    "application/vnd.google-apps.document": "Google Doc",
    "application/vnd.google-apps.presentation": "Google Slides",
    "application/vnd.google-apps.spreadsheet": "Google Sheet",
}
_HOSTS = {"drive.google.com", "docs.google.com"}
_ID = re.compile(r"[A-Za-z0-9_-]{10,}")


def kind(mime):
    """What a file is, in the words the professor uses, or why it cannot be opened."""
    if mime == FOLDER:
        return "folder"
    if mime in EXPORTED:
        return EXPORTED[mime]
    if mime == "application/pdf":
        return "PDF"
    if mime in PICTURES:
        return "picture"
    if mime == WORD:
        return "Word document"
    if mime.startswith("text/"):
        return "text"
    return f"cannot be opened ({mime}): save it as a PDF, a picture or a Google Doc"


def drive_id(reference):
    """The Drive id in a Google Drive or Docs link, or the reference itself if it is an id; None for anything else."""
    reference = reference.strip()
    if _ID.fullmatch(reference):
        return reference
    address = urlparse(reference)
    if address.scheme != "https" or address.hostname not in _HOSTS:
        return None
    found = re.search(r"/(?:folders|d)/([A-Za-z0-9_-]{10,})", address.path)
    if found:
        return found.group(1)
    given = parse_qs(address.query).get("id", [""])[0]
    return given if _ID.fullmatch(given) else None


@lru_cache(maxsize=1)
def _session():
    """Requests to Drive as the agent's own Google identity, read-only."""
    import google.auth
    from google.auth.transport.requests import AuthorizedSession

    credentials, _ = google.auth.default(scopes=[SCOPE], quota_project_id=PROJECT)
    return AuthorizedSession(credentials)


def _get(url, params):
    """One GET to the Drive API: (status, body)."""
    response = _session().get(url, params=params, timeout=60)
    return response.status_code, response.content


def _refused(status, body):
    if status == 404:
        return {"error": "Google Drive shows nothing at that link that the agent may open. To open his own folder "
                         f"or file, he shares it with {AGENT_ADDRESS} as Viewer; a folder shared once opens with "
                         "everything in it."}
    try:
        message = json.loads(body)["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = body[:300].decode(errors="replace")
    return {"error": f"Google Drive refused ({status}): {message}"}


def _about(file_id):
    status, body = _get(f"{FILES}/{file_id}", {"fields": "id,name,mimeType,size,modifiedTime",
                                                "supportsAllDrives": "true"})
    return (json.loads(body), None) if status == 200 else (None, _refused(status, body))


def list_folder(reference):
    """{"folder", "files": [{"name", "id", "kind", "modified"}]}, or {"error"}."""
    file_id = drive_id(reference)
    if not file_id:
        return {"error": "that is not a Google Drive link: give the link of a Drive folder"}
    folder, refused = _about(file_id)
    if refused:
        return refused
    if folder["mimeType"] != FOLDER:
        return {"error": f"that link is a file ({folder['name']}), not a folder: open it as a file"}
    status, body = _get(FILES, {
        "q": f"'{file_id}' in parents and trashed = false", "orderBy": "folder,name", "pageSize": "200",
        "fields": "files(id,name,mimeType,modifiedTime)",
        "supportsAllDrives": "true", "includeItemsFromAllDrives": "true",
    })
    if status != 200:
        return _refused(status, body)
    files = [{"name": f["name"], "id": f["id"], "kind": kind(f["mimeType"]), "modified": f.get("modifiedTime", "")[:10]}
             for f in json.loads(body).get("files", [])]
    return {"folder": folder["name"], "files": files}


def _picture(data, mime):
    """A picture as the model takes it; one too large is scaled down, which keeps a figure legible."""
    if len(data) <= LARGEST:
        return types.Part(inline_data=types.Blob(mime_type=mime, data=data))
    from PIL import Image

    picture = Image.open(io.BytesIO(data))
    picture.thumbnail((3072, 3072))
    smaller = io.BytesIO()
    picture.convert("RGB").save(smaller, "JPEG", quality=90)
    if smaller.tell() > LARGEST:
        return None
    return types.Part(inline_data=types.Blob(mime_type="image/jpeg", data=smaller.getvalue()))


def _word(data):
    """The text of a Word file, paragraph by paragraph with its equations, and the pictures in it."""
    with zipfile.ZipFile(io.BytesIO(data)) as word:
        xml = word.read("word/document.xml").decode("utf-8", errors="replace")
        media = [(name, word.read(name)) for name in sorted(word.namelist()) if name.startswith("word/media/")]
    paragraphs = []
    for paragraph in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        # w:t holds the words, m:t the symbols of an equation
        words = "".join(re.findall(r"<[wm]:t(?: [^>]*)?>([^<]*)</[wm]:t>", paragraph))
        if words.strip():
            paragraphs.append(words)
    text = "\n".join(paragraphs).replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")
    mimes = {"png": "image/png", "jpeg": "image/jpeg", "jpg": "image/jpeg", "webp": "image/webp"}
    pictures, left_out, total = [], 0, 0
    for name, picture in media:
        mime = mimes.get(name.rsplit(".", 1)[-1].lower())
        if not mime or total + len(picture) > LARGEST:
            left_out += 1
            continue
        pictures.append(types.Part(inline_data=types.Blob(mime_type=mime, data=picture)))
        total += len(picture)
    return text, pictures, left_out


def open_file(reference):
    """{"opened", "kind", and the file for the model to see}, or {"error"}.

    The file is a Part under "picture" or "document", or for a Word file its "text"
    and "pictures"; ADK hands the parts to the model and keeps the rest as the answer.
    """
    file_id = drive_id(reference)
    if not file_id:
        return {"error": "that is not a Google Drive link or id: give the link of the file, or its id from the folder"}
    about, refused = _about(file_id)
    if refused:
        return refused
    name, mime = about["name"], about["mimeType"]
    what = kind(mime)
    if mime == FOLDER:
        return {"error": f"{name} is a folder: list it to see its files"}
    if what.startswith("cannot be opened"):
        return {"error": f"{name} {what}"}
    if mime in EXPORTED:
        status, data = _get(f"{FILES}/{file_id}/export", {"mimeType": "application/pdf"})
        mime = "application/pdf"
    else:
        status, data = _get(f"{FILES}/{file_id}", {"alt": "media", "supportsAllDrives": "true"})
    if status != 200:
        return _refused(status, data)
    if mime in PICTURES:
        picture = _picture(data, mime)
        if picture is None:
            return {"error": f"{name} is too large a picture to open, even scaled down"}
        return {"opened": name, "kind": what, "picture": picture}
    if mime == WORD:
        text, pictures, left_out = _word(data)
        out = {"opened": name, "kind": what, "text": text[:TEXT], "pictures": pictures}
        if len(text) > TEXT:
            out["text_cut_at_characters"] = TEXT
        if left_out:
            out["pictures_left_out"] = left_out
        return out
    if mime.startswith("text/"):
        return {"opened": name, "kind": what, "text": data.decode("utf-8", errors="replace")[:TEXT]}
    if len(data) > LARGEST:
        return {"error": f"{name} is {len(data) / 2**20:.1f} MB, too large to open: share a shorter file with "
                         "the pages that matter"}
    return {"opened": name, "kind": what, "document": types.Part(inline_data=types.Blob(mime_type=mime, data=data))}
