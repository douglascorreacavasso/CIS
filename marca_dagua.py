# -*- coding: utf-8 -*-
"""REMOÇÃO DE MARCA D'ÁGUA E LOGOTIPO (12/11, Douglas).

Como funciona (sem borrar):
  1. ESCANEAR: a pessoa passa o pincel por cima da marca. Dentro da pincelada, cada pixel é comparado com o fundo
     estimado em volta; o que "sobra" (mais claro, mais escuro ou de outra cor) vira o mapa da marca. As partes soltas
     são classificadas em letras (texto) ou símbolo, e a pessoa pode desligar as que não são marca.
  2. TIRAR A CAMADA: uma marca d'água é quase sempre uma camada semitransparente:  I = a·W + (1 - a)·J
     (I = foto marcada, W = cor da marca, a = opacidade, J = foto original). Achando W e a, a foto original sai
     de volta pela conta  J = (I - a·W) / (1 - a)  ⇒ a textura de baixo é RECUPERADA, não inventada nem borrada.
     a e W saem por mínimos quadrados e são conferidos pela borda da marca (com o valor certo, a borda some).
  3. PARTÍCULAS: onde a marca é quase opaca (a > 0,85) não sobrou nada da foto; ali o buraco é preenchido com a cor
     suave dos vizinhos + a textura fina ("partículas") copiada em espelho do lado de fora da borda.
  4. REPETIÇÕES: a mesma marca (inteira ou em parte) é procurada no resto da imagem e nas outras fotos da galeria
     (na mesma posição primeiro, depois na foto toda, em escalas de 75% a 133%). Com 3+ fotos, a forma da marca é
     tirada pela MEDIANA das fotos alinhadas (o que muda de foto para foto é a foto; o que fica é a marca).
"""
import base64
import json
import os
import time

import cv2
import numpy as np

A_MAX = 0.86            # acima disso a foto de baixo está perdida: preenche com partículas
CONF_ESC = dict(orto=1.0, histerese=0.55, otsu=0.7, esqueleto=0.0)


# ------------------------------------------------------------------ utilidades
def _lum(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)


def _ker(r):
    r = max(1, int(r))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def _fundo(img, buraco, raio=5):
    """Fundo suave estimado por fora do buraco (só para medir; o resultado final não usa isto como foto)."""
    return cv2.inpaint(img, buraco, raio, cv2.INPAINT_TELEA).astype(np.float32)


def png_b64(im):
    ok, b = cv2.imencode(".png", im)
    return "data:image/png;base64," + base64.b64encode(b.tobytes()).decode()


def ler_b64(s, flag=cv2.IMREAD_COLOR):
    s = str(s or "").split(",", 1)[-1]
    if not s:
        return None
    return cv2.imdecode(np.frombuffer(base64.b64decode(s), np.uint8), flag)


# ------------------------------------------------------------------ 1. escanear
def _mapa_a(img, regiao, W=None):
    """Quanto de 'marca' cada pixel tem (0..1), dentro da região, e a cor provável da marca."""
    I = img.astype(np.float32)
    B = _fundo(img, cv2.dilate(regiao, _ker(2)))
    R = I - B
    dentro = regiao > 0
    if not dentro.any():
        return np.zeros(img.shape[:2], np.float32), np.array([255, 255, 255], np.float32), B
    dl = R[dentro].mean(1)
    forte = np.abs(dl) >= np.percentile(np.abs(dl), 85)
    sinal = np.sign(np.median(dl[forte])) if forte.any() else 1.0
    if W is None:
        W = np.full(3, 255.0 if sinal >= 0 else 0.0, np.float32)
        # marca colorida: se o resíduo forte tem cor (não é cinza), usa a cor dos pixels mais marcados
        Rf = R[dentro][forte]
        if len(Rf) > 20:
            cor = Rf.mean(0)
            if np.ptp(cor) > 0.35 * max(1.0, np.abs(cor).max()):
                W = np.clip(np.median(I[dentro][forte], 0) + cor * 0.6, 0, 255).astype(np.float32)
    D = W[None, None, :] - B
    dd = np.maximum((D * D).sum(2), 900.0)
    a = (R * D).sum(2) / dd
    # o que não aponta para a cor da marca é textura da foto, não marca: desconta
    orto = np.sqrt(np.maximum((R * R).sum(2) - a * a * dd, 0) / dd)
    a = np.clip(a - CONF_ESC["orto"] * orto, 0, 1) * dentro
    return a.astype(np.float32), np.asarray(W, np.float32), B


def esqueleto(M):
    """Linha central de 1 pixel de cada traço (afinamento de Zhang-Suen; usa o do OpenCV se tiver)."""
    b = (M > 0).astype(np.uint8)
    try:
        return cv2.ximgproc.thinning(b * 255) > 0
    except Exception:
        pass
    img = b.copy()
    while True:
        mudou = False
        for passo in (0, 1):
            P = np.pad(img, 1)
            p2, p3, p4 = P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:]
            p5, p6, p7 = P[2:, 2:], P[2:, 1:-1], P[2:, :-2]
            p8, p9 = P[1:-1, :-2], P[:-2, :-2]
            viz = [p2, p3, p4, p5, p6, p7, p8, p9]
            Bn = sum(v.astype(np.int32) for v in viz)
            An = sum(((viz[i] == 0) & (viz[(i + 1) % 8] == 1)).astype(np.int32) for i in range(8))
            if passo == 0:
                c = (p2 * p4 * p6 == 0) & (p4 * p6 * p8 == 0)
            else:
                c = (p2 * p4 * p8 == 0) & (p2 * p6 * p8 == 0)
            tira = (img == 1) & (Bn >= 2) & (Bn <= 6) & (An == 1) & c
            if tira.any():
                img[tira] = 0
                mudou = True
        if not mudou:
            return img > 0


def forma_pelo_esqueleto(M, folga=1.0):
    """Forma ideal do traço (0..1): a distância de cada pixel até a linha central, comparada com a espessura do traço
    naquele trecho. Dá a borda antisserrilhada certa (pixel meio coberto = meia marca), sem depender do ruído da foto."""
    sk = esqueleto(M)
    if sk.sum() < 5:
        return None
    dM = cv2.distanceTransform((M > 0).astype(np.uint8), cv2.DIST_L2, 5)
    nsk = (~sk).astype(np.uint8)
    d, lab = cv2.distanceTransformWithLabels(nsk, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(sk)
    raio = np.zeros(lab.max() + 1, np.float32)
    raio[lab[ys, xs]] = dM[ys, xs]
    r = raio[lab]
    m = np.clip(r + 0.5 * folga - d, 0, 1).astype(np.float32)
    m[d > r + 2.5] = 0
    return np.maximum(m, (M > 0) & (d <= r))


def _pelo_esqueleto(M, am, regiao, t_baixo):
    """Pixels espalhados: acha a linha central de cada traço, mede a espessura típica e refaz o traço inteiro
    a partir dela. Entra o que está no traço refeito e tem um mínimo de marca (preenche falhas no meio da letra)."""
    sk = esqueleto(M)
    if sk.sum() < 5:
        return M
    dist = cv2.distanceTransform((M > 0).astype(np.uint8), cv2.DIST_L2, 3)
    r = float(np.median(dist[sk]))
    ideal = np.zeros_like(M)
    ideal[sk] = 255
    ideal = cv2.dilate(ideal, _ker(max(1, int(round(r)))))
    novo = (ideal > 0) & (regiao > 0) & (am > t_baixo)
    return (((M > 0) | novo) * 255).astype(np.uint8)


def escanear(img, pincel, desligadas=()):
    """pincel: máscara uint8 (255 = pincelado). Devolve mapa da marca, partes (letras/símbolos) e tipo geral."""
    regiao = (pincel > 0).astype(np.uint8) * 255
    if not regiao.any():
        return dict(mascara=np.zeros(img.shape[:2], np.uint8), partes=[], tipo="nada", cor=[255, 255, 255])
    a, W, B = _mapa_a(img, regiao)
    am = cv2.GaussianBlur(a, (0, 0), 0.6)
    v = (am[regiao > 0] * 255).astype(np.uint8)
    if v.max() < 8:
        return dict(mascara=np.zeros(img.shape[:2], np.uint8), partes=[], tipo="nada", cor=W.tolist())
    t, _ = cv2.threshold(v.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    t = max(t / 255.0 * CONF_ESC["otsu"], 0.045)
    forte = ((am > t) & (regiao > 0)).astype(np.uint8) * 255
    # histerese: pixel mais fraco entra se encostar num forte (borda antisserrilhada, parte mais apagada)
    fraco = ((am > t * CONF_ESC["histerese"]) & (regiao > 0)).astype(np.uint8) * 255
    nf, labf = cv2.connectedComponents(fraco, connectivity=8)
    vivos = np.unique(labf[forte > 0])
    M = (np.isin(labf, vivos[vivos > 0]) * 255).astype(np.uint8)
    M = cv2.morphologyEx(M, cv2.MORPH_CLOSE, _ker(1))
    if CONF_ESC["esqueleto"] > 0 and M.any():
        M = _pelo_esqueleto(M, am, regiao, t * CONF_ESC["esqueleto"])
    # O fechamento morfológico pode preencher lacunas excluídas pelo usuário.
    # Reaplicar a seleção antes de medir/rotular componentes.
    M = cv2.bitwise_and(M, regiao)
    n, lab, st, cen = cv2.connectedComponentsWithStats(M, 8)
    comps = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 4]
    areas = np.array([st[i, cv2.CC_STAT_AREA] for i in comps]) if comps else np.array([0])
    alts = np.array([st[i, cv2.CC_STAT_HEIGHT] for i in comps]) if comps else np.array([0])
    # letras: partes com altura parecida (a altura "típica" é a mediana pesada pela área) e em linha
    if comps:
        ordem = np.argsort(alts)
        acum = np.cumsum(areas[ordem])
        h_tip = float(alts[ordem][np.searchsorted(acum, acum[-1] / 2)])
    else:
        h_tip = 0
    parecidas = [i for i in comps if 0.55 * h_tip <= st[i, cv2.CC_STAT_HEIGHT] <= 1.45 * h_tip and st[i, cv2.CC_STAT_WIDTH] <= 2.2 * h_tip]
    letras = set()
    if len(parecidas) >= 3:
        cy = np.array([cen[i][1] for i in parecidas])
        for i, c in zip(parecidas, cy):
            if (np.abs(cy - c) <= 0.6 * h_tip).sum() >= 3:      # pelo menos 3 na mesma linha
                letras.add(i)
    # pedacinho de letra (pingo do i, acento) perto de letras também é letra
    for i in comps:
        if i not in letras and letras and st[i, cv2.CC_STAT_HEIGHT] < 0.55 * h_tip:
            if min(abs(cen[i][0] - cen[j][0]) + abs(cen[i][1] - cen[j][1]) for j in letras) < 1.5 * h_tip:
                letras.add(i)
    partes, final = [], np.zeros_like(M)
    desl = set(int(x) for x in desligadas or ())
    for i in comps:
        x, y, w, h, ar = [int(q) for q in st[i]]
        tipo = "letra" if i in letras else "símbolo"
        partes.append(dict(id=int(i), tipo=tipo, caixa=[x, y, w, h], area=ar, ligada=int(i) not in desl))
        if int(i) not in desl:
            final[lab == i] = 255
    tem_l = any(p["tipo"] == "letra" for p in partes)
    tem_s = any(p["tipo"] == "símbolo" for p in partes)
    tipo = "texto + símbolo" if tem_l and tem_s else "texto" if tem_l else "símbolo" if tem_s else "nada"
    return dict(mascara=final, rotulos=lab, partes=partes, tipo=tipo, cor=[float(q) for q in W],
                opacidade_vista=float(np.percentile(a[final > 0], 90)) if final.any() else 0.0)


def camada_previa(img, esc):
    """Imagem para a tela: marca em vermelho por cima da foto (parte desligada em cinza tracejado)."""
    out = (img.astype(np.float32) * 0.55).astype(np.uint8)
    lab = esc.get("rotulos")
    for p in esc["partes"]:
        m = lab == p["id"]
        out[m] = (40, 40, 235) if p["ligada"] and p["tipo"] == "letra" else (30, 140, 255) if p["ligada"] else (150, 150, 150)
    return out


# ------------------------------------------------------------------ 3. partículas
def preencher(img, buraco):
    """Fecha o buraco com a cor suave dos vizinhos + textura fina copiada em espelho de fora da borda."""
    if not buraco.any():
        return img.copy()
    base = cv2.inpaint(img, buraco, 4, cv2.INPAINT_TELEA).astype(np.float32)
    I = img.astype(np.float32)
    fino = I - cv2.GaussianBlur(I, (0, 0), 1.6)
    conhecido = (buraco == 0).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels(buraco, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(conhecido)
    tabela = np.zeros((lab.max() + 1, 2), np.int32)
    tabela[lab[ys, xs]] = np.stack([ys, xs], 1)
    hy, hx = np.nonzero(buraco)
    q = tabela[lab[hy, hx]]
    my, mx = 2 * q[:, 0] - hy, 2 * q[:, 1] - hx            # espelho do ponto pela borda mais próxima
    H, W_ = buraco.shape
    ok = (my >= 0) & (my < H) & (mx >= 0) & (mx < W_)
    my, mx = np.where(ok, my, q[:, 0]), np.where(ok, mx, q[:, 1])
    ok2 = buraco[my, mx] == 0
    my, mx = np.where(ok2, my, q[:, 0]), np.where(ok2, mx, q[:, 1])
    out = I.copy()
    out[hy, hx] = base[hy, hx] + CONF.get("hf", 0.6) * fino[my, mx]
    return np.clip(out, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ 2. tirar a camada
def _degrau(J, m, faixa):
    """Quanto ainda sobra de 'degrau' na borda da marca (0 = borda sumiu)."""
    L = cv2.GaussianBlur(np.asarray(J, np.float32).mean(2), (0, 0), 0.8)
    gx, gy = cv2.Sobel(L, cv2.CV_32F, 1, 0), cv2.Sobel(L, cv2.CV_32F, 0, 1)
    mx, my = cv2.Sobel(m, cv2.CV_32F, 1, 0), cv2.Sobel(m, cv2.CV_32F, 0, 1)
    d = (gx * mx + gy * my)[faixa]
    n = np.sqrt((mx * mx + my * my)[faixa]).sum() + 1e-6
    return float(d.sum() / n)


CONF = dict(geo=0, grade=True, borda_fina=True, fora_faixa=False, halo=False, passes=1, borda_px=1, miolo_px=1, hf=0.6, anel=2.5)


def _uma_camada(img, M, cor=None, a_max=A_MAX, sinal=0):
    I = img.astype(np.float32)
    reg = cv2.dilate(M, _ker(2))
    sel = reg > 0
    B = _fundo(img, cv2.dilate(M, _ker(3)))
    bin_ = cv2.GaussianBlur((M > 0).astype(np.float32), (0, 0), 0.7)
    cands = []
    if cor is not None:
        cands.append(np.asarray(cor, np.float32))
    cands += [np.full(3, 255.0, np.float32), np.zeros(3, np.float32)]
    if sinal:
        cands = [np.full(3, 255.0 if sinal > 0 else 0.0, np.float32)]
    # cor livre (marca colorida): resolve a·W e a juntos por mínimos quadrados em escala suave
    Ib, Bb = cv2.GaussianBlur(I, (0, 0), 1.2)[sel], cv2.GaussianBlur(B, (0, 0), 1.2)[sel]
    mb = cv2.GaussianBlur(bin_, (0, 0), 1.2)[sel]
    if not sinal and len(mb) > 30 and np.ptp(Bb, 0).max() > 25:
        Amat = np.zeros((len(mb) * 3, 4), np.float32)
        y = (Ib - Bb).reshape(-1)
        for c in range(3):
            Amat[c::3, c] = mb
            Amat[c::3, 3] = -mb * Bb[:, c]
        sol = np.linalg.lstsq(Amat, y, rcond=None)[0]
        if 0.03 < sol[3] < 0.97:
            cands.append(np.clip(sol[:3] / sol[3], 0, 255).astype(np.float32))
    faixa = (cv2.dilate(M, _ker(2)) > 0) & (cv2.erode(M, _ker(1)) == 0)
    Rs = cv2.GaussianBlur(I - B, (0, 0), 1.5)
    melhor = None
    for W in cands:
        D = W[None, None, :] - B
        Ds = cv2.GaussianBlur(bin_[..., None] * D, (0, 0), 1.5)
        s0 = float((Rs * Ds)[sel].sum() / max((Ds * Ds)[sel].sum(), 1e-6))
        if not (0.01 < s0 < 1.1):
            continue
        s0 = min(s0, 0.97)

        def J_de(s, m=bin_):
            A = np.clip(s * m, 0, 0.97)[..., None]
            return (I - A * W) / (1 - A)
        if CONF["grade"]:
            grade = np.clip(s0 * np.linspace(0.85, 1.15, 7), 0.01, 0.97)
            notas = [abs(_degrau(J_de(q), bin_, faixa)) for q in grade]
            k = int(np.argmin(notas)); s, nota = float(grade[k]), notas[k]
        else:
            s, nota = s0, abs(_degrau(J_de(s0), bin_, faixa))
        if melhor is None or nota < melhor[0]:
            melhor = (nota, s, W, D)
    if melhor is None:
        return None
    nota, s, W, D = melhor
    m = bin_
    if CONF["borda_fina"]:
        # borda antisserrilhada: a forma exata de cada pixel da borda sai da própria foto (a/s), o miolo fica 1
        a = np.clip(((I - B) * D).sum(2) / np.maximum((D * D).sum(2), 900.0), 0, 1)
        # (a borda vai até borda_px além do que o escaneamento achou: ali a forma vem da própria foto, a/s)
        miolo = (cv2.erode(M, _ker(CONF["miolo_px"])) > 0) if CONF["miolo_px"] else (M > 0)
        borda = (cv2.dilate(M, _ker(CONF["borda_px"])) > 0) & ~miolo
        m = np.where(miolo, 1.0, np.where(borda, np.clip(a / max(s, 1e-3), 0, 1), 0)).astype(np.float32)
        if CONF["geo"]:
            mg = forma_pelo_esqueleto(M)
            if mg is not None:
                m = mg if CONF["geo"] == 1 else np.maximum(m, mg) if CONF["geo"] == 2 else 0.5 * (m + mg)
    A = np.clip(s * m, 0, 0.97)[..., None]
    J = (I - A * W) / (1 - A)
    reg = cv2.dilate(M, _ker(max(2, CONF["borda_px"] + 1)))
    perd = A[..., 0] > a_max
    if CONF["fora_faixa"]:
        perd |= ((J < -12) | (J > 267)).any(2) & (A[..., 0] > 0.2)
    perd = perd.astype(np.uint8) * 255
    if perd.any():
        perd = cv2.dilate(perd, _ker(1)) & reg
    Ju = np.clip(J, 0, 255).astype(np.uint8)
    if CONF["halo"] and abs(_degrau(J, m, faixa)) > 6:
        perd |= (((cv2.dilate(M, _ker(1)) > 0) & (cv2.erode(M, _ker(1)) == 0)) * 255).astype(np.uint8)
    if perd.any():
        Ju = preencher(Ju, perd)
    return Ju, dict(opacidade=round(s, 3), cor=[round(float(q)) for q in W],
                    perdidos=round(float((perd > 0).sum()) / max(1, (M > 0).sum()), 3), modo="camada" if s < a_max else "preenchido",
                    _perd=perd)


def tirar_camada(img, M, cor=None, a_max=A_MAX, regiao=None):
    """M: máscara da marca (uint8). Devolve (foto limpa, info).
    Marca com contorno/sombra (uma camada clara e outra escura): depois da 1ª passada, o que sobrou na mesma região
    é escaneado de novo (o sinal é decidido sozinho) e sai numa 2ª camada."""
    if not M.any():
        return img.copy(), dict(opacidade=0.0, cor=[255, 255, 255], perdidos=0.0, camadas=0)
    r = _uma_camada(img, M, cor, a_max)
    if r is None:
        return preencher(img, cv2.dilate(M, _ker(1))), dict(opacidade=1.0, cor=[255, 255, 255], perdidos=1.0, modo="preenchido", camadas=0)
    J, info = r
    info.pop("_perd", None)
    info["camadas"] = 1
    # 2ª camada (contorno/sombra): só no anel em volta da marca, com o sinal contrário da 1ª,
    # e só se o anel tem marca de verdade (bem mais forte que a textura um pouco mais longe)
    for _ in range(CONF["passes"] - 1):
        anel = (cv2.dilate(M, _ker(3)) > 0) & (M == 0)
        longe = (cv2.dilate(M, _ker(9)) > 0) & (cv2.dilate(M, _ker(5)) == 0)
        if regiao is not None:
            anel &= cv2.dilate(regiao, _ker(2)) > 0
        if anel.sum() < 10 or longe.sum() < 10:
            break
        sinal = -1 if np.mean(info["cor"]) >= 128 else 1
        W2 = np.full(3, 255.0 if sinal > 0 else 0.0, np.float32)
        a2, _, _ = _mapa_a(J, ((anel | longe) * 255).astype(np.uint8), W2)
        if a2[anel].mean() < CONF["anel"] * max(a2[longe].mean(), 0.004) or a2[anel].mean() < 0.03:
            break
        esc2 = escanear(J, (anel * 255).astype(np.uint8))
        M2 = esc2["mascara"]
        if M2.sum() < 0.05 * M.sum():
            break
        r2 = _uma_camada(J, M2, W2, a_max, sinal=sinal)
        if r2 is None:
            break
        J, i2 = r2
        i2.pop("_perd", None)
        info["camadas"] += 1
        info["segunda"] = dict(opacidade=i2["opacidade"], cor=i2["cor"])
    return J, info


# ------------------------------------------------------------------ 4. repetições
def _brilho_fino(img, cor_clara=True, r=None):
    """Estruturas finas mais claras (ou mais escuras) que o entorno: assinatura da marca para procurar cópias."""
    L = _lum(img)
    k = _ker(r or 7)
    t = L - cv2.morphologyEx(L, cv2.MORPH_OPEN, k) if cor_clara else cv2.morphologyEx(L, cv2.MORPH_CLOSE, k) - L
    return cv2.GaussianBlur(t, (0, 0), 0.8)


def modelo_da_marca(img, M, cor):
    ys, xs = np.nonzero(M)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    clara = float(np.mean(cor)) >= 128
    alt = y1 - y0
    # espessura do traço → raio do "chapéu" que realça estruturas finas do tamanho da marca
    per = sum(len(c) for c in cv2.findContours(M, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]) + 1
    traco = 2.0 * (M > 0).sum() / per
    r = int(max(3, min(25, round(traco * 1.6 + 1))))
    m = 6
    yy0, yy1, xx0, xx1 = max(0, y0 - m), min(img.shape[0], y1 + m), max(0, x0 - m), min(img.shape[1], x1 + m)
    # modelo = a FORMA da marca (limpa, sem a foto de fundo), suavizada como a marca aparece na foto
    T = cv2.GaussianBlur((M[yy0:yy1, xx0:xx1] > 0).astype(np.float32), (0, 0), 0.9)
    H, W = img.shape[:2]
    return dict(T=T, M=M[yy0:yy1, xx0:xx1].copy(), caixa=[int(xx0), int(yy0), int(xx1 - xx0), int(yy1 - yy0)],
                rel=[(xx0 + xx1) / 2 / W, (yy0 + yy1) / 2 / H], larg_img=W, clara=clara, cor=list(map(float, cor)), r=r)


def procurar(img, mod, limiar=0.45, escalas=(0.75, 0.87, 1.0, 1.15, 1.33), excluir=None, perto=None):
    """Acha cópias da marca (inteiras ou em parte). Devolve [(x, y, esc, nota)]."""
    H, W = img.shape[:2]
    fator = W / float(mod["larg_img"])
    F = _brilho_fino(img, mod["clara"], r=max(3, int(mod["r"] * fator)))
    achados = []
    for e in escalas:
        e2 = e * fator
        T = cv2.resize(mod["T"], None, fx=e2, fy=e2, interpolation=cv2.INTER_AREA if e2 < 1 else cv2.INTER_LINEAR)
        th, tw = T.shape
        if th < 6 or tw < 6 or th >= H or tw >= W or T.std() < 1e-3:
            continue
        x0 = y0 = 0
        area = F
        if perto is not None:
            cx, cy, raio = perto
            x0, y0 = max(0, int(cx - tw / 2 - raio)), max(0, int(cy - th / 2 - raio))
            x1, y1 = min(W, int(cx + tw / 2 + raio)), min(H, int(cy + th / 2 + raio))
            if x1 - x0 <= tw or y1 - y0 <= th:
                continue
            area = F[y0:y1, x0:x1]
        R = cv2.matchTemplate(area, T, cv2.TM_CCOEFF_NORMED)
        R = np.nan_to_num(R, nan=0.0)
        for _ in range(60):
            _, v, _, p = cv2.minMaxLoc(R)
            if v < limiar:
                break
            achados.append((p[0] + x0, p[1] + y0, e2, float(v), tw, th))
            cv2.rectangle(R, (max(0, p[0] - tw // 2), max(0, p[1] - th // 2)), (p[0] + tw // 2, p[1] + th // 2), -1, -1)
    # supressão: fica a melhor de cada lugar
    achados.sort(key=lambda a: -a[3])
    fim = []
    for a in achados:
        cx, cy = a[0] + a[4] / 2, a[1] + a[5] / 2
        if any(abs(cx - (b[0] + b[4] / 2)) < 0.5 * max(a[4], b[4]) and abs(cy - (b[1] + b[5] / 2)) < 0.5 * max(a[5], b[5]) for b in fim):
            continue
        if excluir is not None:
            ex, ey, ew, eh = excluir
            if abs(cx - (ex + ew / 2)) < 0.5 * ew and abs(cy - (ey + eh / 2)) < 0.5 * eh:
                continue
        fim.append(a)
    return fim


def confirmar(img, mod, achado, folga=3):
    """Prova da camada: no lugar achado, o 'quanto de marca' (a) tem que ter a FORMA da marca (alto dentro, ~0 fora).
    Devolve (correlação 0..1, dx, dy) já com o ajuste fino de posição. Textura que só parece a marca não passa."""
    x, y, e, nota, tw, th = achado
    H, W = img.shape[:2]
    forma = cv2.resize(mod["M"], (tw, th), interpolation=cv2.INTER_NEAREST)
    X0, Y0 = max(0, x - folga), max(0, y - folga)
    X1, Y1 = min(W, x + tw + folga), min(H, y + th + folga)
    crop = img[Y0:Y1, X0:X1]
    if crop.shape[0] < th or crop.shape[1] < tw or not forma.any():
        return 0.0, 0, 0
    reg = np.zeros(crop.shape[:2], np.uint8)
    reg[y - Y0:y - Y0 + th, x - X0:x - X0 + tw] = cv2.dilate(forma, _ker(folga + 2))
    a, _, _ = _mapa_a(crop, cv2.dilate(reg, _ker(1)), np.asarray(mod["cor"], np.float32))
    T = cv2.GaussianBlur((forma > 0).astype(np.float32), (0, 0), 0.8)
    if a.std() < 1e-4:
        return 0.0, 0, 0
    R = np.nan_to_num(cv2.matchTemplate(a.astype(np.float32), T, cv2.TM_CCOEFF_NORMED))
    _, v, _, p = cv2.minMaxLoc(R)
    return float(max(0.0, v)), int(p[0] + X0 - x), int(p[1] + Y0 - y)


def achar_copias(img, mod, limiar=0.45, excluir=None, perto=None, prova=0.5):
    """Candidatos pela forma (procurar, nota mais baixa) + confirmação pela camada. Devolve os achados confirmados."""
    cand = procurar(img, mod, min(limiar, 0.3), excluir=excluir, perto=perto)[:25]
    ok = []
    for a in cand:
        c, dx, dy = confirmar(img, mod, a)
        if c >= prova:
            ok.append((a[0] + dx, a[1] + dy, a[2], round(0.5 * a[3] + 0.5 * c, 3)) + a[4:])
    # duas confirmações no mesmo lugar (escalas diferentes): fica a melhor
    ok.sort(key=lambda q: -q[3])
    fim = []
    for q in ok:
        if not any(abs(q[0] - r[0]) < 0.5 * q[4] and abs(q[1] - r[1]) < 0.5 * q[5] for r in fim):
            fim.append(q)
    return fim


def mascara_em(img, mod, achado):
    """Pinta a forma do modelo no lugar achado e re-escaneia ali (pega só o que é marca de verdade, mesmo parcial)."""
    x, y, e, nota, tw, th = achado
    H, W = img.shape[:2]
    Mm = cv2.resize(mod["M"], (tw, th), interpolation=cv2.INTER_NEAREST)
    pin = np.zeros((H, W), np.uint8)
    x1, y1 = min(W, x + tw), min(H, y + th)
    pin[y:y1, x:x1] = Mm[:y1 - y, :x1 - x]
    pin = cv2.dilate(pin, _ker(max(2, int(3 * e))))
    esc = escanear(img, pin)
    return esc["mascara"]



# ------------------------------------------------------------------ 4b. repetições na mesma foto (mosaico) — 12/11 v2
def mapa_a_global(img, cor, raio):
    """'Quanto de marca' na foto toda (fundo = mediana local, bem maior que o traço)."""
    I = img.astype(np.float32)
    k = min(255, int(max(5, raio)) | 1)
    B = cv2.merge([cv2.medianBlur(c, k) for c in cv2.split(img)]).astype(np.float32)
    R = I - B
    W = np.asarray(cor, np.float32)
    D = W[None, None, :] - B
    dd = np.maximum((D * D).sum(2), 900.0)
    a = (R * D).sum(2) / dd
    orto = np.sqrt(np.maximum((R * R).sum(2) - a * a * dd, 0) / dd)
    return np.clip(a - orto, 0, 1).astype(np.float32)


def _picos(R, tw, th, limiar, n=200):
    R = R.copy()
    out = []
    for _ in range(n):
        _, v, _, p = cv2.minMaxLoc(R)
        if v < limiar:
            break
        out.append((p[0], p[1], float(v)))
        cv2.rectangle(R, (p[0] - tw // 2, p[1] - th // 2), (p[0] + tw // 2, p[1] + th // 2), -1, -1)
    return out


CONF_REP = dict(poda=0.5, isolada=0.62, prova=0.5, max_lado=1600)


def achar_repeticoes(img, M, cor):
    """Acha as outras cópias da marca pincelada, inteiras ou cortadas na borda.
    1) o molde é o 'quanto de marca' dentro da forma pincelada; 2) correlação com a foto toda (com margem fora da
    borda, para pegar cópia cortada); 3) mosaico: as cópias ficam numa rede (dois passos v1, v2): testa as redes
    formadas pelos melhores candidatos e fica com a que soma mais marca; 4) cada ponto da rede é conferido
    (rede com passo pela metade cai aqui); 5) cópia solta fora de rede só entra com nota alta + prova da camada.
    Devolve (lista de achados, caixa do molde). achado = dict(x, y, nota 0..1, rede: bool)."""
    H0, W0 = M.shape
    f = min(1.0, CONF_REP["max_lado"] / float(max(H0, W0)))
    if f < 1:
        img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        M = (cv2.resize(M, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA) > 100).astype(np.uint8) * 255
    if not M.any():
        return [], None
    ys, xs = np.nonzero(M)
    H, W = M.shape
    per = sum(len(c) for c in cv2.findContours(M, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]) + 1
    traco = 2.0 * (M > 0).sum() / per
    A = mapa_a_global(img, cor, 4 * traco + 5)
    m = 2
    y0, y1, x0, x1 = max(0, ys.min() - m), min(H, ys.max() + 1 + m), max(0, xs.min() - m), min(W, xs.max() + 1 + m)
    forma = cv2.dilate(M[y0:y1, x0:x1], _ker(1)) > 0
    T = cv2.GaussianBlur((A[y0:y1, x0:x1] * forma).astype(np.float32), (0, 0), 0.7)
    th, tw = T.shape
    if T.max() <= 0 or th < 4 or tw < 4 or th * 2 > H + 2 * th or tw * 2 > W + 2 * tw:
        return [], None
    Pad = cv2.copyMakeBorder(A, th, th, tw, tw, cv2.BORDER_CONSTANT, value=0)
    R = np.nan_to_num(cv2.matchTemplate(Pad, T, cv2.TM_CCORR_NORMED))
    Rc = np.nan_to_num(cv2.matchTemplate(Pad, T, cv2.TM_CCOEFF_NORMED))
    Hr, Wr = R.shape
    p0 = np.array([x0 + tw, y0 + th], np.float32)
    pk = [q for q in _picos(R, tw, th, 0.12) if abs(q[0] - p0[0]) > tw // 2 or abs(q[1] - p0[1]) > th // 2]
    Rm = cv2.dilate(R, np.ones((5, 5), np.uint8))
    Rcm = cv2.dilate(Rc, np.ones((5, 5), np.uint8))
    rs = np.random.default_rng(0)
    amy, amx = rs.integers(0, Hr, 600), rs.integers(0, Wr, 600)
    bg, bgc = float(np.median(Rm[amy, amx])), float(np.median(Rcm[amy, amx]))

    def ajuste(x, y, j=2):
        y0_, x0_ = max(0, y - j), max(0, x - j)
        sub = R[y0_:y + j + 1, x0_:x + j + 1]
        k = np.unravel_index(np.argmax(sub), sub.shape)
        return x0_ + k[1], y0_ + k[0]
    vets = [np.array([q[0], q[1]], np.float32) - p0 for q in sorted(pk, key=lambda q: -q[2])[:40]]
    grade = np.array([(a, b) for a in range(-14, 15) for b in range(-14, 15) if a or b], np.float32)
    melhor = None
    for i in range(len(vets)):
        for j in range(i + 1, len(vets)):
            v1, v2 = vets[i], vets[j]
            if abs(v1[0] * v2[1] - v1[1] * v2[0]) < 0.5 * tw * th:
                continue
            P = p0 + grade[:, :1] * v1 + grade[:, 1:] * v2
            ok = (P[:, 0] >= 0) & (P[:, 0] < Wr) & (P[:, 1] >= 0) & (P[:, 1] < Hr)
            if ok.sum() < 3:
                continue
            Pi = np.round(P[ok]).astype(int)
            vs = Rm[Pi[:, 1], Pi[:, 0]]
            sc = float(np.mean(vs - bg)) * np.sqrt(len(vs))
            if melhor is None or sc > melhor[0]:
                melhor = (sc, Pi, vs)
    achados = []
    if melhor is not None and float(np.mean(melhor[2])) > bg + 0.08:
        pts = []
        for x, y in melhor[1]:
            x2, y2 = ajuste(int(x), int(y))
            pts.append((x2, y2, float(R[y2, x2]), float(Rcm[y2, x2])))
        z = np.array([(p[2] - bg) + (p[3] - bgc) for p in pts])
        lim = max(CONF_REP["poda"] * float(np.percentile(z, 90)), 0.06)
        topo = max(1e-6, float(np.percentile(z, 90)))
        for (x2, y2, v, vc), zz in zip(pts, z):
            if zz > lim:
                achados.append(dict(x=int(x2 - tw), y=int(y2 - th), nota=float(np.clip(zz / topo, 0, 1)), rede=True))
    mod = None
    for x, y, v in pk:
        if v < CONF_REP["isolada"] or any(abs(x - tw - a["x"]) < tw / 2 and abs(y - th - a["y"]) < th / 2 for a in achados):
            continue
        if mod is None:
            mod = modelo_da_marca(img, M, cor)
        xi, yi = int(x - tw), int(y - th)
        if xi < 0 or yi < 0 or xi + tw > W or yi + th > H:
            continue
        c, dx, dy = confirmar(img, mod, (xi + x0 - mod["caixa"][0], yi + y0 - mod["caixa"][1], 1.0, v,
                                         mod["caixa"][2], mod["caixa"][3]))
        if c >= CONF_REP["prova"]:
            achados.append(dict(x=xi + dx, y=yi + dy, nota=float(0.5 * v + 0.5 * c), rede=False))
    caixa = (x0, y0, tw, th)
    if f < 1:       # volta para o tamanho da foto
        achados = [dict(a, x=int(round(a["x"] / f)), y=int(round(a["y"] / f))) for a in achados]
        caixa = tuple(int(round(q / f)) for q in caixa)
    return achados, caixa


def mascara_repeticao(img, M, caixa, achado, folga=3):
    """Leva a forma pincelada até o lugar da cópia (pode estar cortada na borda) e re-escaneia ali."""
    x0, y0, tw, th = caixa
    H, W = M.shape
    forma = M[y0:y0 + th, x0:x0 + tw]
    th, tw = forma.shape
    x, y = achado["x"], achado["y"]
    pin = np.zeros((H + 2 * th, W + 2 * tw), np.uint8)
    pin[y + th:y + 2 * th, x + tw:x + 2 * tw] = forma
    pin = cv2.dilate(pin[th:th + H, tw:tw + W], _ker(folga))
    if not pin.any():
        return np.zeros((H, W), np.uint8)
    return escanear(img, pin)["mascara"]


def todas_as_copias(img, M, cor):
    """Máscara de todas as cópias + lista para a tela (caixa e % de parecença de cada uma)."""
    ach, caixa = achar_repeticoes(img, M, cor)
    Mt = np.zeros_like(M)
    lista = []
    if caixa is None:
        return Mt, lista
    H, W = M.shape
    for a in ach:
        Mr = mascara_repeticao(img, M, caixa, a)
        if not Mr.any():
            continue
        Mt |= Mr
        x, y, tw, th = a["x"], a["y"], caixa[2], caixa[3]
        cx0, cy0, cx1, cy1 = max(0, x), max(0, y), min(W, x + tw), min(H, y + th)
        cortada = (cx1 - cx0) * (cy1 - cy0) < 0.9 * tw * th
        lista.append(dict(caixa=[int(cx0), int(cy0), int(cx1 - cx0), int(cy1 - cy0)], nota=round(a["nota"], 2),
                          pct=int(round(100 * a["nota"])), parcial=bool(cortada or a["nota"] < 0.62), cortada=bool(cortada),
                          rede=a["rede"]))
    return Mt, lista

# ------------------------------------------------------------------ fluxo completo de uma foto
def limpar(img, M, cor=None, repetir=True, aumentar=0, limiar=0.45, pincel=None):
    t = time.time()
    J, info = tirar_camada(img, M, cor, regiao=pincel)
    reps = []
    if repetir and M.any():
        Mt, reps = todas_as_copias(img, M, info["cor"])
        Mt[M > 0] = 0
        if Mt.any():
            J, inf2 = tirar_camada(J, Mt, info["cor"])
    info["repeticoes"] = reps
    if aumentar and aumentar > 1:
        import superres as SR
        J = SR.aumentar(J, aumentar)
        info["aumento"] = aumentar
    info["segundos"] = round(time.time() - t, 2)
    return J, info


# ------------------------------------------------------------------ galeria
def galeria(imgs, base_idx, M_base, cor=None, aumentar=0, limiar=0.42, progresso=None):
    """Limpa todas as fotos com o modelo tirado da foto base. Com 3+ fotos refaz a forma pela mediana."""
    base = imgs[base_idx]
    J0, info0 = tirar_camada(base, M_base, cor)
    mod = modelo_da_marca(base, M_base, info0["cor"])
    Hb, Wb = base.shape[:2]
    achados = {}
    for i, im in enumerate(imgs):
        H, W = im.shape[:2]
        f = W / float(Wb)
        cx, cy = mod["rel"][0] * W, mod["rel"][1] * H
        a = procurar(im, mod, limiar, perto=(cx, cy, max(12, 0.04 * W)))       # mesma posição primeiro
        if not a:
            a = procurar(im, mod, limiar + 0.05)                                  # depois na foto toda
        achados[i] = a
    # consenso (mediana) das fotos alinhadas na mesma escala da base
    recortes = []
    bx, by, bw, bh = mod["caixa"]
    for i, im in enumerate(imgs):
        if not achados[i]:
            continue
        x, y, e, nota, tw, th = achados[i][0]
        if abs(e / (im.shape[1] / float(Wb)) - 1) > 0.02:
            continue
        crop = im[y:y + th, x:x + tw]
        if crop.shape[:2] == (bh, bw):
            recortes.append(crop.astype(np.float32))
    M_cons = None
    if len(recortes) >= 3:
        med = np.median(np.stack(recortes), 0)
        # a marca é o que se repete igual: pixel com baixa variação entre fotos e mais claro/escuro que a mediana suave
        var = np.std(np.stack(recortes), 0).mean(2)
        Lm = med.mean(2)
        dif = Lm - cv2.GaussianBlur(Lm, (0, 0), 3) if mod["clara"] else cv2.GaussianBlur(Lm, (0, 0), 3) - Lm
        cand = ((var < np.percentile(var, 60)) & (dif > 2)).astype(np.uint8) * 255
        cand &= cv2.dilate(mod["M"], _ker(2))
        if cand.sum() > 0.4 * mod["M"].sum():
            M_cons = cand
            mod["M"] = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, _ker(1))
    saida = []
    for i, im in enumerate(imgs):
        Mi = np.zeros(im.shape[:2], np.uint8)
        for a in achados[i]:
            Mi |= mascara_em(im, mod, a)
        if i == base_idx:
            Mi |= M_base
        if not Mi.any():
            saida.append((im.copy(), dict(achou=False, repeticoes=[])))
        else:
            J, info = tirar_camada(im, Mi, info0["cor"])
            if aumentar and aumentar > 1:
                import superres as SR
                J = SR.aumentar(J, aumentar)
            info["achou"] = True
            info["lugares"] = len(achados[i])
            saida.append((J, info))
        if progresso:
            progresso(i + 1, len(imgs))
    return saida, dict(consenso=M_cons is not None, fotos_no_consenso=len(recortes))
