# -*- coding: utf-8 -*-
"""Tom e força do neon por REGIÃO (setor × camada), original × site. Camadas: miolo 0-0.55, interna 0.55-0.85,
aro 0.85-1.0, aura 1.0-1.25 (frações do raio de verdade). Para cada uma: matiz (graus) e força das LINHAS
(25% mais claros) e do FUNDO (mediana). Uso: tons_por_regiao.py e13 [n_setores]"""
import sys, os, glob, json, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A
from caminhos_cis import SAIDAS
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "testes", "esferas_svg")
pasta = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
img = A.ler_imagem(glob.glob(os.path.join(pasta, "entrada.*"))[0])
H, W = img.shape[:2]
png = os.path.join(OUT, "_tons.png")
if not (len(sys.argv) > 3 and os.path.exists(png)):
    if os.path.exists(png):
        os.remove(png)
    subprocess.run([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_perfil_tom"), "--window-size=%d,%d" % (W, H), "--virtual-time-budget=6000",
                    "--screenshot=" + png, "http://127.0.0.1:8765/saidas/%s/index.html?parado=1" % os.path.basename(pasta)], capture_output=True, timeout=120)
site = cv2.resize(A.ler_imagem(png), (W, H))
e = [x for x in an["elementos"] if x["id"] == sys.argv[1]][0]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
R = r * float(e.get("v3", {}).get("raioBorda", 0.85))
CAM = [("miolo", 0, 0.55), ("interna", 0.55, 0.85), ("aro", 0.85, 1.0), ("aura", 1.0, 1.25)]
yy, xx = np.mgrid[0:H, 0:W]
d = np.hypot(xx - cx, yy - cy) / R
ang = (np.degrees(np.arctan2(yy - cy, xx - cx)) + 360) % 360
def med(im, m):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h = hsv[:, :, 0][m].astype(np.float32) * 2; s = hsv[:, :, 1][m].astype(np.float32); v = hsv[:, :, 2][m].astype(np.float32)
    if len(v) < 10: return None
    top = v >= np.percentile(v, 75)
    def matiz(sel):
        w = (s[sel] / 255.0) * (v[sel] / 255.0) + 1e-6
        a = math.degrees(math.atan2((np.sin(np.radians(h[sel])) * w).sum(), (np.cos(np.radians(h[sel])) * w).sum())) % 360
        return a
    return dict(h_lin=matiz(top), v_lin=float(v[top].mean()), s_lin=float(s[top].mean()), h_fun=matiz(~top), v_fun=float(np.median(v)), s_fun=float(np.median(s)))
print("%s  setor(°) camada: LINHAS matiz/V/S orig|site    FUNDO matiz/V/S orig|site" % sys.argv[1])
for nome, a0, a1 in CAM:
    for k in range(n):
        m = (d >= a0) & (d < a1) & (ang >= k * 360 / n) & (ang < (k + 1) * 360 / n)
        o, s_ = med(img, m), med(site, m)
        if not o: continue
        print("%-7s %3d°  lin %3.0f/%3.0f/%3.0f | %3.0f/%3.0f/%3.0f    fun %3.0f/%3.0f/%3.0f | %3.0f/%3.0f/%3.0f" % (nome, k * 360 // n + 180 // n,
              o["h_lin"], o["v_lin"], o["s_lin"], s_["h_lin"], s_["v_lin"], s_["s_lin"], o["h_fun"], o["v_fun"], o["s_fun"], s_["h_fun"], s_["v_fun"], s_["s_fun"]))
