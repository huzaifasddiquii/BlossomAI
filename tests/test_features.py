"""Bouquet scan, world map, share card and the second opinion."""
import io
import json
import os
import urllib.error

import cv2
import numpy as np
import pytest
from PIL import Image

import second_opinion
import ui
from flower_engine import APP_DIR
from share import URL, share_card

FLOWERS = {f["id"]: f for f in json.load(open(os.path.join(APP_DIR, "data", "flowers.json"), encoding="utf-8"))}


def test_bouquet_scan_names_every_flower(engine, photo):
    found = engine.scan(engine.analyse(photo("several_flowers.jpg")))
    assert [q["flower"] for q in found] == ["water_lily", "hibiscus", "rose", "frangipani", "nasturtium"] and all(q["sure"] for q in found)


def test_bouquet_scan_of_one_flower(engine, photo):
    assert [q["flower"] for q in engine.scan(engine.analyse(photo("lotus.jpg")))] == ["lotus"]


@pytest.mark.parametrize("fid", FLOWERS)
def test_every_flower_has_a_home_on_the_map(fid):
    world, home, moved = ui.regions(FLOWERS[fid]["sci"])
    if "×" in FLOWERS[fid]["sci"] and not home:
        return                                           # garden hybrids have no wild home
    assert home and not home & moved
    assert {a for _, _, a in world["dots"]} >= {a for a in home if world["areas"][a][1] != "Antarctica"}, "a home region without a dot"


@pytest.mark.parametrize("night", [False, True])
def test_share_card(engine, photo, night):
    f = FLOWERS["lotus"]
    im = Image.open(io.BytesIO(share_card(f["name"], f["hindi"], f["sci"], "Blooms: " + f["season"], f["about"][0], engine.cut_out(engine.analyse(photo("lotus.jpg"))), night)))
    assert im.size == (1080, 1350)
    assert cv2.QRCodeDetector().detectAndDecode(cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR))[0] == URL


def test_share_card_with_long_and_empty_texts():
    cut = np.full((40, 400, 4), 200, np.uint8)
    share_card("Yesterday-Today-and-Tomorrow Flower", "", "", "", "word " * 80, cut)


class Reply(io.BytesIO):
    pass


def test_second_opinion_reads_the_answer(monkeypatch):
    asked = {}

    def fake(req, timeout):
        asked.update(url=req.full_url, body=req.data, kind=req.get_header("Content-type"))
        s = lambda n: {"scientificNameWithoutAuthor": n}
        return Reply(json.dumps({"results": [{"score": .91, "species": {**s("Mimosa pudica"), "commonNames": ["sensitive plant"], "genus": s("Mimosa"), "family": s("Fabaceae")}},
                                             {"score": .04, "species": {**s("Mimosa pigra"), "commonNames": [], "genus": s("Mimosa"), "family": s("Fabaceae")}}]}).encode())
    monkeypatch.setattr(second_opinion.urllib.request, "urlopen", fake)
    got = second_opinion.ask(np.zeros((1500, 2000, 3), np.uint8), "secret")
    assert got["state"] == "ok" and got["names"][0]["sci"] == "Mimosa pudica" and got["names"][1]["common"] == ""
    assert "api-key=secret" in asked["url"] and b"image/jpeg" in asked["body"] and "boundary=" in asked["kind"]


@pytest.mark.parametrize("code, state", [(404, "nothing"), (429, "full"), (401, "key"), (500, "offline")])
def test_second_opinion_explains_problems(monkeypatch, code, state):
    def fake(req, timeout):
        raise urllib.error.HTTPError(req.full_url, code, "", {}, None)
    monkeypatch.setattr(second_opinion.urllib.request, "urlopen", fake)
    assert second_opinion.ask(np.zeros((50, 50, 3), np.uint8), "k") == dict(state=state, names=[])


def test_second_opinion_finds_our_own_sheet():
    assert second_opinion.in_library("Nelumbo nucifera", FLOWERS) == "lotus"
    assert second_opinion.in_library("Begonia rex", FLOWERS) == "begonia"           # this sheet stands for the whole genus
    assert second_opinion.in_library("Quercus robur", FLOWERS) is None


def test_without_a_key_nothing_is_sent(monkeypatch):
    monkeypatch.delenv("PLANTNET_KEY", raising=False)
    assert second_opinion.key() == ""
