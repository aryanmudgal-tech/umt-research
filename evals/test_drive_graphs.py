"""Offline tests for saving pictures in the Drive owner's Google Drive (agent/drive_graphs.py).

Google Drive and Secret Manager are replaced by small fakes, so these check that
the pictures go into a folder of their own inside "UMT agent graphs", which is made
once and found again by its mark, that each picture keeps its bytes and a name
saying what it shows, and that the permission read is Google's narrowest. No API calls.
"""

import base64
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from agent import drive_graphs  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"picture"


class Drive:
    """Answers the module's calls to Drive and keeps the files made."""

    def __init__(self):
        self.files = {}

    def __call__(self, method, url, params=None, json=None, data=None, headers=None):
        if method == "GET":  # finding the folder by its mark
            assert "appProperties has { key='umt' and value='graphs' }" in params["q"]
            marked = [{"id": i} for i, f in self.files.items() if f.get("appProperties") == {"umt": "graphs"}]
            return {"files": marked}
        if url == drive_graphs.UPLOAD:
            boundary = re.search(r"boundary=(\S+)", headers["Content-Type"]).group(1).encode()
            description, picture = data.split(b"--" + boundary)[1:3]
            json_text = description.split(b"\r\n\r\n", 1)[1].strip()
            about = __import__("json").loads(json_text)
            about["bytes"] = picture.split(b"\r\n\r\n", 1)[1][:-2]
        else:
            about = dict(json)
        file_id = f"id{len(self.files)}"
        self.files[file_id] = about
        return {"id": file_id, "webViewLink": f"https://drive.google.com/file/d/{file_id}/view"}


@pytest.fixture
def drive(monkeypatch):
    fake = Drive()
    monkeypatch.setattr(drive_graphs, "_call", fake)
    monkeypatch.setattr(drive_graphs, "_drive", lambda: (None, "owner@example.com"))
    return fake


def pictures(tmp_path):
    saved = []
    for name, shows in (("map_tsi.png", "TSI, over the body"), ("along_the_span_tsi.png", "TSI, along the span")):
        (tmp_path / name).write_bytes(PNG)
        saved.append((shows, tmp_path / name))
    return saved


def test_the_pictures_go_into_a_folder_of_their_own_inside_the_graphs_folder(drive, tmp_path):
    out = drive_graphs.save("DP600 bar", pictures(tmp_path))
    graphs, request, first, second = drive.files.values()
    assert graphs == {"name": "UMT agent graphs", "mimeType": drive_graphs.FOLDER, "appProperties": {"umt": "graphs"}}
    assert re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d UTC, DP600 bar", request["name"]) and request["parents"] == ["id0"]
    assert (first["name"], first["parents"], first["bytes"]) == ("01 TSI, over the body.png", ["id1"], PNG)
    assert second["name"] == "02 TSI, along the span.png"
    assert out == {"place": "drive", "account": "owner@example.com", "folder": "https://drive.google.com/file/d/id1/view",
                   "pictures": [{"shows": "TSI, over the body", "link": "https://drive.google.com/file/d/id2/view"},
                                {"shows": "TSI, along the span", "link": "https://drive.google.com/file/d/id3/view"}]}


def test_the_graphs_folder_is_made_once_and_found_again_by_its_mark(drive, tmp_path):
    drive_graphs.save("first", pictures(tmp_path))
    drive_graphs.save("second", pictures(tmp_path))
    marked = [f for f in drive.files.values() if f.get("appProperties")]
    assert len(marked) == 1
    assert [f.get("parents") for f in drive.files.values() if f.get("mimeType") == drive_graphs.FOLDER] == [None, ["id0"], ["id0"]]


class Response:
    def __init__(self, status, body):
        self.status_code, self._body = status, body
        self.text = json.dumps(body)

    def json(self):
        return self._body

    def raise_for_status(self):
        assert self.status_code < 400


def test_a_refusal_carries_drives_reason(monkeypatch):
    class Session:
        def request(self, method, url, **kwargs):
            return Response(403, {"error": {"message": "The user has not granted the app access to the file."}})

    monkeypatch.setattr(drive_graphs, "_drive", lambda: (Session(), "owner@example.com"))
    with pytest.raises(RuntimeError, match=r"Google Drive refused \(403\): The user has not granted"):
        drive_graphs._call("GET", drive_graphs.FILES)


@pytest.fixture
def secret_manager(monkeypatch):
    """Secret Manager answering with `answer`; the sessions made, and their credentials, are kept."""
    import google.auth
    import google.auth.transport.requests as transport

    made = SimpleNamespace(answer=None, sessions=[])

    class Session:
        def __init__(self, credentials):
            self.credentials = credentials
            made.sessions.append(self)

        def get(self, url, timeout):
            assert url.endswith(f"/projects/{drive_graphs.PROJECT}/secrets/umt-drive-graphs/versions/latest:access")
            return made.answer

    monkeypatch.setattr(google.auth, "default", lambda scopes: ("the agent", drive_graphs.PROJECT))
    monkeypatch.setattr(transport, "AuthorizedSession", Session)
    drive_graphs._drive.cache_clear()
    yield made
    drive_graphs._drive.cache_clear()


def test_without_a_permission_the_pictures_are_not_set_up_for_drive(secret_manager):
    secret_manager.answer = Response(404, {"error": {"message": "Secret not found"}})
    with pytest.raises(drive_graphs.NotSetUp):
        drive_graphs._drive()


def test_the_permission_is_the_owners_and_only_for_files_the_agent_made(secret_manager):
    permission = {"client_id": "client", "client_secret": "secret", "refresh_token": "refresh",
                  "account": "owner@example.com"}
    secret_manager.answer = Response(200, {"payload": {"data": base64.b64encode(json.dumps(permission).encode()).decode()}})
    session, account = drive_graphs._drive()
    assert account == "owner@example.com"
    assert secret_manager.sessions[0].credentials == "the agent"  # the secret is read as the agent itself
    assert session.credentials.refresh_token == "refresh" and session.credentials.client_id == "client"
    assert session.credentials.scopes == ["https://www.googleapis.com/auth/drive.file"]


class Owner:
    """The Drive owner's sessions as the server reads them: each read of the permission is one entry of `reads`."""

    def __init__(self, *reads):
        self.reads, self.read = list(reads), 0

    def __call__(self):
        return self.session, "owner@example.com"

    @property
    def session(self):
        outcome = self.reads[self.read]

        class Session:
            def request(self, method, url, **kwargs):
                from google.auth.exceptions import RefreshError

                if outcome == "lapsed":
                    raise RefreshError("invalid_grant: Token has been expired or revoked.")
                return Response(200, {"files": []})

        return Session()

    def cache_clear(self):
        self.read += 1


def test_a_permission_renewed_since_it_was_read_is_read_again_without_a_redeploy(monkeypatch):
    owner = Owner("lapsed", "renewed")
    monkeypatch.setattr(drive_graphs, "_drive", owner)
    assert drive_graphs._call("GET", drive_graphs.FILES) == {"files": []}
    assert owner.read == 1


def test_a_permission_not_renewed_says_so_in_words(monkeypatch):
    monkeypatch.setattr(drive_graphs, "_drive", Owner("lapsed", "lapsed"))
    with pytest.raises(drive_graphs.Lapsed, match="weekly permission to save in Google Drive has run out"):
        drive_graphs._call("GET", drive_graphs.FILES)
