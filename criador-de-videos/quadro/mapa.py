"""Maps drawn from Natural Earth (public domain, 1:50m), bundled in data/mundo.json.gz. No network."""
import gzip
import json
import math
import os

import skia

from .draw import arrow, col, fill, stroke, text, tw, font

HERE = os.path.dirname(os.path.abspath(__file__))
_W = None

ALIASES = {
    "usa": "USA", "us": "USA", "u.s.": "USA", "united states": "USA", "america": "USA", "united states of america": "USA",
    "uk": "GBR", "britain": "GBR", "great britain": "GBR", "england": "GBR", "scotland": "GBR", "wales": "GBR",
    "russia": "RUS", "soviet union": "USSR", "ussr": "USSR", "the soviet union": "USSR",
    "east germany": "DEU", "west germany": "DEU", "germany": "DEU", "holland": "NLD", "the netherlands": "NLD",
    "south korea": "KOR", "north korea": "PRK", "korea": "KOR", "czechoslovakia": ["CZE", "SVK"],
    "yugoslavia": ["SRB", "HRV", "BIH", "SVN", "MKD", "MNE", "KOS"], "congo": "COD", "drc": "COD", "uae": "ARE",
    "ivory coast": "CIV", "burma": "MMR", "persia": "IRN", "siam": "THA", "vatican": "VAT", "turkey": "TUR",
    "czech republic": "CZE", "czechia": "CZE", "greenland": "GRL", "taiwan": "TWN",
}
USSR = ["RUS", "UKR", "BLR", "KAZ", "UZB", "TKM", "KGZ", "TJK", "GEO", "ARM", "AZE", "MDA", "LTU", "LVA", "EST"]
REGIONS = {
    "world": (-170, -58, 180, 80), "europe": (-25, 34, 45, 71), "western europe": (-12, 35, 20, 60),
    "eastern europe": (12, 40, 50, 62), "africa": (-20, -36, 53, 38), "asia": (25, -10, 150, 75),
    "east asia": (95, 18, 150, 55), "southeast asia": (90, -11, 142, 25), "middle east": (25, 12, 63, 42),
    "north america": (-170, 7, -50, 75), "south america": (-85, -57, -32, 14), "central america": (-118, 6, -59, 33),
    "caribbean": (-86, 9, -59, 28), "oceania": (110, -48, 180, 0), "pacific": (120, -50, 250, 60),
    "atlantic": (-80, -40, 15, 65), "arctic": (-180, 60, 180, 85), "antarctica": (-180, -90, 180, -60),
    "mediterranean": (-8, 29, 38, 47), "scandinavia": (4, 54, 32, 71), "balkans": (13, 39, 30, 47),
    "caucasus": (36, 38, 51, 44), "berlin": (12.9, 52.3, 13.9, 52.7), "cuba": (-86, 19, -73, 24),
    "korean peninsula": (123, 33, 132, 43.5), "india": (66, 6, 98, 37),
}


def world():
    global _W
    if _W is None:
        with gzip.open(os.path.join(HERE, "data", "mundo.json.gz"), "rt") as f:
            _W = json.load(f)
        _W["by"] = {}
        for c in _W["countries"]:
            for k in (c["n"], c.get("nl"), c["a3"]):
                if k:
                    _W["by"][str(k).lower()] = c
    return _W


def find_country(name):
    w = world()
    if not name:
        return []
    k = str(name).strip().lower()
    a = ALIASES.get(k, None)
    if a == "USSR":
        return [w["by"][x.lower()] for x in USSR if x.lower() in w["by"]]
    if isinstance(a, list):
        return [w["by"][x.lower()] for x in a if x.lower() in w["by"]]
    if a:
        k = a.lower()
    c = w["by"].get(k)
    if c is None and k.startswith("the "):
        c = w["by"].get(k[4:])
    return [c] if c else []


def find_place(name):
    w = world()
    k = str(name).strip().lower()
    best = None
    for p in w["places"]:
        if p[0].lower() == k and (best is None or p[4] > best[4]):
            best = p
    return (best[1], best[2]) if best else None


def point(v):
    """[lon, lat] | "City" | "Country" -> (lon, lat) or None."""
    if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
        return float(v[0]), float(v[1])
    if isinstance(v, dict):
        if "lon" in v and "lat" in v:
            try:
                return float(v["lon"]), float(v["lat"])
            except (TypeError, ValueError):
                return None
        v = v.get("name")
    if isinstance(v, str):
        p = find_place(v)
        if p:
            return p
        cs = find_country(v)
        if cs and cs[0].get("lx") is not None:
            return cs[0]["lx"], cs[0]["ly"]
    return None


def _ring_area(r):
    return abs(sum(r[i][0] * r[i - 1][1] - r[i - 1][0] * r[i][1] for i in range(len(r)))) / 2


def _main_bbox(c):
    """Bbox of a country's mainland (largest ring plus rings close to it), so overseas islands don't widen it."""
    rings = sorted(c["r"], key=_ring_area, reverse=True)
    if not rings:
        return None
    xs = [p[0] for p in rings[0]]
    ys = [p[1] for p in rings[0]]
    bb = [min(xs), min(ys), max(xs), max(ys)]
    for r in rings[1:]:
        rx = [p[0] for p in r]
        ry = [p[1] for p in r]
        if min(rx) > bb[0] - 6 and max(rx) < bb[2] + 6 and min(ry) > bb[1] - 6 and max(ry) < bb[3] + 6:
            bb = [min(bb[0], min(rx)), min(bb[1], min(ry)), max(bb[2], max(rx)), max(bb[3], max(ry))]
    return bb


def resolve(beat):
    """-> (bbox, highlight countries, pins [(name, lon, lat)], arrows [((lon,lat),(lon,lat))])"""
    hl = []
    groups = []
    for n in _as_list(beat.get("highlight")):
        cs = find_country(n)
        hl += cs
        if cs:
            big = max(cs, key=lambda c: max((_ring_area(r) for r in c["r"]), default=0))
            nm = str(n) if len(cs) > 1 or str(n).lower() in ALIASES else big["n"]
            groups.append((nm.title() if nm.islower() else nm, big))
    focus = beat.get("focus") or beat.get("region")
    bb = None
    if isinstance(focus, (list, tuple)) and len(focus) == 4 and all(isinstance(x, (int, float)) for x in focus):
        bb = list(focus)
    elif isinstance(focus, str) and focus.strip().lower() in REGIONS:
        bb = list(REGIONS[focus.strip().lower()])
    else:
        fc = []
        for n in _as_list(focus):
            fc += find_country(n)
        fc = fc or hl
        boxes = [b for b in (_main_bbox(c) for c in fc) if b]
        if boxes:
            bb = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
    pins = []
    for p in _as_list(beat.get("pins")):
        nm = p.get("name") if isinstance(p, dict) else (p if isinstance(p, str) else "")
        pt = point(p)
        if pt:
            pins.append((nm or "", pt[0], pt[1]))
    arrows = []
    for a in _as_list(beat.get("arrows")):
        if isinstance(a, dict):
            a = [a.get("from"), a.get("to")]
        if isinstance(a, (list, tuple)) and len(a) == 2:
            p0, p1 = point(a[0]), point(a[1])
            if p0 and p1:
                arrows.append((p0, p1))
    if bb is None and (pins or arrows):
        pts = [(x, y) for _, x, y in pins] + [q for a in arrows for q in a]
        if pts:
            bb = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
    if bb is None:
        bb = list(REGIONS["world"])
    # never zoom closer than ~9 x 6 degrees: 1:50m data has no street detail
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    if bb[2] - bb[0] < 9:
        bb[0], bb[2] = cx - 4.5, cx + 4.5
    if bb[3] - bb[1] < 6:
        bb[1], bb[3] = cy - 3, cy + 3
    return bb, hl, pins, arrows, groups


def _as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


class Proj:
    def __init__(self, bb, box):
        x, y, w, h = box
        lon0, lat0, lon1, lat1 = bb
        self.world = (lon1 - lon0) > 200
        if self.world:
            f = self._ee
        else:
            self.k = math.cos(math.radians(max(-70, min(70, (lat0 + lat1) / 2))))
            f = lambda lo, la: (lo * self.k, -la)
        self.f = f
        # pad and fit to the box aspect
        pts = [f(lo, la) for lo in (lon0, (lon0 + lon1) / 2, lon1) for la in (lat0, (lat0 + lat1) / 2, lat1)]
        mx0, mx1 = min(p[0] for p in pts), max(p[0] for p in pts)
        my0, my1 = min(p[1] for p in pts), max(p[1] for p in pts)
        pad = 0.04 if self.world else 0.12
        dx, dy = max(mx1 - mx0, 1e-3), max(my1 - my0, 1e-3)
        mx0 -= dx * pad; mx1 += dx * pad; my0 -= dy * pad; my1 += dy * pad
        dx, dy = mx1 - mx0, my1 - my0
        s = min(w / dx, h / dy)
        self.s = s
        self.ox = x + (w - dx * s) / 2 - mx0 * s
        self.oy = y + (h - dy * s) / 2 - my0 * s

    @staticmethod
    def _ee(lon, lat):
        A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
        M = math.sqrt(3) / 2
        th = math.asin(M * math.sin(math.radians(lat)))
        t2 = th * th
        t6 = t2 * t2 * t2
        xx = 2 * math.sqrt(3) * math.radians(lon) * math.cos(th) / (3 * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
        yy = th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
        return xx * 57.3, -yy * 57.3

    def __call__(self, lon, lat):
        a, b = self.f(lon, lat)
        return self.ox + a * self.s, self.oy + b * self.s


def _path(ring, P):
    p = skia.Path()
    for i, (lo, la) in enumerate(ring):
        x, y = P(lo, la)
        if i == 0:
            p.moveTo(x, y)
        else:
            p.lineTo(x, y)
    p.close()
    return p


def draw_map(c, beat, box, st, W, H, full=True):
    """Draws the map in box (x,y,w,h). full=True: sea fills the whole canvas."""
    w = world()
    bb, hl, pins, arrows, groups = resolve(beat)
    P = Proj(bb, box)
    x, y, bw, bh = box
    if full:
        c.drawRect(skia.Rect.MakeWH(W, H), fill(st["sea"]))
        clip = skia.Rect.MakeWH(W, H)
    else:
        clip = skia.Rect.MakeXYWH(x, y, bw, bh)
        c.save()
        c.clipRect(clip)
        c.drawRect(clip, fill(st["sea"]))
    if P.world:   # graticule
        for lo in range(-180, 181, 30):
            g = skia.Path()
            for i, la in enumerate(range(-85, 86, 5)):
                px, py = P(lo, la)
                g.moveTo(px, py) if i == 0 else g.lineTo(px, py)
            c.drawPath(g, stroke(st["border"], 1.2, 60))
        for la in range(-60, 81, 30):
            g = skia.Path()
            for i, lo in enumerate(range(-180, 181, 5)):
                px, py = P(lo, la)
                g.moveTo(px, py) if i == 0 else g.lineTo(px, py)
            c.drawPath(g, stroke(st["border"], 1.2, 60))
    hl_ids = {id(h) for h in hl}
    bw_line = max(1.2, min(W, H) / 700)
    cx0, cy0, cx1, cy1 = clip.left() - 50, clip.top() - 50, clip.right() + 50, clip.bottom() + 50
    shadow = []
    for cty in w["countries"]:
        for r in cty["r"]:
            # quick reject
            xs = [P(*r[0]), P(*r[len(r) // 2])]
            p = _path(r, P)
            b = p.getBounds()
            if b.right() < cx0 or b.left() > cx1 or b.bottom() < cy0 or b.top() > cy1:
                continue
            is_hl = id(cty) in hl_ids
            c.drawPath(p, fill(st["hl"] if is_hl else st["land"]))
            c.drawPath(p, stroke(st["border"], bw_line * (1.0 if not is_hl else 1.3)))
            if is_hl:
                shadow.append(p)
    for r in w["lakes"]:
        p = _path(r, P)
        b = p.getBounds()
        if b.width() < 6 or b.right() < cx0 or b.left() > cx1 or b.bottom() < cy0 or b.top() > cy1:
            continue
        c.drawPath(p, fill(st["sea"]))
    for p in shadow:   # outline highlighted countries on top
        c.drawPath(p, stroke(st["ink"] if st["name"] != "blueprint" else (255, 255, 255), bw_line * 2.4))
    # labels of highlighted countries
    fs = min(W, H) * 0.036
    placed = [P(lo, la) for _, lo, la in pins]
    for nm0, h in groups[:4]:
        if h.get("lx") is None:
            continue
        lx, ly = P(h["lx"], h["ly"])
        if any(abs(lx - px) < fs * 5 and abs(ly - py) < fs * 1.6 for px, py in placed):
            continue
        placed.append((lx, ly))
        if x < lx < x + bw and y < ly < y + bh:
            name = nm0.upper() if st["caps"] else nm0
            text(c, name, lx, ly + fs * 0.35, st["cond"], fs, st["ink"], "center", halo=st["sea"] if st["name"] != "atlas" else st["land"],
                 halo_w=fs * 0.22)
    for (p0, p1) in arrows:
        x0, y0 = P(*p0)
        x1, y1 = P(*p1)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        d = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / (d or 1), (x1 - x0) / (d or 1)
        qx, qy = mx + nx * d * 0.18, my + ny * d * 0.18
        pa = skia.Path()
        pa.moveTo(x0, y0)
        pa.quadTo(qx, qy, x1, y1)
        lw = max(5, min(W, H) / 150)
        c.drawPath(pa, stroke(st["sea"], lw * 2.2))
        c.drawPath(pa, stroke(st["accent"], lw, dash=(lw * 3, lw * 1.6)))
        ang = math.atan2(y1 - qy, x1 - qx)
        arrow(c, x1 - math.cos(ang) * lw * 3, y1 - math.sin(ang) * lw * 3, x1, y1, st["accent"], lw)
    pf = min(W, H) * 0.032
    for (nm, lo, la) in pins:
        px, py = P(lo, la)
        r = min(W, H) * 0.012
        c.drawCircle(px, py, r * 2.2, fill(st["accent"], 70))
        c.drawCircle(px, py, r, fill(st["accent"]))
        c.drawCircle(px, py, r, stroke(st["ink"] if st["name"] != "atlas" else (255, 255, 255), r * 0.35))
        if nm:
            right = px < x + bw * 0.7
            text(c, nm, px + (r * 1.8 if right else -r * 1.8), py + pf * 0.35, st["text"], pf, st["ink"],
                 "left" if right else "right", halo=st["sea"] if st["name"] != "atlas" else (255, 255, 255), halo_w=pf * 0.25)
    if not full:
        c.restore()
    return P
