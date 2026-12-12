import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
import analisador as A, vetorizador as VZ
pasta = sorted(glob.glob(r"C:\Users\Douglas\Downloads\NERAEL_CLONE\saidas\*teste_v3"))[-1]
an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
ent = glob.glob(os.path.join(pasta, "entrada.*"))
img = A.ler_imagem(ent[0] if ent else os.path.join(pasta, "assets", "original.jpg"))
f = 1.0 if os.environ.get("SEM_RESIZE") else min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
H, W = img.shape[:2]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg")
for e in an["elementos"]:
    if e["tipo"] != "esfera":
        continue
    print(e["id"], "r=%.3f" % e["r"], "absorvida" if e.get("absorvida") else "", "orbitas:", [(round(o["a"], 2), round(o["b"], 2), o["ang"], o["score"]) for o in e.get("orbitas", [])])
    if e["r"] < 0.05:
        continue
    cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
    cam = VZ.camadas_esfera(img, cx, cy, r, float(e.get("v3", {}).get("raioBorda", 1.0)))
    print("   rede px", cam["n_rede"], "simb px", cam["n_simb"], "letra px", cam["n_letra"], "dens %.3f" % cam["densidade"], "paths", len(cam["rede"]), len(cam["simbolo"]), len(cam["letra"]))
    # imagem de depuração das máscaras: rede=verde, simbolo=magenta, letra=branco
    R = r * 1.02
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R)); x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1].copy()
    def mask_from_paths(paths, shape):
        m = np.zeros(shape, np.uint8)
        f = (2 * r) / 1000.0
        for d in paths:
            pts = np.array([[float(a), float(b)] for a, b in [p.split() for p in d[1:-1].split("L")]], np.float32)
            pts = (pts * f + np.array([cx - r - x0, cy - r - y0])).astype(np.int32)
            cv2.fillPoly(m, [pts], 1)
        return m
    dbg = rec // 3
    for paths, col in ((cam["rede"], (0, 255, 0)), (cam["simbolo"], (255, 0, 255)), (cam["letra"], (255, 255, 255))):
        m = mask_from_paths(paths, rec.shape[:2])
        dbg[m > 0] = col
    A.escrever_imagem(os.path.join(out, "cam_%s.jpg" % e["id"]), np.hstack([rec, dbg]))
