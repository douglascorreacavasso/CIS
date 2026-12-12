# -*- coding: utf-8 -*-
"""Roda a análise nas imagens de teste e desenha as detecções (para conferir)."""
import sys, os, json, glob, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2
import analisador as A

CORES = dict(botao=(0, 255, 0), botao_icone=(0, 200, 120), campo=(255, 255, 0), cartao=(255, 160, 0),
             painel=(255, 0, 255), texto=(0, 220, 255), esfera=(0, 0, 255), seta=(255, 255, 255),
             trajetoria=(0, 140, 255), orbita=(120, 120, 255), particula=(90, 90, 160), info=(180, 120, 255))


def desenhar(img, res, saida):
    H, W = img.shape[:2]
    o = img.copy()
    for el in res["elementos"]:
        x, y, w, h = el["caixa"]
        p0 = (int(x * W), int(y * H)); p1 = (int((x + w) * W), int((y + h) * H))
        c = CORES.get(el["tipo"], (128, 128, 128))
        cv2.rectangle(o, p0, p1, c, 2)
        rot = el["tipo"] + (": " + el["texto"][:24] if el.get("texto") else "")
        cv2.putText(o, rot.encode("ascii", "replace").decode(), (p0[0], max(12, p0[1] - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, c, 1, cv2.LINE_AA)
    f = 1100 / W
    A.escrever_imagem(saida, cv2.resize(o, None, fx=f, fy=f), 85)


if __name__ == "__main__":
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deteccoes")
    os.makedirs(pasta, exist_ok=True)
    for i, f in enumerate(sys.argv[1:]):
        img = A.ler_imagem(f)
        t = time.time()
        res = A.analisar(img)
        nome = "t%02d" % i
        desenhar(img, res, os.path.join(pasta, nome + ".jpg"))
        with open(os.path.join(pasta, nome + ".json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        print(nome, os.path.basename(f), res["contagem"], "%.1fs" % (time.time() - t))
        for el in res["elementos"]:
            if el.get("texto") and el["tipo"] != "texto":
                print("   ", el["tipo"], repr(el["texto"]))

