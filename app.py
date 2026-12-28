"""
BlossomAI: names a flower from its shape and pattern, not its colour.
Run locally with:  streamlit run app.py
The model logic lives in flower_engine.py, the drawing in ui.py, the PDF in report.py.
"""
import datetime
import hashlib
import inspect
import os

import cv2
import numpy as np
import streamlit as st

import fresh

fresh.check()

import ui                                                                                   # noqa: E402
from flower_engine import APP_DIR, FlowerEngine, read_image, repaint, shift_hue, to_gray  # noqa: E402
from glyphs import glyph                                                                    # noqa: E402
from report import build_sheet                                                              # noqa: E402
from second_opinion import ask, in_library, key as plantnet_key                               # noqa: E402
from share import share_card                                                                # noqa: E402

ui.frame()
ss = st.session_state
ss.setdefault("sample", None)
ss.setdefault("up_key", 0)
ss.setdefault("pressed", [])                       # what was identified in this visit

SAMPLES = [("lotus.jpg", "A lotus"), ("lotus_yellow.jpg", "The same lotus, painted yellow"), ("hibiscus_upside_down.jpg", "Hibiscus, upside down"),
           ("sunflower_cut.jpg", "Half a sunflower"), ("krishna_kamal_bw.jpg", "Krishna Kamal, no colour"), ("several_flowers.jpg", "Several flowers together"),
           ("gloriosa.jpg", "A poisonous one"), ("cat.jpg", "Not a flower"),
           ("white_bat_flower.jpg", "White bat flower"), ("flying_duck_orchid.jpg", "Flying duck orchid"), ("brahma_kamal.jpg", "Brahma Kamal"), ("happy_alien.jpg", "Happy aliens"),
           ("darth_vader.jpg", "Darth Vader flower"), ("queen_of_andes.jpg", "Queen of the Andes"), ("medusa_orchid.jpg", "Medusa orchid"), ("giant_slipper.jpg", "Peruvian giant slipper"),
           ("teddy_bear_sunflower.jpg", "A fluffy sunflower"), ("double_lenten_rose.jpg", "A double Lenten rose"), ("black_petunia.jpg", "A black petunia"), ("american_wisteria.jpg", "Which wisteria is it?"),
           ("oriental_lily.jpg", "Which lily is it?"), ("vase_real.jpg", "Real flowers in a vase"), ("vase_paper.jpg", "Paper flowers in a vase"), ("crochet_roses.jpg", "Roses made of wool")]


@st.cache_resource(show_spinner=False, max_entries=1)
def load_engine(version):
    return FlowerEngine()


# An update from GitHub changes these files while the app keeps running. Then the model must be loaded again.
VERSION = ui.changed("flower_engine.py", "model/model_info.json", "model/heads.npz", "model/finder.onnx", "data/flowers.json", "data/more_plants.json", "data/native.json", "data/kinds.json", "model/extras.npz")


@st.cache_data(show_spinner=False)
def tile(name):
    im = read_image(open(os.path.join(APP_DIR, "samples", name), "rb").read())
    k = 300 / min(im.shape[:2])
    return ui.b64(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), "JPEG", 80)


def pick_sample(name):
    ss.sample = name
    ss.up_key += 1                                 # empties the upload box


def forget_sample():
    ss.sample = None


ui.top_bar()
has_photo = bool(ss.sample or ss.get(f"up{ss.up_key}") or ss.get(f"cam{ss.up_key}"))
# Banner and facts keep their two places on every run. If one of them came and went, the upload box below would move,
# and the browser would drop the photo that is just being sent.
banner, facts = st.empty(), st.empty()
with banner:
    (ui.small_hero if has_photo else ui.hero)()
engine = load_engine(VERSION)
flowers, info = engine.flowers, engine.info
acc = info.get("results", {})
bits = [f"<b>{len(engine.classes)} flowers</b> learned from photos, <b>{len(engine.more):,}</b> more plants by name"]
if acc:
    bits += [f"<b>{100 * acc['test']:.1f}%</b> right on {acc['n_test']:,} photos it had never seen", f"<b>{100 * acc['recoloured']:.1f}%</b> right after the colours were changed"]
with facts:
    ui.show("" if has_photo else "<div class='facts'>" + "".join(f"<span>{b}</span>" for b in bits) + "</div>")

# ---------------------------------------------------------------- photo in
ui.show("<h2>Show it a flower</h2>")
wide = st.empty()                                  # the camera gets the full width of the page, so that a tall flower fits in
left, right = st.columns([1, 1.32], gap="large")
with left:
    up = st.file_uploader("Your photo (JPG, PNG, WEBP or AVIF)", type=["jpg", "jpeg", "jfif", "png", "webp", "avif", "bmp", "heic", "heif"], key=f"up{ss.up_key}", on_change=forget_sample)
    if st.toggle("Use the camera", key=f"cam_on{ss.up_key}"):
        sharp = {"resolution": "1080p"} if "resolution" in inspect.signature(st.camera_input).parameters else {}       # older Streamlit takes the photo only as large as the box
        with wide.container(key="camera"):
            shot = st.camera_input("Take a photo", key=f"cam{ss.up_key}", on_change=forget_sample, label_visibility="collapsed", **sharp)
        ui.show("<p class='soft' style='margin:0'>Step back until the whole flower is in the picture. On a phone, Upload and then Camera takes an even larger photo.</p>")
        up = shot or up
    if up is not None and not ss.sample:
        mark = hashlib.md5(up.getvalue()).hexdigest()
        if ss.get("got", (0,))[0] != mark:
            try:
                im = read_image(up.getvalue())
                k = 236 / min(im.shape[:2])
                ss.got = (mark, ui.b64(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), "JPEG", 82), im.shape[1], im.shape[0])
            except ValueError:
                ss.got = (mark, None)              # the message about a broken file comes further down
        if ss.got[1]:
            ui.received(up.name, *ss.got[1:])
with right:
    ui.show("<p style='margin:0 0 6px;font-weight:600'>Or test it with one of these</p>")
    ui.show("<style>" + "".join(f".stApp .st-key-samples .st-key-s{i} button{{background-image:url({tile(f)})!important}}" for i, (f, _) in enumerate(SAMPLES)) + "</style>")
    with st.container(key="samples"):
        for r in range(len(SAMPLES) // 4):
            if r in (2, 4):
                ui.show(f"<p style='margin:4px 0 2px;font-weight:600'>{'Or with a rare one' if r == 2 else 'Or an exact name, a vase, a handmade flower'}</p>")
            for c, i in zip(st.columns(4, gap="small"), range(4 * r, 4 * r + 4)):
                f, name = SAMPLES[i]
                c.button(name, key=f"s{i}", on_click=pick_sample, args=(f,), type="primary" if ss.sample == f else "secondary", width="stretch")

if ss.sample:
    data, source = open(os.path.join(APP_DIR, "samples", ss.sample), "rb").read(), dict(SAMPLES)[ss.sample]
elif up is not None:
    data, source = up.getvalue(), "your photo"
else:
    data = None

if data is None:
    ui.show("""<h2>Try to fool it</h2><p class='lede'>Most flower apps lean on colour. This one was trained on photos with the colour taken away or changed, so you can test it hard.</p>
      <ul class='lines' style='--accent:var(--rani)'><li>Paint a lotus yellow or turn the photo into a negative. The name should stay the same.</li>
      <li>Turn the photo upside down, crop half of the flower away, or stand far back.</li><li>Use a photo with several different flowers. It picks the clearest one, and you can switch to the others.</li>
      <li>Give it a cat, a car or a cup. It should say that there is no flower, and what it sees instead.</li></ul>""")
    ui.footer()
    st.stop()

# ---------------------------------------------------------------- look at it (only once per photo)
key = hashlib.md5(data).hexdigest()
want = (key, ss.get("force") == key, ss.get("pick") if ss.get("pick_for") == key else None, VERSION)
box, nudge = st.empty(), st.empty()                 # always there, so that the sheet below keeps its place and its animation plays only once
if ss.get("done") != want:
    try:
        im = read_image(data)
        lens = ui.waiting(im)
        with nudge:
            ui.scroll_to_answer(("wait",) + want)
        R = engine.analyse(im, force=want[1], pick=want[2], step=lambda i: box.markdown(lens(i), unsafe_allow_html=True))
    except ValueError as e:
        box.empty()
        st.error(str(e))
        ui.footer()
        st.stop()
    if R["verdict"] != "not_flower":
        R["cut"] = engine.cut_out(R)
        R["tests"] = R["scan"] = R["opinion"] = None
        thumb = cv2.resize(R["cut"], None, fx=170 / max(R["cut"].shape[:2]), fy=170 / max(R["cut"].shape[:2]), interpolation=cv2.INTER_AREA)
        name = R["other"]["name"] if not R["flower"] else flowers[R["flower"]]["name"] if R["kind"] is None else engine.kinds[R["kind"]]["name"]
        ss.pressed = [p for p in ss.pressed if p[0] != (key, name)][-11:] + [((key, name), ui.b64(thumb), name)]
    box.empty()
    nudge.empty()
    ss.done, ss.R = want, R
R = ss.R

# ---------------------------------------------------------------- no flower
made_up = engine.nameless(R) and ss.get("force") != key      # paper, wool or glass flowers that are too far from a real flower to get its name
if R["verdict"] == "not_flower" or made_up:
    kind, word, second = R["seen"]
    again = "Please upload a photo with a flower in it."
    if kind == "plant":
        p = R["other"]
        title = "A plant without a flower"
        text = "The photo shows leaves or a plant, but no open flower. " + (f"The plant looks like <b>{ui.esc(p['name'])}</b>" + (f" (<i>{ui.esc(p['sci'])}</i>)" if p["sci"] else "") + ". " if p and p["prob"] > 0.3 else "") + "Move closer to a bloom and try again."
    elif kind in ("person", "thing"):
        title = word.removeprefix("a ").capitalize()
        more = f"{', with' if kind == 'person' else ', or perhaps'} {ui.esc(ui.with_article(second))}" if second else ""
        text = f"This is not a photo of a flower. It looks like <b>{ui.esc(ui.with_article(word))}</b>{more}. {again}"
    else:
        title = "Something else"
        text = "There is no flower in this picture. " + (f"The best guess is <b>{ui.esc(ui.with_article(word))}</b>, but the app is not sure. " if word else "") + again
    look, extra = R["scene"], {}
    if made_up:
        title, text = ui.scene_words(look)
        text += " Their shape does not match one flower of the library clearly, so there is no flower name for them." + (f" The closest one is <b>{ui.esc(ui.in_text(flowers[R['flower']]['name']))}</b>." if R.get("flower") and R["prob"] >= 0.4 else "")
        extra = dict(mark=("Made", "NOT A REAL FLOWER", "#8a4aa0"), intro="Not grown, but made")
    elif look["empty"]:
        title, text = "Flower vase", "This is a flower vase, but there are no flowers in it."
        extra = dict(mark=("Vase", "NO FLOWERS IN IT", "#3445b4"), intro="Looked for a flower")
    elif look["vase"] and (look["holder"]["vase"] >= 0.7 or R["p_flower"] >= 0.2):
        title, text = "Flower vase", "This is a vase with flowers, but they are too small or too unclear in this photo to get a name. Move closer to one flower, or crop the photo, and try again."
        extra = dict(mark=("Vase", "FLOWERS NOT CLEAR", "#3445b4"), intro="Looked for a flower")
        if look["picture"]:
            title, text = ui.scene_words(look)
            text += " The flowers in it are too unclear to get a name."
    side = min(R["image"].shape[:2])
    h, w = R["image"].shape[:2]
    ui.empty_sheet(ui.b64(cv2.resize(R["image"][(h - side) // 2:(h + side) // 2, (w - side) // 2:(w + side) // 2], (500, 500), interpolation=cv2.INTER_AREA), "JPEG"), title, text, **extra)

    ui.scroll_to_answer(want)

    def look_anyway():
        ss.force = key
    st.button("Show the closest flower anyway" if made_up else "There is a flower, look again", on_click=look_anyway)
    ui.footer()
    st.stop()



def other_flowers():
    """more than one kind of flower in the photo: let the visitor switch"""
    now = flowers[R["flower"]]["name"] if R["flower"] else R["other"]["name"]
    kinds = {now: R["main"]}
    for j, b in enumerate(R["boxes"]):
        if j != R["main"] and b["gate"] > 0.5 and b["prob"] > 0.5:
            kinds.setdefault(flowers[b["flower"]]["name"], j)
    if len(kinds) < 2:
        return
    ui.show(f"<h3>{len(kinds)} kinds of flower in this photo</h3><p>The clearest one was chosen. Pick another to press it instead.</p>")

    def switch():
        if ss.other is not None:
            ss.pick, ss.pick_for = kinds[ss.other], key
    ss.other = now
    st.pills("Flowers found", list(kinds), key="other", on_change=switch, label_visibility="collapsed")


def second_opinion(certain):
    """Pl@ntNet is asked by itself when our own model is not certain, and with a button otherwise"""
    k = plantnet_key()
    if not k:
        return
    if R["opinion"] is None and (not certain or st.button("Ask Pl@ntNet for a second opinion", help="Sends this photo to Pl@ntNet, a research service in France. It does not store the photo.")):
        with st.spinner("Asking Pl@ntNet ..."):
            x0, y0, x1, y1 = R["box"]
            m = 0.3 * max(x1 - x0, y1 - y0)
            h, w = R["image"].shape[:2]
            R["opinion"] = ask(R["image"][int(max(0, y0 - m)):int(min(h, y1 + m)), int(max(0, x0 - m)):int(min(w, x1 + m))], k)
    if R["opinion"]:
        ui.opinion(R["opinion"], R["flower"], flowers, lambda sci: in_library(sci, flowers))


def every_flower():
    """the bouquet scan: only for photos with two or more flowers"""
    if len(R["every"]) < 2:
        return
    if R["scan"] is None:
        R["scan"] = engine.scan(R)
    if len(R["scan"]) > 1:
        ui.bouquet(R["image"], R["scan"], flowers, engine.kinds)


def card_button(col, name, second, sci, blooms, story):
    cut, night = R["cut"], bool(ss.get("night"))         # read here: the picture is made later, outside this session
    col.download_button("Share card", lambda: share_card(name, second, sci, blooms, story, cut, night), file_name="blossomai_card.png", mime="image/png", width="stretch", on_click="ignore", help="A picture for WhatsApp or Instagram")


ui.scene(R["scene"], len(R["every"]), "bunch" in R)
# ---------------------------------------------------------------- a flower from outside the library
if R["source"] == "outside":
    p = R["other"]
    ui.outside_sheet(p, R["cut"], ui.pct(p["prob"]).replace(">", ""))
    ui.scroll_to_answer(want)
    second_opinion(False)
    other_flowers()
    b1, b2, b3, _ = st.columns([1, 1.2, .8, .6])
    card_button(b3, p["name"], "", p["sci"], "", f"A plant from {p['native']}." if p["native"] else "")
    b1.link_button("Read on Wikipedia", ui.wiki_url(p) if p["sci"] else ui.wiki_url(dict(sci=p["name"])), width="stretch")
    b2.link_button("Check the name at Kew", ui.kew_url(p) if p["sci"] else ui.kew_url(dict(sci=p["name"])), width="stretch")
    w = ui.wiki_summary(p["sci"] or p["name"])
    if w:
        ui.show(f"<h2>What Wikipedia says</h2><p class='lede' style='color:var(--ink)'>{ui.esc(w[0])}</p><p class='soft'>Text from <a href='{w[1]}' target='_blank'>Wikipedia</a>, licence CC BY-SA 4.0.</p>")
    if p["sci"]:
        ui.world_map(p["sci"], "var(--rani)")
    every_flower()
    ui.show("<h2>The closest flowers in the library</h2>")
    ui.closest(R["top"][:3], flowers)
    ui.footer()
    st.stop()

# ---------------------------------------------------------------- the herbarium sheet
f = flowers[R["flower"]]
if R["kind"] is not None:
    f = ui.exact(f, engine.kinds[R["kind"]], flowers, R["main_colour"])            # the exact name: Oriental Lily, not only Lily
sure, made = R["verdict"] == "flower", R["scene"]["material"]
note = "<div class='ext-note'>This flower is not real. The name says which flower it copies, and the facts below are about the real one.</div>" if made else ""
if not sure:
    p = R["other"]
    note += "<div class='warn-tag' style='--w:#d98a00'><b>Not certain.</b> This may be a flower that the app never learned." + (f" It could also be {ui.esc(p['name'])}" + (f" (<i>{ui.esc(p['sci'])}</i>)" if p["sci"] else "") + "." if p and p["prob"] > 0.1 else "") + " A closer, sharper photo helps.</div>"
ui.sheet(f, R["cut"], ("It has the shape of" if made else "Identified as") if sure else "It could be", ui.pct(R["prob"]).replace(">", ""),
         "SHAPE MATCH" if sure else "NOT CERTAIN", "#1f6b4a" if sure else "#c77700", note, R["colours"] if sure else None)
ui.scroll_to_answer(want)

second_opinion(sure)
if not sure:
    ui.show("<h2>Compare the closest matches</h2>")
    ui.closest(R["top"][:3], flowers)

other_flowers()
if R["kinds"] and sure:
    ui.which_kind(f, R["kinds"], engine.kinds, R["kind"] is not None)

# colour remark: "a lotus is usually pink or white"
NEAR = {"white": "white cream", "cream": "cream white yellow", "yellow": "yellow cream orange", "orange": "orange yellow red", "red": "red orange pink", "pink": "pink purple red white", "deep pink": "pink purple red",
        "purple": "purple pink blue", "lilac": "purple blue pink white", "blue": "blue purple", "maroon": "red purple", "green": "green white yellow cream", "brown": "red orange yellow purple"}
col, usual = R["colours"], f["usual_colours"]
strange = [c for c in col if usual and not set(usual) & set(NEAR[c[0]].split())]        # petal colours that this flower does not have in nature
odd = sum(c[1] for c in strange)
if sure and cv2.cvtColor(R["image"][::4, ::4].copy(), cv2.COLOR_RGB2HSV)[..., 1].mean() < 9:
    ui.show("<div class='verdict'>This photo has no colour at all. The name comes from the shape and pattern alone.</div>")
elif usual and sure and odd > 0.4 and odd >= 3 * (sum(c[1] for c in col) - odd):
    dark = max(sum(int(c[2][k:k + 2], 16) for k in (1, 3, 5)) for c in strange) < 270        # both brown and violet can be nearly black
    ui.show(f"<div class='verdict'>The petals in this photo are {'nearly black' if dark else strange[0][0]}, but this flower is usually {' or '.join(usual[:3]) if len(usual) < 3 else ', '.join(usual[:2]) + ' or ' + usual[2]}. The name comes from the shape, not the colour.</div>")

b1, b4, b2, b3 = st.columns([1.35, .8, 1, 1.2])
card_button(b4, f["name"], f["hindi"], f["sci"], f"Blooms: {f['season']}", f["about"][0])
b1.download_button("Download this sheet (PDF)", build_sheet(f, R, source), file_name=f"blossomai_{f['id']}.pdf", mime="application/pdf", type="primary", width="stretch", on_click="ignore")
b2.link_button("Read on Wikipedia", ui.wiki_url(f), width="stretch")
b3.link_button("Check the name at Kew", ui.kew_url(f), width="stretch")
ui.sources(f)

every_flower()

t1, t2, t3 = st.tabs(["About this flower", "How it decided", "Colour test"])
with t1:
    ui.about(f, datetime.date.today().month)
    ui.world_map(f.get("map", f["sci"]), ui.accent(f))

with t2:
    ui.show("<h2>Where it looked</h2>")
    a, b = st.columns(2, gap="large")
    v = R["image"].copy()
    h, w = v.shape[:2]
    t = max(2, round(max(h, w) / 190))
    edge = (R["outline"] > 0.5).astype(np.uint8)
    cs, _h = cv2.findContours(edge, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    v = (v * (0.55 + 0.45 * edge[..., None])).astype(np.uint8)
    cv2.drawContours(v, cs, -1, (255, 211, 107), t, cv2.LINE_AA)
    if R["found"]:
        x0, y0, x1, y1 = [int(q) for q in R["box"]]
        cv2.rectangle(v, (x0, y0), (x1, y1), (240, 80, 140), t + 1, cv2.LINE_AA)
    a.image(v, caption="Yellow line: the flower outline it found. Pink box: the flower it named.", width="stretch")
    b.image(engine.overlay(R["image"], engine.heatmap(R), 0.55), caption=f"The darker the pink, the more that part said \"{f['name']}\".", width="stretch")
    ui.show("<h2>The closest matches</h2>")
    ui.bars(R["top"], flowers)
    second = next((x for x in R["top"] if x[0] != R["flower"]), None)
    if second:
        g = flowers[second[0]]
        ui.show(f"<h2>How to tell it from {ui.esc(g['name'])}</h2><div class='story'><div><h3>{ui.esc(f['name'])}</h3><p>{ui.esc(f['pattern'])}</p></div><div><h3>{ui.esc(g['name'])}</h3><p>{ui.esc(g['pattern'])}</p></div></div>")

with t3:
    if R["tests"] is None:
        R["tests"] = engine.shape_test(R)
    same = sum(q["flower"] == R["flower"] for q in R["tests"])
    ui.show(f"<h2>Same flower, colours destroyed</h2><p class='lede'>The app changed your photo in six ways and asked itself again each time.</p>"
            "<div class='tests'>" + "".join(f"<figure class='{'same' if q['flower'] == R['flower'] else 'diff'}'><img src='{ui.b64(q['image'], 'JPEG')}' alt='{q['name']}'><figcaption>{q['name']}<b>{ui.esc(flowers[q['flower']]['name'])}</b>{ui.pct(q['prob'])}</figcaption></figure>" for q in R["tests"]) + "</div>"
            f"<div class='verdict{'' if same >= 5 else ' mixed'}'>{'All six' if same == 6 else f'{same} of 6'} versions gave the same answer. " + ("Shape and pattern decided, not colour." if same >= 5 else "For this photo, colour also played a part.") + "</div>")

    @st.fragment
    def lab():
        ui.show("<h2>Change the colours yourself</h2>")
        a, b, c = st.columns([1, 1, 1], gap="large")
        with a:
            hue = st.slider("Paint the petals (colour wheel)", 0, 345, 0, 15, help="0 leaves the petals as they are", key="lab_hue")
            turn = st.slider("Turn all colours", 0, 345, 0, 15, key="lab_turn")
            bw, neg, flip = st.toggle("Black and white", key="lab_bw"), st.toggle("Negative", key="lab_neg"), st.toggle("Upside down", key="lab_flip")
        im = R["crop"]
        im = repaint(im, hue) if hue else im
        im = shift_hue(im, turn) if turn else im
        im = to_gray(im) if bw else im
        im = 255 - im if neg else im
        im = im[::-1, ::-1].copy() if flip else im
        (fid, p), = engine.predict_crops([im])[0]
        b.image(cv2.resize(im, (448, 448), interpolation=cv2.INTER_CUBIC), width="stretch")
        with c:
            ui.show(f"<div class='lab-answer'>{glyph(fid, 110)}<b>{ui.esc(flowers[fid]['name'])}</b><p>{ui.pct(p)} sure</p></div><div class='verdict{'' if fid == R['flower'] else ' mixed'}'>{'Still the same flower.' if fid == R['flower'] else 'This change fooled it.'}</div>")
    lab()

if len(ss.pressed) > 1:
    ui.show("<h2>Pressed today</h2><div class='today'>" + "".join(f"<div><img src='{pic}' alt=''>{ui.esc(name)}</div>" for _, pic, name in reversed(ss.pressed)) + "</div>")
ui.footer()
