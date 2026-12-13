# -*- coding: utf-8 -*-
"""(13/11, Douglas) RESTAURAÇÃO DEPOIS DO CARIMBO, guiada pelo esboço da cena.

O carimbo tira a camada da logo; às vezes sobra um "fantasma" (o contorno das letras, pedacinhos do símbolo) ou um
pedaço onde a foto de baixo se perdeu. Esta camada refaz SÓ esses pontos, sem borrão:
  1. acha o que sobrou: a borda da logo (o anel onde o contorno fica) + o que ainda parece marca perto das cópias;
  2. para cada pixel desses, anda nas direções da cena (as famílias de linhas do esboço: a borda do degrau, a coluna,
     o rodapé) e também em 0/45/90/135 graus, até sair do buraco dos dois lados;
  3. escolhe a direção em que os dois lados combinam (a mesma superfície dos dois lados: o preto continua o preto,
     a madeira continua a madeira) e o caminho é mais curto — a direção da cena ganha no empate;
  4. preenche ligando os dois lados por essa direção (a linha do degrau atravessa reto) e devolve a textura fina
     (grão) copiada da vizinhança na mesma direção, para não ficar liso/borrado.
"""
import math

import cv2
import numpy as np


CONF_RC = dict(translada=True)


def _ker(r):
    r = max(1, int(r))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def buraco_fantasma(out, mascara_logo, r=6, clara=True, extra=None):
    """Onde sobrou fantasma: anel da borda da logo + o que ainda parece marca (claro ou escuro) dentro da logo."""
    M = (mascara_logo > 0).astype(np.uint8)
    if not M.any():
        return np.zeros(M.shape, bool)
    larg = max(1, int(round(r * 0.35)))
    anel = (cv2.dilate(M, _ker(larg)) > 0) & ~(cv2.erode(M, _ker(larg)) > 0)
    L = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = _ker(max(2, r))
    th = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, k)
    bh = cv2.morphologyEx(L, cv2.MORPH_BLACKHAT, k)
    perto = cv2.dilate(M, _ker(larg + 1)) > 0
    v = np.maximum(th, bh)[perto]
    lim = max(10.0, float(np.percentile(v, 80))) if v.size else 99.0
    resto = perto & (np.maximum(th, bh) > lim)
    # só o anel onde existe contraste de verdade (anel em superfície lisa e certa não precisa ser refeito)
    g = cv2.morphologyEx(L, cv2.MORPH_GRADIENT, _ker(1))
    anel &= g > max(6.0, float(np.percentile(g[perto], 55)) if perto.any() else 6.0)
    B = anel | resto
    if extra is not None:
        B |= extra > 0
    return cv2.dilate(B.astype(np.uint8), _ker(1)) > 0


def _saidas(B, ang, L):
    """Para cada pixel: quantos passos até sair do buraco andando no ângulo (dos dois lados)."""
    H, W = B.shape
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    res = []
    ys, xs = np.nonzero(B)
    for s in (1, -1):
        d = np.full(len(ys), L + 1, np.int32)
        px_ = np.full(len(ys), -1, np.int32); py_ = np.full(len(ys), -1, np.int32)
        aberto = np.ones(len(ys), bool)
        for t in range(1, L + 1):
            X = np.round(xs + s * t * dx).astype(np.int32); Y = np.round(ys + s * t * dy).astype(np.int32)
            dentro = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
            fora_b = np.zeros(len(ys), bool)
            fora_b[dentro] = ~B[Y[dentro], X[dentro]]
            novo = aberto & fora_b
            d[novo] = t; px_[novo] = X[novo]; py_[novo] = Y[novo]
            aberto &= ~novo & dentro
            if not aberto.any():
                break
        res.append((d, px_, py_))
    return ys, xs, res


def _direcao_reserva(sel, melhor_c, melhor_v, melhor_a, por_ang, melhor_reserva=False):
    """Escolhe alternativas para pixels não alcançados pela direção principal."""
    faltam = sel & ~np.isfinite(melhor_c)
    for a, custo, v in por_ang:
        if melhor_reserva:
            m = faltam & np.isfinite(custo) & (custo < melhor_c)
        else:
            m = faltam & ~np.isfinite(melhor_c) & np.isfinite(custo)
        melhor_c[m] = custo[m]
        melhor_v[m] = v[m]
        melhor_a[m] = a


def preencher_direcional(img, B, angulos_cena=(), L=40, translada=None, melhor_reserva=False):
    """Preenche o buraco B ligando os dois lados pela melhor direção (sem borrão). Devolve (imagem, mapa de ângulo)."""
    if not B.any():
        return img.copy(), None
    translada = CONF_RC['translada'] if translada is None else bool(translada)
    J = img.astype(np.float32)
    Lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    det = J - cv2.GaussianBlur(J, (0, 0), 1.2)              # textura fina (grão) para devolver
    angs = []
    for a in list(angulos_cena) + [0, 45, 90, 135]:
        a = float(a) % 180
        if all(abs(((a - b) + 90) % 180 - 90) > 7 for b, _ in angs):
            angs.append((a, any(abs(((a - float(c)) + 90) % 180 - 90) < 1e-3 for c in angulos_cena)))
    ys, xs = np.nonzero(B)
    melhor_c = np.full(len(ys), np.inf, np.float32)
    melhor_v = np.zeros((len(ys), 3), np.float32)
    melhor_a = np.zeros(len(ys), np.float32)
    por_ang = []
    for a, da_cena in angs:
        _, _, ((d1, x1, y1), (d2, x2, y2)) = _saidas(B, a, L)
        ok = (x1 >= 0) & (x2 >= 0)
        if not ok.any():
            continue
        c1 = np.zeros((len(ys), 3), np.float32); c2 = np.zeros((len(ys), 3), np.float32)
        l1 = np.zeros((len(ys), 3), np.float32); l2 = np.zeros((len(ys), 3), np.float32)
        t1 = np.zeros((len(ys), 3), np.float32)
        c1[ok] = J[y1[ok], x1[ok]]; c2[ok] = J[y2[ok], x2[ok]]
        l1[ok] = Lab[y1[ok], x1[ok]]; l2[ok] = Lab[y2[ok], x2[ok]]
        # grão: do lado mais perto, um pouco além da borda (na mesma linha)
        perto1 = d1 <= d2
        t1[ok & perto1] = det[y1[ok & perto1], x1[ok & perto1]]
        t1[ok & ~perto1] = det[y2[ok & ~perto1], x2[ok & ~perto1]]
        w1 = d2.astype(np.float32) / (d1 + d2); w2 = 1 - w1
        v = c1 * w1[:, None] + c2 * w2[:, None] + 0.8 * t1
        # cópia transladada (o padrão de fora continua por dentro: degrau, grão, barra preta) — sem borrão
        span = (d1 + d2).astype(np.float32)
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        qa_x = np.round(xs + span * ux).astype(np.int32); qa_y = np.round(ys + span * uy).astype(np.int32)
        qb_x = np.round(xs - span * ux).astype(np.int32); qb_y = np.round(ys - span * uy).astype(np.int32)
        Hh, Ww = B.shape
        va = (qa_x >= 0) & (qa_x < Ww) & (qa_y >= 0) & (qa_y < Hh); vb = (qb_x >= 0) & (qb_x < Ww) & (qb_y >= 0) & (qb_y < Hh)
        va[va] &= ~B[qa_y[va], qa_x[va]]; vb[vb] &= ~B[qb_y[vb], qb_x[vb]]
        ca = np.zeros((len(ys), 3), np.float32); cb = np.zeros((len(ys), 3), np.float32)
        ca[va] = J[qa_y[va], qa_x[va]]; cb[vb] = J[qb_y[vb], qb_x[vb]]
        # ponto mais perto do lado 1 (d1 pequeno) copia do lado 1: o lado 1 fica na direção -u? d1 é andando +u
        ambos = va & vb
        tr = np.where(ambos[:, None], ca * w1[:, None] + cb * w2[:, None], np.where(va[:, None], ca, cb))
        usa = (va | vb) & (span > 3)
        if translada:
            v[usa] = tr[usa]
        # custo: caminho curto + os dois lados serem a mesma superfície; direção da cena ganha no empate
        dif = np.abs(l1 - l2).sum(1)
        custo = (d1 + d2).astype(np.float32) * (0.75 if da_cena else 1.0) + 0.35 * dif
        custo[~ok] = np.inf
        por_ang.append((a, custo, v))
    # (13/11) UMA direção por pedaço do buraco (a direção que no total liga melhor os dois lados): sem retalhos
    nlab, lab = cv2.connectedComponents(B.astype(np.uint8), connectivity=8)
    lp = lab[ys, xs]
    for k in range(1, nlab):
        sel = lp == k
        best = None
        for a, custo, v in por_ang:
            c = custo[sel]
            fin = np.isfinite(c)
            if fin.mean() < 0.6:
                continue
            nota = float(np.mean(c[fin])) / max(0.6, fin.mean())
            if best is None or nota < best[0]:
                best = (nota, a, custo, v)
        if best is None:
            for a, custo, v in por_ang:       # nenhuma direção cobre bem: cada pixel com a sua
                m = sel & (custo < melhor_c)
                melhor_c[m] = custo[m]; melhor_v[m] = v[m]; melhor_a[m] = a
            continue
        _, a, custo, v = best
        m = sel & np.isfinite(custo)
        melhor_c[m] = custo[m]; melhor_v[m] = v[m]; melhor_a[m] = a
        # o que essa direção não alcança: a melhor das outras
        _direcao_reserva(sel, melhor_c, melhor_v, melhor_a, por_ang, melhor_reserva)
    out = J.copy()
    feito = np.isfinite(melhor_c)
    out[ys[feito], xs[feito]] = melhor_v[feito]
    sobra = B.copy(); sobra[ys[feito], xs[feito]] = False
    res = np.clip(out, 0, 255).astype(np.uint8)
    if sobra.any():
        res = cv2.inpaint(res, sobra.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
    A = np.full(B.shape, -1, np.float32); A[ys[feito], xs[feito]] = melhor_a[feito]
    return res, A


def restaurar(out, mascara_logo, esboco=None, r=6, clara=True, extra=None):
    """A camada inteira: acha o fantasma e refaz pela cena. Devolve (imagem, info)."""
    B = buraco_fantasma(out, mascara_logo, r, clara, extra)
    angs = [f["angulo"] for f in ((esboco or {}).get("familias") or [])[:3] if f.get("linhas", 0) >= 2]
    J, A = preencher_direcional(out, B, angs, L=max(12, int(4 * r)))
    return J, dict(pixels=int(B.sum()), angulos=[round(a, 1) for a in angs], buraco=B)


def tirar_fantasma(out, Tp, sigma=1.5, janela=9, lim=None):
    """O fantasma é o CONTORNO da logo que sobrou: a parte fina (passa-alta) da foto que tem o desenho do carimbo.
    Em cada janelinha mede quanto do desenho fino do carimbo ainda está na foto (mínimos quadrados) e tira só isso.
    A textura da foto que não tem o formato da logo fica intacta (nada é preenchido, nada borra).
    Tp: o carimbo colocado em cada cópia (mesmo tamanho da foto, 0 fora da logo)."""
    J = out.astype(np.float32)
    T = Tp.astype(np.float32)
    hT = T - cv2.GaussianBlur(T, (0, 0), sigma)
    k = (janela, janela)
    den = cv2.boxFilter(hT * hT, -1, k, normalize=False) + 1e-3
    res = J.copy()
    perto = cv2.dilate((np.abs(hT) > 1e-3).astype(np.uint8), _ker(2)) > 0
    for c in range(3):
        hJ = J[..., c] - cv2.GaussianBlur(J[..., c], (0, 0), sigma)
        num = cv2.boxFilter(hJ * hT, -1, k, normalize=False)
        a = num / den
        if lim is not None:
            a = np.clip(a, -lim, lim)
        a[den < 0.5 * float(np.percentile(den[perto], 50)) if perto.any() else den < 1] = 0
        res[..., c] = J[..., c] - a * hT
    res[~perto] = J[~perto]
    return np.clip(res, 0, 255).astype(np.uint8)
