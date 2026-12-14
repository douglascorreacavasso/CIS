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
    if modo not in ("legado", "validado", "curvo"):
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
        if not isinstance(proteger,np.ndarray) or proteger.shape!=(H,W):
            raise ValueError("proteção incompatível")
        if proteger.dtype.kind not in "buif" or not np.isfinite(proteger).all() or (proteger<0).any():
            raise ValueError("máscara de proteção inválida")
        prot=proteger>0
    # Não perder uma amostra protegida ao reduzir a máscara (uint8 0/1
    # seria arredondado para zero quando a cobertura é menor que metade).
    pn=cv2.resize(prot.astype(np.float32 if modo!="legado" else np.uint8),(w,h),interpolation=cv2.INTER_AREA)>0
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
    out=_aplicar_em_faixas(base,corr,permitido)
    diagnostico = {}
    if modo in ("validado", "curvo"):
        out, diagnostico = validar_candidato(base, out, suporte, prot, curvas=(modo=="curvo"))
    return out,dict(pixels_alterados=int(np.any(out!=base,axis=2).sum()),pixels_elegiveis=int(ok.sum()),metodo="resíduo local guiado por alteração anterior",modo=modo,recuperacao_exata=False,**diagnostico)


def _aplicar_em_faixas(base,corr,permitido,linhas=64):
    """Mesmo cálculo por pixel, sem temporários float32 da foto inteira."""
    out=base.copy()
    for y in range(0,base.shape[0],linhas):
        sl=slice(y,y+linhas)
        m=permitido[sl]
        if not m.any():
            continue
        v=base[sl][m].astype(np.float32)
        v-=corr[sl][m]
        np.clip(v,0,255,out=v)
        np.rint(v,out=v)
        out[sl][m]=v.astype(np.uint8)
    return out


def validar_candidato(base, candidato, suporte, prot, curvas=False):
    """Auditoria independente: só conserva uma alteração se ela aproxima a
    imagem de uma superfície local sustentada por referências não alteradas.
    Não usa a nota do próprio motor como evidência de melhora. A referência
    ajustada é uma estimativa, não uma fotografia limpa.
    """
    for im in (base,candidato):
        if not isinstance(im,np.ndarray) or im.ndim!=3 or im.shape[2]!=3 or im.dtype!=np.uint8 or not im.size:
            raise ValueError("imagem de auditoria inválida")
    if base.shape!=candidato.shape:
        raise ValueError("candidato incompatível com a base")
    H,W=base.shape[:2]
    if not isinstance(suporte,np.ndarray) or suporte.ndim!=2 or not suporte.size:
        raise ValueError("suporte de auditoria inválido")
    h,w=suporte.shape
    if H*w!=W*h:
        raise ValueError("escala de auditoria incompatível")
    if not isinstance(prot,np.ndarray) or prot.shape!=(H,W):
        raise ValueError("proteção de auditoria incompatível")
    for m in (suporte,prot):
        if m.dtype.kind not in "buif" or not np.isfinite(m).all() or (m<0).any():
            raise ValueError("máscara de auditoria inválida")
    # Aceitar máscaras booleanas ou de intensidade sem realizar operações
    # bit a bit sobre valores inteiros (por exemplo 255).
    suporte=suporte>0
    prot=prot>0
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
    curvas_usadas=0
    referencias_aceitas=0
    for k in range(1,n):
        x,y,ww,hh,_=map(int,stats[k])
        r=8
        x0,x1=max(0,x-r),min(w,x+ww+r)
        y0,y1=max(0,y-r),min(h,y+hh+r)
        if (x1-x0)*(y1-y0)>250000:
            continue
        comp=lab[y0:y1,x0:x1]==k
        ref=~bloqueio[y0:y1,x0:x1]
        yy,xx=np.nonzero(ref)
        ty,tx=np.nonzero(comp)
        if len(xx)<32 or xx.min()>=tx.min() or xx.max()<=tx.max() or yy.min()>=ty.min() or yy.max()<=ty.max():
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
        if rank==3 and np.percentile(err,95)<=2.0 and err.max()<=6.0:
            pred=matriz(tx,ty)@coef
        elif curvas:
            # Modelo alternativo só quando o plano falha: validar em pontos
            # reservados e exigir concordância entre dois ajustes independentes.
            pred=_referencia_curva(xx,yy,Y,tx,ty,escala)
            if pred is None:
                continue
            curvas_usadas+=1
        else:
            continue
        antes=np.abs(b[y0:y1,x0:x1][comp].astype(float)-pred)
        depois=np.abs(c[y0:y1,x0:x1][comp].astype(float)-pred)
        # Rejeitar se qualquer canal piora acima da tolerância de quantização.
        valido=(depois.mean(1)+0.5<antes.mean(1)) & np.all(depois<=antes+0.5,axis=1)
        manter[y0:y1,x0:x1][comp]=valido
        if valido.any(): referencias_aceitas+=1
    mask=cv2.resize(manter.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)>0
    # A média na resolução nativa pode ocultar um novo artefato na saída
    # ampliada. Valide também a coerência da alteração dentro de cada
    # pixel nativo, sem alterar a textura de alta frequência.
    efetivos=np.any(candidato!=base,axis=2)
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
        recusados_escala=int((antes_escala & ~mask & efetivos).sum())
    mask &= ~prot
    aplicados=mask & efetivos
    out=np.where(aplicados[...,None],candidato,base)
    # Contar componentes pela alteração efetivamente mantida, após TODOS
    # os filtros. Uma referência aceita não garante que um pixel sobreviva.
    if (H,W)==(h,w):
        nativo=aplicados
    elif H%h==0 and W%w==0 and H//h==W//w:
        f=H//h
        nativo=aplicados.reshape(h,f,w,f).any(axis=(1,3))
    else:
        nativo=np.zeros((h,w),bool)
    finais=np.unique(lab[nativo])
    aceitas=int(np.count_nonzero(finais))
    return out,dict(componentes_validadas=aceitas,componentes_recusadas=int(n-1-aceitas),
                    referencias_aceitas=referencias_aceitas,
                    pixels_recusados=int((efetivos&~aplicados).sum()),pixels_recusados_escala=recusados_escala,componentes_curvas=curvas_usadas,referencia="plano ou curva local independente" if curvas else "plano local independente")



def _referencia_curva(xx,yy,Y,tx,ty,escala):
    """Validação conservadora de iluminação curva. Não altera o candidato;
    somente estima uma referência suave quando há dados suficientes.
    """
    if len(xx)<96:
        return None
    cx,cy=float(xx.mean()),float(yy.mean())
    def design(x,y):
        u=(x-cx)/escala; v=(y-cy)/escala
        return np.column_stack((np.ones(len(x)),u,v,u*u,u*v,v*v))
    X=design(xx,yy)
    T=design(tx,ty)
    # Duas partições espaciais intercaladas; ambas precisam explicar
    # os dados que não viram no ajuste, inclusive regiões de borda.
    part=(xx+yy)%2==0
    preds=[]
    for p in (part,~part):
        if p.sum()<48 or (~p).sum()<48:
            return None
        A,B=X[p],Y[p]
        passo=max(1,(len(A)+2047)//2048)
        coef,_,rank,s=np.linalg.lstsq(A[::passo],B[::passo],rcond=None)
        if rank!=6 or s[-1]<=0 or s[0]/s[-1]>250:
            return None
        erro=np.abs(X[~p]@coef-Y[~p])
        if np.percentile(erro,95)>1.5 or erro.max()>4:
            return None
        preds.append(T@coef)
    if np.max(np.abs(preds[0]-preds[1]))>1.0:
        return None
    pred=(preds[0]+preds[1])/2
    if not np.isfinite(pred).all() or pred.min()<0 or pred.max()>255:
        return None
    return pred
