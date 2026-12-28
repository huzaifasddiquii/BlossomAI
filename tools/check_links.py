"""Opens every Wikipedia link of the app and says which ones are wrong. GitHub runs it once a month (Actions, "links").

    python tools/check_links.py

The page must exist and must be about a plant (Dracula is an orchid here, not a novel). For every poisonous flower the
page that serves as proof must really contain the word that the link jumps to. The Kew Gardens links need no visit: their
page numbers come from Kew's own list of all plant names, and Kew's website does not answer programs."""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = {"User-Agent": "BlossomAI-link-check/1.0 (https://github.com/huzaifasddiquii/BlossomAI; student project)"}
PLANT = re.compile(r"plant|grape|wattle|oak|wheat|sugar substitute|root|cashew|elm|growth patterns|orchid|cact|tree|shrub|flower|herb|vine|lil(y|ies)|rose|genus|species|cultivar|hybrid|grass|fern|palm|legume|crop|fruit|vegetable|spice|succulent|conifer|moss|alga|weed|berry|bean", re.I)


def read(name):
    return json.load(open(os.path.join(HERE, "data", name), encoding="utf-8"))


def get(url, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(4 * (n + 1))
        except Exception:
            time.sleep(4 * (n + 1))
    return {"failed": url}


def wiki(**q):
    return get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", format="json", formatversion=2, redirects=1, **q)))


def pages(titles):
    """title -> (final title, short description), or None when there is no such page"""
    out = {}
    for i in range(0, len(titles), 50):
        d = wiki(prop="description|pageprops", ppprop="disambiguation", titles="|".join(titles[i:i + 50])).get("query", {})
        move = {m["from"]: m["to"] for m in d.get("normalized", [])}
        move.update({m["from"]: m["to"] for m in d.get("redirects", [])})
        have = {p["title"]: p for p in d.get("pages", [])}
        for t in titles[i:i + 50]:
            u = t
            for _ in range(4):
                u = move.get(u, u)
            p = have.get(u)
            out[t] = None if not p or p.get("missing") or p.get("invalid") else (u, "DISAMBIGUATION" if "disambiguation" in p.get("pageprops", {}) else p.get("description", ""))
        time.sleep(.4)
    return out


def main():
    flowers, kinds, more, links = read("flowers.json"), read("kinds.json"), read("more_plants.json"), read("links.json")
    bad = 0
    own = {f["sci"]: f["name"] for f in flowers} | {k["sci"]: k["name"] for k in kinds if " Group" not in k["sci"] and "'" not in k["sci"]}
    rest = {v[1]: v[0] for v in more.values() if v[1] and v[1] not in own}
    title = lambda s: links["wiki"].get(s, s)
    todo = [s for s in list(own) + list(rest) if title(s)]
    P = pages(sorted({title(s) for s in todo}))
    for s in todo:
        p = P[title(s)]
        if p is None or p[1] == "DISAMBIGUATION" or p[1] and not PLANT.search(p[1]):
            bad += s in own
            print("WIKIPEDIA", "library" if s in own else "other", "|", s, "|", title(s), "|", "no page" if p is None else p[1], flush=True)
    print(len(todo), "Wikipedia pages looked up", flush=True)
    texts = {}
    for f in flowers:
        proof = links["poison"].get(f["id"])
        if f["tox"] and not proof:
            print("NO PROOF", f["id"], "level", f["tox"], flush=True)
            bad += f["tox"] > 1
        elif proof:
            page, word = (title(f["sci"]), proof) if isinstance(proof, str) else proof
            if page not in texts:
                q = wiki(prop="extracts", explaintext=1, titles=page).get("query", {}).get("pages", [{}])[0]
                texts[page] = q.get("extract", "")
                time.sleep(.1)
            if not re.search(rf"\b{re.escape(word)}\b", texts[page]):
                bad += 1
                print("PROOF", f["id"], "|", page, "| does not contain", word, flush=True)
    print(len(texts), "proof pages read", flush=True)
    print("All links are right." if not bad else f"{bad} links need a look.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
