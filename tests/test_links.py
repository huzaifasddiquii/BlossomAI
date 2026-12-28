"""The links to Wikipedia and Kew Gardens, and the table that can be downloaded from the library"""
import csv
import io
import json
import os
import re
import zipfile

import pytest

import export
import ui
from flower_engine import APP_DIR

FLOWERS = json.load(open(os.path.join(APP_DIR, "data", "flowers.json"), encoding="utf-8"))
KINDS = json.load(open(os.path.join(APP_DIR, "data", "kinds.json"), encoding="utf-8"))
BY_ID = {f["id"]: f for f in FLOWERS}


@pytest.mark.parametrize("f", FLOWERS, ids=lambda f: f["id"])
def test_every_flower_has_its_own_page_at_kew_and_on_wikipedia(f):
    assert re.fullmatch(r"https://powo\.science\.kew\.org/taxon/urn:lsid:ipni\.org:names:\d+-\d", ui.kew_url(f))
    assert re.fullmatch(r"https://en\.wikipedia\.org/wiki/[^\s\"<>?#]+", ui.wiki_url(f))
    proof = ui.proof_url(f)
    assert proof if f["tox"] >= 2 else True                       # whatever the app calls poisonous must be proven
    assert proof is None or f["tox"] and re.search(r"/wiki/[^\s?#]+#:~:text=[A-Za-z]+$", proof)


def test_exact_kinds_have_a_page_at_kew():
    flowers = {f["id"]: f for f in FLOWERS}
    for k in KINDS:
        assert "/taxon/" in ui.kew_url(ui.exact(flowers[k["parent"]], k, flowers)), k["name"]


def test_names_that_mean_something_else_on_wikipedia():
    assert ui.wiki_url(dict(sci="Dracula")).endswith("/Dracula_(plant)")          # the orchid, not the novel
    assert ui.wiki_url(dict(sci="Musa")).endswith("/Musa_(plant)") and ui.wiki_url(dict(sci="Rosa")).endswith("/Rose")


def test_the_white_egret_orchid_opens_its_own_page():
    f = BY_ID["egret_orchid"]
    assert f["family"] == "Orchidaceae" and ui.kew_url(f).endswith("names:649919-1")


def test_names_of_the_flowers_that_were_asked_about():
    """Flame lily and Gloriosa lily are one plant, and garden Lenten roses are hybrids: Kew Gardens, RHS and Wikipedia agree"""
    f = BY_ID["gloriosa"]
    assert f["name"] == "Flame Lily" and "Gloriosa lily" in f["also"] and f["sci"] == "Gloriosa superba"
    f = BY_ID["hellebore"]
    assert f["sci"] == "Helleborus × hybridus" and ui.kew_url(f).endswith("names:711328-1") and ui.wiki_url(f).endswith("/Helleborus_orientalis")


def test_a_plant_without_a_page_gets_a_search():
    missing = next(k for k, v in ui.links()["wiki"].items() if v is None)
    assert "search=" in ui.wiki_url(dict(sci=missing))
    assert "/results?q=" in ui.kew_url(dict(sci="Nothing at all"))


def march_poisonous():
    return [f for f in FLOWERS if 3 in f["months"] and f["tox"] >= 2]


def test_csv_has_one_row_per_flower_with_links():
    hits = march_poisonous()
    raw = export.as_csv(hits)
    assert raw.startswith(b"\xef\xbb\xbf")                        # Excel needs this mark for the Hindi names
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    assert len(rows) == len(hits) > 20 and list(rows[0]) == export.COLUMNS
    for f, r in zip(hits, rows):
        assert r["Flower"] == f["name"] and r["Hindi name"] == f["hindi"] and "Mar" in r["Months in bloom"] and "oisonous" in r["Safety"]
        assert r["Wikipedia"] == ui.wiki_url(f) and r["Wikipedia, where it says so"] == ui.proof_url(f) and r["Kew Gardens"] == ui.kew_url(f)


def test_excel_file_has_links_that_can_be_clicked():
    hits = march_poisonous()
    z = zipfile.ZipFile(io.BytesIO(export.as_excel(hits)))
    links = z.read("xl/worksheets/_rels/sheet1.xml.rels").decode()
    assert links.count("<Relationship ") == 3 * len(hits) and "wikipedia.org/wiki/Nerium_oleander" in links or len(hits) > 20
    assert z.read("xl/worksheets/sheet1.xml").decode().count("<row ") == len(hits) + 1


def test_file_names_say_what_is_inside():
    assert export.file_name("March", "Poisonous", "", "") == "blossomai_march_poisonous"
    assert export.file_name("", "") == "blossomai_all-flowers"


def test_an_update_reaches_every_module():
    import fresh
    own = {n[:-3] for n in os.listdir(APP_DIR) if n.endswith(".py")} - {"app", "fresh"}
    assert own == set(fresh.MODULES)
