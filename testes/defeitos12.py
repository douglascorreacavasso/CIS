# -*- coding: utf-8 -*-
"""Recortes dos defeitos da página 12 (planeta, entre esferas, ícones das caixas, texto Explore): original | site."""
import sys, json, os, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analisador as A, cv2, numpy as np, calibrar as C
from caminhos_cis import SAIDAS
p = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(SAIDAS, "*pagina_12")))[-1]
an = json.load(open(p + r"\analise.json", encoding="utf-8"))["analise"]; W, H = an["largura"], an["altura"]
o = cv2.resize(A.ler_imagem(glob.glob(p + r"\entrada.*")[0]), (W, H))
s = C.fotografar("http://127.0.0.1:8765/saidas/%s/index.html?parado=1" % os.path.basename(p), W, H, os.path.join(os.environ["TEMP"], "_z.png"), os.path.join(os.environ["TEMP"], "edge_perfil_tom"))
t = []
for (x, y, w, h) in [(0.06, 0.0, 0.18, 0.36), (0.33, 0.28, 0.14, 0.16), (0.17, 0.78, 0.12, 0.14), (0.58, 0.8, 0.12, 0.14), (0.25, 0.58, 0.16, 0.14)]:
    xa, ya, xb, yb = int(x * W), int(y * H), int((x + w) * W), int((y + h) * H)
    hh = int(260 * (yb - ya) / (xb - xa))
    t.append(np.hstack([cv2.resize(o[ya:yb, xa:xb], (260, hh)), cv2.resize(s[ya:yb, xa:xb], (260, hh))]))
A.escrever_imagem(os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg", "_defeitos.jpg"), np.vstack([cv2.copyMakeBorder(i, 4, 4, 0, 0, cv2.BORDER_CONSTANT) for i in t]), 90)
print(p)
