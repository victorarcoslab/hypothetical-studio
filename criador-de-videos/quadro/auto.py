"""Director: narration beats -> drawable quadro beats. One Gemini text call per 30 beats; keyword rules as fallback.
Same function names and signatures as traco.auto, so the existing pipelines can call either engine."""
import json
import re

from . import estilos, icones, mapa, planta

SPACE = ["sun", "star", "red_dwarf", "neutron_star", "black_hole", "earth", "moon", "mars", "venus", "mercury",
         "jupiter", "saturn", "uranus", "neptune", "pluto", "asteroid", "comet", "planet", "gas_giant"]

SCHEMAS = {
    "title": '{"kind": "title", "kicker": "2-4 words", "text": "max 8 words", "year": "optional, e.g. 1962"}',
    "stat": '{"kind": "stat", "value": "the number as spoken, max 10 chars, e.g. $5.9B, 64 km/h, 13 days", '
            '"text": "max 9 words of context", "trend": "up|down|none"}',
    "chart": '{"kind": "chart", "type": "line|bar", "title": "max 5 words", "unit": "e.g. $B or %", '
             '"points": [["label", number], ...3-10 points]}',
    "timeline": '{"kind": "timeline", "events": [["year", "max 5 words"], ...2-5], "focus": index of the event being narrated}',
    "compare": '{"kind": "compare", "left": {"name": "...", "value": "...", "icon": "optional icon"}, '
               '"right": {...}, "winner": "left|right|none"}',
    "list": '{"kind": "list", "title": "max 5 words", "items": ["max 5 words", ...2-4]}',
    "object": '{"kind": "object", "objects": ["icon", ...1-3], "text": "max 7 words", "cross": false}',
    "map": '{"kind": "map", "focus": "region name OR [country names]", "highlight": ["country names"], '
           '"pins": ["city names" or {"name": "...", "lon": 0, "lat": 0}], "arrows": [["from place", "to place"]]}',
    "blueprint": '{"kind": "blueprint", "object": "one object", "forces": [{"type": "wind|load|water|heat|vibration|pressure", '
                 '"from": "left|right|top|bottom"}], "crack": true, "callouts": ["max 3 words", ...0-3], "dims": "optional measurement"}',
    "space": '{"kind": "space", "layout": "single|row|orbit", "bodies": [{"type": "body type", "name": "label", '
             '"size": optional relative radius}]}',
    "document": '{"kind": "document", "agency": "who wrote it, generic", "date": "e.g. 14 OCT 1962", '
                '"title": "max 5 words", "stamp": "TOP SECRET|CLASSIFIED|DECLASSIFIED|CONFIDENTIAL", "lines": 8}',
    "photo": '{"kind": "photo", "query": "2-4 words for the NASA image library, e.g. Jupiter Great Red Spot"}',
}

STYLE_NOTES = {
    "grafico": "a business documentary: revenue charts, store counts, timelines of decisions, company vs company. "
               "Never draw a real logo or a real person: companies appear as their icon (store, phone, camera...).",
    "blueprint": "an engineering investigation drawn as blueprints: the structure, the forces on it, the crack where it "
                 "failed, numbers as stats, the sequence as a timeline. Respectful: never show victims.",
    "espaco": "a calm science channel: planets and stars to scale, orbits, huge numbers as stats, consequences over time "
              "as timelines. Use photo only for real NASA subjects (planets, the Moon, galaxies, missions).",
    "dossie": "a Cold War dossier: maps with the countries involved, pins on cities, arrows for flights, missiles and "
              "escapes, declassified documents, dates on timelines. Maps use TODAY's borders and names (East Germany = "
              "Germany, the Soviet Union = 'Soviet Union').",
    "atlas": "a friendly atlas: maps zoomed on the place being described, highlighted countries, pins on towns, "
             "comparisons and numbers as stats. Maps use today's borders.",
}


def director_prompt(style=None):
    st = estilos.get(style)
    kinds = st["kinds"]
    lines = "\n".join(f"- {SCHEMAS[k]}" for k in kinds)
    extra = []
    if "object" in kinds or "compare" in kinds:
        extra.append("icon/objects values: " + ", ".join(sorted({k for k in icones.ICONS})))
    if "blueprint" in kinds:
        extra.append("blueprint objects: " + ", ".join(planta.OBJECTS))
    if "space" in kinds:
        extra.append("space body types: " + ", ".join(SPACE))
    if "map" in kinds:
        extra.append("map regions: " + ", ".join(sorted(mapa.REGIONS)))
    return f"""You are the art director of a faceless documentary channel. The look is {STYLE_NOTES.get(st['name'], '')}
Each beat of the narration becomes ONE still image drawn by code, on screen for about 3 seconds with a slow zoom.
For every beat pick ONE kind and fill its fields, using ONLY these shapes:
{lines}
{chr(10).join(extra)}

Rules:
- The image must show what THIS beat says: the place being named, the number being said, the object being described.
- Numbers, names, dates and places come ONLY from the narration text. Never invent a figure; if the narration has no
  numbers, do not use chart or stat.
- Vary: never the same kind 3 beats in a row, and use at least 4 different kinds across the video.
- Short text everywhere: titles max 8 words, labels max 5. English only.
- The first beat must be striking (a map with a highlight, a big stat, a blueprint with a crack, a body in space).
Answer JSON only: {{"beats": [{{"i": 0, "kind": "...", ...fields}}]}} with exactly one entry per input beat, same "i"."""


def looks_from_cast(characters, genders=None):
    return {}


# ------------------------------------------------------------------ keyword rules (no LLM)
_YEAR = re.compile(r"\b(1[5-9]\d\d|20[0-4]\d)\b")
_NUMS = re.compile(r"(\$?\d[\d,.]*\s?(?:%|percent|million|billion|trillion|thousand|km/h|mph|km|miles|meters|feet|tons|"
                   r"years|days|hours|minutes|seconds|stores|people)?)", re.I)
_WORDNUM = re.compile(r"\b((?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|"
                      r"fifty|sixty|seventy|eighty|ninety|a hundred|hundred)(?:[ -](?:one|two|three|four|five|six|seven|"
                      r"eight|nine))?\s(?:thousand|million|billion|trillion|percent)?\s?(?:dollars|stores|people|years|"
                      r"days|miles|kilometers|meters|feet|tons)?)\b", re.I)
_COUNTRY_RE = None


def _countries_in(text):
    global _COUNTRY_RE
    if _COUNTRY_RE is None:
        names = set()
        for c in mapa.world()["countries"]:
            if len(c["n"]) > 3:
                names.add(c["n"])
        names |= {k.title() for k in mapa.ALIASES if len(k) > 3}
        _COUNTRY_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")\b")
    return list(dict.fromkeys(_COUNTRY_RE.findall(text)))


def _cities_in(text):
    out = []
    for p in mapa.world()["places"]:
        if p[4] > 300000 and len(p[0]) > 3 and re.search(r"\b" + re.escape(p[0]) + r"\b", text):
            out.append(p[0])
    return out[:3]


_W = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
      "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
      "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "a hundred": 100}
_MULT = {"thousand": "K", "million": "M", "billion": "B", "trillion": "T", "percent": "%"}


def _spoken_to_short(v):
    """"forty percent" -> "40%", "two billion dollars" -> "$2B", "64 km/h" stays."""
    words = v.lower().replace("-", " ").split()
    if not words or words[0] not in _W:
        return v.replace(" percent", "%")
    n = 0
    i = 0
    while i < len(words) and words[i] in _W:
        n += _W[words[i]]
        i += 1
    rest = words[i:]
    suf = "".join(_MULT.get(w, "") for w in rest)
    unit = " ".join(w for w in rest if w not in _MULT and w != "dollars")
    out = ("$" if "dollars" in rest else "") + str(n) + suf
    return (out + (" " + unit if unit else "")).strip()


def _short(text, n=7):
    w = re.sub(r"[^\w\s'$%-]", "", text).split()
    return " ".join(w[:n])


def beat_from_text(scene, characters=None, label=None, say="", index=0, prev_scene=None, style=None):
    st = estilos.get(style)
    kinds = st["kinds"]
    t = f"{say} {scene}".strip()
    low = t.lower()
    years = _YEAR.findall(t)
    cs = _countries_in(t) if "map" in kinds else []
    cities = _cities_in(t) if "map" in kinds else []
    if "map" in kinds and (cs or cities):
        b = {"kind": "map", "highlight": cs[:3], "pins": cities}
        if not cs:
            b["focus"] = None
        return b
    if "blueprint" in kinds:
        for name in planta.OBJECTS:
            key = name.split("_")[-1]
            if key in low or name.replace("_", " ") in low:
                return {"kind": "blueprint", "object": name, "crack": any(w in low for w in ("crack", "fail", "collapse", "broke", "snap")),
                        "forces": ["wind"] if "wind" in low else (["load"] if any(w in low for w in ("weight", "load", "people")) else [])}
    if "space" in kinds:
        found = [b for b in SPACE if re.search(r"\b" + b.replace("_", " ") + r"s?\b", low)]
        if found:
            return {"kind": "space", "bodies": [{"type": b, "name": b.replace("_", " ").title()} for b in found[:3]],
                    "layout": "row" if len(found) > 1 else "single"}
    if len(years) >= 2 and "timeline" in kinds:
        ys = list(dict.fromkeys(years))[:4]
        return {"kind": "timeline", "events": [[y, ""] for y in ys], "focus": len(ys) - 1}
    m = _NUMS.search(t) or _WORDNUM.search(t)
    if m and "stat" in kinds and not (years and m.group(1).strip() in years):
        v = _spoken_to_short(m.group(1).strip())
        return {"kind": "stat", "value": v[:12], "text": _short(say, 9),
                "trend": "down" if re.search(r"lost|fell|drop|crash|down|bankrupt", low) else "none"}
    if "object" in kinds:
        for k in icones.ICONS:
            if re.search(r"\b" + k.replace("_", " ") + r"s?\b", low):
                return {"kind": "object", "objects": [k], "text": _short(say, 7)}
    if "document" in kinds and re.search(r"secret|classified|cia|kgb|spy|memo|report|file", low):
        return {"kind": "document", "title": _short(say, 4), "stamp": "TOP SECRET" if "secret" in low else "CLASSIFIED",
                "date": years[0] if years else ""}
    if "space" in kinds:
        return {"kind": "space", "bodies": [{"type": ["earth", "moon", "jupiter", "sun", "saturn", "mars"][index % 6]}],
                "layout": "single"}
    if "map" in kinds and st["name"] in ("dossie", "atlas"):
        return {"kind": "map", "focus": "world" if index % 3 else "europe"}
    return {"kind": "title", "text": _short(say, 7), "kicker": label if isinstance(label, str) else "",
            "year": years[0] if years else ""}


def _clean(b, style):
    st = estilos.get(style)
    if not isinstance(b, dict):
        return None
    k = str(b.get("kind") or "").lower()
    if k not in st["kinds"] and k != "title":
        return None
    b = {kk: v for kk, v in b.items() if kk != "i"}
    b["kind"] = k
    return b


def direct(beats, characters=None, ask_json=None, chunk=30, log=None, genders=None, style=None):
    out = [None] * len(beats)
    if ask_json:
        system = director_prompt(style)
        for a in range(0, len(beats), chunk):
            part = beats[a:a + chunk]
            user = "Beats:\n" + json.dumps([{"i": a + j, "say": b.get("say", ""), "idea": b.get("scene", "")}
                                            for j, b in enumerate(part)], ensure_ascii=False)
            try:
                res = ask_json(system, user)
                rows = res.get("beats", []) if isinstance(res, dict) else res
                for r in rows if isinstance(rows, list) else []:
                    if not isinstance(r, dict):
                        continue
                    i = r.get("i")
                    if isinstance(i, str) and i.strip().isdigit():
                        i = int(i)
                    if isinstance(i, int) and 0 <= i < len(beats):
                        out[i] = _clean(r, style)
            except Exception as e:     # quota, network, bad JSON: rules below
                if log:
                    log("quadro director fallback (%s)" % str(e)[:120])
    prev = None
    run = 0
    for i, b in enumerate(beats):
        if out[i] is None:
            out[i] = beat_from_text(b.get("scene", ""), characters, None, b.get("say", ""), i, prev, style)
        # never the same kind 3 times in a row
        k = out[i]["kind"]
        run = run + 1 if k == prev else 1
        if run >= 3 and k != "map":
            out[i] = {"kind": "title", "text": _short(b.get("say", ""), 7)}
            run = 1
        prev = out[i]["kind"]
        if b.get("label") and "label" not in out[i]:
            out[i]["label"] = b["label"] if isinstance(b["label"], dict) else {"text": str(b["label"])}
    return out
