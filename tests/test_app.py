"""Open every page the way a visitor does."""
import io
import json
import os

import pytest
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
    assert not at.exception and "PetalPrint" in text(at)


@pytest.mark.parametrize("button, words", [("The same lotus, painted yellow", ["<h2>Lotus</h2>", "Nelumbo nucifera"]), ("Not a flower", ["NO FLOWER HERE", "This is not a photo of a flower"]),
                                           ("A poisonous one", ["Very poisonous"]), ("Several flowers together", ["kinds of flower in this photo"])])
def test_sample_photos(button, words):
    at = run()
    next(b for b in at.button if b.label == button).click().run()
    assert not at.exception
    for w in words:
        assert w in text(at)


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
    p = next(v for v in engine.more.values() if v[0] == "Chicory")
    assert p[1] == "Cichorium intybus" and "Linnaeus" in p[2] and p[3].startswith("Asteraceae")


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
