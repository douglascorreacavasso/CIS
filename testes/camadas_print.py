# -*- coding: utf-8 -*-
"""Tira print do último site de teste com cada camada da esfera ligada/desligada, para achar de onde vem um defeito.
Uso: camadas_print.py <id_esfera>   (gera lupa_cam_<variante>.jpg)"""
import sys, os, glob, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A
from caminhos_cis import SAIDAS
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PERFIL = os.path.join(os.environ["TEMP"], "edge_perfil_tom")
OUT = os.path.join(RAIZ, "testes", "esferas_svg")
pasta = os.environ.get("PASTA") or sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
eid = sys.argv[1] if len(sys.argv) > 1 else "e13"
el = [e for e in an["elementos"] if e["id"] == eid][0]
html = open(os.path.join(pasta, "index.html"), encoding="utf-8").read()
VARIANTES = {
    "tudo": "",
    "sem_fundo": ".palco{background:#000!important}",
    "sem_malha": ".e4-malha{display:none!important}",
    "sem_simbolo": ".e4-simbolo,.e4-letra-img{display:none!important}",
    "sem_orbitas": ".e4-orbitas{display:none!important}",
    "so_corpo": ".e4-malha,.e4-simbolo,.e4-letra-img,.e4-orbitas{display:none!important}",
}
orig = A.ler_imagem(os.path.join(pasta, "assets", "original.jpg"))
H, W = orig.shape[:2]
cx, cy, r = int(el["cx"] * W), int(el["cy"] * H), int(el["r"] * W * 1.15)
tiles = [orig[max(0, cy - r):cy + r, max(0, cx - r):cx + r]]
for nome, css in VARIANTES.items():
    p = os.path.join(pasta, "_var_%s.html" % nome)
    open(p, "w", encoding="utf-8").write(html.replace("</head>", "<style>%s</style></head>" % css))
    png = os.path.join(OUT, "_var.png")
    if os.path.exists(png):
        os.remove(png)
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + PERFIL, "--window-size=%d,%d" % (W, H),
                    "--virtual-time-budget=6000", "--screenshot=" + png, "http://127.0.0.1:8765/saidas/%s/_var_%s.html?parado=1" % (os.path.basename(pasta), nome)],
                   capture_output=True, timeout=120)
    s = cv2.resize(A.ler_imagem(png), (W, H))
    t = s[max(0, cy - r):cy + r, max(0, cx - r):cx + r].copy()
    cv2.putText(t, nome, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    tiles.append(t)
    os.remove(p)
A.escrever_imagem(os.path.join(OUT, "lupa_cam_%s.jpg" % eid), cv2.resize(np.hstack(tiles), None, fx=1.3, fy=1.3), 90)
print("ok", pasta)
