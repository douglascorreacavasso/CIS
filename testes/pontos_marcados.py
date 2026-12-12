# -*- coding: utf-8 -*-
"""Recorta os pontos que o Douglas marcou (ângulo, distância em raios) na original e no site, lado a lado, ampliados.
Uso: pontos_marcados.py <pasta> <saida.jpg>"""
import sys, os, json, glob, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np, analisador as A, calibrar as C
p = os.path.abspath(sys.argv[1]); out = sys.argv[2]
an = json.load(open(os.path.join(p, "analise.json"), encoding="utf-8"))["analise"]
W, H = int(an["largura"]), int(an["altura"])
orig = cv2.resize(A.ler_imagem(glob.glob(os.path.join(p, "entrada.*"))[0]), (W, H), interpolation=cv2.INTER_AREA)
site = C.fotografar("http://127.0.0.1:8765/saidas/%s/index.html?parado=1" % os.path.basename(p), W, H, os.path.join(os.environ["TEMP"], "_pm.png"), os.path.join(os.environ["TEMP"], "edge_perfil_folha"))
def tom(e):
    c = e["v3"].get("colorMain", "#000000"); r_, g_ = int(c[1:3], 16), int(c[3:5], 16)
    return "vermelha" if r_ > 150 and g_ < 120 else ("amarela" if r_ > 150 else "azul")
esf = {tom(e): e for e in an["elementos"] if e.get("v4")}
PONTOS = [("vermelha", 222, 0.74, "vermelha: alto à esquerda"), ("amarela", 270, 0.75, "amarela: acima da estrela"),
          ("amarela", 163, 0.52, "amarela: esquerda do T"), ("amarela", 39, 0.9, "amarela: beirada direita-baixo"),
          ("azul", 285, 0.62, "azul: acima do cérebro")]
linhas = []
for nome, ang, d, rot in PONTOS:
    e = esf[nome]; R = e["r"] * W * float(e["v3"]["raioBorda"])
    x, y = e["cx"] * W + math.cos(math.radians(ang)) * d * R, e["cy"] * H + math.sin(math.radians(ang)) * d * R
    s = int(0.38 * R)
    a = orig[int(y - s):int(y + s), int(x - s):int(x + s)]; b = site[int(y - s):int(y + s), int(x - s):int(x + s)]
    t = np.hstack([cv2.resize(a, (360, 360), interpolation=cv2.INTER_CUBIC), np.full((360, 6, 3), 255, np.uint8), cv2.resize(b, (360, 360), interpolation=cv2.INTER_CUBIC)])
    bar = np.full((34, t.shape[1], 3), 20, np.uint8)
    cv2.putText(bar, rot + "   (original | site)", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
    linhas += [bar, t]
A.escrever_imagem(out, np.vstack(linhas), 90); print("ok", out)
