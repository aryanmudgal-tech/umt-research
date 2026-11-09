"""Ask the owner of a Google Drive, once, to let the agent save pictures in it.

From the repository root, with the client file downloaded from the Cloud console
(Google Auth Platform > Clients > Desktop app > Download JSON):

    python deploy/drive_permission.py ~/Downloads/client_secret_....json

A browser opens on Google's own page. The owner signs in with the account whose
Drive should hold the pictures and allows "See, edit, create, and delete only the
specific Google Drive files you use with this app": Google's narrowest Drive
permission (drive.file), under which the agent may make files and see only the
files it made. The permission goes to Secret Manager (secret umt-drive-graphs in
the professor's project), which only the agent's identity may read; it is never
printed or written to disk. The app stays in Google's Testing status, with the
owner as its test user, so Google ends the permission after 7 days: run this again
each week. Run it again, too, to give the permission from another account, or after
removing it at https://myaccount.google.com/permissions.

Standard library only, with certifi's certificates when it is installed (the
python.org Python for Mac ships none, and its first run here failed on them), and
gcloud signed in to the professor's project (configuration umt).
"""

import base64
import hashlib
import http.server
import json
import secrets
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

PROJECT = "gen-lang-client-0841593868"
SECRET = "umt-drive-graphs"
AGENT = "serviceAccount:service-83244058244@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
SCOPE = "https://www.googleapis.com/auth/drive.file"
AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
OWNER = "https://www.googleapis.com/drive/v3/about?fields=user(emailAddress)"


def consent_url(client_id, redirect, state, verifier):
    """Google's page asking for drive.file alone, to be kept (offline), with a check that the answer is ours (PKCE)."""
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return AUTHORIZE + "?" + urllib.parse.urlencode({
        "client_id": client_id, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256",
    })


def answer(query, state):
    """The code in Google's answer, or SystemExit saying why there is none."""
    given = urllib.parse.parse_qs(query)
    if given.get("state") != [state]:
        raise SystemExit("The answer did not come from the page this script opened: nothing was saved.")
    if "error" in given:
        raise SystemExit(f"Google gave no permission ({given['error'][0]}): nothing was saved.")
    return given["code"][0]


def wait_for_answer(server, state, seconds=300):
    """Google sends the owner's browser back to this machine with a code; this catches it."""
    caught = []

    class Back(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.urlparse(self.path).query
            if "state=" in query:
                caught.append(query)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("Done. You can close this tab and go back to the terminal.".encode())

        def log_message(self, *args):
            pass

    server.RequestHandlerClass = Back
    server.timeout = 5
    ends = time.monotonic() + seconds
    while not caught and time.monotonic() < ends:
        server.handle_request()
    if not caught:
        raise SystemExit("No answer from Google within five minutes: nothing was saved.")
    return answer(caught[0], state)


def _open(request):
    """A request to Google, checked against certifi's certificates when they are there."""
    try:
        import certifi

        context = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        context = None
    return urllib.request.urlopen(request, timeout=60, context=context)


def _post(url, fields):
    with _open(urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode())) as r:
        return json.load(r)


def _gcloud(*args, data=None):
    done = subprocess.run(["gcloud", "--configuration", "umt", *args, "--project", PROJECT],
                          input=data, capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"gcloud {' '.join(args[:3])} failed: {done.stderr.strip()[-500:]}")
    return done


def keep(permission):
    """Into Secret Manager, readable by the agent alone; the secret is made the first time."""
    if subprocess.run(["gcloud", "--configuration", "umt", "secrets", "describe", SECRET, "--project", PROJECT],
                      capture_output=True).returncode != 0:
        _gcloud("secrets", "create", SECRET, "--replication-policy", "automatic")
    _gcloud("secrets", "add-iam-policy-binding", SECRET, "--member", AGENT, "--role",
            "roles/secretmanager.secretAccessor")
    _gcloud("secrets", "versions", "add", SECRET, "--data-file=-", data=json.dumps(permission))


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    client = json.loads(Path(args[0]).expanduser().read_text())["installed"]
    server = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
    redirect = f"http://127.0.0.1:{server.server_port}/"
    state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
    url = consent_url(client["client_id"], redirect, state, verifier)
    print("Google's permission page is opening in your browser. If it does not, open this address:\n" + url, flush=True)
    webbrowser.open(url)
    code = wait_for_answer(server, state)
    tokens = _post(TOKEN, {"code": code, "client_id": client["client_id"], "client_secret": client["client_secret"],
                           "redirect_uri": redirect, "grant_type": "authorization_code", "code_verifier": verifier})
    if tokens.get("scope", "").split() != [SCOPE] or "refresh_token" not in tokens:
        raise SystemExit(f"Google gave a different permission ({tokens.get('scope')}): nothing was saved.")
    request = urllib.request.Request(OWNER, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    with _open(request) as r:
        account = json.load(r)["user"]["emailAddress"]
    keep({"client_id": client["client_id"], "client_secret": client["client_secret"],
          "refresh_token": tokens["refresh_token"], "account": account})
    print(f"Saved. The agent may now make files in the Google Drive of {account}, and see only the files it makes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
