"""The share card: a portrait picture (1080 x 1350) for WhatsApp and Instagram, with the pressed flower, its name and one story."""
import io
import os
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

APP_DIR = os.path.dirname(os.path.abspath(__file__))
URL = "https://blossomai.streamlit.app"
W, H = 1080, 1350
LOOK = {False: dict(art="day_tall.webp", bough="bough_day.webp", title=(122, 22, 66), text=(69, 26, 46), soft=(124, 82, 99), line=(207, 31, 99)),
        True: dict(art="night_tall.webp", bough="bough_night.webp", title=(255, 230, 238), text=(253, 241, 244), soft=(198, 216, 206), line=(255, 157, 189))}


def font(name, size):
    return ImageFont.truetype(os.path.join(APP_DIR, "assets", "fonts", name + ".ttf"), size)


def wrap(d, text, f, width):
    lines, line = [], ""
    for w in text.split():
        if d.textlength(f"{line} {w}".strip(), font=f) > width and line:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return lines + [line]


def two_scripts(d, y, text, size, fill, width):
    """one centred line with Latin and Devanagari letters; each script has its own font file"""
    parts = [p for p in re.split(r"([\u0900-\u097f][\u0900-\u097f\u200c\u200d ,]*)", text) if p]
    pick = lambda p, s: font("Mukta-Devanagari-Bold" if "\u0900" <= p[0] <= "\u097f" else "Mukta-Bold", s)
    while size > 24 and sum(d.textlength(p, font=pick(p, size)) for p in parts) > width:
        size -= 2
    x = (W - sum(d.textlength(p, font=pick(p, size)) for p in parts)) / 2
    for p in parts:
        d.text((x, y + size), p, font=pick(p, size), fill=fill, anchor="ls")
        x += d.textlength(p, font=pick(p, size))


def qr_code(size, dark):
    """square code that opens the app"""
    q = cv2.QRCodeEncoder_create().encode(URL)
    q = cv2.resize(q, None, fx=max(1, size // q.shape[0]), fy=max(1, size // q.shape[0]), interpolation=cv2.INTER_NEAREST)
    im = Image.new("RGB", (q.shape[1], q.shape[0]), "white")
    im.paste(dark, mask=Image.fromarray(255 - q))
    return im


def share_card(name, second, sci, blooms, story, cut, night=False):
    """second = local name, blooms and story may be empty; cut = RGBA picture of the flower. Returns PNG bytes"""
    c = LOOK[night]
    art = os.path.join(APP_DIR, "static", "art")
    im = Image.open(os.path.join(art, c["art"])).convert("RGB")
    k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    b = Image.open(os.path.join(art, c["bough"]))
    b = b.resize((620, round(620 * b.height / b.width)), Image.LANCZOS)
    im.paste(b, (W - 620, -18), b)
    d = ImageDraw.Draw(im)
    d.text((64, 50), "BlossomAI", font=font("RozhaOne-Regular", 52), fill=c["title"])

    # the flower with a soft shadow
    f = Image.fromarray(cut)
    k = min(760 / f.width, 600 / f.height)
    f = f.resize((max(1, round(f.width * k)), max(1, round(f.height * k))), Image.LANCZOS)
    x, y = (W - f.width) // 2, 128 + (600 - f.height) // 2
    shadow = Image.new("L", (W, H))
    shadow.paste(f.getchannel("A").point(lambda v: v * 45 // 100), (x + 6, y + 22))
    im.paste((40, 8, 24) if not night else (0, 0, 0), mask=shadow.filter(ImageFilter.GaussianBlur(20)))
    im.paste(f, (x, y), f)

    y, size = 762, 104
    while size > 54 and (d.textlength(name, font=font("RozhaOne-Regular", size)) > W - 128):
        size -= 4
    d.text((W / 2, y), name, font=font("RozhaOne-Regular", size), fill=c["title"], anchor="ma")
    y += round(size * 1.22)
    if not features.check("raqm"):                       # without it the letters of Hindi would stand in the wrong order
        second = second.split(" (")[0]
    if second and second != name:
        two_scripts(d, y, second, 42, c["line"], W - 128)
        y += 62
    if sci:
        d.text((W / 2, y), sci, font=font("Mukta-Regular", 34), fill=c["soft"], anchor="ma")
        y += 60
    d.line((W / 2 - 60, y + 6, W / 2 + 60, y + 6), fill=c["line"], width=4)
    y += 30
    g = font("Mukta-Regular", 36)
    for line in wrap(d, story, g, W - 170)[:3 if y < 1050 else 2] if story else []:
        d.text((W / 2, y), line, font=g, fill=c["text"], anchor="ma")
        y += 50

    q = qr_code(132, (69, 26, 46))
    card = Image.new("RGB", (q.width + 20, q.height + 20), "white")
    card.paste(q, (10, 10))
    im.paste(card, (W - card.width - 56, H - card.height - 50))
    g = font("Mukta-Regular", 30)
    left = H - 50 - 44
    d.text((64, left), "Name your own flower: blossomai.streamlit.app", font=font("Mukta-Bold", 30), fill=c["text"])
    for i, line in enumerate(reversed(wrap(d, blooms, g, W - 360)[:2] if blooms else [])):
        d.text((64, left - 46 * (i + 1)), line, font=g, fill=c["soft"])
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()
