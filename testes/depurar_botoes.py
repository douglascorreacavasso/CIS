import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analisador as A, numpy as np, cv2
nome = sys.argv[1]
img = A.ler_imagem(r"D:\PROGRAMAS\MY_AI\03_JOGOS_SIMULACOES_E_EXPERIMENTOS_VISUAIS\JOGO ESFERAS NERAEL\ChatGPT Image 24 de set. de 2026, %s.png" % nome)
f = min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
img = cv2.resize(img, None, fx=f, fy=f) if f < 1 else img
H, W = img.shape[:2]
print("pilulas", [[int(v) for v in p["caixa"]] for p in A.pilulas_saturadas(img, H, W)])
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
m = ((hsv[:, :, 1] > 110) & (hsv[:, :, 2] > 140)).astype(np.uint8) * 255
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
for c in cnts:
    x, y, w, h = cv2.boundingRect(c)
    if y > 0.7 * H and w > 0.1 * W:
        hull = cv2.convexHull(c)
        print("comp", x, y, w, h, "asp", round(w / h, 1), "hull", round(cv2.contourArea(hull) / (w * h), 2))
