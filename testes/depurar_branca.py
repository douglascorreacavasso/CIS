import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analisador as A, vetorizador as VZ, numpy as np, cv2
casos = [("19_36_49", (0.335, 0.40)), ("19_35_08", (0.355, 0.40))]
for nome, (ax, ay) in casos:
    img = A.ler_imagem(r"D:\PROGRAMAS\MY_AI\03_JOGOS_SIMULACOES_E_EXPERIMENTOS_VISUAIS\JOGO ESFERAS NERAEL\ChatGPT Image 24 de set. de 2026, %s.png" % nome)
    H, W = img.shape[:2]
    f = min(1.0, A.MAX_ANALISE / max(H, W))
    img = cv2.resize(img, None, fx=f, fy=f) if f < 1 else img
    H, W = img.shape[:2]
    alvo = (ax * W, ay * H)
    print(nome, "alvo", alvo)
    v = img.max(axis=2)
    e = cv2.Canny(cv2.GaussianBlur(v, (3, 3), 0), 40, 120)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    for c in A.manchas_luminosas(img) + A.esferas_por_cor(img):
        if math.hypot(c["cx"] - alvo[0], c["cy"] - alvo[1]) < 150:
            print("  cand", {k: round(v_, 2) if isinstance(v_, float) else v_ for k, v_ in c.items()}, VZ.refinar_circulo(img, c["cx"], c["cy"], c["r"]))
    print("  ref no alvo", VZ.refinar_circulo(img, alvo[0], alvo[1], 0.1 * W))
