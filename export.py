"""The flowers of the library as a table: a .csv file, and an Excel file whose links can be clicked."""
import csv
import io
import re

import ui

SAFETY = {0: "No known poison", 1: "Take care", 2: "Poisonous", 3: "Very poisonous"}
COLUMNS = ["Flower", "Hindi name", "Scientific name", "Family", "Blooms", "Months in bloom", "Safety", "Why", "Wikipedia", "Wikipedia, where it says so", "Kew Gardens", "Used for", "Grows wild in", "Rare or unusual"]


def rows(flowers):
    return [[f["name"], f["hindi"], f["sci"], f"{f['family']} ({f['family_common'].lower()})", f["season"].rstrip("."), ", ".join(ui.MONTHS[m - 1] for m in f["months"]),
             SAFETY[f["tox"]], f["note"], ui.wiki_url(f), ui.proof_url(f) or "", ui.kew_url(f), "; ".join(f"{ui.USE_NAMES[k]}: {t}" for k, t in f["uses"]), f["native"], "Yes" if f.get("rare") else "No"] for f in flowers]


def as_csv(flowers):
    """with a mark at the start that tells Excel to read the Hindi names correctly"""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\r\n")
    w.writerow(COLUMNS)
    w.writerows(rows(flowers))
    return out.getvalue().encode("utf-8-sig")


def as_excel(flowers):
    import xlsxwriter
    out = io.BytesIO()
    book = xlsxwriter.Workbook(out, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
    sheet = book.add_worksheet("Flowers")
    head = book.add_format(dict(bold=True, bg_color="#7A1642", font_color="#FFFFFF", valign="vcenter"))
    cell, link = book.add_format(dict(text_wrap=True, valign="top")), book.add_format(dict(font_color="#0563C1", underline=1, valign="top"))
    colour = {"Take care": "#FBE9C6", "Poisonous": "#F8D3C4", "Very poisonous": "#EFB3B3"}
    marked = {k: book.add_format(dict(bold=True, valign="top", bg_color=c)) for k, c in colour.items()}
    for i, (name, width) in enumerate(zip(COLUMNS, (26, 30, 28, 32, 34, 24, 16, 44, 18, 26, 18, 44, 36, 10))):
        sheet.set_column(i, i, width)
        sheet.write(0, i, name, head)
    data = rows(flowers)
    words = {8: "Open the page", 9: "Open at that line", 10: "Open the page"}
    for n, row in enumerate(data, 1):
        for i, v in enumerate(row):
            if i in words and v:
                sheet.write_url(n, i, v, link, words[i])
            else:
                sheet.write_string(n, i, v, marked.get(v, cell) if i == 6 else cell)
    sheet.freeze_panes(1, 1)
    sheet.autofilter(0, 0, max(1, len(data)), len(COLUMNS) - 1)
    book.close()
    return out.getvalue()


def file_name(*words):
    """blossomai_march_poisonous"""
    words = [re.sub(r"[^a-z0-9]+", "-", w.lower()).strip("-") for w in words]
    return "_".join(["blossomai"] + ([w for w in words if w] or ["all-flowers"]))
