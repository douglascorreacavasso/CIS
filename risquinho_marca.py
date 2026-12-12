# -*- coding: utf-8 -*-
"""RISQUINHO DA MARCA D'ÁGUA (rodada 10, Claude/Opus, 06/12/2026). Trabalho do Claude nesta conversa: não é aprendizado
autônomo do CIS nem do Nerael. Só numpy/OpenCV; nenhum modelo de IA.

O doug vê, depois de tirar a marca, um traço fino que segue o contorno da forma (escuro/negativo ou claro). Medido na
prova comum (regua_doug_marca.risquinho, com o original), a maior parte do risquinho que dá para corrigir sem gabarito vem
do JPEG da foto que chega (as fotos da internet são JPEG):
  1. COR (só marca sem cor própria: branca/cinza/preta): o JPEG 4:2:0 guarda a cor (Cr/Cb) na METADE da resolução; na borda da marca a cor fica borrada em 2 px.
     Desfazer a camada com o alfa nítido amplifica esse borrão por 1/(1 - a) e pinta um contorno colorido/escuro.
     Conta certa: a cor é desfeita com o alfa que passou pelo MESMO caminho da cor do JPEG (média 2x2 e volta);
     a luz (Y) continua com o alfa nítido.
  2. LUZ: o "anel" do JPEG (ruído de quantização perto da borda forte da marca) também é amplificado por 1/(1 - a).
     Projeção no conjunto do JPEG observado (POCS: Zakhor 1992; Yang, Galatsanos e Katsaggelos 1993/1995): a tabela
     de quantização é estimada da própria foto (Fan e de Queiroz 2003); alisa-se a foto desfeita perto da marca, refaz-se
     a camada e leva-se cada bloco 8x8 de volta para dentro da caixa de quantização dos coeficientes que a foto tem.
     Assim só sai o que o JPEG não pode ter guardado; o detalhe que está nos dados fica.
Foto que não é JPEG (sem tabela de quantização achada) ou foto redimensionada (grade perdida) não muda nada; foto com a
grade do JPEG fora do canto (0, 0) também não: foi recortada depois do JPEG e a marca pode ter sido posta depois dele
(trava medida: o cenário 950155 da prova comum, marca posta sobre um recorte de foto JPEG, caía 0,87 -> 0,78 sem ela).

  acabar(I, R)  -> (R corrigido, info)   info: px (pixels mexidos), mapa (onde mexeu, para a tela/galeria), jpeg, q
Ligado no fim do carimbo.tirar (chave carimbo.CONF['risquinho10'])."""
import numpy as np
import cv2

CONF = dict(amin=0.02, anel=4, voltas=3, bil_d=5, bil_cor=25.0, bil_esp=1.5, folga=1.0, cor=True, luz=True, lim=2.0,
            q_lim=0.15, qmax=80, cor_tol=3.0)


# ------------------------------------------------------------------ JPEG: DCT 8x8, tabela, projeção
def _matriz_dct():
    C = np.zeros((8, 8), np.float64)
    for k in range(8):
        for n in range(8):
            C[k, n] = (np.sqrt(1 / 8) if k == 0 else np.sqrt(2 / 8)) * np.cos(np.pi * (2 * n + 1) * k / 16)
    return C.astype(np.float32)


DCT = _matriz_dct()


def blocos(Y, oy=0, ox=0):
    """Y (H, W) -> coeficientes (by, bx, 8, 8) dos blocos inteiros a partir de (oy, ox)."""
    H, W = Y.shape
    by, bx = (H - oy) // 8, (W - ox) // 8
    X = Y[oy:oy + 8 * by, ox:ox + 8 * bx].reshape(by, 8, bx, 8).transpose(0, 2, 1, 3)
    return DCT @ X @ DCT.T


def de_blocos(Cf, Y, oy=0, ox=0):
    by, bx = Cf.shape[:2]
    X = (DCT.T @ Cf @ DCT).transpose(0, 2, 1, 3).reshape(by * 8, bx * 8)
    out = Y.copy()
    out[oy:oy + 8 * by, ox:ox + 8 * bx] = X
    return out


def _agrupa(v, q, nmin=20):
    """Quanto os coeficientes |v| > q/2 ficam colados em múltiplos de q: média de cos(2·pi·v/q) (1 = colados, 0 = soltos)."""
    w = v[np.abs(v) > 0.5 * q]
    if w.size < nmin:
        return None
    return float(np.cos(2 * np.pi * w / q).mean())


def estimar_q(Y, qmax=80, lim=0.15):
    """Tabela de quantização da luz (8x8; 0 = desconhecida) e o deslocamento da grade 8x8. (None, desl) = não é JPEG."""
    Yf = Y.astype(np.float32) - 128.0
    nota = {}
    for oy in range(8):
        for ox in range(8):
            Cf = blocos(Yf, oy, ox)
            t = 0.0
            for (i, j) in ((0, 1), (1, 0), (1, 1)):
                v = Cf[..., i, j].ravel()
                t += max([x for x in (_agrupa(v, q) for q in range(3, 13)) if x is not None] or [0.0])
            nota[(oy, ox)] = t
    melhor = max(nota, key=nota.get)
    Cf = blocos(Yf, *melhor)
    Q = np.zeros((8, 8), np.float32)
    for i in range(8):
        for j in range(8):
            v = Cf[..., i, j].ravel()
            sc = {q: _agrupa(v, q) for q in range(2, qmax + 1)}
            sc = {q: x for q, x in sc.items() if x is not None}
            if not sc:
                continue
            mx = max(sc.values())
            if mx < lim or mx < float(np.median(list(sc.values()))) + 0.12:
                continue
            Q[i, j] = max(q for q, x in sc.items() if x >= 0.7 * mx)
    if (Q[:2, :2] > 1).sum() < 3:
        return None, melhor
    if Q[0, 0] > 3 * max(Q[0, 1], Q[1, 0]):        # o DC às vezes engana (fundo liso): fica sem trava
        Q[0, 0] = 0
    return Q, melhor


def projetar(Yc, Yobs, Q, off, folga=0.0):
    """Leva Yc (estimativa do que foi comprimido) ao conjunto que dá os mesmos coeficientes quantizados de Yobs."""
    A = blocos(Yc.astype(np.float32) - 128.0, *off)
    B = blocos(Yobs.astype(np.float32) - 128.0, *off)
    Qb = Q[None, None]
    n = np.round(B / np.maximum(Qb, 1))
    lo = np.where(Qb > 0, (n - 0.5) * Qb - folga, -1e9)
    hi = np.where(Qb > 0, (n + 0.5) * Qb + folga, 1e9)
    return de_blocos(np.clip(A, lo, hi), Yc.astype(np.float32) - 128.0, *off) + 128.0


def _ida_volta(X):
    """O caminho da cor no JPEG 4:2:0: média 2x2 e volta (interpolação)."""
    H, W = X.shape[:2]
    H2, W2 = (H + 1) // 2 * 2, (W + 1) // 2 * 2
    Xp = cv2.copyMakeBorder(X, 0, H2 - H, 0, W2 - W, cv2.BORDER_REPLICATE)
    d = cv2.resize(Xp, (W2 // 2, H2 // 2), interpolation=cv2.INTER_AREA)
    return cv2.resize(d, (W2, H2), interpolation=cv2.INTER_LINEAR)[:H, :W]


def marca_sem_cor(YI, YR, a, tol=3.0):
    """A marca é branca/cinza/preta (sem cor própria)? Com marca sem cor, a cor da foto com marca é a da foto limpa
    vezes (1 - a): Cr_I - 128 = (1 - a)(Cr_R - 128). Marca colorida (logo azul...) não fecha essa conta: aí a cor fica
    como o carimbo deixou (o 900261 da prova antiga, estrela azul, voltava inteira sem esta trava)."""
    m = a > 0.15
    if m.sum() < 20:
        return False
    e = []
    for c in (1, 2):
        e.append(np.abs((YI[..., c] - 128.0) - (1 - a) * (YR[..., c] - 128.0))[m])
    return float(np.median(np.concatenate(e))) <= tol


def alfa_usado(YI, YR):
    """Alfa que a remoção usou em cada pixel, pela luz (marca clara: cor 255; escura: 0)."""
    D = YI - YR
    clara = float(D.sum()) >= 0
    Wv = 255.0 if clara else 0.0
    den = Wv - YR
    den = np.maximum(den, 6.0) if clara else np.minimum(den, -6.0)
    return np.clip(D / den, 0, 0.95).astype(np.float32), Wv


# ------------------------------------------------------------------ acabamento
def acabar(I, R, conf=None):
    cf = dict(CONF, **(conf or {}))
    nada = dict(px=0, mapa=None, jpeg=False, q=None)
    if I is None or R is None or I.shape != R.shape or I.ndim != 3 or min(I.shape[:2]) < 32:
        return R, nada
    YI = cv2.cvtColor(I, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    YR = cv2.cvtColor(R, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    a, Wv = alfa_usado(YI[..., 0], YR[..., 0])
    if not (a > cf["amin"]).any():
        return R, nada
    Q, off = estimar_q(YI[..., 0], cf["qmax"], cf["q_lim"])
    if Q is None:
        return R, nada
    if cf.get("so_grade_zero", True) and tuple(off) != (0, 0):
        # grade do JPEG fora do canto (0, 0): a foto foi recortada depois do JPEG, e a marca pode ter vindo depois dele
        return R, dict(nada, grade=[int(off[0]), int(off[1])], jpeg_fora_do_canto=True)
    out = YR.copy()
    neutra = marca_sem_cor(YI, YR, a, cf["cor_tol"])
    if cf["cor"] and neutra:                        # 1. cor desfeita com o alfa pelo caminho da cor do JPEG
        a_s = np.clip(_ida_volta(a), 0, 0.95)
        for c in (1, 2):
            nova = 128.0 + (YI[..., c] - 128.0) / (1 - a_s)
            out[..., c] = np.where(a_s > 0.5 * cf["amin"], nova, YR[..., c])
    if cf["luz"]:                                   # 2. luz: alisar + refazer a camada + projetar no JPEG observado
        k = 2 * int(cf["anel"]) + 1
        perto = cv2.dilate((a > cf["amin"]).astype(np.uint8), np.ones((k, k), np.uint8)) > 0
        Y = out[..., 0].copy()
        for _ in range(int(cf["voltas"])):
            S = cv2.bilateralFilter(Y, int(cf["bil_d"]), float(cf["bil_cor"]), float(cf["bil_esp"]))
            S = np.where(perto, S, Y)
            P = projetar(a * Wv + (1 - a) * S, YI[..., 0], Q, off, cf["folga"])
            Y = np.where(perto, (P - a * Wv) / (1 - a), Y)
        out[..., 0] = Y
    R2 = cv2.cvtColor(np.clip(out + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)
    mud = (R2.astype(np.float32) - R.astype(np.float32)).mean(2)
    P = np.abs(mud) > cf["lim"]
    return R2, dict(px=int(P.sum()), mapa=np.where(P, mud, 0).astype(np.float32), jpeg=True, marca_sem_cor=bool(neutra),
                    q=[int(v) for v in Q[:2, :4].ravel()], grade=[int(off[0]), int(off[1])])


def mapa_img(R, mapa):
    """Imagem para a tela/galeria: a foto apagada e, por cima, onde o acabamento mexeu (vermelho = ficou mais claro,
    azul = ficou mais escuro)."""
    v = (R.astype(np.float32) * 0.45).astype(np.uint8)
    if mapa is None:
        return v
    d = np.clip(np.abs(mapa) * 12, 0, 255)
    sob = mapa > 0
    v[..., 2] = np.where(sob, np.maximum(v[..., 2], d), v[..., 2]).astype(np.uint8)
    v[..., 0] = np.where(~sob & (mapa != 0), np.maximum(v[..., 0], d), v[..., 0]).astype(np.uint8)
    v[..., 1] = np.where(mapa != 0, np.maximum(v[..., 1], d * 0.35), v[..., 1]).astype(np.uint8)
    return v
