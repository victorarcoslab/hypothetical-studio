"""Blueprint line drawings of structures and machines (Breakpoint Files). Also used as flat icons by other styles.
Every object is drawn in unit coordinates (u right, v down) inside a rect of its natural aspect ratio."""
import math

import skia

from .draw import arrow, fill, stroke, text, block

OBJECTS = {}


def obj(name, aspect, weak):
    def deco(fn):
        OBJECTS[name] = (fn, aspect, weak)
        return fn
    return deco


class Pen:
    def __init__(self, c, x, y, w, h, st, lw):
        self.c, self.x, self.y, self.w, self.h, self.st, self.lw = c, x, y, w, h, st, lw
        self.ink = st["line"] if st["name"] == "blueprint" else st["ink"]
        self.fillc = st["panel"]

    def P(self, u, v):
        return self.x + u * self.w, self.y + v * self.h

    def path(self, pts, close=False):
        p = skia.Path()
        for i, (u, v) in enumerate(pts):
            X, Y = self.P(u, v)
            p.moveTo(X, Y) if i == 0 else p.lineTo(X, Y)
        if close:
            p.close()
        return p

    def line(self, pts, w=1.0, a=255, color=None, dash=None):
        self.c.drawPath(self.path(pts), stroke(color or self.ink, self.lw * w, a, dash))

    def poly(self, pts, w=1.0, fa=60, color=None):
        p = self.path(pts, True)
        self.c.drawPath(p, fill(self.fillc, fa if self.st["name"] == "blueprint" else 255))
        self.c.drawPath(p, stroke(color or self.ink, self.lw * w))

    def rect(self, u, v, uw, vh, w=1.0, fa=60):
        self.poly([(u, v), (u + uw, v), (u + uw, v + vh), (u, v + vh)], w, fa)

    def circle(self, u, v, r, w=1.0, fa=60):
        X, Y = self.P(u, v)
        R = r * self.w
        self.c.drawCircle(X, Y, R, fill(self.fillc, fa if self.st["name"] == "blueprint" else 255))
        self.c.drawCircle(X, Y, R, stroke(self.ink, self.lw * w))

    def curve(self, f, u0, u1, n=40, w=1.0, a=255):
        self.line([(u0 + (u1 - u0) * i / n, f(u0 + (u1 - u0) * i / n)) for i in range(n + 1)], w, a)


@obj("suspension_bridge", 3.2, [(0.5, 0.62), (0.28, 0.45)])
def _susp(p):
    p.line([(0, 0.62), (1, 0.62)], 1.6)
    p.line([(0, 0.66), (1, 0.66)], 1.0)
    for u in (0.22, 0.78):
        p.rect(u - 0.012, 0.08, 0.024, 0.8, 1.2)
    def cable(u):
        if 0.22 <= u <= 0.78:
            return 0.1 + 0.45 * (1 - ((u - 0.5) / 0.28) ** 2)
        t = (abs(u - 0.5) - 0.28) / 0.22          # 0 at the tower, 1 at the anchorage
        return 0.1 + 0.5 * t ** 1.3
    p.curve(lambda u: min(0.6, cable(u)), 0.0, 0.22, 30, 1.3)
    p.curve(lambda u: min(0.6, cable(u)), 0.22, 0.78, 60, 1.3)
    p.curve(lambda u: min(0.6, cable(u)), 0.78, 1.0, 30, 1.3)
    for i in range(1, 40):
        u = i / 40
        v = min(0.6, cable(u))
        if v < 0.6:
            p.line([(u, v), (u, 0.62)], 0.5, 180)
    p.line([(0, 0.88), (1, 0.88)], 0.8, 120, dash=(14, 10))


@obj("truss_bridge", 3.0, [(0.5, 0.62), (0.3, 0.3)])
def _truss(p):
    p.line([(0, 0.62), (1, 0.62)], 1.6)
    p.line([(0.08, 0.3), (0.92, 0.3)], 1.3)
    n = 10
    for i in range(n + 1):
        u = 0.08 + 0.84 * i / n
        p.line([(u, 0.3), (u, 0.62)], 0.9)
        if i < n:
            u2 = 0.08 + 0.84 * (i + 1) / n
            p.line([(u, 0.62), (u2, 0.3)] if i % 2 == 0 else [(u, 0.3), (u2, 0.62)], 0.9)
    p.line([(0, 0.62), (0.08, 0.3)], 1.3)
    p.line([(1, 0.62), (0.92, 0.3)], 1.3)
    for u in (0.02, 0.5, 0.98):
        p.poly([(u - 0.03, 0.95), (u + 0.03, 0.95), (u + 0.015, 0.64), (u - 0.015, 0.64)], 1.0)


@obj("arch_bridge", 3.0, [(0.5, 0.2), (0.25, 0.45)])
def _arch(p):
    p.line([(0, 0.2), (1, 0.2)], 1.6)
    p.curve(lambda u: 0.2 + 3.0 * (u - 0.5) ** 2 * 0.95 + 0.02, 0.1, 0.9, 60, 1.4)
    for i in range(1, 16):
        u = 0.1 + 0.8 * i / 16
        p.line([(u, 0.2), (u, 0.22 + 2.85 * (u - 0.5) ** 2)], 0.6)
    p.line([(0, 0.95), (1, 0.95)], 0.8, 120, dash=(14, 10))


@obj("skyscraper", 0.42, [(0.5, 0.25), (0.5, 0.9)])
def _tower(p):
    p.rect(0.18, 0.06, 0.64, 0.9, 1.4)
    for j in range(1, 22):
        v = 0.06 + 0.9 * j / 22
        p.line([(0.18, v), (0.82, v)], 0.5, 160)
    for u in (0.34, 0.5, 0.66):
        p.line([(u, 0.06), (u, 0.96)], 0.5, 160)
    p.line([(0.5, 0.06), (0.5, 0.0)], 1.0)
    p.line([(0.05, 0.96), (0.95, 0.96)], 1.4)
    for u in (0.24, 0.5, 0.76):     # foundations
        p.line([(u, 0.96), (u, 1.0)], 1.2)


@obj("dam", 2.4, [(0.55, 0.55), (0.45, 0.85)])
def _dam(p):
    p.poly([(0.38, 0.1), (0.48, 0.1), (0.7, 0.92), (0.3, 0.92)], 1.4, 90)
    p.line([(0.0, 0.18), (0.38, 0.18)], 1.0, color=p.st["accent2"])
    for j in range(5):
        v = 0.26 + j * 0.13
        p.line([(0.02 + j * 0.03, v), (0.34 - j * 0.01, v)], 0.6, 140, color=p.st["accent2"], dash=(18, 12))
    p.line([(0.7, 0.86), (1.0, 0.86)], 0.9, 160, color=p.st["accent2"])
    p.line([(0, 0.92), (1, 0.92)], 1.2)


@obj("airplane", 2.6, [(0.55, 0.5), (0.36, 0.3)])
def _plane(p):
    body = [(0.04, 0.5), (0.1, 0.42), (0.85, 0.42), (0.97, 0.47), (0.97, 0.53), (0.85, 0.58), (0.1, 0.58)]
    p.poly(body, 1.4)
    p.poly([(0.42, 0.42), (0.6, 0.42), (0.38, 0.06), (0.32, 0.06)], 1.1)
    p.poly([(0.42, 0.58), (0.6, 0.58), (0.38, 0.94), (0.32, 0.94)], 1.1)
    p.poly([(0.08, 0.44), (0.16, 0.44), (0.09, 0.22), (0.05, 0.22)], 1.0)
    for i in range(12):
        p.circle(0.22 + i * 0.05, 0.48, 0.007, 0.6)
    p.rect(0.4, 0.2, 0.08, 0.06, 0.9)
    p.rect(0.4, 0.74, 0.08, 0.06, 0.9)


@obj("ship", 2.8, [(0.5, 0.62), (0.3, 0.75)])
def _ship(p):
    p.poly([(0.02, 0.45), (0.98, 0.45), (0.9, 0.8), (0.1, 0.8)], 1.4)
    p.rect(0.55, 0.22, 0.25, 0.23, 1.0)
    p.rect(0.6, 0.08, 0.06, 0.14, 0.9)
    for i in range(6):
        p.rect(0.08 + i * 0.075, 0.33, 0.065, 0.12, 0.7)
    p.line([(0, 0.66), (1, 0.66)], 0.9, 150, color=p.st["accent2"], dash=(16, 10))


@obj("rocket", 0.34, [(0.5, 0.72), (0.5, 0.4)])
def _rocket(p):
    p.poly([(0.5, 0.0), (0.68, 0.16), (0.68, 0.85), (0.32, 0.85), (0.32, 0.16)], 1.4)
    for v in (0.3, 0.5, 0.7):
        p.line([(0.32, v), (0.68, v)], 0.7)
    p.poly([(0.32, 0.7), (0.12, 0.92), (0.32, 0.86)], 1.0)
    p.poly([(0.68, 0.7), (0.88, 0.92), (0.68, 0.86)], 1.0)
    p.poly([(0.4, 0.86), (0.6, 0.86), (0.64, 0.95), (0.36, 0.95)], 1.0)


@obj("walkway", 2.6, [(0.5, 0.48), (0.3, 0.3)])
def _walk(p):
    p.line([(0, 0.05), (1, 0.05)], 1.6)
    for u in (0.2, 0.5, 0.8):
        p.line([(u, 0.05), (u, 0.72)], 1.0)
    p.rect(0.05, 0.4, 0.9, 0.08, 1.3)
    p.rect(0.05, 0.72, 0.9, 0.08, 1.3)
    for i in range(10):
        p.line([(0.08 + i * 0.09, 0.4), (0.08 + i * 0.09, 0.33)], 0.5, 160)
    p.line([(0.05, 0.33), (0.95, 0.33)], 0.6, 160)
    p.line([(0, 0.98), (1, 0.98)], 1.2)


@obj("storage_tank", 1.4, [(0.5, 0.8), (0.3, 0.5)])
def _tank(p):
    p.rect(0.12, 0.22, 0.76, 0.7, 1.4)
    p.curve(lambda u: 0.22 - 0.16 * math.sqrt(max(0, 1 - ((u - 0.5) / 0.38) ** 2)), 0.12, 0.88, 50, 1.4)
    for j in range(1, 6):
        p.line([(0.12, 0.22 + j * 0.117), (0.88, 0.22 + j * 0.117)], 0.5, 150)
    p.line([(0.88, 0.8), (1.0, 0.8)], 1.0)
    p.line([(0.02, 0.92), (0.98, 0.92)], 1.2)


@obj("crane", 1.3, [(0.3, 0.3), (0.3, 0.9)])
def _crane(p):
    p.line([(0.25, 0.98), (0.25, 0.12)], 1.4)
    p.line([(0.33, 0.98), (0.33, 0.12)], 1.4)
    for j in range(16):
        v = 0.98 - j * 0.053
        p.line([(0.25, v), (0.33, v - 0.053)], 0.6)
    p.line([(0.05, 0.12), (0.98, 0.12)], 1.4)
    p.line([(0.05, 0.18), (0.98, 0.18)], 1.0)
    p.line([(0.29, 0.02), (0.98, 0.12)], 0.8)
    p.line([(0.29, 0.02), (0.05, 0.12)], 0.8)
    p.rect(0.05, 0.18, 0.12, 0.08, 1.0)
    p.line([(0.8, 0.18), (0.8, 0.6)], 0.7)
    p.rect(0.74, 0.6, 0.12, 0.08, 1.0)
    p.line([(0.1, 0.98), (0.5, 0.98)], 1.4)


@obj("train", 3.4, [(0.5, 0.75), (0.2, 0.5)])
def _train(p):
    p.poly([(0.02, 0.25), (0.9, 0.25), (0.99, 0.45), (0.99, 0.78), (0.02, 0.78)], 1.4)
    for i in range(7):
        p.rect(0.06 + i * 0.12, 0.33, 0.08, 0.16, 0.8)
    for u in (0.12, 0.24, 0.72, 0.84):
        p.circle(u, 0.84, 0.035, 1.0)
    p.line([(0, 0.92), (1, 0.92)], 1.2)


@obj("beam", 3.0, [(0.5, 0.45), (0.25, 0.45)])
def _beam(p):
    p.rect(0.04, 0.38, 0.92, 0.14, 1.4)
    for u in (0.04, 0.96):
        p.poly([(u, 0.52), (u - 0.04, 0.72), (u + 0.04, 0.72)], 1.1)
    p.line([(0, 0.76), (1, 0.76)], 1.0, 140, dash=(14, 10))


@obj("house", 1.3, [(0.5, 0.35), (0.3, 0.8)])
def _house(p):
    p.poly([(0.1, 0.42), (0.5, 0.08), (0.9, 0.42)], 1.4)
    p.rect(0.16, 0.42, 0.68, 0.5, 1.4)
    p.rect(0.42, 0.62, 0.16, 0.3, 1.0)
    p.rect(0.22, 0.52, 0.14, 0.12, 0.8)
    p.rect(0.64, 0.52, 0.14, 0.12, 0.8)
    p.line([(0.02, 0.92), (0.98, 0.92)], 1.2)


FORCES = {"wind": "accent2", "load": "accent", "water": "accent2", "heat": "bad", "vibration": "accent", "pressure": "accent"}


def draw_blueprint(c, beat, box, st, W, H):
    """beat: {"object", "forces": [{"type", "from"}], "crack": true|0..1, "callouts": [..], "dims": "..."}"""
    x, y, w, h = box
    name = str(beat.get("object") or "beam").lower().replace(" ", "_")
    if name not in OBJECTS:
        name = next((k for k in OBJECTS if k.split("_")[-1] in name or name in k), "beam")
    fn, aspect, weak = OBJECTS[name]
    ow, oh = (w, w / aspect) if w / aspect <= h * 0.78 else (h * 0.78 * aspect, h * 0.78)
    ox, oy = x + (w - ow) / 2, y + (h - oh) / 2
    lw = max(2.0, min(W, H) / 380)
    pen = Pen(c, ox, oy, ow, oh, st, lw)
    fn(pen)
    # dimension line under the object
    dims = beat.get("dims")
    if dims:
        yy = oy + oh + h * 0.04
        if yy < y + h - 10:
            arrow(c, ox + ow / 2, yy, ox, yy, st["mute"], lw * 0.8)
            arrow(c, ox + ow / 2, yy, ox + ow, yy, st["mute"], lw * 0.8)
            fs = min(W, H) * 0.028
            text(c, str(dims)[:24], ox + ow / 2, yy - fs * 0.4, st["small"], fs, st["mute"], "center", halo=st["bg"],
                 halo_w=fs * 0.4)
    # forces
    fl = beat.get("forces") or []
    if isinstance(fl, (str, dict)):
        fl = [fl]
    for k, f in enumerate(fl[:3]):
        f = {"type": f} if isinstance(f, str) else (f if isinstance(f, dict) else {})
        t = str(f.get("type", "load")).lower()
        side = str(f.get("from") or ("left" if t in ("wind", "water") else "top")).lower()
        color = st.get(FORCES.get(t, "accent"), st["accent"])
        L = min(ow, oh) * 0.22 + min(W, H) * 0.04
        for i in range(3):
            if side == "top":
                ax = ox + ow * (0.3 + 0.2 * i)
                arrow(c, ax, max(y + lw * 4, oy - L * 0.9), ax, oy + oh * 0.08, color, lw * 1.6)
            elif side == "right":
                ay = oy + oh * (0.3 + 0.2 * i)
                arrow(c, min(W - lw * 4, ox + ow + L), ay, ox + ow - ow * 0.02, ay, color, lw * 1.6)
            elif side == "bottom":
                ax = ox + ow * (0.3 + 0.2 * i)
                arrow(c, ax, min(y + h, oy + oh + L), ax, oy + oh * 0.92, color, lw * 1.6)
            else:
                ay = oy + oh * (0.3 + 0.2 * i)
                arrow(c, max(lw * 4, ox - L), ay, ox + ow * 0.02, ay, color, lw * 1.6)
        if t == "vibration":
            pth = skia.Path()
            for i in range(30):
                px = ox + ow * i / 29
                py = max(y + oh * 0.04, oy - oh * 0.08) + math.sin(i * 1.3) * oh * 0.03
                pth.moveTo(px, py) if i == 0 else pth.lineTo(px, py)
            c.drawPath(pth, stroke(color, lw * 1.2))
    # crack / failure point
    cr = beat.get("crack")
    if cr:
        u, v = weak[0]
        if isinstance(cr, (int, float)) and not isinstance(cr, bool) and 0 < cr < 1:
            u = cr
        cx, cy = ox + u * ow, oy + v * oh
        R = min(W, H) * 0.05
        c.drawCircle(cx, cy, R, stroke(st["bad"], lw * 1.4, dash=(lw * 3, lw * 2)))
        z = skia.Path()
        z.moveTo(cx - R * 0.6, cy - R * 0.5)
        for i, (dx, dy) in enumerate([(-0.2, -0.15), (0.05, 0.1), (-0.05, 0.25), (0.2, 0.35), (0.1, 0.5), (0.4, 0.6)]):
            z.lineTo(cx + dx * R * 2 - R * 0.2, cy + dy * R * 1.6 - R * 0.4)
        c.drawPath(z, stroke(st["bad"], lw * 1.8))
    # callouts with leader lines
    co = [str(s) for s in (beat.get("callouts") or []) if s][:3]
    fs = min(W, H) * 0.03
    anchors = [weak[0], weak[-1], (0.5, 0.2)]
    for i, s in enumerate(co):
        u, v = anchors[i % len(anchors)]
        ax, ay = ox + u * ow, oy + v * oh
        right = i % 2 == 0
        tx = min(x + w - fs * 0.5, ax + ow * 0.22) if right else max(x + fs * 0.5, ax - ow * 0.22)
        ty = max(y + fs * 1.2, oy - fs * (1.4 + i * 1.6)) if i < 2 else min(y + h - fs * 0.4, oy + oh + fs * 1.5)
        lab = s.upper()[:26]
        from .draw import tw as _tw, font as _font
        lw_ = _tw(lab, _font(st["small"], fs))
        if right:
            tx = min(tx, W * 0.97 - lw_)
        else:
            tx = max(tx, W * 0.03 + lw_)
        c.drawLine(ax, ay, tx, ty + fs * 0.3, stroke(st["ink"], lw * 0.7))
        c.drawCircle(ax, ay, lw * 2.2, fill(st["ink"]))
        text(c, lab, tx, ty, st["small"], fs, st["ink"], "left" if right else "right", halo=st["bg"], halo_w=fs * 0.45)
    return name
