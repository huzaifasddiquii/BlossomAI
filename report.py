"""The herbarium sheet as a one-page A4 PDF: the cut-out flower on paper, a printed label and the facts."""
import datetime
import io
import os

import numpy as np
from fpdf import FPDF
from PIL import Image

APP_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(APP_DIR, "assets", "fonts")
INK, SOFT, RANI, LINE, PAPER = (20, 50, 42), (77, 102, 91), (168, 18, 80), (196, 211, 198), (252, 253, 249)
WARN = {1: ("Take care", (217, 138, 0)), 2: ("Poisonous", (210, 73, 26)), 3: ("Very poisonous", (179, 18, 29))}
MONTHS = "JFMAMJJASOND"


def local_name(f):
    """local names in Latin letters (the PDF font has no Devanagari)"""
    return f["hindi"].split(" (")[0]


def build_sheet(f, r, source="photo"):
    pdf = FPDF("P", "mm", "A4")
    pdf.set_auto_page_break(False)
    pdf.add_font("rozha", "", os.path.join(FONTS, "RozhaOne-Regular.ttf"))
    pdf.add_font("mukta", "", os.path.join(FONTS, "Mukta-Regular.ttf"))
    pdf.add_font("mukta", "B", os.path.join(FONTS, "Mukta-Bold.ttf"))
    pdf.set_title(f"PetalPrint: {f['name']}")
    pdf.set_author("PetalPrint")
    pdf.add_page()
    pdf.set_fill_color(*PAPER)
    pdf.rect(0, 0, 210, 297, "F")

    # the pressed flower
    im = Image.fromarray(r["cut"])
    w, h = im.size
    k = min(94 / w, 116 / h)
    W, H = w * k, h * k
    x, y = 13 + (94 - W) / 2, 15 + (116 - H) / 2
    buf = io.BytesIO()
    im.save(buf, "PNG")
    pdf.image(buf, x, y, W, H)
    pdf.set_fill_color(247, 231, 180)
    for cx, cy, a in ((x + 6, y + 5, 40), (x + W - 6, y + H - 5, 40), (x + W - 7, y + 6, -38)):
        with pdf.rotation(a, cx, cy):
            pdf.rect(cx - 9, cy - 2.3, 18, 4.6, "F")

    # the label
    L, R = 114, 196
    pdf.set_xy(L, 17)
    pdf.set_text_color(*SOFT)
    pdf.set_font("mukta", "", 11)
    how = {"extended": "Recognised from the extended list"}.get(r.get("source"), "Identified" if r["verdict"] == "flower" else "Not certain, possibly")
    pdf.cell(R - L, 5, f"{how}, {min(99, round(100 * r['prob']))}% match", new_x="LEFT", new_y="NEXT")
    pdf.set_text_color(*INK)
    size = 30
    pdf.set_font("rozha", "", size)
    while max(pdf.get_string_width(p) for p in f["name"].split()) > R - L - 2:
        size -= 2
        pdf.set_font("rozha", "", size)
    pdf.multi_cell(R - L, size * .37, f["name"], align="L", new_x="LEFT", new_y="NEXT")
    pdf.ln(1)
    pdf.set_x(L)
    pdf.set_text_color(*RANI)
    pdf.set_font("mukta", "B", 13)
    pdf.multi_cell(R - L, 6, local_name(f), align="L", new_x="LEFT", new_y="NEXT")
    pdf.set_text_color(*INK)
    pdf.set_font("mukta", "", 12)
    pdf.multi_cell(R - L, 6, f"{f['sci']}{' species' if f['genus_level'] else ''} {f['authors']}", align="L", new_x="LEFT", new_y="NEXT")
    pdf.ln(2)
    pdf.set_draw_color(*INK)
    pdf.set_line_width(.5)
    pdf.line(L, pdf.get_y(), R, pdf.get_y())
    pdf.set_line_width(.2)
    pdf.set_draw_color(*LINE)
    for a, b in (("Family", f"{f['family']} ({f['family_common'].lower()})"), ("Kind of plant", f["kind"]), ("Native to", f["native"]), ("Blooms", f["season"]), ("Date", datetime.date.today().strftime("%d %B %Y"))):
        y0 = pdf.get_y() + 1.2
        pdf.set_xy(L, y0)
        pdf.set_text_color(*SOFT)
        pdf.set_font("mukta", "", 10)
        pdf.cell(24, 5, a)
        pdf.set_text_color(*INK)
        pdf.set_font("mukta", "B", 10)
        pdf.set_xy(L + 24, y0)
        pdf.multi_cell(R - L - 24, 4.7, b, align="L", new_x="LEFT", new_y="NEXT")
        pdf.line(L, pdf.get_y() + 1, R, pdf.get_y() + 1)
        pdf.set_y(pdf.get_y() + .6)

    # twelve little squares: months in bloom
    y0 = max(pdf.get_y() + 5, 138)
    for i in range(12):
        on = i + 1 in f["months"]
        pdf.set_fill_color(*((201, 24, 91) if on else (221, 232, 223)))
        pdf.rect(14 + i * 7.6, y0, 6.8, 6.8, "F")
        pdf.set_text_color(*((255, 255, 255) if on else SOFT))
        pdf.set_font("mukta", "B" if on else "", 9)
        pdf.set_xy(14 + i * 7.6, y0 + .2)
        pdf.cell(6.8, 6.6, MONTHS[i], align="C")

    # facts
    def block(title, text, x, y, w):
        pdf.set_xy(x, y)
        pdf.set_text_color(*INK)
        pdf.set_font("rozha", "", 17)
        pdf.cell(w, 8.4, title, new_x="LEFT", new_y="NEXT")
        pdf.set_font("mukta", "", 11.8)
        for t in (text if isinstance(text, list) else [text]):
            pdf.set_x(x)
            pdf.multi_cell(w, 5.5, t, align="L", new_x="LEFT", new_y="NEXT")
            pdf.ln(1.3)
        return pdf.get_y()
    y1 = max(pdf.get_y(), y0) + 11
    a = block("What makes it special", f["about"], 14, y1, 92)
    b = block("What it is used for", [f"{t}" for _, t in f["uses"]], L, y1, R - L)
    b = block("Where the name comes from", f["origin"], L, b + 2, R - L)
    a = block("How to recognise it", f["pattern"], 14, a + 2, 92)
    y2 = max(a, b) + 2
    y3 = block("When it was discovered", f['discovered'], 14, y2, R - 14)
    if f["tox"]:
        t, c = WARN[f["tox"]]
        pdf.set_fill_color(*c)
        pdf.rect(14, y3 + 1.6, 2, 6.6, "F")
        pdf.set_xy(18.5, y3 + 2.2)
        pdf.set_text_color(*INK)
        pdf.set_font("mukta", "B", 10.5)
        pdf.cell(pdf.get_string_width(t + ". ") + 1.5, 5.4, t + ".")
        pdf.set_font("mukta", "", 10.5)
        pdf.cell(0, 5.4, f["note"])
    pdf.set_xy(14, 285)
    pdf.set_text_color(*SOFT)
    pdf.set_font("mukta", "", 8.5)
    pdf.cell(0, 4, "Made with PetalPrint. Names can be wrong. Never eat a plant or use it as medicine because of a photo.")
    return bytes(pdf.output())
