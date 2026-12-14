# -*- coding: utf-8 -*-
"""Quarta receita: acabamento de resíduos em regiões previamente restauradas.
Usar somente em imagens próprias ou autorizadas. Não há garantia de recuperação
do original: a estimativa local recusa regiões sem referência homogênea.
"""
import cv2
import numpy as np

def refinar(base, original, primeira, proteger=None, modo="legado"):
    """base pode estar ampliada; original e primeira têm a resolução nativa.
    A correção é limitada à evidência de alterações da primeira etapa, e
    aplicada à base atual sem substituir as correções das etapas intermediárias.
    """
    if modo not in ("legado", "validado"):
        raise ValueError("modo de acabamento inválido")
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
    diagnostico = {}
    if modo == "validado":
        out, diagnostico = validar_candidato(base, out, suporte, prot)
    return out,dict(pixels_alterados=int(np.any(out!=base,axis=2).sum()),pixels_elegiveis=int(ok.sum()),metodo="resíduo local guiado por alteração anterior",modo=modo,recuperacao_exata=False,**diagnostico)


def validar_candidato(base, candidato, suporte, prot):
    """Auditoria independente: só conserva uma alteração se ela aproxima a
    imagem de uma superfície local sustentada por referências não alteradas.
    Não usa a nota do próprio motor como evidência de melhora. A referência
    ajustada é uma estimativa, não uma fotografia limpa.
    """
    H,W=base.shape[:2]
    h,w=suporte.shape
    # Medir na resolução nativa, não confundir interpolação com detalhe real.
    b=cv2.resize(base,(w,h),interpolation=cv2.INTER_AREA) if (H,W)!=(h,w) else base
    c=cv2.resize(candidato,(w,h),interpolation=cv2.INTER_AREA) if (H,W)!=(h,w) else candidato
    alterado=np.any(b!=c,axis=2)&suporte
    pn=cv2.resize(prot.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)>0
    # Excluir todo o suporte anterior das referências; a área protegida
    # permanece intocável mesmo quando está dentro de uma componente.
    bloqueio=cv2.dilate((suporte|pn).astype(np.uint8),np.ones((3,3),np.uint8))>0
    n,lab,stats,_=cv2.connectedComponentsWithStats(alterado.astype(np.uint8),connectivity=8)
    manter=np.zeros((h,w),bool)
    aceitas=recusadas=0
    for k in range(1,n):
        x,y,ww,hh,_=map(int,stats[k])
        r=8
        x0,x1=max(0,x-r),min(w,x+ww+r)
        y0,y1=max(0,y-r),min(h,y+hh+r)
        if (x1-x0)*(y1-y0)>250000:
            recusadas+=1
            continue
        comp=lab[y0:y1,x0:x1]==k
        ref=~bloqueio[y0:y1,x0:x1]
        yy,xx=np.nonzero(ref)
        ty,tx=np.nonzero(comp)
        if len(xx)<32 or xx.min()>=tx.min() or xx.max()<=tx.max() or yy.min()>=ty.min() or yy.max()<=ty.max():
            recusadas+=1
            continue
        escala=float(max(x1-x0,y1-y0))
        def matriz(xx,yy):
            return np.column_stack((np.ones(len(xx)),xx/escala,yy/escala))
        X=matriz(xx,yy)
        Y=b[y0:y1,x0:x1][ref].astype(np.float64)
        passo=max(1,(len(xx)+2047)//2048)
        # Ajuste em amostra determinística; validação em TODAS as referências.
        coef,_,rank,_=np.linalg.lstsq(X[::passo],Y[::passo],rcond=None)
        err=np.abs(X@coef-Y)
        if rank!=3 or np.percentile(err,95)>2.0 or err.max()>6.0:
            recusadas+=1
            continue
        pred=matriz(tx,ty)@coef
        antes=np.abs(b[y0:y1,x0:x1][comp].astype(float)-pred)
        depois=np.abs(c[y0:y1,x0:x1][comp].astype(float)-pred)
        # Rejeitar se qualquer canal piora acima da tolerância de quantização.
        valido=(depois.mean(1)+0.5<antes.mean(1)) & np.all(depois<=antes+0.5,axis=1)
        manter[y0:y1,x0:x1][comp]=valido
        if valido.any(): aceitas+=1
        else: recusadas+=1
    mask=cv2.resize(manter.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)>0
    # A média na resolução nativa pode ocultar um novo artefato na saída
    # ampliada. Valide também a coerência da alteração dentro de cada
    # pixel nativo, sem alterar a textura de alta frequência.
    recusados_escala=0
    if (H,W)!=(h,w):
        antes_escala=mask.copy()
        if H%h or W%w or H//h!=W//w:
            # Sem correspondência exata de blocos, não promover alterações.
            mask[:]=False
        else:
            f=H//h
            # Processar faixas para limitar temporários de imagens 4x.
            for y in range(0,h,64):
                y1=min(h,y+64)
                sl=slice(y*f,y1*f)
                dif=candidato[sl].astype(np.float32)-base[sl].astype(np.float32)
                blocos=dif.reshape(y1-y,f,w,f,3)
                amplitude=blocos.max(axis=(1,3))-blocos.min(axis=(1,3))
                coerente=(amplitude<=3.0).all(axis=2)
                # Uma única amostra protegida impede a correção do bloco
                # inteiro; a média da máscara não pode diluir a proteção.
                protegido=prot[sl].reshape(y1-y,f,w,f).any(axis=(1,3))
                seguro=coerente & ~protegido
                mask[sl] &= np.repeat(np.repeat(seguro,f,axis=0),f,axis=1)
        recusados_escala=int((antes_escala & ~mask & np.any(candidato!=base,axis=2)).sum())
    mask &= ~prot
    efetivos=np.any(candidato!=base,axis=2)
    out=np.where(mask[...,None],candidato,base)
    return out,dict(componentes_validadas=aceitas,componentes_recusadas=recusadas,
                    pixels_recusados=int((efetivos&~mask).sum()),pixels_recusados_escala=recusados_escala,referencia="plano local independente")

