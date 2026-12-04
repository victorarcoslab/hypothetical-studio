"""Low-level helpers (skia): colours, paints, fonts, text that fits a box."""
import math
import os

import skia

HERE = os.path.dirname(os.path.abspath(__file__))
_TF = {}


def col(c, a=255):
    a = c[3] if len(c) > 3 and a == 255 else a
    return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(a))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def fill(c, a=255):
    return skia.Paint(AntiAlias=True, Color=col(c, a))


def stroke(c, w, a=255, dash=None, cap="round"):
    p = skia.Paint(AntiAlias=True, Color=col(c, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                   StrokeCap=skia.Paint.kRound_Cap if cap == "round" else skia.Paint.kButt_Cap,
                   StrokeJoin=skia.Paint.kRound_Join)
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make(list(dash), 0))
    return p


def typeface(name, weight=None):
    key = (name, weight)
    if key not in _TF:
        tf = skia.Typeface.MakeFromFile(os.path.join(HERE, "fonts", name))
        if tf is None:
            tf = skia.Typeface.MakeDefault()
        if weight:
            C = skia.FontArguments.VariationPosition.Coordinate
            vp = skia.FontArguments.VariationPosition(skia.FontArguments.VariationPosition.Coordinates([C(0x77676874, weight)]))
            fa = skia.FontArguments()
            fa.setVariationDesignPosition(vp)
            tf = tf.makeClone(fa) or tf
        _TF[key] = tf
    return _TF[key]


def font(spec, size):
    """spec = "File.ttf" or ("File[wght].ttf", 700)."""
    if isinstance(spec, (tuple, list)):
        f = skia.Font(typeface(spec[0], spec[1]), size)
    else:
        f = skia.Font(typeface(spec), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def tw(text, f):
    return f.measureText(text)


def text(c, s, x, y, spec, size, color, align="left", a=255, halo=None, halo_w=0):
    """Draw one line; y = baseline. align left/center/right."""
    f = font(spec, size)
    w = tw(s, f)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    if halo is not None and halo_w > 0:
        p = stroke(halo, halo_w)
        c.drawString(s, x, y, f, p)
    c.drawString(s, x, y, f, fill(color, a))
    return w


def fit_size(s, spec, size, maxw, minsize=12):
    while size > minsize and tw(s, font(spec, size)) > maxw:
        size *= 0.94
    return size


def wrap(s, spec, size, maxw):
    words = str(s).split()
    lines, cur = [], ""
    f = font(spec, size)
    for w in words:
        t = (cur + " " + w).strip()
        if cur and tw(t, f) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def block(c, s, x, y, w, h, spec, size, color, align="left", lh=1.12, maxlines=4, minsize=14, halo=None, halo_w=0,
          valign="top"):
    """Wrap text into box (x,y,w,h), shrinking until it fits. Returns used height."""
    s = str(s or "").strip()
    if not s:
        return 0
    while True:
        lines = wrap(s, spec, size, w)
        too_wide = any(tw(l, font(spec, size)) > w for l in lines)
        if (len(lines) <= maxlines and len(lines) * size * lh <= h and not too_wide) or size <= minsize:
            break
        size *= 0.93
    lines = lines[:maxlines]
    total = len(lines) * size * lh
    yy = y + (h - total) / 2 if valign == "middle" else (y + h - total if valign == "bottom" else y)
    for i, l in enumerate(lines):
        xx = x + (w / 2 if align == "center" else (w if align == "right" else 0))
        text(c, l, xx, yy + size * (i + 0.86) * lh, spec, size, color, align, halo=halo, halo_w=halo_w)
    return total


def rrect(c, x, y, w, h, r, paint):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r), paint)


def arrow(c, x0, y0, x1, y1, color, w, head=None, a=255, dash=None):
    head = head or w * 3.2
    ang = math.atan2(y1 - y0, x1 - x0)
    ex, ey = x1 - math.cos(ang) * head * 0.7, y1 - math.sin(ang) * head * 0.7
    p = skia.Path()
    p.moveTo(x0, y0)
    p.lineTo(ex, ey)
    c.drawPath(p, stroke(color, w, a, dash))
    h = skia.Path()
    h.moveTo(x1, y1)
    h.lineTo(x1 - math.cos(ang - 0.45) * head, y1 - math.sin(ang - 0.45) * head)
    h.lineTo(x1 - math.cos(ang + 0.45) * head, y1 - math.sin(ang + 0.45) * head)
    h.close()
    c.drawPath(h, fill(color, a))


class Rng:
    def __init__(self, seed):
        self.s = (int(seed) * 7919 + 104729) % 2147483647 or 1

    def __call__(self):
        self.s = self.s * 16807 % 2147483647
        return self.s / 2147483647

    def uni(self, a, b):
        return a + (b - a) * self()
