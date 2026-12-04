"""Flat icons (no logos, no brands) for business and history stills. Unit square, drawn big."""
import math

import skia

from .draw import fill, stroke, mix

ICONS = {}


def icon(*names):
    def deco(fn):
        for n in names:
            ICONS[n] = fn
        return fn
    return deco


class I:
    def __init__(self, c, x, y, s, st):
        self.c, self.x, self.y, self.s, self.st = c, x, y, s, st
        self.ow = max(3, s / 60)
        self.ink = (18, 18, 22) if st["name"] in ("atlas",) else (12, 12, 16)
        if st["name"] == "blueprint":
            self.ink = st["line"]

    def P(self, u, v):
        return self.x + u * self.s, self.y + v * self.s

    def poly(self, pts, color, close=True, w=1.0):
        p = skia.Path()
        for i, (u, v) in enumerate(pts):
            X, Y = self.P(u, v)
            p.moveTo(X, Y) if i == 0 else p.lineTo(X, Y)
        if close:
            p.close()
            a = 70 if self.st["name"] == "blueprint" else 255
            self.c.drawPath(p, fill(color, a))
        self.c.drawPath(p, stroke(self.ink, self.ow * w))

    def rect(self, u, v, w, h, color, r=0.0):
        X, Y = self.P(u, v)
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(X, Y, w * self.s, h * self.s), r * self.s, r * self.s)
        self.c.drawRRect(rr, fill(color, 70 if self.st["name"] == "blueprint" else 255))
        self.c.drawRRect(rr, stroke(self.ink, self.ow))

    def circle(self, u, v, r, color):
        X, Y = self.P(u, v)
        self.c.drawCircle(X, Y, r * self.s, fill(color, 70 if self.st["name"] == "blueprint" else 255))
        self.c.drawCircle(X, Y, r * self.s, stroke(self.ink, self.ow))

    def line(self, pts, w=1.0, color=None):
        p = skia.Path()
        for i, (u, v) in enumerate(pts):
            X, Y = self.P(u, v)
            p.moveTo(X, Y) if i == 0 else p.lineTo(X, Y)
        self.c.drawPath(p, stroke(color or self.ink, self.ow * w))


def C(st, k):
    pal = {"a": st["accent"], "b": st["accent2"], "p": st["panel"], "w": (240, 240, 236), "g": (150, 156, 164),
           "d": (60, 64, 74), "y": (246, 200, 60), "gr": st["good"], "sky": (150, 200, 235)}
    return pal[k]


@icon("store", "shop", "retail", "mall")
def _store(i, st):
    i.rect(0.08, 0.38, 0.84, 0.54, C(st, "w"))
    i.poly([(0.04, 0.38), (0.96, 0.38), (0.9, 0.2), (0.1, 0.2)], C(st, "a"))
    for k in range(6):
        i.line([(0.1 + k * 0.16, 0.2), (0.06 + k * 0.16, 0.38)], 0.6)
    i.rect(0.14, 0.5, 0.34, 0.26, C(st, "sky"))
    i.rect(0.58, 0.5, 0.24, 0.42, C(st, "d"))
    i.rect(0.2, 0.06, 0.6, 0.12, C(st, "y"), 0.02)


@icon("factory", "plant", "manufacturing")
def _factory(i, st):
    i.poly([(0.06, 0.92), (0.06, 0.5), (0.3, 0.36), (0.3, 0.5), (0.54, 0.36), (0.54, 0.5), (0.78, 0.36), (0.78, 0.92)], C(st, "g"))
    i.rect(0.8, 0.12, 0.1, 0.8, C(st, "d"))
    for k in range(3):
        i.rect(0.12 + k * 0.22, 0.62, 0.12, 0.12, C(st, "y"))
    i.circle(0.88, 0.06, 0.05, (200, 200, 200))


@icon("phone", "smartphone", "mobile")
def _phone(i, st):
    i.rect(0.28, 0.04, 0.44, 0.92, C(st, "d"), 0.06)
    i.rect(0.32, 0.12, 0.36, 0.7, C(st, "sky"), 0.02)
    i.circle(0.5, 0.89, 0.03, C(st, "g"))


@icon("keyboard_phone", "blackberry")
def _kphone(i, st):
    i.rect(0.26, 0.04, 0.48, 0.92, C(st, "d"), 0.08)
    i.rect(0.32, 0.1, 0.36, 0.34, C(st, "sky"), 0.02)
    for r in range(4):
        for k in range(5):
            i.circle(0.34 + k * 0.08, 0.54 + r * 0.09, 0.025, C(st, "g"))


@icon("camera", "photo_camera")
def _camera(i, st):
    i.rect(0.06, 0.3, 0.88, 0.56, C(st, "d"), 0.06)
    i.rect(0.3, 0.2, 0.26, 0.12, C(st, "d"), 0.02)
    i.circle(0.5, 0.58, 0.2, C(st, "g"))
    i.circle(0.5, 0.58, 0.11, C(st, "sky"))
    i.rect(0.74, 0.36, 0.12, 0.07, C(st, "y"))


@icon("film", "film_roll", "movie", "video_tape", "vhs", "dvd")
def _film(i, st):
    i.rect(0.08, 0.26, 0.84, 0.48, C(st, "d"), 0.04)
    i.circle(0.32, 0.5, 0.14, C(st, "w"))
    i.circle(0.68, 0.5, 0.14, C(st, "w"))
    i.rect(0.22, 0.68, 0.56, 0.05, C(st, "a"))


@icon("office", "headquarters", "tower", "building", "bank")
def _office(i, st):
    i.rect(0.22, 0.08, 0.56, 0.86, C(st, "g"))
    for r in range(7):
        for k in range(3):
            i.rect(0.29 + k * 0.16, 0.14 + r * 0.11, 0.1, 0.07, C(st, "sky"))
    i.rect(0.44, 0.82, 0.12, 0.12, C(st, "d"))


@icon("laptop", "computer", "software", "internet", "website")
def _laptop(i, st):
    i.rect(0.16, 0.18, 0.68, 0.48, C(st, "d"), 0.03)
    i.rect(0.2, 0.22, 0.6, 0.4, C(st, "sky"))
    i.poly([(0.06, 0.74), (0.94, 0.74), (0.86, 0.66), (0.14, 0.66)], C(st, "g"))


@icon("coins", "money", "cash", "profit", "revenue")
def _coins(i, st):
    for k in range(5):
        i.rect(0.12, 0.76 - k * 0.1, 0.34, 0.1, C(st, "y"), 0.05)
    for k in range(3):
        i.rect(0.52, 0.76 - k * 0.1, 0.34, 0.1, C(st, "y"), 0.05)
    i.rect(0.18, 0.12, 0.64, 0.22, C(st, "gr"), 0.02)
    i.circle(0.5, 0.23, 0.07, C(st, "w"))


@icon("cart", "shopping_cart", "customers")
def _cart(i, st):
    i.poly([(0.06, 0.18), (0.2, 0.18), (0.3, 0.66), (0.82, 0.66), (0.9, 0.3), (0.24, 0.3)], C(st, "w"))
    i.circle(0.36, 0.8, 0.06, C(st, "d"))
    i.circle(0.76, 0.8, 0.06, C(st, "d"))


@icon("truck", "delivery", "shipping", "logistics")
def _truck(i, st):
    i.rect(0.04, 0.3, 0.58, 0.42, C(st, "w"))
    i.poly([(0.62, 0.4), (0.82, 0.4), (0.94, 0.56), (0.94, 0.72), (0.62, 0.72)], C(st, "a"))
    i.circle(0.22, 0.76, 0.08, C(st, "d"))
    i.circle(0.78, 0.76, 0.08, C(st, "d"))


@icon("airplane", "plane", "airline")
def _plane(i, st):
    i.poly([(0.06, 0.5), (0.12, 0.44), (0.86, 0.44), (0.96, 0.5), (0.86, 0.56), (0.12, 0.56)], C(st, "w"))
    i.poly([(0.42, 0.44), (0.58, 0.44), (0.4, 0.14), (0.34, 0.14)], C(st, "a"))
    i.poly([(0.42, 0.56), (0.58, 0.56), (0.4, 0.86), (0.34, 0.86)], C(st, "a"))
    i.poly([(0.08, 0.46), (0.16, 0.46), (0.1, 0.28), (0.06, 0.28)], C(st, "a"))


@icon("car", "automobile")
def _car(i, st):
    i.poly([(0.06, 0.66), (0.08, 0.5), (0.26, 0.46), (0.36, 0.3), (0.66, 0.3), (0.78, 0.46), (0.94, 0.52), (0.94, 0.66)], C(st, "a"))
    i.poly([(0.4, 0.34), (0.62, 0.34), (0.7, 0.46), (0.33, 0.46)], C(st, "sky"))
    i.circle(0.26, 0.7, 0.08, C(st, "d"))
    i.circle(0.74, 0.7, 0.08, C(st, "d"))


@icon("newspaper", "news", "headline")
def _news(i, st):
    i.rect(0.1, 0.1, 0.8, 0.8, C(st, "w"), 0.02)
    i.rect(0.16, 0.16, 0.68, 0.12, C(st, "d"))
    for r in range(6):
        i.line([(0.16, 0.38 + r * 0.08), (0.48, 0.38 + r * 0.08)], 0.6)
    i.rect(0.54, 0.36, 0.3, 0.26, C(st, "g"))


@icon("lightbulb", "idea", "invention")
def _bulb(i, st):
    i.circle(0.5, 0.4, 0.26, C(st, "y"))
    i.rect(0.38, 0.64, 0.24, 0.16, C(st, "g"))
    i.line([(0.42, 0.86), (0.58, 0.86)], 1.2)


@icon("chart_down", "crash", "loss", "decline")
def _down(i, st):
    i.line([(0.08, 0.08), (0.08, 0.92), (0.92, 0.92)], 1.2)
    i.line([(0.14, 0.24), (0.34, 0.36), (0.5, 0.3), (0.68, 0.6), (0.86, 0.82)], 2.2, st["bad"])


@icon("chart_up", "growth", "boom")
def _up(i, st):
    i.line([(0.08, 0.08), (0.08, 0.92), (0.92, 0.92)], 1.2)
    i.line([(0.14, 0.8), (0.34, 0.66), (0.5, 0.7), (0.68, 0.4), (0.86, 0.16)], 2.2, st["good"])


@icon("satellite")
def _sat(i, st):
    i.rect(0.38, 0.38, 0.24, 0.24, C(st, "g"))
    i.rect(0.04, 0.42, 0.3, 0.16, C(st, "sky"))
    i.rect(0.66, 0.42, 0.3, 0.16, C(st, "sky"))
    i.line([(0.5, 0.38), (0.5, 0.2)], 1.0)
    i.circle(0.5, 0.18, 0.04, C(st, "y"))


@icon("rocket", "missile")
def _rocket(i, st):
    i.poly([(0.5, 0.04), (0.62, 0.2), (0.62, 0.78), (0.38, 0.78), (0.38, 0.2)], C(st, "w"))
    i.poly([(0.38, 0.6), (0.24, 0.86), (0.38, 0.8)], C(st, "a"))
    i.poly([(0.62, 0.6), (0.76, 0.86), (0.62, 0.8)], C(st, "a"))
    i.circle(0.5, 0.36, 0.06, C(st, "sky"))


@icon("globe", "world", "earth")
def _globe(i, st):
    i.circle(0.5, 0.5, 0.4, C(st, "sky"))
    i.poly([(0.3, 0.3), (0.46, 0.24), (0.5, 0.4), (0.4, 0.56), (0.28, 0.46)], C(st, "gr"))
    i.poly([(0.58, 0.5), (0.74, 0.46), (0.78, 0.66), (0.62, 0.76)], C(st, "gr"))


@icon("briefcase", "deal", "business")
def _brief(i, st):
    i.rect(0.08, 0.3, 0.84, 0.56, C(st, "d"), 0.04)
    i.rect(0.36, 0.18, 0.28, 0.14, C(st, "d"), 0.03)
    i.rect(0.44, 0.48, 0.12, 0.1, C(st, "y"))


@icon("clock", "time", "deadline")
def _clock(i, st):
    i.circle(0.5, 0.5, 0.4, C(st, "w"))
    i.line([(0.5, 0.5), (0.5, 0.22)], 1.6)
    i.line([(0.5, 0.5), (0.7, 0.6)], 1.6)


@icon("lock", "secret", "security")
def _lock(i, st):
    i.rect(0.2, 0.44, 0.6, 0.46, C(st, "y"), 0.04)
    i.line([(0.32, 0.44), (0.32, 0.3), (0.5, 0.14), (0.68, 0.3), (0.68, 0.44)], 1.8)
    i.circle(0.5, 0.64, 0.06, C(st, "d"))


@icon("radio", "antenna", "broadcast")
def _radio(i, st):
    i.rect(0.1, 0.38, 0.8, 0.5, C(st, "d"), 0.04)
    i.circle(0.32, 0.63, 0.14, C(st, "g"))
    i.rect(0.56, 0.5, 0.26, 0.08, C(st, "y"))
    i.line([(0.7, 0.38), (0.86, 0.08)], 1.0)


@icon("submarine")
def _sub(i, st):
    i.rect(0.06, 0.46, 0.88, 0.26, C(st, "g"), 0.13)
    i.rect(0.4, 0.3, 0.2, 0.18, C(st, "g"), 0.03)
    i.line([(0.5, 0.3), (0.5, 0.16), (0.58, 0.16)], 1.0)
    for k in range(4):
        i.circle(0.24 + k * 0.16, 0.59, 0.03, C(st, "y"))


@icon("tank", "army")
def _tank(i, st):
    i.rect(0.08, 0.56, 0.84, 0.22, C(st, "d"), 0.11)
    i.poly([(0.18, 0.56), (0.26, 0.4), (0.7, 0.4), (0.78, 0.56)], C(st, "g"))
    i.line([(0.66, 0.46), (0.98, 0.4)], 2.0)


@icon("wall", "border_wall", "barrier")
def _wall(i, st):
    for r in range(4):
        for k in range(5):
            off = 0.09 if r % 2 else 0
            i.rect(0.02 + k * 0.19 + off - 0.09 * (r % 2), 0.28 + r * 0.14, 0.18, 0.13, C(st, "g"))
    i.line([(0.02, 0.24), (0.98, 0.24)], 1.6)


def draw_icon(c, name, x, y, s, st):
    name = str(name or "").lower().replace(" ", "_").replace("-", "_")
    fn = ICONS.get(name)
    if fn is None:
        fn = next((f for k, f in ICONS.items() if k in name or name in k), ICONS["briefcase"])
    fn(I(c, x, y, s, st), st)
