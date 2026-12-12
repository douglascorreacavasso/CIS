# -*- coding: utf-8 -*-
"""Gera uma página de teste COM o manual de direções dela (efeitos marcados). Uso: gerar_com_manual.py 12"""
import os, sys, json, base64, urllib.request
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from servidor import exemplos
n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
f = exemplos()[n - 1]
d = "data:image/png;base64," + base64.b64encode(open(f, "rb").read()).decode()
req = urllib.request.Request("http://127.0.0.1:8765/api/analisar", data=json.dumps(dict(nome="pagina_%02d_com_efeitos.png" % n, imagem=d,
                             opcoes=dict(modo="misto", usar_manual=True))).encode(), headers={"Content-Type": "application/json"})
r = json.loads(urllib.request.urlopen(req, timeout=1800).read())
print(json.dumps(dict(pasta=r["pasta"], url="http://127.0.0.1:8765" + r["url"], nota=(r["geracao"].get("avaliacao") or {}).get("nota"),
                      direcoes=r["analise"].get("direcoes_aplicadas")), ensure_ascii=False))
