"""
The moving banner of the README (assets/banner_day.svg and assets/banner_night.svg): the app's own artwork, a swaying bough and falling petals.

    pip install fonttools brotli pillow
    python tools/make_banner.py
"""
import base64
import io
import math
import os
import random

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1280, 420
TITLE, LINE, SMALL = "PetalPrint", "Names a flower from its shape and pattern, not its colour.", "Give it any photo. It tells you the name, the season, the uses and the story."


def font(name, text):
    """only the letters that are needed"""
    f = TTFont(os.path.join(ROOT, "static", "fonts", name))
    s = subset.Subsetter(subset.Options(layout_features=["*"], notdef_outline=True))
    s.populate(text=text)
    s.subset(f)
    f.flavor = "woff2"
    b = io.BytesIO()
    f.save(b)
    return "data:font/woff2;base64," + base64.b64encode(b.getvalue()).decode()


def picture(name, box=None, size=None, q=82):
    im = Image.open(os.path.join(ROOT, "static", "art", name))
    im = im.crop(box) if box else im
    im = im.resize(size, Image.LANCZOS) if size else im
    b = io.BytesIO()
    im.save(b, "WEBP", quality=q, method=6)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def banner(tag, title, line, small, tip, heart, vein):
    r = random.Random(5)
    petals = ""
    for i in range(22):
        s, t = r.uniform(.5, 1.15), r.uniform(9, 17)
        petals += (f"<g class='f' style='--x:{(i * 59 + 20) % W}px;--t:{t:.1f}s;--d:-{r.uniform(0, t):.1f}s;--w:{r.uniform(20, 60):.0f}px;opacity:{r.uniform(.6, .95):.2f}'>"
                   f"<g class='s'><path transform='scale({s:.2f})' d='M0,0C-4,-2 -13,-9 -10,-18C-9,-23 -4,-26 -1,-24C1,-26 8,-24 10,-17C12,-9 4,-2 0,0Z' fill='url(#p)' stroke='{vein}' stroke-opacity='.35' stroke-width='.6'/></g></g>")
    glow = "" if tag == "day" else "".join(f"<circle class='g' cx='{r.randint(40, W - 40)}' cy='{r.randint(60, H - 30)}' r='2.6' fill='#ffe89a' style='animation-delay:-{r.uniform(0, 4):.1f}s'/>" for _ in range(14))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="PetalPrint. {LINE}">
<style>
@font-face{{font-family:R;src:url({font('rozha-one-latin-400-normal.woff2', TITLE)})}}
@font-face{{font-family:M;src:url({font('mukta-latin-600-normal.woff2', LINE)})}}
@font-face{{font-family:N;src:url({font('mukta-latin-400-normal.woff2', SMALL)})}}
.b{{transform-origin:{W}px 20px;animation:b 9s ease-in-out infinite alternate}}
.f{{animation:f var(--t) linear var(--d) infinite}}
.s{{animation:s calc(var(--t)*.3) ease-in-out var(--d) infinite alternate}}
.g{{animation:g 2.6s ease-in-out infinite alternate}}
@keyframes b{{from{{transform:rotate(-.9deg)}}to{{transform:rotate(1.3deg)}}}}
@keyframes f{{from{{transform:translate(var(--x),-40px)}}to{{transform:translate(var(--x),{H + 50}px)}}}}
@keyframes s{{from{{transform:translateX(calc(var(--w)*-1)) rotate(-50deg)}}to{{transform:translateX(var(--w)) rotate(120deg)}}}}
@keyframes g{{from{{opacity:.05}}to{{opacity:.95}}}}
@media (prefers-reduced-motion:reduce){{.b,.f,.s,.g{{animation:none}}.f{{display:none}}}}
</style>
<defs><linearGradient id="p" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{tip}"/><stop offset="1" stop-color="{heart}"/></linearGradient><clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>
<g clip-path="url(#c)">
<image href="{picture(tag + '.webp', (0, 512, 1760, 1090), (W, H))}" width="{W}" height="{H}"/>
<g class="b"><image href="{picture('bough_' + tag + '.webp', size=(660, 418))}" x="{W - 640}" y="-16" width="660" height="418"/></g>
{glow}
<text x="72" y="196" font-family="R,Georgia,serif" font-size="118" fill="{title}">{TITLE}</text>
<text x="76" y="252" font-family="M,Arial,sans-serif" font-size="28" font-weight="600" fill="{line}">{LINE}</text>
<text x="76" y="292" font-family="N,Arial,sans-serif" font-size="21" fill="{small}">{SMALL}</text>
{petals}
</g></svg>
"""


for args in (("day", "#7a1642", "#b52a5e", "#7c5263", "#fbc6d5", "#e4688f", "#c9476f"), ("night", "#ffe6ee", "#ff9dbd", "#c6d8ce", "#ffd0de", "#f0719c", "#a8285c")):
    p = os.path.join(ROOT, "assets", f"banner_{args[0]}.svg")
    open(p, "w", encoding="utf-8").write(banner(*args))
    print(p, os.path.getsize(p) // 1000, "KB")
