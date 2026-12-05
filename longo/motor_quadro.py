"""Motor visual "quadro" (documental, sem bonecos) para o vídeo longo: longo/modo.json pede "motor": "quadro" e
longo/visual.py importa longo/motor_<nome>.py. O motor de verdade está em criador-de-videos/quadro/motor.py."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "criador-de-videos"))
from quadro.motor import NAME, DRAWS_LABELS, prepare, render_still, render_thumb  # noqa: E402,F401
