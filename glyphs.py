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


def cactus(a, b, c, n=9):
    """a ribbed green barrel or column with an open flower on top"""
    body = "<path d='M-17 58 C-27 40 -25 14 -10 8 L10 8 C25 14 27 40 17 58 Z' fill='#4f9a5a' stroke='#2f6b3a' stroke-width='1.1'/>"
    ribs = "".join(f"<path d='M{x} 9 C{x * 2.1:.0f} 26 {x * 2.1:.0f} 44 {x * 1.7:.0f} 58' fill='none' stroke='#2f6b3a' stroke-width='1' opacity='.55'/>" for x in (-8, 0, 8))
    spines = "".join(f"<path d='M{x} {y} l-3 -3 m3 3 l3 -3' stroke='#f3efd2' stroke-width='1' fill='none'/>" for x, y in ((-15, 24), (-17, 40), (0, 22), (0, 38), (0, 52), (15, 24), (17, 40)))
    back = "".join(f"<g transform='rotate({-84 + 168 / (n - 1) * i:.0f} 0 8)'><path d='M0 8 C-9 -14 -6 -38 0 -50 C6 -38 9 -14 0 8Z' fill='{b}' stroke='{dark(b)}' stroke-width='.9'/></g>" for i in range(n))
    front = "".join(f"<g transform='rotate({-60 + 120 / (n - 3) * i:.0f} 0 8)'><path d='M0 8 C-9 -10 -6 -28 0 -40 C6 -28 9 -10 0 8Z' fill='{a}' stroke='{dark(a)}' stroke-width='.9'/></g>" for i in range(n - 2))
    pins = "".join(f"<path d='M0 6 L{x} -14' stroke='{c}' stroke-width='1.6'/><circle cx='{x}' cy='-15' r='2.1' fill='{c}'/>" for x in (-11, -5, 0, 5, 11))
    return body + ribs + spines + back + front + pins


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
# ---------------------------------------------------------------- rare flowers with a shape of their own
def bat(a, b, c, n=0):
    s = "".join(f"<path d='M{x * .3:.0f},4 Q{x},{y} {x * 1.05:.0f},{y + 26}' stroke='{c}' stroke-width='1.3' fill='none'/>" for x, y in ((-46, 22), (-32, 30), (-18, 34), (-6, 36), (6, 36), (18, 34), (32, 30), (46, 22)))
    for x in (-1, 1):
        s += _p(f"M0,6 C{x * 8},-22 {x * 14},-52 {x * 40},-52 C{x * 62},-44 {x * 52},-6 0,6Z", a) + "".join(f"<path d='M{x * 2},2 Q{x * q},{r} {x * u},{v}' stroke='{b}' stroke-width='.9' fill='none' opacity='.75'/>" for q, r, u, v in ((14, -26, 30, -48), (22, -20, 44, -42), (26, -12, 50, -26)))
    return s + "".join(f"<g transform='translate({x},{y})'>{_ring(5, 9, 8, b, .4, vein=False, w=.7)}<circle r='2.6' fill='{light(b, .55)}'/></g>" for x, y in ((-14, 8), (0, 4), (14, 8), (-7, 19), (8, 19)))


def rafflesia(a, b, c, n=5):
    s = _ring(5, 54, 47, a, 0, 0, vein=False, w=1.3)
    s += "".join(f"<circle cx='{r * math.sin(math.radians(t + o)):.0f}' cy='{-r * math.cos(math.radians(t + o)):.0f}' r='{q}' fill='{b}'/>" for t in range(0, 360, 72) for r, o, q in ((42, -12, 3.4), (45, 9, 2.8), (33, 0, 3.2), (34, 20, 2.4), (35, -21, 2.2)))
    return s + f"<circle r='24' fill='{light(a, .12)}' stroke='{dark(a, .3)}'/><circle r='17' fill='{c}'/>" + _dots(7, 8, 1.9, light(a, .3)) + f"<circle r='2' fill='{light(a, .3)}'/>"


def titan(a, b, c, n=0):
    s = _p("M-6,20 C-12,-20 -7,-50 0,-60 C8,-50 13,-20 7,20Z", c)
    s += _p("M-14,44 C-46,26 -50,4 -44,-10 Q-36,-4 -31,-13 Q-24,-3 -17,-12 Q-8,-2 0,-10 Q9,-1 17,-12 Q24,-3 31,-13 Q37,-4 44,-10 C50,4 46,26 14,44Z", b)
    s += "".join(f"<path d='M{x * .32:.0f},42 Q{x * .8:.0f},22 {x},-6' stroke='{dark(b, .3)}' stroke-width='1' fill='none'/>" for x in (-36, -24, -12, 0, 12, 24, 36))
    return s + _p("M-14,40 C-46,26 -50,4 -44,-10 C-36,18 36,18 44,-10 C50,4 46,26 14,40Z", a) + f"<path d='M-9,42 h18 v14 h-18Z' fill='{LEAF}' stroke='{LEAF2}'/>"


def pitcher(a, b, c, n=0):
    s = f"<path d='M-46,-50 Q-30,-6 -22,24 Q-16,50 4,50' stroke='{LEAF2}' stroke-width='3.4' fill='none' stroke-linecap='round'/>"
    s += _p("M-14,-22 C-22,8 -20,44 4,50 C30,52 34,14 28,-18Z", a) + "".join(f"<path d='M{x},-14 Q{x + 2},16 {x * .5 + 4:.0f},44' stroke='{b}' stroke-width='1.6' opacity='.7' fill='none'/>" for x in (-6, 4, 14, 22))
    s += f"<ellipse cx='7' cy='-20' rx='22' ry='9' fill='{dark(a, .55)}' stroke='{b}' stroke-width='5'/>"
    return s + _p("M-12,-30 C-14,-56 26,-60 30,-34 C18,-26 -2,-24 -12,-30Z", c)


def tubes(a, b, c, n=0):
    s = ""
    for x, h, k in ((-24, -30, .82), (22, -36, .88), (-2, -50, 1)):
        s += _p(f"M{x - 4},56 C{x - 7},20 {x - 14 * k:.0f},{h + 34} {x - 13 * k:.0f},{h + 10} L{x + 13 * k:.0f},{h + 10} C{x + 14 * k:.0f},{h + 34} {x + 7},20 {x + 4},56Z", a)
        s += "".join(f"<path d='M{x + d},{h + 14} Q{x + d * .8:.0f},{h + 40} {x + d * .3:.0f},40' stroke='{b}' stroke-width='1' fill='none'/>" for d in (-7, 0, 7))
        s += f"<ellipse cx='{x}' cy='{h + 10}' rx='{13 * k:.0f}' ry='5' fill='{dark(a, .5)}' stroke='{b}' stroke-width='1.6'/>" + _p(f"M{x - 4},{h + 6} C{x - 18 * k:.0f},{h - 4} {x - 13 * k:.0f},{h - 18} {x + 2},{h - 16} C{x + 17 * k:.0f},{h - 14} {x + 15 * k:.0f},{h} {x + 4},{h + 6}Z", c)
    return s


def puff(a, b, c, n=56):
    s = "".join(f"<path d='M0,14 L{(44 + i * 7 % 9) * math.sin(math.radians(-112 + 224 * i / (n - 1))):.1f},{14 - (50 + i * 5 % 8) * math.cos(math.radians(-112 + 224 * i / (n - 1))):.1f}' stroke='{a if i % 3 else b}' stroke-width='1.5'/>" for i in range(n))
    s += "".join(f"<circle cx='{(44 + i * 7 % 9) * math.sin(math.radians(-112 + 224 * i / (n - 1))):.1f}' cy='{14 - (50 + i * 5 % 8) * math.cos(math.radians(-112 + 224 * i / (n - 1))):.1f}' r='1.9' fill='{c}'/>" for i in range(n))
    return s + _p("M-13,16 C-11,4 11,4 13,16 C8,26 -8,26 -13,16Z", LEAF, LEAF2) + f"<path d='M0,22 V58' stroke='{LEAF2}' stroke-width='3' stroke-linecap='round'/>" + "".join(_p(f"M0,{y} q{x * 14},-10 {x * 30},-2 q{-x * 14},10 {-x * 30},2Z", LEAF, LEAF2, .7) for y, x in ((40, 1), (48, -1)))


def brush(a, b, c, n=0):
    s = f"<path d='M0,-60 V56' stroke='#8a5a3a' stroke-width='3.4' stroke-linecap='round'/>"
    for i in range(30):
        y = -28 + i * 2.35
        for x in (-1, 1):
            r = 27 + (i * 7 + (x > 0) * 3) % 7
            s += f"<path d='M0,{y:.0f} L{x * r},{y + 7 + i % 3:.0f}' stroke='{a if i % 3 else light(a, .25)}' stroke-width='1.7'/><circle cx='{x * r}' cy='{y + 7 + i % 3:.0f}' r='1.7' fill='{c}'/>"
    return s + "".join(_p(f"M0,{y} q{x * 10},-12 {x * 32},-14 q{-x * 12},14 {-x * 32},14Z", LEAF, LEAF2, .8) for y, x in ((-34, 1), (-38, -1), (-48, 1), (-52, -1)))


def claws(a, b, c, n=0):
    s = f"<path d='M0,-60 Q3,-30 0,0 Q-3,30 0,56' stroke='{dark(a, .1)}' stroke-width='4.5' fill='none' stroke-linecap='round'/>"
    for i, (y, k) in enumerate(((-40, 1), (-22, .97), (-4, .92), (14, .82), (31, .68), (45, .5))):
        x = 1 if i % 2 else -1
        s += f"<g transform='translate(0,{y}) scale({x * k:.2f},{k})'>" + _p("M0,-8 C18,-10 34,-4 52,14 C34,14 12,14 0,8Z", a) + _p("M22,-7 C34,-4 44,4 52,14 C44,13 34,13 26,12 C30,6 28,0 22,-7Z", b, w=.8) + f"<path d='M44,8 L52,14 L42,13Z' fill='{c}'/></g>"
    return s


def lantern(a, b, c, n=0):
    s = f"<path d='M-34,56 Q-24,40 -10,40' stroke='{LEAF2}' stroke-width='3' fill='none' stroke-linecap='round'/>"
    s += _p("M-12,46 C-26,42 -26,20 -8,22 C-6,4 -14,-10 -16,-22 L16,-22 C14,-8 8,4 7,18 C10,36 2,50 -12,46Z", a) + "".join(f"<circle cx='{x}' cy='{y}' r='1.7' fill='{c}'/>" for x, y in ((-2, 12), (3, 4), (-4, -2), (5, -10), (-8, -14), (-14, 34), (-7, 40)))
    s += "".join(f"<path d='M{x},-22 Q{x * 1.5:.0f},-42 0,-58' stroke='{b}' stroke-width='5' fill='none' stroke-linecap='round'/>" for x in (-15, 0, 15))
    return s + f"<ellipse cx='0' cy='-22' rx='16.5' ry='5' fill='{dark(a, .35)}' stroke='{dark(a, .3)}'/>" + _p("M-7,-50 Q0,-66 7,-50 Q0,-44 -7,-50Z", b)


def spider(a, b, c, n=6):
    s = _stem(8, 60, False)
    s += "".join(f"<path d='M0,2 Q{x * .7:.0f},{y - 24} {x},{y}' stroke='{b}' stroke-width='1.5' fill='none'/><ellipse cx='{x}' cy='{y}' rx='3.6' ry='1.8' fill='{c}'/>" for x, y in ((-56, -26), (-44, -44), (-24, -56), (0, -60), (24, -56), (44, -44), (56, -26)))
    return s + "".join(_p(f"M0,4 C{x * .35:.0f},{y - 22} {x * .9:.0f},{y - 20} {x},{y} C{x * .98:.0f},{y + 13} {x * .72:.0f},{y + 11} {x * .74:.0f},{y + 1} C{x * .66:.0f},{y - 9} {x * .3:.0f},{y - 8} 0,8Z", a, w=.9) for x, y in ((-46, 0), (46, 0), (-34, -24), (34, -24), (-22, 12), (22, 12), (-10, -30), (12, -30)))


def webbed(a, b, c, n=6):
    s = "".join(f"<path d='M0,0 Q{44 * math.sin(math.radians(t)):.0f},{-44 * math.cos(math.radians(t)):.0f} {58 * math.sin(math.radians(t + 16)):.0f},{-58 * math.cos(math.radians(t + 16)):.0f}' stroke='{dark(a, .22)}' stroke-width='6.4' fill='none' stroke-linecap='round'/><path d='M0,0 Q{44 * math.sin(math.radians(t)):.0f},{-44 * math.cos(math.radians(t)):.0f} {58 * math.sin(math.radians(t + 16)):.0f},{-58 * math.cos(math.radians(t + 16)):.0f}' stroke='{a}' stroke-width='4.4' fill='none' stroke-linecap='round'/>" for t in range(0, 360, 60))
    s += _ring(6, 27, 21, a, .1, 30, vein=False) + f"<circle r='17' fill='{a}'/><circle r='8' fill='{b}'/>"
    return s + "".join(f"<g transform='rotate({t})'><path d='M0,-22 V-38' stroke='{b}' stroke-width='1.6'/><ellipse cy='-39' rx='5' ry='2' fill='{c}'/></g>" for t in range(30, 390, 60))


def ghost(a, b, c, n=0):
    s = "".join(f"<path d='M-60,{y} Q-20,{y - 12} 60,{y + 6}' stroke='{b}' stroke-width='5' fill='none' stroke-linecap='round' opacity='.9'/>" for y in (-46, -34)) + f"<path d='M4,-40 Q12,-24 0,-12' stroke='{b}' stroke-width='2' fill='none'/>"
    s += "".join(_p(f"M0,-8 C{x * 12},-20 {x * 34},-22 {x * 40},-10 C{x * 28},-6 {x * 12},0 0,-2Z", light(a, .1), dark(a, .3)) for x in (-1, 1)) + _p("M-5,-10 Q0,-34 5,-10Z", a, dark(a, .3))
    s += _p("M0,-8 C-16,-4 -20,12 -13,20 C-22,32 -30,42 -22,58 C-12,48 -10,34 0,26 C10,34 12,48 22,58 C30,42 22,32 13,20 C20,12 16,-4 0,-8Z", a, dark(a, .3))
    return s + f"<circle cx='0' cy='2' r='4.4' fill='{c}'/><path d='M-7,12 q7,5 14,0' stroke='{dark(a, .3)}' fill='none'/>"


def monkey(a, b, c, n=0):
    s = "".join(f"<path d='M0,0 L{x},{y}' stroke='{dark(a, .12)}' stroke-width='3.4' stroke-linecap='round'/>" for x, y in ((0, -60), (-54, 40), (54, 40)))
    s += _p("M0,-42 C22,-26 40,8 38,24 C20,38 -20,38 -38,24 C-40,8 -22,-26 0,-42Z", a) + "".join(f"<path d='M{x},{y} l2.6,-4' stroke='{dark(a, .3)}' stroke-width='1.1'/>" for x, y in ((-22, 0), (-28, 14), (22, 0), (28, 14), (-14, -16), (14, -16), (-8, -26), (8, -26), (-18, 26), (18, 26)))
    s += f"<ellipse cx='0' cy='6' rx='17' ry='18' fill='{b}' stroke='{dark(b, .3)}'/><circle cx='-6.5' cy='-1' r='3.4' fill='#2a1712'/><circle cx='6.5' cy='-1' r='3.4' fill='#2a1712'/><circle cx='-5.6' cy='-2' r='1' fill='#fff'/><circle cx='7.4' cy='-2' r='1' fill='#fff'/>"
    return s + f"<path d='M0,2 L-3.4,8 L3.4,8Z' fill='{dark(b, .45)}'/>" + _p("M-11,12 C-12,26 12,26 11,12 Q0,18 -11,12Z", c)


def bee(a, b, c, n=0):
    s = _stem(34, 60, True) + _ring(3, 48, 25, a, .5, 0) + "".join(f"<g transform='rotate({t})'>{_p(_petal(26, 9, .6), light(c, .2))}</g>" for t in (-50, 50))
    s += _p("M-17,2 C-26,22 -18,44 0,46 C18,44 26,22 17,2 Q0,-10 -17,2Z", b) + f"<path d='M-14,10 Q0,2 14,10 Q8,22 0,20 Q-8,22 -14,10Z' fill='{light(b, .35)}' stroke='{c}' stroke-width='2.4'/><path d='M-19,28 Q0,38 19,28 M-14,38 Q0,46 14,38' stroke='{c}' stroke-width='2.6' fill='none'/>"
    return s + _p("M-5,-2 C-6,-14 6,-14 5,-2Z", c)


def duck(a, b, c, n=0):
    s = f"<path d='M6,58 Q0,40 4,22' stroke='{b}' stroke-width='3' fill='none' stroke-linecap='round'/>"
    s += _p("M-4,18 C-30,10 -44,18 -52,34 C-34,34 -14,34 2,26Z", light(a, .15)) + _p("M4,20 C30,10 46,18 54,32 C36,34 16,34 2,26Z", dark(a, .06)) + _p("M-14,8 C-16,30 20,34 24,10 C14,2 -4,0 -14,8Z", a)
    s += f"<path d='M-8,10 C-18,-8 -14,-22 -4,-28' stroke='{a}' stroke-width='7' fill='none' stroke-linecap='round'/>" + _p("M-14,-30 C-12,-52 18,-54 20,-34 C20,-22 4,-18 -4,-20 C-10,-22 -14,-24 -14,-30Z", dark(a, .14))
    return s + _p("M16,-40 C30,-42 40,-34 42,-28 C32,-26 22,-26 16,-28Z", c) + "<circle cx='6' cy='-38' r='3' fill='#1d1010'/><circle cx='7' cy='-39' r='1' fill='#fff'/>"


def trousers(a, b, c, n=0):
    s = f"<path d='M-56,-26 Q-10,-58 56,-36' stroke='{dark(LEAF2, .1)}' stroke-width='2.6' fill='none' stroke-linecap='round'/>"
    for x, y, k in ((-38, -26, .8), (-8, -34, 1), (26, -34, .92)):
        s += f"<g transform='translate({x},{y}) scale({k})'><path d='M0,-8 V2' stroke='{LEAF2}' stroke-width='1.6'/>" + _p("M0,2 C-8,0 -20,-6 -24,2 C-24,20 -16,34 -7,42 L7,42 C16,34 24,20 24,2 C20,-6 8,0 0,2Z", a, dark(a, .3)) + _p("M-8,42 Q-13,54 -4,53 L0,46 L4,53 Q13,54 8,42Z", b) + f"<path d='M0,2 V40' stroke='{dark(a, .25)}'/></g>"
    return s


def pipe(a, b, c, n=0):
    s = f"<path d='M-20,-60 Q-24,-40 -14,-26' stroke='{LEAF2}' stroke-width='3' fill='none' stroke-linecap='round'/>" + _p("M-14,-28 C-34,-22 -44,8 -26,26 C-14,38 2,30 4,14 L-8,8 C-10,16 -18,14 -20,6 C-22,-6 -12,-14 -6,-20Z", light(b, .25))
    s += _p("M6,-34 C40,-46 60,-10 44,16 C36,34 20,40 12,58 C8,38 -14,26 -14,4 C-14,-16 -4,-30 6,-34Z", a)
    s += "".join(f"<path d='M14,0 Q{x},{y} {u},{v}' stroke='{b}' stroke-width='1.8' fill='none'/>" for x, y, u, v in ((30, -20, 38, -30), (36, -4, 48, -2), (30, 14, 36, 22), (14, 20, 14, 42), (0, 14, -4, 20), (2, -12, 6, -28), (22, -24, 22, -36)))
    return s + f"<ellipse cx='14' cy='0' rx='9' ry='11' fill='{c}' stroke='{b}' stroke-width='2'/>"


def lips(a, b, c, n=0):
    s = "".join(_p(f"M0,{y} C{x * 16},{y - 14} {x * 44},{y - 10} {x * 56},{y + 14} C{x * 36},{y + 16} {x * 14},{y + 14} 0,{y + 12}Z", LEAF, LEAF2) for x, y in ((-1, 30), (1, 30)))
    s += _p("M-46,-4 C-34,-30 -12,-38 0,-24 C12,-38 34,-30 46,-4 C24,-10 10,-4 0,-4 C-10,-4 -24,-10 -46,-4Z", a) + _p("M-46,-2 C-30,34 30,34 46,-2 C24,4 10,2 0,2 C-10,2 -24,4 -46,-2Z", dark(a, .08))
    return s + f"<path d='M-26,-20 Q-16,-28 -8,-22 M-20,16 Q0,26 20,16' stroke='{light(a, .5)}' stroke-width='3' fill='none' stroke-linecap='round'/>" + "".join(f"<g transform='translate({x},-1) scale(.5)'>{_ring(5, 13, 11, b, .4, vein=False, w=.9)}<circle r='3' fill='{c}'/></g>" for x in (-8, 6))


def alien(a, b, c, n=0):
    s = f"<path d='M0,-20 Q-4,-50 8,-60' stroke='{LEAF2}' stroke-width='3' fill='none'/>" + _p("M-24,-18 C-26,-44 26,-44 24,-18 C16,-8 -16,-8 -24,-18Z", a) + _p("M-30,-12 C-48,14 -34,54 0,56 C34,54 48,14 30,-12 C14,-2 -14,-2 -30,-12Z", a)
    s += "".join(f"<circle cx='{x}' cy='{y}' r='2.4' fill='{b}'/>" for x, y in ((-16, 4), (0, 6), (16, 4), (-22, 14), (22, 14), (-9, 12), (9, 12), (-12, -28), (12, -28))) + "<circle cx='-8' cy='-22' r='3.6' fill='#2a1712'/><circle cx='8' cy='-22' r='3.6' fill='#2a1712'/>"
    return s + _p("M-34,26 C-22,40 22,40 34,26 C36,36 24,48 0,48 C-24,48 -36,36 -34,26Z", c, "#c9b9a8")


def threads(a, b, c, n=0):
    s = "".join(f"<path d='M0,0 q{(26 + i % 5) * math.sin(math.radians(9 * i)):.0f},{-(26 + i % 5) * math.cos(math.radians(9 * i)):.0f} {(48 + i * 7 % 9) * math.sin(math.radians(9 * i + (10 if i % 2 else -10))):.0f},{-(48 + i * 7 % 9) * math.cos(math.radians(9 * i + (10 if i % 2 else -10))):.0f}' stroke='{dark(a, .18)}' stroke-width='1.2' fill='none'/>" for i in range(40))
    return s + _ring(n or 5, 27, 24, a, .6) + f"<circle r='6' fill='{b}'/><circle r='2.6' fill='{c}'/>"


def stamens(a, b, c, n=4):
    s = _ring(n, 50, 236 / n, a, .1, 45 if n == 4 else 0) + "".join(f"<path d='M0,0 L{(25 + i * 5 % 8) * math.sin(math.radians(8 * i)):.1f},{-(25 + i * 5 % 8) * math.cos(math.radians(8 * i)):.1f}' stroke='{b}' stroke-width='1.6'/><circle cx='{(25 + i * 5 % 8) * math.sin(math.radians(8 * i)):.1f}' cy='{-(25 + i * 5 % 8) * math.cos(math.radians(8 * i)):.1f}' r='1.8' fill='{c}'/>" for i in range(45))
    return s + f"<circle r='6' fill='{light(b, .3)}'/>"


def saffron(a, b, c, n=0):
    s = tulip(a, b, c)
    return s + "".join(f"<path d='M0,-24 Q{x * .5:.0f},-50 {x},{y}' stroke='{b}' stroke-width='3.6' fill='none' stroke-linecap='round'/>" for x, y in ((-24, -36), (4, -58), (26, -32)))


def fringed(a, b, c, n=0):
    s = _stem(24, 60, True)
    for x in (-1, 1):
        s += "".join(f"<path d='M{x * 8},2 Q{x * 30},{-26 + i * 5} {x * (46 + i % 3 * 4)},{-34 + i * 8}' stroke='{a}' stroke-width='3' fill='none' stroke-linecap='round'/><path d='M{x * 8},2 Q{x * 30},{-26 + i * 5} {x * (46 + i % 3 * 4)},{-34 + i * 8}' stroke='{dark(a, .28)}' stroke-width='.7' fill='none'/>" for i in range(8)) + _p(f"M0,-2 C{x * 14},-30 {x * 40},-28 {x * 40},-2 C{x * 36},16 {x * 14},14 0,8Z", a, dark(a, .28))
    return s + _p("M-5,-4 C-9,14 -5,30 0,42 C5,30 9,14 5,-4Z", a, dark(a, .28)) + _p("M0,-2 C-12,-10 -10,-30 0,-34 C10,-30 12,-10 0,-2Z", b) + f"<circle cy='2' r='4' fill='{c}'/>"


def crown_bells(a, b, c, n=0):
    s = _stem(-10, 60, False) + "".join(f"<path d='M0,-30 Q{x * .6:.0f},{y - 14} {x},{y}' stroke='{LEAF2}' stroke-width='5' fill='none' stroke-linecap='round'/>" for x, y in ((-30, -48), (-16, -58), (0, -62), (16, -58), (30, -48), (-38, -34), (38, -34)))
    return s + "".join(f"<g transform='translate({x},{y}) scale({k})'>" + _p("M-9,-14 C-18,-4 -16,14 -20,26 Q-10,20 -7,30 Q0,22 7,30 Q10,20 20,26 C16,14 18,-4 9,-14 Q0,-20 -9,-14Z", a) + f"<path d='M-4,-14 V24 M4,-14 V24' stroke='{b}' fill='none'/><path d='M0,24 V35' stroke='{c}' stroke-width='3' stroke-linecap='round'/></g>" for x, y, k in ((-33, -12, .8), (33, -12, .8), (-13, -8, .95), (13, -8, .95)))


def raceme_up(a, b, c, n=0):
    s = f"<path d='M0,58 V-50' stroke='{b}' stroke-width='3.4' stroke-linecap='round'/>"
    for i, (y, k) in enumerate(((30, 1), (14, .95), (-2, .86), (-17, .74), (-31, .6))):
        s += "".join(f"<g transform='translate({x * 17 * k:.0f},{y}) scale({k * .56:.2f}) rotate({i * 23})'>{_ring(5, 30, 27, a, 0, vein=False)}<circle r='6' fill='{c}'/></g>" for x in (-1, 1))
    return s + "".join(f"<circle cx='{x}' cy='{y}' r='4' fill='{b}'/>" for x, y in ((-5, -42), (5, -44), (0, -52)))


def sleeping(a, b, c, n=0):
    s = f"<path d='M-26,-58 Q4,-60 4,-36' stroke='{LEAF2}' stroke-width='3.2' fill='none' stroke-linecap='round'/>" + _p("M-6,-26 C-24,-4 -20,28 2,40 C24,28 30,-4 14,-26 Q4,-34 -6,-26Z", a)
    s += f"<path d='M-4,-24 C-12,0 -4,24 4,38 M4,-28 C10,0 -2,20 0,39 M11,-24 C20,0 10,24 4,38' stroke='{b}' stroke-width='1.8' fill='none'/><path d='M3,38 V56' stroke='{light(a, .3)}' stroke-width='3'/>" + "".join(f"<circle cx='{x}' cy='{y}' r='2.6' fill='{c}'/>" for x, y in ((-2, 50), (8, 50), (0, 57), (7, 57)))
    return s + _p("M-12,-22 L-8,-38 L-1,-28 L4,-42 L9,-28 L17,-38 L20,-22 Q4,-14 -12,-22Z", LEAF, LEAF2)


def angel(a, b, c, n=0):
    s = f"<path d='M-34,-58 Q-4,-62 0,-46' stroke='{LEAF2}' stroke-width='3.2' fill='none' stroke-linecap='round'/>" + _p("M-7,-26 C-8,2 -18,20 -40,36 Q-28,38 -24,50 Q-12,42 0,54 Q12,42 24,50 Q28,38 40,36 C18,20 8,2 7,-26Z", a)
    return s + f"<path d='M-3,-24 C-4,8 -10,28 -24,48 M0,-24 V52 M3,-24 C4,8 10,28 24,48' stroke='{b}' stroke-width='1.6' fill='none'/>" + _p("M-8,-20 C-12,-40 -6,-50 0,-52 C6,-50 12,-40 8,-20 Q0,-14 -8,-20Z", LEAF, LEAF2)


def poker(a, b, c, n=0):
    s = f"<path d='M0,60 V10' stroke='{LEAF2}' stroke-width='4' stroke-linecap='round'/><path d='M0,-60 C8,-42 15,-26 17,-8 H-17 C-15,-26 -8,-42 0,-60Z' fill='{dark(b, .2)}'/>"
    for k in range(8):                                         # buds: a dense red cone
        y, w, m = -55 + k * 6, 1.5 + k * 1.9, 1 + k // 2
        s += "".join(f"<ellipse cx='{(2 * i - m + 1) * w / max(1, m - 1) if m > 1 else 0:.1f}' cy='{y:.1f}' rx='3' ry='4.2' fill='{light(b, .12)}'/>" for i in range(m))
    for k in range(5):                                         # open flowers below
        y, m = -8 + k * 8, 3 + k % 2
        s += "".join(f"<g transform='translate({(2 * i - m + 1) * (5.4 if m > 3 else 6.6):.1f} {y})'>" + "".join(f"<circle cx='{4 * x:.1f}' cy='{4 * z:.1f}' r='2.9' fill='{a}'/>" for x, z in ((0, -1), (.95, -.3), (.6, .8), (-.6, .8), (-.95, -.3))) + f"<circle r='1.7' fill='{c}'/></g>" for i in range(m))
    return s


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
    "white_bat_flower": (bat, "#fbf7fb", "#5b2a63", "#8a6a94"), "black_bat_flower": (bat, "#3d1f36", "#25101f", "#5a3550"), "rafflesia": (rafflesia, "#c23b22", "#f3c9a8", "#5a120c"), "titan_arum": (titan, "#8fae5a", "#7d1f3a", "#e3cf7a"), "elephant_yam": (titan, "#9aa36a", "#6d1f35", "#5a1830"),
    "dragon_arum": (hood, "#7a1636", W, "#2a0d18"), "ghost_orchid": (ghost, "#fdfdf6", "#7f9a6a", "#d9e6a0"), "monkey_orchid": (monkey, "#a8442f", "#f3dcb8", "#fbeedd"), "bee_orchid": (bee, "#e59ac6", "#5a2a18", "#f0c33a"), "naked_man_orchid": (mouths, "#d79ad6", W, "#9a3f8f"), "flying_duck_orchid": (duck, "#8a2f2a", "#6d7a3a", "#c9803a"),
    "egret_orchid": (fringed, "#ffffff", "#cfe3b0", "#b9d27a"), "dove_orchid": (orchid, "#fffdf4", "#f7efdc", "#c9629a"), "swaddled_babies": (tulip, "#fbf3dc", W, Y), "yellow_ladys_slipper": (slipper, "#8a3f2a", "#f7cf2c", "#b98a10"), "foxtail_orchid": (raceme, "#e88fc0", W, "#a8347a"), "vanilla": (orchid, "#dfe8a0", "#f2d977", "#c9a11a"),
    "jade_vine": (raceme, "#3fc0a8", W, "#1f7a70"), "parrots_beak": (flame, "#ee4a22", "#f7932a", "#8a1f10"), "chocolate_cosmos": (daisy, "#5a1a1f", Y, "#2f0d10", 8), "blue_poppy": (poppy, "#4f9be8", "#f2c230", "#8fae4a"), "brahma_kamal": (lotus, "#e6edc0", "#7a3f8a", Y), "neelakurinji": (spike, "#7a78d6", W, "#d6d6ff", 9), "karvi": (bells, "#7d5fc9", W, W),
    "cobra_lily": (hood, "#6f8a4a", W, "#7a2f4a"), "giant_himalayan_lily": (lily, "#fffaf0", "#b5304a", "#d9e6a0"), "hot_lips": (lips, "#dd1c2e", W, Y), "happy_alien": (alien, "#f2a21c", "#a33412", "#ffffff"), "cannonball_tree": (rafflesia, "#ee7f8a", "#fbd0c8", "#f7d977"), "starfish_flower": (star, "#e8cf8a", "#8f2f2a", "#8f2f2a"),
    "pitcher_plant": (pitcher, "#9ab84a", "#b3322e", "#8aa53f"), "trumpet_pitcher": (tubes, "#a9c46a", "#b8364a", "#f3efe6"), "ghost_pipe": (bells, "#fbfbf4", W, "#e6e0d0"), "dutchmans_breeches": (trousers, "#fdfaf4", "#f5c53a", W), "torch_ginger": (bracts, "#e23f63", "#f6d34a", "#ffe9a8"), "beehive_ginger": (cone, "#f2b13a", "#8fb06b", "#c9502a"),
    "shell_ginger": (raceme, "#fbe3e8", W, "#e2563f"), "hanging_heliconia": (claws, "#dd2a2e", "#f8c72e", "#5fa04a"), "desert_pea": (pea, "#d81e2a", "#1d0d10", "#a81420"), "kangaroo_paw": (claws, "#4f9a4a", "#b7d98a", "#c22a2a"), "waratah": (cone, "#c8142e", "#c8142e", "#ff6a7a"), "banksia": (brush, "#e8a02a", W, "#b5601a"), "pincushion_protea": (puff, "#f0702a", "#f79a3a", "#ffd95a"),
    "gymea_lily": (cone, "#b8203a", "#7a1428", "#f07a8a"), "bottlebrush": (brush, "#dc2434", W, "#f8d24a"), "skeleton_flower": (five, "#f6fbfb", "#dfe9a0", "#f2c230", 6), "strawflower": (pompom, "#f3b21c", "#ee7a1a", Y, 18), "red_spider_lily": (spider, "#dc1f36", "#ef6070", "#f2c06a"), "blood_lily": (puff, "#e22c3a", "#f0596a", "#ffd23a"),
    "white_spider_lily": (webbed, "#ffffff", "#9fbf6a", "#f0a01e"), "crinum": (spider, "#fdfaf8", "#c97aa6", "#d98a3a"), "blue_puya": (spike, "#18a08f", W, "#f58a1c", 9), "silversword": (cone_daisy, "#b8c4c0", W, "#7a2340"), "dutchmans_pipe": (pipe, "#e9dcc0", "#7a2438", "#4a0f20"), "hoya": (umbel, "#f7c9d6", W, "#c22a55"), "chenille_plant": (plume, "#d81e44", "#ee4a66", W),
    "candle_bush": (spike, "#f7b91c", W, "#e8860e", 10), "powder_puff": (puff, "#e2203a", "#f0506a", "#ffd9de"), "rangoon_creeper": (umbel, "#e8506f", W, "#fff3e6"), "crown_flower": (star, "#c9a8dc", "#efe3f7", "#7a4a9a"), "ashoka": (umbel, "#f58220", W, "#d8341c", 4), "kadamba": (ball, "#f6b53a", "#f9cf6a", "#fffbe8"), "son_champa": (star, "#f6a83a", "#cfd07a", "#a8822a", 9),
    "nag_kesar": (stamens, "#fffdf6", "#f5c21c", "#e8930e"), "bakul": (star, "#f7efcf", "#e6d29a", "#a8843a", 12), "lantern_flower": (lantern, "#d9d5a0", "#7a3a5a", "#8a3f4a"), "bladderwort": (mouths, "#7a68d6", W, "#f6e07a"), "balsam": (rose, "#ee5f9a", W, Y), "busy_lizzie": (five, "#f2597a", "#ffffff", "#c22a4a"), "sea_poison_tree": (puff, "#f9eef2", "#f2c9d6", "#e2609a"),
    "baobab": (stamens, "#fffdf4", "#f3e3b0", "#d9a83a", 5), "snake_gourd": (threads, "#ffffff", "#e9efc8", "#b9c46a"), "crown_imperial": (crown_bells, "#f06a1c", "#a83a0e", "#f9d34a"), "globe_amaranth": (ball, "#b5359a", "#d25fb8", "#fbe6a0"), "spider_flower": (spider, "#e87ab8", "#d9579f", "#8a4a7a"), "red_hot_poker": (cone, "#e8431c", "#f8c52a", "#ffd95a"),
    "agapanthus": (umbel, "#6a7be0", W, "#dfe5ff"), "persian_buttercup": (rose, "#f5873a", W, G), "poppy_anemone": (poppy, "#d9264a", "#2a1530", "#1d0f22", 6), "freesia": (bells, "#f7c52a", W, W), "rain_lily": (lily, "#f08ab8", "#f08ab8", "#e6efb0"), "flame_vine": (raceme, "#f47a1a", W, "#d9560e"), "blue_trumpet_vine": (funnel, "#8f9fee", "#b9c4f7", "#f7e08a"),
    "mysore_trumpet_vine": (raceme, "#f7c21c", W, "#a8321c"), "jacaranda": (bells, "#8a78dc", W, W), "pink_trumpet_tree": (trumpet, "#f0a3c6", "#d9749f", "#f7d34a"), "copperpod": (raceme_up, "#f9c21a", "#a85a2a", "#e8960e"), "peacock_flower": (branch, "#ee3f1c", "#f9b31c", "#d8241c", 5), "sleeping_hibiscus": (sleeping, "#dd1f33", "#a31224", "#f7d06a"),
    "pagoda_flower": (cone, "#ee5a2a", "#b8361a", "#ffd9a8"), "bleeding_heart_vine": (hearts, "#fbf8f4", "#d8182e", "#d8182e"), "medinilla": (raceme, "#f07fae", W, "#c93f7a"), "yesterday_today_tomorrow": (five, "#8a6ad6", "#ffffff", "#cfc0f2"), "angels_trumpet": (angel, "#fbe9b0", "#f2cf7a", "#c9a84a"), "giant_water_lily": (waterlily, "#f7dbe6", W, "#e8a0b8"),
    "scarlet_sage": (mouths, "#e01f22", W, "#ff7a6a"), "lollipop_plant": (cone, "#f9bf1c", "#e09a0e", "#fffdf2"), "saffron": (saffron, "#9a78d8", "#d8261c", Y), "opium_poppy": (poppy, "#f3dfee", "#7a3f8a", "#9fb77a"), "firecracker_plant": (raceme, "#e2272c", W, "#ff8a6a"),
    "touch_me_not": (puff, "#d96fc0", "#eba6dc", "#fff0fb"), "silk_tree": (puff, "#f07fb0", "#f7a9cb", "#ffe1ee"), "siris": (puff, "#e9efb8", "#f7f6dc", "#b9c46a"), "babool": (puff, "#f6c619", "#fbdc5a", "#fff6c4"),
    "golden_wattle": (raceme_up, "#f8c51c", "#f8c51c", "#fbdc5a"), "drumstick": (branch, "#fbf6de", "#f3e6a6", "#e7b52a"), "agastya": (flame, "#fdf8ee", "#f1e4cf", "#b9c46a"), "ylang_ylang": (spider, "#e9cf3a", "#d8bd2a", "#b5892a"),
    "hari_champa": (star, "#c9cf4a", "#a8b53a", "#8a7a2a", 6), "madhavi_lata": (notched, "#fbf1f1", "#f6d34a", "#e0a92a"), "pomegranate": (trumpet, "#ee3a22", "#c42614", "#f7c21c"), "banana": (bud, "#7d1f3f", "#a83a5a", "#f4e39a"),
    "turmeric": (cone, "#eef3d8", "#c9dba0", "#f6d34a"), "white_ginger_lily": (orchid, "#ffffff", "#f4f0d0", "#e9e2a5"), "kahili_ginger": (spiky, "#f7cf3a", "#e23a1c", "#fff0b0"), "crepe_ginger": (funnel, "#ffffff", "#f3efe2", "#f2c314"),
    "parrot_heliconia": (bird, "#f26a1c", "#f7a62a", "#2f4a2a"), "shrimp_plant": (cone, "#d9744f", "#b9523a", "#ffffff"), "brazilian_plume": (plume, "#f07fae", "#f7b3cd", "#ffffff"), "firespike": (raceme_up, "#e01f2a", "#b8141f", "#ff6a5a"),
    "philippine_violet": (funnel, "#9a7ad6", "#c3aeea", "#ffffff"), "vajradanti": (funnel, "#f6b81c", "#fbd25a", "#e8960e"), "black_eyed_susan_vine": (five, "#f79a1c", "#2a1016", "#2a1016"), "kings_mantle": (funnel, "#5a35b0", "#7a55cc", "#f7c52a"),
    "coral_vine": (raceme, "#ef5f97", "#ef5f97", "#f9b3cc"), "golden_dewdrop": (raceme, "#6a6fdc", "#6a6fdc", "#e9ebff"), "chinese_hat": (funnel, "#e2562a", "#f08a4a", "#a82a1a"), "blue_butterfly_bush": (orchid, "#a9c1f2", "#4452c0", "#6a78d6"),
    "hill_glory_bower": (umbel, "#fffaf8", "#d9435a", "#c22a55"), "pentas": (umbel, "#e8375f", "#f9a8bd", "#ffffff", 5), "mussaenda": (bracts3, "#e2374a", "#fff6d8", "#c2182b"), "peregrina": (five, "#e0263c", "#a5142a", "#f7a21b"),
    "mexican_heather": (cloud, "#b06ad6", "#c98ae6", "#ffffff"), "cigar_plant": (bells, "#ee4a1c", "#2a1a1a", "#ffffff"), "yellow_alder": (poppy, "#fbd22a", "#e8a80e", "#f2b400", 5), "tridax": (daisy, "#fbf6dc", "#f2c21c", "#e8a80e", 5),
    "ageratum": (ball, "#8a93e2", "#b3b9f2", "#eef0ff"), "pink_shower": (branch, "#f08bb0", "#ffffff", "#f2c21c", 5), "african_tulip_tree": (trumpet, "#ee4a16", "#f9b72a", "#8a2a10"), "sausage_tree": (crown_bells, "#7a1a28", "#5a1018", "#e9c86a"),
    "akash_neem": (bells, "#fffdf6", "#f3ecd8", "#f6d98a"), "rain_tree": (puff, "#f49ab4", "#ffffff", "#f9dce4"), "karanj": (raceme, "#e6cdea", "#e6cdea", "#8a4a5a"), "silk_floss_tree": (pinwheel, "#ee7fb0", "#fff3c4", "#8a2a4a"),
    "buttercup_tree": (poppy, "#fbc81c", "#e8960e", "#e07a0e", 5), "elephant_apple": (poppy, "#ffffff", "#f2c21c", "#f7e08a", 5), "smithia": (pea, "#f9cc1f", "#d9421c", "#fbe27a"), "habenaria": (fringed, "#fbfdf4", "#cfe3b0", "#b9d27a"),
    "dragon_fruit": (cactus, "#fffff8", "#cfe08a", "#f2c94a"), "hedge_cactus": (cactus, "#ffffff", "#e9c9b8", "#f2dc7a"), "orchid_cactus": (cactus, "#e8264f", "#f58a5a", "#ffe9b0"), "prickly_pear": (poppy, "#f8c81f", "#e8960e", "#8fae4a", 8),
    "hedgehog_cactus": (cactus, "#e2388f", "#f29ac8", "#8fd05a"), "sea_urchin_cactus": (cactus, "#fdeef4", "#f3b0cc", "#f5dc7a"), "pincushion_cactus": (cactus, "#e85fa6", "#f3a3cd", "#fff3c4"), "saguaro": (cactus, "#fffdf4", "#e6efc8", "#f2c33a"),
    "living_stones": (daisy, "#f8d02a", "#fbe48a", "#e8a80e", 30), "ice_plant": (daisy, "#e0389a", "#f7b3dc", "#fff3c4", 30), "sour_fig": (daisy, "#f6df6a", "#fbefae", "#e8b02a", 34), "aloe": (cone, "#f27a2a", "#f7b23a", "#fbe08a"),
    "stonecrop": (umbel, "#e06a9f", "#f3b0cc", "#c93f7a", 5), "houseleek": (star, "#d9648f", "#f6c3d4", "#8f2f55", 12), "jade_plant": (umbel, "#fff6f8", "#f0a3bd", "#e06a9f", 5), "hydnora": (rafflesia, "#e8743f", "#f3d0b0", "#7a3a24", 3),
    "snow_plant": (cone, "#dc1f2a", "#b3121d", "#ff6a5a"), "sundew": (five, "#f3a9cb", "#d9468f", "#f7f3b0"), "venus_flytrap": (five, "#ffffff", "#a9c98a", "#f2e29a"), "butterwort": (mouths, "#8a63d0", "#ffffff", "#d9c8f5"),
    "himalayan_balsam": (mouths, "#e07ab8", "#fbe3f0", "#b8468a"), "parrot_flower": (bird, "#a86ad0", "#d9304a", "#7faf4a"), "parrot_impatiens": (claws, "#e02a24", "#f7c52a", "#8fae4a"), "snail_vine": (pea, "#b79adf", "#f8f0d8", "#e9d9f7"),
    "devils_hand_tree": (spider, "#d81f26", "#8a1a1f", "#f2c33a"), "bucket_orchid": (slipper, "#e9c24a", "#d98a2a", "#8a3a1f"), "masdevallia": (lily, "#f0551f", "#f0551f", "#8a2fae", 3), "stanhopea": (orchid, "#f6e3a0", "#8a2a2a", "#f2c33a"),
    "bulbophyllum": (spider, "#d9a03a", "#a8323a", "#7a1f3a"), "dancing_lady_orchid": (orchid, "#a8642a", "#fbd01f", "#8a3a1f"), "pansy_orchid": (orchid, "#fbe3ec", "#c22a5a", "#f2c33a"), "zygopetalum": (orchid, "#8f9a4a", "#6a4fc4", "#ffffff"),
    "pink_ladys_slipper": (slipper, "#8a5a3a", "#ea8fb4", "#c9527f"), "fairy_slipper": (slipper, "#dc5fa8", "#fbe9f2", "#9a3f7a"), "caladenia": (spider, "#f3ead0", "#c9565a", "#8a2030"), "sun_orchid": (star, "#5a7fe0", "#8fa9f0", "#f7e08a", 6),
    "lady_orchid": (monkey, "#7a2a4a", "#f3cfe0", "#c25a8f"), "pyramidal_orchid": (cone, "#d9408f", "#c02f7c", "#f7b3d4"), "marsh_orchid": (spike, "#c25fb0", "#f3cfea", "#8a2f7a", 9), "bamboo_orchid": (orchid, "#f0c6e2", "#a83a9a", "#f7d34a"),
    "ground_orchid": (orchid, "#c94fb0", "#8a2a86", "#f7d34a"), "nuns_orchid": (orchid, "#a8602f", "#c23f86", "#ffffff"), "pleione": (orchid, "#e08fce", "#fbe9f4", "#c2402a"), "coelogyne": (orchid, "#ffffff", "#fdf6e3", "#f2b51c"),
    "cockleshell_orchid": (claws, "#6a2a5a", "#c9d98a", "#f7f3d4"), "brassavola": (orchid, "#e3ecc0", "#ffffff", "#b9d27a"), "darwins_orchid": (star, "#fffef8", "#eef0d0", "#b9d27a", 6), "crucifix_orchid": (umbel, "#ee4a1c", "#f9c52a", "#f9c52a", 5),
    "red_disa": (orchid, "#e0262a", "#f6b0a0", "#f7c23a"), "catasetum": (orchid, "#a9b84a", "#7a2a2a", "#f2e29a"), "spider_orchid": (spider, "#c9c84a", "#8a4a24", "#f7f3c4"), "lycaste": (orchid, "#fbe6ee", "#c9467f", "#f2c33a"),
    "hepatica": (star, "#6a7be0", "#e9ecff", "#f7f7ff", 8), "pasqueflower": (star, "#7a4fc0", "#f7c52a", "#f2a91c", 6), "trillium": (iris, "#ffffff", "#eef3dd", "#f2c33a"), "bloodroot": (star, "#ffffff", "#f6d34a", "#e8a80e", 10),
    "skunk_cabbage": (hood, "#f7d51f", "#ffffff", "#a9b84a"), "lords_and_ladies": (hood, "#cfdda0", "#ffffff", "#6a2a45"), "camas": (star, "#5a5fd0", "#a9acf0", "#f7d34a", 6), "shooting_star": (turkscap, "#e98ac4", "#8a2a5a", "#f7d34a", 5),
    "indian_paintbrush": (plume, "#ee3a24", "#f58a2a", "#b8d07a"), "penstemon": (mouths, "#8a5fd0", "#ffffff", "#e6d9fb"), "monkeyflower": (mouths, "#f9cf1f", "#fbe27a", "#c2402a"), "mariposa_lily": (iris, "#f0d9f2", "#8a2a4a", "#f2c33a"),
    "trout_lily": (turkscap, "#f9cf1f", "#a85a1c", "#c2612a", 6), "foxtail_lily": (spike, "#f8b45a", "#fff0d0", "#e8862a", 12), "ornamental_onion": (ball, "#9a5fd0", "#c9a3ec", "#f3e6ff"), "ramsons": (umbel, "#ffffff", "#d9e6b0", "#b9d27a", 6),
    "star_of_bethlehem": (star, "#ffffff", "#c9dca0", "#f2dc7a", 6), "squill": (bells, "#3f5fe0", "#8fa3f5", "#2a3fa8"), "glory_of_the_snow": (star, "#7a86ea", "#ffffff", "#ffffff", 6), "winter_aconite": (waterlily, "#fbd21f", "#8fae4a", "#e8a80e"),
    "lewisia": (star, "#ee7fae", "#ffe3ee", "#f7d34a", 9), "foamflower": (raceme_up, "#fff8f4", "#ffe6e0", "#f0a36a"), "goats_beard": (plume, "#fbf6e3", "#f0e6c0", "#d9e6b0"), "meadowsweet": (cloud, "#fbf4dc", "#f3e7bd", "#e9d99a"),
    "spirea": (umbel, "#e56aa0", "#f7bcd3", "#c93f7a", 5), "queen_annes_lace": (cloud, "#ffffff", "#f3f6ee", "#7a1f3a"), "yarrow": (umbel, "#fdfaf4", "#f3eed9", "#e9d99a", 5), "tansy": (umbel, "#f7c51c", "#e8a80e", "#fbe27a", 6),
    "chamomile": (daisy, "#ffffff", "#f7c51c", "#f2b10e", 14), "english_daisy": (daisy, "#ffffff", "#f7c51c", "#f3a9c4", 30), "chicory": (daisy, "#5f86e6", "#8fa9f0", "#3f5fc0", 18), "goldenrod": (plume, "#f6bd1a", "#e39a0e", "#fbe27a"),
    "joe_pye_weed": (cloud, "#cf86ae", "#e6b3cd", "#f3dbe7"), "milkweed": (ball, "#d99ab8", "#efc6d6", "#a8507a"), "tropical_milkweed": (umbel, "#e8421c", "#f9c52a", "#f9c52a", 5), "fireweed": (spike, "#dc4fa4", "#f7b3dc", "#8a2a6a", 9),
    "evening_primrose": (poppy, "#fbe04a", "#c9d27a", "#f2b40e", 4), "red_clover": (ball, "#cf5a96", "#e99ac0", "#f9dcea"), "white_clover": (ball, "#fdfdf6", "#eef0dd", "#d9c9a0"), "birdsfoot_trefoil": (umbel, "#f8c81c", "#e8601c", "#fbe27a", 4),
    "tufted_vetch": (raceme_up, "#6f5fd6", "#a99ceb", "#d9d2fa"), "gorse": (branch, "#f9c61a", "#e8a20e", "#c98a0e", 4), "broom": (branch, "#f9cc1c", "#d9481c", "#e8a20e", 4), "heather": (spike, "#b55fb0", "#dba3d8", "#f3dcf2", 10),
    "mountain_laurel": (umbel, "#fbe3ec", "#d9476f", "#c22a55", 5), "butterfly_bush": (cone, "#9a6ad6", "#7f4fc0", "#f5a62a"), "forsythia": (branch, "#fbd01c", "#f2b40e", "#d99a0e", 4), "dogwood": (notched, "#fffdf8", "#c9d27a", "#b9c46a", 4),
    "redbud": (branch, "#dc5fae", "#f0a3d4", "#a82f7c", 4), "horse_chestnut": (cone, "#fffaf2", "#f3c0c8", "#f2b52a"), "black_locust": (raceme, "#ffffff", "#f6f8e4", "#d9e07a"), "laburnum": (raceme, "#f9cd1c", "#fbe27a", "#b87a0e"),
    "tulip_tree": (tulip, "#c9d27a", "#f08a2a", "#f2dc7a"), "witch_hazel": (spider, "#f5b81c", "#e8860e", "#8a2a1f"), "mock_orange": (notched, "#ffffff", "#f7d34a", "#f2b51c", 4), "weigela": (funnel, "#e0608f", "#f3a3c0", "#fff0f5"),
    "honeysuckle": (spider, "#f6e3b0", "#e58fa0", "#f2c33a"), "guelder_rose": (umbel, "#ffffff", "#eef0d0", "#d9e07a", 6), "elder": (umbel, "#fdf9e8", "#f3e7bd", "#f2dc7a", 5), "hawthorn": (branch, "#ffffff", "#f3a9b8", "#e0708f", 5),
    "apple_blossom": (branch, "#fdeef3", "#f2a3bd", "#f2c33a", 5), "flowering_quince": (branch, "#e8393a", "#f7c52a", "#f7c52a", 5), "orange_blossom": (star, "#fffef8", "#f6e7c8", "#f2b51c", 5), "rockrose": (poppy, "#f3b3d4", "#8a1f4a", "#f2b51c", 5),
    "st_johns_wort": (star, "#f9c91c", "#fbe27a", "#e8960e", 5), "strawberry": (notched, "#ffffff", "#f7cf2a", "#e8a80e", 5), "aubrieta": (umbel, "#8a56cf", "#c9a9f0", "#f7e08a", 4), "candytuft": (umbel, "#ffffff", "#eef0dd", "#d9e07a", 4),
    "honesty": (umbel, "#b04fb8", "#dba3df", "#f7e8f9", 4), "stock": (spike, "#e07ac0", "#ffffff", "#f3d4ea", 8), "sweet_alyssum": (cloud, "#ffffff", "#f3f3f3", "#e9e2b0"), "statice": (raceme_up, "#6a4fc4", "#8f7ae0", "#ffffff"),
    "thrift": (ball, "#e98ab4", "#f6bcd4", "#fdeaf1"), "red_campion": (notched, "#e2559a", "#ffffff", "#fbe0ee", 5), "ragged_robin": (spider, "#ea6fae", "#f7b6d6", "#c23f86"), "soapwort": (notched, "#f7c6da", "#ffffff", "#d9e6b0", 5),
    "speedwell": (notched, "#4f7fe6", "#ffffff", "#ffffff", 4), "self_heal": (cone, "#6a3f7a", "#4a2a5a", "#a98ae0"), "rosemary": (orchid, "#a9b8ee", "#8795dc", "#5a6ac0"), "mexican_bush_sage": (raceme_up, "#8a4fc0", "#6a3aa0", "#ffffff"),
    "obedient_plant": (mouths, "#e07ac4", "#fbe3f4", "#b04f9a"), "cardinal_flower": (raceme_up, "#d9141f", "#a80f18", "#ff6a5a"), "lobelia": (cloud, "#3450d8", "#6a83ee", "#ffffff"), "verbena": (umbel, "#8f5fcf", "#c3a3ec", "#e9dcfa", 5),
    "borage": (star, "#3f6fe0", "#ffffff", "#1c1530", 5), "comfrey": (bells, "#9a5fb8", "#c79ad8", "#f3e3f7"), "vipers_bugloss": (raceme_up, "#3f5fe0", "#e07ab8", "#e0394a"), "tower_of_jewels": (cone, "#d9384a", "#b3243a", "#f7a3ae"),
    "lungwort": (umbel, "#5f6fe0", "#e889b8", "#ffffff", 5), "jacobs_ladder": (five, "#7a86e2", "#ffffff", "#f2b51c"), "virginia_bluebells": (bells, "#6a8fee", "#e8a3cc", "#cfdcff"), "teasel": (thistle, "#b59adf", "#7f9a5a", "#d9c8f5"),
    "acanthus": (mouths, "#8a5a8f", "#fbf3f7", "#c9a3cc"), "hosta": (bells, "#b7a0e2", "#d9cbf3", "#ffffff"), "yucca": (raceme_up, "#fbf8ea", "#eee8cf", "#d9e0b0"), "pineapple_lily": (cone, "#d3e0a0", "#8fae5a", "#5f8f3a"),
    "crocosmia": (raceme_up, "#f05a1c", "#d93a12", "#f9b72a"), "tiger_flower": (iris, "#ee3f24", "#f7c52a", "#8a1f1a"), "african_iris": (iris, "#ffffff", "#a98ae0", "#f2b51c"), "spring_starflower": (star, "#b3c0f2", "#6f7fd8", "#f2c33a", 6),
    "belladonna_lily": (lily, "#f3a0c4", "#d95f94", "#f7ecc0"), "jacobean_lily": (spider, "#c8141f", "#8f0f18", "#f2c33a"), "clivia": (umbel, "#f0661c", "#f9d34a", "#f9d34a", 6), "cape_honeysuckle": (raceme_up, "#f05f1c", "#d9430e", "#f9b72a"),
    "water_snowflake": (fringed, "#ffffff", "#f7d34a", "#f2b51c"), "yellow_water_lily": (waterlily, "#f8cf1c", "#c9d27a", "#e8a80e"), "pickerelweed": (spike, "#7a72dc", "#b9b3f3", "#f7d34a", 9), "flowering_rush": (umbel, "#f0a9c4", "#fbe0ea", "#a8324a", 6),
    "marsh_marigold": (five, "#f9cb14", "#e8a80e", "#f2b50e"), "grass_of_parnassus": (five, "#ffffff", "#a9c98a", "#f2d34a"), "drumstick_primrose": (ball, "#9a7ae0", "#c9b3f2", "#f7e08a"), "grevillea": (brush, "#e8453a", "#f7a23a", "#f9cf6a"),
    "hakea": (spiky, "#d9264a", "#fff3dc", "#a8142f"), "flowering_gum": (puff, "#e8301f", "#f56a3a", "#f7d36a"), "flannel_flower": (star_felt, "#fbfaf0", "#dfe5cf", "#a9b89a", 10), "cotton": (trumpet, "#fbf3cf", "#f0b3c4", "#f2c33a"),
    "okra": (trumpet, "#f7e58a", "#7a1a2a", "#f2c33a"), "cotton_rose": (rose, "#f5a3bf", "#ffffff", "#f7d34a"), "rose_of_sharon": (trumpet, "#b98ae0", "#8f1f4a", "#f7e9c0"), "coral_hibiscus": (fringed, "#e23a45", "#f58a8a", "#f2c33a"),
    "chalice_vine": (trumpet, "#f7c21c", "#7a3a1f", "#f2dc7a"), "coffee": (branch, "#ffffff", "#f3f0dc", "#e9dca0", 5), "pumpkin": (star, "#f9a81c", "#e8800e", "#f7d34a", 5), "caper": (stamens, "#ffffff", "#b58ae0", "#8a5fc0", 4),
    "hyacinth_bean": (raceme_up, "#b55fd0", "#7a2f8a", "#f0d3f7"), "zebra_plant": (cone, "#f7b91c", "#e8960e", "#fbe27a"), "gloxinia": (trumpet, "#7a35b8", "#ffffff", "#f3e3f7"), "lipstick_plant": (claws, "#de1f2c", "#5a1626", "#f7c23a"),
    "goldfish_plant": (bird, "#f0581c", "#f9b72a", "#5f8f3a"), "urn_plant": (bracts, "#ee7fae", "#6a5fd6", "#f7c6da"), "bells_of_ireland": (mouths, "#8fc46a", "#ffffff", "#c9e6a9"), "love_lies_bleeding": (raceme, "#a8143a", "#a8143a", "#d9486a"),
    "billy_buttons": (ball, "#f7c21c", "#fbdc5a", "#fff3b0"), "blazing_star": (brush, "#a84fc0", "#d29ae0", "#f3d9f8"), "sneezeweed": (cone_daisy, "#f2a81c", "#ffffff", "#8a5a14", 12), "mexican_hat": (cone_daisy, "#a8321c", "#f7c21c", "#5a3a24", 6),
    "cineraria": (daisy, "#5a4fd6", "#ffffff", "#3a1f5a", 12), "swan_river_daisy": (daisy, "#8a7ae6", "#f7c51c", "#3a2a5a", 16), "china_aster": (pompom, "#a85fd6", "#d9b3f2", "#f7d34a", 18), "stokes_aster": (daisy, "#8f8fe6", "#dcd9fb", "#c9c3f5", 20),
    "salsify": (star, "#8a4a8f", "#c98acc", "#f2c33a", 12), "orange_hawkweed": (daisy, "#f0561c", "#f9a31c", "#f7c23a", 22), "milk_thistle": (thistle, "#b04fb8", "#6f9a5a", "#e3b3e6"), "safflower": (thistle, "#f28a1c", "#6f9a4a", "#f9c52a"),
    "princess_flower": (five, "#6a2fb8", "#a87ae0", "#3a1470"), "melastoma": (five, "#d06ac8", "#f2c33a", "#7a2a7a"), "petrea": (raceme, "#9a93e6", "#9a93e6", "#4f3fae"), "stephanotis": (umbel, "#ffffff", "#eef3dd", "#d9e6b0", 5),
    "mandevilla": (pinwheel, "#e2304f", "#f9c52a", "#f9c52a"), "star_jasmine": (pinwheel, "#ffffff", "#f3f0d9", "#f2d34a"), "wrightia": (pinwheel, "#ffffff", "#f3f3ea", "#e9e2a5"), "golden_trumpet_tree": (trumpet, "#f9bf1c", "#c2501a", "#fbe27a"),
    "rose_of_venezuela": (puff, "#df2222", "#f0502f", "#f7c23a"), "pride_of_burma": (raceme, "#e2263a", "#f7c52a", "#f9dc7a"), "firebush": (raceme_up, "#ee4f1c", "#c9331a", "#f9a72a"), "franklin_tree": (five, "#ffffff", "#f7c21c", "#f2b10e"),
    "handkerchief_tree": (calla, "#fffef6", "#f3f0dc", "#6a2f3a"), "noble_rhubarb": (cone, "#f3efc0", "#dcd68f", "#c9554a"), "chilean_bellflower": (bell, "#d9244f", "#f7a3b8", "#f2dc7a"), "cup_and_saucer_vine": (bell, "#7a4fb0", "#a9c98a", "#f2e29a"),
    "cypress_vine": (star, "#e01a2c", "#b8101f", "#ffffff", 5), "moonflower": (funnel, "#ffffff", "#f3f6ea", "#d9e6b0"), "bindweed": (funnel, "#f9d3e0", "#ffffff", "#f7e58a"), "tulsi": (raceme_up, "#b48acc", "#8a5f9a", "#f3e3f7"),
    "bear_grass": (cone, "#fdfbf0", "#efe9cf", "#f7efc0"), "purple_loosestrife": (raceme_up, "#c23fa0", "#a02f86", "#f0a9dc"), "dayflower": (orchid, "#2f5fe6", "#ffffff", "#f7c21c"), "spiderwort": (iris, "#6a4fd6", "#a994f0", "#f7c21c"),
    "pink_sorrel": (five, "#e58ac4", "#d9e6b0", "#b04f8f"), "phacelia": (spiky, "#8a86e0", "#c3c0f5", "#5a55b8"), "baby_blue_eyes": (five, "#6fa8f0", "#ffffff", "#2a3f8a"), "clarkia": (poppy, "#ee7fb4", "#c21e5a", "#fbe3ee", 4),
    "flax": (five, "#8fb3f2", "#4a6fd0", "#f3f7ff"), "butterfly_flower": (orchid, "#ee7fb8", "#f7d34a", "#8a1f5a"), "nemesia": (mouths, "#f2703a", "#fbe27a", "#e23a5a"), "wishbone_flower": (mouths, "#5a3fc0", "#cfd6fb", "#f7d34a"),
    "angelonia": (raceme_up, "#9a5fd6", "#9a5fd6", "#f3e3fb"), "fan_flower": (shuttle, "#7a6fe0", "#ffffff", "#f7d34a"), "prickly_poppy": (poppy, "#f9d01c", "#a8b84a", "#f2b10e", 6), "lesser_celandine": (daisy, "#fbd21c", "#e8b80e", "#c9a21a", 10),
    "pimpernel": (five, "#ee5a2f", "#a82a6a", "#a82a6a"), "sweet_violet": (orchid, "#5a35b0", "#4a2a9a", "#ffffff"), "mullein": (spike, "#f9d42a", "#fbe58a", "#e8800e", 8), "toadflax": (mouths, "#f7e06a", "#f28a1c", "#fbf0b0"),
    # 55 more rare flowers
    "kokio": (pinwheel, "#d9301f", "#a81f16", "#f2b33a"), "eurasian_ghost_orchid": (ghost, "#f6ecc9", "#d9a7a0", "#e7a9bd"), "blushing_bride": (lotus, "#fdf4f4", "#f2b9c6", "#e58aa4"),
    "red_vanda": (raceme, "#e0301f", "#f0701f", "#f7c23a"), "butterfly_orchid": (orchid, "#b5541c", "#f6c52a", "#8a3414"), "cobra_plant": (pitcher, "#9bbf4e", "#b3322e", "#d9c95a"),
    "ramonda": (five, "#8c6fd6", "#f2a91c", "#f7d34a"), "turquoise_ixia": (star, "#4fc3ad", "#3a1440", "#f2d34a", 6), "peacock_moraea": (iris, "#b9a2e6", "#1f7f8f", "#f2c33a"),
    "paintbrush_lily": (tulip, "#d9251f", "#e8452f", "#f7c52a"), "lifesaver_plant": (rafflesia, "#e3c163", "#a3222a", "#7a1420"), "kaka_beak": (flame, "#dd2a22", "#f0564a", "#8f1518"),
    "chilean_firebush": (spiky, "#e2321c", "#f0642a", "#f9c33a"), "red_jade_vine": (raceme, "#ea3b1c", "#f0642a", "#b3240f"), "napoleons_hat": (crown, "#f3d9a6", "#a8323a", "#7a1f2a"),
    "hammer_orchid": (duck, "#6a1f2a", "#8f9a4a", "#a8503a"), "greenhood": (hood, "#a9c77a", W, "#7a4a2a"), "helmet_orchid": (hood, "#6a1f3a", "#f3e3ea", "#3a0f20"),
    "dead_horse_arum": (hood, "#b5616b", "#f0c9c3", "#6a2a35"), "himalayan_mayapple": (tulip, "#f7d3df", W, "#f2c33a"), "himalayan_paris": (star, "#8fb356", "#d9c93a", "#6a2a5a"),
    "amazon_lily": (star, W, "#d9e6a0", "#f2c33a", 6), "fairy_lantern": (lantern, "#f2a24a", "#c9502a", "#f7dd9a"), "lousewort": (mouths, "#d9619f", W, "#a8336f"),
    "bomarea": (crown_bells, "#ee6a2a", "#f7b53a", "#7a2a1a"), "devils_claw": (spiky, "#c9a6e0", "#4a1f6a", "#e9d9f3"), "snowbell": (bells, "#8a70d6", "#b9a6ec", "#f3ecff"),
    "tiger_orchid": (orchid, "#e9c23a", "#7a3414", "#f7e9b0"), "fire_lily": (lily, "#e2341f", "#e2341f", "#f7c52a"), "cardwell_lily": (umbel, W, "#f7ecb0", "#f2c33a", 5),
    "uncarina": (trumpet, "#f8c21c", "#e9a80e", "#5a1a3a"), "hoodia": (notched, "#d99a86", "#a8574a", "#6a2a24"), "hedgehog_lily": (puff, W, "#f3dfe6", "#e2c23a"),
    "harlequin_flower": (star, "#ee4a2a", "#f7cf2c", "#2a1016", 6), "cape_cowslip": (bells, "#f7b81c", "#e2412a", "#5fa04a"), "incarvillea": (trumpet, "#e0569a", "#c23a80", "#f7d34a"),
    "wild_ginger": (tulip, "#6a2a35", "#d9b8a8", "#3a1018"), "glaucidium": (poppy, "#c9a9e2", "#f2c33a", "#8fae4a"), "brunsvigia": (umbel, "#ee6f97", "#d9306a", "#f7d34a", 6),
    "donkey_orchid": (orchid, "#f7c52a", "#8a3f1c", "#d9861c"), "rats_tail": (mouths, "#d9232a", "#f7e27a", "#8f1420"), "bearded_orchid": (bee, "#a9b86a", "#a8263f", "#5a2a18"),
    "tongue_orchid": (flame, "#c9412a", "#e8923a", "#7a1f1a"), "kovachii": (slipper, "#d63fa0", "#8f1f6a", "#f7e9f3"), "gold_of_kinabalu": (slipper, "#e9d9a0", "#8a2f22", "#f3ead0"),
    "chilean_blue_crocus": (star, "#2457d6", W, "#f3f6ff", 6), "cabbage_on_a_stick": (star, "#f7ec9a", "#dfe08a", "#f2c33a"), "nesocodon": (bell, "#b9c4ee", "#8f9ad9", "#d3202a"),
    "queen_of_andes": (spike, "#eef0cf", "#9aa86a", "#f0b43a", 13), "darth_vader": (pipe, "#7a1626", "#f3e6dc", "#3a0a14"), "medusa_orchid": (threads, "#fbf7e6", "#efe3b8", "#d9a83a"),
    "dancing_girls": (trousers, "#fdf3f7", "#f3c6d9", "#f2d34a"), "poker_primrose": (poker, "#a67be0", "#d9264a", "#f7e9ff"), "candy_cane_sorrel": (pinwheel, W, "#e0304a", "#f7d34a"),
    "mirror_orchid": (bee, "#a9b86a", "#3a5fc9", "#6a2a1a"),
}


def glyph(fid, size=96, stem=True, cls="gl"):
    """the drawing for one flower as an <svg> string"""
    f, a, b, c, *n = SPEC.get(fid, (five, "#e78bc6", "#c2185b", W))
    body = f(a, b, c, *n) if n else f(a, b, c)
    return f"<svg class='{cls}' viewBox='-62 -62 124 124' width='{size}' height='{size}' aria-hidden='true'>{body}</svg>"


def main_colour(fid):
    return SPEC.get(fid, (None, "#d61f7c"))[1]
