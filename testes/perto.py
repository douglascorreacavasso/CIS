# Lista os elementos perto de um ponto (em raios da esfera dada): perto.py e13 0.9 0.95
import sys, os, glob, json, math
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from caminhos_cis import SAIDAS
p = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
an = json.load(open(os.path.join(p, "analise.json"), encoding="utf-8"))["analise"]
W, H = an["largura_analise"], an["altura_analise"]
e = [x for x in an["elementos"] if x["id"] == sys.argv[1]][0]
px = (e["cx"] + float(sys.argv[2]) * e["r"]) * W
py = e["cy"] * H + float(sys.argv[3]) * e["r"] * W
print("ponto", int(px), int(py))
for x in an["elementos"]:
    bx, by, bw, bh = x["caixa"]
    c = ((bx + bw / 2) * W, (by + bh / 2) * H)
    d = math.hypot(c[0] - px, c[1] - py)
    if d < 0.5 * e["r"] * W:
        print(x["id"], x["tipo"], "dist %.0f" % d, "caixa", [round(v * 100, 1) for v in x["caixa"]], "abs" if x.get("absorvida") else "", x.get("texto"))
