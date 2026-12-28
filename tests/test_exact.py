"""Vases, handmade flowers and the exact kind of a flower"""
import json
import os

import numpy as np
import pytest

import ui
from flower_engine import APP_DIR, centre_view, main_colour, to_gray

KINDS = json.load(open(os.path.join(APP_DIR, "data", "kinds.json"), encoding="utf-8"))


def test_every_kind_has_a_row_in_the_model(engine):
    assert len(KINDS) == len(engine.x["kind_w"]) == len(engine.x["kind_b"])
    assert len(engine.info["scene"]["holders"]) == len(engine.x["hold_b"]) and len(engine.info["scene"]["made"]) == len(engine.x["made_b"])
    assert set(engine.info["scene"]["crafted"]) == set(ui.MATERIAL)


@pytest.mark.parametrize("k", KINDS, ids=lambda k: f"{k['parent']}-{k['kind']}")
def test_kinds_are_complete(k, engine):
    f = engine.flowers[k["parent"]]
    assert k["name"] and k["sci"] and k["mark"].endswith(".") and k["fact"].endswith(".") and k["native"]
    g = ui.exact(f, k, engine.flowers)
    assert g["name"] == k["name"] and g["id"] == f["id"] and g["part_of"] == f["name"]
    assert " Group" not in ui.kew_url(g) and " " not in ui.wiki_url(g)


def test_kinds_have_different_names():
    names = [k["name"] for k in KINDS]
    assert len(set(names)) == len(names)


def test_flowers_with_kinds_have_at_least_two(engine):
    assert all(len(rows) > 1 for rows in engine.group.values())


def test_only_kinds_of_the_same_flower_are_compared(engine, photo):
    r = engine.analyse(photo("krishna_kamal_bw.jpg"))
    assert r["kinds"] and {engine.kinds[i]["parent"] for i, _ in r["kinds"]} == {"passion_flower"}
    assert sum(p for _, p in r["kinds"]) == pytest.approx(1, abs=1e-4)


def test_a_flower_without_kinds(engine, photo):
    r = engine.analyse(photo("white_bat_flower.jpg"))
    assert r["kinds"] == [] and r["kind"] is None


def test_exact_lily(engine, photo):
    r = engine.analyse(photo("oriental_lily.jpg"))
    assert r["flower"] == "lily" and engine.kinds[r["kind"]]["name"] == "Oriental Lily"


@pytest.mark.parametrize("name, flower, kind", [("teddy_bear_sunflower.jpg", "sunflower", "Teddy Bear Sunflower"), ("double_lenten_rose.jpg", "hellebore", "Double Lenten Rose"), ("black_petunia.jpg", "petunia", "Black Velvet Petunia")])
def test_double_and_black_varieties_keep_their_flower(engine, photo, name, flower, kind):
    """A Teddy Bear sunflower was once taken for a dahlia: it has no disc and no ring of petals."""
    r = engine.analyse(photo(name))
    assert r["verdict"] == "flower" and r["flower"] == flower and engine.kinds[r["kind"]]["name"] == kind


def test_american_wisteria(engine, photo):
    r = engine.analyse(photo("american_wisteria.jpg"))
    assert r["flower"] == "wisteria" and engine.kinds[r["kind"]]["name"] == "American Wisteria"


def test_kinds_that_look_alike_need_more_certainty(engine, photo):
    view = centre_view(photo("american_wisteria.jpg"))
    views = engine.run([view, to_gray(view)])
    share = engine.exact("wisteria", views, [1, 1])[0][1]
    limits = engine.info["exact"]["sure_in"]
    keep = dict(limits)
    try:
        limits["wisteria"] = share + 1e-3
        assert engine._closest_kind("wisteria", views, [1, 1], True)[2] is None
        limits["wisteria"] = share - 1e-3
        assert engine._closest_kind("wisteria", views, [1, 1], True)[2] is not None
    finally:
        limits.clear()
        limits.update(keep)


def test_well_known_variety_only_in_its_colour(engine):
    k = next(k for k in KINDS if k["name"] == "Double Lenten Rose")
    f = engine.flowers["hellebore"]
    assert ui.exact(f, k, engine.flowers, "green")["variety"] == "Double Ellen Green"
    assert "Double Ellen Green" in ui.label(ui.exact(f, k, engine.flowers, "green"), "")
    assert ui.exact(f, k, engine.flowers, "pink")["variety"] == "" and "looks like the variety" not in ui.label(ui.exact(f, k, engine.flowers, "pink"), "")


def test_main_colour_counts_green():
    im = np.full((80, 80, 3), (150, 190, 90), np.uint8)
    assert main_colour(im, np.ones((80, 80))) == "green" and main_colour(im, np.zeros((80, 80))) == ""


def test_apricot_rose_with_pale_edges_gets_its_varieties(engine):
    apricot, pale, yellow = (252, 174, 102), (243, 227, 234), (240, 205, 60)
    rose = np.full((100, 100, 3), apricot, np.uint8)
    rose[:, 55:] = pale
    assert main_colour(rose, np.ones((100, 100))) == "apricot"
    rose[:, 55:] = yellow                                   # a golden rose like 'Graham Thomas'
    assert main_colour(rose, np.ones((100, 100))) == "orange"
    k = next(k for k in KINDS if k["name"] == "English Rose")
    f = ui.exact(engine.flowers["rose"], k, engine.flowers, "apricot")
    assert "looks like the variety 'Juliet' or 'Sweet Juliet'." in ui.label(f, "")
    assert "variety '" not in ui.label(ui.exact(engine.flowers["rose"], k, engine.flowers, "orange"), "")


@pytest.mark.parametrize("name, vase, material", [("vase_real.jpg", True, None), ("vase_paper.jpg", True, "paper"), ("crochet_roses.jpg", False, "cloth")])
def test_vases(engine, photo, name, vase, material):
    s = engine.analyse(photo(name))["scene"]
    assert s["vase"] == vase and s["material"] == material


@pytest.mark.parametrize("name", ["lotus.jpg", "lotus_yellow.jpg", "hibiscus_upside_down.jpg", "sunflower_cut.jpg", "gloriosa.jpg", "white_bat_flower.jpg", "brahma_kamal.jpg", "flying_duck_orchid.jpg", "happy_alien.jpg",
                                  "darth_vader.jpg", "queen_of_andes.jpg", "medusa_orchid.jpg", "giant_slipper.jpg"])
def test_real_flowers_are_not_called_handmade(engine, photo, name):
    s = engine.analyse(photo(name))["scene"]
    assert s["material"] is None and not s["vase"]


def words(**k):
    s = dict(vase=False, material=None, picture=False, dried=False, maybe=False, crafted=0.05)
    s.update(k)
    return ui.scene_words(s)


def test_words_for_the_scene():
    assert words() is None
    assert words(vase=True)[0] == "Flower vase with real flowers"
    assert words(vase=True, material="paper")[0] == "Handmade flower vase" and "paper" in words(vase=True, material="paper")[1]
    assert words(vase=True, material="plastic")[0] == "Flower vase with artificial flowers"
    assert words(material="cloth")[0] == "Handmade flowers"
    assert "may be artificial" in words(vase=True, maybe=True)[1]
    assert words(vase=True, picture=True)[0] == "A picture of a flower vase" and "painting" in words(vase=True, picture=True)[1]
    assert words(picture=True)[0] == "A picture of a flower"


def test_painting_a_lotus_does_not_change_its_kind(engine, photo):
    a, b = engine.analyse(photo("lotus.jpg")), engine.analyse(photo("lotus_yellow.jpg"))
    assert b["kind"] in (None, a["kind"])


def test_share_card_and_pdf_of_an_exact_kind(engine, photo):
    from report import build_sheet
    from share import share_card
    r = engine.analyse(photo("oriental_lily.jpg"))
    r["cut"] = engine.cut_out(r)
    f = ui.exact(engine.flowers["lily"], engine.kinds[r["kind"]], engine.flowers)
    assert build_sheet(f, r)[:4] == b"%PDF"
    assert share_card(f["name"], f["hindi"], f["sci"], "", f["about"][0], r["cut"])[:4] == b"\x89PNG"
