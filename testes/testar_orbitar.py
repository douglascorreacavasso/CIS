# -*- coding: utf-8 -*-
"""Teste da direção ✨ "orbitar" na página 12 (esfera vermelha): área com as contas dos lados + caminho em cima do anel.
Gera em saidas\\_teste_orbitar_12, fotografa em 4 tempos e monta a folha de recortes (camadas de trás/frente)."""
import os, sys, json, math, shutil, subprocess, glob
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import cv2, numpy as np, analisador as A, gerador as G, calibrar as C
from caminhos_cis import SAIDAS
src = sorted(p for p in glob.glob(os.path.join(SAIDAS, "*_pagina_12")) if "_teste" not in p)[-1]
an = json.load(open(os.path.join(src, "analise.json"), encoding="utf-8"))
img = A.ler_imagem(os.path.join(src, "entrada.png"))
H, W = img.shape[:2]
els = an["analise"]["elementos"]
red = [e for e in els if e["tipo"] == "esfera" and e.get("r", 0) >= 0.05 and e["cx"] < 0.4][0]
cx, cy, r = red["cx"], red["cy"], red["r"]
asp = W / H
# anel deitado (-8°, achatado 0,3, 1,25 raios) como caminho desenhado
pts = []
for k in range(10):
    t = 2 * math.pi * k / 10
    a_, b_, an_ = 1.25 * r, 1.25 * r * 0.3, math.radians(-8)
    x = a_ * math.cos(t) * math.cos(an_) - b_ * math.sin(t) * math.sin(an_)
    y = a_ * math.cos(t) * math.sin(an_) + b_ * math.sin(t) * math.cos(an_)
    pts.append([cx + x, cy + y * asp])
els = [e for e in els if e.get("tipo") != "efeito"]
els.append(dict(id="m95", tipo="efeito", caixa=[cx - 1.5 * r, cy - 0.5 * r * asp, 3 * r, 1.0 * r * asp], manual=True, editado=True,
                percursos=[pts], efeito=dict(alvo="objeto", nome="orbitar", sentido="horario", velocidade=4)))
an["analise"]["elementos"] = els
d = os.path.join(SAIDAS, "_teste_orbitar_12")
shutil.rmtree(d, ignore_errors=True); os.makedirs(d); shutil.copy(os.path.join(src, "entrada.png"), d)
G.gerar_site(img, an["analise"], d, an["opcoes"])
ef = [e for e in an["analise"]["elementos"] if e["id"] == "m95"][0]
print("contas orbitando:", ef.get("_orbitando"), ef.get("_aviso"))
url = "http://127.0.0.1:8765/saidas/_teste_orbitar_12/index.html"
OUT = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\09NOV_imagem_para_site\orbitar"
os.makedirs(OUT, exist_ok=True)
tiras = []
X0, Y0, X1, Y1 = int((cx - 1.6 * r) * W), int((cy - 0.9 * r * asp) * H), int((cx + 1.6 * r) * W), int((cy + 0.9 * r * asp) * H)
tiras.append(cv2.resize(img[Y0:Y1, X0:X1], None, fx=1.4, fy=1.4))
for tt in (8000, 8600, 9200, 9800):
    p = os.path.join(OUT, "_t%d.png" % tt)
    if os.path.exists(p): os.remove(p)
    subprocess.run([C.EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_perfil_orb"),
                    "--window-size=%d,%d" % (W, H), "--virtual-time-budget=%d" % tt, "--screenshot=" + p, url], capture_output=True, timeout=150) if True else None
    q = A.ler_imagem(p)
    if q is not None:
        q = cv2.resize(q[:, :, :3], (W, H))
        tiras.append(cv2.resize(q[Y0:Y1, X0:X1], None, fx=1.4, fy=1.4))
A.escrever_imagem(os.path.join(OUT, "orbitar_folha.jpg"), np.vstack(tiras), 90)
print("ok", os.path.join(OUT, "orbitar_folha.jpg"))
