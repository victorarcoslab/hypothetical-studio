"""Roteirista + diretor de cenas automático do motor 2D (Gemini grátis, nunca Claude).

    python motor2d/gerar.py [--tema "texto"]      -> motor2d/script.json

1. Gemini escolhe um tema novo (nicho do canal, fora de motor2d/feitos.json) e escreve ~19 s de narração em linhas
   (uma linha = um corte), legendas e, para cada linha, uma cena do cardápio fixo (src/shots.js) com um objeto da
   biblioteca (src/core/kit.js PROPS). Nenhum código é escrito pelo modelo: só escolhas validadas aqui.
2. Um segundo pedido ao Gemini checa os fatos. Reprovou: refaz com o motivo (até 4 vezes).
"""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "nuvem"))
from llm import ask_json  # noqa: E402

SCENES = {
    "hook": "FIRST line only. Room, the hero holds the prop. action 'eat' = puts it in his mouth and gulps (for swallowing topics); action 'show' = holds it up, shocked. on = last key word.",
    "react": "Room, hero reacts. mood 'shock'|'smirk'|'think'. Optional label = 1-2 word exclamation popping on 'on' (e.g. 'WAIT!'). Optional prop held.",
    "xray_swallow": "X-ray body, the prop travels from mouth down to the stomach, arriving on 'on'.",
    "xray_heart": "X-ray body with a big beating heart. effect 'fast'|'slow'|'normal'. label = short pill (e.g. '150 BPM').",
    "stomach": "Inside the stomach, the prop floats in acid. effect 'acid'|'dissolve'|'none'. crack=true -> red X lands on 'on' (acid fails); else label = tag pointing at the prop.",
    "gut": "X-ray intestine, the prop travels all the way through it (passing through the body).",
    "timer": "Stopwatch spinning, labels = 2-3 short time steps (e.g. ['HOUR 1','HOUR 2']). exit=true -> the prop zips away on 'on' (it's gone/out).",
    "myth": "ONLY for a popular belief that is FALSE (the red X means: not true). Tear-off card with big (<=4 chars, e.g. '7') and small (<=8 chars, e.g. 'YEARS'); a red X slams on 'on'. Use to bust a myth.",
    "danger": "The prop in a pulsing red ring with a warning sign; label = red pill (e.g. 'TOXIC'). crack=true shows it cracked open.",
    "number": "One huge value (big, <=8 chars, e.g. '37°C', '3X', '200') pops on 'on', label = pill under it; optional prop above.",
    "versus": "Two props side by side: prop (left, wrong) and prop2 (right, right), label/label2 under them; on 'on' red X on the left, check on the right.",
    "crunch": "Teeth bite down on three copies of the prop and crack/squash them; label = sound word (e.g. 'CRUNCH!').",
    "travel": "The prop flies across the screen along an arrow; label = pill (e.g. 'TO YOUR LIVER').",
    "outro": "LAST line only. Hero wags his finger at the camera, grins on 'on'. exit=true -> the prop flies away (e.g. 'spit it out').",
}
PROPS = ["gum", "pit", "cherry", "coin", "ice", "drop", "tablet", "battery", "magnet", "bulb", "phone", "seed", "bean", "bone",
         "apple", "egg", "coffee", "candy", "bubble", "brain", "lungs", "bacteria", "sun"]
BANNED = ["swallowing gum", "swallowing a cherry pit", "any fruit seed or pit"]

SYSTEM = f"""You write and direct 19-second faceless YouTube Shorts for the channel "Hypothetical Hours"
("impossible questions, real science, one step at a time"), in the flat 2D "what happens if" style: a simple cartoon
hero, x-ray views of the body, bold captions. Topics: what happens to YOUR BODY or in everyday life if you do / eat /
skip / touch something (body, food, sleep, temperature, everyday physics). Only topics these scenes can show.

NARRATION RULES
- 48 to 56 words in total, 7 to 9 lines. A line is a CUT (1.5-3 s), not a sentence: split sentences at natural pauses.
- Talk like explaining to a friend: flowing sentences with connecting words ("Well,", "where", "but", "so").
- Shape: hook question -> what happens step by step -> a surprise or busted myth -> twist "But if you..." (the danger,
  red) -> a punchy last line to camera that loops back to the hook.
- Numbers written as said ("seven", "thirty-seven degrees"). Original writing. Every fact must be true and mainstream
  (cite 2 real reputable sources: NIH, Mayo Clinic, Cleveland Clinic, poison.org, Healthline, Britannica...). No gore,
  no medical advice beyond common sense, no scary misinformation.

CAPTIONS ("caps"): chunks separated by " | ", 1-3 words each, UPPERCASE, exactly ONE word per chunk marked with *
(the key word, goes yellow). Each chunk starts with the same word that is spoken at that moment. Example:
"text": "Well, it slides right down into your stomach," -> "caps": "WELL, IT *SLIDES | INTO YOUR *STOMACH"

SCENES: every line has "scene": {{"type": ..., "prop": ..., "on": "<one word copied from that line's text>", ...}}.
Types (fields in the description):
""" + "\n".join(f"- {k}: {v}" for k, v in SCENES.items()) + f"""
Props (pick the closest, or {{"name":"shape","shape":"circle|oval|square|blob","color":"#RRGGBB"}}): {", ".join(PROPS)}.
Use the SAME main prop through the video. Line 1 is "hook", the last line is "outro". Use at least 6 different types and
never the same type on two lines in a row. Labels are short UPPERCASE (max 14 chars).

Answer ONLY JSON: {{"title": "...", "topic": "short topic name", "sources": ["...", "..."],
"lines": [{{"text": "...", "caps": "...", "scene": {{...}}}}]}}"""

CHECK = """You are a strict science fact-checker for short educational videos. Check every factual claim in the
narration below. Answer ONLY JSON: {"ok": true|false, "problems": ["..."]}. ok=false if any claim is false,
exaggerated enough to mislead, or dangerous advice. Simplifications that stay true are fine."""

norm = lambda w: re.sub(r"[^a-z0-9']+", "", str(w).lower())


def fix_caps(text: str, caps: str) -> str:
    chunks = [c.strip() for c in (caps or "").split("|") if c.strip()]
    if not chunks:
        ws = text.upper().split()
        chunks = [" ".join(ws[i:i + 3]) for i in range(0, len(ws), 3)]
    out = []
    for c in chunks:
        ws = c.split()
        while len(ws) > 3:
            out.append(ws[:2]); ws = ws[2:]
        out.append(ws)
    res = []
    for ws in out:
        stars = [i for i, w in enumerate(ws) if w.startswith("*")]
        ws = [w.lstrip("*") for w in ws]
        k = stars[0] if stars else max(range(len(ws)), key=lambda i: len(re.sub(r"[^A-Z]", "", ws[i].upper())))
        ws[k] = "*" + ws[k]
        res.append(" ".join(w.upper() for w in ws))
    return " | ".join(res)


def validate(d: dict) -> list[str]:
    errs = []
    lines = d.get("lines") or []
    if not 6 <= len(lines) <= 10:
        errs.append(f"{len(lines)} lines (need 7-9)")
    words = sum(len(l.get("text", "").split()) for l in lines)
    if not 44 <= words <= 60:
        errs.append(f"{words} words (need 48-56)")
    types = []
    for i, l in enumerate(lines):
        sc = l.setdefault("scene", {})
        if sc.get("type") not in SCENES:
            errs.append(f"line {i}: unknown scene type {sc.get('type')}")
        types.append(sc.get("type"))
        p = sc.get("prop")
        if isinstance(p, str) and p not in PROPS:
            sc["prop"] = {"name": "shape", "shape": "oval", "color": "#9C7046"}
        lw = [norm(w) for w in l.get("text", "").split()]
        if norm(sc.get("on", "")) not in lw:
            sc["on"] = max(l.get("text", "x").split(), key=lambda w: len(norm(w)))
        l["caps"] = fix_caps(l.get("text", ""), l.get("caps", ""))
        for k in ("label", "label2", "big", "small"):
            if k in sc and sc[k] is not None:
                sc[k] = str(sc[k])[:14]
    if types and types[0] != "hook":
        lines[0]["scene"]["type"] = "hook"
    if types and types[-1] != "outro":
        lines[-1]["scene"]["type"] = "outro"
    if any(a == b for a, b in zip(types, types[1:])):
        errs.append("same scene type on two lines in a row")
    if len(set(types)) < 5:
        errs.append("too few different scene types")
    if len(d.get("sources") or []) < 2:
        errs.append("need 2 sources")
    return errs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tema", default=""); a = ap.parse_args()
    feitos = json.loads((HERE / "feitos.json").read_text()) if (HERE / "feitos.json").exists() else []
    avoid = BANNED + feitos
    user = (f"Topic: {a.tema}" if a.tema else "Pick ONE fresh, surprising topic yourself.") + \
        "\nAlready made (never repeat, never the same kind of object or the same idea): " + "; ".join(avoid[-80:])
    feedback = ""
    for attempt in range(5):
        d = ask_json(SYSTEM, user + feedback, temperature=0.9)
        errs = validate(d)
        if errs:
            feedback = "\n\nYour previous answer was rejected: " + "; ".join(errs) + ". Write a new one that fixes this."
            print(f"try {attempt + 1}: rejected ({'; '.join(errs)})", flush=True); continue
        narr = " ".join(l["text"] for l in d["lines"])
        fc = ask_json(CHECK, f"Topic: {d.get('topic')}\nNarration: {narr}\nSources given: {d.get('sources')}", temperature=0.1)
        if not fc.get("ok", False):
            feedback = "\n\nFact-check failed: " + "; ".join(fc.get("problems") or ["unclear"]) + ". Fix it (or pick another topic)."
            print(f"try {attempt + 1}: fact-check failed ({feedback.strip()})", flush=True); continue
        script = {"title": d.get("title", "What happens if...?"), "topic": d.get("topic", ""), "voice": "am_michael",
                  "speed": 1.05, "lead": 0.4, "outro": 0.8, "gap": 0.22, "music": "bed", "sources": d["sources"],
                  "lines": [{"text": l["text"], "caps": l["caps"], "scene": l["scene"]} for l in d["lines"]],
                  "factcheck": fc}
        (HERE / "script.json").write_text(json.dumps(script, indent=1, ensure_ascii=False))
        print(f"script.json: {script['title']} ({sum(len(l['text'].split()) for l in d['lines'])} words, try {attempt + 1})")
        return
    raise SystemExit("gerar: no valid script after 5 tries")


if __name__ == "__main__":
    main()
