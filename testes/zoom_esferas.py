# -*- coding: utf-8 -*-
"""Recorta cada esfera grande (original em cima, gerada embaixo) do último teste_v3 e lista o tamanho dos paths do símbolo."""
import cv2, glob, re, json, os, sys
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from caminhos_cis import SAIDAS
p = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
h = open(os.path.join(p, "index.html"), encoding="utf-8").read()
for m in re.finditer(r'id="(e1[0-9])".{0,300000}?class="simbolo"[^>]*><path d="([^"]*)"', h, re.S):
    print(m.group(1), "simbolo path len", len(m.group(2)))
an = json.load(open(os.path.join(p, "analise.json"), encoding="utf-8"))["analise"]
s = cv2.imread(os.path.join(RAIZ, "testes", "esferas_svg", "v3_print.png"))
o = cv2.imread(os.path.join(p, "assets", "original.jpg"))
s = cv2.resize(s, (o.shape[1], o.shape[0]))
tiles = []
for e in an["elementos"]:
    if e["tipo"] == "esfera" and e["r"] >= 0.05:
        cx, cy, r = int(e["cx"] * o.shape[1]), int(e["cy"] * o.shape[0]), int(e["r"] * o.shape[1] * 1.3)
        a = o[max(0, cy - r):cy + r, max(0, cx - r):cx + r]
        b = s[max(0, cy - r):cy + r, max(0, cx - r):cx + r]
        tiles.append(np.vstack([a, b]))
hmin = min(t.shape[0] for t in tiles)
cv2.imwrite(os.path.join(RAIZ, "testes", "esferas_svg", "v3_zoom.jpg"), np.hstack([cv2.resize(t, (int(t.shape[1] * hmin / t.shape[0]), hmin)) for t in tiles]))
print("ok", p)
