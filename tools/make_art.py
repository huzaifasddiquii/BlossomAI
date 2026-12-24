"""
Paints the backgrounds of the app: watercolour washes, flowering boughs, loose petals. Everything is drawn by this script,
no stock pictures. Run it only to change the artwork:

    pip install cairocffi opencv-python-headless numpy pillow
    python tools/make_art.py            # writes static/art/*.webp
"""
import math
import os
import sys

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "art")
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


# ------------------------------------------------------------------ watercolour
def noise(h, w, r, first=3, octaves=5):
    """soft clouds, 0..1; every layer is turned, so that the grid behind it never shows"""
    out, amp, d = np.zeros((h, w), np.float32), 1.0, int(math.hypot(w, h)) + 2
    for o in range(octaves):
        n = first * 2 ** o
        big = cv2.resize(r.rand(n + 3, n + 3).astype(np.float32), (d, d), interpolation=cv2.INTER_CUBIC)
        turn = cv2.getRotationMatrix2D((d / 2, d / 2), r.uniform(20, 70), 1.42)
        turn[:, 2] += [(w - d) / 2, (h - d) / 2]
        out += amp * cv2.warpAffine(big, turn, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        amp *= .5
    return np.clip((out - out.min()) / (out.max() - out.min()), 0, 1)


def blot(h, w, r, cx, cy, rx, ry, turn=0.0, wet=.5, layers=26):
    """coverage of one wet brush mark: many thin, slightly different layers, so the edge is soft in some places and sharp in others"""
    n, t = 14, r.rand() * 6.28
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    base = np.stack([np.cos(a) * rx, np.sin(a) * ry], 1) * r.uniform(.82, 1.12, (n, 1))
    rot = np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])
    base = base @ rot + [cx, cy]

    def rough(p, k, size):
        for _ in range(k):
            q = np.roll(p, -1, 0)
            mid = (p + q) / 2 + r.normal(0, 1, p.shape) * np.linalg.norm(q - p, axis=1, keepdims=True) * size
            p = np.stack([p, mid], 1).reshape(-1, 2)
        return p
    base = rough(base, 3, .16)
    m = np.zeros((h, w), np.float32)
    for _ in range(layers):
        one = np.zeros((h, w), np.uint8)
        cv2.fillPoly(one, [np.round(rough(base, 2, .3 * wet + .08) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        m += one.astype(np.float32) / 255
    m /= layers
    soft = cv2.GaussianBlur(m, (0, 0), max(1.0, wet * min(h, w) * .035))
    mix = noise(h, w, r, 4, 3)
    return m * mix + soft * (1 - mix)


def lay(paper, cover, colour, strength, r, edge=.5, grain=.2):
    """put pigment on the paper; colours darken each other like real paint"""
    h, w = cover.shape
    line = np.abs(cv2.Laplacian(cv2.GaussianBlur(cover, (0, 0), 2.2), cv2.CV_32F)) * 26
    pigment = cover * (1 - grain + 2 * grain * noise(h, w, r, 9, 5)) * strength + np.clip(line, 0, 1) * edge * strength * np.clip(cover * 1.6, 0, 1)
    return paper * np.exp(np.log(np.clip(colour, .02, 1))[None, None] * pigment[..., None])


# ------------------------------------------------------------------ flowers and boughs
class Pen:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        self.c = cairo.Context(self.s)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)

    def picture(self):
        a = np.frombuffer(self.s.get_data(), np.uint8).reshape(self.h, self.s.get_stride() // 4, 4)[:, :self.w].astype(np.float32) / 255
        al = a[..., 3:]
        return np.concatenate([a[..., 2::-1] / np.maximum(al, 1e-4), al], 2)


def petal_path(c, L, W, notch=.055, bend=0.0):
    b = bend * L
    c.move_to(0, 0)
    c.curve_to(-W * .3, -L * .1, -W * .98 + b * .5, -L * .38, -W * .8 + b, -L * .7)
    c.curve_to(-W * .7 + b, -L * .92, -W * .3 + b, -L * 1.02, -W * .05 + b, -L * (1 - notch))
    c.curve_to(W * .08 + b, -L * 1.03, W * .62 + b, -L * .95, W * .78 + b, -L * .68)
    c.curve_to(W * .98 + b * .5, -L * .38, W * .32, -L * .1, 0, 0)
    c.close_path()


def petal(c, L, W, look, r, bend=0.0):
    """one petal, base at the origin, tip upwards"""
    tip, heart, vein, a = look["tip"], look["heart"], look["vein"], look["alpha"]
    g = cairo.LinearGradient(0, 0, 0, -L)
    g.add_color_stop_rgba(0, *heart, a)
    g.add_color_stop_rgba(.42, *(heart * .45 + tip * .55), a * .96)
    g.add_color_stop_rgba(1, *tip, a * .9)
    petal_path(c, L, W, bend=bend)
    c.set_source(g)
    c.fill_preserve()
    c.set_source_rgba(*vein, look["line"])
    c.set_line_width(max(.5, L * .01))
    c.stroke()
    c.set_line_width(max(.4, L * .007))
    for k in (-.5, -.25, 0, .25, .5):
        c.set_source_rgba(*vein, look["line"] * .55)
        c.move_to(k * W * .12, -L * .1)
        c.curve_to(k * W * .8, -L * .35, k * W * 1.2 + bend * L * .6, -L * .55, k * W * 1.05 + bend * L * .9, -L * r.uniform(.68, .82))
        c.stroke()


def blossom(c, x, y, R, look, r, turn=None, tilt=None):
    """a five-petalled blossom, seen a little from the side"""
    c.save()
    c.translate(x, y)
    tilt = r.uniform(.62, 1) if tilt is None else tilt
    c.rotate(r.uniform(-3.1, 3.1) if turn is None else turn)
    c.scale(1, tilt)
    first = r.uniform(0, 1.2)
    for i in (0, 2, 4, 1, 3):
        c.save()
        c.rotate(first + i * 2 * math.pi / 5 + r.normal(0, .06))
        petal(c, R * r.uniform(.94, 1.06), R * r.uniform(.6, .7), look, r, r.normal(0, .05))
        c.restore()
    c.set_source_rgba(*look["eye"], .85)
    c.arc(0, 0, R * .09, 0, 7)
    c.fill()
    for i in range(15):
        a, l = i * 2 * math.pi / 15 + r.normal(0, .12), R * r.uniform(.26, .5)
        c.set_source_rgba(*look["thread"], .8)
        c.set_line_width(max(.5, R * .012))
        c.move_to(0, 0)
        c.curve_to(math.cos(a) * l * .5, math.sin(a) * l * .5, math.cos(a + .1) * l * .8, math.sin(a + .1) * l * .8, math.cos(a + .06) * l, math.sin(a + .06) * l)
        c.stroke()
        c.set_source_rgba(*look["dust"], .95)
        c.arc(math.cos(a + .06) * l, math.sin(a + .06) * l, max(.8, R * .034), 0, 7)
        c.fill()
    c.restore()


def bud(c, x, y, R, a, look, r):
    c.save()
    c.translate(x, y)
    c.rotate(a + math.pi / 2)
    for k in (-.34, .34, 0):
        c.save()
        c.rotate(k)
        petal(c, R, R * .4, look, r)
        c.restore()
    c.set_source_rgba(*look["cup"], .95)
    for k in (-.5, 0, .5):
        c.save()
        c.rotate(k)
        c.move_to(0, R * .12)
        c.curve_to(-R * .2, -R * .1, -R * .12, -R * .3, 0, -R * .42)
        c.curve_to(R * .12, -R * .3, R * .2, -R * .1, 0, R * .12)
        c.fill()
        c.restore()
    c.restore()


def leaf(c, x, y, L, a, look, r):
    c.save()
    c.translate(x, y)
    c.rotate(a + math.pi / 2)
    g = cairo.LinearGradient(0, 0, 0, -L)
    g.add_color_stop_rgba(0, *look["leaf"], .92)
    g.add_color_stop_rgba(1, *look["leaf2"], .8)
    b = r.normal(0, .1) * L
    c.move_to(0, 0)
    c.curve_to(-L * .3, -L * .25, -L * .24 + b, -L * .7, b, -L)
    c.curve_to(L * .24 + b, -L * .68, L * .28, -L * .22, 0, 0)
    c.set_source(g)
    c.fill()
    c.set_source_rgba(*look["rib"], .5)
    c.set_line_width(max(.5, L * .016))
    c.move_to(0, 0)
    c.curve_to(0, -L * .3, b * .6, -L * .6, b * .9, -L * .9)
    c.stroke()
    c.restore()


def bough(pen, start, angle, length, width, look, r, size, depth=0, late=None):
    """a branch that wanders, forks and carries flowers; flowers are drawn at the end, on top of all wood"""
    top = late is None
    late = [] if top else late
    c, (x, y), a = pen.c, start, angle
    n = max(5, int(length / 26))
    pts = [(x, y, width)]
    pull = r.uniform(-.02, .02)
    for i in range(n):
        a += r.normal(pull, .1 if depth else .075) + look.get("droop", 0) * math.cos(a) * .02
        x, y = x + math.cos(a) * length / n, y + math.sin(a) * length / n
        w = width * (1 - .8 * (i + 1) / n)
        pts.append((x, y, w))
        if depth < 2 and i > 1 and r.rand() < (.36 if depth == 0 else .26):
            side = 1 if r.rand() < .5 else -1
            bough(pen, (x, y), a + side * r.uniform(.45, .95), length * r.uniform(.3, .5) * (1 - .4 * i / n), w * .66, look, r, size, depth + 1, late)
        if i > 1 and r.rand() < (.42 if depth else .3):
            late.append(("leaf", x, y, size * r.uniform(.7, 1.15), a + r.choice([-1, 1]) * r.uniform(.5, 1.2)))
        if i > 0 and r.rand() < (.7 if depth else .5):
            b = a + r.choice([-1, 1]) * r.uniform(.5, 1.4)
            d, R = size * r.uniform(.4, 1.0), size * r.uniform(.5, 1.15)
            fx, fy = x + math.cos(b) * d, y + math.sin(b) * d
            if all(math.hypot(fx - f[1], fy - f[2]) > (R + f[3]) * .74 for f in late if f[0] != "leaf"):
                late.append(("bud" if r.rand() < .34 else "flower", fx, fy, R, b, x, y))
    if all(math.hypot(x - f[1], y - f[2]) > size * .7 for f in late if f[0] != "leaf"):
        late.append(("bud", x, y, size * .6, a, x, y))
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        c.set_source_rgba(*look["wood"], look.get("wood_alpha", 1))
        c.set_line_width((w0 + w1) / 2)
        c.move_to(x0, y0)
        c.line_to(x1, y1)
        c.stroke()
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):                # light along the upper side
        c.set_source_rgba(*look["shine"], .55)
        c.set_line_width((w0 + w1) * .13)
        c.move_to(x0 - w0 * .16, y0 - w0 * .24)
        c.line_to(x1 - w1 * .16, y1 - w1 * .24)
        c.stroke()
    if top:
        for f in [f for f in late if f[0] == "leaf"]:
            leaf(c, *f[1:5], look, r)
        for f in [f for f in late if f[0] != "leaf"]:
            c.set_source_rgba(*look["cup"], .95)
            c.set_line_width(max(1, size * .045))
            c.move_to(f[5], f[6])
            c.line_to(f[1], f[2])
            c.stroke()
        for f in sorted((f for f in late if f[0] != "leaf"), key=lambda f: f[0] != "bud"):
            if f[0] == "bud":
                bud(c, *f[1:5], look, r)
            else:
                blossom(c, *f[1:4], look, r)


DAY = dict(line=.26, tip=rgb("#fffdfd"), heart=rgb("#f4a7bb"), vein=rgb("#c9476f"), alpha=.9, eye=rgb("#b02a5c"), thread=rgb("#cf4f7b"), dust=rgb("#f0a31a"), cup=rgb("#8d4152"),
           wood=rgb("#a06a72"), shine=rgb("#f3d7d6"), leaf=rgb("#9fbf9a"), leaf2=rgb("#cfe0c4"), rib=rgb("#5d8663"), droop=.8)
NIGHT = dict(line=.24, tip=rgb("#ffeef4"), heart=rgb("#e97aa0"), vein=rgb("#a8285c"), alpha=.93, eye=rgb("#8e1c4a"), thread=rgb("#ffb7cd"), dust=rgb("#ffd36b"), cup=rgb("#5a2437"),
             wood=rgb("#2c1a20"), shine=rgb("#7c5a62"), leaf=rgb("#1f5b43"), leaf2=rgb("#3e8a67"), rib=rgb("#8fd0ae"), droop=.8)


def save(im, name, q):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    Image.fromarray(np.clip(im * 255 + .5, 0, 255).astype(np.uint8)).save(p, "WEBP", quality=q, method=6)
    print(name, im.shape[1], "x", im.shape[0], os.path.getsize(p) // 1000, "KB")


def over(paper, pic, soft=0.0):
    a = cv2.GaussianBlur(pic, (0, 0), soft) if soft else pic
    return paper * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]


def sprig(c, x, y, a, length, colour, r, leaves=True):
    """a white silhouette twig with small leaves or berries, as if the paper had been kept dry there"""
    n = int(length / 17)
    c.set_source_rgba(*colour)
    for i in range(n):
        a += r.normal(0, .07)
        x1, y1 = x + math.cos(a) * length / n, y + math.sin(a) * length / n
        c.set_line_width(max(1.0, length * .0085 * (1 - .75 * i / n)))
        c.move_to(x, y)
        c.line_to(x1, y1)
        c.stroke()
        x, y = x1, y1
        if i < 2:
            continue
        for side in (-1, 1):
            if r.rand() < .72:
                b, L = a + side * r.uniform(.5, 1.0), length * r.uniform(.07, .125) * (1.15 - .6 * i / n)
                c.save()
                c.translate(x, y)
                c.rotate(b + math.pi / 2)
                if leaves:
                    c.move_to(0, 0)
                    c.curve_to(-L * .34, -L * .3, -L * .26, -L * .78, 0, -L)
                    c.curve_to(L * .26, -L * .78, L * .34, -L * .3, 0, 0)
                    c.fill()
                else:
                    c.set_line_width(max(.8, length * .0035))
                    c.move_to(0, 0)
                    c.line_to(0, -L)
                    c.stroke()
                    c.arc(0, -L, L * .13, 0, 7)
                    c.fill()
                c.restore()


def day(w, h, name, seed=4):
    r = np.random.RandomState(seed)
    m = min(w, h)
    k = w if w > h else m * 1.3
    paper = np.ones((h, w, 3), np.float32) * rgb("#fffaf9")
    blush, rose, coral, lilac, butter = rgb("#f8c6cb"), rgb("#f0a0b1"), rgb("#fad3c4"), rgb("#e3cfee"), rgb("#ffecc9")
    # wet in wet: large soft clouds first, then a few marks with an edge
    for x, y, rx, ry, col, s in ((.0, .3, .3, .42, blush, .6), (1.0, .16, .4, .34, blush, .75), (.0, 1.0, .46, .34, blush, .95), (1.0, 1.0, .46, .36, blush, .95), (.5, 1.08, .5, .16, coral, .6), (.0, .0, .3, .2, coral, .45)):
        c = cv2.GaussianBlur(blot(h, w, r, x * w, y * h, rx * k * .8, ry * k * .8, r.uniform(-.5, .5), .9), (0, 0), m * .055)
        paper = paper * np.exp(np.log(col)[None, None] * (c * s * (.72 + .56 * noise(h, w, r, 3, 5)))[..., None])
    for x, y, rx, ry, col, s in ((.0, .98, .26, .22, rose, .5), (1.0, .05, .22, .2, rose, .34), (.99, .97, .27, .22, rose, .44), (.02, .5, .1, .2, coral, .4), (1.0, .56, .1, .2, lilac, .4), (.84, .93, .17, .11, coral, .42), (.2, .97, .2, .1, blush, .5), (.12, .74, .1, .08, butter, .4)):
        paper = lay(paper, blot(h, w, r, x * w, y * h, rx * k * .8, ry * k * .8, r.uniform(-.5, .5), r.uniform(.75, 1.0)), col, s, r, edge=.32, grain=.26)
    pen = Pen(w, h)
    for x, y, a, L in ((-.01, .86, -.62, .2), (-.01, .7, -.25, .15), (.03, 1.02, -1.1, .19), (.13, 1.02, -1.35, .13), (1.01, .84, -2.5, .19), (1.01, .66, -2.95, .13), (.95, 1.02, -2.0, .18), (.83, 1.02, -1.75, .12)):
        sprig(pen.c, x * w, y * h, a, L * k, (1, 1, 1, .8), r, r.rand() < .66)
    paper = over(paper, pen.picture(), .8)
    pen = Pen(w, h)                                                     # two very large, nearly transparent blossoms in the lower corners
    ghost = dict(DAY, alpha=.2, line=.34, tip=rgb("#ffffff"), heart=rgb("#ee7f9c"), eye=rgb("#e88aa4"), thread=rgb("#d9637f"), dust=rgb("#d9637f"))
    for x, y, R in ((.055, 1.0, .125), (.955, .985, .15), (.2, 1.06, .085)):
        blossom(pen.c, x * w, y * h, R * k, ghost, r, tilt=.86)
    paper = over(paper, pen.picture())
    for _ in range(int(60 * w * h / 2e6)):                              # drops of clean water, as painters use them
        x, y, R = r.beta(.42, .42) * w, r.beta(.6, .6) * h, r.uniform(.0016, .0085) * k
        spot = np.zeros((h, w), np.uint8)
        cv2.circle(spot, (int(x), int(y)), max(1, int(R)), 255, -1, cv2.LINE_AA)
        a = cv2.GaussianBlur(spot, (0, 0), R * .3 + .6).astype(np.float32)[..., None] / 255 * r.uniform(.25, .7)
        paper = paper * (1 - a) + a
    yy, xx = np.mgrid[:h, :w].astype(np.float32)                        # calm middle, where the text stands
    calm = np.exp(-(np.abs((xx / w - .5) / .43) ** 4 + np.abs((yy / h - .45) / .5) ** 4))[..., None] * .8
    paper = paper * (1 - calm) + rgb("#fffaf9") * calm
    paper += (noise(h, w, r, 200, 3) - .5)[..., None] * .02
    save(paper, name, 86)


def night(w, h, name, seed=9):
    r = np.random.RandomState(seed)
    k = w if w > h else min(w, h) * 1.3
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    v = (yy / h)[..., None]
    sky = rgb("#0b231e") * (1 - v) + rgb("#113029") * v

    def tint(x, y, rx, ry, col, a, wet=.9):                             # mixes towards a colour instead of adding light, so green and pink do not turn grey
        nonlocal sky
        c = blot(h, w, r, x * w, y * h, rx * k * .8, ry * k * .8, r.uniform(-.4, .4), wet)
        c = cv2.GaussianBlur(c, (0, 0), min(w, h) * .05) if wet >= .9 else c
        edge = np.clip(np.abs(cv2.Laplacian(cv2.GaussianBlur(c, (0, 0), 2.4), cv2.CV_32F)) * 16, 0, 1) * (0 if wet >= .9 else .5)
        t = (np.clip(c * (.7 + .6 * noise(h, w, r, 4, 5)) + edge * c, 0, 1) * a)[..., None]
        sky = sky * (1 - t) + rgb(col) * t
    tint(1.0, .06, .42, .34, "#1f6a58", .75)
    tint(.0, .22, .32, .4, "#16483d", .8)
    tint(.0, 1.0, .46, .36, "#5a2146", .92)
    tint(1.0, 1.0, .48, .38, "#4c1d42", .92)
    tint(.5, 1.1, .5, .18, "#2c2338", .8)
    for x, y, rx, ry, col, a in ((.0, 1.0, .24, .2, "#a23a68", .5), (1.0, .99, .26, .21, "#94366a", .46), (1.0, .02, .22, .18, "#3f9a80", .3), (.03, .55, .1, .18, "#2c7a66", .32), (1.0, .6, .1, .2, "#6a3c74", .34)):
        tint(x, y, rx, ry, col, a, .72)
    pen = Pen(w, h)
    for x, y, a, L in ((-.01, .84, -.62, .2), (.03, 1.02, -1.1, .19), (.14, 1.02, -1.35, .12), (1.01, .84, -2.5, .19), (1.01, .66, -2.95, .13), (.95, 1.02, -2.0, .18)):
        sprig(pen.c, x * w, y * h, a, L * k, (*rgb("#ffd9e6"), .16), r, r.rand() < .66)
    ghost = dict(NIGHT, alpha=.1, line=.3, tip=rgb("#ffd5e4"), heart=rgb("#f07aa3"), eye=rgb("#f29ab8"), thread=rgb("#f7b3c9"), dust=rgb("#ffd36b"), vein=rgb("#ffb3cc"))
    for x, y, R in ((.055, 1.0, .125), (.955, .985, .15), (.2, 1.06, .085)):
        blossom(pen.c, x * w, y * h, R * k, ghost, r, tilt=.86)
    sky = over(sky, pen.picture())
    for _ in range(int(95 * w * h / 2e6)):                               # soft lights between the leaves
        x, y, R = r.beta(.5, .5) * w, r.beta(.7, .5) * h, r.uniform(.0015, .0085) * k
        spot = np.zeros((h, w), np.uint8)
        cv2.circle(spot, (int(x), int(y)), max(1, int(R)), 255, -1, cv2.LINE_AA)
        t = cv2.GaussianBlur(spot, (0, 0), R * .35 + .6).astype(np.float32)[..., None] / 255 * r.uniform(.06, .26)
        sky = sky * (1 - t) + rgb(("#ffc9da", "#bff0d8", "#ffe3a3")[r.randint(3)]) * t
    calm = np.exp(-(np.abs((xx / w - .5) / .43) ** 4 + np.abs((yy / h - .45) / .5) ** 4))[..., None] * .6
    sky = sky * (1 - calm) + rgb("#0e2a24") * calm
    sky += (noise(h, w, r, 200, 3) - .5)[..., None] * .016
    save(sky, name, 88)


def branch(look, name, w, h, start, angle, length, width, size, seed):
    pen = Pen(w, h)
    bough(pen, start, angle, length, width, look, np.random.RandomState(seed), size)
    save(pen.picture(), name, 84)


def loose(look, name):
    """a strip with loose petals and one blossom for the shower: five frames, 96 px each"""
    r, pen = np.random.RandomState(3), Pen(480, 96)
    for i in range(4):
        pen.c.save()
        pen.c.translate(48 + 96 * i, 86 if i != 2 else 80)
        pen.c.rotate((0, .14, -.2, .05)[i])
        petal(pen.c, (74, 68, 62, 72)[i], (52, 36, 46, 27)[i], look, r, (0, .1, -.12, .16)[i])
        pen.c.restore()
    blossom(pen.c, 432, 48, 43, look, r, turn=.2, tilt=.94)
    save(pen.picture(), name, 88)


if __name__ == "__main__":
    what = [a for a in sys.argv[1:] if not a.isdigit()] or ["day", "night", "bough", "loose"]
    seeds = ([int(a) for a in sys.argv[1:] if a.isdigit()] + [39, 9])[:2]
    if "day" in what:
        day(1760, 1100, "day.webp")
        day(760, 1400, "day_tall.webp", 6)
    if "night" in what:
        night(1760, 1100, "night.webp")
        night(760, 1400, "night_tall.webp", 5)
    if "bough" in what:
        for look, tag in ((DAY, "day"), (NIGHT, "night")):
            branch(look, f"bough_{tag}.webp", 1200, 760, (1225, 40), 2.86, 1000, 17, 40, seeds[0])
            branch(look, f"spray_{tag}.webp", 560, 800, (-14, 810), -1.2, 700, 12, 34, seeds[1])
    if "loose" in what:
        loose(dict(DAY, tip=rgb("#fbc6d5"), heart=rgb("#e4688f"), line=.34), "petals_day.webp")            # stronger, they fall in front of pale paper
        loose(dict(NIGHT, tip=rgb("#ffd0de"), heart=rgb("#f0719c")), "petals_night.webp")
