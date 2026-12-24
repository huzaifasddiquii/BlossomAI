"""The model must keep its promises: shape beats colour, any angle, several flowers, and no flower."""
import io

import numpy as np
import pytest
from PIL import Image

from flower_engine import read_image, repaint, shift_hue, to_gray


@pytest.mark.parametrize("name, flower", [("lotus.jpg", "lotus"), ("lotus_yellow.jpg", "lotus"), ("hibiscus_upside_down.jpg", "hibiscus"),
                                          ("sunflower_cut.jpg", "sunflower"), ("krishna_kamal_bw.jpg", "passion_flower"), ("gloriosa.jpg", "gloriosa")])
def test_samples(engine, photo, name, flower):
    r = engine.analyse(photo(name))
    assert r["verdict"] == "flower" and r["flower"] == flower


def test_colour_does_not_change_the_name(engine, photo):
    im = photo("lotus.jpg")
    for changed in (repaint(im, 52), repaint(im, 225), shift_hue(im, 140), to_gray(im), 255 - im, im[::-1, ::-1].copy()):
        assert engine.analyse(changed)["flower"] == "lotus"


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


def test_broken_and_tiny_files_give_a_clear_message():
    with pytest.raises(ValueError, match="could not be opened"):
        read_image(b"this is not a picture")
    buf = io.BytesIO()
    Image.new("RGB", (20, 20)).save(buf, "PNG")
    with pytest.raises(ValueError, match="too small"):
        read_image(buf.getvalue())
