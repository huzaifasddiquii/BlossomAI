"""Open every page the way a visitor does."""
import io
import json
import os

import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

import flower_engine
import ui
from flower_engine import APP_DIR
from report import build_sheet


def run(page="app.py", **query):
    at = AppTest.from_file(os.path.join(APP_DIR, "app.py"), default_timeout=120).run()
    if page != "app.py":
        at.switch_page(page)
        for k, v in query.items():
            at.query_params[k] = v
        at.run()
    return at


def text(at):
    return " ".join(m.value for m in at.markdown)


def test_start_page():
    at = run()
    assert not at.exception and "BlossomAI" in text(at)


@pytest.mark.parametrize("button, words", [("The same lotus, painted yellow", ["<h2>Sacred Lotus</h2>", "Nelumbo nucifera"]), ("Not a flower", ["NO FLOWER HERE", "This is not a photo of a flower"]),
                                           ("A poisonous one", ["Very poisonous"]), ("Several flowers together", ["kinds of flower in this photo"]),
                                           ("Which lily is it?", ["<h2>Oriental Lily</h2>", "Which lily is it?"]), ("Real flowers in a vase", ["with real flowers"]),
                                           ("Paper flowers in a vase", ["Handmade flower vase", "made of paper"]), ("Roses made of wool", ["Handmade flowers", "cloth or yarn"]),
                                           ("White bat flower", ["<h2>White Bat Flower</h2>", "Tacca integrifolia", "Rare or unusual"])])
def test_sample_photos(button, words):
    at = run()
    next(b for b in at.button if b.label == button).click().run()
    assert not at.exception
    for w in words:
        assert w in text(at)


@pytest.mark.parametrize("name", ["lotus.avif", "LOTUS.AVIF", "lotus.jfif"])
def test_a_photo_saved_from_a_website_can_be_uploaded(photo, name):
    at, buf = run(), io.BytesIO()
    Image.fromarray(photo("lotus.jpg")).save(buf, "AVIF" if "avif" in name.lower() else "JPEG")
    assert name.lower().rsplit(".")[-1] in {t.strip(".") for t in at.file_uploader[0].allowed_type}
    at.file_uploader[0].upload(name, buf.getvalue()).run()
    assert not at.exception and "Lotus" in text(at) and "Identified as" in text(at)


def test_handmade_flowers_can_still_get_the_closest_name():
    at = run()
    next(b for b in at.button if b.label == "Roses made of wool").click().run()
    next(b for b in at.button if b.label == "Show the closest flower anyway").click().run()
    assert not at.exception and "This flower is not real" in text(at) and "It could be" in text(at)


@pytest.mark.parametrize("page", ["pages/library.py", "pages/about_ai.py"])
def test_other_pages(page):
    assert not run(page).exception


def test_library_detail_and_search():
    assert "<h2>Marigold" in text(run("pages/library.py", flower="marigold"))
    at = run("pages/library.py")
    at.text_input[0].set_value("mogra").run()
    assert not at.exception and "Jasmine" in text(at)
    at.text_input[0].set_value("no such flower").run()
    assert at.info


def test_library_loads_the_rest_after_a_click():
    at = run("pages/library.py")
    n = len(json.load(open(os.path.join(APP_DIR, "data", "flowers.json"), encoding="utf-8")))
    cards = lambda: text(at).count("?flower=")
    assert cards() == 120 and at.button[0].label == f"Show all {n} flowers"
    at.button[0].click().run()
    assert cards() == n and not at.button


def test_library_shows_only_the_rare_ones():
    at = run("pages/library.py")
    at.selectbox[0].set_value("Rare or unusual").run()
    assert not at.exception and "Jade Vine" in text(at) and "Marigold" not in text(at)


class Answer(io.BytesIO):
    """stands in for a reply from Wikipedia"""


@pytest.mark.parametrize("replies, page", [
    ([{"extract": "Chicory is a flower. " * 5, "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Chicory"}}}], "https://en.wikipedia.org/wiki/Chicory"),
    ([None, {"query": {"pages": {"1": {"title": "Common chicory", "extract": "Chicory is a flower. " * 5 + "\nSecond part"}}}}], "https://en.wikipedia.org/wiki/Common_chicory"),
    ([None, None], None), ([{"detail": "Not found"}, {"query": {"pages": {"-1": {"title": "x"}}}}], None)])
def test_wikipedia_text(monkeypatch, replies, page):
    todo = iter(replies)

    def fake(request, timeout):
        d = next(todo)
        if d is None:
            raise OSError("no connection")
        return Answer(json.dumps(d).encode())
    monkeypatch.setattr(ui.urllib.request, "urlopen", fake)
    ui.wiki_summary.clear()
    got = ui.wiki_summary("Cichorium intybus")
    assert (got[1] if got else None) == page and (not got or "Second" not in got[0])


def test_flower_from_outside_the_library(engine):
    p = next(v for v in engine.more.values() if v[0] == "White dead nettle")
    assert p[1] == "Lamium album" and "Linnaeus" in p[2] and p[3].startswith("Lamiaceae")
    assert not {v[1] for v in engine.more.values()} & {f["sci"] for f in engine.flowers.values()}, "a flower of the library must not count as an outside plant"


def test_pdf(engine, photo):
    r = engine.analyse(photo("gloriosa.jpg"))
    r["cut"] = engine.cut_out(r)
    pdf = build_sheet(engine.flowers[r["flower"]], r)
    assert pdf.startswith(b"%PDF") and len(pdf) > 20_000


def test_an_update_from_github_loads_the_model_again(monkeypatch):
    """New files arrive while the app keeps running: the old model must not stay in memory."""
    made, real, clock = [], flower_engine.FlowerEngine, os.path.getmtime

    class Counted(real):
        def __init__(self, *a, **k):
            made.append(1)
            super().__init__(*a, **k)

    monkeypatch.setattr(flower_engine, "FlowerEngine", Counted)
    monkeypatch.setattr(os.path, "getmtime", lambda f: clock(f) + (1000 if str(f).endswith("heads.npz") else 0))
    at = run()
    at.run()
    assert not at.exception and len(made) == 1


def test_nothing_lies_on_top_of_the_menu():
    """Streamlit Cloud puts its own header over the first 60 pixels, exactly where the menu and the dark switch are."""
    css = open(os.path.join(APP_DIR, "assets", "style.css"), encoding="utf-8").read()
    assert '[data-testid="stHeader"] { display: none !important; }' in css


def test_dark_mode_stays_on_every_page():
    at = AppTest.from_file(os.path.join(APP_DIR, "app.py"), default_timeout=120).run()
    at.toggle(key="dark").set_value(True).run()
    assert at.session_state["dark"]
    for page in ("pages/library.py", "pages/about_ai.py", "app.py"):
        at.switch_page(page).run()
        assert not at.exception and at.session_state["dark"], page
    at.toggle(key="dark").set_value(False).run()
    assert not at.session_state["dark"]


def test_the_show_uses_the_outline_of_the_model(engine, photo):
    r = engine.analyse(photo("lotus.jpg"))
    h = ui.specimen(engine.cut_out(r))
    line = h.split("pathLength='1' d='")[1].split("'")[0]
    assert line.startswith("M") and line.endswith("Z") and line.count("L") > 25                  # a real outline, not a box
    assert "class='print'" in h and "class='cut'" in h and h.count("tape") >= 3


def test_waiting_names_the_real_steps(engine, photo):
    seen = []
    engine.analyse(photo("lotus.jpg"), step=seen.append)
    assert seen == [0, 1, 2]
    lens = ui.waiting(photo("lotus.jpg"))
    assert "class='now'>Reading its shape" in lens(1) and "class='done'>Finding" in lens(1)
    assert lens(0).split("<ol")[0] == lens(2).split("<ol")[0]                                    # the photo part stays the same, so the lens glides on


def test_sheet_of_a_flower_added_with_the_script():
    """add_flower.py writes an empty sheet; it must have every field that the pages read"""
    import re
    src = open(os.path.join(APP_DIR, "train", "add_flower.py"), encoding="utf-8").read()
    made = re.search(r"facts\.append\((dict\(.*?\))\)\n", src, re.S).group(1)
    keys = set(eval(made, dict(a=type("A", (), {"flower": "chicory"}), name="Chicory")))
    real = json.load(open(os.path.join(APP_DIR, "data", "flowers.json"), encoding="utf-8"))
    assert keys == set.union(*(set(f) for f in real)) - {"map"}          # "map" is only for garden hybrids: whose wild home the map shows


def test_old_modules_leave_the_memory_after_an_update(monkeypatch):
    import sys
    import fresh
    kept = {m: sys.modules[m] for m in fresh.MODULES}
    try:
        fresh.check()
        assert all(sys.modules.get(m) is kept[m] for m in fresh.MODULES)
        clock = os.path.getmtime
        monkeypatch.setattr(os.path, "getmtime", lambda f: clock(f) + (1000 if str(f).endswith("ui.py") else 0))
        fresh.check()
        assert not any(m in sys.modules for m in fresh.MODULES)
    finally:
        monkeypatch.undo()
        sys.modules.update(kept)
        fresh.SEEN = fresh._times()


def test_the_upload_box_never_moves():
    """If the box changed its place when a photo comes or goes, the browser would drop the photo that is just being sent."""
    def place(at):
        def holds(node):
            return getattr(node, "key", None) == "s0" or any(holds(c) for c in getattr(node, "children", {}).values())
        return [i for i, c in at.main.children.items() if holds(c)]
    at = run()
    empty = place(at)
    at.button(key="s0").click().run()
    assert not at.exception and len(empty) == 1 and place(at) == empty


def test_second_opinion_on_the_page(monkeypatch):
    """asked only after a click when our own model is certain"""
    import second_opinion
    monkeypatch.setenv("PLANTNET_KEY", "test")
    calls = []
    answer = dict(state="ok", names=[dict(sci="Nelumbo nucifera", common="sacred lotus", family="Nelumbonaceae", genus="Nelumbo", score=.97)])
    monkeypatch.setattr(second_opinion, "ask", lambda im, k: calls.append(k) or answer)
    at = run()
    at.button(key="s0").click().run()
    assert not calls and not at.exception
    next(b for b in at.button if "Pl@ntNet" in b.label).click().run()
    assert calls == ["test"] and "Both agree" in text(at) and not at.exception


def test_a_long_name_gets_smaller_letters():
    assert ui.title("Lotus") == "<h2>Lotus</h2>" and ui.title("Garden Chrysanthemum") == "<h2 class='long'>Garden Chrysanthemum</h2>"
