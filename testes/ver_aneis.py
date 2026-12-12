# -*- coding: utf-8 -*-
"""Desenha as linhas de órbita achadas e as contas que vão andar nelas (verde = anda; vermelho = fica parada).
Uso: ver_aneis.py <pasta_saida> <saida.jpg>"""
import sys, os, json, math, glob, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np, analisador as A, vetorizador as VZ
p, out = sys.argv[1], sys.argv[2]
an = json.load(open(os.path.join(p, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(p, "entrada.*"))[0])
H, W = img.shape[:2]
G = [e for e in an["elementos"] if e["tipo"] == "esfera" and e.get("r", 0) >= 0.05]
vis = img.copy()
for e in G:
    cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
    rb = float((e.get("v3") or {}).get("raioBorda", 0.97))
    outras = [(g["cx"] * W, g["cy"] * H, g["r"] * W) for g in G if g is not e]
    t0 = time.time()
    aneis = VZ.aneis_da_imagem(img, cx, cy, r, rb, outras)
    contas = [dict(q, **dict(zip(("cx", "cy", "r"), VZ.refinar_bolinha(img, q["cx"], q["cy"], q["r"])))) for q in VZ.satelites_em_volta(img, cx, cy, r, rb, W)]
    orbs = VZ.contas_nos_aneis(cx, cy, r, contas, aneis)
    print(e["id"], "anéis", [(g["ang"], round(g["b"] / g["a"], 2), round(g["a"] / r, 2), g["forca"]) for g in aneis], "contas", len(contas), "andam", len(orbs), "%.1fs" % (time.time() - t0))
    for g in aneis:
        cv2.ellipse(vis, (int(cx), int(cy)), (int(g["a"]), int(g["b"])), g["ang"], 0, 360, (255, 255, 0), 1, cv2.LINE_AA)
    andam = {id(o["sat"]) for o in orbs}
    for q in contas:
        cv2.circle(vis, (int(q["cx"]), int(q["cy"])), int(q["r"]) + 3, (0, 255, 0) if id(q) in andam else (0, 0, 255), 2)
A.escrever_imagem(out, vis, 90)
