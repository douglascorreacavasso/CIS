"""Comparação de capturas alinhadas com mapa localizado, sem homologação automática."""
import json
from pathlib import Path
import numpy as np
from PIL import Image


def _ler(original, reconstruido):
    with Image.open(original) as a, Image.open(reconstruido) as b:
        if a.size != b.size:
            raise ValueError("Capturas com dimensões diferentes; não redimensionar para maquiar divergências.")
        x=np.asarray(a.convert("RGB"),dtype=np.int16)
        y=np.asarray(b.convert("RGB"),dtype=np.int16)
    return x,y


def _medir(x,y):
    dif=np.abs(x-y)
    mapa=dif.max(axis=2)
    h,w=mapa.shape
    # Grade normalizada, com regiões disjuntas inclusive em dimensões ímpares.
    linhas=min(8,h); colunas=min(8,w)
    regioes=[]
    for iy in range(linhas):
        y0,y1=iy*h//linhas,(iy+1)*h//linhas
        for ix in range(colunas):
            x0,x1=ix*w//colunas,(ix+1)*w//colunas
            r=mapa[y0:y1,x0:x1]
            regioes.append({"caixa_px":[x0,y0,x1-x0,y1-y0],
                "mae_rgb_0_255":round(float(dif[y0:y1,x0:x1].mean()),4),
                "pixels_desvio_maior_que_20_pct":round(float((r>20).mean()*100),4),
                "pixels_desvio_maior_que_20":int((r>20).sum())})
    regioes.sort(key=lambda r:(-r["pixels_desvio_maior_que_20"],-r["mae_rgb_0_255"],r["caixa_px"][1],r["caixa_px"][0]))
    dados={"largura":int(w),"altura":int(h),
            "mae_rgb_0_255":round(float(dif.mean()),4),
            "mae_por_canal_rgb_0_255":[round(float(v),4) for v in dif.mean(axis=(0,1))],
            "pixels_diferentes_pct":round(float((mapa>0).mean()*100),4),
            "pixels_desvio_maior_que_20_pct":round(float((mapa>20).mean()*100),4),
            "grade":[linhas,colunas],"regioes":regioes,
            "natureza":"comparacao_pixel_a_pixel_sem_limiar_de_aprovacao"}
    return dados,mapa


def comparar(original,reconstruido):
    return _medir(*_ler(original,reconstruido))[0]


def salvar(original,reconstruido,saida,mapa_saida=None):
    x,y=_ler(original,reconstruido)
    dados,mapa=_medir(x,y)
    if mapa_saida is not None:
        # Fundo neutro: amarelo indica desvio moderado, vermelho desvio alto.
        calor=np.zeros((*mapa.shape,3),dtype=np.uint8)
        moderado=(mapa>20)&(mapa<=80)
        alto=mapa>80
        calor[moderado]=[255,210,0]
        calor[alto]=[255,50,40]
        Image.fromarray(calor).save(mapa_saida)
        dados["mapa"]={"arquivo":Path(mapa_saida).name,"legenda":{"preto":"0 a 20","amarelo":"21 a 80","vermelho":"81 a 255"}}
    Path(saida).write_text(json.dumps(dados,ensure_ascii=False,indent=2),encoding="utf-8")
    return dados
