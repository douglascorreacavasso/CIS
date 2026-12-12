# -*- coding: utf-8 -*-
"""Intermediários reais de camadas_esfera para a esfera T (e12), na resolução do gerador."""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A, esfera_v3 as E3, vetorizador as VZ
pasta = sorted(glob.glob(r"C:\Users\Douglas\Downloads\NERAEL_CLONE\saidas\*teste_v3"))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
H, W = img.shape[:2]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg")
for eid in sys.argv[1:] or ["e12"]:
    e = [e for e in an["elementos"] if e["id"] == eid][0]
    cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
    rb = float(os.environ.get("RB") or E3.medir(img, cx, cy, r, "", [])[0]["raioBorda"])
    dbg = {}
    cam = VZ.camadas_esfera(img, cx, cy, r, rb, debug=dbg)
    reg = dbg["regiao"] > 0
    print(eid, "rb %.2f" % rb, "regiao px", int(reg.sum()), "grossas&reg", int((dbg["grossas"] > 0)[reg].sum()), "finas&reg", int((dbg["finas"] > 0)[reg].sum()),
          "branco&reg", int((dbg["simb_branco"] > 0)[reg].sum()), "grossos_forma", int(dbg["grossos_forma"].sum()), "branco_ok", int(dbg["branco_ok"].sum()),
          "simbolo", int(dbg["simbolo"].sum()), "letra", int(dbg["letra"].sum()))
    rec = dbg["rec"]
    tiles = [rec]
    for k in ("regiao", "grossas", "grossos_forma", "branco_ok", "simbolo"):
        tiles.append(cv2.cvtColor((dbg[k] > 0).astype(np.uint8) * 255, cv2.COLOR_GRAY2BGR))
    A.escrever_imagem(os.path.join(out, "dbg_%s.jpg" % eid), np.hstack(tiles))
