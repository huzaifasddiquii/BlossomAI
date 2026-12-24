"""Every flower must have complete facts, a drawing and a class in the model."""
import json
import os
import re

import pytest

from flower_engine import APP_DIR
from glyphs import glyph, main_colour
from ui import USE_NAMES

FLOWERS = json.load(open(os.path.join(APP_DIR, "data", "flowers.json"), encoding="utf-8"))
INFO = json.load(open(os.path.join(APP_DIR, "model", "model_info.json"), encoding="utf-8"))


def test_model_and_library_match():
    ids = [f["id"] for f in FLOWERS]
    assert len(ids) == len(set(ids))
    assert set(INFO["classes"]) | set(INFO["extended"]) == set(ids)
    assert not set(INFO["classes"]) & set(INFO["extended"])


@pytest.mark.parametrize("f", FLOWERS, ids=lambda f: f["id"])
def test_facts_are_complete(f):
    for k in ("name", "hindi", "also", "sci", "authors", "family", "family_common", "kind", "native", "season", "origin", "discovered", "pattern"):
        assert f[k].strip(), k
    assert f["months"] and all(1 <= m <= 12 for m in f["months"])
    assert 3 <= len(f["about"]) <= 4
    assert f["uses"] and all(k in USE_NAMES and t for k, t in f["uses"])
    assert re.search(r"\b1[5-9]\d\d\b|\b20\d\d\b", f["discovered"]), "the year of the scientific name is missing"
    assert f["tox"] in (0, 1, 2, 3) and (not f["tox"] or f["note"]), "a warning needs a reason"


@pytest.mark.parametrize("f", FLOWERS, ids=lambda f: f["id"])
def test_every_flower_has_a_drawing(f):
    assert glyph(f["id"], 50).startswith("<svg") and re.fullmatch(r"#[0-9a-fA-F]{6}", main_colour(f["id"]))
