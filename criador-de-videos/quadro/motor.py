"""Long-video adapter (longo/visual.py contract): NAME, DRAWS_LABELS, prepare, render_still, render_thumb.

    # longo/motor_quadro.py
    import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "criador-de-videos"))
    from quadro.motor import *
"""
import json
import os

from . import render_still as _still
from .auto import beat_from_text, direct

NAME = "quadro"
DRAWS_LABELS = True
__all__ = ["NAME", "DRAWS_LABELS", "prepare", "render_still", "render_thumb"]


def _all_beats(script):
    if script.get("beats"):
        return script["beats"]
    out = []
    for ch in script.get("chapters", []):
        out.extend(ch.get("beats", []))
    return out


def prepare(ctx):
    script = ctx["script"]
    beats = _all_beats(script)
    ask = None
    if not os.environ.get("QUADRO_NO_LLM"):
        try:
            from llm import ask_json          # longo/llm.py (Gemini free tier)
            ask = lambda system, user: ask_json(system, user, temperature=0.6, allow_list=True)
        except Exception:
            ask = None
    ctx["quadro_plan"] = direct(beats, script.get("characters"), ask, log=ctx.get("log"))
    try:
        with open(os.path.join(str(ctx["dir"]), "quadro_plan.json"), "w") as f:
            json.dump(ctx["quadro_plan"], f, indent=1)
    except Exception:
        pass


def _plan(beat, ctx):
    plan = ctx.get("quadro_plan") or []
    i = beat.get("index", 0)
    if 0 <= i < len(plan) and isinstance(plan[i], dict):
        return plan[i]
    return beat_from_text(beat.get("scene", ""), None, beat.get("label"), beat.get("say", ""), i)


def render_still(beat, ctx, out_path):
    W, H = ctx.get("size", (1920, 1080))
    if "quadro_plan" not in ctx:
        prepare(ctx)
    return _still(_plan(beat, ctx), str(out_path), W, H, None, seed=beat.get("index", 0))


def render_thumb(beat, ctx, out_path):
    """Cover base: a picture beat (map, blueprint, body, chart...), no label; the pipeline writes the title."""
    W, H = ctx.get("size", (1280, 720))
    if "quadro_plan" not in ctx:
        prepare(ctx)
    plan = ctx.get("quadro_plan") or []
    b = _plan(beat, ctx)
    if b.get("kind") in ("title", "list", "timeline", "stat"):
        b = next((x for x in plan if isinstance(x, dict) and x.get("kind") in
                  ("map", "blueprint", "space", "object", "compare", "chart", "document", "photo")), b)
    b = dict(b)
    b.pop("label", None)
    return _still(b, str(out_path), W, H, None, seed=beat.get("index", 0))
