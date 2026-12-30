# -*- coding: utf-8 -*-
"""Terceira receita: acabamento fotográfico conservador e ampliação clássica.

Não detecta nem remove marcas. Atua em pixels isolados incompatíveis com uma
vizinhança homogênea. Mantém bordas, textura, cores e geometria do resultado.
A ampliação é interpolação, não recuperação de detalhe óptico.
"""
import cv2
import numpy as np

MAX_PIXELS = 36_000_000
MAX_LADO = 12000


def melhorar(img, fator=2, proteger=None, modo="classico", intensidade=None):
    if not isinstance(img, np.ndarray) or img.dtype != np.uint8 or img.ndim != 3 or img.shape[2] != 3 or not img.size:
        raise ValueError("imagem inválida")
    if isinstance(fator, (bool, np.bool_)) or not isinstance(fator, (int, np.integer)) or fator not in (1, 2, 4):
        raise ValueError("fator deve ser 1, 2 ou 4")
    if modo not in ("classico", "contornos", "ampliar", "ampliar_contornos", "realce_detalhes", "cinema_float32", "cinema_neon", "geometria_evidenciada"):
        raise ValueError("modo de qualidade inválido")
    fator = int(fator)
    h, w = img.shape[:2]
    if max(h, w)*fator > MAX_LADO or h*w*fator*fator > MAX_PIXELS:
        raise ValueError("ampliação excede limite de dimensões; selecione um fator menor")
    if proteger is None:
        prot = np.zeros((h, w), bool)
    else:
        if not isinstance(proteger, np.ndarray) or proteger.shape != (h, w):
            raise ValueError("máscara de proteção incompatível")
        if proteger.dtype.kind not in "buif" or not np.isfinite(proteger).all() or (proteger < 0).any():
            raise ValueError("máscara de proteção inválida")
        prot = proteger > 0
    if modo == "geometria_evidenciada":
        if fator != 1:raise ValueError("Retificação geométrica exige sem ampliação (1×)")
        from geometria_evidenciada import corrigir
        rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
        out,meta=corrigir(rgb,intensidade=1.0 if intensidade is None else intensidade,proteger=prot)
        return cv2.cvtColor(out,cv2.COLOR_RGB2BGR),dict(fator=1,largura=w,altura=h,
            pixels_isolados_corrigidos=0,pixels_geometria=int(meta["pixels_alterados"]),
            linhas_aceitas=int(meta["linhas_aceitas"]),cantos=int(meta["cantos"]),
            linhas_reprovadas_gate=int(meta.get("linhas_reprovadas_gate",0)),modo=modo,
            metodo="Retificação seletiva de linhas/cantos com evidência",pixels_limitados_contornos=0,
            pixels_isolados_detectados=0,correcao_isolados_ativa=False,detalhe_optico_recuperado=False)
    if modo in ("cinema_float32", "cinema_neon"):
        if fator != 1:raise ValueError("Cinema float32 exige sem ampliação (1×)")
        from cinematografico import tratar
        out,meta=tratar(img, intensidade=.5 if intensidade is None else intensidade, proteger=prot, perfil="neon" if modo=="cinema_neon" else "suave")
        return out, dict(fator=1, largura=w, altura=h, pixels_isolados_corrigidos=0,
            pixels_cinema=meta["pixels_alterados"], metodo=meta["metodo"], modo=modo,
            intensidade=meta.get("intensidade",0), tone_map=meta.get("tone_map"), perfil=meta.get("perfil"),
            pixels_limitados_contornos=0,pixels_isolados_detectados=0,correcao_isolados_ativa=False,
            detalhe_optico_recuperado=False, transformacao_estetica=True)
    if modo == "realce_detalhes":
        if fator != 1:raise ValueError("Realce de detalhes exige sem ampliação (1×)")
        from realce_detalhes import realcar
        out=realcar(img, proteger=prot)
        return out, dict(fator=1, largura=w, altura=h, pixels_isolados_corrigidos=0,
            pixels_realce_detalhes=int(np.any(out!=img,axis=2).sum()),
            metodo="Realce seletivo de detalhes existentes", modo=modo, pixels_limitados_contornos=0,
            pixels_isolados_detectados=0, correcao_isolados_ativa=False, detalhe_optico_recuperado=False)
    # A mediana apenas fornece a referência. Nunca é aplicada à foto inteira.
    med = cv2.medianBlur(img, 3)
    delta = np.abs(img.astype(np.int16)-med.astype(np.int16)).max(2)
    # Estimar homogeneidade sem incluir o próprio pixel suspeito.
    ker = np.ones((3,3), np.uint8); ker[1,1] = 0
    lo = cv2.erode(img, ker)
    hi = cv2.dilate(img, ker)
    amplitude = (hi.astype(np.int16)-lo.astype(np.int16)).max(2)
    isolado = (delta >= 28) & (amplitude <= 8) & ~prot
    isolado[[0,-1],:] = False; isolado[:,[0,-1]] = False
    base = img.copy()
    detectados = int(isolado.sum())
    corrigir_isolados = modo in ("classico", "contornos")
    if corrigir_isolados:
        base[isolado] = med[isolado]
    else:
        # Brilhos pontuais e outros detalhes legítimos podem parecer ruído.
        # Neste modo não se altera nenhum pixel na resolução de entrada.
        isolado[:] = False
    pixels_limitados = 0
    # Lanczos com contenção de overshoot nas vizinhanças: evita novos halos.
    if fator == 1:
        out = base
    else:
        size = (w*fator, h*fator)
        out = cv2.resize(base, size, interpolation=cv2.INTER_LANCZOS4)
        ker3 = np.ones((3,3), np.uint8)
        mn = cv2.erode(base, ker3)
        mx = cv2.dilate(base, ker3)
        # O vizinho mais próximo, em escala inteira, repete cada amostra
        # fator vezes. Limitar por faixas evita dois buffers RGB ampliados.
        _limitar_halos(out, mn, mx, fator)
        if modo in ("contornos", "ampliar_contornos"):
            pixels_limitados = _limitar_contornos(out, base, fator)
        if prot.any():
            # Proteção refere-se às correções em resolução original; na saída
            # ampliada as áreas protegidas usam somente interpolação da entrada.
            p = cv2.dilate(prot.astype(np.uint8),np.ones((9,9),np.uint8))>0
            ref = cv2.resize(img,size,interpolation=cv2.INTER_LANCZOS4)
            for y in range(0,h,32):
                y1=min(h,y+32)
                sl=slice(y*fator,y1*fator)
                bloco=np.repeat(np.repeat(p[y:y1],fator,axis=0),fator,axis=1)
                np.copyto(out[sl],ref[sl],where=bloco[...,None])
    return out, dict(fator=fator, largura=w*fator, altura=h*fator,
                     pixels_isolados_corrigidos=int(isolado.sum()),
                     metodo="Lanczos com contenção de halos" if fator>1 else ("correção de impulsos isolados" if corrigir_isolados else "sem alteração"),
                     modo=modo, pixels_limitados_contornos=pixels_limitados,
                     pixels_isolados_detectados=detectados,
                     correcao_isolados_ativa=corrigir_isolados,
                     detalhe_optico_recuperado=False)


def _limitar_halos(out, mn, mx, fator, linhas=32):
    """Modifica a saída em faixas, com os mesmos limites da versão integral."""
    h,w=mn.shape[:2]
    for y in range(0,h,linhas):
        y1=min(h,y+linhas)
        # Vista do bloco ampliado: dimensões (linha, sublinha, coluna,
        # subcoluna, canal). Broadcasting sem repetir as imagens de limites.
        bloco=out[y*fator:y1*fator].reshape(y1-y,fator,w,fator,3)
        np.maximum(bloco,mn[y:y1,None,:,None,:],out=bloco)
        np.minimum(bloco,mx[y:y1,None,:,None,:],out=bloco)


def _limitar_contornos(out, base, fator, linhas=64):
    """Limita o Lanczos ao intervalo das quatro amostras adjacentes.

    A coordenada de cada amostra segue a convenção de centro de pixel
    do resize do OpenCV. Nas regiões constantes o intervalo é zero;
    numa transição real a interpolação permanece livre dentro do intervalo.
    A função não promete reconstrução do sinal óptico original.
    """
    h,w=base.shape[:2]
    H,W=out.shape[:2]
    if (H,W)!=(h*fator,w*fator):
        raise ValueError("escala de contornos incompatível")
    x=(np.arange(W,dtype=np.float64)+0.5)/fator-0.5
    xi=np.floor(x).astype(np.intp)
    x0=np.clip(xi,0,w-1)
    x1=np.clip(xi+1,0,w-1)
    alterados=0
    for y in range(0,H,linhas):
        y1=min(H,y+linhas)
        yy=(np.arange(y,y1,dtype=np.float64)+0.5)/fator-0.5
        yi=np.floor(yy).astype(np.intp)
        ya=np.clip(yi,0,h-1)
        yb=np.clip(yi+1,0,h-1)
        a=base[ya[:,None],x0[None,:]]
        b=base[ya[:,None],x1[None,:]]
        c=base[yb[:,None],x0[None,:]]
        d=base[yb[:,None],x1[None,:]]
        lo=np.minimum(np.minimum(a,b),np.minimum(c,d))
        hi=np.maximum(np.maximum(a,b),np.maximum(c,d))
        faixa=out[y:y1]
        alterados+=int(np.any((faixa<lo)|(faixa>hi),axis=2).sum())
        np.maximum(faixa,lo,out=faixa)
        np.minimum(faixa,hi,out=faixa)
    return alterados
