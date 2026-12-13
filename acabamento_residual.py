# -*- coding: utf-8 -*-
"""Quarta receita: acabamento de resíduos em regiões previamente restauradas.
Usar somente em imagens próprias ou autorizadas. Não há garantia de recuperação
do original: a estimativa local recusa regiões sem referência homogênea.
"""
import cv2
import numpy as np

def refinar(base, original, primeira, proteger=None):
    """base pode estar ampliada; original e primeira têm a resolução nativa.
    A correção é limitada à evidência de alterações da primeira etapa, e
    aplicada à base atual sem substituir as correções das etapas intermediárias.
    """
    for im in (base, original, primeira):
        if not isinstance(im,np.ndarray) or im.ndim!=3 or im.shape[2]!=3 or im.dtype!=np.uint8 or not im.size:
            raise ValueError("imagem inválida")
    h,w=original.shape[:2]
    H,W=base.shape[:2]
    if primeira.shape!=original.shape or H*w!=W*h:
        raise ValueError("referências incompatíveis")
    atual=cv2.resize(base,(w,h),interpolation=cv2.INTER_AREA) if (H,W)!=(h,w) else base
    # Evidência de alteração real, não uma nova detecção na foto.
    guia=original.astype(np.float32)-primeira.astype(np.float32)
    suporte=np.max(np.abs(guia),axis=2)>=5
    if proteger is None:
        prot=np.zeros((H,W),bool)
    else:
        if proteger.shape!=(H,W): raise ValueError("proteção incompatível")
        prot=proteger>0
    pn=cv2.resize(prot.astype(np.uint8),(w,h),interpolation=cv2.INTER_AREA)>0
    viz=cv2.dilate(suporte.astype(np.uint8),np.ones((3,3),np.uint8))>0
    livre=(~viz & ~pn).astype(np.float32)
    I=atual.astype(np.float32)
    def blur(a): return cv2.GaussianBlur(a,(0,0),3.0)
    den=blur(livre)
    fundo=blur(I*livre[...,None])/np.maximum(den[...,None],1e-5)
    var=np.maximum(0,blur(I*I*livre[...,None])/np.maximum(den[...,None],1e-5)-fundo*fundo)
    desvio=I-fundo
    # Apenas pequenas diferenças alinhadas à alteração anterior (inclusive
    # sinal invertido: excesso de correção). Não alterar bordas fortes.
    norma=np.sum(guia*guia,axis=2)
    proj=np.sum(desvio*guia,axis=2)/np.maximum(norma,1e-5)
    resid=proj[...,None]*guia
    alinh=np.sum(resid*resid,axis=2)/np.maximum(np.sum(desvio*desvio,axis=2),1e-5)
    ok=suporte & ~pn & (den>=.42) & (np.max(var,axis=2)<=36) & (alinh>=.8)
    ok &= (np.max(np.abs(resid),axis=2)>=2) & (np.max(np.abs(desvio),axis=2)<=22)
    corr=np.where(ok[...,None],np.clip(resid*.65,-12,12),0)
    if (H,W)!=(h,w):
        corr=cv2.resize(corr,(W,H),interpolation=cv2.INTER_LINEAR)
        permitido=cv2.resize(ok.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)>0
    else:
        permitido=ok
    permitido &= ~prot
    out=np.where(permitido[...,None],np.rint(np.clip(base.astype(np.float32)-corr,0,255)).astype(np.uint8),base)
    return out,dict(pixels_alterados=int(np.any(out!=base,axis=2).sum()),pixels_elegiveis=int(ok.sum()),metodo="resíduo local guiado por alteração anterior",recuperacao_exata=False)
