"""python -m quadro selftest | demo <out_dir> | render beats.json <out_dir>"""
import json
import os
import sys
import time

from . import KINDS, estilos, render_still
from .auto import beat_from_text, direct

SAMPLES = [
    {"kind": "title", "kicker": "Chapter 1", "text": "The deal nobody took seriously", "year": "2000", "label": "$50 MILLION"},
    {"kind": "stat", "value": "$5.9B", "text": "revenue at the peak", "trend": "down"},
    {"kind": "chart", "type": "line", "title": "Stores", "points": [["1990", 1500], ["2004", 9094], ["2010", 4500], ["2014", 300]]},
    {"kind": "timeline", "events": [["1985", "First store"], ["2000", "The offer"], ["2010", "Bankrupt"]], "focus": 1},
    {"kind": "compare", "left": {"name": "A", "value": "9,000", "icon": "store"}, "right": {"name": "B", "value": "0", "icon": "truck"}, "winner": "right"},
    {"kind": "list", "title": "Three mistakes", "items": ["Late fees", "No mail order", "Too many stores"]},
    {"kind": "object", "objects": ["phone", "camera"], "text": "Two products, one market"},
    {"kind": "map", "focus": "europe", "highlight": ["Germany"], "pins": ["Berlin"], "arrows": [["Paris", "Moscow"]]},
    {"kind": "blueprint", "object": "suspension_bridge", "forces": [{"type": "wind", "from": "left"}], "crack": True, "callouts": ["Main cable"]},
    {"kind": "space", "bodies": [{"type": "earth"}, {"type": "jupiter"}], "layout": "row"},
    {"kind": "document", "title": "Operation X", "stamp": "TOP SECRET", "date": "1961"},
    {"kind": "photo", "query": "jupiter"},
]


def selftest():
    import tempfile
    t = time.time()
    n = 0
    with tempfile.TemporaryDirectory() as d:
        for st in estilos.STYLES:
            for i, b in enumerate(SAMPLES):
                for W, H in ((1920, 1080), (1080, 1920)):
                    p = os.path.join(d, f"{st}-{i}-{W}.jpg")
                    render_still(b, p, W, H, None, i, st)
                    assert os.path.getsize(p) > 20000, p
                    n += 1
        for st in estilos.STYLES:   # rules never crash and always give a kind of this style (or title)
            bs = direct([{"say": s} for s in ("In 1962 the Soviet Union sent missiles to Cuba.", "Revenue fell 40 percent.",
                                              "The bridge started to twist in the wind.", "Jupiter could hold 1,300 Earths.",
                                              "Nobody noticed.")], None, None, style=st)
            for b in bs:
                assert b["kind"] in estilos.STYLES[st]["kinds"] or b["kind"] == "title", (st, b)
    print(f"quadro selftest ok: {n} stills in {time.time() - t:.1f}s")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "demo":
        out = sys.argv[2] if len(sys.argv) > 2 else "quadro-demo"
        for st in estilos.STYLES:
            for i, b in enumerate(SAMPLES):
                render_still(b, os.path.join(out, f"{st}-{i:02d}_h.jpg"), 1920, 1080, None, i, st)
                render_still(b, os.path.join(out, f"{st}-{i:02d}_v.jpg"), 1080, 1920, None, i, st)
        print("demo in", out)
    elif cmd == "render":
        beats = json.load(open(sys.argv[2]))
        out = sys.argv[3]
        for i, b in enumerate(beats):
            render_still(b, os.path.join(out, f"{i:03d}_h.jpg"), 1920, 1080, None, i)
            render_still(b, os.path.join(out, f"{i:03d}_v.jpg"), 1080, 1920, None, i)
