# -*- coding: utf-8 -*-
"""Teste bruto do leitor de imagens (12/11): todos os formatos e vários tipos de arquivo estragado.
  python testar_imagens.py            → tabela: caso, lido?, tamanho, consertos, diferença para a original
"""
import io
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imagem_robusta as IR  # noqa: E402


def base():
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:300, 0:400]
    im = np.stack([(x * 0.6) % 255, (y * 0.8) % 255, ((x + y) * 0.4) % 255], 2).astype(np.uint8)
    cv2.circle(im, (200, 150), 80, (40, 200, 250), -1)
    cv2.putText(im, "CIS", (130, 175), cv2.FONT_HERSHEY_DUPLEX, 2.5, (255, 255, 255), 5)
    im = cv2.add(im, rng.integers(0, 12, im.shape, dtype=np.uint8))
    return im


def casos(im):
    enc = lambda ext, *p: cv2.imencode(ext, im, list(p))[1].tobytes()
    c = {}
    c["png"] = enc(".png")
    c["png 16 bits"] = cv2.imencode(".png", im.astype(np.uint16) * 257)[1].tobytes()
    c["png cinza"] = cv2.imencode(".png", cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))[1].tobytes()
    rgba = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA); rgba[:60, :, 3] = 0
    c["png transparente"] = cv2.imencode(".png", rgba)[1].tobytes()
    c["jpg"] = enc(".jpg", cv2.IMWRITE_JPEG_QUALITY, 92)
    c["jpg progressivo"] = enc(".jpg", cv2.IMWRITE_JPEG_PROGRESSIVE, 1)
    c["jpg cinza"] = cv2.imencode(".jpg", cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))[1].tobytes()
    c["webp"] = enc(".webp", cv2.IMWRITE_WEBP_QUALITY, 90)
    c["webp sem perda"] = enc(".webp", cv2.IMWRITE_WEBP_QUALITY, 101)
    c["bmp"] = enc(".bmp")
    c["tiff"] = enc(".tiff")
    c["tiff 16 bits"] = cv2.imencode(".tiff", im.astype(np.uint16) * 257)[1].tobytes()
    c["ppm"] = enc(".ppm")
    try:
        from PIL import Image
        p = Image.fromarray(im[..., ::-1])
        for nome, fmt, kw in [("gif", "GIF", {}), ("gif animado", "GIF", dict(save_all=True, append_images=[p.rotate(20)])),
                              ("ico", "ICO", dict(sizes=[(256, 256)])), ("jpg CMYK", "JPEG", {}), ("png paleta", "PNG", {}),
                              ("tiff várias páginas", "TIFF", dict(save_all=True, append_images=[p.rotate(10)])),
                              ("avif", "AVIF", {}), ("jpg EXIF girado", "JPEG", {})]:
            b = io.BytesIO()
            q = p
            if nome == "jpg CMYK":
                q = p.convert("CMYK")
            if nome == "png paleta":
                q = p.convert("P", palette=Image.ADAPTIVE)
            if nome == "jpg EXIF girado":
                ex = Image.Exif(); ex[0x0112] = 6; kw = dict(exif=ex.tobytes())
            try:
                q.save(b, fmt, **kw); c[nome] = b.getvalue()
            except Exception as e:
                c[nome + " (não dá para criar aqui: %s)" % str(e)[:30]] = None
    except ImportError:
        pass
    j = c["jpg"]
    c["jpg cortado 97%"] = j[:int(len(j) * 0.97)]
    c["jpg cortado 90%"] = j[:int(len(j) * 0.90)]
    c["jpg cortado 60%"] = j[:int(len(j) * 0.60)]
    c["jpg com lixo no começo"] = b"Content-Type: image/jpeg\r\n\r\n" + j
    r = bytearray(j); rng = np.random.default_rng(3)
    for k in rng.integers(len(j) // 3, len(j) - 10, 6):
        r[k] ^= 0x5A
    c["jpg com bytes trocados"] = bytes(r)
    pb = c["png"]
    c["png cortado 95%"] = pb[:int(len(pb) * 0.95)]
    r = bytearray(pb); r[40] ^= 0xFF
    c["png com CRC estragado"] = bytes(r)
    c["png com lixo no começo"] = b"\x00\x01garbage" + pb
    c["vazio"] = b""
    c["bytes aleatórios"] = np.random.default_rng(1).integers(0, 255, 5000, dtype=np.uint8).tobytes()
    c["página html"] = b"<!DOCTYPE html><html><body>oi</body></html>"
    c["svg"] = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>'
    return c


def main():
    im = base()
    ok = falhou = 0
    for nome, b in casos(im).items():
        if b is None:
            print("%-34s  -- %s" % (nome, "pulado")); continue
        try:
            r, rel = IR.ler(b, nome)
            dif = ""
            if r.shape[:2] == im.shape[:2]:
                dif = "dif média %.1f" % np.abs(r.astype(float) - im.astype(float)).mean()
            print("%-34s  OK  %4dx%-4d %s %s %s%s" % (nome, r.shape[1], r.shape[0], dif, "; ".join(rel["consertos"]), "; ".join(rel["avisos"]),
                  "  [defeito marcado: %d%% da foto]" % (100 * (rel["defeito"] > 0).mean()) if rel.get("defeito") is not None else ""))
            ok += 1
        except Exception as e:
            print("%-34s  NÃO: %s" % (nome, e))
            falhou += 1
    print("\n%d lidos, %d recusados (os recusados devem ser só: vazio, bytes aleatórios, html, svg)" % (ok, falhou))


if __name__ == "__main__":
    main()
