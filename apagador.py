# -*- coding: utf-8 -*-
"""APAGADOR do CIS (Clone Imagem Site) (10/11, pedido do Douglas): tira um objeto pequeno da imagem (a esfera/bolinha que vai passar
a andar) e reconstrói o lugar com o CONTEXTO em volta, sem mancha borrada.

Técnicas usadas juntas (cada uma faz o que faz melhor):
  1. continuação de ESTRUTURA: linhas finas que entram no buraco (órbitas, raios de luz) são achadas fora do
     buraco (crista de brilho), ajustadas por um arco de círculo ou reta e redesenhadas por dentro com a mesma
     largura, cor e brilho medidos de fora;
  2. TEXTURA por exemplos (patch-based, estilo Criminisi/PatchMatch): o buraco é preenchido da borda para dentro
     copiando pedacinhos parecidos da vizinhança (estrelas, poeira, nuvem), não uma média lisa;
  3. três preenchimentos de base (pirâmide push-pull, Telea, Navier-Stokes) — o programa mede qual emenda melhor
     com a borda (média, contraste e textura do anel de dentro × anel de fora) e usa o melhor;
  4. grão: devolve o ruído fino da imagem para o remendo não ficar "liso";
  5. emenda suave (alpha com degradê) para não aparecer o círculo do remendo.
"""
import math
import numpy as np
import cv2


def _anel(mask_shape, cx, cy, r0, r1):
    H, W = mask_shape
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - cx, yy - cy)
    return (d >= r0) & (d < r1)


def _piramide(img, buraco):
    peso = (~buraco).astype(np.float32)
    cor = img.astype(np.float32) * peso[:, :, None]
    niveis = []
    c, p = cor, peso
    while min(p.shape) > 4:
        niveis.append((c, p))
        c = cv2.pyrDown(c)
        p = cv2.pyrDown(p)
    niveis.append((c, p))
    c_ac, p_ac = niveis[-1]
    est = c_ac / np.maximum(p_ac[:, :, None], 1e-4)
    for c, p in reversed(niveis[:-1]):
        est = cv2.pyrUp(est, dstsize=(c.shape[1], c.shape[0]))
        w = np.clip(p * 4, 0, 1)[:, :, None]
        est = (c / np.maximum(p[:, :, None], 1e-4)) * w + est * (1 - w)
    est = np.clip(est, 0, 255).astype(np.uint8)
    return np.where(buraco[:, :, None], est, img)


def _textura(img, buraco, patch=7, busca=None, rng=None):
    """Preenchimento por exemplos: da borda para dentro, cada pedacinho desconhecido recebe o pedacinho conhecido
    mais parecido da vizinhança (SSD só nos pixels conhecidos). Para buracos pequenos (até ~80 px)."""
    out = img.copy().astype(np.float32)
    conhecido = (~buraco).copy()
    H, W = buraco.shape
    h2 = patch // 2
    ys, xs = np.nonzero(buraco)
    if not len(ys):
        return img.copy()
    raio = max(ys.max() - ys.min(), xs.max() - xs.min()) / 2 + 1
    busca = busca or int(max(24, 3.5 * raio))
    # regiões de origem: só pedacinhos 100% conhecidos
    fonte_ok = cv2.erode(conhecido.astype(np.uint8), np.ones((patch, patch), np.uint8)) > 0
    passos = 0
    while (~conhecido).any() and passos < 4000:
        passos += 1
        # borda do que falta (frente de preenchimento), prioridade = quantos vizinhos conhecidos
        falta = (~conhecido).astype(np.uint8)
        borda = falta - cv2.erode(falta, np.ones((3, 3), np.uint8))
        by, bx = np.nonzero(borda)
        if not len(by):
            break
        conf = cv2.blur(conhecido.astype(np.float32), (patch, patch))
        k = int(np.argmax(conf[by, bx]))
        y, x = int(by[k]), int(bx[k])
        y0, y1, x0, x1 = y - h2, y + h2 + 1, x - h2, x + h2 + 1
        if y0 < 0 or x0 < 0 or y1 > H or x1 > W:
            # na beira da imagem: preenche só este pixel com a média dos conhecidos em volta
            ya, yb, xa, xb = max(0, y0), min(H, y1), max(0, x0), min(W, x1)
            m = conhecido[ya:yb, xa:xb]
            if m.any():
                out[y, x] = out[ya:yb, xa:xb][m].mean(axis=0)
            conhecido[y, x] = True
            continue
        alvo = out[y0:y1, x0:x1]
        m = conhecido[y0:y1, x0:x1].astype(np.float32)
        sy0, sy1 = max(0, y - busca), min(H, y + busca + 1)
        sx0, sx1 = max(0, x - busca), min(W, x + busca + 1)
        reg = out[sy0:sy1, sx0:sx1]
        if reg.shape[0] < patch or reg.shape[1] < patch:
            conhecido[y, x] = True
            continue
        try:
            sq = cv2.matchTemplate(reg, alvo, cv2.TM_SQDIFF, mask=np.dstack([m] * 3))
        except Exception:
            sq = cv2.matchTemplate(reg, alvo * m[:, :, None], cv2.TM_SQDIFF)
        ok = fonte_ok[sy0 + h2:sy1 - h2, sx0 + h2:sx1 - h2]
        if ok.shape != sq.shape or not ok.any():
            conhecido[y, x] = True
            continue
        sq = np.where(ok, sq, np.inf)
        # pequeno sorteio entre os 3 melhores: evita repetir sempre o mesmo pedaço (padrão "carimbado")
        plano = sq.ravel()
        idx = np.argpartition(plano, min(3, plano.size - 1))[:3]
        idx = idx[np.isfinite(plano[idx])]
        if not len(idx):
            conhecido[y, x] = True
            continue
        j = int(idx[(rng.integers(len(idx)) if rng is not None else 0)])
        qy, qx = divmod(j, sq.shape[1])
        fonte = reg[qy:qy + patch, qx:qx + patch]
        novo = m[:, :, None] * alvo + (1 - m[:, :, None]) * fonte
        out[y0:y1, x0:x1] = novo
        conhecido[y0:y1, x0:x1] = True
    return np.clip(out, 0, 255).astype(np.uint8)


def _nota_emenda(res, img, buraco, cx, cy, r):
    """Quanto o remendo combina com a borda: média, contraste e textura do anel interno × anel externo (menor = melhor)."""
    dentro = _anel(buraco.shape, cx, cy, 0.35 * r, 0.95 * r) & buraco
    fora = _anel(buraco.shape, cx, cy, 1.05 * r, 1.6 * r) & ~buraco
    if dentro.sum() < 5 or fora.sum() < 5:
        return 0.0
    g_res = cv2.Laplacian(cv2.cvtColor(res, cv2.COLOR_BGR2GRAY), cv2.CV_32F)
    a, b = res[dentro].astype(np.float32), img[fora].astype(np.float32)
    return float(np.abs(a.mean(0) - b.mean(0)).mean() + 0.6 * abs(a.std() - b.std()) +
                 0.4 * abs(np.abs(g_res[dentro]).mean() - np.abs(g_res[fora]).mean()))


def _linhas_que_atravessam(img, cx, cy, r, rmax):
    """Cristas finas de brilho em volta do buraco (órbitas, fios de luz) que continuam por dentro dele.
    Devolve curvas [(tipo, parâmetros, largura, cor_bgr, força)]."""
    H, W = img.shape[:2]
    x0, y0 = max(0, int(cx - rmax)), max(0, int(cy - rmax))
    x1, y1 = min(W, int(cx + rmax) + 1), min(H, int(cy + rmax) + 1)
    rec = img[y0:y1, x0:x1].astype(np.float32)
    V = rec.max(axis=2)
    fundo = cv2.GaussianBlur(V, (0, 0), max(2.0, r * 0.5))
    crista = V - fundo
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    zona = (d > 1.45 * r) & (d < rmax)
    lim = max(10.0, float(np.percentile(crista[zona], 97))) if zona.any() else 255
    pts = np.argwhere((crista > lim) & zona)
    if len(pts) < 10:
        return []
    P = np.c_[pts[:, 1] + x0, pts[:, 0] + y0].astype(np.float64)
    curvas = []
    rng = np.random.default_rng(3)
    usados = np.zeros(len(P), bool)
    for _ in range(3):                     # até 3 linhas diferentes
        livres = np.nonzero(~usados)[0]
        if len(livres) < 10:
            break
        melhor = None
        for _t in range(250):
            a, b, c = P[rng.choice(livres, 3, replace=False)]
            # círculo pelos 3 pontos (ou reta se quase alinhados)
            dd = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
            if abs(dd) < 1e-6:
                continue
            ux = ((a @ a) * (b[1] - c[1]) + (b @ b) * (c[1] - a[1]) + (c @ c) * (a[1] - b[1])) / dd
            uy = ((a @ a) * (c[0] - b[0]) + (b @ b) * (a[0] - c[0]) + (c @ c) * (b[0] - a[0])) / dd
            R = math.hypot(a[0] - ux, a[1] - uy)
            if R < 2 * r:
                continue
            # a curva tem que passar POR DENTRO do buraco
            if abs(math.hypot(cx - ux, cy - uy) - R) > 0.9 * r:
                continue
            res = np.abs(np.hypot(P[livres, 0] - ux, P[livres, 1] - uy) - R)
            inl = livres[res < 1.6]
            if melhor is None or len(inl) > len(melhor[1]):
                melhor = ((ux, uy, R), inl)
        if melhor is None or len(melhor[1]) < max(14, 1.2 * r):
            break
        (ux, uy, R), inl = melhor
        # a linha precisa existir dos DOIS lados do buraco (senão é só algo que encosta)
        ang = np.arctan2(P[inl, 1] - cy, P[inl, 0] - cx)
        tang = math.atan2(cy - uy, cx - ux) + math.pi / 2
        lado = np.cos(ang - tang)
        if (lado > 0.5).sum() < max(5, 0.4 * r) or (lado < -0.5).sum() < max(5, 0.4 * r):
            usados[inl] = True
            continue
        cores = img[P[inl, 1].astype(int), P[inl, 0].astype(int)].astype(np.float32)
        forca = float(np.median(crista[(P[inl, 1] - y0).astype(int), (P[inl, 0] - x0).astype(int)]))
        # largura: perfil perpendicular nos pontos da linha
        larg = []
        for k in inl[:: max(1, len(inl) // 20)]:
            px_, py_ = P[k]
            nx, ny = px_ - ux, py_ - uy
            nn = math.hypot(nx, ny) or 1
            nx, ny = nx / nn, ny / nn
            prof = []
            for t in np.linspace(-4, 4, 17):
                qx, qy = int(round(px_ + nx * t)), int(round(py_ + ny * t))
                if 0 <= qx < W and 0 <= qy < H:
                    prof.append(float(img[qy, qx].max()))
            if len(prof) == 17:
                pr = np.array(prof) - min(prof)
                larg.append(max(1.0, (pr > 0.5 * pr.max()).sum() * 0.5) if pr.max() > 0 else 1.0)
        curvas.append(("arco", (ux, uy, R), float(np.median(larg)) if larg else 1.5, np.median(cores, axis=0), forca))
        usados[inl] = True
    return curvas


def _ajustar_circulo(P):
    """Círculo por mínimos quadrados (Kasa). Devolve (ux, uy, R) ou None."""
    x, y = P[:, 0], P[:, 1]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    bb = x * x + y * y
    try:
        sol, *_ = np.linalg.lstsq(A, bb, rcond=None)
    except Exception:
        return None
    ux, uy, c = sol
    R2 = c + ux * ux + uy * uy
    return (float(ux), float(uy), float(math.sqrt(R2))) if R2 > 0 else None


def _linhas_por_angulo(img, cx, cy, R):
    """(10/11 21:40) Linhas que ATRAVESSAM o buraco, achadas no anel em volta dele: o brilho de crista por ângulo
    mostra por onde cada linha entra; duas entradas quase opostas com a mesma cor = a mesma linha passando por trás.
    Mais confiável que o RANSAC solto quando há texto ou outra esfera perto (o RANSAC achava arcos falsos)."""
    H, W = img.shape[:2]
    r0, r1 = 1.25 * R, 2.4 * R
    j = int(r1) + 3
    x0, y0, x1, y1 = max(0, int(cx - j)), max(0, int(cy - j)), min(W, int(cx + j) + 1), min(H, int(cy + j) + 1)
    rec = img[y0:y1, x0:x1].astype(np.float32)
    V = rec.max(axis=2)
    crista = V - cv2.GaussianBlur(V, (0, 0), max(2.0, R * 0.35))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    ang = (np.degrees(np.arctan2(yy - cy, xx - cx)) + 360) % 360
    anel = (d >= r0) & (d < r1)
    if anel.sum() < 30:
        return []
    nb = 120
    bins = (ang[anel] / 360 * nb).astype(int) % nb
    cr = crista[anel]
    prof = np.zeros(nb)
    for k in range(nb):
        v = cr[bins == k]
        prof[k] = np.percentile(v, 80) if len(v) else 0
    prof = np.maximum(prof - np.median(prof), 0)
    lim = max(6.0, 2.2 * float(np.median(np.abs(prof - np.median(prof))) + 1e-3), 0.35 * prof.max())
    picos = [k for k in range(nb) if prof[k] >= lim and prof[k] >= prof[(k - 1) % nb] and prof[k] >= prof[(k + 1) % nb]]
    picos.sort(key=lambda k: -prof[k])
    usados, curvas = set(), []
    for a in picos:
        if a in usados:
            continue
        melhor = None
        for b in picos:
            if b == a or b in usados:
                continue
            dif = abs(((b - a) * 360 / nb) % 360 - 180)
            if dif < 40 and (melhor is None or prof[b] > prof[melhor]):
                melhor = b
        if melhor is None:
            continue
        sel = np.zeros_like(anel)
        for k in (a, melhor):
            ac = (k + 0.5) * 360 / nb
            da = np.abs((ang - ac + 180) % 360 - 180)
            sel |= anel & (da < 360 / nb * 2.5)
        pts = sel & (crista > 0.5 * lim + 3)
        if pts.sum() < 6:
            continue
        P = np.c_[xx[pts], yy[pts]].astype(np.float64)
        circ = _ajustar_circulo(P)
        if circ is None or circ[2] < 3 * R or abs(math.hypot(cx - circ[0], cy - circ[1]) - circ[2]) > 0.95 * R:
            # quase reta: arco enorme pela reta dos pontos
            c0 = P.mean(axis=0)
            u, sv, vt = np.linalg.svd(P - c0)
            nrm = vt[1]
            dist = float((np.array([cx, cy]) - c0) @ nrm)
            if abs(dist) > 0.95 * R:
                continue
            BIG = 1e5
            circ = (float(c0[0] + nrm[0] * BIG), float(c0[1] + nrm[1] * BIG), BIG)
        cores = img[P[:, 1].astype(int), P[:, 0].astype(int)].astype(np.float32)
        larg = max(1.0, min(0.35 * R, float(np.sqrt(pts.sum() / max(1.0, (r1 - r0) * 2)))))
        curvas.append(("arco", circ, larg, np.median(cores, axis=0), float(prof[a])))
        usados |= {a, melhor}
        if len(curvas) >= 3:
            break
    return curvas


def _dist_curva(shape, curva):
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W]
    ux, uy, R = curva[1]
    return np.abs(np.hypot(xx - ux, yy - uy) - R)


def _tirar_linhas(rec, curvas, b):
    """Imagem SEM as linhas finas (abertura morfológica só em volta delas): base limpa para a textura."""
    out = rec.copy()
    for cv_ in curvas:
        larg = cv_[2]
        k = int(2 * larg + 3) | 1
        aberta = cv2.morphologyEx(rec, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        perto = _dist_curva(b.shape, cv_) < (larg + 2.5)
        out = np.where(perto[:, :, None], np.minimum(out, aberta), out)
    return out


def _perfil_e_redesenho(res, rec, limpa, b, curvas, cx, cy, R):
    """Mede, FORA do buraco, quanto a linha soma de luz em função da distância até ela (perfil real: largura, cor,
    brilho) e redesenha esse mesmo perfil por dentro."""
    out = res.astype(np.float32)
    extra = rec.astype(np.float32) - limpa.astype(np.float32)          # só a luz da linha
    yy, xx = np.mgrid[0:b.shape[0], 0:b.shape[1]]
    dc = np.hypot(xx - cx, yy - cy)
    # (17/11, doug: "linha da órbita ficou grossa/borrada no lugar da esfera") o perfil da linha é medido LONGE do halo
    # da esfera (de 1,7R a 3,6R); perto dela a luz do halo engordava a linha redesenhada
    fora = (~b) & (dc > R * 1.7) & (dc < R * 3.6)
    if fora.sum() < 20:
        fora = (~b) & (dc < R * 2.6)
    for cv_ in curvas:
        d = _dist_curva(b.shape, cv_)
        passos = np.arange(0, 6.5, 0.5)
        perfil = []
        for t in passos:
            m = fora & (np.abs(d - t) < 0.25)
            perfil.append(np.median(extra[m], axis=0) if m.sum() >= 4 else np.zeros(3, np.float32))
        perfil = np.array(perfil, np.float32)
        perfil[perfil < 0] = 0
        idx = np.clip(d / 0.5, 0, len(passos) - 1)
        i0 = np.floor(idx).astype(int); i1 = np.minimum(i0 + 1, len(passos) - 1); t = (idx - i0)[:, :, None]
        luz = perfil[i0] * (1 - t) + perfil[i1] * t
        out = np.where(b[:, :, None], np.clip(out + luz, 0, 255), out)
    return out.astype(np.uint8)


def _tirar_brilho(rec, b, cx, cy, R, ate=3.0):
    """O objeto luminoso ACENDE o fundo em volta (halo). Mede essa luz extra em anéis (mediana por anel = resistente
    a linhas e estrelas) contra o fundo de longe, e tira do contexto: senão fica um "anel de luz" sem a bolinha."""
    H, W = b.shape
    yy, xx = np.mgrid[0:H, 0:W]
    dc = np.hypot(xx - cx, yy - cy)
    f = rec.astype(np.float32)
    longe = (dc >= ate * R) & (dc < (ate + 0.6) * R)
    if longe.sum() < 10:
        return rec, 0.0
    bg = np.median(f[longe], axis=0)
    passos = np.arange(R, ate * R + 1, 1.0)
    ex = []
    for d0 in passos:
        m = (dc >= d0) & (dc < d0 + 1) & ~b
        ex.append(np.median(f[m], axis=0) - bg if m.sum() >= 6 else np.zeros(3, np.float32))
    ex = np.clip(np.array(ex, np.float32), 0, None)
    if len(ex) >= 5:
        ex = cv2.GaussianBlur(ex.reshape(-1, 1, 3), (1, 5), 0).reshape(-1, 3)
    ex *= np.linspace(1, 0, len(ex))[:, None] ** 0.5          # some no fim (sem degrau)
    idx = np.clip(dc - R, 0, len(ex) - 1)
    i0 = np.floor(idx).astype(int); i1 = np.minimum(i0 + 1, len(ex) - 1); t = (idx - i0)[:, :, None]
    luz = ex[i0] * (1 - t) + ex[i1] * t
    zona = ((dc >= R) & (dc < ate * R))[:, :, None]
    out = np.where(zona, np.clip(f - luz, 0, 255), f)
    return out.astype(np.uint8), float(ex.max()) if ex.size else 0.0


def apagar_circulo(img, cx, cy, r, fator=1.35, devolver_info=False, forcar=None):
    """Apaga o disco (cx, cy, r·fator) da imagem e reconstrói pelo contexto. cx, cy, r em pixels da própria imagem."""
    H, W = img.shape[:2]
    R = r * fator + 1.5
    jan = int(R * 4.2 + 16)
    x0, y0, x1, y1 = max(0, int(cx - jan)), max(0, int(cy - jan)), min(W, int(cx + jan) + 1), min(H, int(cy + jan) + 1)
    rec = img[y0:y1, x0:x1].copy()
    lcx, lcy = cx - x0, cy - y0
    buraco = np.zeros(rec.shape[:2], np.uint8)
    cv2.circle(buraco, (int(round(lcx)), int(round(lcy))), int(math.ceil(R)), 1, -1)
    b = buraco > 0
    # 0) tira o halo de luz que o objeto jogava no fundo em volta
    rec_orig = rec
    rec, halo = _tirar_brilho(rec, b, lcx, lcy, R)
    try:
        curvas = _linhas_por_angulo(rec, lcx, lcy, R)
    except Exception:
        curvas = []
    if not curvas:
        try:
            curvas = [c_ for c_ in _linhas_que_atravessam(rec, lcx, lcy, R, min(jan, R * 3.6)) if c_[2] < 0.4 * R]
        except Exception:
            curvas = []
    # base sem as linhas finas: a textura não copia pedaços de órbita para dentro do buraco
    limpa = _tirar_linhas(rec, curvas, b) if curvas else rec
    # (10/11 21:45) fio que só CHEGA na esfera (ex.: a haste que desce até a esfera grande): na borda do buraco o
    # brilho dele não pode vazar para dentro (o preenchimento fazia um "rastro de luz" subindo no lugar da esfera)
    try:
        yy_, xx_ = np.mgrid[0:b.shape[0], 0:b.shape[1]]
        dc_ = np.hypot(xx_ - lcx, yy_ - lcy)
        borda_ = (dc_ >= R) & (dc_ < R + max(3.0, R * 0.25))
        for cv_ in curvas:
            borda_ &= _dist_curva(b.shape, cv_) > cv_[2] + 2.5
        if borda_.sum() > 12:
            Vb = limpa.max(axis=2).astype(np.float32)
            med_ = np.median(limpa[borda_].astype(np.float32), axis=0)
            lim_ = float(np.percentile(Vb[borda_], 60)) + 18
            fio = borda_ & (Vb > lim_)
            if fio.any():
                limpa = limpa.copy()
                limpa[fio] = (0.25 * limpa[fio].astype(np.float32) + 0.75 * med_).astype(np.uint8)
    except Exception:
        pass
    cand = {}
    cand["piramide"] = _piramide(limpa, b)
    m8 = buraco * 255
    cand["telea"] = cv2.inpaint(limpa, m8, max(3, int(R * 0.6)), cv2.INPAINT_TELEA)
    cand["navier"] = cv2.inpaint(limpa, m8, max(3, int(R * 0.6)), cv2.INPAINT_NS)
    if R <= 60:
        patch = 7 if R < 20 else 9
        cand["textura"] = _textura(limpa, b, patch=patch, rng=np.random.default_rng(11))
    notas = {k: _nota_emenda(v, limpa, b, lcx, lcy, R) for k, v in cand.items()}
    if "textura" in notas and R >= 22:
        notas["textura"] *= 0.85       # a textura não deixa mancha lisa (a régua da emenda nem sempre enxerga isso)
    ordem_ = sorted(notas, key=notas.get)
    if forcar in cand:
        escolha = forcar
    elif isinstance(forcar, int) and forcar > 0:       # "ainda não ficou bom": a próxima técnica da fila
        escolha = ordem_[forcar % len(ordem_)]
    else:
        escolha = ordem_[0]
    res = cand[escolha]
    if curvas:
        res = _perfil_e_redesenho(res, rec, limpa, b, curvas, lcx, lcy, R)
    # grão fino
    ruido = rec.astype(np.float32) - cv2.GaussianBlur(rec, (0, 0), 1.5).astype(np.float32)
    nivel = float(np.abs(ruido[_anel(b.shape, lcx, lcy, R, R * 1.8) & ~b]).mean()) if (~b).any() else 0
    if escolha != "textura" and nivel > 0.5:
        grao = np.random.default_rng(5).normal(0, nivel * 0.8, rec.shape[:2]).astype(np.float32)
        res = np.where(b[:, :, None], np.clip(res.astype(np.float32) + grao[:, :, None], 0, 255), res).astype(np.uint8)
    # emenda suave
    a = cv2.GaussianBlur(b.astype(np.float32), (0, 0), max(0.8, R * 0.08))
    a = np.clip(a * 1.4, 0, 1)[:, :, None]
    mix = (rec.astype(np.float32) * (1 - a) + res.astype(np.float32) * a).astype(np.uint8)   # rec já sem o halo
    out = img.copy()
    out[y0:y1, x0:x1] = mix
    if devolver_info:
        return out, dict(tecnica=escolha, notas={k: round(v, 2) for k, v in notas.items()}, linhas=len(curvas), halo=round(halo, 1))
    return out
