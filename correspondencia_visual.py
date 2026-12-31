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


def localizar(ref, alvo, caixa, raio=32, *, ref_rgba=None, alvo_rgba=None):
    if (not isinstance(ref,np.ndarray) or not isinstance(alvo,np.ndarray) or
        ref.shape!=alvo.shape or ref.ndim!=2 or ref.dtype!=np.uint8 or alvo.dtype!=np.uint8):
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
    try:
        raio=max(0,min(64,int(raio)))
    except (TypeError,ValueError,OverflowError):
        return {"estado":"raio_invalido"}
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
    if ref_rgba is not None or alvo_rgba is not None:
        # Chroma independent from luminance: screenshots with equal grayscale
        # can contain distinct colored controls. Never infer CSS or functionality.
        if any(not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.shape!=(H,W,4)
               for a in (ref_rgba,alvo_rgba)):
            return {"estado":"evidencia_cromatica_invalida"}
        original=ref_rgba[y:y+h,x:x+w]
        if np.any(original[...,3]!=255):
            return {"estado":"transparencia_indeterminada"}
        lab=cv2.cvtColor(np.ascontiguousarray(original[...,:3]),cv2.COLOR_RGB2LAB)[...,1:].astype(np.float32)
        candidates=[]
        remaining=s.copy()
        for _ in range(24):
            _,score,_,(cx,cy)=cv2.minMaxLoc(remaining)
            if score<max(.80,pico-.06):break
            patch=alvo_rgba[y0+cy:y0+cy+h,x0+cx:x0+cx+w]
            remaining[max(0,cy-ry):cy+ry+1,max(0,cx-rx):cx+rx+1]=-2
            if np.any(patch[...,3]!=255):continue
            other=cv2.cvtColor(np.ascontiguousarray(patch[...,:3]),cv2.COLOR_RGB2LAB)[...,1:].astype(np.float32)
            delta=np.linalg.norm(lab-other,axis=2)
            med,p90=float(np.median(delta)),float(np.percentile(delta,90))
            if med<=8 and p90<=18:
                candidates.append((cx,cy,float(score),med,p90))
        if float(remaining.max())>=max(.80,pico-.06):
            return {"estado":"pico_ambiguo","motivo":"limite_busca_cromatica"}
        if not candidates:
            return {"estado":"cor_ou_transparencia_incompativel","similaridade":round(float(pico),4)}
        if len(candidates)!=1:
            return {"estado":"pico_ambiguo","similaridade":round(float(pico),4),"segundo":round(segundo,4)}
        px,py,pico,med,p90=candidates[0]
        return {"estado":"localizado","caixa":{"x":x0+px,"y":y0+py,"width":w,"height":h},
                "similaridade":round(pico,4),"segundo":round(segundo,4),
                "cor":{"mediana_ab":round(med,3),"p90_ab":round(p90,3),"metodo":"Lab ab; heurística, não calibração de cor"}}
    if pico-segundo<.06:
        return {"estado":"pico_ambiguo","similaridade":round(float(pico),4),"segundo":round(segundo,4)}
    return {"estado":"localizado","caixa":{"x":x0+px,"y":y0+py,"width":w,"height":h},
            "similaridade":round(float(pico),4),"segundo":round(segundo,4)}


def parear_imagem(referencia, reconstruida, elementos, controles):
    with Image.open(referencia) as im:
        if im.width*im.height>20_000_000:
            return {"controles":[],"recusados":[],"estado":"imagem_acima_do_limite_20mp"}
        ref=np.asarray(im.convert("L"));ref_rgba=np.asarray(im.convert("RGBA"))
    with Image.open(reconstruida) as im:
        if im.width*im.height>20_000_000:
            return {"controles":[],"recusados":[],"estado":"imagem_acima_do_limite_20mp"}
        alvo=np.asarray(im.convert("L"));alvo_rgba=np.asarray(im.convert("RGBA"))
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
        loc=localizar(ref,alvo,[x,y,w,h],ref_rgba=ref_rgba,alvo_rgba=alvo_rgba)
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
            "css_original":{},"similaridade":loc["similaridade"],"evidencia_cromatica":loc["cor"],
            "natureza":"hipotese_visual_mesma_escala"})
    cont=Counter(p["id"] for p in pares)
    for p in pares:
        if cont[p["id"]]>1:
            recusados.append({"id":p["id_referencia"],"motivo":"destino_compartilhado"})
    pares=[p for p in pares if cont[p["id"]]==1]
    pares.sort(key=lambda p:(-p["similaridade"],p["id"]))
    return {"estado":"analisado","controles":pares[:MAX_CONTROLES],
            "excedentes":max(0,len(pares)-MAX_CONTROLES),"recusados":recusados}
