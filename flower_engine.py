"""
The brain of the app. No Streamlit in here, so everything can be unit-tested.

photo -> find the flowers -> pick the main one -> name it from its shape and pattern -> explain the answer

One pretrained network (TinyViT-21M, ImageNet-22k) does all the looking. Small heads trained for this project sit on top:
  species head   which of the trained flowers is it?
  flower gate    is there a flower at all?
  finder         where is each flower, and what is its outline?
  names          the pretrained 22k head, used to name things that are not flowers and plants outside the library
"""
import glob
import io
import json
import os

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageCms, ImageOps

try:                                    # iPhone photos (.heic) work when this small extra package is installed
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], np.float32) * 255
STD = np.array([0.229, 0.224, 0.225], np.float32) * 255
MAX_SIDE = 1400


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -40, 40)))


# ------------------------------------------------------------------ pictures in
def read_image(data):
    """bytes -> upright RGB uint8. Raises ValueError with a message people can act on."""
    try:
        im = Image.open(io.BytesIO(data))
        im = ImageOps.exif_transpose(im)
        if getattr(im, "is_animated", False):
            im.seek(0)
        icc = im.info.get("icc_profile")
        if icc and im.mode in ("RGB", "CMYK"):              # phone cameras often use wider colours than a browser expects
            try:
                im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"), outputMode="RGB")
            except (ImageCms.PyCMSError, OSError, ValueError):
                pass
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            page = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(page, im)
        im = im.convert("RGB")
    except Exception as e:
        raise ValueError("This file could not be opened as a picture. Please upload a JPG, PNG, WEBP or AVIF photo.") from e
    if min(im.size) < 48:
        raise ValueError("This picture is too small. Please upload one that is at least 48 pixels on each side.")
    k = MAX_SIDE / max(im.size)
    if k < 1:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    return np.asarray(im).copy()


def letterbox(im, s, fill=114):
    h, w = im.shape[:2]
    k = s / max(h, w)
    nh, nw = max(1, round(h * k)), max(1, round(w * k))
    q = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
    y, x = (s - nh) // 2, (s - nw) // 2
    out = np.full((s, s, 3), fill, np.uint8)
    out[y:y + nh, x:x + nw] = q
    return out, (x, y, k)


def centre_view(im, s=SIZE, pct=0.95):
    h, w = im.shape[:2]
    k = round(s / pct) / min(h, w)
    im = cv2.resize(im, (max(s, round(w * k)), max(s, round(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    h, w = im.shape[:2]
    y, x = (h - s) // 2, (w - s) // 2
    return im[y:y + s, x:x + s]


def square_crop(im, box, margin=0.12, s=SIZE):
    """square cut-out around a box; stays inside the photo when it can, mirrors the edge when it cannot"""
    h, w = im.shape[:2]
    x0, y0, x1, y1 = box
    side = max(x1 - x0, y1 - y0) * (1 + 2 * margin)
    side = max(side, 40)
    side = min(side, max(h, w))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if side <= w:
        cx = min(max(cx, side / 2), w - side / 2)
    else:
        cx = w / 2
    if side <= h:
        cy = min(max(cy, side / 2), h - side / 2)
    else:
        cy = h / 2
    k = s / side
    M = np.float32([[k, 0, s / 2 - k * cx], [0, k, s / 2 - k * cy]])
    if k < 0.6:                                   # shrink in two steps, otherwise fine petals turn into noise
        im = cv2.GaussianBlur(im, (0, 0), 0.45 / k)
    out = cv2.warpAffine(im, M, (s, s), flags=cv2.INTER_LINEAR if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    return out, (cx - side / 2, cy - side / 2, side)


# ------------------------------------------------------------------ playing with colour
def shift_hue(im, deg):
    """turn every colour round the colour wheel"""
    h = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
    lut = ((np.arange(256) + int(deg / 2)) % 180).astype(np.uint8)
    h[..., 0] = cv2.LUT(h[..., 0], lut)
    return cv2.cvtColor(h, cv2.COLOR_HSV2RGB)


def repaint(im, deg, mask=None, strength=1.0):
    """give the petals one new colour but keep light and shade. mask = flower outline (0..1); else everything not leaf-green"""
    h = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
    if mask is None:
        leaf = ((h[..., 0] > 32) & (h[..., 0] < 90) & (h[..., 1] > 45)).astype(np.uint8) * 255
        mask = 1 - cv2.GaussianBlur(leaf, (0, 0), 2).astype(np.float32) / 255
    n = h.copy()
    n[..., 0] = int(deg / 2) % 180
    n[..., 1] = np.clip(np.maximum(h[..., 1].astype(np.float32), 125), 0, 255).astype(np.uint8)
    n = cv2.cvtColor(n, cv2.COLOR_HSV2RGB).astype(np.float32)
    a = np.clip(mask * strength, 0, 1)[..., None]
    return (im * (1 - a) + n * a).astype(np.uint8)


def to_gray(im):
    return cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)


COLOURS = {"white": (246, 246, 240), "cream": (243, 230, 190), "yellow": (246, 204, 40), "orange": (240, 130, 30),
           "red": (205, 30, 45), "pink": (238, 130, 175), "deep pink": (205, 35, 130), "purple": (135, 60, 160),
           "lilac": (190, 160, 220), "blue": (60, 90, 205), "maroon": (110, 25, 45), "green": (110, 160, 70), "brown": (130, 85, 50)}


def name_colours(rgb):
    """N x 3 uint8 pixels -> colour names (index into COLOURS)"""
    hsv = cv2.cvtColor(rgb.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV)[:, 0].astype(np.int32)
    h, s, v = hsv[:, 0] * 2, hsv[:, 1], hsv[:, 2]
    names = list(COLOURS)
    out = np.full(len(rgb), -1)

    def put(cond, n):
        out[(out < 0) & cond] = names.index(n)
    put(v < 45, "brown")
    put((s < 42) & (v > 125), "white")
    put((s < 85) & (h > 25) & (h < 75) & (v > 150), "cream")
    put((h >= 72) & (h < 170), "green")
    put((h >= 42) & (h < 72), "yellow")
    put((h >= 14) & (h < 42) & (v < 135), "brown")
    put((h >= 14) & (h < 42), "orange")
    put(((h < 14) | (h >= 340)) & (v < 120), "maroon")
    put(((h < 14) | (h >= 340)) & (s < 135) & (v > 150), "pink")
    put((h < 14) | (h >= 345), "red")
    put((h >= 300) & (s < 130), "pink")
    put((h >= 300), "deep pink")
    put((h >= 255) & (h < 300) & (s < 105), "lilac")
    put((h >= 255) & (h < 300), "purple")
    put((h >= 170) & (h < 255) & (s < 60), "white")
    put((h >= 225) & (h < 255) & (s < 120), "lilac")
    put((h >= 170) & (h < 255), "blue")
    out[out < 0] = names.index("white")
    return out


def _petals(im, mask):
    """the pixels inside the flower outline, from a small copy of the photo"""
    k = 160 / max(im.shape[:2])
    small = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    return small[cv2.resize(mask.astype(np.float32), (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA) > 0.6]


def main_colour(im, mask):
    """the colour of at least half of the flower, green too, because some flowers are green. "" when no colour has that much.
    "apricot" is an orange heart with pale outer petals, without yellow or red. The limits were measured on 80 photos of English roses."""
    px = _petals(im, mask)
    share = np.bincount(name_colours(px), minlength=len(COLOURS)) / len(px) if len(px) >= 30 else np.zeros(len(COLOURS))
    part = dict(zip(COLOURS, share))
    if part["orange"] >= 0.2 and part["white"] >= 0.25 and part["yellow"] < 0.1 and part["red"] < 0.1:
        return "apricot"
    return list(COLOURS)[int(share.argmax())] if share.max() >= 0.5 else ""


def petal_colours(im, mask, top=3):
    """main colours inside the flower outline -> [(name, share, '#hex')], biggest first. Leaf green is ignored if anything else is there."""
    px = _petals(im, mask)
    if len(px) < 30:
        return []
    idx = name_colours(px)
    names = list(COLOURS)
    cnt = np.bincount(idx, minlength=len(names)).astype(float)
    if cnt.sum() - cnt[names.index("green")] - cnt[names.index("brown")] > 0.12 * cnt.sum():
        cnt[names.index("green")] = cnt[names.index("brown")] = 0
    share = cnt / cnt.sum()
    res = []
    for i in np.argsort(-share)[:top]:
        if share[i] >= 0.12:
            c = np.median(px[idx == i], axis=0).astype(int)
            res.append((names[i], float(share[i]), "#%02x%02x%02x" % tuple(c)))
    return res


def iou(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-6)


def inside(a, b):
    """share of box a that lies inside box b"""
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return max(0, x1 - x0) * max(0, y1 - y0) / ((a[2] - a[0]) * (a[3] - a[1]) + 1e-6)


def join_parts(path):
    """The big network is stored in pieces (GitHub's upload page refuses files above 25 MB). Returns the whole file as bytes."""
    if os.path.exists(path):
        return path
    parts = sorted(glob.glob(path + ".part*"))
    if not parts:
        raise FileNotFoundError(f"{os.path.basename(path)} is missing from the model folder.")
    return b"".join(open(p, "rb").read() for p in parts)


# ------------------------------------------------------------------ the engine
# A wrong guess with one of these words would hurt somebody, so they need more proof than other words.
APES = {"ape", "monkey"}
ANIMALS = APES | {"bear", "bison", "camel", "cow", "dog", "elephant", "frog", "goat", "hippopotamus", "horse", "hyena", "llama", "mouse", "pig", "seal", "sheep",
                  "skunk", "sloth", "slug", "snake", "water buffalo", "weasel", "whale", "wild dog"}
LOADED = {"ammunition", "axe", "bullet", "cannon", "cartridge", "dustbin", "gasmask", "gun", "holster", "knife", "scabbard", "ski mask", "sword", "syringe", "toilet",
          "toilet paper", "toilet seat", "weapon"}


def what_is_it(q):
    """What a picture without a flower shows, from the share of every everyday word.
    Returns (kind, word, second word): kind is 'person', 'plant', 'thing', 'maybe' or 'nothing'."""
    person, plant = q.get("a person", 0), q.get("a plant", 0)
    rest = sorted(((n, v) for n, v in q.items() if n not in ("a person", "a plant")), key=lambda x: -x[1])[:2]
    (first, a), (second, b) = [(n, 0 if n in LOADED and v < 0.4 else v) for n, v in rest]
    if FlowerEngine._people(q):
        return "person", "a person", first if a >= 0.1 and first not in APES | {"clothes"} else None
    if plant >= 0.6 or (plant >= 0.45 and person < 0.2):
        return "plant", "a plant", None
    if a < 0.03 or (first in APES and person >= 0.1) or (first in ANIMALS and person >= 0.2 and a < 0.35):
        return "nothing", None, None
    if a < 0.15:
        return "maybe", first, None
    return "thing", first, second if b >= max(0.15, 0.4 * a) and second not in ANIMALS else None


class FlowerEngine:
    def __init__(self, model_dir=None, threads=None):
        d = model_dir or os.path.join(APP_DIR, "model")
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads or max(1, min(4, os.cpu_count() or 2))
        so.log_severity_level = 3
        self.net = ort.InferenceSession(join_parts(os.path.join(d, "backbone.onnx")), so, providers=["CPUExecutionProvider"])
        self.finder = ort.InferenceSession(os.path.join(d, "finder.onnx"), so, providers=["CPUExecutionProvider"])
        h = np.load(os.path.join(d, "heads.npz"))
        self.h = {k: (h[k] if h[k].dtype.kind == "i" else h[k].astype(np.float32)) for k in h.files}
        self.info = json.load(open(os.path.join(d, "model_info.json"), encoding="utf-8"))
        self.flowers = {f["id"]: f for f in json.load(open(os.path.join(APP_DIR, "data", "flowers.json"), encoding="utf-8"))}
        self.classes = self.info["classes"]                # the flowers of the library, all learned from photos
        self.labels = self.info["labels"]                  # everyday words for things that are not flowers
        self.more = json.load(open(os.path.join(APP_DIR, "data", "more_plants.json"), encoding="utf-8"))   # plants outside the library: names and Kew facts
        self.t = self.info["thresholds"]
        x = np.load(os.path.join(d, "extras.npz"))         # what holds the flower, what it is made of, and its exact kind
        self.x = {k: x[k].astype(np.float32) for k in x.files}
        self.kinds = json.load(open(os.path.join(APP_DIR, "data", "kinds.json"), encoding="utf-8"))
        self.group = {}
        for i, k in enumerate(self.kinds):
            self.group.setdefault(k["parent"], []).append(i)

    # -------------------------------------------------- network
    def run(self, crops, maps=False):
        """list of 224 x 224 RGB uint8 -> pooled features (and maps)"""
        x = (np.stack(crops).astype(np.float32) - MEAN) / STD
        x = x.transpose(0, 3, 1, 2)
        out = ["pooled", "map7", "map14"] if maps else ["pooled"]
        res = [[] for _ in out]
        for i in range(0, len(x), 8):
            for r, v in zip(res, self.net.run(out, {"images": x[i:i + 8]})):
                r.append(v)
        res = [np.concatenate(r) for r in res]
        return res if maps else res[0]

    def _ln(self, f):
        mu = f.mean(1, keepdims=True)
        return (f - mu) / np.sqrt(((f - mu) ** 2).mean(1, keepdims=True) + 1e-5) * self.h["norm_w"] + self.h["norm_b"]

    def embed(self, f):
        z = self._ln(f)
        return 12 * z / np.linalg.norm(z, axis=1, keepdims=True)

    def species_logits(self, f):
        """one score per trained flower: a straight layer plus a small hidden layer"""
        z, h = self.embed(f), self.h
        s = z @ h["species_w"].T + h["species_b"]
        if "species_in" in h:
            s = s + np.maximum(z @ h["species_in"].T + h["species_in_b"], 0) @ h["species_out"].T
        return s

    def _pull(self, f, c):
        """how strongly each of the 576 numbers pulls this photo towards flower c, compared with the average flower"""
        h = self.h
        w = h["species_w"][c] - h["species_w"].mean(0)
        if "species_in" in h:
            on = (self.embed(f[None])[0] @ h["species_in"].T + h["species_in_b"]) > 0
            w = w + (on * (h["species_out"][c] - h["species_out"].mean(0))) @ h["species_in"]
        return w

    def flower_logit(self, f):
        """above 0 = there is a flower: a straight layer plus a small hidden layer"""
        z, h = self.embed(f), self.h
        s = z @ h["gate_w"] + h["gate_b"]
        if "gate_in" in h:
            s = s + np.maximum(z @ h["gate_in"].T + h["gate_in_b"], 0) @ h["gate_out"]
        return s

    def general_probs(self, f):
        """probabilities of the pretrained 22k head for the rows we kept (everyday things, all plants, people)"""
        z = self._ln(f)
        return softmax(z @ self.h["names_w"].T + self.h["names_b"])

    # -------------------------------------------------- vase, real or made, exact kind
    def _share(self, name, f, weight):
        """one of the extra layers, averaged over several looks at the same photo -> shares of its classes"""
        o = self.embed(f) @ self.x[name + "_w"].T + self.x[name + "_b"]
        return (o * (np.asarray(weight, np.float32) / np.sum(weight))[:, None]).sum(0)

    @staticmethod
    def _grain(f, m14):
        """576 numbers that say what is in the picture, and 2 x 384 about its surface: a layer from the middle of the network,
        its mean and its spread. Cloth, plastic and real petals differ there."""
        m = m14.reshape(len(m14), m14.shape[1], m14.shape[2] * m14.shape[3])
        return np.concatenate([f, m.mean(2), m.std(2)], 1)

    def _surface(self, looks):
        """Second opinion about the material. looks: _grain of the photo (2), the flower (2) and close-ups from all over the bunch.
        The close-ups that look most artificial count twice: one frayed petal is enough. -> shares of the materials"""
        x, s = self.x, self.info["scene"]
        o = 0
        for mean, std, a, b, c, d in zip(*(x["surface_" + k] for k in ("mean", "std", "in", "in_b", "out", "out_b"))):
            h = np.clip((looks - mean) / std, -6, 6) @ a.T + b
            o = o + (0.5 * h * (1 + np.tanh(0.7978846 * (h + 0.044715 * h ** 3)))) @ c.T + d
        o = o / len(x["surface_in"])
        w = np.array((s["looks_again"] + [s["looks_close"]] * len(o))[:len(o)], np.float32)[:, None]
        crafted = softmax(o)[:, [s["made"].index(m) for m in s["crafted"]]].sum(1)
        worst = np.argsort(-crafted)[:max(1, round(0.3 * len(o)))]
        return softmax(0.5 * (o * w).sum(0) / w.sum() + 0.5 * o[worst].mean(0))

    def _bunch(self, f):
        """The name of a bunch from its close-ups. Many flowers that touch look like one strange flower from further away; one by one they are clear.
        -> chances of every flower in the half of the close-ups that shows the best name most clearly, share of the close-ups that agree"""
        p = softmax(self.species_logits(f) / self.t["temperature"]) * np.clip(2 * sigmoid(self.flower_logit(f)), 0, 1)[:, None]
        half = (len(p) + 1) // 2
        j = int(np.sort(p, 0)[-half:].mean(0).argmax())
        return p[np.argsort(-p[:, j])[:half]].mean(0), float((p.argmax(1) == j).mean())

    def scene(self, whole, close, wide, closeups=None):
        """What holds the flowers, and are they real? The two looks at the whole photo decide about the vase;
        for the material the close look at the petals counts as well, and in doubt a second look at the surface of the petals.
        closeups: function that returns more looks -> dict(holder, made: shares by name; vase, handmade: answers)"""
        s = self.info["scene"]
        holder = dict(zip(s["holders"], map(float, softmax(self._share("hold", whole[:, :576], [1, 1])))))
        looks = np.concatenate([whole, close[None], wide[None]])
        share = softmax(self._share("made", looks[:, :576], s["looks"]))
        rows = [s["made"].index(m) for m in s["crafted"]]
        vase = holder["vase"] >= s["vase"]
        if closeups and (holder["vase"] >= 0.3 or share[rows].sum() >= s["again"]):
            again = self._surface(np.concatenate([looks, closeups()]))
            share = again if vase else (share + again) / 2
        made = dict(zip(s["made"], map(float, share)))
        crafted = sum(made[m] for m in s["crafted"])
        best = max(s["crafted"], key=made.get)
        sure = crafted >= (s["sure"] if vase else s["sure_outside"])
        return dict(holder=holder, made=made, vase=vase, empty=holder["empty"] >= s["empty"], crafted=crafted,
                    material=None if not sure else best if made[best] >= s["clear"] * crafted else "unknown",       # surely not real, but of what?
                    maybe=not sure and crafted >= (s["maybe"] if vase else s["maybe_outside"]),
                    dried=made["dried"] >= s["dried"], picture=made["picture"] >= s["picture"])

    @staticmethod
    def nameless(r):
        """Handmade flowers whose shape matches no flower clearly enough to give them its name.
        A knitted cap or a sandal is no flower at all, so the flower check has to agree."""
        s = r["scene"]
        if not s["material"] or r["verdict"] == "flower":
            return False
        return r["verdict"] == "unsure" or s["crafted"] >= 0.85 and r["p_flower"] >= 0.02 or s["crafted"] >= 0.7 and r["p_flower"] >= 0.2

    def _closest_kind(self, flower, f, weight, sure):
        """f: the looks at one flower, the grey one last -> (flower, all kinds with their shares, number of the kind when it is clear enough to be the answer).
        A few kinds have a sheet of their own, such as the tiger lily among the lilies. Then the flower changes too."""
        rows, x = self.exact(flower, f, weight) if flower else [], self.info["exact"]
        if not rows or not sure:
            return flower, rows, None
        k = self.kinds[rows[0][0]]
        if rows[0][1] < x["sure_in"].get(k["parent"], x["sure"]):          # garden roses and wisterias look so much alike that they need more
            return flower, rows, None
        gray = dict(self.exact(flower, f[-1:], [1]))           # the last look has no colours. A lotus painted yellow must not become the yellow American lotus
        if gray[rows[0][0]] < max(gray.values()) * (1 if k["parent"] in x["colour_only"] else x["gray"]):
            return flower, rows, None
        own = x["own_sheet"].get(f"{k['parent']}/{k['kind']}")
        return (own, rows, None) if own else (k["parent"], rows, rows[0][0])

    def exact(self, flower, f, weight):
        """The exact kind inside a group: which lily, which iris. Only kinds of the same group are compared.
        -> [(number in self.kinds, share)], best first; empty when the flower has no kinds"""
        at = self.group.get(self.info["exact"]["same"].get(flower, flower))
        if not at:
            return []
        p = softmax(self._share("kind", f, weight)[at] / self.info["exact"]["temperature"])
        return [(at[j], float(p[j])) for j in np.argsort(-p)]

    # -------------------------------------------------- where are the flowers?
    def find(self, im, whole=True):
        """-> outline (0..1, size of the photo), boxes [(score, x0, y0, x1, y1)], what the whole photo looks like (see _grain), features used for the heatmap"""
        v, (px, py, k) = letterbox(im, 2 * SIZE)
        tiles = [v[:SIZE, :SIZE], v[:SIZE, SIZE:], v[SIZE:, :SIZE], v[SIZE:, SIZE:]]
        views = [centre_view(im), letterbox(im, SIZE)[0]] if whole else []
        pooled, m7, m14 = self.run(tiles + views, maps=True)
        join = lambda a: np.concatenate([np.concatenate([a[0], a[1]], 2), np.concatenate([a[2], a[3]], 2)], 1)
        big7, big14 = join(m7[:4]), join(m14[:4])
        mask, heat, size = self.finder.run(None, {"map14": big14[None], "map7": big7[None]})
        mask, heat, size = sigmoid(mask[0]), sigmoid(heat[0]), size[0]
        h, w = im.shape[:2]
        big = cv2.resize(mask, (2 * SIZE, 2 * SIZE), interpolation=cv2.INTER_CUBIC)
        nh, nw = max(1, round(h * k)), max(1, round(w * k))
        outline = np.clip(cv2.resize(big[py:py + nh, px:px + nw], (w, h), interpolation=cv2.INTER_LINEAR), 0, 1)
        return outline, self._boxes(mask, heat, size, (px, py, k), (h, w)), self._grain(pooled[4:], m14[4:]) if whole else None, big7

    def _boxes(self, mask, heat, size, pad, hw):
        px, py, k = pad
        h, w = hw
        S = 2 * SIZE
        peak = (cv2.dilate(heat, np.ones((3, 3), np.uint8)) == heat) & (heat > self.t.get("peak", 0.3))
        cand = []
        for iy, ix in zip(*np.where(peak)):
            bw, bh = np.clip(size[:, iy, ix], 0.03, 1.05) * S
            cx, cy = (ix + 0.5) * 16, (iy + 0.5) * 16
            cand.append((float(heat[iy, ix]), cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))
        solid = (mask > 0.5).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
        cell = S / mask.shape[0]
        for i in range(1, n):
            x, y, bw, bh, area = st[i]
            if area < 12:
                continue
            b = (x * cell, y * cell, (x + bw) * cell, (y + bh) * cell)
            if not any(iou(c[1:], b) > 0.35 or inside(c[1:], b) > 0.7 for c in cand):
                cand.append((float(mask[lab == i].mean()) * 0.8, *b))
        cand.sort(reverse=True)
        keep = []
        for c in cand:
            x0, y0, x1, y1 = [int(np.clip(v / cell, 0, mask.shape[0])) for v in c[1:]]
            fill = mask[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)].mean()
            if fill < 0.22 or any(iou(c[1:], q[1:]) > 0.5 or inside(c[1:], q[1:]) > 0.8 for q in keep):
                continue
            keep.append(c)
        if self.whole:
            keep = self._whole_flower(keep, solid, cell)
        out = []
        for s, x0, y0, x1, y1 in keep:
            b = [np.clip((x0 - px) / k, 0, w), np.clip((y0 - py) / k, 0, h), np.clip((x1 - px) / k, 0, w), np.clip((y1 - py) / k, 0, h)]
            if b[2] - b[0] > 0.03 * w and b[3] - b[1] > 0.03 * h:
                out.append((s, *map(float, b)))
        return out

    whole = True

    def _step_back(self, im, outline, boxes, f=1.28):
        """Tall or wide flowers that fill the photo, and photos where nothing was found, get a second look from further away:
        the photo is shown smaller, with an empty edge. What both looks see of the same flower is put together."""
        h, w = im.shape[:2]
        long = [b for b in boxes if max(b[3] - b[1], b[4] - b[2]) > 0.3 * max(h, w) and max(b[3] - b[1], b[4] - b[2]) > 1.2 * min(b[3] - b[1], b[4] - b[2])]
        if boxes and not long:
            return outline, boxes
        H, W = round(h * f), round(w * f)
        y, x = (H - h) // 2, (W - w) // 2
        page = np.full((H, W, 3), 114, np.uint8)
        page[y:y + h, x:x + w] = im
        far, more = self.find(page, whole=False)[:2]
        far = far[y:y + h, x:x + w]
        more = [(b[0], max(0.0, b[1] - x), max(0.0, b[2] - y), min(float(w), b[3] - x), min(float(h), b[4] - y)) for b in more]
        more = [b for b in more if b[3] - b[1] > 0.03 * w and b[4] - b[2] > 0.03 * h]
        if not boxes:
            return (far, more) if more else (outline, boxes)
        k = 160 / max(h, w)
        both = cv2.resize(np.maximum(outline, far), (max(2, round(w * k)), max(2, round(h * k))), interpolation=cv2.INTER_AREA) > 0.5
        n, lab, st, _ = cv2.connectedComponentsWithStats(both.astype(np.uint8), connectivity=8)
        out, new = outline.copy(), list(boxes)
        for i, b in enumerate(boxes):
            if b not in long:
                continue
            x0, y0, x1, y1 = [int(round(v * k)) for v in b[1:]]
            share = np.bincount(lab[y0:y1, x0:x1].ravel(), minlength=n)
            share[0] = 0
            j = int(share.argmax())
            if share[j] < 0.3 * st[j, 4]:
                continue
            others = [q for a, q in enumerate(boxes) if a != i and np.bincount(lab[int(q[2] * k):int(q[4] * k), int(q[1] * k):int(q[3] * k)].ravel(), minlength=n)[j] > 0.15 * st[j, 4] and inside(q[1:], b[1:]) < 0.8]
            if others:
                continue
            u, v, uw, vh = st[j, :4] / k
            new[i] = (b[0], min(b[1], u), min(b[2], v), max(b[3], min(w, u + uw)), max(b[4], min(h, v + vh)))
            here = cv2.resize((lab == j).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR) > 0.3
            out[here] = np.maximum(out, far)[here]
        keep = [b for i, b in enumerate(new) if not any(a != i and (inside(b[1:], q[1:]) > 0.85 and (q[3] - q[1]) * (q[4] - q[2]) > (b[3] - b[1]) * (b[4] - b[2])) for a, q in enumerate(new))]
        return out, keep

    @staticmethod
    def _whole_flower(boxes, solid, cell):
        """A box may hold only a part of a very tall or wide flower, like the skirt of a titan arum without its spike.
        When one connected outline belongs to one box alone, the box grows until all of that outline is inside."""
        n, lab, st, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
        share = np.zeros((len(boxes), n))
        for i, b in enumerate(boxes):
            x0, y0, x1, y1 = [int(np.clip(round(v / cell), 0, solid.shape[0])) for v in b[1:]]
            share[i] = np.bincount(lab[y0:y1, x0:x1].ravel(), minlength=n)
        share[:, 0] = 0
        out, gone = [], set()
        for i, b in enumerate(boxes):
            j = int(share[i].argmax())
            rivals = [k for k in range(len(boxes)) if k != i and share[k, j] >= 0.15 * st[j, 4]]
            same = [k for k in rivals if inside(boxes[k][1:], b[1:]) > 0.5 and share[k, j] < share[i, j]]      # mostly in this box already: a second guess at the same flower
            if i not in gone and share[i, j] > 0.3 * st[j, 4] and len(same) == len(rivals):
                x, y, w, h = st[j, :4] * cell
                b = (b[0], min(b[1], x), min(b[2], y), max(b[3], x + w), max(b[4], y + h))
                gone.update(same)
            out.append(b)
        return [b for i, b in enumerate(out) if i not in gone]

    def _view(self, im, outline, boxes, i, margin):
        """224 x 224 close-up of flower i. Petals of its neighbours are blurred away, so that they cannot confuse the name."""
        crop, (gx, gy, side) = square_crop(im, boxes[i][1:], margin)
        near = [b[1:] for j, b in enumerate(boxes) if j != i and inside(b[1:], boxes[i][1:]) < 0.6 and inside(boxes[i][1:], b[1:]) < 0.6]
        k = SIZE / side
        near = [[(b[0] - gx) * k, (b[1] - gy) * k, (b[2] - gx) * k, (b[3] - gy) * k] for b in near]
        near = [b for b in near if b[2] > 0 and b[3] > 0 and b[0] < SIZE and b[1] < SIZE]
        if near and self.focus:
            me = [(v - g) * k for v, g in zip(boxes[i][1:], (gx, gy, gx, gy))]
            other = np.min([self._reach(b, SIZE, SIZE) for b in near], 0) < self._reach(me, SIZE, SIZE)
            o = cv2.warpAffine(outline, np.float32([[k, 0, -gx * k], [0, k, -gy * k]]), (SIZE, SIZE), flags=cv2.INTER_LINEAR)
            away = cv2.dilate((other & (o > 0.35)).astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
            a = cv2.GaussianBlur(away, (0, 0), 3)[..., None].astype(np.float32) / 255
            crop = (crop * (1 - a) + cv2.GaussianBlur(crop, (0, 0), 13) * a).astype(np.uint8)
        return crop, (gx, gy, side)

    @staticmethod
    def _windows(im, outline, box, most=10):
        """Square close-ups from all over a bunch of flowers. In a bouquet the flowers touch and become one outline;
        each of these windows shows one or two of them. -> [224 x 224 picture]"""
        h, w = im.shape[:2]
        x0, y0, x1, y1 = [float(np.clip(v, 0, m)) for v, m in zip(box, (w, h, w, h))]
        size = max(8.0, ((x1 - x0) * (y1 - y0)) ** 0.5)
        flat = cv2.integral((outline > 0.5).astype(np.uint8))
        found = []
        for part in (0.42, 0.62):
            s = max(24.0, part * size)
            nx, ny = [max(1, int(np.ceil((b - a - s) / (0.55 * s))) + 1) for a, b in ((x0, x1), (y0, y1))]
            for cy in np.linspace(y0 + s / 2, y1 - s / 2, ny) if ny > 1 else [(y0 + y1) / 2]:
                for cx in np.linspace(x0 + s / 2, x1 - s / 2, nx) if nx > 1 else [(x0 + x1) / 2]:
                    a, b = int(np.clip(cx - s / 2, 0, max(0, w - s))), int(np.clip(cy - s / 2, 0, max(0, h - s)))
                    c, d = int(min(w, a + s)), int(min(h, b + s))
                    full = (flat[d, c] - flat[b, c] - flat[d, a] + flat[b, a]) / max(1, (c - a) * (d - b))
                    found.append((full, a, b, c, d))
        half = most // 2                                    # the fullest windows, both sizes
        n = [i for i, f in enumerate(found) if f[3] - f[1] < 0.52 * size]
        small, large = [found[i] for i in n], [f for i, f in enumerate(found) if i not in n]
        keep = sorted(small, reverse=True)[:most - min(half, len(large))] + sorted(large, reverse=True)[:half]
        keep = [f for f in keep if f[0] >= 0.35] or sorted(found, reverse=True)[:2]
        return [cv2.resize(im[b:d, a:c], (SIZE, SIZE), interpolation=cv2.INTER_AREA if c - a > SIZE else cv2.INTER_CUBIC) for _, a, b, c, d in keep]

    # -------------------------------------------------- the whole job
    focus = True

    def analyse(self, im, force=False, pick=None, step=lambda i: None):
        """im: RGB uint8. pick = number of the flower to look at when there are several. step(0..2) is called as the work goes on.
        Returns a dict; 'verdict' is 'flower', 'unsure' or 'not_flower'."""
        h, w = im.shape[:2]
        step(0)
        outline, boxes, whole, big7 = self.find(im)
        if self.whole:
            outline, boxes = self._step_back(im, outline, boxes)
        every, boxes = boxes, boxes[:6]
        step(1)
        whole_box = (1.0, 0.0, 0.0, float(w), float(h))
        crops, geo = [], []
        for j in range(max(1, len(boxes))):
            c, g = self._view(im, outline, boxes or [whole_box], j, 0.10)
            crops.append(c)
            geo.append(g)
        f = self.run(crops)
        gate = sigmoid(self.flower_logit(f))
        gate_whole = sigmoid(self.flower_logit(whole[:, :576]))
        P = softmax(self.species_logits(f) / self.t["temperature"])
        # the main flower: large, near the middle, clearly a flower and clearly recognised
        score = []
        for b, g_, p in zip(boxes or [whole_box], gate, P):
            area = (b[3] - b[1]) * (b[4] - b[2]) / (w * h)
            dx, dy = ((b[1] + b[3]) / 2 / w - 0.5), ((b[2] + b[4]) / 2 / h - 0.5)
            score.append(area ** 0.5 * (1 - 0.6 * min(1, (dx * dx + dy * dy) ** 0.5 / 0.7)) * (0.15 + g_) * (0.35 + p.max()) * (0.5 + 0.5 * b[0]))
        i = int(np.argmax(score)) if pick is None or not 0 <= pick < len(score) else int(pick)
        box = (boxes or [whole_box])[i][1:]
        # look at the main flower four times: close, mirrored, with some surroundings, and without colour
        views = [crops[i], crops[i][:, ::-1].copy(), self._view(im, outline, boxes or [whole_box], i, 0.45)[0], to_gray(crops[i])]
        fm, m7, m14 = self.run(views, maps=True)
        whole, looks, near = whole[:, :576], np.concatenate([whole, self._grain(fm[[0, 2]], m14[[0, 2]])]), []
        step(2)
        feats, weight = list(fm[:3]), [1.0, 1.0, 0.7]
        if len(boxes) <= 1:                       # only one flower: the whole photo is evidence too
            feats += list(whole)
            weight += [0.5, 0.5]
        gray, weight = fm[3:4], np.array(weight, np.float32)
        feats, share = np.stack(feats), weight / weight.sum()
        logits, logits_gray = self.species_logits(feats), self.species_logits(gray)[0]
        colour = (logits * share[:, None]).sum(0)
        probs = softmax((colour * weight.sum() + 0.4 * logits_gray) / (weight.sum() + 0.4) / self.t["temperature"])
        p_flower = float(max(sigmoid((self.flower_logit(feats) * share).sum()), 0.98 * gate[i] * (0.5 + 0.5 * gate_whole.max())))
        general, general_gray = (self.general_probs(feats) * share[:, None]).sum(0), self.general_probs(gray)[0]
        res = dict(image=im, outline=outline, boxes=[dict(box=b[1:], score=b[0]) for b in (boxes or [whole_box])], found=bool(boxes),
                   main=i, box=box, every=every, crop=crops[i], geo=geo[i], map7=m7[0], pooled=fm[0], big7=big7, p_flower=p_flower, probs=probs, logits=logits[0])
        for q, g_, p in zip(res["boxes"], gate, P):
            j = int(p.argmax())
            q.update(gate=float(g_), flower=self.classes[j], prob=float(p[j]))

        def closeups():
            near.append(self._grain(*self.run(self._windows(im, outline, box), maps=True)[::2]))
            return near[0]
        res["scene"] = self.scene(looks[:2], looks[2], looks[3], closeups)
        res["things"], res["seen"] = self._things(self.general_probs(whole).mean(0))
        res["other"] = other = self._outside(general, general_gray)
        familiar = self._familiar(colour, logits_gray, general, general_gray, float(probs.max()))
        if near and res["scene"]["vase"]:                    # a bouquet without a clear name: ask its flowers one by one
            each, agree = self._bunch(near[0][:, :576])
            unclear = (familiar < 0 or probs.max() < self.t["sure"]) and each.max() >= self.info["scene"]["bunch"] and agree >= self.info["scene"]["agree"]
            wrong = each.argmax() != probs.argmax() and each.max() >= 0.9 and agree >= 0.8     # nearly all of them say something else
            if (unclear or wrong) and each.max() >= probs.max():
                probs, familiar = each, max(familiar, 0.0)
                res["bunch"] = agree
        order = np.argsort(-probs)
        res["top"] = [(self.classes[j], float(probs[j])) for j in order[:5]]
        res["familiar"], res["probs"] = familiar, probs
        # a name that is nearly certain may pass a doubtful gate, as long as the picture shows a plant
        clear = probs.max() >= 0.95 and familiar >= 0.9 and p_flower >= 0.15 and dict(res["things"]).get("a plant", 0) >= 0.5
        clear = clear or probs.max() >= 0.8 and familiar >= 0 and p_flower >= 0.2      # and so may one that also passes the other checks
        # no outline found, and the picture is clearly about something else: people at a wedding, a bird in a tree
        thing, share = res["things"][0]
        about_else = not boxes and thing != "a plant" and share >= 0.5 and p_flower < 0.8
        known = familiar >= 0 and res["top"][0][1] >= self.t["sure"]
        outside = bool(familiar < 0 and other and other["firm"] and other["prob"] >= 0.5 * probs.max())
        # no name fits and the picture does not look like a plant: a sea anemone, a mushroom
        odd = not known and not outside and thing != "a plant" and (p_flower < 0.9 or probs.max() < 0.3)
        # flowers in a vase stand among tables, cups and people. There the doubts about the rest of the picture do not count
        vase = res["scene"]["vase"]
        known = known and not (vase and not boxes)          # a vase, but no single flower stands out: the name is only a guess
        few = p_flower < (self.info["scene"]["flowers"] if vase else self.t["flower"]) and not clear
        vague = vase and not outside and probs.max() < 0.25
        if (few or vague or (about_else and not clear or odd) and not vase) and not force:
            res["verdict"] = "not_flower"
            return res
        if outside:
            res.update(verdict="flower", flower=None, prob=other["prob"], source="outside")
        else:
            res.update(flower=res["top"][0][0], prob=res["top"][0][1], source="trained", verdict="flower" if known else "unsure")
        res["flower"], res["kinds"], res["kind"] = self._closest_kind(res["flower"], np.concatenate([feats, gray]), list(weight) + [0.4], res["verdict"] == "flower")
        res["others"] = self._others(res)
        self._closer(im, res)
        mask = self.main_mask(res)
        res["colours"], res["main_colour"] = petal_colours(im, mask), main_colour(im, mask)
        return res

    def _closer(self, im, r):
        """A flower that is small in the photo gets a second look: the finder works on a close-up and draws a finer outline.
        The name stays as it is."""
        h, w = im.shape[:2]
        x0, y0, x1, y1 = r["box"]
        side = max(x1 - x0, y1 - y0)
        if not r["found"] or side > 0.5 * max(h, w):
            return
        s = max(2.2 * side, 0.3 * max(h, w))
        ax, ay = int(np.clip((x0 + x1 - s) / 2, 0, max(0, w - s))), int(np.clip((y0 + y1 - s) / 2, 0, max(0, h - s)))
        bx, by = int(min(w, ax + s)), int(min(h, ay + s))
        outline, boxes = self.find(im[ay:by, ax:bx], whole=False)[:2]
        mine = (x0 - ax, y0 - ay, x1 - ax, y1 - ay)
        best = max(boxes, key=lambda b: inside(mine, b[1:]), default=None)
        if best is None or inside(mine, best[1:]) < 0.5:
            return
        r["outline"] = r["outline"].copy()
        r["outline"][ay:by, ax:bx] = outline
        r["box"] = r["boxes"][r["main"]]["box"] = (best[1] + ax, best[2] + ay, best[3] + ax, best[4] + ay)

    def _others(self, r):
        """other kinds of flower seen in the same photo"""
        seen, out = {r["flower"]}, []
        for j, b in enumerate(r["boxes"]):
            if j != r["main"] and b["gate"] > 0.6 and b["prob"] > 0.7 and b["flower"] not in seen:
                seen.add(b["flower"])
                out.append((b["flower"], b["prob"]))
        return out

    def _things(self, p, top=3):
        """best everyday words for what is in the picture"""
        q = np.zeros(len(self.labels), np.float32)
        np.add.at(q, self.h["names_label"], p)
        out = [(self.labels[j], float(q[j])) for j in np.argsort(-q)[:top + 2]]
        person = [x for x in out if x[0] == "a person"] if self._people(dict(out)) else []      # people first, then what they wear or hold
        return (person + [x for x in out if x[0] != "a person"])[:top], what_is_it(dict(zip(self.labels, map(float, q))))

    @staticmethod
    def _people(q):
        """The network knows hundreds of words for people. Together they collect 30 to 40% on any picture that it
        cannot place, and so do its plants. People count when they are clear, or when plants are out of the question."""
        return q.get("a person", 0) >= 0.5 or (q.get("a person", 0) >= 0.35 and q.get("a plant", 0) < 0.2)

    def _familiar(self, logits, logits_gray, p, p_gray, prob):
        """Is it really one of the trained flowers? Below 0 = probably not.
        Two judges must agree: a real lily should also look like some kind of lily to the pretrained network.
        That is checked on a grey copy, because a painted flower would confuse it."""
        c, h = int(logits.argmax()), self.h
        free = h["names_free"] == 1
        if prob >= self.t["calm"] and p[free].max() < self.t["calm_free"]:
            return 1.0
        mine = h["names_own"] == c                         # rows of the pretrained network that stand for this flower; some flowers have none
        own = np.log(float(p_gray[mine].sum()) + 1e-4) if mine.any() else 0.0
        top = float(logits.max())
        x = [top, float(logits_gray.max()), own, float(mine.any()), -np.log(float(p_gray[free].max()) + 1e-4), float(logits_gray.argmax() == c),
             top + float(np.log(np.exp(logits - top).sum())), -np.log(float(p[free].max()) + 1e-4), float(h["free_usual"][c])]
        return float(np.dot(x, self.t["familiar"]) + self.t["familiar_b"])

    def _outside(self, p, p_gray):
        """best name for a plant that is not in the library; 'firm' = good enough to show as the answer"""
        q = np.where(self.h["names_free"] == 1, p, 0)
        j = int(q.argmax())
        v = self.more.get(str(int(self.h["names_row"][j])))
        if not v:
            return None
        firm = bool(q[j] >= self.t["named"] and p_gray[j] >= self.t["named_gray"])
        return dict(zip(("name", "sci", "named", "family", "native", "kind"), v), prob=float(q[j]), firm=firm)

    # -------------------------------------------------- explain
    def main_mask(self, r):
        """outline of the main flower only (0..1, photo size)"""
        m = r["outline"].copy()
        h, w = m.shape
        box = r["box"]
        x0, y0, x1, y1 = [int(v) for v in box]
        keep = np.zeros_like(m)
        dx, dy = int(0.04 * (x1 - x0)) + 1, int(0.04 * (y1 - y0)) + 1
        keep[max(0, y0 - dy):y1 + dy, max(0, x0 - dx):x1 + dx] = 1
        # touching neighbours: every pixel belongs to the flower whose centre is closer, measured in flower sizes
        mine = self._reach(box, h, w)
        for j, b in enumerate(r["boxes"]):
            b = b["box"]
            if j != r["main"] and inside(b, box) < 0.6 and inside(box, b) < 0.6:
                keep[self._reach(b, h, w) < mine] = 0
        m *= keep
        if m.max() < 0.3:
            m = keep
        return m

    @staticmethod
    def _reach(b, h, w):
        x = (np.arange(w, dtype=np.float32) - (b[0] + b[2]) / 2) / max(1, (b[2] - b[0]) / 2)
        y = (np.arange(h, dtype=np.float32) - (b[1] + b[3]) / 2) / max(1, (b[3] - b[1]) / 2)
        return x[None] ** 2 + y[:, None] ** 2

    def _evidence(self, m, x, c):
        """split the score of flower c over the grid cells of a feature map (576 x n x n)"""
        w = self._pull(x, c)
        sd = np.sqrt(((x - x.mean()) ** 2).mean() + 1e-5)
        z = (m - m.mean(0, keepdims=True)) / sd * self.h["norm_w"][:, None, None]
        cam = np.maximum(np.tensordot(w, z, 1), 0).astype(np.float32)
        return cam / (cam.max() + 1e-6)

    def heatmap(self, r, class_id=None):
        """which parts of the photo pushed the answer (0..1, photo size)"""
        c = self.classes.index(class_id) if class_id in self.classes else int(np.argmax(r["probs"]))
        h, w = r["image"].shape[:2]
        # close look at the main flower, faded out towards the edge of the cut-out
        gx, gy, side = r["geo"]
        big = cv2.resize(self._evidence(r["map7"], r["pooled"], c), (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)
        ramp = np.clip(np.minimum(np.arange(SIZE), np.arange(SIZE)[::-1]) / 26, 0, 1).astype(np.float32)
        k = side / SIZE
        near = cv2.warpAffine(big * ramp[:, None] * ramp[None], np.float32([[k, 0, gx], [0, k, gy]]), (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
        # the whole photo
        far = self._evidence(r["big7"], r["pooled"], c)
        far = cv2.resize(far, (2 * SIZE, 2 * SIZE), interpolation=cv2.INTER_CUBIC)
        k = 2 * SIZE / max(h, w)
        nh, nw = max(1, round(h * k)), max(1, round(w * k))
        y, x = (2 * SIZE - nh) // 2, (2 * SIZE - nw) // 2
        far = cv2.resize(far[y:y + nh, x:x + nw], (w, h), interpolation=cv2.INTER_LINEAR)
        out = cv2.GaussianBlur(np.maximum(near, 0.6 * far), (0, 0), max(1.0, max(h, w) / 90))
        return np.clip(out / (out.max() + 1e-6), 0, 1)

    @staticmethod
    def overlay(im, heat, alpha=0.5):
        """warm colours where the evidence is"""
        stops = np.array([[255, 255, 255], [255, 236, 150], [255, 170, 40], [226, 45, 110], [150, 10, 90]], np.float32)
        x = heat * (len(stops) - 1)
        i = np.clip(x.astype(int), 0, len(stops) - 2)
        col = stops[i] + (stops[i + 1] - stops[i]) * (x - i)[..., None]
        a = np.clip(heat * 1.15, 0, 1)[..., None] * alpha * 1.4
        a = np.clip(a, 0, 0.92)
        base = im * (1 - 0.25 * alpha * (1 - heat[..., None]))
        return np.clip(base * (1 - a) + col * a, 0, 255).astype(np.uint8)

    def predict_crops(self, crops):
        """names for ready-made 224 crops (used by the colour lab and the shape test)"""
        f = self.run(crops)
        p = softmax(self.species_logits(f) / self.t["temperature"])
        return [(self.classes[int(q.argmax())], float(q.max())) for q in p], p

    def shape_test(self, r):
        """Same flower, colours destroyed. If the answer stays the same, it was the shape and pattern that decided."""
        c = r["crop"]
        tests = [("Black and white", to_gray(c)), ("Painted yellow", repaint(c, 52)), ("Painted blue", repaint(c, 225)),
                 ("Colours turned", shift_hue(c, 140)), ("Negative", 255 - c), ("Upside down", c[::-1, ::-1].copy())]
        ans, p = self.predict_crops([t[1] for t in tests])
        return [dict(name=n, image=i, flower=a, prob=q) for (n, i), (a, q) in zip(tests, ans)]

    def scan(self, r, limit=16):
        """Name every flower in the photo, not only the main one. -> [dict(box, flower or other, prob, sure)], from left to right"""
        im, boxes = r["image"], r["every"][:limit]
        if not boxes:
            return []
        views = []
        for j in range(len(boxes)):
            c = self._view(im, r["outline"], boxes, j, 0.10)[0]
            views += [c, c[:, ::-1].copy(), self._view(im, r["outline"], boxes, j, 0.40)[0], to_gray(c)]
        f = self.run(views)
        out = []
        for j, b in enumerate(boxes):
            q = f[4 * j:4 * j + 4]
            gate = float(sigmoid(self.flower_logit(q[:3]).mean()))
            logits = self.species_logits(q)
            p = softmax((logits[:3].sum(0) + 0.4 * logits[3]) / 3.4 / self.t["temperature"])
            g, gg = self.general_probs(q[:3]).mean(0), self.general_probs(q[3:4])[0]
            i, other = int(p.argmax()), self._outside(g, gg)
            known = self._familiar(logits[:3].mean(0), logits[3], g, gg, float(p.max())) >= 0
            if gate < 0.5 and not (p.max() > 0.95 and known):
                continue
            if not known and other and other["firm"] and other["prob"] >= 0.5 * p.max():
                out.append(dict(box=b[1:], flower=None, other=other, prob=other["prob"], sure=False, kind=None))
            else:
                sure = bool(known and p[i] >= self.t["sure"])
                fid, _, kind = self._closest_kind(self.classes[i], q, [1, 1, 1, 0.4], sure)
                out.append(dict(box=b[1:], flower=fid, other=None, prob=float(p[i]), sure=sure, kind=kind))
        return sorted(out, key=lambda q: q["box"][0] + q["box"][2])

    # -------------------------------------------------- cut the flower out, like a pressed specimen
    @staticmethod
    def _refine(c, a, tall):
        """the rough outline a (0..1), drawn exactly along the edges in the picture c -> 0/1, at most 300 pixels long"""
        k = min(1.0, 300 / max(c.shape[:2]))
        s = cv2.resize(c, (max(2, round(c.shape[1] * k)), max(2, round(c.shape[0] * k))), interpolation=cv2.INTER_AREA)
        q = cv2.resize(a, (s.shape[1], s.shape[0]), interpolation=cv2.INTER_AREA)
        fine = (q > 0.5).astype(np.uint8)
        wide = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(3, int(0.09 * max(q.shape))) + 1,) * 2)
        for grow in ([True, False] if tall else [False]):
            g = np.full(q.shape, cv2.GC_PR_BGD, np.uint8)
            g[q > 0.45] = cv2.GC_PR_FGD
            g[q > 0.93] = cv2.GC_FGD
            far = q < 0.06
            if grow:                                        # near the outline the colours decide, so that a tip or a rim is not cut off
                far &= cv2.dilate((q > 0.5).astype(np.uint8), wide) == 0
            g[far] = cv2.GC_BGD
            if (g == cv2.GC_FGD).sum() <= 50 or (g == cv2.GC_BGD).sum() <= 50:
                continue
            try:
                bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
                cv2.grabCut(cv2.cvtColor(s, cv2.COLOR_RGB2BGR), g, None, bg, fg, 3, cv2.GC_INIT_WITH_MASK)
            except cv2.error:
                continue
            t = ((g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD)).astype(np.uint8)
            t = cv2.morphologyEx(t, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            n, lab, st, _ = cv2.connectedComponentsWithStats(t, connectivity=8)
            if n > 1:                                       # drop crumbs
                big = st[1:, 4].max()
                t = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 0.08 * big]).astype(np.uint8)
            both = (t & fine).sum() / max(1, (t | fine).sum())
            if both > 0.55 and (not grow or t.sum() < 1.4 * fine.sum()):       # much more than the outline would be the ground behind it
                return t
        return fine

    def cut_out(self, r, size=520):
        """RGBA picture of the main flower without its background"""
        im, m = r["image"], self.main_mask(r)
        h, w = im.shape[:2]
        x0, y0, x1, y1 = r["box"]
        side, slim = max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0)
        tall = side > 0.3 * max(h, w) and side > 1.2 * slim and len(r["boxes"]) == 1      # the edge may still run past the box
        mx, my = (0.1 * side, 0.1 * side) if tall else (0.06 * (x1 - x0), 0.06 * (y1 - y0))
        x0, y0, x1, y1 = int(max(0, x0 - mx)), int(max(0, y0 - my)), int(min(w, x1 + mx)), int(min(h, y1 + my))
        first = None
        for again in range(5 if tall else 1):               # a tip that touches the edge of the cut-out goes on behind it: take more of the photo and look again
            c, a = im[y0:y1, x0:x1], m[y0:y1, x0:x1]
            fine = self._refine(c, a, tall)
            part = fine.sum() / fine.size * c.shape[0] * c.shape[1]
            first = first or max(1.0, part)
            step = int(0.12 * side)
            line = max(3, round(0.012 * max(fine.shape)))
            top, left, down, right = fine[:2].sum() > line, fine[:, :2].sum() > line, fine[-2:].sum() > line, fine[:, -2:].sum() > line
            wider = (max(0, x0 - step * left), max(0, y0 - step * top), min(w, x1 + step * right), min(h, y1 + step * down))
            if part > 1.6 * first or wider == (x0, y0, x1, y1):
                break
            seen = cv2.resize(fine.astype(np.float32), (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)
            m = m.copy()
            m[y0:y1, x0:x1] = np.maximum(a, 0.9 * seen)
            x0, y0, x1, y1 = wider
        if fine.mean() < 0.03:                              # no clear outline: keep the photo as it is, never an empty page
            fine[:] = 1
        k2 = size / max(c.shape[:2])
        c = cv2.resize(c, (max(2, round(c.shape[1] * k2)), max(2, round(c.shape[0] * k2))), interpolation=cv2.INTER_AREA if k2 < 1 else cv2.INTER_CUBIC)
        alpha = cv2.resize(fine.astype(np.float32), (c.shape[1], c.shape[0]), interpolation=cv2.INTER_CUBIC)
        alpha = cv2.GaussianBlur(alpha, (0, 0), max(1.2, size / 260))
        alpha = np.clip((alpha - 0.42) / 0.26, 0, 1)
        out = np.dstack([c, (alpha * 255).astype(np.uint8)])
        ys, xs = np.where(alpha > 0.3)                      # trim the empty paper around the flower
        if len(ys) > 50:
            p = size // 60
            out = out[max(0, ys.min() - p):ys.max() + p + 1, max(0, xs.min() - p):xs.max() + p + 1]
        return out
