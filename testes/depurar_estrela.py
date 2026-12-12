# -*- coding: utf-8 -*-
"""Esfera T (e12) em resolução cheia: por que o símbolo (estrela) some? Lista os componentes grossos/brancos na região."""
import sys, os, json, glob, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A, esfera_v3 as E3
pasta = sorted(glob.glob(r"C:\Users\Douglas\Downloads\NERAEL_CLONE\saidas\*teste_v3"))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
H, W = img.shape[:2]
e = [e for e in an["elementos"] if e["id"] == "e12"][0]
cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
rb = E3.medir(img, cx, cy, r, "", [])[0]["raioBorda"]
R = r * 1.02
x0, y0 = int(max(0, cx - R)), int(max(0, cy - R)); x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
rec = img[y0:y1, x0:x1]; ccx, ccy = cx - x0, cy - y0
hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV); V8, S8 = hsv[:, :, 2], hsv[:, :, 1]
h, w = V8.shape; yy, xx = np.mgrid[0:h, 0:w]; d = np.hypot(xx - ccx, yy - ccy) / r; dentro = d <= rb * 0.97
area_esf = math.pi * (r * rb) ** 2
Wc = (V8.astype(np.float32) * (255.0 - S8.astype(np.float32)) / 255.0); Wc8 = np.clip(Wc, 0, 255).astype(np.uint8)
el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, int(r / 8)) | 1,) * 2)
th = cv2.morphologyEx(Wc8, cv2.MORPH_TOPHAT, el).astype(np.float32)
grossas = ((th > 28) & (Wc > 90) & (V8 > 170) & dentro).astype(np.uint8)
nuc = ((V8 > 225) & (S8 < 85) & dentro).astype(np.uint8)
zona = (np.hypot(xx - ccx, yy - (ccy - 0.3 * r)) <= 0.5 * r)
print("rb %.2f r %.0f area_esf %.0f" % (rb, r, area_esf))
for nome, m in (("grossas", grossas), ("brancas", nuc)):
    n, lab, st, cen = cv2.connectedComponentsWithStats(m & zona.astype(np.uint8), 8)
    for i in range(1, n):
        a = st[i, 4]
        if a < 0.001 * area_esf: continue
        comp = (lab == i)
        cnts, _ = cv2.findContours(comp.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull = cv2.contourArea(cv2.convexHull(max(cnts, key=cv2.contourArea)))
        core = (comp & (Wc8 > 200)).astype(np.uint8)
        cc, _ = cv2.findContours(core, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull_c = cv2.contourArea(cv2.convexHull(max(cc, key=cv2.contourArea))) if cc else 1
        print(nome, "area %.3f" % (a / area_esf), "sol %.2f" % (a / max(1, hull)), "core px", int(core.sum()), "sol_core %.2f" % (core.sum() / max(1, hull_c)),
              "th med %.0f" % np.median(th[comp]), "Wc med %.0f" % np.median(Wc[comp]), "V med %.0f" % np.median(V8[comp]), "S med %.0f" % np.median(S8[comp]))
dbg = np.hstack([rec, cv2.cvtColor(grossas * 255, cv2.COLOR_GRAY2BGR), cv2.cvtColor(Wc8, cv2.COLOR_GRAY2BGR)])
A.escrever_imagem(os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg", "estrela_dbg.jpg"), dbg)
