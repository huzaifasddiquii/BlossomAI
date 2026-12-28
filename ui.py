"""Everything the pages draw: theme, hero, herbarium sheet, bloom calendar, icons. Pure HTML strings, no model code."""
import base64
import html
import io
import json
import os
import re
import urllib.parse
import urllib.request

import cv2
import numpy as np
import streamlit as st
from PIL import Image

from glyphs import glyph, main_colour

APP_DIR = os.path.dirname(os.path.abspath(__file__))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
ART = "--art:url(app/static/art/{0}.webp);--art-tall:url(app/static/art/{0}_tall.webp);--bough:url(app/static/art/bough_{0}.webp);--spray:url(app/static/art/spray_{0}.webp);--petals:url(app/static/art/petals_{0}.webp);"
LIGHT = ART.format("day") + ("--page:#fffaf9;--sheet:rgba(255,255,255,.84);--ink:#451a2e;--soft:#7c5263;--line:#efd0d7;--leaf:#b23a68;--on-leaf:#ffffff;--leaf-soft:#fbe3e8;--rani:#cf1f63;--marigold:#ef9f1a;"
                             "--link:#8a2a6b;--track:#f6dce1;--good:#2b7a53;--bad:#b3261e;--title:#7a1642;--lead:#bd2f63;--shade:rgba(120,32,72,.42);--land:#ecc9d1")
DARK = ART.format("night") + ("--page:#0e2a24;--sheet:rgba(24,62,51,.86);--ink:#fdf1f4;--soft:#c6d8ce;--line:#34604f;--leaf:#7fd3a9;--on-leaf:#0c2a22;--leaf-soft:#1f5243;--rani:#dd3a78;--marigold:#ffc65c;"
                              "--link:#ffb3cc;--track:#27503f;--good:#8fe3b4;--bad:#ff9a8f;--title:#ffe6ee;--lead:#ff9dbd;--shade:rgba(0,0,0,.6);--land:#3b6a59")
WARN = {1: ("Take care", "#d98a00"), 2: ("Poisonous", "#d2491a"), 3: ("Very poisonous", "#b3121d")}
USE_NAMES = dict(garden="Garden", cut="Bouquets", medicine="Medicine", food="Food", decor="Decoration", worship="Worship", perfume="Perfume", farm="Farm",
                 dye="Dye", craft="Craft", cosmetic="Skin and hair", oil="Oil", textile="Cloth")


def changed(*files):
    """times of the last change; as an argument of a cached function it makes the app read new files after an update"""
    return tuple(os.path.getmtime(os.path.join(APP_DIR, f)) for f in files)


def esc(s):
    return html.escape(str(s), quote=False)


def show(h):
    """write HTML; one line, so Markdown never mistakes an indent for a code block"""
    st.markdown(re.sub(r"\s*\n\s*", "", h), unsafe_allow_html=True)


# ------------------------------------------------------------------ page frame
def frame(title="BlossomAI: name a flower from its photo"):
    st.set_page_config(page_title=title, page_icon="🌸", layout="wide", initial_sidebar_state="collapsed")
    css = open(os.path.join(APP_DIR, "assets", "style.css"), encoding="utf-8").read()
    ss = st.session_state
    if st.query_params.get("dark") == "1":              # links inside the page reload it, so they carry the theme along
        ss.setdefault("night", True)
    ss.dark = dark = ss.get("night", False)             # a switch forgets its position on another page, so the choice is kept beside it
    st.html(f"<style>:root{{{DARK if dark else LIGHT}}}{css}</style>")
    r = np.random.RandomState(7)
    fall = ""
    for i in range(20):                                 # far petals are small and slow, near ones large, soft and only at the edges
        near = i % 7 == 6
        x = r.choice([r.uniform(-1, 6), r.uniform(92, 98)]) if near else (i * 37 + 11) % 100
        size, t = (r.uniform(40, 52), r.uniform(11, 14)) if near else (r.uniform(13, 27), r.uniform(15, 27))
        fall += (f"<i class='{'near' if near else 'far'}' style='--x:{x:.0f}%;--s:{size:.0f}px;--t:{t:.1f}s;--d:-{r.uniform(0, t):.1f}s;--k:{4 if i % 6 == 2 else r.randint(4)};--o:{.5 if near else r.uniform(.6, .95):.2f};--w:{r.uniform(2, 6):.1f}vw'><b></b></i>")
    if dark:
        fall += "".join(f"<u style='--x:{x}%;--t:{t}s;--d:-{d}s'></u>" for x, t, d in ((8, 34, 3), (26, 29, 14), (49, 38, 21), (73, 31, 8), (90, 36, 27)))
    show(f"<div class='bough'></div><div class='spray'></div><div class='drift'>{fall}</div>")


def top_bar(here=1):
    """here = number of the page that is open"""
    st.html(f"<style>.st-key-topbar > :nth-child({here} of [data-testid='stElementContainer']) a {{ background: var(--leaf-soft) !important; }}</style>")
    with st.container(key="topbar", horizontal=True, vertical_alignment="center", gap="small"):
        st.page_link("app.py", label="Identify")
        st.page_link("pages/library.py", label="Flower library")
        st.page_link("pages/about_ai.py", label="How it was built")
        st.space("stretch") if hasattr(st, "space") else None
        st.toggle("Dark", key="dark", on_change=lambda: st.session_state.update(night=st.session_state.dark))


def footer():
    show("<div class='foot'>Names can be wrong. Never eat a plant or use it as medicine because of a photo. "
         "Plant names, years and native areas were checked with Kew's World Checklist of Vascular Plants.</div>")


def b64(img, fmt="PNG", quality=86):
    """numpy RGB(A) -> data URI"""
    buf = io.BytesIO()
    im = Image.fromarray(img)
    if fmt == "WEBP":
        im.save(buf, "WEBP", quality=quality)
    elif fmt == "JPEG":
        im.convert("RGB").save(buf, "JPEG", quality=quality)
    else:
        im.save(buf, "PNG")
    return f"data:image/{fmt.lower()};base64,{base64.b64encode(buf.getvalue()).decode()}"


# ------------------------------------------------------------------ hero
def _lp(d, cls, shut, w):
    return f"<path class='{cls} lp' d='{d}' style='--shut:{shut}deg;--w:{w}s;--far:{w * 2.4:.2f}s' stroke='rgba(90,20,55,.28)' stroke-width='1.4'/>"


def hero():
    def petal(t, L, W):
        import math
        a = math.radians(t)
        bx, by = 200, 236
        tx, ty = bx + L * math.sin(a), by - L * math.cos(a)
        nx, ny = math.cos(a) * W, math.sin(a) * W
        q = .52
        mx, my = bx + L * q * math.sin(a), by - L * q * math.cos(a)
        return f"M{bx},{by} C{mx - nx * 1.25:.0f},{my - ny * 1.25 + 14:.0f} {tx - nx * .62:.0f},{ty - ny * .62 + 16:.0f} {tx:.0f},{ty:.0f} C{tx + nx * .62:.0f},{ty + ny * .62 + 16:.0f} {mx + nx * 1.25:.0f},{my + ny * 1.25 + 14:.0f} {bx},{by}Z"
    p = ""
    for t, L, W, c, w in ((-82, 170, 26, "pb", .34), (82, 170, 26, "pb", .34), (-62, 188, 30, "pb", .28), (62, 188, 30, "pb", .28), (-42, 200, 33, "pa", .22), (42, 200, 33, "pa", .22), (-21, 210, 35, "pa", .16), (21, 210, 35, "pa", .16), (0, 216, 36, "pc", .1)):
        p += _lp(petal(t, L, W), c, -t * .8, w)
    for t, L, W, c, w in ((-54, 134, 27, "pc", .2), (54, 134, 27, "pc", .2), (-29, 146, 30, "pa", .12), (29, 146, 30, "pa", .12), (0, 140, 32, "pc", .04)):
        p += _lp(petal(t, L, W), c, -t * .8, w)
    lotus = ("<svg viewBox='0 0 400 300' role='img' aria-label='A lotus that keeps changing colour'>"
             "<ellipse class='ripple' cx='200' cy='262' rx='182' ry='24' fill='none' stroke='#e59ab2' stroke-width='2'/><ellipse class='ripple two' cx='200' cy='262' rx='182' ry='24' fill='none' stroke='#e59ab2' stroke-width='2'/>"
             "<path d='M52,262 a148,20 0 1 0 296,0 a148,20 0 1 0 -296,0Z' fill='#2f7a55'/><path d='M200,262 L70,252 M200,262 L330,252 M200,262 L118,276 M200,262 L282,276 M200,262 L200,281' stroke='#1f5c3f' stroke-width='2'/><g class='sway'>" + p + "</g>"
             + "".join(f"<path class='drop' style='--n:{i};fill:{c}' d='M200,0 C207,11 211,17 211,23 a11,11 0 0 1 -22,0 C189,17 193,11 200,0Z'/><ellipse class='splash' style='--n:{i}' cx='200' cy='112' rx='46' ry='30' fill='none' stroke='{c}' stroke-width='3'/>" for i, c in enumerate(("#f6c22f", "#6a83ec", "#f4f1ea", "#ef86b2"))) + "</svg>")
    show(f"""<div class='hero' style='visibility:hidden'><div>
      <h1>BlossomAI</h1>
      <p class='lead'>Names a flower from its shape and pattern, not its colour.</p>
      <p class='sub'>Give it any photo. It finds the flower, tells you what it is, and shows its season, its uses and the story behind its name.</p>
    </div><div class='hero-demo'>{lotus}<div class='hero-tag'><b>Lotus</b><em>Kamal, <i>Nelumbo nucifera</i></em>
      <span class='swap'><u>in its usual pink</u><u>painted yellow, still a lotus</u><u>painted blue, still a lotus</u><u>without colour, still a lotus</u></span></div></div></div>""")


def small_hero():
    """the banner once there is a photo: the answer should be visible without scrolling"""
    show("<div class='hero small'><b>BlossomAI</b><p>Names a flower from its shape and pattern, not its colour.</p></div>")


def received(name, thumb, w, h):
    """says clearly that the photo has arrived"""
    show(f"<div class='got'><img src='{thumb}' alt='Your photo'><div><b>Photo received</b><span>{esc(name)}</span><span>{w} x {h} pixels</span></div></div>")


# ------------------------------------------------------------------ waiting
STEPS = ("Finding the flower", "Reading its shape and pattern", "Checking the name")


def waiting(im):
    """The visitor's photo already lies on the paper and a magnifying lens glides over it while the model works.
    Returns a function: step number -> HTML."""
    h, w = im.shape[:2]
    k = 300 / max(h, w)
    W, H = round(w * k), round(h * k)
    photo = b64(cv2.resize(im, (max(2, W * 3 // 2), max(2, H * 3 // 2)), interpolation=cv2.INTER_AREA), "JPEG", 78)
    left = (f"<div class='sheet wait'><div class='press'><div class='scan' style='--W:{W}px;--H:{H}px;--photo:url({photo})'><div class='lens'></div></div></div>")
    return lambda now: left + "<div class='label'><ol class='wait-steps'>" + "".join(f"<li class='{'done' if i < now else 'now' if i == now else 'next'}'>{s}</li>" for i, s in enumerate(STEPS)) + "</ol></div></div>"


# ------------------------------------------------------------------ the sheet
def stamp(text, sub, colour):
    ring = f"M60,60 m-47,0 a47,47 0 1,1 94,0 a47,47 0 1,1 -94,0"
    return (f"<div class='stamp' style='--stamp:{colour}'><svg viewBox='0 0 120 120'><defs><path id='rg' d='{ring}'/></defs>"
            f"<circle cx='60' cy='60' r='57' fill='none' stroke='{colour}' stroke-width='3.4'/><circle cx='60' cy='60' r='39' fill='none' stroke='{colour}' stroke-width='1.6'/>"
            f"<text fill='{colour}' font-family='Mukta' font-weight='800' font-size='12.6' letter-spacing='1.2'><textPath href='#rg' startOffset='25%' text-anchor='middle'>{esc(sub)}</textPath></text>"
            f"<text x='60' y='71' text-anchor='middle' fill='{colour}' font-family='Rozha One' font-size='31'>{esc(text)}</text></svg></div>")


def sci_html(f):
    return f"{esc(f['sci'])}{' species' if f['genus_level'] else ''} <small>{esc(f['authors'])}</small>"


def exact(f, k, flowers, colour=""):
    """The sheet of the group, turned into the sheet of its exact kind k: "Lily" becomes "Oriental Lily".
    Family, uses, story and months are those of the group; name, home and marks belong to the kind.
    colour: the main colour of the flower. A few kinds have a well-known variety in one colour."""
    group = " Group" in k["sci"] or "'" in k["sci"]    # garden groups and varieties have no page at Kew and no home on the map
    return {**f, "name": k["name"], "hindi": k["local"] or f["hindi"], "sci": k["sci"], "authors": k["authors"], "genus_level": False, "native": k["native"], "about": [k["fact"]] + f["about"],
            "pattern": k["mark"], "usual_colours": [], "part_of": f["name"], "map": f.get("map", f["sci"]) if group or not regions(k["sci"])[1] else k["sci"], "variety": k.get("varieties", {}).get(colour, ""), "link": f["sci"] if group else k["sci"],
            "also": f"A kind of {f['name']}. Names of the whole group: {f['also'].rstrip('.')}", "rare": False}


def title(name):
    """the name in big letters, a size smaller when one word is too long for the line, like Chrysanthemum"""
    return f"<h2 class='long'>{esc(name)}</h2>" if max(map(len, name.split())) > 9 else f"<h2>{esc(name)}</h2>"


def label(f, intro):
    rows = [("Family", f"{esc(f['family'])} ({esc(f['family_common'].lower())})"), ("Kind of plant", esc(f["kind"])), ("Native to", esc(f["native"])), ("Blooms", esc(f["season"]))]
    dl = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)
    rare = "<p class='rare'>Rare or unusual</p>" if f.get("rare") else ""
    whole = f"<p class='kind-of'>A kind of {esc(in_text(f['part_of']))}</p>" if f.get("part_of") else ""
    variety = " or ".join(f"'{esc(v)}'" for v in f.get("variety", "").split(" or "))
    variety = f"<p class='kind-of'>In this colour it looks like the variety {variety}. Others look the same, so only the plant's label can prove it.</p>" if f.get("variety") else ""
    return f"<p class='answer'>{intro}</p>{title(f['name'])}<p class='local'>{esc(f['hindi'])}</p><p class='sci'>{sci_html(f)}</p>{whole}{variety}{rare}<dl>{dl}</dl>"


def warning(f):
    if not f["tox"]:
        return ""
    t, c = WARN[f["tox"]]
    return f"<div class='warn-tag' style='--w:{c}'><b>{t}.</b> {esc(f['note'])}</div>"


TAPES = "<div class='tape a'></div><div class='tape b'></div><div class='tape c'></div>"


def specimen(cut):
    """The photo lands on the paper, the outline that the model found is drawn around the flower, the rest of the photo
    fades away, and the flower is lifted, pressed and taped. cut: RGBA picture; its colours still hold the whole photo."""
    h, w = cut.shape[:2]
    found, _ = cv2.findContours((cut[..., 3] > 110).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    found = sorted((c for c in found if cv2.contourArea(c) > 0.006 * w * h), key=cv2.contourArea, reverse=True)[:6]
    line = "".join("M" + "L".join(f"{x},{y}" for x, y in cv2.approxPolyDP(c, 1.2, True)[:, 0]) + "Z" for c in found)
    return (f"<div class='specimen live' style='aspect-ratio:{w}/{h};--r:{w / h:.3f}'><img class='cut' src='{b64(cut, 'WEBP', 90)}' alt='The flower from your photo'>"
            f"<img class='print' src='{b64(cut[..., :3], 'JPEG', 80)}' alt='' aria-hidden='true'><svg class='trace' viewBox='0 0 {w} {h}' aria-hidden='true'><path pathLength='1' d='{line}'/><path pathLength='1' d='{line}'/></svg>{TAPES}</div>")


def shower(colours):
    """a handful of petals in the flower's own colours, thrown once over the finished sheet"""
    c = [x[2] for x in colours] or ["#e9629a", "#f6b93b"]
    spots = [((i * 37) % 100, (i * 13 % 20) / 28, 2.4 + (i * 7 % 10) / 10, 13 + i * 5 % 11) for i in range(20)]           # left %, delay, seconds, size
    return "<div class='shower' aria-hidden='true'>" + "".join(f"<i style='left:{x}%;--d:{d}s;--t:{t}s;--s:{s}px;--c:{c[i % len(c)]};--x:{(-1) ** i * (18 + 5 * (i % 4))}px'></i>" for i, (x, d, t, s) in enumerate(spots)) + "</div>"


def sheet(f, cut, intro, st_text, st_sub, st_col, note="", colours=None):
    show(f"<div class='sheet show'><div class='press'>{specimen(cut)}</div>"
         f"<div class='label'>{stamp(st_text, st_sub, st_col)}{label(f, intro)}{warning(f)}{note}</div>{shower(colours) if colours is not None else ''}</div>")


def outside_sheet(p, cut, stamp_text):
    """a flower that is not in the library: name from general knowledge, facts from Kew"""
    rows = [("Family", esc(p["family"])), ("Kind of plant", esc(p["kind"])), ("Native to", esc(p["native"])), ("Present name", esc(p["named"]))]
    dl = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows if v)
    show(f"<div class='sheet show'><div class='press'>{specimen(cut)}</div>"
         f"<div class='label'>{stamp(stamp_text, 'FROM OUTSIDE', '#3445b4')}<p class='answer'>Not in the library, but it looks like</p>{title(p['name'])}<p class='sci'>{esc(p['sci'])}</p><dl>{dl}</dl>"
         "<div class='ext-note'>The app has no training photos of this one. The name comes from the general knowledge of the pretrained network, so please check it.</div></div></div>")


MASS = set("coffee espresso beer drink red wine clothes sunglasses jeans food bread broccoli cauliflower cabbage guacamole honey hay paint pottery furniture machinery baggage perfume sunscreen lotion soup toilet paper cloth concrete dough chocolate sauce mashed potato ice cream plate rack binoculars ammunition".split()) | {"red wine", "ice cream", "toilet paper", "mashed potato", "chocolate sauce", "face powder", "hair spray", "parallel bars", "carbonara"}


@st.cache_data(show_spinner=False)
def _world(version):
    d = os.path.join(APP_DIR, "data")
    return json.load(open(os.path.join(d, "world.json"), encoding="utf-8")), json.load(open(os.path.join(d, "native.json"), encoding="utf-8"))


def regions(sci):
    """-> (world, native region numbers, regions where people brought it); both sets are empty when Kew has no record"""
    world, native = _world(changed("data/world.json", "data/native.json"))
    a, b = native.get(sci, ("", ""))
    nr = lambda s: {int(s[i:i + 2], 36) for i in range(0, len(s), 2)}
    return world, nr(a), nr(b)


def world_map(sci, colour):
    """Where it grows, as a map of dots. The home regions open like a flower, from their middle outwards."""
    world, home, moved = regions(sci)
    if not home:
        return
    dots = world["dots"]
    mine = [(x, y) for x, y, a in dots if a in home]
    cx, cy = np.median([p[0] for p in mine]), np.median([p[1] for p in mine])
    path = lambda ps: "".join(f"M{x:g} {y:g}h0" for x, y in ps)
    ring = [[] for _ in range(6)]
    far = max(1.0, max(((x - cx) ** 2 + (y - cy) ** 2) ** .5 for x, y in mine))
    for x, y in mine:
        ring[min(5, int(6 * ((x - cx) ** 2 + (y - cy) ** 2) ** .5 / far))].append((x, y))
    names = sorted(world["areas"][i][1] for i in home)
    text = ", ".join(names[:12]) + (f" and {len(names) - 12} more regions" if len(names) > 12 else "")
    w = 2 * world["r"]
    show(f"<h2>Where it grows wild</h2><div class='world'><svg viewBox='0 0 {world['w']} {world['h']}' role='img' aria-label='World map. Native to: {esc(text)}'><g fill='none' stroke-linecap='round' stroke-width='{w:g}'>"
         f"<path d='{path((x, y) for x, y, a in dots if a not in home and a not in moved)}' stroke='var(--land)'/><path d='{path((x, y) for x, y, a in dots if a in moved)}' stroke='{colour}' stroke-opacity='.36'/>"
         + "".join(f"<path class='home' style='--i:{i}' d='{path(r)}' stroke='{colour}' stroke-width='{w * 1.22:g}'/>" for i, r in enumerate(ring) if r)
         + f"</g></svg><p class='keys'><span><i style='background:{colour}'></i>Its home</span>" + (f"<span><i style='background:{colour};opacity:.36'></i>Brought there by people</span>" if moved else "") + f"</p><p class='soft'>{esc(text)}. Regions after Kew's World Checklist of Vascular Plants.</p></div>")


EMPTY = '<svg viewBox="0 0 10 10" width="58" height="58"></svg>'


def bouquet(im, found, flowers, all_kinds=()):
    """the whole photo with a numbered pin on every flower, and the list beside it"""
    h, w = im.shape[:2]
    k = min(1.0, 1000 / max(h, w))
    pic = b64(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im, "JPEG", 84)
    kinds = {}
    for n, q in enumerate(found, 1):
        name = q["other"]["name"] if not q["flower"] else flowers[q["flower"]]["name"] if q.get("kind") is None else all_kinds[q["kind"]]["name"]
        kinds.setdefault((name, q["flower"]), []).append((n, q))
    pins = "".join(f"<i class='pin{'' if q['sure'] else ' maybe'}' style='left:{100 * (q['box'][0] + q['box'][2]) / 2 / w:.1f}%;top:{100 * (q['box'][1] + q['box'][3]) / 2 / h:.1f}%;--n:{n}'>{n}</i>" for n, q in enumerate(found, 1))
    rows = ""
    for (name, fid), qs in sorted(kinds.items(), key=lambda t: -len(t[1])):
        best = max(q["prob"] for _, q in qs)
        body = (f"{glyph(fid, 58) if fid else EMPTY}<div><b>{esc(name)}{f' × {len(qs)}' if len(qs) > 1 else ''}</b>"
                f"<span>{pct(best)} match{'' if any(q['sure'] for _, q in qs) else ', not certain'}</span></div><em>{' '.join(f'<u>{n}</u>' for n, _ in qs)}</em>")
        rows += f"<a href='{library_link(fid)}' target='_self'>{body}</a>" if fid else f"<div class='c'>{body}</div>"
    show(f"<h2>{len(found)} flowers, {len(kinds)} kind{'s' if len(kinds) > 1 else ''}</h2><div class='bouquet'><figure><img src='{pic}' alt='Your photo with a pin on every flower'>{pins}</figure><div class='found'>{rows}</div></div>")


def opinion(answer, ours, flowers, match):
    """what Pl@ntNet says, next to our own answer. match(sci) = id of our own sheet or None"""
    if answer["state"] != "ok":
        text = {"nothing": "Pl@ntNet did not recognise a plant in this photo.", "full": "The free questions to Pl@ntNet are used up for today. They start again at 5:30 in the morning, Indian time.",
                "key": "Pl@ntNet did not accept the key of this app. The owner has to check PLANTNET_KEY in the settings.", "offline": "Pl@ntNet could not be reached. Please try again in a moment."}[answer["state"]]
        show(f"<div class='second'><h3>Second opinion</h3><p>{text}</p></div>")
        return
    rows = ""
    for i, n in enumerate(answer["names"]):
        fid = match(n["sci"])
        name = flowers[fid]["name"] if fid else (n["common"] or n["sci"])
        rows += (f"<a href='{library_link(fid)}' target='_self'>" if fid else "<div class='c'>") + f"<b>{esc(name[0].upper() + name[1:])}</b><span><i>{esc(n['sci'])}</i>, {esc(n['family'])}</span><em>{pct(n['score'])}</em>" + ("</a>" if fid else "</div>")
    first = match(answer["names"][0]["sci"])
    agree = "<p class='same'>Both agree.</p>" if ours and first == ours else ""
    show(f"<div class='second'><h3>Second opinion from Pl@ntNet</h3>{agree}<div class='rows'>{rows}</div><p class='soft small'>The image-based plant species identification service used, is based on the Pl@ntNet recognition API, regularly updated and accessible through the site <a href='https://my.plantnet.org/' target='_blank'>my.plantnet.org</a>.</p></div>")


def scroll_to_answer(key):
    """move the page to the sheet once per photo (needed on phones, where the samples fill the screen)"""
    try:
        st.html(f"<script>/* {key} */ setTimeout(() => (document.querySelector('.scene') ?? document.querySelector('.sheet'))?.scrollIntoView({{behavior: 'smooth', block: 'start'}}), 250)</script>", unsafe_allow_javascript=True)
    except TypeError:                              # older Streamlit: no scrolling, everything else works
        pass


def with_article(w):
    return w if w in MASS or w.startswith(("a ", "an ")) else ("an " if w[0].lower() in "aeiou" and not w.startswith(("uni", "one")) else "a ") + w


def closest(rows, flowers):
    """library flowers that look most like the photo"""
    show("<div class='cands'>" + "".join(f"<a href='{library_link(i)}' target='_self'>{glyph(i, 74)}<div><b>{esc(flowers[i]['name'])}</b><span>{esc(second_name(flowers[i]))}<br>{pct(p)} match</span></div></a>" for i, p in rows) + "</div>")


def _wiki_page(d):
    p = next(iter(d["query"]["pages"].values()))
    return p["extract"].split("\n")[0], "https://en.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_"))


@st.cache_data(ttl=86400, show_spinner=False, max_entries=300)
def wiki_summary(title):
    """A few lines from Wikipedia, fetched live. Two addresses are tried; None when there is no connection or no page."""
    t = urllib.parse.quote(title.replace("× ", "×").replace(" ", "_"), safe="")
    routes = [("https://en.wikipedia.org/api/rest_v1/page/summary/" + t, lambda d: (d["extract"], d["content_urls"]["desktop"]["page"])),
              ("https://en.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&redirects=1&format=json&titles=" + t, _wiki_page)]
    for url, read in routes:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "BlossomAI/1.0 (student project; flower identification)"}), timeout=4) as r:
                text, page = read(json.load(r))
            if len(text) > 60 and page.startswith("https://en.wikipedia.org/"):
                return text, page
        except Exception:
            continue
    return None


MATERIAL = {"paper": "paper", "cloth": "cloth or yarn", "hard": "glass, clay or metal", "plastic": "plastic or silk"}


def scene_words(s):
    """(title, text) about the vase and the material, or None for a normal photo of a real flower"""
    vase, m = s["vase"], s["material"]
    if s["picture"]:
        return ("A picture of a flower vase" if vase else "A picture of a flower"), "This looks like a painting, a drawing or a print, not a photo of real flowers."
    if m == "plastic":
        return ("Flower vase with artificial flowers" if vase else "Artificial flowers"), "These are not real flowers. They look like plastic or silk."
    if m == "unknown":
        return ("Flower vase with artificial or handmade flowers" if vase else "Artificial or handmade flowers"), "These are not real flowers. The photo does not show clearly what they are made of."
    if m:
        return ("Handmade flower vase" if vase else "Handmade flowers"), f"These are not real flowers. They look like they are made of {MATERIAL[m]}."
    if s["dried"]:
        return ("Flower vase with dried flowers" if vase else "Dried flowers"), "The flowers are real, but dried."
    if s["maybe"]:
        return "Flower vase" if vase else "Real or artificial?", "The flowers may be artificial. Good silk flowers look real in a photo, so touch one to be sure."
    if vase and s["crafted"] >= 0.15:                    # half of the real bouquets and nearly all silk ones that look real end up here
        return "Flower vase, probably with real flowers", "The flowers look real, but good silk flowers can look the same in a photo. Touch one to be sure."
    if vase:
        return "Flower vase with real flowers", "The flowers look fresh and real."
    return None


def vase_drawing(made, vase):
    """three stems that grow out of a vase; folded paper petals for handmade flowers, round ones for real flowers"""
    petal = "<path d='M0,0L-5,-9L0,-17L5,-9Z'/><path class='fold' d='M0,0L0,-17L5,-9Z'/>" if made else "<path d='M0,0C-9,-5 -7,-17 0,-17C7,-17 9,-5 0,0Z'/>"
    head = lambda x, y, k, i: f"<g class='bl' style='--i:{i}' transform='translate({x} {y}) scale({k})'><g>" + "".join(f"<g transform='rotate({a})'>{petal}</g>" for a in range(0, 360, 60 if made else 45)) + "<circle r='4.6'/></g></g>"
    pot = "<path class='jar' d='M41,72h38c-1,7 -7,10 -6,18c1,9 13,14 13,29c0,14 -9,20 -26,20s-26,-6 -26,-20c0,-15 12,-20 13,-29c1,-8 -5,-11 -6,-18Z'/><path class='shine' d='M45,103c-4,6 -5,13 -2,21'/>" if vase else ""
    return (f"<svg class='vase{' made' if made else ''}' viewBox='0 0 120 146' aria-hidden='true'><g class='st'><path pathLength='1' d='M60,{'90' if vase else '138'}C60,66 60,52 60,32'/><path pathLength='1' d='M57,{'90' if vase else '138'}C54,70 42,62 32,49'/>"
            f"<path pathLength='1' d='M63,{'90' if vase else '138'}C66,72 78,64 89,53'/></g>{head(32, 47, .9, 1)}{head(89, 51, .84, 2)}{head(60, 28, 1.12, 0)}{pot}</svg>")


def scene(s, found=0, bunch=False):
    """the line above the sheet: is it a vase, and are the flowers real or made by hand? bunch = the name comes from close-ups"""
    words = scene_words(s)
    if not words:
        return
    share = s["crafted"] if s["material"] else None
    many = f" The app can see {found} flowers in it." if s["vase"] and found > 1 else ""
    one = " It found the name by looking at the flowers one by one." if bunch and share else " The app found the name by looking at the flowers one by one." if bunch else ""
    show(f"<div class='scene'>{vase_drawing(bool(s['material']), s['vase'])}<div><h2>{esc(words[0])}</h2><p>{esc(words[1])}{many}{f' The app is {pct(share)} sure.' if share else ''}{one}</p></div></div>")


def in_text(name):
    '''a flower name inside a sentence: "Lily" becomes "lily", but "Himalayan blue poppy" keeps its capital'''
    name = name.split(" (")[0].lower()
    for word in ("himalayan", "dutchman", "lenten"):
        name = name.replace(word, word.capitalize())
    return name


def which_kind(f, rows, kinds, sure):
    """the kinds of the group that fit best, with the marks that tell them apart"""
    if len(rows) < 2:
        return
    group = in_text(f.get("part_of") or f["name"])
    text = f"The app knows {len(rows)} kinds of {esc(group)}. These fit your photo best." if sure else f"The app knows {len(rows)} kinds of {esc(group)}, but this photo does not show clearly which one it is. These come closest."
    cards = "".join(f"<div class='kd{' first' if sure and n == 0 else ''}'><em>{pct(p)}</em><b>{esc(kinds[i]['name'])}</b><i>{esc(kinds[i]['sci'])}</i><p>{esc(kinds[i]['mark'])}</p></div>" for n, (i, p) in enumerate(rows[:3]))
    show(f"<h2>Which {esc(group)} is it?</h2><p class='lede'>{text}</p><div class='kinds'>{cards}</div>")


def all_kinds(f, kinds):
    """library page: every kind of this flower that the app can tell apart"""
    mine = [k for k in kinds if k["parent"] == f["id"]]
    if mine:
        show(f"<h2>{len(mine)} kinds the app can tell apart</h2><div class='kinds all'>" + "".join(f"<div class='kd'><b>{esc(k['name'])}</b><i>{esc(k['sci'])}</i><p>{esc(k['mark'])} {esc(k['fact'])}</p><span>{esc(k['native'])}</span></div>" for k in sorted(mine, key=lambda k: k["name"])) + "</div>")


def empty_sheet(picture, title, text, extra="", mark=("None", "NO FLOWER HERE", "#b3261e"), intro="Looked for a flower"):
    show(f"<div class='sheet'><div class='press'><div class='noflower'><div class='empty'><img src='{picture}' alt='Your photo'></div></div></div>"
         f"<div class='label'>{stamp(*mark)}<p class='answer'>{intro}</p><h2>{esc(title)}</h2><p style='font-size:1.12rem;margin:6px 0 0'>{text}</p>{extra}</div></div>")


# ------------------------------------------------------------------ facts
ICON = {  # simple line drawings on a 40 x 40 grid
    "garden": "<path d='M20 34V17M20 22c-7 0-10-4-10-9 7 0 10 4 10 9ZM20 18c6 0 10-4 10-10-7 0-10 5-10 10Z'/><path d='M9 34h22'/>",
    "cut": "<path d='M14 34l3-15M26 34l-3-15M12 24h16'/><circle cx='14' cy='12' r='5'/><circle cx='26' cy='12' r='5'/><circle cx='20' cy='7' r='4'/>",
    "medicine": "<path d='M11 19h18l-2 9a4 4 0 0 1-4 3h-6a4 4 0 0 1-4-3Z'/><path d='M22 19l8-12M16 35h8'/>",
    "food": "<path d='M7 20h26a13 13 0 0 1-26 0Z'/><path d='M14 14c0-3 3-3 3-6M22 14c0-3 3-3 3-6M13 35h14'/>",
    "decor": "<path d='M5 10c9 12 21 12 30 0'/><circle cx='9' cy='15' r='3'/><circle cx='16' cy='19' r='3'/><circle cx='24' cy='19' r='3'/><circle cx='31' cy='15' r='3'/><path d='M20 23v10'/>",
    "worship": "<path d='M8 24h24c-2 7-7 9-12 9s-10-2-12-9Z'/><path d='M20 21c-4-4-3-8 0-13 3 5 4 9 0 13Z'/>",
    "perfume": "<rect x='11' y='17' width='18' height='17' rx='4'/><path d='M17 17v-5h6v5M16 8h8M29 8h1M32 5h1M33 10h1'/>",
    "farm": "<ellipse cx='20' cy='22' rx='7' ry='9'/><path d='M13 20h14M13 25h14M14 15c-7-7-12-2-3 4M26 15c7-7 12-2 3 4M18 13l-2-5M22 13l2-5'/>",
    "dye": "<path d='M20 6c7 9 10 13 10 18a10 10 0 0 1-20 0c0-5 3-9 10-18Z'/><path d='M15 25a5 5 0 0 0 5 5'/>",
    "craft": "<path d='M7 18h26l-3 15H10Z'/><path d='M12 18c0-14 16-14 16 0M9 23h22M10 28h20'/>",
    "cosmetic": "<rect x='13' y='14' width='14' height='20' rx='3'/><path d='M17 14V9h6v5M13 22h14'/>",
    "oil": "<path d='M16 6h8M18 6v7c-6 3-7 6-7 10v7a4 4 0 0 0 4 4h10a4 4 0 0 0 4-4v-7c0-4-1-7-7-10V6M11 24h18'/>",
    "textile": "<path d='M8 10h24v20H8ZM8 17h24M8 23h24M16 10v20M24 10v20'/>"}


def uses(f):
    col = "var(--leaf)"
    show("<div class='uses'>" + "".join(f"<div><svg viewBox='0 0 40 40' fill='none' stroke='{col}' stroke-width='2.1' stroke-linecap='round' stroke-linejoin='round'>{ICON[k]}</svg><p style='margin:0'><b>{USE_NAMES[k]}</b><span>{esc(t)}</span></p></div>" for k, t in f["uses"]) + "</div>")


def accent(f):
    """the flower's own colour, or rani pink when the petals are too pale to see on paper"""
    c = main_colour(f["id"])
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#e9629a" if min(r, g, b) > 185 else c


def ink_on(c):
    """dark or white letters, whichever is easier to read on the colour c"""
    r, g, b = (((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in (int(c[i:i + 2], 16) for i in (1, 3, 5)))
    return "#1b0d16" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.19 else "#ffffff"


def calendar(f, now):
    """a flower with twelve petals, one per month; coloured petals = months in bloom"""
    c = accent(f)
    s = ""
    for i in range(12):
        on = i + 1 in f["months"]
        s += (f"<g class='mp' style='--i:{i}' transform='rotate({i * 30})'><path d='M0,-34 C-30,-58 -31,-112 0,-128 C31,-112 30,-58 0,-34Z' fill='{c if on else 'var(--track)'}' stroke='{'var(--ink)' if i + 1 == now else 'none'}' stroke-width='3.4'/></g>")
    for i in range(12):
        a = np.radians(i * 30)
        on = i + 1 in f["months"]
        s += f"<text x='{93 * np.sin(a):.1f}' y='{-93 * np.cos(a) + 5:.1f}' text-anchor='middle' font-family='Mukta' font-size='15' font-weight='{800 if on else 400}' fill='{ink_on(c) if on else 'var(--soft)'}'>{MONTHS[i]}</text>"
    s += "<circle r='25' fill='var(--marigold)'/>"
    inb = now in f["months"]
    state = f"It should be in bloom now, in {LONG[now - 1]}." if inb else f"It is not usually in bloom in {LONG[now - 1]}."
    return (f"<div class='bloom'><svg viewBox='-134 -134 268 268' role='img' aria-label='Months in bloom: {', '.join(MONTHS[m - 1] for m in f['months'])}'>{s}</svg><div><p style='font-size:1.16rem;font-weight:600;margin:0 0 6px'>{esc(f['season'])}</p><p>{state} The outlined petal is this month.</p><p class='soft'>Months can shift with the climate and the variety.</p></div></div>")


def about(f, now):
    facts = "".join(f"<li>{esc(x)}</li>" for x in f["about"])
    show(f"<div class='pair'><div><h2>What makes it special</h2><ul class='lines' style='--accent:{accent(f)}'>{facts}</ul></div><div><h2>When it blooms</h2>{calendar(f, now)}</div></div>")
    show("<h2>What it is used for</h2>")
    uses(f)
    sym = f"<div><h3>Symbol</h3><p>{esc(f['symbol'])}.</p></div>" if f["symbol"] else ""
    show(f"""<h2>Its story</h2><div class='story'>
      <div><h3>Where the name comes from</h3><p>{esc(f['origin'])}</p></div>
      <div><h3>When it was discovered</h3><p>{esc(f['discovered'])}</p></div>
      <div><h3>How to recognise it</h3><p>{esc(f['pattern'])}</p></div>
      <div><h3>Other names</h3><p>{esc(f['also'])}.</p></div>{sym}</div>""")


@st.cache_data
def _links(version):
    return json.load(open(os.path.join(APP_DIR, "data", "links.json"), encoding="utf-8"))


def links():
    """addresses that tools/check_links.py has opened: Wikipedia titles that differ from the scientific name, Kew's page numbers, and the word for poison on each page"""
    return _links(changed("data/links.json"))


def _wiki_page_url(title):
    return "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe="_(),-'.")


def wiki_url(f):
    """the page about this plant. Without a page of its own, Wikipedia's search shows what mentions it."""
    name = f.get("link", f["sci"])
    title = links()["wiki"].get(name, name)
    if not title:
        return "https://en.wikipedia.org/w/index.php?search=" + urllib.parse.quote_plus(f'"{name}"')
    return _wiki_page_url(title)


def proof_page(f):
    """title of the page that proves it, when that is not the flower's own page: its genus, its family or its poison"""
    found = links()["poison"].get(f["id"]) if f["tox"] else None
    return found[0] if isinstance(found, list) else ""


def proof_url(f):
    """a Wikipedia page that says that the plant is poisonous, opened at that word"""
    found = links()["poison"].get(f["id"]) if f["tox"] else None
    if not found:
        return None
    page, word = (wiki_url(f), found) if isinstance(found, str) else (_wiki_page_url(found[0]), found[1])
    return page + "#:~:text=" + urllib.parse.quote(word)


def kew_url(f):
    """Kew Gardens files plants under their scientific names only, so this opens the plant's own page and not a search"""
    name = f.get("link", f["sci"])
    number = links()["kew"].get(name)
    if number:
        return "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:" + number
    return "https://powo.science.kew.org/results?q=" + urllib.parse.quote(name.replace("× ", ""))


def bars(rows, flowers):
    """[(id, prob)] -> ranked bars"""
    h = "<div class='bars'>"
    for i, (fid, p) in enumerate(rows):
        f = flowers[fid]
        h += f"<div class='bar'>{glyph(fid, 34)}<div class='nm{' first' if i == 0 else ''}'>{esc(f['name'])}</div><div class='tr'><div class='fl{' first' if i == 0 else ''}' style='width:{max(.6, 100 * p):.1f}%;animation-delay:{i * .07:.2f}s'></div></div><div class='vl'>{pct(p)}</div></div>"
    show(h + "</div>")


def pct(p):
    return ">99%" if p > .995 else "<1%" if p < .005 else f"{100 * p:.0f}%"


def second_name(f):
    """the Hindi name in Latin letters; in Devanagari when it is the same word as the English name"""
    latin, _, rest = f["hindi"].partition(" (")
    return latin if latin.lower() not in f["name"].lower() or not rest else rest.rstrip(")")


def library_link(fid):
    return f"library?flower={fid}" + ("&dark=1" if st.session_state.get("dark") else "")


def _away(url, text):
    return f"<a href='{html.escape(url, quote=True)}' target='_blank' rel='noopener'>{text}</a>"


def link_table(flowers):
    """the library as a list: when it blooms, whether it is poisonous, and the pages that prove it"""
    rows = ""
    for f in flowers:
        word, colour = WARN.get(f["tox"], ("No known poison", "var(--good)"))
        proof, page = proof_url(f), proof_page(f)
        go = (_away(wiki_url(f), "Wikipedia") if page or not proof else "") + (_away(proof, "Proof on Wikipedia" + (f" ({esc(page)})" if page else "")) if proof else "") + _away(kew_url(f), "Kew Gardens")
        note = f"<span>{esc(f['note'])}</span>" if f["tox"] else ""
        rows += (f"<tr><td class='pic'>{glyph(f['id'], 44)}</td><td><a class='nm' href='{library_link(f['id'])}' target='_self'>{esc(f['name'])}</a><i>{esc(f['sci'])}</i></td><td class='when'>{esc(f['season'].rstrip('.'))}</td>"
                 f"<td><b style='color:{colour}'>{word}</b>{note}</td>"
                 f"<td class='go'>{go}</td></tr>")
    show(f"<div class='wide-table'><table class='proof'><thead><tr><th></th><th>Flower</th><th>Blooms</th><th>Safety</th><th>Check it</th></tr></thead><tbody>{rows}</tbody></table></div>")


def sources(f):
    """under the buttons: what Kew has and what it does not have, the name to look for there, and where Wikipedia speaks of the poison"""
    name = f.get("link", f["sci"])
    text = (f"Kew Gardens keeps the world's list of plant names: the correct name, the family, older names and where the plant grows wild. Many of its pages have no description, so for the season, the uses and the story read this page or Wikipedia. "
            f"Kew files plants under scientific names. This one is <i>{esc(name)}</i> in the family {esc(f['family'])}; a search there for \"{esc(f['name'])}\" may find nothing.")
    proof = proof_url(f)
    if proof:
        text += f" {_away(proof, 'See where Wikipedia says that it is not safe')}."
    show(f"<p class='soft sources'>{text}</p>")


def shelf(flowers):
    """grid of drawings that open the library page of each flower"""
    return "<div class='shelf'>" + "".join(f"<a href='{library_link(f['id'])}' target='_self'>{glyph(f['id'], 104)}<b>{esc(f['name'])}</b><span>{esc(second_name(f))}</span></a>" for f in flowers) + "</div>"
