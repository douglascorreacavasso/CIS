# -*- coding: utf-8 -*-
"""Mede o aro (perfil_aro) das esferas grandes da última rodada. Uso: medir_aro.py e12 [e10 ...]"""
import sys, os, glob, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analisador as A, vetorizador as VZ
from caminhos_cis import SAIDAS
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pasta = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
H, W = img.shape[:2]
for eid in sys.argv[1:]:
    e = [x for x in an["elementos"] if x["id"] == eid][0]
    cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
    rb = float(e.get("v3", {}).get("raioBorda", 0.85))
    st = VZ.perfil_fundo(img, cx, cy, r, rb)
    p = VZ.perfil_aro(img, cx, cy, r, rb, n=12, stops=st)
    print(eid, "rb", rb, "R", round(r * rb))
    for k, q in enumerate(p):
        print("  %3d°" % (k * 30), q)
