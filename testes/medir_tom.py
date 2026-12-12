# -*- coding: utf-8 -*-
"""Compara, anel por anel, a cor da esfera original e da esfera gerada (print do site parado)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A
pasta = sys.argv[1]
png = sys.argv[2]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
orig = A.ler_imagem(os.path.join(pasta, "assets", "original.jpg"))
site = cv2.resize(A.ler_imagem(png), (orig.shape[1], orig.shape[0]))
H, W = orig.shape[:2]
for e in an["elementos"]:
    if e["tipo"] != "esfera" or e["r"] < 0.05:
        continue
    cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - cx, yy - cy) / r
    print("\n", e["id"], e.get("v3", {}).get("colorMain"), "depth", e.get("v3", {}).get("depth"))
    print(" anel   orig RGB        site RGB       dV  dS  dH")
    for k in range(0, 13):
        m = (d >= k / 10) & (d < (k + 1) / 10)
        if m.sum() < 10:
            continue
        o = np.median(orig[m], axis=0)[::-1]; s = np.median(site[m], axis=0)[::-1]
        ho = cv2.cvtColor(np.uint8([[o[::-1]]]), cv2.COLOR_BGR2HSV)[0, 0]; hs = cv2.cvtColor(np.uint8([[s[::-1]]]), cv2.COLOR_BGR2HSV)[0, 0]
        print(" %.1f  %3d %3d %3d   %3d %3d %3d   %+4d %+4d %+4d" % (k / 10, *o, *s, int(hs[2]) - int(ho[2]), int(hs[1]) - int(ho[1]), int(hs[0]) - int(ho[0])))
