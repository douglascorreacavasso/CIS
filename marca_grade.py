# -*- coding: utf-8 -*-
"""MARCA D'ÁGUA EM MOSAICO (grade) a partir de UMA cópia pincelada (Claude/Opus, rodada 9, 01/12/2026).
Trabalho do Claude nesta conversa; não é aprendizado autônomo do CIS nem do Nerael. Só numpy/OpenCV, nenhum modelo.

O caso real mais comum (fotos de banco de imagem): o mesmo texto/logo repetido em grade pela foto toda. A pessoa pincela
uma cópia; aqui as OUTRAS cópias são achadas e tiradas todas juntas.

Base: Dekel, Rubinstein, Liu, Freeman, "On the Effectiveness of Visible Watermarks", CVPR 2017 (a marca repetida em
muitas imagens dá o alfa: mediana do gradiente, alfa conjunto, deslocamento por cópia) — aqui as "muitas imagens" são
as cópias da grade dentro de UMA foto. A grade (dois vetores) vem da periodicidade dos picos de correlação.

  1. MOLDES: gradiente da pincelada; gradiente só onde o 'lift' (traço acima do fundo) é forte; o próprio lift; e o
     gradiente da forma de uma cópia pela borda (carimbo._carimbo_borda), nos dois sinais. Cada molde é correlacionado
     com a foto toda (correlação de gradiente normalizada: a textura da foto não se parece com a marca).
  2. GRADE: dois vetores que explicam mais picos (mínimos quadrados nos que casam; base reduzida). Fica o molde cuja
     grade explica mais picos. O molde é refeito pela MEDIANA do gradiente das cópias (a foto some, a marca fica) e a
     grade é achada de novo (2 voltas).
  3. CONFERÊNCIA (contra falso mosaico): grade fina demais vira sub-grade quando uma metade das posições não se parece
     com a outra; as cópias têm de se parecer entre si (rho), a grade não pode ser torta (resíduo <= 0,6 px), as cópias
     não podem se sobrepor (uma marca só com letras repetidas) e a maioria das posições tem de ter a marca.
  4. ALFA CONJUNTO: cada cópia (inclusive cortada na beira) é recortada no meio pixel (cúbica); em cada pixel do quadro,
     a evidência de camada ((I - B)·(W - B))/|W - B|^2 de todas as cópias -> mediana ponderada por |W - B|^2. Lado
     claro (W = 255) ou escuro (W pela reta I = (1 - s)·B + s·W no miolo de todas as cópias).
  5. MEIO PIXEL POR CÓPIA (Lucas-Kanade da evidência contra o alfa conjunto) e alfa conjunto de novo.
  6. FORÇA DO MIOLO pela reta com o fundo só de fora (sem o laço que se confirma sozinho); conta direta
     J = (I - a·W)/(1 - a) em todas as cópias. O lado (claro/escuro) fica o que deixa menos marca no resultado.
Medido (régua do doug): mosaico da prova comum 0,3% -> 79,7%, da prova antiga 3,9% -> 19,1%; nenhum falso mosaico nos
outros tipos das duas provas (depois da trava da pincelada sobreposta)."""
import numpy as np
import cv2

INTERP = cv2.INTER_CUBIC
CONF = dict(lim_rel=0.35, lim_abs=0.2, min_in=5, voltas_molde=2, conf_min=0.6, min_inteiras=1, rho_min=0.3, res_max=0.6,
            sobre_max=0.25, sobre_pincel_max=0.05, pincel_max=0.25, m=6, voltas=3, r_lift=6, ajuste=1)


# ------------------------------------------------------------------ correlação
def _lum(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)


def _sob(X):
    return cv2.Sobel(X, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(X, cv2.CV_32F, 0, 1, ksize=3)


def _grad_img(img, sg=0.8):
    return _sob(cv2.GaussianBlur(_lum(img), (0, 0), sg))


def _gcorr(img, T, g0=12.0, sg=0.8):
    """Correlação de gradiente do molde T (alfa 0..1) com a foto. S[y, x] = cópia com canto em (x - tw, y - th)."""
    gx, gy = _grad_img(img, sg)
    tx, ty = _sob(cv2.GaussianBlur(T.astype(np.float32), (0, 0), sg))
    th, tw = T.shape
    mg = np.hypot(tx, ty)
    supp = (cv2.dilate((mg > 0.02 * max(1e-6, float(mg.max()))).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0).astype(np.float32)
    P = lambda X: cv2.copyMakeBorder(X, th, th, tw, tw, cv2.BORDER_CONSTANT, value=0)
    GX, GY = P(gx), P(gy)
    C = cv2.matchTemplate(GX, tx, cv2.TM_CCORR) + cv2.matchTemplate(GY, ty, cv2.TM_CCORR)
    E = cv2.matchTemplate(GX * GX + GY * GY, supp, cv2.TM_CCORR)
    nt = float(np.sqrt((tx * tx + ty * ty).sum())) + 1e-6
    return C / (nt * np.sqrt(np.maximum(E, 0) + supp.sum() * g0 * g0))


def _gcorr_g(gx, gy, TX, TY, M, g0=12.0):
    th, tw = TX.shape
    P = lambda X: cv2.copyMakeBorder(X, th, th, tw, tw, cv2.BORDER_CONSTANT, value=0)
    GX, GY = P(gx), P(gy)
    Mf = M.astype(np.float32)
    C = cv2.matchTemplate(GX, (TX * Mf).astype(np.float32), cv2.TM_CCORR) + cv2.matchTemplate(GY, (TY * Mf).astype(np.float32), cv2.TM_CCORR)
    E = cv2.matchTemplate(GX * GX + GY * GY, Mf, cv2.TM_CCORR)
    nt = float(np.sqrt(((TX * TX + TY * TY) * Mf).sum())) + 1e-6
    return C / (nt * np.sqrt(np.maximum(E, 0) + Mf.sum() * g0 * g0))


def _picos(S, th, tw, lim, n=400, frac=0.4):
    R = S.copy()
    out = []
    ry, rx = max(2, int(frac * th)), max(2, int(frac * tw))
    for _ in range(n):
        py, px = np.unravel_index(int(np.argmax(R)), R.shape)
        v = float(R[py, px])
        if v < lim:
            break
        dy = dx = 0.0
        if 0 < py < S.shape[0] - 1:
            a, b, c = S[py - 1, px], S[py, px], S[py + 1, px]
            den = a - 2 * b + c
            dy = float(np.clip(0.5 * (a - c) / den, -0.5, 0.5)) if den < -1e-9 else 0.0
        if 0 < px < S.shape[1] - 1:
            a, b, c = S[py, px - 1], S[py, px], S[py, px + 1]
            den = a - 2 * b + c
            dx = float(np.clip(0.5 * (a - c) / den, -0.5, 0.5)) if den < -1e-9 else 0.0
        out.append((px - tw + dx, py - th + dy, v))
        R[max(0, py - ry):py + ry + 1, max(0, px - rx):px + rx + 1] = -1
    return out


# ------------------------------------------------------------------ grade
def _reduzir(B):
    a, b = B[:, 0], B[:, 1]
    for _ in range(10):
        if np.hypot(*b) < np.hypot(*a):
            a, b = b, a
        m = np.rint(np.dot(a, b) / np.dot(a, a))
        if m == 0:
            break
        b = b - m * a
    return np.c_[a, b]


def _grade(pk, p0, tol=2.5, nviz=14):
    """Grade (dois vetores) que explica mais picos. pk: [(x, y, v)], p0: (x, y) da cópia pincelada."""
    P = np.array([(x - p0[0], y - p0[1]) for x, y, _ in pk], np.float64)
    V = np.array([v for _, _, v in pk], np.float64)
    if len(P) < 5:
        return None
    d = np.hypot(P[:, 0], P[:, 1])
    ordem = [i for i in np.argsort(d) if d[i] > 4][:nviz]
    melhor = None
    for ii in range(len(ordem)):
        for jj in range(ii + 1, len(ordem)):
            a, b = P[ordem[ii]], P[ordem[jj]]
            cr = a[0] * b[1] - a[1] * b[0]
            if abs(cr) < 0.25 * np.hypot(*a) * np.hypot(*b):
                continue
            B = np.array([[a[0], b[0]], [a[1], b[1]]])
            N = np.rint(np.linalg.solve(B, P.T)).T
            res = np.hypot(*(P - N @ B.T).T)
            inl = res < tol
            key = (float(V[inl].sum()), -(np.hypot(*a) + np.hypot(*b)))
            if melhor is None or key > melhor[0]:
                melhor = (key, B, N, inl)
    if melhor is None:
        return None
    _, B, N, inl = melhor
    X = np.c_[N[inl], np.ones(inl.sum())]
    sol, *_ = np.linalg.lstsq(X, P[inl], rcond=None)
    res = np.hypot(*(P[inl] - X @ sol).T)
    return dict(B=_reduzir(sol[:2].T), o=sol[2] + np.array(p0, np.float64), n_in=int(inl.sum()), res=float(res.mean()), score=float(V[inl].sum()))


def posicoes(G, H, W, th, tw):
    """Todas as cópias da grade cuja caixa toca a foto (cantos em float)."""
    B, o = G["B"], G["o"]
    Bi = np.linalg.inv(B)
    N = (np.array([[-tw, -th], [W, -th], [-tw, H], [W, H]], np.float64) - o) @ Bi.T
    i0, i1 = int(np.floor(N[:, 0].min())) - 1, int(np.ceil(N[:, 0].max())) + 1
    j0, j1 = int(np.floor(N[:, 1].min())) - 1, int(np.ceil(N[:, 1].max())) + 1
    out = []
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            p = o + B @ np.array([i, j], np.float64)
            if -tw + 2 < p[0] < W - 2 and -th + 2 < p[1] < H - 2:
                out.append((float(p[0]), float(p[1])))
    return out


def _recortes(X, pos, hh, ww):
    H, W = X.shape[:2]
    out = []
    for x, y in pos:
        xi, yi = int(round(x)), int(round(y))
        if xi >= 0 and yi >= 0 and xi + ww <= W and yi + hh <= H:
            out.append(X[yi:yi + hh, xi:xi + ww])
    return out


def lift(img, r, clara):
    """Quanto cada pixel está acima do fundo (abertura/fechamento), na direção da cor da marca (0..1)."""
    I = img.astype(np.float32)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    B = cv2.morphologyEx(I, cv2.MORPH_OPEN if clara else cv2.MORPH_CLOSE, k)
    W = np.full(3, 255.0 if clara else 0.0, np.float32)
    D = W[None, None] - B
    return np.clip(((I - B) * D).sum(2) / np.maximum((D * D).sum(2), 300.0), 0, 1).astype(np.float32)


def _grade_de(S, th, tw, p0):
    if not (0 <= p0[1] + th < S.shape[0] and 0 <= p0[0] + tw < S.shape[1]):
        return None
    self_v = float(S[p0[1] + th, p0[0] + tw])
    if self_v <= 0:
        return None
    pk = _picos(S, th, tw, max(CONF["lim_abs"], CONF["lim_rel"] * self_v))
    G = _grade(pk, p0)
    if G is None or G["n_in"] < CONF["min_in"]:
        return None
    return G, pk


def _moldes_lift(img, pincel, gx, gy, y0, y1, x0, x1, r=6):
    out = []
    Mp = pincel[y0:y1, x0:x1] > 0
    hh, ww = y1 - y0, x1 - x0
    for clara in (True, False):
        Lf = lift(img, r, clara)
        Lc = Lf[y0:y1, x0:x1] * Mp
        v = Lc[Mp]
        if v.size < 30:
            continue
        traco = (Lc > max(0.08, 0.5 * float(np.percentile(v, 95)))).astype(np.uint8)
        if traco.sum() < 20:
            continue
        M = (cv2.dilate(traco, np.ones((5, 5), np.uint8)) > 0) & Mp
        out.append(("traco" + ("C" if clara else "E"), _gcorr_g(gx, gy, gx[y0:y1, x0:x1], gy[y0:y1, x0:x1], M)))
        P = cv2.copyMakeBorder(Lf, hh, hh, ww, ww, cv2.BORDER_CONSTANT, value=0)
        out.append(("lift" + ("C" if clara else "E"), np.nan_to_num(cv2.matchTemplate(P, Lc.astype(np.float32), cv2.TM_CCOEFF_NORMED))))
    return out


def _rho(A, B, M):
    ax, ay = A
    bx, by = B
    num = float(((ax * bx + ay * by) * M).sum())
    den = float(np.sqrt(((ax * ax + ay * ay) * M).sum() * ((bx * bx + by * by) * M).sum())) + 1e-6
    return num / den


_METADES = ((lambda n: n[:, 0] % 2, ([2, 0], [0, 1]), "a"), (lambda n: n[:, 1] % 2, ([1, 0], [0, 2]), "b"),
            (lambda n: (n[:, 0] + n[:, 1]) % 2, ([1, 1], [1, -1]), "a+b"))


def _metades(gx, gy, G, pos, hh, ww, n0, Mf, minimo):
    B, o = G["B"], G["o"]
    N = np.rint((np.array(pos) - o) @ np.linalg.inv(B).T).astype(int)
    rs = []
    for t, sub, nome in _METADES:
        cl = t(N - n0)
        pa = [p for p, k in zip(pos, cl) if k == 0]
        pb = [p for p, k in zip(pos, cl) if k == 1]
        ra = (_recortes(gx, pa, hh, ww), _recortes(gy, pa, hh, ww))
        rb = (_recortes(gx, pb, hh, ww), _recortes(gy, pb, hh, ww))
        if len(ra[0]) < minimo or len(rb[0]) < minimo:
            continue
        TA = (np.median(np.stack(ra[0]), 0), np.median(np.stack(ra[1]), 0))
        TB = (np.median(np.stack(rb[0]), 0), np.median(np.stack(rb[1]), 0))
        rs.append((nome, _rho(TA, TB, Mf), sub))
    return rs


def _sub_grade(gx, gy, G, pos, hh, ww, H, W, p0, Mp, log):
    """Grade fina demais: se a mediana de uma metade das posições não se parece com a da outra, a metade sem a
    pincelada não é marca -> sub-grade."""
    B, o = G["B"], G["o"]
    n0 = np.rint(np.linalg.inv(B) @ (np.asarray(p0, np.float64) - o)).astype(int)
    val = _metades(gx, gy, G, pos, hh, ww, n0, Mp.astype(np.float32), 2)
    if len(val) < 2:
        return None
    pior = min(val, key=lambda r: r[1])
    outros = [r[1] for r in val if r is not pior]
    log.append("rho " + " ".join("%s=%.2f" % (r[0], r[1]) for r in val))
    if pior[1] < 0.4 and pior[1] < 0.5 * float(np.median(outros)):
        i, j = pior[2]
        G2 = dict(G, B=np.c_[B @ np.array(i, float), B @ np.array(j, float)], o=o + B @ n0)
        log.append("sub-grade " + pior[0])
        return G2, posicoes(G2, H, W, hh, ww)
    return None


def _sobreposicao(M, B):
    """Maior fração da máscara M que cai nela mesma deslocada por a, b, a+b ou a-b."""
    Mf = M.astype(np.float32)
    n = float(Mf.sum()) + 1e-6
    hh, ww = M.shape
    out = 0.0
    a, b = B[:, 0], B[:, 1]
    for v in (a, b, a + b, a - b):
        if abs(v[0]) >= ww or abs(v[1]) >= hh:
            continue
        Ms = cv2.warpAffine(Mf, np.float32([[1, 0, v[0]], [0, 1, v[1]]]), (ww, hh), flags=cv2.INTER_NEAREST, borderValue=0)
        out = max(out, float((Mf * Ms).sum()) / n)
    return out


def _nota_pos(S, pos, hh, ww, H, W, raio=2):
    out = []
    for x, y in pos:
        if x < 0 or y < 0 or x + ww > W or y + hh > H:
            out.append(np.nan)
            continue
        px, py = int(round(x)) + ww, int(round(y)) + hh
        out.append(float(S[max(0, py - raio):py + raio + 1, max(0, px - raio):px + raio + 1].max()))
    return np.array(out)


def _mascara_molde(TX, TY, Mp):
    mg = np.hypot(TX, TY)
    return (cv2.dilate((mg > 0.2 * float(np.percentile(mg[Mp], 99))).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & Mp


def achar(img, pincel, carimbo_borda=None):
    """-> (dict da grade, "ok") ou (None, motivo). carimbo_borda(img, pincel) = forma de uma cópia (carimbo.py)."""
    H, W = img.shape[:2]
    ys, xs = np.nonzero(pincel > 0)
    if len(ys) < 30:
        return None, "pincel vazio"
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    hh, ww = y1 - y0, x1 - x0
    if hh * ww > CONF["pincel_max"] * H * W:
        return None, "pincel grande demais para mosaico"
    Mp = pincel[y0:y1, x0:x1] > 0
    gx, gy = _grad_img(img)
    p0 = (x0, y0)
    cands = []
    r_ = _grade_de(_gcorr_g(gx, gy, gx[y0:y1, x0:x1], gy[y0:y1, x0:x1], Mp), hh, ww, p0)
    if r_ is not None:
        cands.append(("pincel",) + r_)
    for nome_, S_ in _moldes_lift(img, pincel, gx, gy, y0, y1, x0, x1):
        r_ = _grade_de(S_, hh, ww, p0)
        if r_ is not None:
            cands.append((nome_,) + r_)
    if carimbo_borda is not None:
        try:
            acb = carimbo_borda(img, pincel)
        except Exception:
            acb = None
        if acb is not None and (acb["T"] > 0).any():
            T = acb["T"]
            xt, yt = int(acb["ach"][0]["x"]), int(acb["ach"][0]["y"])
            th, tw = T.shape
            S = _gcorr(img, T / float(np.percentile(T[T > 0], 99)))
            for sg in (1, -1):
                r_ = _grade_de(sg * S, th, tw, (xt, yt))
                if r_ is not None:
                    G, pk = r_
                    cands.append(("borda%+d" % sg, dict(G, o=G["o"] + np.array([x0 - xt, y0 - yt], np.float64)), pk))
    if not cands:
        return None, "sem grade"
    nome, G, pk = max(cands, key=lambda c: (c[1]["n_in"], c[1]["score"]))
    pos = posicoes(G, H, W, hh, ww)
    for _ in range(CONF["voltas_molde"]):
        RX, RY = _recortes(gx, pos, hh, ww), _recortes(gy, pos, hh, ww)
        if len(RX) < 4:
            break
        TX, TY = np.median(np.stack(RX), 0), np.median(np.stack(RY), 0)
        r_ = _grade_de(_gcorr_g(gx, gy, TX, TY, _mascara_molde(TX, TY, Mp)), hh, ww, p0)
        if r_ is None or r_[0]["n_in"] < G["n_in"]:
            break
        G, pk = r_
        nome += "+med"
        pos = posicoes(G, H, W, hh, ww)
    log = []
    res0 = G["res"]
    for _ in range(2):
        r_ = _sub_grade(gx, gy, G, pos, hh, ww, H, W, p0, Mp, log)
        if r_ is None:
            break
        G, pos = r_
    if res0 > CONF["res_max"]:
        return None, "grade torta (resíduo %.2f px)" % res0
    if abs(np.linalg.det(G["B"])) < 1e-3:
        return None, "grade degenerada"
    # a pincelada deslocada por um vetor da grade não pode cair nela mesma (logo de uma cópia com grade falsa e curta;
    # nos mosaicos de verdade a sobreposição medida foi 0,00 em todos; no falso 900256, 0,24)
    sp = _sobreposicao(Mp, G["B"])
    if sp > CONF["sobre_pincel_max"]:
        return None, "pinceladas se sobrepõem na grade (%.2f): não é mosaico" % sp
    rs = _metades(gx, gy, G, pos, hh, ww, np.zeros(2, int), Mp.astype(np.float32), 1)
    if rs and float(np.median([r[1] for r in rs])) < CONF["rho_min"]:
        return None, "cópias não se parecem (rho %.2f)" % float(np.median([r[1] for r in rs]))
    RX, RY = _recortes(gx, pos, hh, ww), _recortes(gy, pos, hh, ww)
    if len(RX) < CONF["min_inteiras"]:
        return None, "poucas cópias inteiras (%d)" % len(RX)
    TX, TY = np.median(np.stack(RX), 0), np.median(np.stack(RY), 0)
    M = _mascara_molde(TX, TY, Mp)
    S = _gcorr_g(gx, gy, TX, TY, M)
    lim = max(CONF["lim_abs"], CONF["lim_rel"] * float(S[y0 + hh, x0 + ww]))
    sob = _sobreposicao(M, G["B"])
    if sob > CONF["sobre_max"]:
        return None, "cópias sobrepostas (%.2f): é uma marca só com partes repetidas" % sob
    v = _nota_pos(S, pos, hh, ww, H, W)
    fin = v[np.isfinite(v)]
    ok = float((fin > lim).mean()) if len(fin) else 0.0
    if ok < CONF["conf_min"]:
        return None, "grade não confere (%.0f%%)" % (100 * ok)
    return dict(x0=x0, y0=y0, hh=hh, ww=ww, B=G["B"], o=G["o"], pos=pos, notas=[float(q) if np.isfinite(q) else 0.0 for q in v],
                molde=nome + ("|" + ",".join(log) if log else ""), conf=ok, n_picos=G["n_in"]), "ok"


# ------------------------------------------------------------------ alfa conjunto e conta
def _tira(img, x, y, hh, ww, m):
    """Recorte (hh+2m, ww+2m) com canto em (x - m, y - m), meio pixel (cúbica); e a máscara do que é foto."""
    M = np.float32([[1, 0, x - m], [0, 1, y - m]])
    fl = INTERP | cv2.WARP_INVERSE_MAP
    P = cv2.warpAffine(img.astype(np.float32), M, (ww + 2 * m, hh + 2 * m), flags=fl, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    V = cv2.warpAffine(np.ones(img.shape[:2], np.float32), M, (ww + 2 * m, hh + 2 * m), flags=fl, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return P, V > 0.999


def _nconv(X, M, sg):
    Mf = M.astype(np.float32)
    d = cv2.GaussianBlur(Mf, (0, 0), sg) + 1e-6
    return np.stack([cv2.GaussianBlur(X[..., c] * Mf, (0, 0), sg) / d for c in range(X.shape[2])], -1), d


def _wmediana(X, Wt):
    o = np.argsort(X, 0)
    Xs = np.take_along_axis(X, o, 0)
    c = np.cumsum(np.take_along_axis(Wt, o, 0), 0)
    k = (c >= 0.5 * c[-1:]).argmax(0)
    return np.where(c[-1] > 0, np.take_along_axis(Xs, k[None], 0)[0], 0.0)


def alfa_conjunto(img, pos, A0, s0, W0, m=6, voltas=3, Wfixo=None):
    """A0: alfa inicial (hh, ww) no quadro. -> dict(a (hh+2m, ww+2m), W, s, s_reg, K) ou None."""
    hh, ww = A0.shape
    Ps, Vs = [], []
    for x, y in pos:
        P, V = _tira(img, x, y, hh, ww, m)
        if V.mean() >= 0.15:
            Ps.append(P)
            Vs.append(V)
    K = len(Ps)
    if K < 3:
        return None
    a = np.zeros((hh + 2 * m, ww + 2 * m), np.float32)
    a[m:m + hh, m:m + ww] = A0
    s = float(s0)
    W = np.asarray(W0, np.float32)
    k3 = np.ones((3, 3), np.uint8)
    for volta in range(voltas):
        fora = cv2.erode((a < 0.06 * s).astype(np.uint8), k3) > 0
        nucleo = cv2.erode((a > 0.85 * s).astype(np.uint8), k3) > 0
        Bs = []
        for P, V in zip(Ps, Vs):
            if volta == 0:
                B, _ = _nconv(P, fora & V, 3.0)
            else:
                J = (P - a[..., None] * W) / np.maximum(1 - a[..., None], 0.05)
                Bf, df = _nconv(P, fora & V, 2.0)
                Bd, dd = _nconv(J, (~fora) & V, 1.5)
                B = (Bf * df[..., None] + Bd * dd[..., None]) / (df + dd + 1e-6)[..., None]
            Bs.append(B)
        if Wfixo is None and nucleo.sum() > 20:
            # força e cor pela reta no miolo de todas as cópias: I = (1 - s)·B + s·W
            Xb = np.concatenate([B[nucleo & V] for B, V in zip(Bs, Vs)])
            Yi = np.concatenate([P[nucleo & V] for P, V in zip(Ps, Vs)])
            if len(Xb) > 200 and float(Xb.std()) > 8:
                ok = np.ones(len(Xb), bool)
                for _ in range(3):
                    Xm, Ym = Xb[ok].mean(0), Yi[ok].mean(0)
                    k = float(((Xb[ok] - Xm) * (Yi[ok] - Ym)).sum() / max(((Xb[ok] - Xm) ** 2).sum(), 1e-6))
                    b = Ym - k * Xm
                    r = np.abs(Yi - k * Xb - b).max(1)
                    ok = r < max(6.0, 2.5 * float(np.median(r[ok])))
                if 0.08 < 1 - k < 0.92:
                    W_n = b / (1 - k)
                    if (W_n > -20).all() and (W_n < 290).all():
                        s, W = float(1 - k), np.clip(W_n, 0, 255).astype(np.float32)
        elif Wfixo is not None:
            W = np.asarray(Wfixo, np.float32)
        E = np.zeros((K,) + a.shape, np.float32)
        Wt = np.zeros((K,) + a.shape, np.float32)
        for k_, (P, V, B) in enumerate(zip(Ps, Vs, Bs)):
            D = W[None, None] - B
            dd = (D * D).sum(2)
            E[k_] = ((P - B) * D).sum(2) / np.maximum(dd, 300.0)
            Wt[k_] = np.where(V, dd, 0)
        a = np.clip(_wmediana(E, Wt), 0, 0.97).astype(np.float32)
    # força do miolo pela reta, fundo só de fora (sem o laço que se confirma sozinho)
    mx = float(a.max())
    nucleo = cv2.erode((a > 0.6 * mx).astype(np.uint8), k3) > 0
    fora = cv2.erode((a < 0.04 * mx).astype(np.uint8), k3) > 0
    num = den = 0.0
    for P, V in zip(Ps, Vs):
        B, d = _nconv(P, fora & V, 3.0)
        sel = nucleo & V & (d > 0.05)
        D = W[None, None] - B
        num += float(((P - B) * D).sum(2)[sel].sum())
        den += float((D * D).sum(2)[sel].sum())
    return dict(a=a, W=W, s=s, K=K, m=m, s_reg=float(num / den) if den > 0 else s)


def colar(H, Wd, a, pos, m):
    """Alfa da foto inteira: o alfa do quadro em cada cópia (meio pixel), máximo onde se encostam."""
    A = np.zeros((H, Wd), np.float32)
    for x, y in pos:
        Ak = cv2.warpAffine(a, np.float32([[1, 0, x - m], [0, 1, y - m]]), (Wd, H), flags=INTERP, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        A = np.maximum(A, Ak)
    return A


def ajustar_posicoes(img, pos, a, W, m, hh, ww, voltas=3, lim=0.75):
    """(Dekel: deslocamento por cópia) meio pixel de cada cópia por Lucas-Kanade da evidência contra o alfa conjunto."""
    W = np.asarray(W, np.float32)
    ay, ax = np.gradient(a)
    mx = float(a.max())
    fora = cv2.erode((a < 0.04 * mx).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    novas = []
    for x, y in pos:
        dx = dy = 0.0
        for _ in range(voltas):
            P, V = _tira(img, x + dx, y + dy, hh, ww, m)
            if V.mean() < 0.3:
                break
            B, d = _nconv(P, fora & V, 3.0)
            D = W[None, None] - B
            dd = (D * D).sum(2)
            e = ((P - B) * D).sum(2) / np.maximum(dd, 300.0)
            w = np.where(V & (d > 0.05), dd, 0) * ((np.abs(ax) + np.abs(ay)) > 0.01 * mx)
            if w.sum() <= 0:
                break
            r = e - a
            A11, A12, A22 = (w * ax * ax).sum(), (w * ax * ay).sum(), (w * ay * ay).sum()
            b1, b2 = -(w * ax * r).sum(), -(w * ay * r).sum()
            det = A11 * A22 - A12 * A12
            if det <= 1e-9:
                break
            ddx = (A22 * b1 - A12 * b2) / det
            ddy = (A11 * b2 - A12 * b1) / det
            dx = float(np.clip(dx + ddx, -lim, lim))
            dy = float(np.clip(dy + ddy, -lim, lim))
            if abs(ddx) < 0.02 and abs(ddy) < 0.02:
                break
        novas.append((x + dx, y + dy))
    return novas


def residuo(R, pos, hh, ww, TX, TY, Mp):
    """Quanto do molde (gradiente mediano) ainda aparece no resultado, nas cópias inteiras (0 = nada)."""
    gx, gy = _grad_img(R)
    RX, RY = _recortes(gx, pos, hh, ww), _recortes(gy, pos, hh, ww)
    nt = float(np.sqrt(((TX * TX + TY * TY) * Mp).sum())) + 1e-6
    v = [float(((X * TX + Y * TY) * Mp).sum()) / (nt * nt) for X, Y in zip(RX, RY)]
    return float(np.median(v)) if v else 1.0


def tirar(img, pos, quadro, pincel, so=None):
    """pos: cantos (float) de TODAS as cópias da grade (o alfa é medido em todas); quadro = (x0, y0, hh, ww) da
    pincelada; so = índices das cópias a tirar (None = todas). -> (foto, alfa, info) ou None."""
    H, Wd = img.shape[:2]
    x0, y0, hh, ww = [int(v) for v in quadro]
    Mp = pincel[y0:y0 + hh, x0:x0 + ww] > 0
    if not Mp.any() or len(pos) < 3:
        return None
    gx, gy = _grad_img(img)
    RX, RY = _recortes(gx, pos, hh, ww), _recortes(gy, pos, hh, ww)
    if not RX:
        return None
    TX, TY = np.median(np.stack(RX), 0), np.median(np.stack(RY), 0)
    m, voltas = CONF["m"], CONF["voltas"]
    melhor = None
    for clara in (True, False):
        Lf = lift(img, CONF["r_lift"], clara)
        R = []
        for x_, y_ in pos:
            P_, V_ = _tira(Lf, x_, y_, hh, ww, 0)
            if V_.mean() >= 0.15:
                R.append(np.where(V_, P_, np.nan))
        if len(R) < 3:
            continue
        Md = np.nan_to_num(np.nanmedian(np.stack(R), 0)) * Mp
        hi = float(np.percentile(Md[Mp], 97))
        if hi <= 0.02:
            continue
        A0 = np.where(Md > 0.3 * hi, np.minimum(Md, hi), 0).astype(np.float32)
        W0 = np.full(3, 255.0 if clara else 0.0, np.float32)
        r = alfa_conjunto(img, pos, A0, hi, W0, m=m, voltas=voltas, Wfixo=W0 if clara else None)
        if r is None:
            continue
        p_ = pos
        for _ in range(CONF["ajuste"]):
            p_ = ajustar_posicoes(img, p_, r["a"], r["W"], m, hh, ww)
            r2 = alfa_conjunto(img, p_, r["a"][m:-m, m:-m], r["s"], r["W"], m=m, voltas=voltas, Wfixo=r["W"] if clara else None)
            if r2 is None:
                break
            r = r2
        A = colar(H, Wd, r["a"], p_ if so is None else [p_[i] for i in so], m)
        s_ = r["s_reg"]
        miolo = cv2.erode((A > 0.5 * s_).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        A = np.clip(np.where(miolo, s_, A), 0, 0.97).astype(np.float32)
        J = (img.astype(np.float32) - A[..., None] * r["W"]) / (1 - A[..., None])
        out = np.where((A > 0.002)[..., None], np.clip(J, 0, 255).astype(np.uint8), img)
        res = residuo(out, pos, hh, ww, TX, TY, Mp)
        inf = dict(clara=clara, residuo=round(res, 3), s=round(float(s_), 3), W=[round(float(v), 1) for v in r["W"]], copias=r["K"], pos=p_)
        if melhor is None or abs(res) < abs(melhor[2]["residuo"]):
            melhor = (out, A, inf)
    return melhor


def molde_figura(img, pos, quadro, pincel):
    """Alfa aproximado de uma cópia (mediana do 'lift' das cópias, lado de maior contraste) para mostrar na tela.
    -> (T (hh, ww) float32, clara)."""
    x0, y0, hh, ww = [int(v) for v in quadro]
    Mp = pincel[y0:y0 + hh, x0:x0 + ww] > 0
    melhor = None
    for clara in (True, False):
        R = _recortes(lift(img, CONF["r_lift"], clara), pos, hh, ww)
        if not R or not Mp.any():
            continue
        Md = np.median(np.stack(R), 0) * Mp
        hi = float(np.percentile(Md[Mp], 97))
        sc = hi - float(np.median(Md[Mp]))
        if melhor is None or sc > melhor[0]:
            melhor = (sc, np.where(Md > 0.3 * hi, np.minimum(Md, hi), 0).astype(np.float32), clara)
    if melhor is None:
        return np.zeros((hh, ww), np.float32), True
    return melhor[1], melhor[2]
