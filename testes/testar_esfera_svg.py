# -*- coding: utf-8 -*-
"""Monta uma página com cada esfera: original | SVG multicamadas, tira print e mede a semelhança."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, cv2
import analisador as A, vetorizador as VZ

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PERFIL = os.path.join(os.environ["TEMP"], "edge_perfil_revisao_imagem_site")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg")
os.makedirs(OUT, exist_ok=True)


def semelhanca(a, b):
    a = cv2.resize(a, (160, 160), interpolation=cv2.INTER_AREA).astype(np.float32)
    b = cv2.resize(b, (160, 160), interpolation=cv2.INTER_AREA).astype(np.float32)
    dif = np.abs(a - b).mean()
    ga, gb = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.cvtColor(b.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    ga, gb = cv2.GaussianBlur(ga, (0, 0), 1.5), cv2.GaussianBlur(gb, (0, 0), 1.5)
    corr = float(np.corrcoef(ga.ravel(), gb.ravel())[0, 1])
    return round(100 - dif / 2.55, 1), round(corr * 100, 1)


if __name__ == "__main__":
    f = sys.argv[1]
    img = A.ler_imagem(f)
    esferas = [tuple(map(float, s.split(","))) for s in sys.argv[2:]]
    linhas = []
    for i, (cx, cy, r) in enumerate(esferas):
        cx, cy, r, ac = VZ.refinar_circulo(img, cx, cy, r)
        print("refinado", round(cx), round(cy), round(r), round(ac, 2))
        svg, cx_, info = VZ.svg_esfera_camadas(img, cx, cy, r)
        print("  pontos", info["pontos"], "tamanho KB", len(svg) // 1024)
        x0, y0, w, h = cx_
        A.escrever_imagem(os.path.join(OUT, "orig_%d.png" % i), img[y0:y0 + h, x0:x0 + w])
        linhas.append('<div class="par"><img src="orig_%d.png" style="width:%dpx;height:%dpx"><div style="width:%dpx;height:%dpx;background:url(orig_%d.png)">%s</div></div>' % (
            i, w, h, w, h, i, ""))
        linhas[-1] = linhas[-1].replace('background:url(orig_%d.png)' % i, "background:#000") .replace("></div></div>", ">%s</div></div>" % svg)
    html = "<!doctype html><meta charset=utf-8><style>body{margin:0;background:#000}.par{display:flex;gap:0}.par>*{flex:none}svg{width:100%;height:100%;display:block}</style>" + "".join(linhas)
    p = os.path.join(OUT, "teste.html")
    open(p, "w", encoding="utf-8").write(html)
    print(p)
