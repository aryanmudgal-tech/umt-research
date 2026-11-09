"""Offline tests for opening the professor's Google Drive files (agent/drive_files.py).

Google Drive is replaced by a dictionary of files, so these check which links are
followed, what a folder lists, and that each kind of file reaches the model as a
part it can read: a picture, a PDF, a Google Doc exported as a PDF, or a Word
file as its text and pictures. No API calls.
"""

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from agent import drive_files as drive  # noqa: E402

FOLDER_ID = "1AbCdEfGhIjKlMnOp"
PNG = b"\x89PNG\r\n\x1a\n" + b"beam figure"
PDF = b"%PDF-1.7 notes"


def word_file():
    document = (
        '<w:document><w:body>'
        '<w:p><w:r><w:t>Beam of length </w:t></w:r><w:r><w:t xml:space="preserve">7 m &amp; 300 mm deep.</w:t></w:r></w:p>'
        '<w:p><m:oMath><m:r><m:t>σ = M y / I</m:t></m:r></m:oMath></w:p>'
        '<w:p><w:pPr/></w:p>'
        '</w:body></w:document>'
    )
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as word:
        word.writestr("word/document.xml", document)
        word.writestr("word/media/image1.png", PNG)
        word.writestr("word/media/image2.emf", b"a drawing the model cannot read")
    return data.getvalue()


FILES = {
    FOLDER_ID: ({"name": "UMT figures", "mimeType": drive.FOLDER}, None),
    "1pictureOfTheBeam": ({"name": "beam.png", "mimeType": "image/png", "modifiedTime": "2026-11-09T10:00:00Z"}, PNG),
    "1notesAsPdf000000": ({"name": "notes.pdf", "mimeType": "application/pdf"}, PDF),
    "1googleDocument00": ({"name": "Problem 3", "mimeType": "application/vnd.google-apps.document"}, None),
    "1wordDocument0000": ({"name": "problem.docx", "mimeType": drive.WORD}, word_file()),
    "1aSpreadsheetXlsx": ({"name": "data.xlsx", "mimeType": "application/vnd.ms-excel"}, b"PK"),
}


class Drive:
    """Answers the Drive API calls the module makes, from FILES, and keeps them."""

    def __init__(self, files=FILES):
        self.files, self.asked = dict(files), []

    def __call__(self, url, params):
        self.asked.append((url, params))
        if url == drive.FILES:  # a folder's list
            children = [{"id": i, **about} for i, (about, _) in self.files.items() if i != FOLDER_ID]
            return 200, json.dumps({"files": children}).encode()
        file_id, _, export = url[len(drive.FILES) + 1:].partition("/")
        if file_id not in self.files:
            return 404, json.dumps({"error": {"code": 404, "message": f"File not found: {file_id}."}}).encode()
        about, data = self.files[file_id]
        if export:
            assert params == {"mimeType": "application/pdf"}
            return 200, b"%PDF exported " + about["name"].encode()
        if params.get("alt") == "media":
            return 200, data
        return 200, json.dumps({"id": file_id, **about}).encode()


@pytest.fixture
def google(monkeypatch):
    fake = Drive()
    monkeypatch.setattr(drive, "_get", fake)
    return fake


@pytest.mark.parametrize("link, expected", [
    (f"https://drive.google.com/drive/folders/{FOLDER_ID}?usp=sharing", FOLDER_ID),
    (f"https://drive.google.com/drive/u/3/folders/{FOLDER_ID}", FOLDER_ID),
    ("https://drive.google.com/file/d/1pictureOfTheBeam/view?usp=drive_link", "1pictureOfTheBeam"),
    ("https://docs.google.com/document/d/1googleDocument00/edit", "1googleDocument00"),
    ("https://drive.google.com/open?id=1pictureOfTheBeam", "1pictureOfTheBeam"),
    ("  1pictureOfTheBeam ", "1pictureOfTheBeam"),
])
def test_drive_and_docs_links_give_their_id(link, expected):
    assert drive.drive_id(link) == expected


@pytest.mark.parametrize("link", [
    f"https://example.com/drive/folders/{FOLDER_ID}",
    f"http://drive.google.com/drive/folders/{FOLDER_ID}",
    f"https://drive.google.com.example.com/drive/folders/{FOLDER_ID}",
    "the beam photo",
    "https://drive.google.com/drive/my-drive",
])
def test_no_other_site_is_followed(link):
    assert drive.drive_id(link) is None


def test_a_folder_lists_its_files_by_what_they_are(google):
    out = drive.list_folder(f"https://drive.google.com/drive/folders/{FOLDER_ID}")
    assert out["folder"] == "UMT figures"
    kinds = {f["name"]: f["kind"] for f in out["files"]}
    assert kinds["beam.png"] == "picture" and kinds["notes.pdf"] == "PDF"
    assert kinds["Problem 3"] == "Google Doc" and kinds["problem.docx"] == "Word document"
    assert kinds["data.xlsx"].startswith("cannot be opened (application/vnd.ms-excel)")
    assert {"name": "beam.png", "id": "1pictureOfTheBeam", "kind": "picture", "modified": "2026-11-09"} in out["files"]
    assert google.asked[-1][1]["q"] == f"'{FOLDER_ID}' in parents and trashed = false"


def test_a_folder_that_is_not_shared_says_whom_to_share_it_with(google):
    out = drive.list_folder("https://drive.google.com/drive/folders/1notSharedWithUs")
    assert drive.AGENT_ADDRESS in out["error"] and "Viewer" in out["error"]


def test_a_file_link_given_as_a_folder_and_a_folder_given_as_a_file_are_told_apart(google):
    assert "not a folder" in drive.list_folder("https://drive.google.com/file/d/1pictureOfTheBeam/view")["error"]
    assert "is a folder" in drive.open_file(f"https://drive.google.com/drive/folders/{FOLDER_ID}")["error"]


def test_a_picture_reaches_the_model_as_it_is(google):
    out = drive.open_file("1pictureOfTheBeam")
    assert out["opened"] == "beam.png" and out["kind"] == "picture"
    assert out["picture"].inline_data.mime_type == "image/png" and out["picture"].inline_data.data == PNG


def test_a_pdf_and_a_google_doc_reach_the_model_as_pdfs(google):
    pdf = drive.open_file("https://drive.google.com/file/d/1notesAsPdf000000/view")
    assert pdf["document"].inline_data.mime_type == "application/pdf" and pdf["document"].inline_data.data == PDF
    doc = drive.open_file("https://docs.google.com/document/d/1googleDocument00/edit")
    assert doc["kind"] == "Google Doc"
    assert doc["document"].inline_data.data == b"%PDF exported Problem 3"  # exported, so its pictures come too


def test_a_word_file_reaches_the_model_as_its_text_and_its_pictures(google):
    out = drive.open_file("1wordDocument0000")
    assert out["text"] == "Beam of length 7 m & 300 mm deep.\nσ = M y / I"
    assert [p.inline_data.data for p in out["pictures"]] == [PNG]
    assert out["pictures_left_out"] == 1  # the drawing in a format the model cannot read


def test_a_file_the_model_cannot_read_and_a_link_to_elsewhere_give_reasons(google):
    assert "save it as a PDF" in drive.open_file("1aSpreadsheetXlsx")["error"]
    assert "not a Google Drive link" in drive.open_file("https://example.com/file/d/1pictureOfTheBeam")["error"]
    assert google.asked[-1][0].endswith("1aSpreadsheetXlsx")  # nothing was asked of the other site


def test_a_picture_too_large_is_scaled_down_and_stays_whole(google):
    pixels = np.random.default_rng(0).integers(110, 146, size=(3000, 4000, 3), dtype=np.uint8)
    large = io.BytesIO()
    Image.fromarray(pixels).save(large, "PNG", compress_level=1)
    assert large.tell() > drive.LARGEST
    google.files["1aVeryLargePhoto0"] = ({"name": "photo.png", "mimeType": "image/png"}, large.getvalue())
    out = drive.open_file("1aVeryLargePhoto0")
    blob = out["picture"].inline_data
    assert blob.mime_type == "image/jpeg" and len(blob.data) <= drive.LARGEST
    assert Image.open(io.BytesIO(blob.data)).size == (3072, 2304)


def test_a_document_too_large_is_refused_with_its_size(google, monkeypatch):
    monkeypatch.setattr(drive, "LARGEST", 10)
    assert "too large to open" in drive.open_file("1notesAsPdf000000")["error"]
