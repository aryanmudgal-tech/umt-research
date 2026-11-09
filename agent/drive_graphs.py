"""Pictures of a solution saved in a Google Drive, with the permission of the Drive's owner.

A service account has no Drive storage of its own, so the agent cannot save a
file in a personal Drive as itself. The owner of the Drive gave it, once, Google's
narrowest Drive permission (drive.file): to create files, and to see only the
files it created, nothing else in that Drive. deploy/drive_permission.py asks for
it and keeps it in Secret Manager, where only the agent may read it. The app is
left in Google's Testing status, so the permission lapses after 7 days and is
given again each week; a renewed one is read without a redeploy.

save() puts one request's pictures in a folder of their own inside the folder
"UMT agent graphs", which it makes the first time. The owner may move or rename
that folder: the agent finds it by a mark it put on it, not by its name.
"""

import base64
import json
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

PROJECT = "gen-lang-client-0841593868"
SECRET = "umt-drive-graphs"
SCOPE = "https://www.googleapis.com/auth/drive.file"
TOKEN = "https://oauth2.googleapis.com/token"
FILES = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
GRAPHS = "UMT agent graphs"
MARK = ("umt", "graphs")  # an app property: only the app that set it can see it


class NotSetUp(Exception):
    """No Drive owner has given the permission, so the pictures go to the project's storage."""


class Lapsed(Exception):
    """The weekly permission has run out and was not renewed."""


LAPSED = "the weekly permission to save in Google Drive has run out and needs renewing"


@lru_cache(maxsize=1)
def _drive():
    """(requests to Drive as its owner, the owner's address), from the permission kept in Secret Manager."""
    import google.auth
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2.credentials import Credentials

    agent, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    secret = f"https://secretmanager.googleapis.com/v1/projects/{PROJECT}/secrets/{SECRET}/versions/latest:access"
    response = AuthorizedSession(agent).get(secret, timeout=30)
    if response.status_code == 404:
        raise NotSetUp("no Drive owner has given the agent permission to save pictures")
    response.raise_for_status()
    permission = json.loads(base64.b64decode(response.json()["payload"]["data"]))
    owner = Credentials(None, refresh_token=permission["refresh_token"], client_id=permission["client_id"],
                        client_secret=permission["client_secret"], token_uri=TOKEN, scopes=[SCOPE])
    return AuthorizedSession(owner), permission["account"]


def _call(method, url, **kwargs):
    """One request to Drive as its owner: the answer, or an error carrying Drive's reason."""
    from google.auth.exceptions import RefreshError

    try:
        response = _drive()[0].request(method, url, timeout=60, **kwargs)
    except RefreshError:
        _drive.cache_clear()  # the permission may have been renewed since it was read: read it again, once
        try:
            response = _drive()[0].request(method, url, timeout=60, **kwargs)
        except RefreshError:
            raise Lapsed(LAPSED) from None
    if response.status_code >= 400:
        try:
            reason = response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            reason = response.text[:300]
        raise RuntimeError(f"Google Drive refused ({response.status_code}): {reason}")
    return response.json()


def _graphs():
    """The id of the folder "UMT agent graphs", wherever its owner has put it; made the first time."""
    key, value = MARK
    found = _call("GET", FILES, params={
        "q": f"appProperties has {{ key='{key}' and value='{value}' }} and mimeType = '{FOLDER}' and trashed = false",
        "fields": "files(id)", "pageSize": "1",
    })["files"]
    if found:
        return found[0]["id"]
    return _call("POST", FILES, params={"fields": "id"},
                 json={"name": GRAPHS, "mimeType": FOLDER, "appProperties": {key: value}})["id"]


def _upload(path, name, parent):
    """One picture into a folder, in one request: its description, then its bytes."""
    boundary = f"umt-{uuid.uuid4().hex}"
    head = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"
            f"{json.dumps({'name': name, 'parents': [parent]})}\r\n"
            f"--{boundary}\r\nContent-Type: image/png\r\n\r\n")
    body = head.encode() + Path(path).read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return _call("POST", UPLOAD, params={"uploadType": "multipart", "fields": "id,webViewLink"}, data=body,
                 headers={"Content-Type": f"multipart/related; boundary={boundary}"})


def save(title, saved):
    """{"place", "account", "folder", "pictures": [{"shows", "link"}]} for the pictures [(what it shows, path)].

    Raises NotSetUp when no owner has given the permission, and an error with Drive's reason when it refuses.
    """
    now = datetime.now(timezone.utc)
    folder = _call("POST", FILES, params={"fields": "id,webViewLink"}, json={
        "name": f"{now:%Y-%m-%d %H:%M} UTC, {title}", "mimeType": FOLDER, "parents": [_graphs()]})
    pictures = []
    for number, (shows, path) in enumerate(saved, 1):
        made = _upload(path, f"{number:02d} {shows}.png", folder["id"])
        pictures.append({"shows": shows, "link": made["webViewLink"]})
    return {"place": "drive", "account": _drive()[1], "folder": folder["webViewLink"], "pictures": pictures}
