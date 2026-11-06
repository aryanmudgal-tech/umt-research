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
    assert words.startswith("**Pictures of this problem**: DP600 bar.")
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
