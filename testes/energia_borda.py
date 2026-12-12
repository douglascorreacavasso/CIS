# -*- coding: utf-8 -*-
"""Luz concentrada junto da beirada (0,78–1,0), 12 setores: original × site, e os fatores dos fios."""
import sys, glob, json, os, re, html
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import calibrar as C, cv2, numpy as np
from caminhos_cis import SAIDAS
p = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
an = json.load(open(p + "/analise.json", encoding="utf-8"))["analise"]; W, H = an["largura"], an["altura"]
o = cv2.resize(C.ler(glob.glob(p + "/entrada.*")[0])[:, :, :3], (W, H), interpolation=cv2.INTER_AREA)
s = C.fotografar("http://127.0.0.1:8765/saidas/%s/index.html?parado=1&x=9" % os.path.basename(p), W, H, os.path.join(os.environ["TEMP"], "_eb.png"), os.path.join(os.environ["TEMP"], "edge_perfil_tom"))
h = open(p + "/index.html", encoding="utf-8").read()
for e in an["elementos"]:
    if e.get("v4"):
        rb = float(e["v3"]["raioBorda"]); cx, cy, R = e["cx"] * W, e["cy"] * H, e["r"] * W * rb
        eo = C.energia_concentrada(o, cx, cy, R, 12); es = C.energia_concentrada(s, cx, cy, R, 12)
        m = re.search(r"(id=\"%s\"[^>]*>.*?data-e4=')([^']*)'" % e["id"], h, re.S); d = json.loads(html.unescape(m.group(2)))
        print(e["id"], "orig", eo.round(1)); print("     site", es.round(1)); print("     fios", np.array(d.get("fios", [0] * 36))[::3].round(2))
