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


def melhorar(img, fator=2, proteger=None):
    if not isinstance(img, np.ndarray) or img.dtype != np.uint8 or img.ndim != 3 or img.shape[2] != 3 or not img.size:
        raise ValueError("imagem inválida")
    if isinstance(fator, bool) or fator not in (1, 2, 4):
        raise ValueError("fator deve ser 1, 2 ou 4")
    h, w = img.shape[:2]
    if max(h, w)*fator > MAX_LADO or h*w*fator*fator > MAX_PIXELS:
        raise ValueError("ampliação excede limite de dimensões; selecione um fator menor")
    if proteger is None:
        prot = np.zeros((h, w), bool)
    else:
        if proteger.shape != (h, w):
            raise ValueError("máscara de proteção incompatível")
        prot = proteger > 0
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
    base[isolado] = med[isolado]
    # Lanczos com contenção de overshoot nas vizinhanças: evita novos halos.
    if fator == 1:
        out = base
    else:
        size = (w*fator, h*fator)
        out = cv2.resize(base, size, interpolation=cv2.INTER_LANCZOS4)
        ker3 = np.ones((3,3), np.uint8)
        mn = cv2.resize(cv2.erode(base, ker3), size, interpolation=cv2.INTER_NEAREST)
        mx = cv2.resize(cv2.dilate(base, ker3), size, interpolation=cv2.INTER_NEAREST)
        np.maximum(out,mn,out=out); np.minimum(out,mx,out=out)
        if prot.any():
            # Proteção refere-se às correções em resolução original; na saída
            # ampliada as áreas protegidas usam somente interpolação da entrada.
            p = cv2.resize(cv2.dilate(prot.astype(np.uint8),np.ones((9,9),np.uint8)), size, interpolation=cv2.INTER_NEAREST)>0
            ref = cv2.resize(img,size,interpolation=cv2.INTER_LANCZOS4)
            out[p] = ref[p]
    return out, dict(fator=fator, largura=w*fator, altura=h*fator,
                     pixels_isolados_corrigidos=int(isolado.sum()),
                     metodo="Lanczos com contenção de halos" if fator>1 else "correção de impulsos isolados",
                     detalhe_optico_recuperado=False)
