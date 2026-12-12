# -*- coding: utf-8 -*-
"""Lupa: recorta a esfera da ORIGINAL em alta resolução e amplia 3x (para eu olhar antes de mexer)."""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A
pasta = sorted(glob.glob(r"C:\Users\Douglas\Downloads\NERAEL_CLONE\saidas\*teste_v3"))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
H, W = img.shape[:2]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg")
site = cv2.imread(os.path.join(out, "v3_print.png"))
site = cv2.resize(site, (W, H))
for e in an["elementos"]:
    if e["tipo"] != "esfera" or e["r"] < 0.05:
        continue
    cx, cy, r = int(e["cx"] * W), int(e["cy"] * H), int(e["r"] * W * 1.15)
    a = img[max(0, cy - r):cy + r, max(0, cx - r):cx + r]
    b = site[max(0, cy - r):cy + r, max(0, cx - r):cx + r]
    A.escrever_imagem(os.path.join(out, "lupa_%s.jpg" % e["id"]), cv2.resize(np.hstack([a, b]), None, fx=2.2, fy=2.2, interpolation=cv2.INTER_CUBIC), 92)
    # só um quadrante da original (canto superior direito da esfera) em 4x, para ver linha e aura
    q = img[cy - r:cy - r // 4, cx:cx + r]
    A.escrever_imagem(os.path.join(out, "lupa_q_%s.jpg" % e["id"]), cv2.resize(q, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), 92)
print("ok")
