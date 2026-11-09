"""Offline tests for asking a Drive owner's permission (deploy/drive_permission.py).

These check that Google's page is asked for drive.file alone, to be kept, with a
PKCE challenge, and that an answer not from that page, or a refusal, saves
nothing. No API calls: Google, gcloud and the browser are never reached.
"""

import base64
import hashlib
import importlib.util
import urllib.parse
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "drive_permission", Path(__file__).resolve().parents[1] / "deploy" / "drive_permission.py")
permission = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(permission)


def test_the_page_asks_for_only_the_narrowest_drive_permission_and_to_keep_it():
    url = permission.consent_url("client-1", "http://127.0.0.1:5555/", "state-1", "verifier-1")
    address = urllib.parse.urlparse(url)
    asked = urllib.parse.parse_qs(address.query)
    assert f"{address.scheme}://{address.netloc}{address.path}" == "https://accounts.google.com/o/oauth2/v2/auth"
    assert asked["scope"] == ["https://www.googleapis.com/auth/drive.file"]
    assert asked["access_type"] == ["offline"] and asked["prompt"] == ["consent"]
    assert asked["redirect_uri"] == ["http://127.0.0.1:5555/"] and asked["state"] == ["state-1"]
    expected = base64.urlsafe_b64encode(hashlib.sha256(b"verifier-1").digest()).rstrip(b"=").decode()
    assert asked["code_challenge"] == [expected] and asked["code_challenge_method"] == ["S256"]


def test_the_code_is_taken_only_from_the_answer_to_our_page():
    assert permission.answer("state=state-1&code=the-code&scope=drive.file", "state-1") == "the-code"
    with pytest.raises(SystemExit, match="did not come from the page"):
        permission.answer("state=someone-else&code=the-code", "state-1")


def test_a_refusal_saves_nothing():
    with pytest.raises(SystemExit, match="no permission \\(access_denied\\)"):
        permission.answer("state=state-1&error=access_denied", "state-1")


def test_google_is_reached_with_certifis_certificates(monkeypatch):
    # the python.org Python for Mac has none of its own: the first real run failed on them
    import certifi

    seen = {}
    monkeypatch.setattr(permission.urllib.request, "urlopen", lambda request, timeout, context: seen.update(
        context=context, timeout=timeout))
    permission._open(permission.urllib.request.Request("https://oauth2.googleapis.com/token"))
    assert seen["timeout"] == 60 and seen["context"].verify_mode == permission.ssl.CERT_REQUIRED
    assert seen["context"].cert_store_stats()["x509_ca"] > 0
    assert certifi.where()
