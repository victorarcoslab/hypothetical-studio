"""One style per channel: colours, fonts, background and which kinds of still the director may use."""
import math
import os

import skia

from .draw import Rng, col, fill, mix, stroke

COND = "BarlowCondensed-ExtraBold.ttf"
COND_S = "BarlowCondensed-SemiBold.ttf"
BOLD = "Barlow-Bold.ttf"
MED = "Barlow-Medium.ttf"

STYLES = {
    # Brandfall: business documentary. Charcoal, red for the fall, gold for the peak.
    "grafico": dict(
        bg=(20, 22, 27), bg2=(36, 39, 47), panel=(33, 36, 43), ink=(246, 246, 242), mute=(148, 154, 168),
        accent=(232, 59, 63), accent2=(246, 186, 30), good=(52, 199, 120), bad=(232, 59, 63), line=(70, 75, 88),
        land=(52, 56, 66), sea=(24, 27, 33), border=(96, 102, 118), hl=(232, 59, 63),
        display="ArchivoBlack-Regular.ttf", cond=COND, text=BOLD, small=MED, mono="IBMPlexMono-SemiBold.ttf",
        caps=True, bgkind="stripes",
        kinds=["title", "stat", "chart", "timeline", "compare", "object", "list", "map"]),
    # Breakpoint Files: engineering blueprint. Cobalt sheet, white line drawings, amber for loads, red for failure.
    "blueprint": dict(
        bg=(18, 62, 140), bg2=(12, 44, 104), panel=(24, 74, 160), ink=(240, 246, 255), mute=(160, 190, 235),
        accent=(255, 200, 60), accent2=(120, 220, 255), good=(120, 230, 160), bad=(255, 84, 84), line=(200, 222, 255),
        land=(30, 82, 168), sea=(16, 54, 124), border=(170, 200, 245), hl=(255, 200, 60),
        display=COND, cond=COND, text="IBMPlexMono-SemiBold.ttf", small="IBMPlexMono-Regular.ttf",
        mono="IBMPlexMono-SemiBold.ttf", caps=True, bgkind="grid",
        kinds=["blueprint", "title", "stat", "timeline", "chart", "compare", "map", "list"]),
    # Hypothetical Hours: deep space, scale diagrams.
    "espaco": dict(
        bg=(6, 8, 24), bg2=(28, 14, 58), panel=(20, 22, 50), ink=(244, 244, 255), mute=(160, 166, 210),
        accent=(110, 200, 255), accent2=(255, 168, 76), good=(120, 230, 170), bad=(255, 100, 110), line=(90, 100, 160),
        land=(60, 120, 90), sea=(24, 60, 120), border=(120, 170, 210), hl=(255, 168, 76),
        display="SpaceMono-Bold.ttf", cond=COND, text=BOLD,
        small=MED, mono="IBMPlexMono-SemiBold.ttf", caps=False, bgkind="stars",
        kinds=["space", "title", "stat", "compare", "timeline", "list", "photo", "chart"]),
    # Cold Front Files: Cold War dossier. Steel green, paper documents, red stamps.
    "dossie": dict(
        bg=(40, 48, 44), bg2=(26, 32, 30), panel=(56, 64, 58), ink=(236, 228, 206), mute=(168, 170, 150),
        accent=(206, 38, 42), accent2=(226, 196, 120), good=(130, 190, 120), bad=(206, 38, 42), line=(96, 106, 96),
        land=(196, 186, 150), sea=(58, 72, 70), border=(112, 104, 84), hl=(206, 38, 42), paper=(234, 224, 196),
        display=COND, cond=COND, text="CourierPrime-Bold.ttf", small="SpecialElite-Regular.ttf",
        mono="SpecialElite-Regular.ttf", caps=True, bgkind="noise",
        kinds=["map", "document", "title", "timeline", "stat", "compare", "object", "list"]),
    # Odd Atlas: friendly atlas. Teal sea, parchment land, coral highlight.
    "atlas": dict(
        bg=(150, 200, 208), bg2=(120, 178, 190), panel=(250, 244, 226), ink=(36, 34, 30), mute=(92, 98, 100),
        accent=(232, 92, 62), accent2=(40, 120, 140), good=(70, 150, 90), bad=(210, 60, 50), line=(110, 150, 160),
        land=(246, 236, 206), sea=(150, 200, 208), border=(150, 128, 100), hl=(232, 92, 62),
        display="ZillaSlab-Bold.ttf", cond=COND, text=BOLD, small=MED, mono="IBMPlexMono-SemiBold.ttf",
        caps=False, bgkind="sea",
        kinds=["map", "title", "stat", "compare", "list", "timeline", "chart"]),
}

NAMES = {"brandfall": "grafico", "breakpoint": "blueprint", "hypothetical": "espaco", "coldfront": "dossie",
         "oddatlas": "atlas"}


def _channel_style():
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "estilo_canal.txt")) as f:
            return f.read().strip()
    except OSError:
        return None


def get(name=None):
    name = name or os.environ.get("QUADRO_STYLE") or _channel_style() or "grafico"
    name = NAMES.get(name, name)
    s = dict(STYLES.get(name, STYLES["grafico"]))
    s["name"] = name if name in STYLES else "grafico"
    return s


def background(c, W, H, st, seed=0):
    k = st["bgkind"]
    r = Rng(seed + 11)
    sh = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(W * 0.3, H)],
                                        [col(st["bg"]), col(st["bg2"])])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=sh))
    if k == "grid":
        step = max(W, H) / 36
        for i in range(int(W / step) + 2):
            c.drawLine(i * step, 0, i * step, H, stroke((255, 255, 255), 2 if i % 5 == 0 else 1, 34 if i % 5 == 0 else 16))
        for j in range(int(H / step) + 2):
            c.drawLine(0, j * step, W, j * step, stroke((255, 255, 255), 2 if j % 5 == 0 else 1, 34 if j % 5 == 0 else 16))
    elif k == "stars":
        neb = skia.GradientShader.MakeRadial(skia.Point(W * r.uni(0.2, 0.8), H * r.uni(0.15, 0.5)), max(W, H) * 0.55,
                                             [col((90, 40, 140), 90), col((90, 40, 140), 0)])
        c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=neb))
        for _ in range(int(W * H / 5200)):
            x, y = r() * W, r() * H
            rad = 0.6 + r() ** 6 * 2.6
            c.drawCircle(x, y, rad, fill((255, 255, 255), int(70 + r() * 185)))
    elif k == "stripes":
        step = max(W, H) / 40
        p = stroke((255, 255, 255), 2, 9)
        for i in range(-int(H / step), int(W / step) + 2):
            c.drawLine(i * step, 0, i * step + H, H, p)
    elif k == "noise":
        for _ in range(int(W * H / 2600)):
            x, y = r() * W, r() * H
            c.drawCircle(x, y, 1.2, fill((255, 255, 255), int(6 + r() * 12)))
    elif k == "sea":
        for j in range(1, 14):
            y = H * j / 14
            p = skia.Path()
            p.moveTo(0, y)
            for i in range(1, 41):
                x = W * i / 40
                p.lineTo(x, y + math.sin(i * 0.9 + j) * 3)
            c.drawPath(p, stroke((255, 255, 255), 2, 26))
    vig = skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), max(W, H) * 0.75,
                                         [col((0, 0, 0), 0), col((0, 0, 0), 70 if k != "sea" else 25)])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=vig))
