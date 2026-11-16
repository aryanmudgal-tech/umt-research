"""Offline tests for the pictures the server draws and hands over as links (agent/plot_links.py).

Cloud Storage is replaced by a list that keeps what would be saved, so these
check that every picture is a real image saved under its own name, that each
link points at it in the bucket, and that the words around the links are fixed.
No API calls.
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from agent import plot_links  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n"
BAR = {
    "title": "DP600 bar",
    "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064},
    "material": {"name": "DP600"},
    "supports": "simply supported",
    "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}],
    "analysis": {"type": "static"},
}


class Bucket:
    """What would be saved in the bucket: the name and the first bytes of each picture."""

    def __init__(self):
        self.saved = {}

    def __call__(self, path, name):
        self.saved[name] = Path(path).read_bytes()[:8]


def test_each_picture_is_saved_in_the_bucket_and_linked_by_what_it_shows():
    bucket = Bucket()
    out = plot_links.pictures(json.dumps(BAR), upload=bucket)
    assert out["title"] == "DP600 bar" and out["passed"] is True
    assert [p["shows"] for p in out["pictures"]] == [
        "carried stress (equivalent), over the body", "carried stress (equivalent), along the span",
        "axial stress σxx, over the body", "axial stress σxx, along the span",
    ]
    assert set(bucket.saved.values()) == {PNG}
    folder = re.escape("https://storage.cloud.google.com/umt-plots-gen-lang-client-0841593868/")
    for picture in out["pictures"]:
        # named for his account: a browser with several signed in would otherwise open it with the first
        name = re.fullmatch(folder + r"(\d{4}-\d\d-\d\d/\d{6}-dp600-bar-[0-9a-f]{8}/[a-z0-9_]+\.png)"
                            + re.escape("?authuser=cemalbasaran1@gmail.com"), picture["link"]).group(1)
        assert name in bucket.saved


def test_two_requests_never_share_a_picture():
    bucket = Bucket()
    plot_links.pictures(BAR, upload=bucket)
    plot_links.pictures(BAR, upload=bucket)
    assert len(bucket.saved) == 8 and len({name.rsplit("/", 1)[0] for name in bucket.saved}) == 2


def test_fatigue_has_both_readings_and_the_tsi_against_cycles():
    out = plot_links.pictures({**BAR, "analysis": {"type": "fatigue", "frequency": 30, "max_cycles": 1000}},
                              upload=Bucket())
    shown = [p["shows"] for p in out["pictures"]]
    assert "TSI, reading A, over the body" in shown and "TSI, reading B, along the span" in shown
    assert shown[-1] == "largest TSI against cycles"


def test_the_words_around_the_links_are_fixed_and_every_link_is_on_its_own_line():
    out = plot_links.pictures(BAR, upload=Bucket())
    words = plot_links.text(out)
    assert words.startswith("**Pictures of this problem**: DP600 bar, drawn from the solver's solution, with the "
                            "checks of its report.")
    assert "for the Google account of this agent's project, cemalbasaran1@gmail.com" in words
    assert "the pictures are not public" in words
    for number, picture in enumerate(out["pictures"], 1):
        assert f"\n{number}. {picture['shows']}: {picture['link']}" in words
    assert "NOT VERIFIED" not in words
    assert "**NOT VERIFIED**" in plot_links.text({**out, "passed": False})


def test_a_result_that_failed_a_check_is_still_drawn():
    out = plot_links.pictures({**BAR, "mesh": {"along": 2, "across": 2, "order": 1}}, upload=Bucket())
    assert out["passed"] is False and len(out["pictures"]) == 4


def test_no_pictures_and_a_reason_when_there_is_nothing_to_draw_or_to_solve():
    bucket = Bucket()
    vibration = {**BAR, "material": {"E": 210e9, "nu": 0.3, "density": 7894}, "analysis": {"type": "vibration"}}
    assert "nothing to draw" in plot_links.pictures(vibration, upload=bucket)["error"]
    assert "welded" in plot_links.pictures({**BAR, "supports": "welded"}, upload=bucket)["error"]
    assert bucket.saved == {}


def test_a_picture_that_cannot_be_saved_gives_a_reason_and_no_links():
    def refused(path, name):
        raise PermissionError("403 the agent may not write to the bucket")

    out = plot_links.pictures(BAR, upload=refused)
    assert out == {"error": "the pictures were drawn but could not be saved for the user to open: "
                            "PermissionError: 403 the agent may not write to the bucket"}


def kept_in_drive(title, saved):
    assert all(Path(path).read_bytes()[:8] == PNG for _, path in saved)
    return {"place": "drive", "account": "owner@example.com", "folder": "https://drive.google.com/drive/folders/f1",
            "pictures": [{"shows": shows, "link": f"https://drive.google.com/file/d/p{n}/view"}
                         for n, (shows, _) in enumerate(saved, 1)]}


def test_with_a_drive_the_pictures_go_there_and_the_words_say_where():
    bucket = Bucket()
    out = plot_links.pictures(BAR, upload=bucket, drive=kept_in_drive)
    assert out["place"] == "drive" and len(out["pictures"]) == 4 and bucket.saved == {}
    words = plot_links.text(out)
    assert ("They are in the Google Drive of owner@example.com, in a folder of their own inside the folder "
            "UMT agent graphs: https://drive.google.com/drive/folders/f1") in words
    assert "\n1. carried stress (equivalent), over the body: https://drive.google.com/file/d/p1/view" in words
    assert "not public" not in words  # those words are about the bucket


def test_without_a_drive_permission_the_pictures_go_to_the_bucket_as_before():
    def not_set_up(title, saved):
        raise plot_links.drive_graphs.NotSetUp("no permission")

    bucket = Bucket()
    out = plot_links.pictures(BAR, upload=bucket, drive=not_set_up)
    assert out["place"] == "bucket" and len(bucket.saved) == 4 and "drive_refused" not in out
    assert "Google Drive" not in plot_links.text(out)


def test_when_drive_refuses_the_pictures_still_come_from_the_bucket_with_the_reason():
    def refused(title, saved):
        raise RuntimeError("Google Drive refused (403): The user has not granted the app access")

    bucket = Bucket()
    out = plot_links.pictures(BAR, upload=bucket, drive=refused)
    assert out["place"] == "bucket" and len(bucket.saved) == 4
    assert out["drive_refused"] == "RuntimeError: Google Drive refused (403): The user has not granted the app access"
    assert "Google Drive did not take them (RuntimeError: Google Drive refused (403)" in plot_links.text(out)


def test_a_lapsed_weekly_permission_is_named_in_plain_words():
    def lapsed(title, saved):
        raise plot_links.drive_graphs.Lapsed(plot_links.drive_graphs.LAPSED)

    out = plot_links.pictures(BAR, upload=Bucket(), drive=lapsed)
    assert out["place"] == "bucket"
    assert ("Google Drive did not take them (the weekly permission to save in Google Drive has run out and "
            "needs renewing), so they are in the project's storage.") in plot_links.text(out)


def test_an_sn_curve_comes_back_as_one_picture():
    curve = {"title": "DP600 specimen", "shape": {"type": "bar", "length": 0.01, "area": 3.2e-5}, "model": "1d",
             "material": {"name": "DP600"}, "supports": "cantilever",
             "analysis": {"type": "sn_curve", "frequency": 30, "amplitudes": [300e6, 275e6]}}
    out = plot_links.pictures(curve, upload=Bucket())
    assert [p["shows"] for p in out["pictures"]] == ["stress amplitude against cycles to crack initiation"]


def test_the_entropy_of_vacancies_comes_back_as_its_pictures():
    out = plot_links.pictures({"title": "Vacancies", "material": {"name": "DP600"},
                               "analysis": {"type": "vacancy_entropy", "mechanism": "configurational"}}, upload=Bucket())
    assert [p["shows"] for p in out["pictures"]] == ["configurational entropy against temperature"]


def test_the_notes_of_the_report_go_back_to_the_model_with_the_pictures():
    # live, asked why a curve differed from the paper, the agent solved again only to read the notes
    out = plot_links.pictures({"title": "Vacancies", "material": {"name": "DP600"},
                               "analysis": {"type": "vacancy_entropy", "mechanism": "configurational"}}, upload=Bucket())
    assert any("Table 3 of Lee & Basaran (2022)" in note for note in out["notes"])
    assert "Table 3" not in plot_links.text(out)  # the professor reads the links; the notes are for the model
