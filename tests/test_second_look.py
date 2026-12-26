"""The second look at bouquets: close-ups from all over the bunch tell the name and the material"""
import numpy as np
import pytest

import ui


def test_windows_are_squares_from_the_bunch(engine, photo):
    im = photo("vase_real.jpg")
    outline, boxes = engine.find(im)[:2]
    b = max(boxes, key=lambda b: (b[3] - b[1]) * (b[4] - b[2]))[1:]
    w = engine._windows(im, outline, b)
    assert 4 <= len(w) <= 10 and all(v.shape == (224, 224, 3) and v.dtype == np.uint8 for v in w)
    assert len(engine._windows(im, outline * 0, b)) == 2                        # no outline: still something to look at


def test_shares_of_the_materials(engine):
    x = engine.x
    assert x["surface_in"].shape[2] == x["surface_mean"].shape[1] == x["surface_std"].shape[1] == 576 + 2 * 384
    assert len({len(x["surface_" + k]) for k in ("mean", "std", "in", "in_b", "out", "out_b")}) == 1
    assert x["surface_out"].shape[1] == len(engine.info["scene"]["made"])
    for n in (4, 9, 14):
        p = engine._surface(np.random.RandomState(n).normal(size=(n, 1344)).astype(np.float32) * x["surface_std"][0] + x["surface_mean"][0])
        assert p.shape == (8,) and p.sum() == pytest.approx(1, abs=1e-5)


@pytest.mark.parametrize("name, looks", [("sunflower_cut.jpg", 0), ("hibiscus_upside_down.jpg", 0), ("vase_real.jpg", 1), ("crochet_roses.jpg", 1)])
def test_second_look_only_when_it_is_needed(engine, photo, monkeypatch, name, looks):
    seen, real = [], engine._windows
    monkeypatch.setattr(engine, "_windows", lambda *a, **k: seen.append(1) or real(*a, **k))
    engine.analyse(photo(name))
    assert len(seen) == looks


def test_a_bouquet_is_named_from_its_single_flowers(engine, photo):
    r = engine.analyse(photo("vase_real.jpg"))
    assert r["flower"] == "peony" and r["verdict"] == "flower" and r["prob"] > 0.6 and r["bunch"] >= 0.6
    assert r["top"][0] == ("peony", r["prob"]) and r["probs"].sum() <= 1.001


def test_a_single_flower_keeps_its_name(engine, photo):
    assert all("bunch" not in engine.analyse(photo(n)) for n in ("lotus.jpg", "oriental_lily.jpg", "several_flowers.jpg"))


def test_close_ups_that_disagree_give_no_name(engine, photo, monkeypatch):
    monkeypatch.setattr(engine, "_bunch", lambda f: (np.eye(len(engine.classes))[0] * 0.9, 0.3))
    r = engine.analyse(photo("vase_real.jpg"))
    assert "bunch" not in r and r["verdict"] == "unsure"


@pytest.mark.parametrize("share, agree, name", [(1.0, 1.0, "rose"), (1.0, 0.7, "sunflower"), (0.85, 1.0, "sunflower")])
def test_close_ups_overrule_a_name_only_when_they_are_nearly_certain(engine, photo, monkeypatch, share, agree, name):
    scene = engine.scene
    monkeypatch.setattr(engine, "scene", lambda whole, close, wide, closeups=None: closeups() is None or dict(scene(whole, close, wide), vase=True))
    monkeypatch.setattr(engine, "_bunch", lambda f: (np.eye(len(engine.classes))[engine.classes.index("rose")] * share, agree))
    r = engine.analyse(photo("sunflower_cut.jpg"))
    assert r["flower"] == name and ("bunch" in r) == (name == "rose")


def test_the_app_says_when_it_cannot_know(engine, photo):
    s = engine.analyse(photo("vase_real.jpg"))["scene"]
    assert s["vase"] and s["material"] is None and not s["maybe"]
    title, text = ui.scene_words(dict(s, crafted=0.25))
    assert title == "Flower vase, probably with real flowers" and "silk" in text
    assert ui.scene_words(dict(s, crafted=0.05))[0] == "Flower vase with real flowers"


def test_kew_is_explained(engine, monkeypatch):
    out = []
    monkeypatch.setattr(ui, "show", out.append)
    ui.sources(engine.flowers["egret_orchid"])
    assert "list of plant names" in out[0] and "no description" in out[0] and "Pecteilis radiata" in out[0]


@pytest.mark.parametrize("scale", [1, 0.6])
def test_the_tall_flower_keeps_its_tip(engine, photo, scale):
    import cv2
    im = photo("queen_of_andes.jpg")
    im = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    c = engine.cut_out(engine.analyse(im))
    assert c.shape[2] == 4 and (c[..., 3] > 128).any()
    rows = np.where((c[..., 3] > 128).any(1))[0]
    assert rows[-1] - rows[0] > 1.2 * np.ptp(np.where((c[..., 3] > 128).any(0))[0]) * 0.8
