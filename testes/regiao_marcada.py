# -*- coding: utf-8 -*-
"""Amplia regiões da esfera (ângulo em graus, 0 = direita, 90 = baixo) na original e na gerada, e mede o perfil radial
de brilho/saturação ao longo de cada raio. Uso: regiao_marcada.py e10 225 0"""
import sys, os, glob, json, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A
from caminhos_cis import SAIDAS
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "testes", "esferas_svg")
pasta = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
H, W = img.shape[:2]
png = os.path.join(OUT, "_reg.png")
if os.path.exists(png):
    os.remove(png)
subprocess.run([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_perfil_tom"), "--window-size=%d,%d" % (W, H), "--virtual-time-budget=6000",
                "--screenshot=" + png, "http://127.0.0.1:8765/saidas/%s/index.html?parado=1" % os.path.basename(pasta)], capture_output=True, timeout=120)
site = cv2.resize(A.ler_imagem(png), (W, H))
eid = sys.argv[1]
e = [x for x in an["elementos"] if x["id"] == eid][0]
cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
rb = float(e.get("v3", {}).get("raioBorda", 0.85))
R = r * rb
tiles = []
for ang in [float(a) for a in sys.argv[2:]]:
    t = math.radians(ang)
    px, py = cx + 0.8 * R * math.cos(t), cy + 0.8 * R * math.sin(t)
    s = int(0.42 * R)
    a = img[int(py - s):int(py + s), int(px - s):int(px + s)]
    b = site[int(py - s):int(py + s), int(px - s):int(px + s)]
    tiles.append(np.hstack([cv2.resize(a, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), np.full((a.shape[0] * 4, 8, 3), 255, np.uint8),
                            cv2.resize(b, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)]))
    print("angulo %.0f — perfil radial (fração do raio: V orig/site, S orig/site, cor orig | site)" % ang)
    for f in np.linspace(0.55, 1.2, 14):
        x, y = int(cx + f * R * math.cos(t)), int(cy + f * R * math.sin(t))
        po = img[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0); ps = site[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0)
        ho = cv2.cvtColor(np.uint8([[po]]), cv2.COLOR_BGR2HSV)[0, 0]; hs = cv2.cvtColor(np.uint8([[ps]]), cv2.COLOR_BGR2HSV)[0, 0]
        print("  %.2f  V %3d/%3d  S %3d/%3d   %s | %s" % (f, ho[2], hs[2], ho[1], hs[1], [int(c) for c in po[::-1]], [int(c) for c in ps[::-1]]))
hmax = max(t.shape[1] for t in tiles)
A.escrever_imagem(os.path.join(OUT, "regiao_%s.jpg" % eid), np.vstack([cv2.copyMakeBorder(t, 0, 8, 0, hmax - t.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in tiles]), 92)
print("ok")
