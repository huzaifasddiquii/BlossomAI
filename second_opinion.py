"""A second opinion from Pl@ntNet (my.plantnet.org), a free service of French research institutes that knows many thousands of plants.
It is only used when the owner of the app has put a key into the settings:  PLANTNET_KEY = "..."  in the Streamlit secrets."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid

import cv2

API = "https://my-api.plantnet.org/v2/identify/all"
THANKS = "The image-based plant species identification service used, is based on the Pl@ntNet recognition API, regularly updated and accessible through the site https://my.plantnet.org/"


def key():
    """the key from the Streamlit secrets or the environment; empty = the feature is off"""
    if os.environ.get("PLANTNET_KEY"):
        return os.environ["PLANTNET_KEY"].strip()
    try:
        import streamlit as st
        return str(st.secrets.get("PLANTNET_KEY", "")).strip()
    except Exception:                                    # no secrets file at all
        return ""


def _form(jpeg):
    mark = uuid.uuid4().hex
    head = f'--{mark}\r\nContent-Disposition: form-data; name="organs"\r\n\r\nflower\r\n--{mark}\r\nContent-Disposition: form-data; name="images"; filename="flower.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
    return head.encode() + jpeg + f"\r\n--{mark}--\r\n".encode(), f"multipart/form-data; boundary={mark}"


def ask(im, api_key, results=3, timeout=15):
    """im: RGB photo. -> dict(state, names): 'ok' with names = [dict(sci, common, family, genus, score)], or 'nothing', 'full' (no questions left today), 'key', 'offline'"""
    k = min(1.0, 1280 / min(im.shape[:2]))
    im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
    body, kind = _form(cv2.imencode(".jpg", cv2.cvtColor(im, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes())
    url = API + "?" + urllib.parse.urlencode({"api-key": api_key, "nb-results": results, "lang": "en"})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, {"Content-Type": kind}), timeout=timeout) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        return dict(state={404: "nothing", 429: "full", 401: "key", 403: "key"}.get(e.code, "offline"), names=[])
    except (OSError, ValueError):
        return dict(state="offline", names=[])
    names = []
    for x in d.get("results", [])[:results]:
        s = x["species"]
        names.append(dict(sci=s["scientificNameWithoutAuthor"], common=(s.get("commonNames") or [""])[0], family=s["family"]["scientificNameWithoutAuthor"], genus=s["genus"]["scientificNameWithoutAuthor"], score=float(x["score"])))
    return dict(state="ok" if names else "nothing", names=names)


def in_library(sci, flowers):
    """our own sheet for this plant: the same species, or a sheet that stands for its whole genus"""
    by = {f["sci"].replace("× ", ""): f["id"] for f in flowers.values()}
    return by.get(sci.replace("× ", "")) or by.get(sci.split()[0])
