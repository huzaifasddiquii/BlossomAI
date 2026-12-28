"""The model must keep its promises: shape beats colour, any angle, several flowers, and no flower."""
import io

import numpy as np
import pytest
from PIL import Image

from flower_engine import ANIMALS, APES, LOADED, read_image, repaint, shift_hue, to_gray, what_is_it


@pytest.mark.parametrize("name, flower", [("lotus.jpg", "lotus"), ("lotus_yellow.jpg", "lotus"), ("hibiscus_upside_down.jpg", "hibiscus"),
                                          ("sunflower_cut.jpg", "sunflower"), ("krishna_kamal_bw.jpg", "passion_flower"), ("gloriosa.jpg", "gloriosa"),
                                          ("white_bat_flower.jpg", "white_bat_flower"), ("flying_duck_orchid.jpg", "flying_duck_orchid"), ("brahma_kamal.jpg", "brahma_kamal"), ("happy_alien.jpg", "happy_alien"),
                                          ("darth_vader.jpg", "darth_vader"), ("queen_of_andes.jpg", "queen_of_andes"), ("medusa_orchid.jpg", "medusa_orchid"), ("giant_slipper.jpg", "kovachii")])
def test_samples(engine, photo, name, flower):
    r = engine.analyse(photo(name))
    assert r["verdict"] == "flower" and r["flower"] == flower


def test_colour_does_not_change_the_name(engine, photo):
    im = photo("lotus.jpg")
    for changed in (repaint(im, 52), repaint(im, 225), shift_hue(im, 140), to_gray(im), 255 - im, im[::-1, ::-1].copy()):
        assert engine.analyse(changed)["flower"] == "lotus"


@pytest.mark.parametrize("name", ["white_bat_flower", "flying_duck_orchid", "happy_alien", "darth_vader", "medusa_orchid"])
def test_a_rare_flower_keeps_its_name_without_colour(engine, photo, name):
    im = photo(name + ".jpg")
    for changed in (to_gray(im), 255 - im, im[::-1, ::-1].copy()):
        assert engine.analyse(changed)["top"][0][0] == name


def test_a_cut_out_on_white_paper_is_still_recognised(engine, photo):
    r = engine.analyse(photo("flying_duck_orchid.jpg"))
    cut = engine.cut_out(r)
    a = cut[..., 3:].astype(np.float32) / 255
    paper = (cut[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
    assert engine.analyse(np.pad(paper, ((40, 40), (40, 40), (0, 0)), constant_values=255))["top"][0][0] == "flying_duck_orchid"


def test_model_files_fit_together(engine):
    h, n = engine.h, len(engine.classes)
    assert h["species_w"].shape[0] == h["species_out"].shape[0] == len(h["free_usual"]) == n
    assert h["names_own"].max() < n and not ((h["names_own"] >= 0) & (h["names_free"] == 1)).any()
    assert len(engine.t["familiar"]) == 9 and set(engine.classes) == set(engine.flowers)


def test_cat_is_not_a_flower(engine, photo):
    r = engine.analyse(photo("cat.jpg"))
    assert r["verdict"] == "not_flower" and r["things"][0][0] == "cat"
    assert engine.analyse(photo("cat.jpg"), force=True)["verdict"] != "not_flower"          # "look again" button


@pytest.mark.parametrize("fill", [0, 127, 255])
def test_blank_picture_is_not_a_flower(engine, fill):
    assert engine.analyse(np.full((300, 400, 3), fill, np.uint8))["verdict"] == "not_flower"


def test_noise_is_not_a_flower(engine):
    assert engine.analyse(np.random.default_rng(0).integers(0, 256, (300, 400, 3), dtype=np.uint8))["verdict"] == "not_flower"


def test_several_flowers(engine, photo):
    r = engine.analyse(photo("several_flowers.jpg"))
    found = {b["flower"] for b in r["boxes"] if b["gate"] > 0.5}
    assert r["flower"] == "rose" and len(found) >= 3
    j = next(i for i, b in enumerate(r["boxes"]) if b["flower"] == "hibiscus")
    assert engine.analyse(photo("several_flowers.jpg"), pick=j)["flower"] == "hibiscus"


def test_the_cut_out_is_never_an_empty_page(engine, photo):
    r = engine.analyse(photo("lotus.jpg"))
    r["outline"] = r["outline"] * 0.4                       # an unsure outline
    assert (engine.cut_out(r)[..., 3] > 128).mean() > 0.2


def test_a_very_tall_flower_is_seen_as_a_whole(engine, photo):
    r = engine.analyse(photo("queen_of_andes.jpg"))
    h = r["image"].shape[0]
    assert r["found"] and r["flower"] == "queen_of_andes"
    assert r["box"][3] - r["box"][1] > 0.6 * h                 # the spike and the leaves under it, not only one of them


def test_a_box_grows_to_the_whole_outline_but_not_over_its_neighbour():
    from flower_engine import FlowerEngine
    solid = np.zeros((56, 56), np.uint8)
    solid[4:50, 20:28] = 1                                     # one tall flower, the box holds its lower half
    (b,), cell = FlowerEngine._whole_flower([(0.9, 150, 200, 240, 410)], solid, 8), 8
    assert b[2] == 4 * cell and b[4] == 410
    two = [(0.9, 150, 20, 240, 190), (0.8, 150, 210, 240, 400)]
    assert FlowerEngine._whole_flower(two, solid, 8) == two    # two flowers that touch stay two


def test_heatmap_and_cut_out(engine, photo):
    r = engine.analyse(photo("lotus.jpg"))
    heat = engine.heatmap(r)
    assert heat.shape == r["image"].shape[:2] and 0 <= heat.min() and heat.max() <= 1
    x0, y0, x1, y1 = [int(v) for v in r["box"]]
    assert heat[y0:y1, x0:x1].mean() > 2 * heat.mean() * 0.6
    cut = engine.cut_out(r)
    assert cut.shape[2] == 4 and 0.2 < (cut[..., 3] > 127).mean() < 1


@pytest.mark.parametrize("shape", [(60, 60), (64, 900), (900, 64), (2400, 1800)])
def test_odd_sizes(engine, photo, shape):
    im = np.asarray(Image.fromarray(photo("lotus.jpg")).resize(shape[::-1]))
    buf = io.BytesIO()
    Image.fromarray(im).save(buf, "PNG")
    r = engine.analyse(read_image(buf.getvalue()))
    assert r["verdict"] in ("flower", "unsure", "not_flower")


def test_transparent_and_grey_files_open():
    for mode in ("RGBA", "L", "P", "1", "CMYK"):
        buf = io.BytesIO()
        Image.new(mode, (80, 60)).save(buf, "TIFF" if mode == "CMYK" else "PNG")
        assert read_image(buf.getvalue()).shape == (60, 80, 3)


def test_broken_colour_profile_does_not_stop_the_photo():
    buf = io.BytesIO()
    Image.new("RGB", (80, 60), (200, 40, 60)).save(buf, "JPEG", icc_profile=b"broken")
    assert read_image(buf.getvalue()).shape == (60, 80, 3)


def test_iphone_photo_opens():
    heif = pytest.importorskip("pillow_heif")
    heif.register_heif_opener()
    buf = io.BytesIO()
    Image.new("RGB", (80, 60), (200, 40, 60)).save(buf, "HEIF")
    assert read_image(buf.getvalue()).shape == (60, 80, 3)


@pytest.mark.parametrize("look", ["RGB", "RGBA"])
def test_avif_photo_from_a_website_opens(photo, look):
    im, buf = photo("lotus.jpg"), io.BytesIO()
    Image.fromarray(im).convert(look).save(buf, "AVIF", quality=80)
    got = read_image(buf.getvalue())
    assert got.shape == im.shape and np.abs(got.astype(int) - im).mean() < 6


def test_broken_and_tiny_files_give_a_clear_message():
    with pytest.raises(ValueError, match="could not be opened"):
        read_image(b"this is not a picture")
    buf = io.BytesIO()
    Image.new("RGB", (20, 20)).save(buf, "PNG")
    with pytest.raises(ValueError, match="too small"):
        read_image(buf.getvalue())


# ------------------------------------------------------------ words for pictures without a flower
@pytest.mark.parametrize("shares, answer", [
    ({"pizza": .8, "a plant": .07, "a person": .09, "bread": .02}, ("thing", "pizza", None)),                       # no "or perhaps a person"
    ({"a person": .89, "a plant": .09, "clothes": .01, "hat": .0}, ("person", "a person", None)),
    ({"a person": .47, "dog": .49, "a plant": .03, "sofa": .0}, ("person", "a person", "dog")),
    ({"a person": .14, "fish": .51, "a plant": .22, "crab": .02}, ("thing", "fish", None)),
    ({"a person": .37, "a plant": .48, "dog": .01, "cat": .0}, ("nothing", None, None)),               # it cannot place the picture
    ({"a person": .34, "a plant": .48, "bird": .04, "fish": .0}, ("maybe", "bird", None)),
    ({"a plant": .94, "a person": .04, "pot": .02, "vase": .0}, ("plant", "a plant", None)),
    ({"crayfish": .35, "lobster or shrimp": .3, "a plant": .1, "a person": .05}, ("thing", "crayfish", "lobster or shrimp")),
    ({"ape": .62, "a person": .32, "a plant": .03, "monkey": .01}, ("nothing", None, None)),           # never call somebody an ape
    ({"monkey": .93, "a person": .03, "a plant": .03, "ape": .01}, ("thing", "monkey", None)),
    ({"pig": .2, "a person": .3, "a plant": .3, "cow": .05}, ("nothing", None, None)),
    ({"gun": .15, "a person": .2, "a plant": .4, "bell tower": .1}, ("nothing", None, None)),           # weapons only when clear
    ({"gun": .7, "a person": .08, "a plant": .09, "hook": .01}, ("thing", "gun", None)),
])
def test_words_for_other_pictures(shares, answer):
    assert what_is_it(shares) == answer


def test_careful_words_exist(engine):
    assert (APES | ANIMALS | LOADED) <= set(engine.labels)
