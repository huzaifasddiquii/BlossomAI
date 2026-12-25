"""After an update from GitHub the server may keep running with the old modules in memory, next to the new pages.
Every page calls check() first; it throws the old modules out, so that they are read again."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
MODULES = ("ui", "glyphs", "report", "share", "export", "second_opinion", "flower_engine")


def _times():
    return {m: os.path.getmtime(os.path.join(ROOT, m + ".py")) for m in MODULES}


def _drop():
    for m in MODULES:
        sys.modules.pop(m, None)


def check():
    global SEEN
    now = _times()
    if now != SEEN:
        SEEN = now
        _drop()


_drop()                    # loaded before this file: they belong to an older version
SEEN = _times()
