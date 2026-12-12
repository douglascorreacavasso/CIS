# -*- coding: utf-8 -*-
"""Acha os pontos de luz (brilhos pequenos e fortes) de uma esfera na ORIGINAL e marca na original e na gerada lado a lado.
Uso: pontos_luz.py e12"""
import sys, os, glob, json, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A, vetorizador as VZ
from caminhos_cis import SAIDAS
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "testes", "esferas_svg")
pasta = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
H, W = img.shape[:2]
png = os.path.join(OUT, "_pl.png")
if os.path.exists(png):
    os.remove(png)
subprocess.run([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_perfil_tom"), "--window-size=%d,%d" % (W, H), "--virtual-time-budget=6000",
                "--screenshot=" + png, "http://127.0.0.1:8765/saidas/%s/index.html?parado=1" % os.path.basename(pasta)], capture_output=True, timeout=120)
site = cv2.resize(A.ler_imagem(png), (W, H))
e = [x for x in an["elementos"] if x["id"] == sys.argv[1]][0]
cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
rb = float(e.get("v3", {}).get("raioBorda", 0.85))
pts = VZ.pontos_de_luz(img, cx, cy, r, rb)
print(len(pts), "pontos")
for p in pts[:40]:
    print("  d=%.2f ang=%4.0f tam=%.1f int=%3d cor=%s" % (p["d"], p["ang"], p["tam"], p["int"], p["cor"]))
s = int(1.25 * r * rb)
a = img[int(cy - s):int(cy + s), int(cx - s):int(cx + s)].copy()
b = site[int(cy - s):int(cy + s), int(cx - s):int(cx + s)].copy()
for p in pts:
    x, y = int(p["x"] - (cx - s)), int(p["y"] - (cy - s))
    for im in (a, b):
        cv2.circle(im, (x, y), max(5, int(p["tam"] * 2.5)), (0, 0, 255), 1, cv2.LINE_AA)
f = 2.2
A.escrever_imagem(os.path.join(OUT, "pontos_%s.jpg" % sys.argv[1]),
                  cv2.resize(np.hstack([a, np.full((a.shape[0], 6, 3), 255, np.uint8), b]), None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC), 92)
print("ok")
