# -*- coding: utf-8 -*-
"""Mede um motor de marca d'água nas cenas sintéticas com resposta certa.
psnr_marca: PSNR só onde há marca (quanto da foto de baixo voltou). dano_fora: quanto mudou LONGE da marca (0 = nada).
buraco: % dos pixels da marca com erro > 25 (o 'buraco feio')."""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
import cena_marca_sintetica as CS


def psnr(a, b, m):
    if not m.any():
        return 99.0
    e = ((a.astype(np.float32) - b.astype(np.float32)) ** 2)[m].mean()
    return float(10 * np.log10(255 ** 2 / max(e, 1e-6)))


def medir(J, c):
    m = cv2.dilate((c["alfa"] > 0.01).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    longe = cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8)) == 0
    err = np.abs(J.astype(np.float32) - c["limpa"].astype(np.float32)).max(2)
    return dict(psnr_marca=round(psnr(J, c["limpa"], m), 2), nada=round(psnr(c["marcada"], c["limpa"], m), 2),
                dano_fora=round(float(np.abs(J.astype(np.float32) - c["marcada"].astype(np.float32))[longe].mean()), 3),
                buraco=round(100 * float((err[m] > 25).mean()), 2))


def motor_hoje(c):
    import marca_dagua as MD, restaurador as RS
    im = c["marcada"]
    esc = MD.escanear(im, c["pincel"])
    M = esc["mascara"]
    cor = [255, 255, 255] if np.mean(im[M > 0]) > 127 else [0, 0, 0]
    Mc, reps = MD.todas_as_copias(im, M, cor)
    M = M | Mc
    J, rel, cands = RS.restaurar(im, M, outras=[])
    return J, dict(escolhido=rel.get("escolhido"), copias=len(reps))


def motor_carimbo(c):
    import carimbo as CB
    CB.CONF.update(json.loads(os.environ.get("CB_CONF", "{}")))
    J, info = CB.limpar(c["marcada"], c["pincel"])
    return J, dict(copias=len(info.get("copias", [])), logo=info.get("logo_tam"))


if __name__ == "__main__":
    qual = sys.argv[1]
    seeds = range(int(sys.argv[2]), int(sys.argv[3]))
    f = dict(hoje=motor_hoje, carimbo=motor_carimbo)[qual]
    res = []
    for s in seeds:
        c = CS.cena(s)
        t = time.time()
        J, inf = f(c)
        r = dict(seed=s, seg=round(time.time() - t, 1), **medir(J, c), **inf)
        print(json.dumps(r, ensure_ascii=False)); sys.stdout.flush()
        res.append(r)
        if len(sys.argv) > 4:
            cv2.imwrite(os.path.join(sys.argv[4], "%s_%d.png" % (qual, s)), np.hstack([c["marcada"], J, c["limpa"]]))
    for k in ("psnr_marca", "nada", "dano_fora", "buraco"):
        print(k, "mediana", round(float(np.median([r[k] for r in res])), 2))
