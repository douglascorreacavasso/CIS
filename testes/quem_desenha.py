# -*- coding: utf-8 -*-
"""Descobre QUAL camada desenha algo numa região: esconde cada tipo de camada e recorta a região. Uso: quem_desenha.py <pasta> x y w h"""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analisador as A, cv2, numpy as np, calibrar as C
p = os.path.abspath(sys.argv[1]); x, y, w, h = [float(v) for v in sys.argv[2:6]]
an = json.load(open(p + r"\analise.json", encoding="utf-8"))["analise"]; W, H = an["largura"], an["altura"]
html = open(p + r"\index.html", encoding="utf-8").read()
V = {"tudo": "", "sem_orbitas": ".e4-orbitas{display:none!important}", "sem_particulas": ".el.particula{display:none!important}",
     "sem_esferas": ".el.esfera{display:none!important}", "sem_setas": ".el.seta,.el.trajetoria{display:none!important}",
     "sem_svg": "svg{display:none!important}"}
tiles = []
for nome, css in V.items():
    f = os.path.join(p, "_q_%s.html" % nome)
    open(f, "w", encoding="utf-8").write(html.replace("</head>", "<style>%s</style></head>" % css))
    s = C.fotografar("http://127.0.0.1:8765/saidas/%s/_q_%s.html?parado=1" % (os.path.basename(p), nome), W, H, os.path.join(os.environ["TEMP"], "_q.png"), os.path.join(os.environ["TEMP"], "edge_perfil_tom"))
    os.remove(f)
    t = cv2.resize(s[int(y * H):int((y + h) * H), int(x * W):int((x + w) * W)], (300, int(300 * h * H / (w * W))))
    cv2.putText(t, nome, (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA); tiles.append(t)
A.escrever_imagem(os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg", "_quem.jpg"), np.hstack(tiles), 90)
