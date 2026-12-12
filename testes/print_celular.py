# -*- coding: utf-8 -*-
"""Print do site como CELULAR (390 px de largura) ao lado do computador. Uso: print_celular.py <pasta> [saida.jpg]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np, calibrar as C, analisador as A
p = os.path.abspath(sys.argv[1]); rel = os.path.basename(p)
perfil = os.path.join(os.environ["TEMP"], "edge_perfil_tom")
cel = C.fotografar("http://127.0.0.1:8765/saidas/%s/index.html?parado=1&celular=1" % rel, 520, 1400, os.path.join(os.environ["TEMP"], "_cel.png"), perfil)
pc = C.fotografar("http://127.0.0.1:8765/saidas/%s/index.html?parado=1" % rel, 1600, 900, os.path.join(os.environ["TEMP"], "_pc.png"), perfil)
# corta o fundo vazio embaixo do celular
lin = np.nonzero(cel.max(axis=(1, 2)) > 12)[0]
cel = cel[:lin.max() + 1] if len(lin) else cel
h = max(cel.shape[0], 900)
pc2 = cv2.resize(pc, (int(pc.shape[1] * min(1.0, h / pc.shape[0])), min(h, pc.shape[0])))
tela = np.zeros((h, cel.shape[1] + 20 + pc2.shape[1], 3), np.uint8)
tela[:cel.shape[0], :cel.shape[1]] = cel
tela[:pc2.shape[0], cel.shape[1] + 20:] = pc2
A.escrever_imagem(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "esferas_svg", "_celular.jpg"), tela, 88)
print("ok", cel.shape)
