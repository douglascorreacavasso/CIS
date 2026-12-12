# -*- coding: utf-8 -*-
"""Teste nas 6 páginas do Douglas (12, 14, 15, 17, 20, 23): analisa + gera (modo camadas) + calibração + avaliação.
Junta as notas e os mapas de erro numa folha só. Uso: avaliar_6.py [saida.jpg]"""
import os, sys, json, base64, urllib.request, time
import cv2, numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import analisador as A
from servidor import exemplos
SAIDA = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\09NOV_imagem_para_site\revisao_v2\notas_6_paginas.jpg"
ESCOLHIDAS = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [12, 14, 15, 17, 20, 23]
lst = exemplos()
def post(rota, corpo):
    return json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8765" + rota, data=json.dumps(corpo).encode(),
                      headers={"Content-Type": "application/json"}), timeout=1800).read())
linhas, tab = [], []
for n in ESCOLHIDAS:
    f = lst[n - 1]
    t0 = time.time()
    d = "data:image/png;base64," + base64.b64encode(open(f, "rb").read()).decode()
    r = post("/api/analisar", dict(nome="pagina_%02d.png" % n, imagem=d, opcoes=dict(modo=(sys.argv[3] if len(sys.argv) > 3 else "misto"), usar_manual=False)))
    if r.get("erro"):
        print(n, "ERRO", r["erro"]); continue
    av = (r.get("geracao") or {}).get("avaliacao") or {}
    cal = (r.get("geracao") or {}).get("calibracao") or []
    tab.append(dict(pagina=n, nota=av.get("nota"), visual=av.get("visual"), cor=av.get("cor_delta_e"), texto=av.get("texto"),
                    blocos=av.get("blocos_texto"), posicao=av.get("posicao"), esferas_calibradas=len({c["esfera"] for c in cal}),
                    pasta=r["pasta"], segundos=round(time.time() - t0)))
    print(json.dumps(tab[-1], ensure_ascii=False), flush=True)
    mp = os.path.join(r["pasta"], "avaliacao_mapa.jpg")
    if os.path.exists(mp):
        im = A.ler_imagem(mp)
        im = cv2.resize(im, (1800, int(im.shape[0] * 1800 / im.shape[1])))
        bar = np.full((46, 1800, 3), 20, np.uint8)
        cv2.putText(bar, "Pagina %d   nota %s   (original | site | onde difere)" % (n, av.get("nota")), (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
        linhas += [bar, im]
if linhas:
    A.escrever_imagem(SAIDA, np.vstack(linhas), 85)
json.dump(tab, open(os.path.splitext(SAIDA)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", SAIDA)
