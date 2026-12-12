# -*- coding: utf-8 -*-
"""Gera a imagem 12 no modo camadas (esfera V3), com uma seta curva de teste, e tira print."""
import sys, os, json, subprocess, base64, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PERFIL = os.path.join(os.environ["TEMP"], "edge_perfil_revisao_imagem_site")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg")
f = r"D:\PROGRAMAS\MY_AI\03_JOGOS_SIMULACOES_E_EXPERIMENTOS_VISUAIS\JOGO ESFERAS NERAEL\ChatGPT Image 24 de set. de 2026, 19_33_01.png"
d = "data:image/png;base64," + base64.b64encode(open(f, "rb").read()).decode()
def post(rota, corpo):
    return json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8765" + rota, data=json.dumps(corpo).encode(),
                                                                    headers={"Content-Type": "application/json"}), timeout=600).read())
r = post("/api/analisar", dict(nome="teste_v3.png", imagem=d, opcoes=dict(modo="misto")))
if r.get("erro"):
    raise SystemExit(r["erro"])
els = r["analise"]["elementos"]
# seta curva de teste e parâmetros v3 presentes?
els.append(dict(id="m1", tipo="seta", caixa=[0.3, 0.6, 0.4, 0.1], curva=[[0.3, 0.65], [0.5, 0.55], [0.7, 0.66]], espessura=4, cor_seta="#ffd84d", manual=True, cor=[255, 216, 77]))
print("v3:", [(e["id"], e.get("v3", {}).get("colorMain"), e.get("v3", {}).get("darkCoreStop"), len(e.get("v3_sats") or [])) for e in els if e["tipo"] == "esfera"])
r2 = post("/api/gerar", dict(id=r["id"], elementos=els, opcoes=dict(modo="misto")))
url = "http://127.0.0.1:8765" + r2["url"].split("?")[0] + "?parado=1"
png = os.path.join(OUT, "v3_print.png")
if os.path.exists(png): os.remove(png)
subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + PERFIL, "--window-size=1672,941",
                "--virtual-time-budget=8000", "--screenshot=" + png, url], capture_output=True, timeout=180)
img = A.ler_imagem(f); site = A.ler_imagem(png)
site = cv2.resize(site, (img.shape[1], img.shape[0]))
h = 700
a = cv2.resize(img, (int(img.shape[1] * h / img.shape[0]), h)); b = cv2.resize(site, (a.shape[1], h))
A.escrever_imagem(os.path.join(OUT, "v3_compara.jpg"), np.vstack([a, b]), 88)
c = lambda im: cv2.resize(im[int(0.22 * im.shape[0]):int(0.62 * im.shape[0]), int(0.12 * im.shape[1]):int(0.88 * im.shape[1])], None, fx=0.8, fy=0.8)
A.escrever_imagem(os.path.join(OUT, "v3_esferas.jpg"), np.vstack([c(img), c(site)]), 90)
print(r2["pasta"])
