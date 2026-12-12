import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import analisador as A, vetorizador as VZ, numpy as np, cv2
img = A.ler_imagem(r"D:\PROGRAMAS\MY_AI\03_JOGOS_SIMULACOES_E_EXPERIMENTOS_VISUAIS\JOGO ESFERAS NERAEL\ChatGPT Image 24 de set. de 2026, 19_33_01.png")
m = VZ.medir_esfera(img, 834, 424, 145)
print("corpo", m["corpo"][::3])
print("borda", m["raio_borda"], m["cor_borda"], m["larg_borda"])
print("luz", m["luz"].mean(), "nuc", m["nucleo"].mean(), "fx", m["fx"], m["fy"])
o = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg")
cv2.imwrite(os.path.join(o, "mask_luz.png"), m["luz"].astype(np.uint8) * 255)
cv2.imwrite(os.path.join(o, "mask_nuc.png"), m["nucleo"].astype(np.uint8) * 255)
svg, b, _ = VZ.svg_esfera(img, 834, 424, 145)
i = svg.find('class="luz"')
print(len(svg), svg[i:i + 400])
