"""Opens every link of the app and says which ones are wrong. GitHub runs it once a month (Actions, "links").

    python tools/check_links.py            # Wikipedia and Kew Gardens
    python tools/check_links.py wikipedia  # only Wikipedia, about one minute

Wikipedia: the page exists, it is about a plant (Dracula is an orchid here, not a novel), and for every poisonous
flower the page itself speaks of poison. Kew Gardens: the page exists and gives the same family as the app."""
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = {"User-Agent": "BlossomAI-link-check/1.0 (https://github.com/huzaifasddiquii/BlossomAI; student project)"}
PLANT = re.compile(r"plant|orchid|cact|tree|shrub|flower|herb|vine|lil(y|ies)|rose|genus|species|cultivar|hybrid|grass|fern|palm|legume|crop|fruit|vegetable|spice|succulent|conifer|moss|alga|weed|berry|bean", re.I)
POISON = re.compile(r"\b(poisonous|toxic|poisoning|poison|toxicity|toxins?|alkaloids?|irritat\w+|dermatitis)\b", re.I)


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
    own = {f["sci"]: f["name"] for f in flowers} | {k["sci"]: k["name"] for k in kinds if " Group" not in k["sci"]}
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
    for f in flowers:
        if f["tox"]:
            q = wiki(prop="extracts", explaintext=1, titles=title(f["sci"])).get("query", {}).get("pages", [{}])[0]
            text = q.get("extract", "")
            m = POISON.findall(text)
            word = links["poison"].get(f["id"])
            if word is None or (word and not re.search(rf"\b{re.escape(word)}\b", text)):
                bad += 1
                print("POISON", f["id"], "level", f["tox"], "|", title(f["sci"]), "|", ",".join(dict.fromkeys(m)) or "NOTHING", "|", len(text), flush=True)
            time.sleep(.1)
    if "wikipedia" not in sys.argv[1:]:
        fam = {f["sci"]: f["family"] for f in flowers}

        def kew(s):
            d = get("https://powo.science.kew.org/api/2/taxon/urn:lsid:ipni.org:names:" + links["kew"][s])
            time.sleep(.5)
            if d is None or "failed" in d:
                return f"KEW | {s} | {links['kew'][s]} | {'no page' if d is None else 'no answer'}"
            a = d.get("accepted") or {}
            if s in fam and d.get("family", fam[s]) != fam[s]:
                return f"KEW | {s} | family {d.get('family')} instead of {fam[s]}"
            if d.get("name", "").replace("× ", "").replace("×", "") != s.replace("× ", ""):
                return f"KEW | {s} | the page is about {d.get('name')} {a.get('name', '')}"
        todo = [s for s in own if s in links["kew"]]
        with concurrent.futures.ThreadPoolExecutor(3) as ex:
            for line in filter(None, ex.map(kew, todo)):
                bad += 1
                print(line, flush=True)
        print(len(todo), "Kew pages looked up", flush=True)
        for s in own:
            if s not in links["kew"]:
                bad += 1
                print("KEW |", s, "| no number", flush=True)
    print("All links are right." if not bad else f"{bad} links need a look.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
