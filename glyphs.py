"""
Small original flower drawings (SVG), one per flower, built from a few shape recipes.
Each recipe follows how the real flower is put together: number of petals, how they sit, what is in the centre.
"""
import math

INK = "#16352b"
LEAF, LEAF2 = "#3b8a5a", "#2c6b46"


def _mix(a, b, t):
    a, b = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def dark(c, t=0.28):
    return _mix(c, "#2a0f24", t)


def light(c, t=0.35):
    return _mix(c, "#ffffff", t)


def _p(d, fill, stroke=None, w=1.1, extra=""):
    return f"<path d='{d}' fill='{fill}' stroke='{stroke or dark(fill) if fill != 'none' else stroke}' stroke-width='{w}' stroke-linejoin='round' stroke-linecap='round' {extra}/>"


def _petal(L, W, tip=0.0, notch=0.0):
    """a petal pointing up from (0,0): length L, width W, tip 0 = round .. 1 = pointed"""
    w = W / 2
    if notch:
        return f"M0,0 C{-w * 1.1:.1f},{-L * .25:.1f} {-w * 1.25:.1f},{-L * .8:.1f} {-w * .55:.1f},{-L:.1f} Q{-w * .2:.1f},{-L * 1.02:.1f} 0,{-L * (1 - notch):.1f} Q{w * .2:.1f},{-L * 1.02:.1f} {w * .55:.1f},{-L:.1f} C{w * 1.25:.1f},{-L * .8:.1f} {w * 1.1:.1f},{-L * .25:.1f} 0,0Z"
    k = 1 - tip * 0.75
    return f"M0,0 C{-w * 1.15:.1f},{-L * .28:.1f} {-w * (1.05 - .2 * tip):.1f},{-L * (.82 - .2 * tip):.1f} {-w * .5 * k * k:.1f},{-L * (.965 + .02 * tip):.1f} Q0,{-L * 1.03:.1f} {w * .5 * k * k:.1f},{-L * (.965 + .02 * tip):.1f} C{w * (1.05 - .2 * tip):.1f},{-L * (.82 - .2 * tip):.1f} {w * 1.15:.1f},{-L * .28:.1f} 0,0Z"


def _ring(n, L, W, fill, tip=0.0, start=0, notch=0.0, vein=True, w=1.0, dist=0):
    d = _petal(L, W, tip, notch)
    s = ""
    for i in range(n):
        a = start + 360 * i / n
        s += f"<g transform='rotate({a:.1f}) translate(0,{-dist})'>" + _p(d, fill, w=w)
        if vein:
            s += f"<path d='M0,{-L * .18:.1f} L0,{-L * .72:.1f}' stroke='{dark(fill, .18)}' stroke-width='.8' fill='none' stroke-linecap='round'/>"
        s += "</g>"
    return s


def _dots(n, r, size, fill, start=0):
    return "".join(f"<circle cx='{r * math.sin(math.radians(start + 360 * i / n)):.1f}' cy='{-r * math.cos(math.radians(start + 360 * i / n)):.1f}' r='{size}' fill='{fill}'/>" for i in range(n))


def _sun(n, r, size, fill):
    """sunflower-style spiral"""
    s = ""
    for i in range(n):
        a, q = i * 2.399963, r * math.sqrt((i + .5) / n)
        s += f"<circle cx='{q * math.cos(a):.1f}' cy='{q * math.sin(a):.1f}' r='{size}' fill='{fill}'/>"
    return s


def _stem(y0, y1=60, leaves=True, x=0, bend=0):
    s = f"<path d='M{x},{y0} Q{x + bend},{(y0 + y1) / 2} {x + bend * .6:.1f},{y1}' stroke='{LEAF2}' stroke-width='3' fill='none' stroke-linecap='round'/>"
    if leaves:
        m = (y0 + y1) / 2 + 6
        s += f"<path d='M{x + bend * .5:.1f},{m} q-20,-13 -29,1 q15,10 29,-1Z M{x + bend * .5:.1f},{m - 6} q19,-15 30,-3 q-14,12 -30,3Z' fill='{LEAF}' stroke='{LEAF2}' stroke-width='.9'/>"
    return s


def _stamens(n, r, c, tip="#e2a017", start=0):
    s = ""
    for i in range(n):
        a = math.radians(start + 360 * i / n)
        x, y = r * math.sin(a), -r * math.cos(a)
        s += f"<path d='M0,0 L{x:.1f},{y:.1f}' stroke='{c}' stroke-width='1.1'/><ellipse cx='{x:.1f}' cy='{y:.1f}' rx='2.6' ry='1.5' fill='{tip}' transform='rotate({math.degrees(a):.0f} {x:.1f} {y:.1f})'/>"
    return s


# ---------------------------------------------------------------- recipes: f(main, second, centre, n) -> svg
def daisy(a, b, c, n=16):
    return _ring(n, 47, 360 / n * .92, a, .25, vein=n < 15) + f"<circle r='14' fill='{c}' stroke='{dark(c)}'/>" + _sun(34, 12, 1.1, dark(c, .35))


def sunflower(a, b, c, n=18):
    return _ring(n, 50, 16, dark(a, .12), .8, 10, vein=False) + _ring(n, 47, 16, a, .8, vein=False) + f"<circle r='22' fill='{c}' stroke='{dark(c)}'/>" + _sun(90, 20, 1.15, light(c, .28))


def pompom(a, b, c, n=16):
    s = ""
    for k, (r, w) in enumerate([(48, 17), (39, 15), (30, 13), (21, 11), (12, 9)]):
        s += _ring(max(7, n - 2 * k), r, w, _mix(a, b, k / 5), .1, k * 13, vein=False, w=.8)
    return s


def rose(a, b, c, n=5):
    s = _ring(5, 47, 50, dark(a, .10), 0, 0, vein=False) + _ring(5, 38, 42, a, 0, 36, vein=False) + _ring(5, 28, 33, light(a, .10), 0, 0, vein=False)
    s += f"<circle r='17' fill='{light(a, .16)}' stroke='{dark(a)}'/>"
    s += f"<path d='M-11,2 C-12,-12 9,-14 11,-2 C12,9 -5,11 -6,1 C-6,-6 5,-6 5,0 C5,4 0,4 0,1' fill='none' stroke='{dark(a, .35)}' stroke-width='1.7' stroke-linecap='round'/>"
    return s


def five(a, b, c, n=5):
    return _ring(n, 47, 236 / n, a, .05) + f"<circle r='9' fill='{b}'/><circle r='4' fill='{c}'/>"


def notched(a, b, c, n=5):
    return _ring(n, 46, 220 / n, a, 0, notch=.16) + f"<circle r='11' fill='{b}'/><circle r='5' fill='{c}'/>"


def pinwheel(a, b, c, n=5):
    d = "M0,0 C-10,-14 -22,-34 -8,-47 C6,-50 18,-36 15,-22 C13,-10 6,-4 0,0Z"
    return "".join(f"<g transform='rotate({360 * i / n:.0f})'>{_p(d, a)}<path d='M0,-4 Q-6,-20 2,-38' stroke='{dark(a, .15)}' stroke-width='.8' fill='none'/></g>" for i in range(n)) + f"<circle r='8' fill='{b}'/><circle r='3.4' fill='{c}'/>"


def star(a, b, c, n=5):
    return _ring(n, 49, 190 / n, a, .95) + f"<circle r='7' fill='{b}'/>" + _dots(5, 6, 1.7, c)


def poppy(a, b, c, n=4):
    return _ring(n, 45, 270 / n, a, 0, 45, vein=False) + _ring(n, 14, 14, b, 0, 45, vein=False) + _dots(16, 13, 1.7, dark(b, .4)) + f"<circle r='7' fill='{c}'/>"


def lily(a, b, c, n=6):
    s = _ring(3, 51, 27, dark(a, .06), .95, 60) + _ring(3, 51, 31, a, .95, 0) + _stamens(6, 25, light(c, .5), "#b5541c", 30)
    if b != a:
        s += "".join(f"<circle cx='{r * math.sin(math.radians(t + o)):.1f}' cy='{-r * math.cos(math.radians(t + o)):.1f}' r='1.5' fill='{b}'/>" for t in range(0, 360, 60) for r, o in ((20, 7), (27, -6), (33, 3)))
    return s + f"<circle r='4' fill='{c}'/>"


def turkscap(a, b, c, n=6):
    s = _stem(-44, -20, False)
    for x, r in ((-1, 0), (1, 0)):
        s += _p(f"M0,-20 C{x * 26},-30 {x * 46},-14 {x * 34},-2 C{x * 26},4 {x * 18},-10 0,-8Z", a)
        s += _p(f"M0,-20 C{x * 18},-46 {x * 44},-44 {x * 42},-30 C{x * 36},-28 {x * 18},-20 0,-10Z", dark(a, .08))
    s += "".join(f"<circle cx='{x}' cy='{y}' r='1.6' fill='{b}'/>" for x, y in ((-20, -14), (-28, -8), (20, -14), (28, -8), (-26, -34), (26, -34), (-14, -24), (14, -24)))
    for x in (-24, -12, 0, 12, 24):
        s += f"<path d='M0,-10 Q{x * .5},14 {x},30' stroke='{light(a, .4)}' stroke-width='1.4' fill='none'/><ellipse cx='{x}' cy='32' rx='4.4' ry='2' fill='#9b3f14'/>"
    return s


def trumpet(a, b, c, n=5):
    s = _p("M-7,46 C-8,20 -24,6 -30,-14 L30,-14 C24,6 8,20 7,46Z", dark(a, .10))
    s += "".join(_p(f"M{x},-14 q{w * .5:.0f},-{h} {w},0 q-{w * .5:.0f},13 -{w},0Z", a) for x, w, h in ((-46, 34, 30), (-20, 40, 46), (12, 34, 30)))
    s += f"<ellipse cx='0' cy='-13' rx='27' ry='10' fill='{b}' stroke='{dark(a)}'/><path d='M0,-10 L0,-26' stroke='{c}' stroke-width='2.4' stroke-linecap='round'/><circle cx='0' cy='-28' r='3' fill='{c}'/>"
    return s + f"<path d='M-7,40 h14 l-2,13 h-10Z' fill='{LEAF}' stroke='{LEAF2}'/>"


def funnel(a, b, c, n=5):
    s = f"<circle r='47' fill='{a}' stroke='{dark(a)}'/>"
    s += "".join(f"<path d='M0,0 L{46 * math.sin(math.radians(t)):.1f},{-46 * math.cos(math.radians(t)):.1f}' stroke='{b}' stroke-width='7' stroke-linecap='round' opacity='.85'/>" for t in range(0, 360, 72))
    return s + f"<circle r='14' fill='{light(b, .4)}'/><circle r='6' fill='{c}'/>"


def bell(a, b, c, n=3):
    s = _stem(-52, -30, False)
    s += _p("M-15,-28 C-26,-10 -24,14 -34,30 Q-22,24 -17,38 Q-8,25 0,40 Q8,25 17,38 Q22,24 34,30 C24,14 26,-10 15,-28 Q0,-38 -15,-28Z", a)
    s += f"<path d='M-8,-26 Q-13,4 -15,30 M0,-30 L0,32 M8,-26 Q13,4 15,30' stroke='{dark(a, .16)}' fill='none'/><circle cx='0' cy='40' r='4' fill='{c}'/><path d='M-14,-29 q14,-14 28,0 q-14,7 -28,0Z' fill='{LEAF}' stroke='{LEAF2}'/>"
    return s


def bells(a, b, c, n=6):
    s = f"<path d='M-14,56 Q-22,-10 18,-50' stroke='{LEAF2}' stroke-width='2.6' fill='none' stroke-linecap='round'/>"
    for x, y, k in ((-13, 26, 1.05), (-15, 4, 1), (-10, -14, .92), (-1, -30, .82), (11, -43, .66)):
        s += f"<g transform='translate({x},{y}) scale({k})'><path d='M0,0 q9,0 14,6' stroke='{LEAF2}' fill='none' stroke-width='1.6'/><g transform='translate(17,6)'>" + _p("M-6,0 C-10,8 -8,14 -12,18 Q-6,16 -3,20 Q0,16 3,20 Q6,16 12,18 C8,14 10,8 6,0 Q0,-5 -6,0Z", a) + "</g></g>"
    return s + _p("M-14,56 C-46,40 -48,0 -38,-22 C-24,0 -14,24 -14,56Z", LEAF, LEAF2)


def spike(a, b, c, n=9):
    s = f"<path d='M0,58 L0,-46' stroke='{LEAF2}' stroke-width='3' stroke-linecap='round'/>"
    for i in range(n):
        y, k = 26 - i * 9, 1 - i * .075
        for x in (-1, 1):
            s += f"<g transform='translate({x * 9 * k:.1f},{y}) rotate({x * 52}) scale({k:.2f})'>" + _p(_petal(19, 17, .25), a if (i + (x > 0)) % 2 else light(a, .18)) + f"<circle cx='0' cy='-13' r='2.2' fill='{c}'/></g>"
    s += f"<g transform='translate(0,-50) scale(.5)'>{_p(_petal(20, 15, .5), light(a, .1))}</g>"
    return s + f"<path d='M0,52 q-24,-14 -32,-34 q22,6 32,34Z M0,52 q24,-14 32,-34 q-22,6 -32,34Z' fill='{LEAF}' stroke='{LEAF2}'/>"


def mouths(a, b, c, n=6):
    """snapdragon, foxglove: two-lipped tubes up a stem"""
    s = f"<path d='M0,58 L0,-48' stroke='{LEAF2}' stroke-width='3' stroke-linecap='round'/>"
    for i in range(6):
        y, k = 32 - i * 14, 1 - i * .11
        for x in (-1, 1):
            s += f"<g transform='translate({x * 3},{y}) scale({x * k:.2f},{k:.2f})'>" + _p("M0,-6 C12,-14 22,-10 26,-2 C31,2 31,10 24,11 C16,13 6,6 0,2Z", a if x > 0 else light(a, .12)) + f"<path d='M14,3 q7,6 13,1' stroke='{dark(a, .35)}' fill='none'/><circle cx='21' cy='4' r='2' fill='{c}'/></g>"
    return s


def ball(a, b, c, n=30):
    s = f"<circle r='44' fill='{dark(a, .15)}'/>"
    for i in range(44):
        t, r = i * 2.399963, 41 * math.sqrt((i + .5) / 44)
        x, y = r * math.cos(t), r * math.sin(t)
        s += f"<g transform='translate({x:.1f},{y:.1f}) rotate({i * 37 % 90}) scale({1 - r / 130:.2f})'>" + "".join(f"<circle cx='{4.6 * dx}' cy='{4.6 * dy}' r='4.8' fill='{a if i % 3 else b}' stroke='{dark(a, .2)}' stroke-width='.6'/>" for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) + f"<circle r='1.9' fill='{c}'/></g>"
    return s


def spiky(a, b, c, n=40):
    s = "".join(f"<path d='M0,0 L-3.2,-34 L0,-48 L3.2,-34Z' fill='{a if i % 2 else b}' stroke='{dark(a, .3)}' stroke-width='.6' transform='rotate({360 * i / n:.1f})'/>" for i in range(n))
    return s + f"<circle r='22' fill='{dark(a, .12)}'/>" + _sun(46, 20, 2, light(a, .35))


def thistle(a, b, c, n=0):
    s = _stem(24, 60, True)
    s += "".join(f"<path d='M0,8 Q{x * .7:.0f},-20 {x},-44' stroke='{a if i % 2 else light(a, .3)}' stroke-width='3.4' fill='none' stroke-linecap='round'/>" for i, x in enumerate(range(-34, 36, 5)))
    s += _p("M-20,2 C-26,28 26,28 20,2 Q0,-8 -20,2Z", c)
    return s + "".join(f"<path d='M{x},{y} l-4,-5 M{x},{y} l4,-5' stroke='{dark(c)}' stroke-width='1.3'/>" for x, y in ((-12, 10), (0, 8), (12, 10), (-6, 17), (6, 17)))


def cone_daisy(a, b, c, n=12):
    s = _stem(8, 60, False) + "".join(f"<g transform='rotate({t})'>{_p(_petal(45, 13, .1), a if i % 2 else light(a, .12))}</g>" for i, t in enumerate((-150, -128, -108, 108, 128, 150, 172, -172)))
    return s + f"<path d='M-21,6 C-24,-32 24,-32 21,6 Q0,14 -21,6Z' fill='{c}' stroke='{dark(c)}'/>" + "".join(f"<path d='M{x},{y} v-5' stroke='{dark(c, .4)}' stroke-width='2' stroke-linecap='round'/>" for y in (2, -8, -17) for x in range(-14, 15, 7) if abs(x) < 18 + y * .5)


def orchid(a, b, c, n=0):
    s = _ring(3, 45, 25, light(a, .12), .35, 0) + "".join(f"<g transform='rotate({t})'>{_p(_petal(47, 45, 0), a)}</g>" for t in (-72, 72))
    s += _p("M-5,2 C-20,8 -18,26 -8,24 Q0,36 8,24 C18,26 20,8 5,2 Q0,-6 -5,2Z", b) + f"<circle cx='0' cy='4' r='4' fill='{c}'/>"
    return s


def slipper(a, b, c, n=0):
    s = _p("M0,-6 C-24,-14 -24,-48 0,-52 C24,-48 24,-14 0,-6Z", light(a, .3)) + "".join(f"<g transform='rotate({t})'>{_p(_petal(48, 17, .4), a)}</g>" for t in (-100, 100))
    s += f"<path d='M-8,-46 L-4,-8 M0,-50 V-8 M8,-46 L4,-8' stroke='{dark(a, .3)}' fill='none'/>"
    return s + _p("M-17,-4 C-28,12 -22,46 0,46 C22,46 28,12 17,-4 Q0,10 -17,-4Z", b) + f"<ellipse cx='0' cy='-2' rx='15' ry='6' fill='{c}'/>"


def spathe(a, b, c, n=0):
    return _stem(10, 60, False) + _p("M0,34 C-58,14 -50,-46 -12,-38 Q-3,-36 0,-26 Q3,-36 12,-38 C50,-46 58,14 0,34Z", a) + f"<path d='M0,30 Q-4,0 0,-22 M0,20 Q-22,8 -30,-14 M0,20 Q22,8 30,-14' stroke='{dark(a, .22)}' fill='none'/><path d='M0,8 L10,-34' stroke='{c}' stroke-width='8' stroke-linecap='round'/>"


def hood(a, b, c, n=0):
    return _stem(26, 60, True) + _p("M0,32 C-38,22 -40,-22 4,-56 C36,-26 36,18 0,32Z", a) + f"<path d='M0,28 Q-10,-10 3,-46' stroke='{dark(a, .18)}' fill='none'/><path d='M2,24 L6,-20' stroke='{c}' stroke-width='8.5' stroke-linecap='round'/>"


def calla(a, b, c, n=0):
    return _stem(30, 60, False) + _p("M-3,46 C-14,18 -44,4 -34,-26 C-20,-56 34,-52 42,-18 C44,-2 22,2 8,14 C4,24 5,36 3,46Z", a) + f"<path d='M2,10 L8,-28' stroke='{c}' stroke-width='6.5' stroke-linecap='round'/>" + _p("M-34,-26 C-30,2 -2,2 8,14 C-2,30 -2,38 -3,46 C-14,18 -44,4 -34,-26Z", dark(a, .07))


def iris(a, b, c, n=0):
    s = _stem(20, 60, False)
    s += "".join(_p(d, dark(a, .05)) for d in ("M0,4 C-30,-2 -34,-46 -10,-50 C4,-46 6,-20 0,4Z", "M0,4 C30,-2 34,-46 10,-50 C-4,-46 -6,-20 0,4Z")) + _p("M0,4 C-15,-10 -14,-52 0,-54 C14,-52 15,-10 0,4Z", light(a, .18))
    s += "".join(_p(d, a) for d in ("M0,2 C-16,-8 -52,0 -48,26 C-40,40 -14,26 0,2Z", "M0,2 C16,-8 52,0 48,26 C40,40 14,26 0,2Z")) + _p("M0,0 C-22,12 -20,46 0,48 C20,46 22,12 0,0Z", light(a, .08))
    return s + "".join(f"<path d='{d}' stroke='{c}' stroke-width='4' fill='none' stroke-linecap='round'/>" for d in ("M0,6 V24", "M-6,5 Q-18,6 -26,15", "M6,5 Q18,6 26,15"))


def tulip(a, b, c, n=0):
    return _stem(22, 60, False) + _p("M0,60 C-30,44 -34,8 -28,-4 C-14,14 -4,36 0,60Z", LEAF, LEAF2) + _p("M0,26 C-34,26 -36,-12 -26,-44 C-14,-34 -6,-28 0,-20 C6,-28 14,-34 26,-44 C36,-12 34,26 0,26Z", dark(a, .08)) + _p("M0,26 C-22,20 -20,-26 0,-50 C20,-26 22,20 0,26Z", a) + f"<path d='M0,20 V-34' stroke='{dark(a, .2)}'/>"


def lotus(a, b, c, n=0):
    s = "".join(f"<g transform='translate(0,24) rotate({t}) '>{_p(_petal(L, 25, .55), col)}</g>" for t, L, col in ((-84, 52, dark(a, .12)), (84, 52, dark(a, .12)), (-58, 60, dark(a, .06)), (58, 60, dark(a, .06)), (-32, 66, a), (32, 66, a)))
    s += f"<g transform='translate(0,24)'>{_p(_petal(70, 30, .5), light(a, .15))}</g>" + "".join(f"<g transform='translate(0,28) rotate({t})'>{_p(_petal(44, 25, .5), light(a, .28))}</g>" for t in (-40, 40, 0))
    return s + f"<path d='M-40,34 Q0,48 40,34' stroke='{b}' stroke-width='4' fill='none' stroke-linecap='round'/>"


def waterlily(a, b, c, n=0):
    s = f"<path d='M0,36 m-52,0 a52,17 0 1 0 104,0 a52,17 0 1 0 -104,0 M0,36 L52,30' fill='{LEAF}' stroke='{LEAF2}'/>"
    s += "".join(f"<g transform='translate(0,28) rotate({t}) scale(1,{k})'>{_p(_petal(54, 17, .9), col)}</g>" for t, k, col in ((-80, .95, dark(a, .1)), (80, .95, dark(a, .1)), (-60, 1, a), (60, 1, a), (-40, 1.05, light(a, .08)), (40, 1.05, light(a, .08)), (-20, 1.1, a), (20, 1.1, a), (0, 1.12, light(a, .15))))
    return s + "".join(f"<path d='M0,26 L{x},{y}' stroke='{c}' stroke-width='3' stroke-linecap='round'/>" for x, y in ((-18, 8), (-10, 0), (0, -3), (10, 0), (18, 8)))


def pea(a, b, c, n=0):
    return _stem(24, 60, True) + _p("M0,20 C-52,14 -52,-46 -14,-50 Q-4,-50 0,-42 Q4,-50 14,-50 C52,-46 52,14 0,20Z", a) + _p("M0,26 C-26,18 -24,-16 -4,-14 L0,-8 L4,-14 C24,-16 26,18 0,26Z", b) + _p("M0,28 C-9,20 -9,2 0,-2 C9,2 9,20 0,28Z", c)


def shell(a, b, c, n=0):
    return _p("M0,40 C-54,30 -54,-46 0,-50 C54,-46 54,30 0,40Z", a) + _p("M0,38 C-22,26 -20,-12 0,-16 C20,-12 22,26 0,38Z", b) + f"<path d='M0,-46 V-20 M-20,-40 L-9,-14 M20,-40 L9,-14 M-36,-22 L-16,0 M36,-22 L16,0' stroke='{dark(a, .2)}' fill='none'/>" + _p("M-6,36 C-10,24 -6,12 0,10 C6,12 10,24 6,36Z", c)


def plume(a, b, c, n=0):
    s = _stem(22, 60, True)
    for i, (y, w) in enumerate(((20, 28), (8, 31), (-4, 29), (-16, 24), (-28, 17), (-40, 10))):
        s += _p(f"M0,{y + 8} C{-w},{y + 6} {-w - 4},{y - 12} {-w * .5:.0f},{y - 14} Q0,{y - 24} {w * .5:.0f},{y - 14} C{w + 4},{y - 12} {w},{y + 6} 0,{y + 8}Z", _mix(a, b, i / 6), w=.8)
    return s + "".join(f"<path d='M0,{y} q{x},-4 {x * 1.4:.0f},-12' stroke='{dark(a, .2)}' stroke-width='.8' fill='none'/>" for y in (24, 10, -4, -18) for x in (-12, 12))


def bracts3(a, b, c, n=3):
    d = "M0,6 C-30,-2 -36,-34 0,-52 C36,-34 30,-2 0,6Z"
    s = "".join(f"<g transform='rotate({t})'>{_p(d, a)}<path d='M0,2 V-42 M0,-10 L-13,-24 M0,-10 L13,-24' stroke='{dark(a, .2)}' stroke-width='.9' fill='none'/></g>" for t in (0, 120, 240))
    return s + "".join(f"<g transform='rotate({t}) translate(0,-13)'><path d='M0,12 V0' stroke='{light(a, .5)}' stroke-width='3'/>{_ring(5, 6, 4.4, b, .2, vein=False, w=.6)}</g>" for t in (20, 140, 260))


def bracts(a, b, c, n=8):
    return _ring(6, 51, 25, dark(a, .10), .95, 30) + _ring(6, 40, 21, a, .95, 0) + _dots(6, 6, 3.4, c) + f"<circle r='3.4' fill='{b}'/>"


def crown(a, b, c, n=10):
    s = _ring(10, 48, 19, a, .35, vein=False)
    s += "".join(f"<path d='M0,-10 L0,-34' stroke='{b if i % 2 else light(b, .4)}' stroke-width='1.6' transform='rotate({i * 7.2:.1f})'/>" for i in range(50)) + f"<circle r='13' fill='{light(c, .5)}'/>"
    return s + "".join(f"<g transform='rotate({t})'><path d='M0,0 V-13' stroke='{c}' stroke-width='2.4'/><ellipse cy='-14' rx='5.5' ry='2.4' fill='{c}'/></g>" for t in range(0, 360, 72)) + _dots(3, 6, 2.8, "#5b2a63", 36)


def bird(a, b, c, n=0):
    s = f"<path d='M-26,60 Q-22,28 -8,20' stroke='{LEAF2}' stroke-width='4' fill='none'/>" + _p("M-14,26 C6,8 34,4 56,4 C34,16 10,30 -14,26Z", _mix(LEAF, "#b04a5a", .35))
    s += "".join(f"<g transform='translate(-2,16) rotate({t})'>{_p(_petal(L, 13, .95), a)}</g>" for t, L in ((-34, 58), (-8, 64), (20, 60)))
    return s + f"<g transform='translate(0,16) rotate(48)'>{_p(_petal(54, 10, .95), b)}</g>"


def flame(a, b, c, n=0):
    s = f"<path d='M0,-54 Q2,-30 0,4' stroke='{LEAF2}' stroke-width='2.4' fill='none'/>"
    s += "".join(_p(f"M0,6 C{x * 5},-6 {x * 12 + 4},-10 {x * 9},-22 C{x * 14},-30 {x * 8},-38 {x * 13},-50 C{x * 20 + 2},-40 {x * 17},-28 {x * 19},-20 C{x * 18},-6 {x * 8},4 0,8Z", a if x % 2 else b, w=.9) for x in (-2.2, -1, 1, 2.2, -1.6, 1.6))
    return s + "".join(f"<path d='M0,6 Q{x * .5},20 {x},28' stroke='{light(c, .3)}' stroke-width='1.8' fill='none'/><ellipse cx='{x}' cy='30' rx='4.6' ry='2' fill='{c}'/>" for x in (-36, -20, 0, 20, 36))


def umbel(a, b, c, n=5):
    """round head of small flowers with n petals each"""
    s = _stem(18, 60, True)
    pts = [(0, -30), (-22, -26), (22, -26), (-34, -8), (34, -8), (-12, -12), (12, -12), (-22, 8), (22, 8), (0, 8), (0, -48)]
    for i, (x, y) in enumerate(pts):
        s += f"<g transform='translate({x},{y}) rotate({i * 31 % 72}) scale(.98)'>{_ring(n, 15, 70 / n, a if i % 3 else light(a, .18), .25, vein=False, w=.7)}<circle r='2.6' fill='{c}'/></g>"
    return s


def raceme(a, b, c, n=0):
    """long hanging chain (golden shower, wisteria)"""
    s = f"<path d='M-34,-54 Q0,-60 6,-40 Q10,0 2,56' stroke='{LEAF2}' stroke-width='2.4' fill='none'/>" + _p("M-34,-54 q-14,-2 -18,10 q14,4 18,-10Z M-20,-57 q-2,-10 10,-10 q2,8 -10,10Z", LEAF, LEAF2)
    for i, (y, k) in enumerate(((-36, 1.15), (-20, 1.15), (-4, 1.05), (12, .9), (26, .72), (39, .52), (50, .36))):
        for x in (-1, 1):
            s += f"<g transform='translate({5 + x * 15 * k:.1f},{y + (4 if x > 0 else 0)}) rotate({i * 40}) scale({k:.2f})'>{_ring(5, 14, 13, a if x > 0 else light(a, .15), 0, vein=False, w=.7)}<circle r='2.6' fill='{c}'/></g>"
    return s


def branch(a, b, c, n=5):
    """blossom on a bare branch"""
    s = "<path d='M-54,44 Q-10,22 10,-6 T48,-50' stroke='#6b4a3a' stroke-width='5' fill='none' stroke-linecap='round'/><path d='M-14,24 Q-24,2 -38,-8' stroke='#6b4a3a' stroke-width='3.4' fill='none' stroke-linecap='round'/>"
    for x, y, k, t in ((-34, -10, 1.15, 0), (4, 6, 1.35, 20), (34, -30, 1.2, 40), (-26, 30, .95, 10), (14, -40, .72, 0)):
        s += f"<g transform='translate({x},{y}) rotate({t}) scale({k})'>{_ring(n, 19, 88 / n, a, .15, vein=False, w=.8)}<circle r='4' fill='{b}'/>{_dots(5, 6.5, 1.2, c)}</g>"
    return s


def cone(a, b, c, n=0):
    s = _stem(30, 60, True)
    for i, (y, w) in enumerate(((30, 25), (18, 27), (6, 25), (-6, 22), (-18, 18), (-30, 13))):
        for x in ((-1, 1) if i % 2 == 0 else (0,)):
            s += f"<g transform='translate({x * 6},{y}) rotate({x * 40})'>{_p(_petal(28 - i * 1.5, w, .5), _mix(b, a, min(1, i / 3)))}</g>"
    return s + f"<g transform='translate(0,-30)'>{_p(_petal(24, 13, .6), light(a, .15))}</g>"


def fuchsia(a, b, c, n=0):
    s = f"<path d='M0,-58 Q2,-44 0,-34' stroke='{LEAF2}' stroke-width='2.2' fill='none'/>" + _p("M-5,-34 h10 l3,14 h-16Z", a)
    s += _p("M-13,-16 C-19,8 -15,18 -9,22 Q0,14 9,22 C15,18 19,8 13,-16Z", b) + "".join(_p(f"M0,-22 C{x * 14},-26 {x * 34},-22 {x * 44},{y} C{x * 28},-8 {x * 12},-8 0,-14Z", a) for x, y in ((-1, -2), (1, -2)))
    s += "".join(_p(f"M0,-20 C{x * 6},-6 {x * 22},-2 {x * 26},16 C{x * 14},10 {x * 2},2 0,-14Z", light(a, .12)) for x in (-1, 1))
    return s + "".join(f"<path d='M{x},14 L{x * 1.6:.0f},{y}' stroke='{c}' stroke-width='1.5'/><circle cx='{x * 1.6:.0f}' cy='{y}' r='2.2' fill='{c}'/>" for x, y in ((-5, 38), (0, 48), (5, 38)))


def hearts(a, b, c, n=0):
    s = f"<path d='M-52,-14 Q0,-56 52,-20' stroke='{LEAF2}' stroke-width='2.8' fill='none' stroke-linecap='round'/>"
    for x, y, k in ((-34, -24, .8), (-9, -33, 1), (17, -34, .92), (39, -26, .7)):
        s += f"<g transform='translate({x},{y}) scale({k})'><path d='M0,0 V10' stroke='{LEAF2}' stroke-width='1.6'/>" + _p("M0,46 C-7,36 -23,30 -20,17 C-18,8 -5,8 0,16 C5,8 18,8 20,17 C23,30 7,36 0,46Z", a) + _p("M0,40 q-7,8 0,19 q7,-11 0,-19Z", b) + "</g>"
    return s


def cloud(a, b, c, n=0):
    s = "".join(f"<path d='M0,58 Q{x * .3:.0f},20 {x},{y}' stroke='{LEAF}' stroke-width='1.2' fill='none'/>" for x, y in ((-38, -10), (-24, -34), (-6, -46), (14, -44), (32, -26), (42, -2), (-12, -14), (12, -16), (-30, 12), (28, 14)))
    for i, (x, y) in enumerate(((-38, -10), (-24, -34), (-6, -46), (14, -44), (32, -26), (42, -2), (-12, -14), (12, -16), (-30, 12), (28, 14), (0, -30), (-22, -8), (22, -6), (0, 4))):
        s += f"<g transform='translate({x},{y})'>{_ring(6, 8.5, 6, a, .1, i * 20, vein=False, w=.7)}<circle r='1.8' fill='{c}'/></g>"
    return s


def star_felt(a, b, c, n=9):
    return _ring(9, 50, 14, a, .7, 0, vein=True) + _ring(7, 34, 11, light(a, .2), .7, 15, vein=False) + _dots(6, 9, 4.2, c) + f"<circle r='4.4' fill='{c}'/>"


def shuttle(a, b, c, n=5):
    """fan on a tube (crossandra, plumbago)"""
    s = _stem(30, 60, True)
    for x, y, t in ((-20, 4, -40), (20, 4, 40), (0, -8, 0)):
        s += f"<g transform='translate({x},{y}) rotate({t * .7:.0f})'><path d='M0,34 V6' stroke='{light(a, .3)}' stroke-width='3.4'/>" + "".join(f"<g transform='translate(0,8) rotate({q})'>{_p(_petal(33, 15, 0), a if q else light(a, .14), w=.8)}</g>" for q in (-62, -31, 62, 31, 0)) + f"<circle cx='0' cy='6' r='3' fill='{c}'/></g>"
    return s


def bud(a, b, c, n=0):
    """artichoke"""
    s = _stem(34, 60, False) + "".join(f"<path d='M{x * .4:.0f},-20 L{x},-52' stroke='{b}' stroke-width='3.4' stroke-linecap='round'/>" for x in range(-24, 25, 6))
    for y, xs in ((-22, (-14, 14, 0)), (-8, (-26, 26, -9, 9)), (8, (-30, 30, -14, 14, 0)), (24, (-22, 22, -8, 8))):
        for x in xs:
            s += f"<g transform='translate({x},{y + 14}) rotate({x * .5})'>{_p(_petal(26, 21, .75), a if x else light(a, .12), w=.9)}</g>"
    return s


# ---------------------------------------------------------------- which recipe for which flower
Y, G, W, DK = "#f3b61f", "#d9dd6a", "#ffffff", "#5a2a1b"
SPEC = {
    "lotus": (lotus, "#f08bb4", "#3b8a5a", Y), "water_lily": (waterlily, "#c77fd6", W, Y), "rose": (rose, "#d3214b", W, Y), "wild_rose": (notched, "#f4a6c1", "#fff3c4", Y),
    "marigold": (pompom, "#f58a07", "#ffc22e", Y), "hibiscus": (trumpet, "#dc2340", "#8f1030", Y), "sunflower": (sunflower, "#fbb917", Y, "#5b3218"), "frangipani": (pinwheel, "#fffaf0", "#ffd23f", "#f5a300"),
    "bougainvillea": (bracts3, "#d61f7c", W, Y), "periwinkle": (five, "#e78bc6", "#c2185b", W), "ixora": (umbel, "#e8402a", W, "#ffd166", 4), "crossandra": (shuttle, "#f47c3c", W, Y), "butterfly_pea": (shell, "#3547c4", "#f7f3d4", "#8fa0f0"),
    "night_jasmine": (pinwheel, W, "#f26a1b", "#c94a0c", 6), "crape_jasmine": (pinwheel, W, "#f2f2df", Y), "oleander": (pinwheel, "#f07ba6", "#c2185b", W), "lantana": (ball, "#f4b41a", "#e8456b", "#fff0c0"), "crown_of_thorns": (umbel, "#e0354b", W, Y, 2),
    "tecoma": (trumpet, "#fbc51f", "#e79a10", "#a35c00"), "gardenia": (rose, "#fdfbee", W, Y), "chrysanthemum": (pompom, "#c04aa3", "#f0b7dc", Y, 20), "dahlia": (pompom, "#c21e56", "#ff8a9b", Y, 14), "azalea": (star, "#e2447f", "#a11352", "#5b1230"),
    "datura": (trumpet, "#fbfaff", "#e6e3f2", G), "gloriosa": (flame, "#e2331d", "#f7b500", "#8a4b12"), "canna": (lily, "#f4611c", "#f4611c", Y), "desert_rose": (five, "#ee4f86", "#fdd6e2", Y), "siam_tulip": (cone, "#ef7fb6", "#8fb06b", Y), "red_ginger": (cone, "#d81f3a", "#b11530", W),
    "passion_flower": (crown, "#e7e6f7", "#5b51c4", "#8fae4a"), "poinsettia": (bracts, "#d8172f", "#e8c21a", "#e8c21a"), "morning_glory": (funnel, "#5a55d6", "#8f8cf0", "#fff6c9"), "mexican_petunia": (funnel, "#9a62cf", "#8650be", W), "celosia": (plume, "#e01f4f", "#f7a21b", Y), "abutilon": (bell, "#f0642f", W, Y),
    "lily": (lily, "#fbe3ec", "#d6437c", "#9fbf52"), "tiger_lily": (turkscap, "#f2711c", "#4d1a10", Y), "daylily": (lily, "#f7a01e", "#f7a01e", "#ffd95a"), "tulip": (tulip, "#e33b3b", W, Y), "gladiolus": (spike, "#ef5f73", W, "#ffe9a8", 7), "alstroemeria": (lily, "#f49ab4", "#6d1f3a", "#ffd95a"),
    "calla_lily": (calla, "#fffef6", W, "#f0b429"), "peace_lily": (hood, "#fbfdf5", W, "#e9dfa5"), "anthurium": (spathe, "#dd1f36", W, "#f6cf4a"), "moon_orchid": (orchid, "#fbf4fb", "#cf3f8b", Y), "dendrobium": (orchid, "#b14fc0", "#6b1c86", W), "cattleya": (orchid, "#d99be0", "#8b1f8f", Y), "slipper_orchid": (slipper, "#d7a9b8", "#ee9fb5", "#8f2b4a"), "cymbidium": (orchid, "#efe3a1", "#c23a55", W), "vanda": (orchid, "#6f6fd8", "#43329e", W),
    "carnation": (pompom, "#e8446f", "#ff9db5", Y, 18), "sweet_william": (umbel, "#d3266b", W, W), "gerbera": (daisy, "#f0573a", W, "#4b2a1a", 22), "lisianthus": (rose, "#8a63c9", W, G), "babys_breath": (cloud, W, W, G), "hydrangea": (ball, "#6d8fe0", "#9fb4f0", "#f0f4ff"), "peony": (pompom, "#e8709f", "#fbd0de", Y, 11),
    "petunia": (funnel, "#7b3fb5", "#a678d6", "#fff6c9"), "snapdragon": (mouths, "#ee6c8e", W, Y), "sweet_pea": (pea, "#d9639f", "#f4b8d5", W), "calendula": (daisy, "#f68a0c", Y, "#8a4512", 24), "cosmos": (daisy, "#ea7fb8", Y, Y, 8), "pansy": (five, "#5e3aa8", "#f3c81d", "#2b1240"), "nasturtium": (notched, "#f36c1a", "#f9c12b", "#a32a0c"),
    "corn_poppy": (poppy, "#e2261f", "#2b1622", "#8fa06a"), "california_poppy": (poppy, "#f79a13", "#e8780a", Y), "daisy": (daisy, "#ffffff", W, Y, 20), "dandelion": (pompom, "#f7c80f", "#f2a900", Y, 26), "african_violet": (five, "#7446c4", "#5b2fa8", Y), "begonia": (notched, "#ee5a63", "#f8c537", Y, 4), "kalanchoe": (umbel, "#ef4a3c", W, Y, 4), "christmas_cactus": (fuchsia, "#e62d7b", "#ff8fbd", W),
    "iris": (iris, "#6552c9", W, "#f6b916"), "daffodil": (star, "#fbd83a", "#f59f12", "#d97706", 6), "crocus": (tulip, "#8d63cf", W, "#f59f12"), "hyacinth": (spike, "#6a68d8", W, "#dcdcff", 10), "grape_hyacinth": (spike, "#4650b8", W, "#e8ecff", 10), "lily_of_the_valley": (bells, "#fdfef8", W, W), "snowdrop": (bell, "#fdfef8", W, "#6fae5c"), "bluebell": (bells, "#6a72d6", W, W), "fritillary": (bell, "#92406e", W, "#e7cf6a"),
    "foxglove": (mouths, "#c25ba8", W, "#fff0fa"), "monkshood": (mouths, "#4a45ab", W, "#d7d4ff"), "columbine": (star, "#7a6fd0", W, Y), "clematis": (star, "#8a56c4", "#f3e6a3", "#6b3a1e", 7), "magnolia": (lotus, "#fbe9ee", "#6b4a3a", Y), "camellia": (rose, "#e2456a", W, Y), "primula": (notched, "#f7e58a", "#f2a900", "#c97a00"), "buttercup": (five, "#fbd01e", "#e8b20c", "#9a7a00"), "windflower": (five, "#ffffff", G, "#c9a227", 6), "japanese_anemone": (five, "#f2a5c4", "#e8c21a", "#6f9a3c"),
    "hellebore": (five, "#b86a8a", "#dfe6b0", "#8a7a2a"), "nigella": (star, "#6f9fe8", "#2e4a8f", "#8fae4a", 8), "scabiosa": (ball, "#a08be0", "#c9bdf2", W), "bellflower": (bell, "#7468d2", W, W), "balloon_flower": (star, "#6b66d0", "#e9e8ff", "#4b45a8"), "globe_flower": (rose, "#f9cb1c", W, Y), "gentian": (trumpet, "#2f49c8", "#1c2f94", "#dfe6ff"), "sea_holly": (spiky, "#6f8fc0", "#a9bfe0", W), "globe_thistle": (ball, "#5f7fd0", "#8fa6e6", "#e6ecff"), "spear_thistle": (thistle, "#a64bc0", W, "#6f9a5a"),
    "coneflower": (cone_daisy, "#d2629f", W, "#b5521b"), "black_eyed_susan": (daisy, "#f8b813", W, "#3d2314", 14), "mexican_sunflower": (daisy, "#f0581a", Y, "#f3b61f", 12), "blanket_flower": (daisy, "#dc3a22", Y, "#8a3414", 14), "gazania": (daisy, "#f59a15", "#6b2413", "#e8b20c", 14), "osteospermum": (daisy, "#c96fc4", W, "#3a4fa8", 16), "coltsfoot": (daisy, "#f8c71c", W, "#e39a07", 34), "wallflower": (umbel, "#ef8a17", W, "#7a2a10", 4), "phlox": (umbel, "#dd6bb0", W, "#8f1f6a"), "bee_balm": (spiky, "#d62750", "#ee6f8d", W),
    "lavender": (spike, "#8572cf", W, "#d9d0ff", 10), "nerine": (lily, "#f07fb4", "#f07fb4", "#fff0f8"), "amaryllis": (lily, "#dd2b2b", "#dd2b2b", "#e7f0c0"), "cyclamen": (tulip, "#e2528f", W, W), "mallow": (notched, "#dd78b6", "#8f2a6e", W), "lilac_hibiscus": (pinwheel, "#b79be0", "#8a63c0", "#fff6c9"), "geranium": (umbel, "#e4382f", W, W), "cranesbill": (five, "#c48ad8", "#f0dcf6", "#5b8a4a"), "pink_primrose": (five, "#f7c3d6", "#f2e36a", "#d9b23a", 4), "gaura": (five, "#fbeef4", "#e889b0", "#b5541c", 4),
    "cautleya": (spike, "#f3c02b", W, "#9c2330", 7), "artichoke": (bud, "#7fa05a", "#9a5fc0", W), "king_protea": (bracts, "#ee9aa6", W, "#fdf3ee"), "bird_of_paradise": (bird, "#f5890f", "#2f49c8", W), "bromeliad": (bracts, "#e8412a", Y, "#f6c51c"), "pink_quill": (cone, "#ea5c9f", "#e07ab0", W), "trumpet_creeper": (trumpet, "#ee5a24", "#f7a34a", Y), "blackberry_lily": (lily, "#f58a24", "#a81f1f", Y), "toad_lily": (lily, "#f0e3f4", "#7a2f8f", "#c9a9d6"), "astilbe": (plume, "#ea86b0", "#fbd3e2", W), "coreopsis": (daisy, "#f8bb12", W, "#c97a00", 8),
    "masterwort": (star, "#e6c9d6", "#c98aa6", "#8f4a6a", 12), "silverbush": (funnel, "#ffffff", "#f3efe2", "#f2c314"), "matilija_poppy": (poppy, "#ffffff", "#f7c21a", "#e8a907", 6), "forget_me_not": (umbel, "#6fa4ea", W, Y), "aster": (daisy, "#9069cc", W, Y, 30),
    "jasmine": (star, "#ffffff", "#f6f2da", G, 8), "tuberose": (spike, "#fdfaf2", W, "#e9e2b5", 9), "gulmohar": (branch, "#e8351d", "#ffd166", Y), "amaltas": (raceme, "#f9cf1d", W, "#a07200"), "palash": (branch, "#f0641a", "#a83208", "#5a1a05", 4), "kachnar": (branch, "#d982c4", "#f7e6f2", "#8f1f6a"), "semal": (branch, "#d8312a", "#7a1416", Y), "tamhan": (spike, "#a65fc0", W, Y, 8), "crape_myrtle": (umbel, "#e35d9c", W, Y, 6), "yellow_oleander": (bell, "#f9cf1d", W, "#b07d00"), "allamanda": (trumpet, "#fbc91a", "#e7a10c", "#a35c00"),
    "zinnia": (pompom, "#e53b5a", "#f7a1ad", Y, 15), "moss_rose": (rose, "#ee3f83", W, Y), "night_cereus": (waterlily, "#ffffff", W, Y), "raat_ki_rani": (umbel, "#eef3c8", W, "#b9c46a"), "four_o_clock": (funnel, "#dd2f86", "#f06eb0", "#fff0c0"), "water_hyacinth": (spike, "#a98fdc", W, "#f7d23a", 7), "cherry_blossom": (branch, "#f9c4d6", "#e8709f", "#b5385f"), "lilac": (plume, "#ab84d8", "#d8c2f0", W), "wisteria": (raceme, "#a78be0", W, "#f2e9a0"), "cornflower": (spiky, "#3f62d8", "#6b86ea", W, 26), "edelweiss": (star_felt, "#f3f4ea", W, "#e2c044"),
    "hollyhock": (notched, "#d63d78", "#6b1238", Y), "lupine": (spike, "#6a4fc4", W, "#f4a9d0", 10), "fuchsia": (fuchsia, "#df2f63", "#7a3fae", "#f3b6cf"), "plumbago": (umbel, "#8fb4ee", W, "#4a6fc0"), "bleeding_heart": (hearts, "#e4447e", W, W), "mustard": (umbel, "#f8d21c", W, "#a0a02a", 4), "coral_tree": (flame, "#e02c22", "#c21c1c", "#5a1a05"), "larkspur": (spike, "#4f55d0", W, "#f0f0ff", 9),
}


def glyph(fid, size=96, stem=True, cls="gl"):
    """the drawing for one flower as an <svg> string"""
    f, a, b, c, *n = SPEC.get(fid, (five, "#e78bc6", "#c2185b", W))
    body = f(a, b, c, *n) if n else f(a, b, c)
    return f"<svg class='{cls}' viewBox='-62 -62 124 124' width='{size}' height='{size}' aria-hidden='true'>{body}</svg>"


def main_colour(fid):
    return SPEC.get(fid, (None, "#d61f7c"))[1]
