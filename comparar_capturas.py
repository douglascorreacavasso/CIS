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


def comparar(original,reconstruido,*,motriz=False,motriz_coerencia=False,synthetic=False):
    if motriz_coerencia and (not motriz or synthetic is not True):raise ValueError("Coerencia requer Medidor e origem sintetica explicita")
    x,y=_ler(original,reconstruido)
    dados=_medir(x,y)[0]
    if motriz:
        from motriz_medidor.adaptador import detectar
        dados["motriz"]=detectar(x,y)
        if motriz_coerencia:
            from motriz_medidor.coerencia import detectar_coerencia
            dados["motriz_coerencia"]=detectar_coerencia(x,y,dados["motriz"])
    return dados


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


def geometria(original, reconstruido):
    """Compara caixas correspondentes, medidas no mesmo viewport (px).
    Não tenta casar componentes por aparência ou adivinhar a causa."""
    import math
    def caixa(v):
        if not isinstance(v,dict):
            return None
        try:
            q=[float(v[k]) for k in ("x","y","width","height")]
        except (KeyError,TypeError,ValueError):
            return None
        if not all(math.isfinite(n) for n in q) or min(q[2:])<=0:
            return None
        return q
    a,b=caixa(original),caixa(reconstruido)
    if a is None or b is None:
        return {"estado":"sem_medicao_valida"}
    dx,dy,dw,dh=[v-u for u,v in zip(a,b)]
    inter=max(0,min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0]))*max(0,min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1]))
    iou=inter/(a[2]*a[3]+b[2]*b[3]-inter)
    return {"estado":"medido","original_px":a,"reconstruido_px":b,
            "deslocamento_xy_px":[round(dx,3),round(dy,3)],
            "variacao_wh_px":[round(dw,3),round(dh,3)],
            "iou":round(iou,5)}


def avaliar_candidato(original, anterior, candidato):
    """Compara duas versões sobre a mesma referência, sem modificar arquivos.
    Critério conservador: ganho global de MAE e nenhum aumento relevante de
    MAE (>1) ou da taxa de pixels divergentes (>1 ponto percentual) por região.
    A decisão é exclusivamente visual; não autoriza substituir a versão."""
    x,a=_ler(original,anterior)
    _,b=_ler(original,candidato)
    antes,_=_medir(x,a)
    depois,_=_medir(x,b)
    chave=lambda r:tuple(r["caixa_px"])
    aa={chave(r):r for r in antes["regioes"]}
    regress=[]
    for r in depois["regioes"]:
        p=aa[chave(r)]
        d=round(r["mae_rgb_0_255"]-p["mae_rgb_0_255"],4)
        t=round(r["pixels_desvio_maior_que_20_pct"]-p["pixels_desvio_maior_que_20_pct"],4)
        if d>1 or t>1:
            regress.append({"caixa_px":r["caixa_px"],"delta_mae":d,"delta_pct":t})
    ganho=round(antes["mae_rgb_0_255"]-depois["mae_rgb_0_255"],4)
    taxa=round(depois["pixels_desvio_maior_que_20_pct"]-antes["pixels_desvio_maior_que_20_pct"],4)
    return {"ganho_mae":ganho,"delta_pixels_divergentes_pct":taxa,
            "regioes_regredidas":regress,"mae_anterior":antes["mae_rgb_0_255"],
            "mae_candidato":depois["mae_rgb_0_255"],
            "candidato_visual":ganho>0 and taxa<=0 and not regress,
            "criterio":"ganho_global_sem_regressao_regional_relevante",
            "limites":{"delta_mae_regional":1,"delta_pct_regional":1},
            "homologado":False}


def main():
    import argparse
    parser=argparse.ArgumentParser(description="Comparar capturas alinhadas do CIS")
    parser.add_argument("original")
    parser.add_argument("reconstruido")
    parser.add_argument("--motriz",action="store_true",help="ativa medidor CPU candidato; sem homologacao")
    parser.add_argument("--motriz-coerencia",action="store_true");parser.add_argument("--synthetic",action="store_true")
    args=parser.parse_args()
    print(json.dumps(comparar(args.original,args.reconstruido,motriz=args.motriz,motriz_coerencia=args.motriz_coerencia,synthetic=args.synthetic),ensure_ascii=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
