"""
Ways to spoil a flower photo. Used twice:
  random_view()  makes training pictures, so the network learns that colour is a poor clue and shape is a good one
  damage()       makes the fixed test pictures for the damage test
All pictures are RGB uint8 arrays.
"""
import cv2
import numpy as np

SIZE = 224
KINDS = {"clean": "Normal photo", "yellow": "Petals painted yellow", "blue": "Petals painted blue", "hue": "All colours turned", "gray": "Black and white", "negative": "Negative",
         "upside_down": "Upside down", "rot90": "Turned on its side", "bad_crop": "Only a third of the photo left", "small": "Flower small in the frame",
         "whatsapp": "Blurred and heavily compressed", "dark": "Very dark", "ink": "Petals nearly black"}


def centre(im, s=SIZE, pct=0.95):
    h, w = im.shape[:2]
    k = round(s / pct) / min(h, w)
    im = cv2.resize(im, (max(s, round(w * k)), max(s, round(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    h, w = im.shape[:2]
    y, x = (h - s) // 2, (w - s) // 2
    return im[y:y + s, x:x + s]


def random_crop(im, r, lo=.35, hi=1.0, shape=(.75, 1.33), s=SIZE):
    """cut out a random part that holds lo..hi of the photo"""
    h, w = im.shape[:2]
    for _ in range(8):
        area, a = h * w * r.uniform(lo, hi), np.exp(r.uniform(np.log(shape[0]), np.log(shape[1])))
        cw, ch = int(round((area * a) ** .5)), int(round((area / a) ** .5))
        if 0 < cw <= w and 0 < ch <= h:
            x, y = r.randint(0, w - cw + 1), r.randint(0, h - ch + 1)
            c = im[y:y + ch, x:x + cw]
            break
    else:
        k = min(h, w)
        c = im[(h - k) // 2:(h - k) // 2 + k, (w - k) // 2:(w - k) // 2 + k]
    return cv2.resize(c, (s, s), interpolation=cv2.INTER_AREA if c.shape[0] > s else cv2.INTER_CUBIC)


def small_in_frame(im, r, part, s=SIZE, background=None):
    """the whole photo pasted small into a bigger frame, as if nobody cropped it"""
    h, w = im.shape[:2]
    k = s * part / max(h, w)
    q = cv2.resize(im, (max(8, int(w * k)), max(8, int(h * k))), interpolation=cv2.INTER_AREA)
    if background is not None:
        out = cv2.resize(background, (s, s), interpolation=cv2.INTER_AREA).copy()
    else:
        t = r.randint(4)
        if t == 0:
            out = np.full((s, s, 3), r.randint(0, 256, 3), np.uint8)
        elif t == 1:
            out = cv2.GaussianBlur(cv2.resize(im, (s, s), interpolation=cv2.INTER_AREA), (0, 0), 9)
        elif t == 2:
            out = np.full((s, s, 3), r.choice([0, 255]), np.uint8)
        else:
            out = cv2.resize(im[:max(8, h // 5), :max(8, w // 5)], (s, s), interpolation=cv2.INTER_CUBIC)
    y, x = r.randint(0, s - q.shape[0] + 1), r.randint(0, s - q.shape[1] + 1)
    out[y:y + q.shape[0], x:x + q.shape[1]] = q
    return out


def turn_colours(im, deg):
    """turn every colour round the colour wheel"""
    h = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
    h[..., 0] = cv2.LUT(h[..., 0], ((np.arange(256) + int(deg / 2)) % 180).astype(np.uint8))
    return cv2.cvtColor(h, cv2.COLOR_HSV2RGB)


def paint(im, deg, strength=1.0):
    """give everything that is not green leaf one new colour; light and shade stay"""
    h = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
    leaf = ((h[..., 0] > 32) & (h[..., 0] < 90) & (h[..., 1] > 45)).astype(np.uint8) * 255
    leaf = cv2.GaussianBlur(leaf, (0, 0), 2).astype(np.float32)[..., None] / 255
    n = h.copy()
    n[..., 0] = int(deg / 2) % 180
    n[..., 1] = np.clip(np.maximum(h[..., 1].astype(np.float32), 120) * strength, 0, 255).astype(np.uint8)
    n = cv2.cvtColor(n, cv2.COLOR_HSV2RGB).astype(np.float32)
    return (im * leaf + n * (1 - leaf)).astype(np.uint8)


def ink(im, deg, depth=.33, heart=True):
    """a nearly black flower: one deep colour with a silky shine. Green leaves stay, and the yellow heart can stay too"""
    h = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
    hue, sat, val = cv2.split(h)
    keep = (hue > 32) & (hue < 90) & (sat > 45)
    if heart:
        keep |= (hue > 14) & (hue <= 32) & (sat > 70) & (val > 110)
    keep = cv2.GaussianBlur(keep.astype(np.uint8) * 255, (0, 0), 2).astype(np.float32)[..., None] / 255
    v = val.astype(np.float32)
    lo, hi = np.percentile(v, (3, 97))
    t = np.clip((v - lo) / max(20, hi - lo), 0, 1)
    n = h.copy()
    n[..., 0] = int(deg / 2) % 180
    n[..., 1] = np.clip(225 - 90 * t ** 3, 0, 255).astype(np.uint8)
    n[..., 2] = np.clip(14 + 255 * depth * (.25 * t + .75 * t ** 2) + 300 * np.clip(t - .88, 0, 1), 0, 255).astype(np.uint8)
    n = cv2.cvtColor(n, cv2.COLOR_HSV2RGB).astype(np.float32)
    return (im * keep + n * (1 - keep)).astype(np.uint8)


def neon(im, deg):
    """a pale flower in cold light on a dark ground, as pictures made by computers often show it"""
    h = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
    v = h[..., 2].astype(np.float32) / 255
    g = cv2.GaussianBlur(v, (0, 0), 7)
    h[..., 0] = int(deg / 2) % 180
    h[..., 1] = np.clip(60 + 120 * (1 - v), 0, 255).astype(np.uint8)
    h[..., 2] = np.clip(255 * (.75 * v ** 1.5 + .35 * g ** 1.5), 0, 255).astype(np.uint8)
    return cv2.cvtColor(h, cv2.COLOR_HSV2RGB)


def gray(im):
    return cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)


def jitter(im, r):
    im = cv2.convertScaleAbs(im, alpha=r.uniform(.6, 1.45), beta=r.uniform(-35, 35))
    if r.rand() < .7:
        h = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
        h[..., 1] = cv2.convertScaleAbs(h[..., 1], alpha=r.uniform(.3, 1.6))
        h[..., 0] = ((h[..., 0].astype(np.int16) + r.randint(-12, 13)) % 180).astype(np.uint8)
        im = cv2.cvtColor(h, cv2.COLOR_HSV2RGB)
    return im


def compress(im, quality):
    return cv2.imdecode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, int(quality)])[1], 1)


def degrade(im, r):
    if r.rand() < .6:
        im = cv2.GaussianBlur(im, (0, 0), r.uniform(.6, 2.2))
    if r.rand() < .6:
        im = compress(im, r.randint(12, 55))
    if r.rand() < .3:
        im = np.clip(im.astype(np.int16) + r.normal(0, r.uniform(4, 16), im.shape), 0, 255).astype(np.uint8)
    return im


def tilt(im, deg):
    h, w = im.shape[:2]
    return cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def random_view(im, r, background=None):
    """one random training picture. r = np.random.RandomState"""
    if r.rand() < .22:
        im = np.rot90(im, r.randint(1, 4)).copy()
    elif r.rand() < .4:
        im = tilt(im, r.uniform(-28, 28))
    if r.rand() < .5:
        im = im[:, ::-1].copy()
    if r.rand() < .12:
        im = im[::-1].copy()
    if r.rand() < .2:
        c = small_in_frame(im, r, r.uniform(.4, .85), background=background if r.rand() < .6 else None)
    else:
        c = random_crop(im, r, .18 if r.rand() < .3 else .4)
    p = r.rand()
    if p < .26:
        c = turn_colours(c, r.uniform(20, 340))
    elif p < .44:
        c = paint(c, r.uniform(0, 360), r.uniform(.6, 1.3))
    elif p < .60:
        c = gray(c)
    elif p < .68:
        c = 255 - c
    elif p < .77:
        c = ink(c, r.choice([r.uniform(225, 360), r.uniform(0, 18)]), r.uniform(.22, .48), r.rand() < .6)
    elif p < .80:
        c = neon(c, r.uniform(190, 260))
    if r.rand() < .55:
        c = jitter(c, r)
    if r.rand() < .3:
        c = degrade(c, r)
    return c


def damage(im, kind, r):
    """one fixed kind of damage"""
    c = centre(im)
    return {"clean": lambda: c, "hue": lambda: turn_colours(c, r.choice([60, 90, 120, 150, 180, 210, 240, 300])), "yellow": lambda: paint(c, 52), "blue": lambda: paint(c, 225),
            "gray": lambda: gray(c), "negative": lambda: 255 - c, "upside_down": lambda: c[::-1, ::-1].copy(), "rot90": lambda: np.rot90(c).copy(),
            "bad_crop": lambda: random_crop(im, r, .28, .42), "small": lambda: small_in_frame(im, r, .5), "whatsapp": lambda: compress(cv2.GaussianBlur(c, (0, 0), 1.3), 20),
            "dark": lambda: cv2.convertScaleAbs(c, alpha=.35, beta=0),
            "ink": lambda: ink(c, r.choice([255, 280, 335, 350]))}[kind]()
