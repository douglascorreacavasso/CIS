# -*- coding: utf-8 -*-
"""Lista os candidatos a região do ícone (aglomerados) da esfera e10 e por que foram aceitos/recusados."""
import sys, os, json, glob, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A, esfera_v3 as E3
pasta = sorted(glob.glob(r"C:\Users\Douglas\Downloads\NERAEL_CLONE\saidas\*teste_v3"))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
f = 1.0 if os.environ.get("SEM_RESIZE") else min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
H, W = img.shape[:2]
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
    area_esf = math.pi * (r * rb) ** 2
    nuc = ((V8 > 225) & (S8 < 85) & dentro).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(nuc, 8)
    letra = np.zeros_like(nuc); simb_branco = np.zeros_like(nuc)
    for i in range(1, n):
        a = st[i, 4]
        if a < 0.0015 * area_esf: continue
        if cen[i][1] > ccy - 0.05 * r and a >= 0.006 * area_esf: letra[lab == i] = 1
        else: simb_branco[lab == i] = 1
    Wc = (V8.astype(np.float32) * (255.0 - S8.astype(np.float32)) / 255.0); Wc8 = np.clip(Wc, 0, 255).astype(np.uint8)
    el2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(r / 22)) | 1,) * 2)
    th2 = cv2.morphologyEx(Wc8, cv2.MORPH_TOPHAT, el2).astype(np.float32)
    finas = ((th2 > 10) & (Wc > 60) & (V8 > 120) & dentro & (letra == 0)).astype(np.uint8)
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, int(r / 8)) | 1,) * 2)
    th = cv2.morphologyEx(Wc8, cv2.MORPH_TOPHAT, el).astype(np.float32)
    grossas = ((th > 28) & (Wc > 90) & (V8 > 170) & dentro & (letra == 0)).astype(np.uint8)
    k = max(3, int(r / 14)) | 1
    miolo_zona = (d <= 0.78 * rb).astype(np.uint8)
    miolo_zona = (d <= 0.9 * rb).astype(np.uint8)
    ag = cv2.dilate((grossas | finas | simb_branco) & miolo_zona, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab, st, cen = cv2.connectedComponentsWithStats(ag, 8)
    print(e["id"], "rb %.2f" % rb, "area_esf", int(area_esf), "grossas", int(grossas.sum()), "finas", int(finas.sum()), "branco", int(simb_branco.sum()),
          "zona", int(((grossas | finas | simb_branco) & miolo_zona).sum()), "ag", int(ag.sum()), "comps", n - 1)
    for i in range(1, n):
        if st[i, 4] >= 0.002 * area_esf:
            print("     comp area %.3f" % (st[i, 4] / area_esf), "dist %.2f" % (math.hypot(cen[i][0] - ccx, cen[i][1] - (ccy - 0.3 * r)) / r))
    for i in range(1, n):
        a = st[i, 4]
        if a < 0.005 * area_esf: continue
        dist = math.hypot(cen[i][0] - ccx, cen[i][1] - (ccy - 0.3 * r))
        print("   cand area %.3f" % (a / area_esf), "dist %.2f r" % (dist / r), "w %.2f h %.2f (r)" % (st[i, 2] / r, st[i, 3] / r),
              "ok" if (0.015 * area_esf <= a <= 0.65 * area_esf and dist <= 0.55 * r and max(st[i, 2], st[i, 3]) <= 1.25 * r) else "recusado")
