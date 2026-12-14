"""Localização visual de controles a partir de uma imagem anotada.

Busca restrita à vizinhança da caixa original, na mesma escala. A
correspondência é uma hipótese de aparência, não de função.
"""
from collections import Counter
import math
import re
import cv2
import numpy as np
from PIL import Image
from comparar_capturas import geometria
from calibrar_conjunto import MAX_CONTROLES


def localizar(ref, alvo, caixa, raio=32):
    if ref.shape!=alvo.shape or ref.ndim!=2:
        return {"estado":"escalas_incompativeis"}
    H,W=ref.shape
    try:
        x,y,w,h=[int(round(float(v))) for v in caixa]
    except (TypeError,ValueError,OverflowError):
        return {"estado":"caixa_invalida"}
    if not (12<=w<=min(W,600) and 12<=h<=min(H,400) and
            x>=0 and y>=0 and x+w<=W and y+h<=H):
        return {"estado":"caixa_invalida"}
    t=ref[y:y+h,x:x+w]
    if float(t.std())<8:
        return {"estado":"textura_insuficiente"}
    raio=max(0,min(64,int(raio)))
    x0,y0=max(0,x-raio),max(0,y-raio)
    x1,y1=min(W,x+w+raio),min(H,y+h+raio)
    s=cv2.matchTemplate(alvo[y0:y1,x0:x1],t,cv2.TM_CCOEFF_NORMED)
    _,pico,_,(px,py)=cv2.minMaxLoc(s)
    # Picos muito próximos pertencem ao mesmo ajuste subpixel.
    rx,ry=max(3,min(12,w//8)),max(3,min(12,h//8))
    resto=s.copy()
    resto[max(0,py-ry):py+ry+1,max(0,px-rx):px+rx+1]=-2
    segundo=float(resto.max())
    if pico<.80:
        return {"estado":"similaridade_baixa","similaridade":round(float(pico),4)}
    if pico-segundo<.06:
        return {"estado":"pico_ambiguo","similaridade":round(float(pico),4),"segundo":round(segundo,4)}
    return {"estado":"localizado","caixa":{"x":x0+px,"y":y0+py,"width":w,"height":h},
            "similaridade":round(float(pico),4),"segundo":round(segundo,4)}


def parear_imagem(referencia, reconstruida, elementos, controles):
    with Image.open(referencia) as im:
        ref=np.asarray(im.convert("L"))
    with Image.open(reconstruida) as im:
        alvo=np.asarray(im.convert("L"))
    if ref.shape!=alvo.shape:
        return {"controles":[],"recusados":[],"estado":"escalas_incompativeis"}
    H,W=ref.shape
    ids=Counter(c.get("id") for c in controles)
    pares=[]; recusados=[]
    for e in list(elementos)[:500]:
        papel=e.get("tipo")
        if papel not in ("botao","campo") or e.get("ignorar"):
            continue
        try:
            b=e["caixa"]
            x,y,w,h=[float(v)*n for v,n in zip(b,(W,H,W,H))]
            if len(b)!=4 or not all(math.isfinite(v) for v in (x,y,w,h)):
                raise ValueError()
        except (TypeError,ValueError,KeyError):
            recusados.append({"id":e.get("id"),"motivo":"caixa_invalida"})
            continue
        loc=localizar(ref,alvo,[x,y,w,h])
        if loc["estado"]!="localizado":
            recusados.append({"id":e.get("id"),"motivo":loc["estado"]})
            continue
        candidatos=[]
        for c in controles:
            cid=c.get("id")
            if c.get("papel")!=papel or not isinstance(cid,str) or ids[cid]!=1 or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}",cid):
                continue
            g=geometria(loc["caixa"],c.get("caixa"))
            if g.get("estado")=="medido" and g["iou"]>=.65:
                candidatos.append(c)
        if len(candidatos)!=1:
            recusados.append({"id":e.get("id"),"motivo":"controle_ausente_ou_ambiguo"})
            continue
        c=candidatos[0]; cid=c["id"]
        pares.append({"id":cid,"id_referencia":e.get("id"),
            "seletor":"#"+cid+(" button" if papel=="botao" else " input"),
            "caixa_original":{"x":x,"y":y,"width":w,"height":h},
            "css_original":{},"similaridade":loc["similaridade"],
            "natureza":"hipotese_visual_mesma_escala"})
    cont=Counter(p["id"] for p in pares)
    for p in pares:
        if cont[p["id"]]>1:
            recusados.append({"id":p["id_referencia"],"motivo":"destino_compartilhado"})
    pares=[p for p in pares if cont[p["id"]]==1]
    pares.sort(key=lambda p:(-p["similaridade"],p["id"]))
    return {"estado":"analisado","controles":pares[:MAX_CONTROLES],
            "excedentes":max(0,len(pares)-MAX_CONTROLES),"recusados":recusados}
