# -*- coding: utf-8 -*-
"""Folha da versão nova de uma página: original × site (página inteira), zoom nas esferas e mapa do erro com os
lugares que o modelo aprendido acha que o Douglas marcaria (verde). Uso: folha_versao.py <pasta> <saida.jpg>"""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np, analisador as A, avaliar as AV
p = os.path.abspath(sys.argv[1]); out = sys.argv[2]
import calibrar as C
an = json.load(open(os.path.join(p, "analise.json"), encoding="utf-8"))["analise"]
orig = A.ler_imagem(glob.glob(os.path.join(p, "entrada.*"))[0])
orig = cv2.resize(orig, (int(an["largura"]), int(an["altura"])), interpolation=cv2.INTER_AREA)
site = C.fotografar("http://127.0.0.1:8765/saidas/%s/index.html?parado=1" % os.path.basename(p), orig.shape[1], orig.shape[0],
                    os.path.join(os.environ["TEMP"], "_folha.png"), os.path.join(os.environ["TEMP"], "edge_perfil_folha"))
H, W = orig.shape[:2]
def rot(im, t):
    im = im.copy(); cv2.rectangle(im, (0, 0), (im.shape[1], 38), (20, 20, 20), -1)
    cv2.putText(im, t, (10, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA); return im
lin1 = np.hstack([rot(orig, "ORIGINAL"), np.full((H, 8, 3), 255, np.uint8), rot(site, "SITE GERADO (versao nova)")])
esf = [e for e in an["elementos"] if e.get("v4")]
if esf:
    x0 = int(max(0, min((e["cx"] - e["r"] * 1.25) for e in esf) * W)); x1 = int(min(W, max((e["cx"] + e["r"] * 1.25) for e in esf) * W))
    y0 = int(max(0, min(e["cy"] * H - e["r"] * W * 1.25 for e in esf))); y1 = int(min(H, max(e["cy"] * H + e["r"] * W * 1.25 for e in esf)))
    a, b = orig[y0:y1, x0:x1], site[y0:y1, x0:x1]
    f = lin1.shape[1] / float(2 * a.shape[1] + 8)
    z = np.hstack([a, np.full((a.shape[0], 8, 3), 255, np.uint8), b])
    z = cv2.resize(z, (lin1.shape[1], int(z.shape[0] * f)), interpolation=cv2.INTER_CUBIC)
    lin2 = rot(z, "ZOOM NAS ESFERAS: original | site")
else:
    lin2 = None
mp = A.ler_imagem(os.path.join(p, "avaliacao_mapa.jpg"))
mp = cv2.resize(mp, (lin1.shape[1], int(mp.shape[0] * lin1.shape[1] / mp.shape[1])))
lin3 = rot(mp, "original | site | onde difere (verde = onde o modelo aprendido acha que voce marcaria)")
av = json.load(open(os.path.join(p, "avaliacao.json"), encoding="utf-8"))
partes = [lin1] + ([lin2] if lin2 is not None else []) + [lin3]
folha = np.vstack(partes)
cv2.putText(folha, "nota %.1f" % av["nota"], (folha.shape[1] - 190, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (120, 255, 120), 2, cv2.LINE_AA)
A.escrever_imagem(out, cv2.resize(folha, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA), 88)
print("ok", out)
