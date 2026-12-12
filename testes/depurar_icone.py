# -*- coding: utf-8 -*-
"""Mostra, para a esfera D (e10), as máscaras intermediárias do ícone: grossas, grossas_claras, região, linhas finas."""
import sys, os, json, glob, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A, esfera_v3 as E3
pasta = sorted(glob.glob(r"C:\Users\Douglas\Downloads\NERAEL_CLONE\saidas\*teste_v3"))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
ent = glob.glob(os.path.join(pasta, "entrada.*"))[0]
img = A.ler_imagem(ent)
f = min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
H, W = img.shape[:2]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg")
for e in an["elementos"]:
    if e["tipo"] != "esfera" or e["r"] < 0.05:
        continue
    cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
    rb = E3.medir(img, cx, cy, r, "", [])[0]["raioBorda"]
    R = r * 1.02
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R)); x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]; ccx, ccy = cx - x0, cy - y0
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV); V8, S8 = hsv[:, :, 2], hsv[:, :, 1]
    h, w = V8.shape; yy, xx = np.mgrid[0:h, 0:w]; d = np.hypot(xx - ccx, yy - ccy) / r; dentro = d <= rb * 0.97
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, int(r / 9)) | 1,) * 2)
    th = cv2.morphologyEx(V8, cv2.MORPH_TOPHAT, el).astype(np.float32)
    grossas = ((th > 40) & (V8 > 185) & dentro).astype(np.uint8)
    claras = (grossas & (V8 > 215)).astype(np.uint8)
    # estatísticas do ícone esperado (zona alta central)
    zona = (np.hypot(xx - ccx, yy - (ccy - 0.3 * r)) <= 0.45 * r)
    print(e["id"], "rb %.2f" % rb, "grossas na zona", int((grossas & zona).sum()), "claras na zona", int((claras & zona).sum()),
          "V p90 zona", int(np.percentile(V8[zona], 90)), "S med zona claras", int(np.median(S8[(claras & zona) > 0])) if (claras & zona).sum() else -1,
          "tophat p95 zona", int(np.percentile(th[zona], 95)))
    dbg = np.hstack([rec, cv2.cvtColor(grossas * 255, cv2.COLOR_GRAY2BGR), cv2.cvtColor(claras * 255, cv2.COLOR_GRAY2BGR)])
    A.escrever_imagem(os.path.join(out, "icone_%s.jpg" % e["id"]), dbg)
