"""How it was built: what happens to a photo, how often the answer is right, and where it still fails."""
import json
import os

import streamlit as st

import fresh

fresh.check()

import ui                   # noqa: E402
from glyphs import glyph    # noqa: E402

ui.frame("How BlossomAI was built")
ui.top_bar(3)


@st.cache_data
def load(version):
    d = os.path.join(ui.APP_DIR, "data")
    return json.load(open(os.path.join(d, "performance.json"), encoding="utf-8")), {f["id"]: f for f in json.load(open(os.path.join(d, "flowers.json"), encoding="utf-8"))}


P, F = load(ui.changed("data/performance.json", "data/flowers.json"))
pc = lambda x: f"{100 * x:.1f}%"
times = lambda n: {1: "once", 2: "twice"}.get(n, f"{n} times")

ui.show(f"""<h2 style='margin-top:1rem'>How it was built</h2>
<p class='lede'>This project began as a notebook that sorted three kinds of iris from four measurements in centimetres. It could not read a photo. BlossomAI reads the photo itself.</p>
<table class='tbl compare'><thead><tr><th></th><th>The first notebook</th><th>BlossomAI</th></tr></thead><tbody>
<tr><td>What you give it</td><td>Four lengths, measured with a ruler</td><td>Any photo</td></tr>
<tr><td>What it knows</td><td>3 kinds of iris</td><td>{P['n_classes']} flowers with full facts, and {P['n_more']:,} other plants by name</td></tr>
<tr><td>What it learned from</td><td>120 rows of numbers</td><td>{P['photos']['train']:,} photos</td></tr>
<tr><td>What it was tested on</td><td>24 rows</td><td>{P['photos']['test']:,} photos it had never seen</td></tr>
<tr><td>Changed colours</td><td>Colour is not part of the data</td><td>{pc(P['recoloured'])} still right</td></tr>
<tr><td>A photo without a flower</td><td>Not possible</td><td>Says what it sees instead</td></tr></tbody></table>""")

ui.show(f"""<h2>What happens to your photo</h2><ol class='steps'>
<li><b>Find.</b> The app looks at the photo in four tiles and draws an outline around every flower. A very tall or wide flower gets a second look from further away, so that all of it is seen.</li>
<li><b>Choose.</b> With several flowers it takes the one that is large, near the middle and clearly visible.</li>
<li><b>Look.</b> TinyViT, a network that has already seen 14 million pictures, turns the flower into 576 numbers that describe its shape and pattern.</li>
<li><b>Name.</b> Layers trained for this project compare those numbers with {P['n_classes']} flowers. During training the photos were repainted, turned grey, inverted, rotated, cropped and blurred, so colour is a poor clue and shape is a good one.</li>
<li><b>Look closer.</b> {P['exact']['groups']} flowers have exact kinds, {P['exact']['kinds']} in all. A layer of its own then decides which lily or which iris it is. It names a kind only when it is clear enough.</li>
<li><b>Vase and material.</b> Two more layers look at the whole photo: are the flowers in a vase, and are they real, plastic, or made of paper, wool or glass? In doubt, the app looks at up to ten close-ups from all over the bunch. The surface of the petals gives silk away, and the name of a bouquet comes from its single flowers.</li>
<li><b>Doubt.</b> A second check asks whether the flower really belongs to the list. If not, the app says so, or names it from the general knowledge of the network.</li></ol>""")

ui.show(f"""<h2>How often it is right</h2><div class='nums'>
<div><b>{pc(P['test'])}</b><span>of {P['photos']['test']:,} new photos named correctly</span></div>
<div><b>{pc(P['recoloured'])}</b><span>still correct after the petals were painted yellow or blue, or all colours were turned</span></div>
<div><b>{pc(P['not_flower'])}</b><span>of photos without a flower were turned away</span></div>
<div><b>{pc(P['unknown_caught'])}</b><span>of flowers it never learned were noticed as unknown</span></div></div>""")
ui.show(f"<p class='lede' style='margin-top:1.2rem'>The first {P['split']['old']['flowers']} flowers were tested on {P['split']['old']['n']:,} photos, and {pc(P['split']['old']['acc'])} were right. "
        f"The {P['split']['new']['flowers']} flowers that came next, among them many rare ones, were tested on {P['split']['new']['n']:,} photos that hobby naturalists took outdoors, and {pc(P['split']['new']['acc'])} were right. "
        f"For the {P['split']['more']['flowers']} newest ones it was {pc(P['split']['more']['acc'])} of {P['split']['more']['n']:,} such photos. They had only about 21 photos each to learn from.</p>")

X, S = P["exact"], P["scene"]
ui.show(f"""<h2>Exact kinds, vases and handmade flowers</h2><div class='nums'>
<div><b>{pc(X['right'])}</b><span>of the exact kinds it named were right, on {X['n_named']:,} new photos</span></div>
<div><b>{pc(X['named'])}</b><span>of photos were clear enough to get an exact kind. The others get the name of the group</span></div>
<div><b>{pc(S['made_found'])}</b><span>of {S['n_made']} new photos of artificial or handmade flowers were noticed</span></div>
<div><b>{pc(S['vase_found'])}</b><span>of {S['n_vase']} new photos with a flower vase were noticed</span></div></div>
<p class='lede' style='margin-top:1.2rem'>Flowers of paper, wool, glass or metal are easier ({pc(S['hand_found'])}) than good silk and plastic ones ({pc(S['plastic_found'])}), which can look real in a photo. Silk flowers in a vase are the hardest: {pc(S['silk_vase'])} of {S['n_silk_vase']} got at least a \"may be artificial\" (before the app learned to look at the surface of the petals: {pc(S['silk_vase_before'])}). Only {pc(S['real_called_made'])} of {S['n_real']:,} photos of growing flowers were wrongly called artificial. For cut flowers in bouquets and vases it was {pc(S['bouquet_called_made'])}. {S['photos']:,} photos of vases, bouquets and artificial flowers from Wikimedia Commons and Flickr were sorted by eye for this.</p>""")

ui.show(f"<h2>The damage test</h2><p class='lede'>{P['damage'][0]['n']:,} test photos with a confirmed label, each damaged in {len(P['damage']) - 1} ways. The usual training breaks when the colours change. Training with spoiled photos keeps the name.</p>")
LOW = 10 * int(10 * min(min(d["plain"], d["acc"]) for d in P["damage"]))      # the scale starts here, so that the differences can be seen
at = lambda x: f"{max(0, (100 * x - LOW) / (100 - LOW) * 100):.1f}%"
rows = ""
for d in P["damage"]:
    lo, hi = sorted((d["plain"], d["acc"]))
    tip = f"{d['name']}: {pc(d['acc'])} with spoiled photos in training, {pc(d['plain'])} without"
    rows += (f"<div class='dm' tabindex='0' title='{ui.esc(tip)}'><div class='nm'>{ui.esc(d['name'])}</div><div class='tr'><i class='ln' style='left:{at(lo)};width:calc({at(hi)} - {at(lo)})'></i>"
             f"<i class='dot plain' style='left:{at(d['plain'])}'></i><i class='dot ours' style='left:{at(d['acc'])}'></i></div><div class='vl'>{pc(d['acc'])}</div></div>")
ticks = "".join(f"<span style='left:{at(t / 100)}'>{t}%</span>" for t in range(LOW, 101, 10))
ui.show(f"<div class='damage' style='--step:{1000 / (100 - LOW):.3f}%'><div class='key'><span><i class='dot plain'></i>Usual training</span><span><i class='dot ours'></i>BlossomAI, trained with spoiled photos</span></div>{rows}<div class='dm ax'><div></div><div class='tr'>{ticks}</div><div></div></div></div>")

G = P["finder"]
ui.show(f"<h2>Seeing the whole flower</h2><p class='lede'>A name is only as good as the part of the photo that the app looks at. The finder first learned mostly from 102 ordinary garden flowers, and for a titan arum it saw only the skirt and not the spike. "
        f"So it studied the outlines of {G['learned']:,} more photos from the whole library. On {G['n']:,} new photos it now finds the flower in {pc(G['found'])} (before: {pc(G['found_before'])}), and the whole app gives the right name for {pc(G['named'])} (before: {pc(G['named_before'])}). "
        f"For the {G['flowers_hard']} flowers with unusual shapes the right names went from {pc(G['hard_before'])} to {pc(G['hard'])}.</p>")

W = P["app"]
paint = (W["yellow"]["right"] * W["yellow"]["n"] + W["blue"]["right"] * W["blue"]["n"]) / (W["yellow"]["n"] + W["blue"]["n"])
ui.show(f"<p class='lede' style='margin-top:1.6rem'>The chart tests the model alone. The whole app also has to find the flower in the photo first. It gave the right name for {pc(W['photo']['right'])} of normal photos, {pc(paint)} of photos painted yellow or blue, "
        f"{pc(W['upside_down']['right'])} of upside-down photos, {pc(W['negative']['right'])} of negatives, {pc(W['black']['right'])} of photos with nearly black petals and {pc(W['bad_crop']['right'])} of photos cut down to a third.</p>")

A = P["audit"]
ui.show(f"<h2>Where it still goes wrong</h2><p class='lede'>All {sum(A.values())} mistakes in the test were checked by eye. {A['mistake']} are clear mistakes of the model. In {A['label wrong, model right']} photos the label was wrong and the model was right. The others show some other flower or are unclear. The most frequent clear mistakes:</p>")
ui.show("<div class='mix'>" + "".join(f"<div>{glyph(a, 62)}<p><b>{ui.esc(F[a]['name'])}</b><span>was called</span><b>{ui.esc(F[b]['name'])}</b><span>{times(n)}</span></p>{glyph(b, 62)}</div>" for a, b, n in P["mixups"][:6]) + "</div>")
ui.show("<ul class='lines' style='--accent:var(--rani)'>" + "".join(f"<li>{ui.esc(x)}</li>" for x in P["limits"]) + "</ul>")

ui.show(f"<h2>Where the photos came from</h2><p class='lede'>{ui.esc(P['data_story'])}</p>")
ui.show("<table class='tbl'><thead><tr><th>Source</th><th>What it added</th><th class='num'>Photos used</th></tr></thead><tbody>" + "".join(f"<tr><td><a href='{s['url']}' target='_blank'>{ui.esc(s['name'])}</a></td><td>{ui.esc(s['what'])}</td><td class='num'>{s['n']:,}</td></tr>" for s in P["sources"]) + "</tbody></table>")
ui.show(f"<p class='soft' style='margin-top:1rem'>{ui.esc(P['photo_credits'])}</p>")
ui.footer()
