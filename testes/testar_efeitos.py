# -*- coding: utf-8 -*-
"""Teste da ferramenta ✨ Efeitos na página 12: gera, marca "luz pulsante em ciclo" no título NERAEL e "parada" na esfera
azul, gera de novo pela rota do editor (/api/gerar) e confere: letras achadas, quadros diferentes no tempo (pulsa),
esfera parada, manual gravado e reaplicado. Uso: testar_efeitos.py [pasta_saida_relatorio]"""
import os, sys, json, base64, urllib.request, time, glob
import cv2, numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import analisador as A, calibrar as C, direcoes as DIR
from servidor import exemplos
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\09NOV_imagem_para_site\efeitos"
os.makedirs(OUT, exist_ok=True)
def post(rota, corpo):
    return json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8765" + rota, data=json.dumps(corpo).encode(),
                      headers={"Content-Type": "application/json"}), timeout=1800).read())
f = exemplos()[11]
img = A.ler_imagem(f)
d = "data:image/png;base64," + base64.b64encode(open(f, "rb").read()).decode()
r = post("/api/analisar", dict(nome="pagina_12.png", imagem=d, opcoes=dict(modo="misto", usar_manual=False)))
print("gerado", r["pasta"], (r["geracao"].get("avaliacao") or {}).get("nota"))
els = r["analise"]["elementos"]
azul = [e for e in els if e["tipo"] == "esfera" and e.get("v4") and abs(e["cx"] - 0.5) < 0.05]
els.append(dict(id="m90", tipo="efeito", caixa=[0.26, 0.03, 0.48, 0.16], manual=True, editado=True,
                efeito=dict(alvo="texto", nome="pulsar", modo="ciclo", pulso=1.0, espera=0.6, cor="auto", intensidade=8)))
if azul:
    b = azul[0]["caixa"]
    els.append(dict(id="m91", tipo="efeito", caixa=[b[0] + b[2] * 0.3, b[1] + b[3] * 0.3, b[2] * 0.4, b[3] * 0.4], manual=True, editado=True,
                    efeito=dict(alvo="objeto", nome="parado")))
g = post("/api/gerar", dict(id=r["id"], elementos=els, opcoes=dict(calibrar=False, avaliar=False)))
pasta = g["pasta"]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
html = open(os.path.join(pasta, "index.html"), encoding="utf-8").read()
n_letras = html.count('class="fx-letra"')
print("letras achadas no título:", n_letras, "| grupo:", 'id="m90"' in html, "| esfera parada:", '"parada": 1' in html)
# fotos em tempos diferentes (sem ?parado): o título tem que mudar entre elas
W, H = int(an["largura"]), int(an["altura"])
url = "http://127.0.0.1:8765/saidas/%s/index.html" % os.path.basename(pasta)
fotos = []
import subprocess
for k, espera in enumerate(() if "--sem-fotos" in sys.argv else (6000, 6250, 6500, 6750, 7000)):
    p = os.path.join(OUT, "_t%d.png" % k)
    if os.path.exists(p):
        os.remove(p)
    subprocess.run([C.EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_perfil_fx"),
                    "--window-size=%d,%d" % (W, H), "--virtual-time-budget=%d" % espera, "--screenshot=" + p, url], capture_output=True, timeout=180)
    q = A.ler_imagem(p) if os.path.exists(p) else None
    fotos.append(None if q is None else cv2.resize(q[:, :, :3], (W, H)))
y0, y1, x0, x1 = int(0.03 * H), int(0.19 * H), int(0.26 * W), int(0.74 * W)
brilhos = [float(q[y0:y1, x0:x1].mean()) for q in fotos if q is not None]
print("brilho médio do título nas fotos:", [round(b, 1) for b in brilhos])
orig = cv2.resize(img, (W, H))
tira = [cv2.resize(orig[y0:y1, x0:x1], None, fx=0.8, fy=0.8)] + [cv2.resize(q[y0:y1, x0:x1], None, fx=0.8, fy=0.8) for q in fotos if q is not None]
if len(tira) > 1: A.escrever_imagem(os.path.join(OUT, "titulo_pulsando.jpg"), np.vstack(tira), 90)
# manual: gravado e reaplicado numa análise nova da mesma imagem
els2 = [dict(e) for e in json.load(open(os.path.join(pasta, "analise_original.json"), encoding="utf-8"))["elementos"] if e.get("tipo") != "efeito"]
n = DIR.aplicar(img, els2)
print("manual reaplicado:", n, "direções;", [e["id"] for e in els2 if e.get("do_manual")])
json.dump(dict(pasta=pasta, letras=n_letras, brilhos=brilhos, manual=n), open(os.path.join(OUT, "teste_efeitos.json"), "w", encoding="utf-8"), indent=1)
