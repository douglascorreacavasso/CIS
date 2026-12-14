"""Comparação quantitativa de capturas alinhadas, sem confundir métrica e homologação."""
import json
from pathlib import Path
import numpy as np
from PIL import Image


def comparar(original, reconstruido):
    with Image.open(original) as a, Image.open(reconstruido) as b:
        if a.size != b.size:
            raise ValueError("Capturas com dimensões diferentes; não redimensionar para maquiar divergências.")
        x=np.asarray(a.convert("RGB"),dtype=np.int16)
        y=np.asarray(b.convert("RGB"),dtype=np.int16)
    dif=np.abs(x-y)
    mapa=dif.max(axis=2)
    return {"largura":int(x.shape[1]),"altura":int(x.shape[0]),
            "mae_rgb_0_255":round(float(dif.mean()),4),
            "pixels_diferentes_pct":round(float((mapa>0).mean()*100),4),
            "pixels_desvio_maior_que_20_pct":round(float((mapa>20).mean()*100),4),
            "natureza":"comparacao_pixel_a_pixel_sem_limiar_de_aprovacao"}


def salvar(original,reconstruido,saida):
    dados=comparar(original,reconstruido)
    Path(saida).write_text(json.dumps(dados,ensure_ascii=False,indent=2),encoding="utf-8")
    return dados
