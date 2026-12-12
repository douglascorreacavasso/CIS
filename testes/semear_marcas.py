# -*- coding: utf-8 -*-
"""Semeia o aprendizado com as marcações que o Douglas JÁ fez (fotos com círculos verdes/vermelhos, 09–10/11) na página 12.
Posições descritas por ele: vermelha alto-esquerda junto da beirada; amarela topo acima da estrela, esquerda do T e
direita-baixo junto da beirada; azul topo acima do cérebro junto da beirada; vermelha: 3 tons (esquerda laranja, baixo)."""
import sys, os, json, math, glob, urllib.request
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
from caminhos_cis import SAIDAS
pasta = [p for p in sorted(glob.glob(os.path.join(SAIDAS, "*pagina_12"))) if "__" not in p][-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
W, H = an["largura"], an["altura"]
esf = {e["id"]: e for e in an["elementos"] if e.get("v4")}
def marca(eid, ang, d, tam, nota):
    e = esf[eid]; r = e["r"] * float(e["v3"]["raioBorda"])
    cx, cy = e["cx"] + math.cos(math.radians(ang)) * d * r, e["cy"] * H / W + math.sin(math.radians(ang)) * d * r
    return dict(caixa=[cx - tam * r, (cy - tam * r) * W / H, 2 * tam * r, 2 * tam * r * W / H], nota=nota)
cor = {round(e["v3"].get("colorMain", "#000")[1:3], 0) if False else eid: e for eid, e in esf.items()}
# qual é qual: pela cor principal
def tom(e):
    c = e["v3"].get("colorMain", "#000000"); r_, g_, b_ = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    return "vermelha" if r_ > 150 and g_ < 120 else ("amarela" if r_ > 150 and g_ >= 120 else "azul")
nome = {tom(e): eid for eid, e in esf.items()}
print(nome)
marcas = [marca(nome["vermelha"], 225, 0.85, 0.28, "luz laranja concentrada junto da beirada (Douglas)"),
          marca(nome["vermelha"], 180, 0.75, 0.25, "tom laranja da esquerda (Douglas)"),
          marca(nome["vermelha"], 90, 0.85, 0.25, "beirada de baixo (Douglas)"),
          marca(nome["amarela"], 270, 0.82, 0.25, "topo acima da estrela, luz concentrada (Douglas)"),
          marca(nome["amarela"], 165, 0.55, 0.22, "esquerda do T (Douglas)"),
          marca(nome["amarela"], 45, 0.88, 0.25, "beirada direita-baixo (Douglas)"),
          marca(nome["azul"], 270, 0.85, 0.25, "topo acima do cérebro, luz concentrada junto da beirada (Douglas)")]
req = urllib.request.Request("http://127.0.0.1:8765/api/apontar", data=json.dumps(dict(id=os.path.basename(pasta), marcas=marcas)).encode(),
                             headers={"Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req, timeout=300).read()))
