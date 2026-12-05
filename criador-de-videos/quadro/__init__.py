"""quadro: documentary stills drawn by code (skia, CPU). Charts, timelines, maps, blueprints, space, dossiers.

    from quadro import render_still
    render_still({"kind": "map", "highlight": ["Germany"], "pins": ["Berlin"]}, "out.jpg", 1920, 1080, style="dossie")

Same call shape as traco.render_still(beat, path, W, H, cast, seed), so the Shorts and long pipelines can swap
engines. The style comes from the `style` argument or the QUADRO_STYLE environment variable. See BEAT.md.
"""
import math
import os

import skia

from . import estilos, mapa, planta, icones
from .draw import (Rng, arrow, block, col, fill, fit_size, mix, rrect, stroke, text, tw, font)

VERSION = "1.0"
KINDS = ["title", "stat", "chart", "timeline", "compare", "list", "object", "map", "blueprint", "space", "document", "photo"]


def _s(v, n=80):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        v = " ".join(str(x) for x in v)
    if isinstance(v, dict):
        v = v.get("text") or v.get("name") or ""
    v = " ".join(str(v).split())
    if len(v) <= n:
        return v
    head = v[:n + 1]
    cut = head.rsplit(" ", 1)[0].rstrip(" ,;:-") if " " in head else ""   # never cut a word in half ("Concentr")
    return cut if len(cut) >= n * 0.5 else v[:n]


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").replace("$", "").replace("%", "").strip())
    except ValueError:
        return None


def boxes(W, H):
    """content box and caption-safe info. Vertical: content in the top half, captions live at 60-80% height."""
    if H > W:
        return (W * 0.07, H * 0.09, W * 0.86, H * 0.47)
    return (W * 0.06, H * 0.07, W * 0.88, H * 0.68)


def _caps(st, s):
    return s.upper() if st["caps"] else s


# ------------------------------------------------------------------ kinds
def k_title(c, b, box, st, W, H, r):
    x, y, w, h = box
    year = _s(b.get("year"), 12)
    if year:
        fs = fit_size(year, st["display"], h * 0.9, w * 0.95)
        text(c, year, x + w / 2, y + h * 0.5 + fs * 0.36, st["display"], fs, st["ink"], "center", a=22)
    kick = _caps(st, _s(b.get("kicker"), 40))
    ky = y + h * 0.22
    if kick:
        fk = min(W, H) * 0.038
        text(c, kick, x + w / 2, ky, st["cond"], fk, st["accent"], "center")
    t = _caps(st, _s(b.get("text") or b.get("title"), 90)) or "…"
    used = block(c, t, x, ky + h * 0.04, w, h * 0.62, st["display"], min(W, H) * 0.11, st["ink"], "center", 1.05, 3,
                 valign="middle")
    c.drawRect(skia.Rect.MakeXYWH(x + w / 2 - w * 0.06, y + h * 0.9, w * 0.12, max(6, H * 0.006)), fill(st["accent"]))


def k_stat(c, b, box, st, W, H, r):
    x, y, w, h = box
    v = _s(b.get("value"), 16) or "?"
    trend = str(b.get("trend") or "").lower()
    colr = st["bad"] if trend == "down" else (st["good"] if trend == "up" else st["accent"])
    if st["name"] == "grafico" and trend not in ("up", "down"):
        colr = st["accent2"]
    fs = fit_size(v, st["display"], h * 0.5, w * (0.78 if trend in ("up", "down") else 0.95))
    vw = tw(v, font(st["display"], fs))
    cx = x + w / 2 - (fs * 0.3 if trend in ("up", "down") else 0)
    text(c, v, cx, y + h * 0.5, st["display"], fs, colr, "center")
    if trend in ("up", "down"):
        ax = cx + vw / 2 + fs * 0.35
        y0, y1 = (y + h * 0.48, y + h * 0.16) if trend == "up" else (y + h * 0.16, y + h * 0.48)
        arrow(c, ax, y0, ax, y1, colr, fs * 0.1, fs * 0.28)
    block(c, _s(b.get("text"), 90), x + w * 0.05, y + h * 0.58, w * 0.9, h * 0.38, st["text"], min(W, H) * 0.05,
          st["ink"], "center", 1.15, 3)


def k_chart(c, b, box, st, W, H, r):
    x, y, w, h = box
    pts = []
    for p in b.get("points") or b.get("data") or []:
        if isinstance(p, dict):
            lab, val = p.get("label") or p.get("x"), p.get("value") if "value" in p else p.get("y")
        elif isinstance(p, (list, tuple)) and len(p) >= 2:
            lab, val = p[0], p[1]
        else:
            continue
        v = _num(val)
        if v is not None:
            pts.append((_s(lab, 10), v))
    pts = pts[:12]
    title = _s(b.get("title"), 60)
    th = 0
    if title:
        th = block(c, _caps(st, title), x, y, w, h * 0.16, st["cond"], min(W, H) * 0.05, st["ink"], "left", 1.0, 2) + h * 0.04
    if len(pts) < 2:
        return k_stat(c, {"value": pts[0][1] if pts else "?", "text": title}, box, st, W, H, r)
    unit = _s(b.get("unit"), 8)
    gx, gy, gw, gh = x + w * 0.02, y + th + h * 0.08, w * 0.96, h - th - h * 0.2
    vmax = max(v for _, v in pts)
    vmin = min(0.0, min(v for _, v in pts))
    if _num(b.get("vmax")) is not None:      # escala fixa (movimento.py: as barras crescem sem o eixo pular)
        vmax = max(vmax, _num(b.get("vmax")))
    if _num(b.get("vmin")) is not None:
        vmin = min(vmin, _num(b.get("vmin")))
    rng = (vmax - vmin) or 1
    fy = lambda v: gy + gh - (v - vmin) / rng * gh
    c.drawLine(gx, gy + gh, gx + gw, gy + gh, stroke(st["mute"], max(2, H / 500)))
    typ = str(b.get("type") or ("bar" if len(pts) <= 6 else "line")).lower()
    hi = b.get("highlight")
    hi = len(pts) - 1 if not isinstance(hi, int) or not (0 <= hi < len(pts)) else hi
    peak = max(range(len(pts)), key=lambda i: pts[i][1])
    down = pts[-1][1] < pts[0][1] or pts[-1][1] < pts[peak][1] * 0.6
    main = st["bad"] if down else st["good"]
    if st["name"] in ("blueprint", "espaco", "atlas", "dossie"):
        main = st["accent"]
    fl = min(W, H) * 0.034
    fv = min(W, H) * 0.04

    def fmt(v):
        s = f"{v:,.0f}" if abs(v) >= 100 or v == int(v) else f"{v:,.1f}"
        if unit.startswith("$"):
            return "$" + s + unit[1:]
        return s + unit
    n = len(pts)
    if typ == "bar":
        bw = gw / n * 0.62
        for i, (lab, v) in enumerate(pts):
            bx = gx + gw * (i + 0.5) / n - bw / 2
            top = fy(v)
            colr = main if i == hi else mix(st["mute"], st["bg"], 0.3)
            c.drawRect(skia.Rect.MakeLTRB(bx, min(top, fy(0)), bx + bw, max(top, fy(0))), fill(colr))
            text(c, fmt(v), bx + bw / 2, top - fv * 0.35, st["cond"], fv * (1.15 if i == hi else 0.9),
                 st["ink"] if i == hi else st["mute"], "center")
            text(c, lab, bx + bw / 2, gy + gh + fl * 1.2, st["small"], fl, st["mute"], "center")
    else:
        path = skia.Path()
        area = skia.Path()
        for i, (lab, v) in enumerate(pts):
            px, py = gx + gw * i / (n - 1), fy(v)
            if i == 0:
                path.moveTo(px, py)
                area.moveTo(px, gy + gh)
            path.lineTo(px, py) if i else None
            area.lineTo(px, py)
        area.lineTo(gx + gw, gy + gh)
        area.close()
        c.drawPath(area, fill(main, 45))
        c.drawPath(path, stroke(main, max(5, H / 160)))
        step = max(1, n // (4 if H > W else 6))
        for i, (lab, v) in enumerate(pts):
            px, py = gx + gw * i / (n - 1), fy(v)
            if i % step == 0 or i == n - 1:
                text(c, lab, px, gy + gh + fl * 1.2, st["small"], fl, st["mute"], "center" if 0 < i < n - 1 else ("left" if i == 0 else "right"))
            if i in (0, hi, peak):
                c.drawCircle(px, py, max(8, H / 110), fill(main))
                text(c, fmt(v), px, py - fv * 0.6, st["cond"], fv * 1.15, st["ink"],
                     "left" if i == 0 else ("right" if px > gx + gw * 0.8 else "center"), halo=st["bg"], halo_w=fv * 0.3)


def k_timeline(c, b, box, st, W, H, r):
    x, y, w, h = box
    ev = []
    for e in b.get("events") or []:
        if isinstance(e, dict):
            ev.append((_s(e.get("year") or e.get("date"), 12), _s(e.get("text"), 60)))
        elif isinstance(e, (list, tuple)) and e:
            ev.append((_s(e[0], 12), _s(e[1] if len(e) > 1 else "", 60)))
    mx = 4 if H > W else 5
    ev = ev[:mx] or [(_s(b.get("year"), 12) or "?", _s(b.get("text"), 60))]
    foc = b.get("focus")
    foc = len(ev) - 1 if not isinstance(foc, int) or not 0 <= foc < len(ev) else foc
    ly = y + h * 0.42
    lw = max(4, H / 260)
    c.drawLine(x, ly, x + w, ly, stroke(st["mute"], lw))
    n = len(ev)
    fy_ = min(W, H) * 0.06
    for i, (yr, t) in enumerate(ev):
        px = x + w * (i + 0.5) / n
        big = i == foc
        colr = st["accent"] if big else st["ink"]
        c.drawCircle(px, ly, lw * (4.2 if big else 2.6), fill(colr))
        if big:
            c.drawCircle(px, ly, lw * 7, stroke(colr, lw * 0.8, 160))
        text(c, yr, px, ly - h * 0.1, st["display"], fit_size(yr, st["display"], fy_ * (1.25 if big else 0.95), w / n * 0.92),
             colr, "center")
        block(c, t, px - w / n * 0.46, ly + h * 0.08, w / n * 0.92, h * 0.46, st["small"], min(W, H) * 0.034,
              st["ink"] if big else st["mute"], "center", 1.12, 4)


def k_compare(c, b, box, st, W, H, r):
    x, y, w, h = box
    L = b.get("left") or {}
    R = b.get("right") or {}
    L = L if isinstance(L, dict) else {"name": L}
    R = R if isinstance(R, dict) else {"name": R}
    win = str(b.get("winner") or "").lower()
    gap = w * 0.06
    cw = (w - gap) / 2
    for k, (d, side) in enumerate(((L, "left"), (R, "right"))):
        cx = x + k * (cw + gap)
        hl = win == side
        rrect(c, cx, y, cw, h, min(W, H) * 0.02, fill(st["panel"], 235))
        if hl:
            rrect(c, cx, y, cw, h, min(W, H) * 0.02, stroke(st["accent"], max(5, H / 200)))
        ic = d.get("icon")
        top = y + h * 0.06
        if ic:
            s = min(cw * 0.5, h * 0.34)
            icones.draw_icon(c, ic, cx + (cw - s) / 2, top, s, st)
            top += s + h * 0.03
        block(c, _caps(st, _s(d.get("name"), 40)), cx + cw * 0.06, top, cw * 0.88, h * 0.16, st["cond"],
              min(W, H) * 0.055, st["ink"], "center", 1.0, 2)
        v = _s(d.get("value"), 30)
        if v:
            block(c, v, cx + cw * 0.05, top + h * 0.18, cw * 0.9, h * 0.3, st["display"], min(W, H) * 0.08,
                  st["accent"] if hl else st["mute"], "center", 1.0, 2, valign="middle")
    vs = "VS"
    fs = min(W, H) * 0.05
    c.drawCircle(x + w / 2, y + h * 0.5, fs * 0.95, fill(st["bg"]))
    text(c, vs, x + w / 2, y + h * 0.5 + fs * 0.36, st["display"], fs, st["ink"], "center")


def k_list(c, b, box, st, W, H, r):
    x, y, w, h = box
    title = _s(b.get("title"), 60)
    items = [_s(i, 70) for i in (b.get("items") or []) if _s(i)][:4] or [_s(b.get("text"), 70)]
    th = 0
    if title:
        th = block(c, _caps(st, title), x, y, w, h * 0.2, st["display"], min(W, H) * 0.07, st["ink"], "left", 1.02, 2) + h * 0.05
    rh = (h - th) / max(3, len(items))
    for i, it in enumerate(items):
        ry = y + th + i * rh
        s = rh * 0.62
        rrect(c, x, ry + (rh - s) / 2, s, s, s * 0.2, fill(st["accent"]))
        text(c, str(i + 1), x + s / 2, ry + rh / 2 + s * 0.24, st["display"], s * 0.62, st["bg"], "center")
        block(c, it, x + s * 1.35, ry + rh * 0.1, w - s * 1.4, rh * 0.8, st["text"], min(W, H) * 0.048, st["ink"], "left",
              1.08, 2, valign="middle")


def k_object(c, b, box, st, W, H, r):
    x, y, w, h = box
    names = b.get("objects") or [b.get("object") or b.get("icon") or "briefcase"]
    names = [n for n in names if n][:3] if isinstance(names, list) else [names]
    t = _s(b.get("text"), 70)
    ih = h * (0.68 if t else 0.9)
    n = len(names)
    s = min(ih, (w * 0.9) / n)
    for i, nm in enumerate(names):
        icones.draw_icon(c, nm, x + (w - s * n) / 2 + i * s + s * 0.05, y + (ih - s) / 2, s * 0.9, st)
    if b.get("cross"):
        lw = max(8, H / 90)
        c.drawLine(x + w * 0.3, y + ih * 0.15, x + w * 0.7, y + ih * 0.85, stroke(st["bad"], lw))
        c.drawLine(x + w * 0.7, y + ih * 0.15, x + w * 0.3, y + ih * 0.85, stroke(st["bad"], lw))
    if t:
        block(c, _caps(st, t), x, y + ih + h * 0.04, w, h - ih - h * 0.04, st["cond"], min(W, H) * 0.07, st["ink"],
              "center", 1.0, 2, valign="middle")


BODY = {
    "sun": ((255, 214, 90), (255, 120, 30), "star"), "star": ((255, 236, 170), (255, 170, 60), "star"),
    "red_dwarf": ((255, 140, 90), (190, 50, 30), "star"), "earth": ((80, 150, 230), (30, 70, 140), "rock"),
    "moon": ((214, 214, 210), (110, 110, 112), "rock"), "mars": ((226, 120, 76), (130, 50, 30), "rock"),
    "jupiter": ((230, 196, 150), (160, 110, 70), "gas"), "saturn": ((236, 214, 160), (170, 140, 90), "ringed"),
    "neptune": ((90, 130, 240), (40, 60, 160), "gas"), "uranus": ((150, 220, 230), (80, 150, 170), "gas"),
    "venus": ((236, 206, 150), (170, 130, 80), "rock"), "mercury": ((180, 170, 160), (100, 92, 86), "rock"),
    "pluto": ((220, 196, 170), (130, 110, 90), "rock"), "asteroid": ((150, 140, 130), (80, 74, 70), "rock"),
    "black_hole": ((0, 0, 0), (0, 0, 0), "hole"), "comet": ((220, 240, 255), (140, 180, 220), "rock"),
    "planet": ((140, 170, 210), (60, 80, 130), "rock"), "gas_giant": ((220, 180, 140), (140, 90, 60), "gas"),
    "neutron_star": ((200, 230, 255), (120, 170, 255), "star"),
}
RADIUS = {"sun": 109, "star": 109, "red_dwarf": 20, "earth": 1, "moon": 0.27, "mars": 0.53, "jupiter": 11.2,
          "saturn": 9.4, "neptune": 3.9, "uranus": 4.0, "venus": 0.95, "mercury": 0.38, "pluto": 0.19,
          "asteroid": 0.05, "black_hole": 3, "comet": 0.03, "planet": 1, "gas_giant": 10, "neutron_star": 0.002}


def _body_kind(t):
    t = str(t or "planet").lower().replace(" ", "_")
    if t in BODY:
        return t
    for k in BODY:
        if k in t:
            return k
    return "planet"


def draw_body(c, kind, cx, cy, R, r):
    lo, dk, typ = BODY[kind]
    if typ == "hole":
        R *= 0.55
        glow = skia.GradientShader.MakeRadial(skia.Point(cx, cy), R * 2.6, [col((255, 170, 80), 120), col((255, 120, 40), 0)])
        c.drawCircle(cx, cy, R * 2.6, skia.Paint(Shader=glow, AntiAlias=True))
        def disk(front):
            c.save()
            c.clipRect(skia.Rect.MakeLTRB(cx - R * 4, cy if front else cy - R * 4, cx + R * 4, cy + R * 4 if front else cy))
            for k in range(7):
                rx, ry = R * (2.9 - k * 0.22), R * (0.62 - k * 0.05)
                c.drawOval(skia.Rect.MakeXYWH(cx - rx, cy - ry, rx * 2, ry * 2),
                           stroke(mix((255, 120, 40), (255, 244, 210), k / 6), R * 0.1, 200))
            c.restore()
        disk(False)
        c.drawCircle(cx, cy, R * 1.08, stroke((255, 236, 200), R * 0.06))
        c.drawCircle(cx, cy, R, fill((0, 0, 0)))
        disk(True)
        return
    if typ == "star":
        glow = skia.GradientShader.MakeRadial(skia.Point(cx, cy), R * 1.9, [col(lo, 140), col(lo, 0)])
        c.drawCircle(cx, cy, R * 1.9, skia.Paint(Shader=glow, AntiAlias=True))
    sh = skia.GradientShader.MakeRadial(skia.Point(cx - R * 0.35, cy - R * 0.35), R * 1.6, [col(lo), col(dk)])
    c.drawCircle(cx, cy, R, skia.Paint(Shader=sh, AntiAlias=True))
    if typ in ("gas", "ringed"):
        c.save()
        pth = skia.Path()
        pth.addCircle(cx, cy, R)
        c.clipPath(pth, doAntiAlias=True)
        for k in range(-5, 6):
            yy = cy + k * R * 0.17
            c.drawRect(skia.Rect.MakeXYWH(cx - R, yy, R * 2, R * 0.07 * (1 + (k % 3) * 0.4)), fill(dk, 70))
        c.restore()
    if typ == "rock" and kind not in ("earth",):
        for _ in range(7):
            a, d = r() * 6.28, r() * 0.7
            c.drawCircle(cx + math.cos(a) * d * R, cy + math.sin(a) * d * R, R * (0.05 + r() * 0.1), fill(dk, 80))
    if kind == "earth":
        c.save()
        pth = skia.Path()
        pth.addCircle(cx, cy, R)
        c.clipPath(pth, doAntiAlias=True)
        for (a, d, s) in ((0.6, 0.3, 0.45), (3.4, 0.45, 0.35), (2.0, 0.6, 0.25)):
            c.drawOval(skia.Rect.MakeXYWH(cx + math.cos(a) * d * R - s * R, cy + math.sin(a) * d * R - s * R * 0.7,
                                          s * R * 2, s * R * 1.4), fill((70, 160, 90), 230))
        c.restore()
    if typ == "ringed":
        c.drawOval(skia.Rect.MakeXYWH(cx - R * 2.1, cy - R * 0.38, R * 4.2, R * 0.76), stroke((220, 200, 150), R * 0.14, 200))
    # terminator shadow
    sh2 = skia.GradientShader.MakeLinear([skia.Point(cx - R, cy - R), skia.Point(cx + R, cy + R)],
                                         [col((0, 0, 0), 0), col((0, 0, 0), 0), col((0, 0, 0), 150)], [0, 0.55, 1])
    if typ != "star":
        c.drawCircle(cx, cy, R, skia.Paint(Shader=sh2, AntiAlias=True))


def k_space(c, b, box, st, W, H, r):
    x, y, w, h = box
    bodies = b.get("bodies") or [{"type": b.get("body") or "earth"}]
    bodies = [bd if isinstance(bd, dict) else {"type": bd} for bd in bodies][:4]
    layout = str(b.get("layout") or ("row" if len(bodies) > 1 else "single")).lower()
    fl = min(W, H) * 0.04
    if layout == "orbit" and len(bodies) >= 1:
        cx, cy = x + w * 0.5, y + h * 0.52
        c.drawOval(skia.Rect.MakeXYWH(x + w * 0.05, cy - h * 0.28, w * 0.9, h * 0.56), stroke(st["mute"], max(2, H / 500), 160,
                                                                                         dash=(14, 10)))
        cen = _body_kind(bodies[0].get("type"))
        draw_body(c, cen, cx, cy, min(w, h) * 0.16, r)
        for k, bd in enumerate(bodies[1:] or [{"type": "earth"}]):
            a = -0.6 + k * 1.9
            px, py = cx + math.cos(a) * w * 0.45, cy + math.sin(a) * h * 0.28
            draw_body(c, _body_kind(bd.get("type")), px, py, min(w, h) * 0.06, r)
            nm = _s(bd.get("name") or bd.get("type"), 24).replace("_", " ")
            text(c, nm.title() if not st["caps"] else nm.upper(), px, py + min(w, h) * 0.06 + fl * 1.2, st["text"], fl, st["ink"], "center",
                 halo=st["bg"], halo_w=fl * 0.3)
        return
    if layout == "single" or len(bodies) == 1:
        bd = bodies[0]
        kd = _body_kind(bd.get("type"))
        R = min(w, h) * 0.42
        draw_body(c, kd, x + w * 0.5, y + h * 0.5, R, r)
        nm = _s(bd.get("name"), 30)
        if nm:
            text(c, nm.upper() if st["caps"] else nm, x + w * 0.5, y + h * 0.5 + R + fl * 1.5, st["display"], fl * 1.3, st["ink"],
                 "center", halo=st["bg"], halo_w=fl * 0.3)
        return
    # row: true relative size when possible (clamped so tiny ones stay visible)
    sizes = []
    for bd in bodies:
        kd = _body_kind(bd.get("type"))
        v = _num(bd.get("size"))
        sizes.append(v if v and v > 0 else RADIUS.get(kd, 1))
    mxs = max(sizes)
    n = len(bodies)
    Rmax = min(h * 0.4, w / (n + 0.6) * 0.62)
    gap = w / n
    for k, bd in enumerate(bodies):
        kd = _body_kind(bd.get("type"))
        R = max(Rmax * 0.035, Rmax * sizes[k] / mxs)
        cx = x + gap * (k + 0.5)
        cy = y + h * 0.46
        draw_body(c, kd, cx, cy, R, r)
        nm = _s(bd.get("name") or kd, 24).replace("_", " ")
        text(c, nm.upper() if st["caps"] else nm.title(), cx, y + h * 0.46 + Rmax + fl * 1.6, st["text"], fl, st["ink"], "center",
             halo=st["bg"], halo_w=fl * 0.3)


def k_document(c, b, box, st, W, H, r):
    x, y, w, h = box
    paper = st.get("paper", (236, 228, 204))
    ph = h * 1.02
    pw = min(w * 0.82, ph * 0.8)
    if H > W:
        pw, ph = w * 0.86, h * 0.98
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    c.save()
    c.rotate(-1.6 + r() * 3.2, px + pw / 2, py + ph / 2)
    c.drawRect(skia.Rect.MakeXYWH(px + 14, py + 18, pw, ph), fill((0, 0, 0), 90))
    c.drawRect(skia.Rect.MakeXYWH(px, py, pw, ph), fill(paper))
    ink = (40, 38, 34)
    fs = pw * 0.045
    m = pw * 0.08
    text(c, _s(b.get("agency") or "MEMORANDUM", 30).upper(), px + m, py + m + fs, st["mono"], fs, ink)
    d = _s(b.get("date"), 20)
    if d:
        text(c, d, px + pw - m, py + m + fs, st["mono"], fs, ink, "right")
    c.drawLine(px + m, py + m + fs * 1.6, px + pw - m, py + m + fs * 1.6, stroke(ink, 2))
    block(c, _s(b.get("title") or b.get("text"), 60).upper(), px + m, py + m + fs * 2.4, pw - 2 * m, fs * 3.6,
          st["mono"], fs * 1.5, ink, "left", 1.1, 2)
    ly = py + m + fs * 6.6
    n = int(_num(b.get("lines")) or 7)
    for i in range(min(n, 11)):
        if ly > py + ph - m:
            break
        L = (pw - 2 * m) * (0.55 + r() * 0.45)
        if r() < 0.35:
            c.drawRect(skia.Rect.MakeXYWH(px + m, ly - fs * 0.8, L * (0.4 + r() * 0.5), fs * 1.05), fill((16, 16, 16)))
        else:
            c.drawRect(skia.Rect.MakeXYWH(px + m, ly - fs * 0.35, L, fs * 0.28), fill(ink, 120))
        ly += fs * 1.6
    stamp = _s(b.get("stamp") or "CLASSIFIED", 20).upper()
    sf = fit_size(stamp, st["cond"], pw * 0.16, pw * 0.7)
    sw = tw(stamp, font(st["cond"], sf))
    c.save()
    sx, sy = px + pw * 0.52, py + ph * 0.62
    c.rotate(-14, sx, sy)
    red = st["accent"] if st["name"] == "dossie" else (196, 30, 36)
    c.drawRect(skia.Rect.MakeXYWH(sx - sw / 2 - sf * 0.25, sy - sf * 0.95, sw + sf * 0.5, sf * 1.2), stroke(red, sf * 0.09, 220))
    text(c, stamp, sx, sy, st["cond"], sf, red, "center", a=220)
    c.restore()
    c.restore()


def _photo_file(query):
    """A cached public-domain photo for `query` (NASA Image Library) or None. Network only if QUADRO_PHOTOS_NET=1."""
    import hashlib
    import json
    import urllib.parse
    import urllib.request
    q = str(query or "").strip().lower()
    if not q:
        return None
    base = os.environ.get("QUADRO_PHOTOS", os.path.join(os.path.expanduser("~"), ".cache", "quadro-photos"))
    os.makedirs(base, exist_ok=True)
    f = os.path.join(base, hashlib.sha1(q.encode()).hexdigest()[:16] + ".jpg")
    if os.path.exists(f) and os.path.getsize(f) > 10000:
        return f
    if os.environ.get("QUADRO_PHOTOS_NET") != "1":
        return None
    try:
        u = "https://images-api.nasa.gov/search?" + urllib.parse.urlencode({"q": q, "media_type": "image"})
        with urllib.request.urlopen(u, timeout=20) as r:
            items = json.load(r).get("collection", {}).get("items", [])
        for it in items[:8]:
            data = (it.get("data") or [{}])[0]
            if data.get("center") is None:
                continue
            for lk in it.get("links") or []:
                href = lk.get("href", "")
                if href.endswith(".jpg") and lk.get("rel") == "preview":
                    href = href.replace("~thumb", "~medium")
                    with urllib.request.urlopen(href, timeout=30) as r2:
                        blob = r2.read()
                    if len(blob) > 20000:
                        open(f, "wb").write(blob)
                        open(f + ".txt", "w").write(f"NASA Image Library, {data.get('nasa_id')}, {data.get('center')}\n")
                        return f
    except Exception:
        return None
    return None


def k_photo(c, b, box, st, W, H, r):
    f = _photo_file(b.get("query") or b.get("text"))
    if not f:
        return k_space(c, {"bodies": b.get("bodies") or [{"type": b.get("query") or "earth", "name": ""}]}, box, st, W, H, r)
    img = skia.Image.open(f)
    iw, ih = img.width(), img.height()
    s = max(W / iw, H / ih)
    dw, dh = iw * s, ih * s
    c.drawImageRect(img, skia.Rect.MakeXYWH((W - dw) / 2, (H - dh) / 2, dw, dh), skia.SamplingOptions(skia.FilterMode.kLinear))
    g = skia.GradientShader.MakeLinear([skia.Point(0, H * 0.45), skia.Point(0, H)], [col((0, 0, 0), 0), col((0, 0, 0), 150)])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=g))
    text(c, "Image: NASA", W - W * 0.03, H * 0.035, st["small"], min(W, H) * 0.02, (255, 255, 255), "right", a=170)


def k_map(c, b, box, st, W, H, r):
    mapa.draw_map(c, b, box, st, W, H, full=True)


def k_blueprint(c, b, box, st, W, H, r):
    planta.draw_blueprint(c, b, box, st, W, H)
    if st["name"] == "blueprint":   # title block in the corner of the content box
        x, y, w, h = box
        fs = min(W, H) * 0.022
        tb = f"DWG {int(r() * 900 + 100)}-{chr(65 + int(r() * 6))}"
        text(c, tb, x + w, y + h + fs * 1.2, st["small"], fs, st["mute"], "right")


KIND_FN = {"title": k_title, "stat": k_stat, "chart": k_chart, "timeline": k_timeline, "compare": k_compare, "list": k_list,
           "object": k_object, "map": k_map, "blueprint": k_blueprint, "space": k_space, "document": k_document,
           "photo": k_photo}


def _label(c, lab, st, W, H):
    if not lab:
        return
    if isinstance(lab, dict):
        t, style = _s(lab.get("text"), 28), lab.get("style")
    else:
        t, style = _s(lab, 28), None
    if not t:
        return
    fs = min(W, H) * 0.05
    t = t.upper() if st["caps"] else t
    tw_ = tw(t, font(st["cond"], fs))
    bg = st["accent"] if style in (None, "alert", "yellow", "money") else st["panel"]
    if style == "money":
        bg = st["good"]
    x = W * 0.06
    y = H * 0.035 if H > W else H * 0.04
    rrect(c, x, y, tw_ + fs * 0.9, fs * 1.35, fs * 0.18, fill(bg))
    text(c, t, x + fs * 0.45, y + fs * 1.03, st["cond"], fs, (255, 255, 255) if st["name"] != "atlas" or bg != st["panel"] else st["ink"])


def render(beat, W=1920, H=1080, style=None, seed=0):
    st = estilos.get(style)
    beat = beat if isinstance(beat, dict) else {"kind": "title", "text": str(beat)}
    kind = str(beat.get("kind") or "title").lower()
    if kind not in KIND_FN:
        kind = "title"
    surf = skia.Surface(int(W), int(H))
    c = surf.getCanvas()
    r = Rng(seed)
    estilos.background(c, W, H, st, seed)
    box = boxes(W, H)
    if beat.get("label") and kind not in ("map", "photo"):
        dy = min(W, H) * 0.06
        box = (box[0], box[1] + dy, box[2], box[3] - dy)
    try:
        KIND_FN[kind](c, beat, box, st, W, H, r)
    except Exception as e:   # never a broken frame: fall back to a title card with the beat text
        c.clear(col(st["bg"]))
        estilos.background(c, W, H, st, seed)
        k_title(c, {"text": beat.get("text") or beat.get("title") or ""}, box, st, W, H, r)
        print(f"[quadro] kind {kind} failed ({type(e).__name__}: {str(e)[:80]}); drew a title card", flush=True)
    _label(c, beat.get("label"), st, W, H)
    return surf.makeImageSnapshot()


def render_still(beat, path, W=1920, H=1080, characters=None, seed=0, style=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    img = render(beat, W, H, style, seed)
    if str(path).lower().endswith(".png"):
        img.save(str(path), skia.kPNG)
    else:
        img.save(str(path), skia.kJPEG, 92)
    return path


def render_beat(beat, base, characters=None, seed=0, style=None):
    render_still(beat, f"{base}_v.jpg", 1080, 1920, None, seed, style)
    render_still(beat, f"{base}_h.jpg", 1920, 1080, None, seed, style)
