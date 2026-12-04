"""Ponte: neste canal o pacote `traco` desenha com o motor documental `quadro` (gráficos, plantas, mapas, espaço,
dossiês), sem bonecos. Os pipelines de Shorts e de vídeo longo continuam chamando `traco` sem mudança.
Gerado pela fábrica (novos-canais/fabrica/novo_canal.py); o motor de verdade está em criador-de-videos/quadro."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from quadro import render, render_beat, render_still, VERSION, KINDS  # noqa: E402,F401
