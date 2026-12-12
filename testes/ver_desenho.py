# -*- coding: utf-8 -*-
"""Mostra a máscara do DESENHO central de cada esfera V4 (o que vai para a camada de cima), lado a lado com a original.
Uso: ver_desenho.py <pasta_saida> <saida.jpg>"""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np, analisador as A, vetorizador as VZ
p, out = sys.argv[1], sys.argv[2]
an = json.load(open(os.path.join(p, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(p, "entrada.*"))[0])
H, W = img.shape[:2]
linhas = []
for e in an["elementos"]:
    if e["tipo"] != "esfera" or not e.get("v4"):
        continue
    cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
    rb = float((e.get("v3") or {}).get("raioBorda", 0.97))
    m = (VZ.alfa_desenho_central(img, cx, cy, r, rb) * 255).astype(np.uint8)
    x0, y0, x1, y1 = int(cx - r), int(cy - r), int(cx + r), int(cy + r)
    a = img[max(0, y0):y1, max(0, x0):x1]
    al = m[max(0, y0):y1, max(0, x0):x1].astype(np.float32)[:, :, None] / 255.0
    b = (a.astype(np.float32) * al + np.array([60, 20, 20], np.float32) * (1 - al)).astype(np.uint8)
    t = np.hstack([cv2.resize(a, (220, 220)), cv2.resize(b, (220, 220))])
    cv2.putText(t, e["id"], (5, 18), 0, 0.5, (255, 255, 255), 1)
    linhas.append(t)
grade = [np.hstack(linhas[i:i + 4] + [np.zeros_like(linhas[0])] * (4 - len(linhas[i:i + 4]))) for i in range(0, len(linhas), 4)]
A.escrever_imagem(out, np.vstack(grade), 88)
print(len(linhas), "esferas")
