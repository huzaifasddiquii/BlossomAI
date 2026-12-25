"""Flower library: every flower the app knows, with filters. ?flower=lotus opens one directly."""
import datetime
import json
import os

import streamlit as st

import fresh

fresh.check()

import export               # noqa: E402
import ui                   # noqa: E402
from glyphs import glyph    # noqa: E402

ui.frame("Flower library, BlossomAI")
ui.top_bar(2)


@st.cache_data
def load(name, version):
    return json.load(open(os.path.join(ui.APP_DIR, "data", name), encoding="utf-8"))


F = load("flowers.json", ui.changed("data/flowers.json"))
KINDS = load("kinds.json", ui.changed("data/kinds.json"))
now = datetime.date.today().month
chosen = next((f for f in F if f["id"] == st.query_params.get("flower")), None)

if chosen:
    f = chosen
    ui.show(f"<div class='sheet'><div class='press'><div class='specimen'>{glyph(f['id'], 330)}{ui.TAPES}</div></div>"
            f"<div class='label'>{ui.label(f, 'From the library')}{ui.warning(f)}</div></div>")
    a, b, c, _ = st.columns([1.2, 1, 1.2, 1])
    if a.button("Back to all flowers", type="primary", width="stretch"):
        st.query_params.clear()
        st.rerun()
    b.link_button("Read on Wikipedia", ui.wiki_url(f), width="stretch")
    c.link_button("Check with Kew Gardens", ui.kew_url(f), width="stretch")
    ui.sources(f)
    ui.all_kinds(f, KINDS)
    ui.about(f, now)
    ui.world_map(f["sci"], ui.accent(f))
    same = [g for g in F if g["family"] == f["family"] and g["id"] != f["id"]][:6]
    if same:
        ui.show(f"<h2>From the same family</h2><p class='lede'>{ui.esc(f['family'])}, the {ui.esc(f['family_common'].lower())}.</p>" + ui.shelf(same))
    ui.footer()
    st.stop()

ui.show(f"<h2 style='margin-top:1rem'>Flower library</h2><p class='lede'>All {len(F)} flowers the app knows. Open one to read its season, uses and story.</p>")
a, e, b, c, d = st.columns([1.5, 1, 1, 1, 1])
q = a.text_input("Search", placeholder="Name, Hindi name, family or use").strip().lower()
which = e.selectbox("Show", ["All flowers", "Rare or unusual"])
month = b.selectbox("In bloom", ["Any month", f"Now ({ui.LONG[now - 1]})"] + ui.LONG)
use = c.selectbox("Used for", ["Anything"] + [ui.USE_NAMES[k] for k in ui.USE_NAMES])
safe = d.selectbox("Safety", ["All", "No known poison", "Take care (mild)", "Poisonous"])


def keep(f):
    if which != "All flowers" and not f.get("rare"):
        return False
    if q and q not in " ".join([f["name"], f["hindi"], f["also"], f["sci"], f["family"], f["family_common"], " ".join(t for _, t in f["uses"])] + [f"{k['name']} {k['local']} {k['sci']}" for k in KINDS if k["parent"] == f["id"]]).lower():
        return False
    if month != "Any month":
        m = now if month.startswith("Now") else ui.LONG.index(month) + 1
        if m not in f["months"]:
            return False
    if use != "Anything" and use not in [ui.USE_NAMES[k] for k, _ in f["uses"]]:
        return False
    return {"All": True, "No known poison": f["tox"] == 0, "Take care (mild)": f["tox"] == 1, "Poisonous": f["tox"] >= 2}[safe]


FIRST = 120       # all drawings at once are heavy for a phone, so the rest waits for a click
hits = sorted((f for f in F if keep(f)), key=lambda f: f["name"])
picked = [ui.LONG[now - 1] if month.startswith("Now") else "" if month == "Any month" else month, "" if safe == "All" else safe.split(" (")[0], "" if use == "Anything" else use, "" if which == "All flowers" else "rare", q[:24]]
if hits:
    everything = st.session_state.get("every_flower") or len(hits) <= FIRST
    count = f"{len(hits)} flower{'s' if len(hits) != 1 else ''}" + ("" if everything else f", the first {FIRST} from A to Z")
    ui.show(f"<p class='soft' style='margin:14px 0 6px'>{count}</p>")
    # the files are made when somebody presses the button, always for the flowers that the filters leave
    name = export.file_name(*picked)
    one, two, view = st.columns([1.35, 1.35, 1.3], vertical_alignment="center")
    these = "all flowers" if len(hits) == len(F) else f"{'these ' if len(hits) > 1 else 'this '}{len(hits) if len(hits) > 1 else ''} flower{'s' if len(hits) > 1 else ''}".replace("  ", " ")
    one.download_button(f"Download {these} (.csv)", lambda: export.as_csv(hits), file_name=name + ".csv", mime="text/csv", type="primary", width="stretch", on_click="ignore",
                        help="One row per flower with its season, safety, uses, and the links to Wikipedia and Kew Gardens")
    two.download_button("Same table for Excel (.xlsx)", lambda: export.as_excel(hits), file_name=name + ".xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", on_click="ignore",
                        help="In this file the links can be clicked")
    listed = view.toggle("Show as a list with links", key="as_list")
    if listed:
        ui.link_table(hits)
    else:
        ui.show(ui.shelf(hits if everything else hits[:FIRST]))
        if not everything:
            _, middle, _ = st.columns([1, 1, 1])
            if middle.button(f"Show all {len(hits)} flowers", type="primary", width="stretch"):
                st.session_state["every_flower"] = True
                st.rerun()
else:
    st.info("No flower matches these filters. Clear the search or choose another month.")
ui.footer()
