# quadro: documentary stills drawn by code

One still per beat, drawn by code (skia) on CPU. No image service, no GPU, no daily limit (~0.1 s per still).
Kinds: title, stat, chart, timeline, compare, list, object (icons), map (Natural Earth 1:50m, public domain, bundled),
blueprint (line drawings of structures with forces and cracks), space (bodies to scale, orbits), document
(typewritten memo with stamp), photo (NASA Image Library, only if QUADRO_PHOTOS_NET=1; falls back to space).
Styles (one per channel, file estilo_canal.txt or env QUADRO_STYLE): grafico (Brandfall), blueprint (Breakpoint
Files), espaco (Hypothetical Hours), dossie (Cold Front Files), atlas (Odd Atlas).

    from quadro import render_still
    render_still({"kind": "map", "highlight": ["Cuba"], "pins": ["Havana"]}, "x.jpg", 1920, 1080)   # same call as traco
    from quadro.auto import direct          # beats [{"say", "scene"}] -> drawable beats (Gemini, else keyword rules)

Every field is optional and unknown values fall back to safe defaults; a failing kind draws a title card.
Field shapes: see SCHEMAS in auto.py. Layout: vertical stills keep 60-80% of the height free for captions,
horizontal stills keep the bottom 20% free. `label` draws a chip at the top left.

    python -m quadro selftest | demo <dir> | render beats.json <dir>
