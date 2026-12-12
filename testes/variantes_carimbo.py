# -*- coding: utf-8 -*-
"""Compara variantes do carimbo (CONF) nas cenas sintéticas, em paralelo. Uso: python variantes_carimbo.py N '{json}' '{json}' ..."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from multiprocessing import Pool


def um(args):
    seed, conf = args
    import cena_marca_sintetica as CS, medir_marca_cena as MM, carimbo as CB
    global _BASE
    try:
        _BASE
    except NameError:
        _BASE = dict(CB.CONF)
    CB.CONF.clear(); CB.CONF.update(_BASE); CB.CONF.update(conf)
    c = CS.cena(seed)
    J, info = CB.limpar(c["marcada"], c["pincel"])
    return MM.medir(J, c)


if __name__ == "__main__":
    n = int(sys.argv[1])
    with Pool(min(8, os.cpu_count() or 2)) as p:
        for cj in sys.argv[2:]:
            conf = json.loads(cj)
            rs = p.map(um, [(s, conf) for s in range(1, n + 1)])
            print(cj, {k: round(float(np.median([r[k] for r in rs])), 2) for k in ("psnr_marca", "nada", "buraco", "dano_fora")},
                  "p10", round(float(np.percentile([r["psnr_marca"] for r in rs], 10)), 2))
            sys.stdout.flush()
