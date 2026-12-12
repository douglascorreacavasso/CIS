# -*- coding: utf-8 -*-
"""
Vetorizador de objetos luminosos (neon + vidro) -> SVG multicamadas, medido da própria imagem.

Esfera:
  1 halo        brilho de fora (gradiente radial com a cor e a força medidas fora da borda)
  2 corpo       gradiente radial com a cor medida anel por anel (centro -> borda)
  3 luz         traços coloridos (rede, órbitas, ícone) vetorizados do brilho local, cada um com a própria cor
  4 borda neon  anel com a cor/espessura medidas na borda, com brilho
  5 núcleo      partes quase brancas (letra, estrela, reflexo do vidro) vetorizadas por cima
  6 vidro       reflexo suave medido (quando existe brilho claro no alto da esfera)
Botão/painel: medidas para CSS (borda, brilho externo, gradiente do preenchimento, brilho interno)
"""
import math
import numpy as np
import cv2

_ID = [0]


def _nid(p):
    _ID[0] += 1
    return "%s%d" % (p, _ID[0])


def _hex(c):
    c = [int(max(0, min(255, v))) for v in c]
    return "#%02x%02x%02x" % tuple(c)


def _bgr2rgb(px):
    return [int(px[2]), int(px[1]), int(px[0])]


def _caminhos(mask, ox=0.0, oy=0.0, eps=0.7, area_min=3.0, max_pts=6000):
    """Contornos (com furos) de uma máscara -> lista de (d, contorno_externo_idx)."""
    cnts, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None:
        return []
    grupos = []
    total = 0
    for i, c in enumerate(cnts):
        if hier[0][i][3] != -1:
            continue
        if cv2.contourArea(c) < area_min:
            continue
        partes = [c]
        f = hier[0][i][2]
        while f != -1:
            if cv2.contourArea(cnts[f]) >= area_min:
                partes.append(cnts[f])
            f = hier[0][f][0]
        d = []
        for p in partes:
            a = cv2.approxPolyDP(p, eps, True)[:, 0, :]
            if len(a) < 3:
                continue
            total += len(a)
            d.append("M" + "L".join("%.1f %.1f" % (x + ox, y + oy) for x, y in a) + "Z")
        if d:
            grupos.append(("".join(d), c))
        if total > max_pts:
            break
    return grupos


def _cor_contorno(rec, mask, c):
    m = np.zeros(mask.shape, np.uint8)
    cv2.drawContours(m, [c], -1, 1, -1)
    m &= mask.astype(np.uint8)
    px = rec[m > 0]
    if len(px) == 0:
        return [255, 255, 255]
    # cor "acesa": mediana da metade mais clara do traço
    v = px.max(axis=1)
    px = px[v >= np.percentile(v, 50)]
    return _bgr2rgb(np.median(px, axis=0))


def refinar_circulo(img, cx, cy, r, n=96, Vb=None):
    """Acha a borda real da esfera por raios: onde o brilho mais cai saindo do centro. Devolve cx, cy, r, acerto."""
    H, W = img.shape[:2]
    V = Vb if Vb is not None else cv2.GaussianBlur(img.max(axis=2).astype(np.float32), (0, 0), max(1.0, r / 60))
    ts = np.linspace(0.6, 1.35, 76)
    pts = []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        xs = np.clip(cx + ts * r * np.cos(a), 0, W - 1).astype(int)
        ys = np.clip(cy + ts * r * np.sin(a), 0, H - 1).astype(int)
        prof = V[ys, xs]
        dv = np.diff(prof)
        i = int(np.argmin(dv))
        if dv[i] < -2.5:
            t = (ts[i] + ts[i + 1]) / 2
            pts.append((cx + t * r * np.cos(a), cy + t * r * np.sin(a)))
    if len(pts) < n * 0.4:
        return cx, cy, r, 0.0
    P = np.array(pts)
    for _ in range(3):
        A_ = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
        b = (P ** 2).sum(1)
        sol, *_ = np.linalg.lstsq(A_, b, rcond=None)
        ncx, ncy = sol[0], sol[1]
        nr = math.sqrt(max(1.0, sol[2] + ncx ** 2 + ncy ** 2))
        res = np.abs(np.hypot(P[:, 0] - ncx, P[:, 1] - ncy) - nr)
        lim = max(2.0, np.percentile(res, 70))
        P = P[res <= lim]
        if len(P) < 12:
            break
    acerto = float((np.abs(np.hypot(np.array(pts)[:, 0] - ncx, np.array(pts)[:, 1] - ncy) - nr) < max(3, 0.06 * nr)).mean())
    if abs(nr - r) > 0.4 * r or math.hypot(ncx - cx, ncy - cy) > 0.4 * r:
        return cx, cy, r, acerto * 0.5
    return float(ncx), float(ncy), float(nr), acerto


def medir_esfera(img, cx, cy, r):
    """Medidas da esfera: perfil radial, halo, borda, máscaras de luz e de núcleo."""
    H, W = img.shape[:2]
    R = 1.5 * r
    x0, y0 = int(max(0, math.floor(cx - R))), int(max(0, math.floor(cy - R)))
    x1, y1 = int(min(W, math.ceil(cx + R))), int(min(H, math.ceil(cy + R)))
    rec = img[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / r
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
    V = hsv[:, :, 2].astype(np.float32)
    S = hsv[:, :, 1].astype(np.float32)
    # fundo local (anel de fora)
    anel_fundo = (d > 1.38) & (d <= 1.5)
    vb = float(np.median(V[anel_fundo])) if anel_fundo.any() else float(np.percentile(V, 10))
    # 2 corpo: anel a anel, sem os traços claros
    corpo = []
    base = cv2.morphologyEx(V.astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, int(r / 8)) | 1,) * 2)).astype(np.float32)
    for k in range(16):
        m = (d >= k / 16) & (d < (k + 1) / 16)
        if m.sum() < 4:
            continue
        # só o "fundo" do vidro (sem as linhas de luz): onde o pixel está perto da base aberta
        sel = (V - base)[m] < 12
        px = rec[m][sel] if sel.sum() > 3 else rec[m]
        corpo.append(((k + 0.5) / 16, _bgr2rgb(np.median(px, axis=0))))
    # lado mais claro do corpo vira o foco do gradiente
    mm = (d < 0.9)
    fx = fy = 0.0
    if mm.any():
        wgt = base[mm] - base[mm].mean()
        fx = float(np.clip(((xx[mm] - cx) * wgt).sum() / (np.abs(wgt).sum() * r + 1e-6), -0.35, 0.35))
        fy = float(np.clip(((yy[mm] - cy) * wgt).sum() / (np.abs(wgt).sum() * r + 1e-6), -0.35, 0.35))
    # 4 borda: raio exato onde o brilho do anel é máximo perto de 1
    melhor, raio_borda = -1, 1.0
    for t in np.linspace(0.86, 1.1, 13):
        m = (d >= t - 0.02) & (d < t + 0.02)
        if m.sum() < 8:
            continue
        val = float(np.percentile(V[m], 75))
        if val > melhor:
            melhor, raio_borda = val, t
    m = (d >= raio_borda - 0.04) & (d < raio_borda + 0.04)
    vv = V[m]
    cor_borda = _bgr2rgb(np.median(rec[m][vv >= np.percentile(vv, 80)], axis=0)) if m.any() else [255, 255, 255]
    if m.any():
        sm = (vv >= np.percentile(vv, 40)) & (vv <= np.percentile(vv, 75)) & (S[m] > 90)
        cor_halo_borda = _bgr2rgb(np.median(rec[m][sm], axis=0)) if sm.sum() > 5 else cor_borda
    else:
        cor_halo_borda = cor_borda
    larg_borda = 0.035
    if m.any():
        perfil = [float(np.percentile(V[(d >= t - 0.01) & (d < t + 0.01)], 70)) if ((d >= t - 0.01) & (d < t + 0.01)).any() else 0
                  for t in np.linspace(raio_borda - 0.12, raio_borda + 0.12, 25)]
        pico = max(perfil)
        acima = sum(1 for p in perfil if p >= pico - 0.35 * (pico - vb))
        larg_borda = max(0.015, min(0.12, acima * 0.01))
    # 1 halo: força e cor fora da borda
    halo = []
    for t in np.linspace(1.0, 1.45, 10):
        m = (d >= t) & (d < t + 0.05)
        if m.sum() < 8:
            continue
        vv = V[m]
        # percentil baixo: ignora contas e órbitas que passam pelo anel; só o brilho difuso conta
        a = float(np.clip((np.percentile(vv, 30) - vb) / max(1.0, 255 - vb) * 0.9, 0, 0.5))
        cor = _bgr2rgb(np.median(rec[m][vv >= np.percentile(vv, 50)], axis=0))
        halo.append((t, cor, a))
    # 3 luz: traços finos mais claros que a vizinhança (rede, ícone, órbitas que cruzam) = "top-hat"
    dentro = d <= raio_borda + 0.02
    V8 = V.astype(np.uint8)
    luz = np.zeros(V.shape, bool)
    for kk, lim in ((max(3, int(r / 22)), 9), (max(5, int(r / 8)), 16)):
        el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kk | 1, kk | 1))
        th = cv2.morphologyEx(V8, cv2.MORPH_TOPHAT, el).astype(np.float32)
        luz |= (th > lim) & (V > 90)
    luz &= dentro
    luz = cv2.morphologyEx(luz.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    # 5 núcleo: quase branco
    nucleo = (V > 210) & (S < 95) & (d <= raio_borda + 0.05)
    nucleo = cv2.morphologyEx(nucleo.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    # 6 vidro: brilho claro no quarto de cima?
    alto = (d < 0.85) & (yy < cy - 0.25 * r)
    vidro = 0.0
    if alto.any() and corpo:
        vidro = float(np.clip((np.percentile(V[alto], 70) - np.median(V[d < 0.85])) / 255 * 2.2, 0, 0.45))
    return dict(caixa=[x0, y0, x1 - x0, y1 - y0], rec=rec, cx=cx - x0, cy=cy - y0, r=r, vb=vb,
                corpo=corpo, halo=halo, raio_borda=raio_borda, cor_borda=cor_borda, larg_borda=larg_borda, cor_halo_borda=cor_halo_borda,
                luz=luz, nucleo=nucleo, vidro=vidro, fx=fx, fy=fy)


def svg_esfera(img, cx, cy, r, rotulo="esfera", com_animacao=True):
    """Devolve (svg, caixa_px) da esfera multicamadas."""
    m = medir_esfera(img, cx, cy, r)
    x0, y0, w, h = m["caixa"]
    c_x, c_y, rr = m["cx"], m["cy"], m["r"]
    gid, hid, fid, fid2, vid = _nid("c"), _nid("h"), _nid("f"), _nid("f"), _nid("v")
    stops = "".join('<stop offset="%.3f" stop-color="%s"/>' % (o, _hex(c)) for o, c in m["corpo"])
    if m["halo"]:
        t0 = m["halo"][0]
        hs = '<stop offset="0" stop-color="%s" stop-opacity="%.2f"/>' % (_hex(t0[1]), t0[2])
        hs += "".join('<stop offset="%.3f" stop-color="%s" stop-opacity="%.2f"/>' % (t / 1.5, _hex(c), a) for t, c, a in m["halo"])
        hs += '<stop offset="1" stop-color="%s" stop-opacity="0"/>' % _hex(m["halo"][-1][1])
    else:
        hs = '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
    blur1 = max(0.6, rr * 0.022)
    blur2 = max(0.4, rr * 0.012)
    camadas = []
    camadas.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#%s)"/>' % (c_x, c_y, rr * 1.5, hid))
    camadas.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#%s)"/>' % (c_x, c_y, rr * m["raio_borda"], gid))
    # luz colorida: cada traço com a cor dele
    luz = []
    for dpath, cnt in _caminhos(m["luz"], eps=0.6):
        luz.append('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (dpath, _hex(_cor_contorno(m["rec"], m["luz"], cnt))))
    if luz:
        camadas.append('<g class="luz" filter="url(#%s)">%s</g>' % (fid, "".join(luz)))
    # borda neon = faixa colorida com brilho + fio claro no meio
    lb = min(0.055, m["larg_borda"])
    camadas.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%.2f" filter="url(#%s)" class="borda"/>' % (
        c_x, c_y, rr * m["raio_borda"], _hex(m["cor_halo_borda"]), rr * lb, fid))
    camadas.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%.2f" stroke-opacity=".85" class="borda-fio"/>' % (
        c_x, c_y, rr * m["raio_borda"], _hex(m["cor_borda"]), max(0.8, rr * lb * 0.3)))
    nuc = []
    for dpath, cnt in _caminhos(m["nucleo"], eps=0.5, area_min=2):
        nuc.append('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (dpath, _hex(_cor_contorno(m["rec"], m["nucleo"], cnt))))
    if nuc:
        camadas.append('<g class="nucleo" filter="url(#%s)">%s</g>' % (fid2, "".join(nuc)))
    if m["vidro"] > 0.03:
        camadas.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="url(#%s)" class="vidro"/>' % (
            c_x - rr * 0.25, c_y - rr * 0.42, rr * 0.5, rr * 0.3, vid))
    defs = ('<defs><radialGradient id="%s" gradientUnits="userSpaceOnUse" cx="%.1f" cy="%.1f" r="%.1f" fx="' + "%.1f" % (c_x + m["fx"] * rr) +
            '" fy="' + "%.1f" % (c_y + m["fy"] * rr) + '">%s</radialGradient>'
            '<radialGradient id="%s" gradientUnits="userSpaceOnUse" cx="%.1f" cy="%.1f" r="%.1f">%s</radialGradient>'
            '<radialGradient id="%s"><stop offset="0" stop-color="#fff" stop-opacity="%.2f"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            '<filter id="%s" x="-30%%" y="-30%%" width="160%%" height="160%%"><feGaussianBlur stdDeviation="%.2f" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<filter id="%s" x="-30%%" y="-30%%" width="160%%" height="160%%"><feGaussianBlur stdDeviation="%.2f" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>') % (
        gid, c_x, c_y, rr * m["raio_borda"], stops, hid, c_x, c_y, rr * 1.5, hs, vid, m["vidro"], fid, blur1, fid2, blur2)
    svg = '<svg class="esfera-svg" viewBox="0 0 %d %d" preserveAspectRatio="none" role="img" aria-label="%s">%s%s</svg>' % (
        w, h, rotulo.replace('"', "'"), defs, "".join(camadas))
    return svg, [x0, y0, w, h], m


def svg_detalhe(img, cx, cy, r):
    """Só o detalhe luminoso de dentro da esfera (rede, ícone, letra), vetorizado, numa viewBox 0 0 2r 2r."""
    m = medir_esfera(img, cx, cy, r)
    x0, y0, w, h = m["caixa"]
    ox, oy = m["cx"] - r, m["cy"] - r          # canto da caixa 2r×2r dentro do recorte
    fid, fid2 = _nid("d"), _nid("d")
    # para o detalhe só os traços nítidos (rede/ícone/letra): limiar mais alto que o da medição
    V8 = cv2.cvtColor(m["rec"], cv2.COLOR_BGR2HSV)[:, :, 2]
    yy, xx = np.mgrid[0:h, 0:w]
    dentro = np.hypot(xx - m["cx"], yy - m["cy"]) <= r * 0.97
    luz = np.zeros(V8.shape, bool)
    # rede fina: núcleo fino (kernel pequeno) + ícone/letra (kernel maior, mais exigente)
    for kk, lim, vmin in ((max(3, int(r / 30)), 14, 150), (max(5, int(r / 9)), 45, 185)):
        el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kk | 1, kk | 1))
        th = cv2.morphologyEx(V8, cv2.MORPH_TOPHAT, el).astype(np.float32)
        luz |= (th > lim) & (V8 > vmin)
    luz &= dentro
    S8 = cv2.cvtColor(m["rec"], cv2.COLOR_BGR2HSV)[:, :, 1]
    nucleo = (V8 > 228) & (S8 < 80) & dentro
    nucleo = cv2.morphologyEx(nucleo.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    partes = []
    for msk, cls, f in ((luz, "luz", fid), (nucleo, "nucleo", fid2)):
        ds = []
        for dpath, cnt in _caminhos(msk, ox=-ox, oy=-oy, eps=0.6, area_min=2):
            ds.append('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (dpath, _hex(_cor_contorno(m["rec"], msk, cnt))))
        if ds:
            partes.append('<g class="%s" filter="url(#%s)">%s</g>' % (cls, f, "".join(ds)))
    if not partes:
        return ""
    return ('<svg viewBox="0 0 %d %d" preserveAspectRatio="none"><defs>'
            '<filter id="%s" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="%.2f" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<filter id="%s" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="%.2f" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<clipPath id="%sc"><circle cx="%.1f" cy="%.1f" r="%.1f"/></clipPath></defs><g clip-path="url(#%sc)" opacity=".9">%s</g></svg>') % (
        int(2 * r), int(2 * r), fid, max(0.5, r * 0.009), fid2, max(0.4, r * 0.008), fid, r, r, r * 0.97, fid, "".join(partes))


def _paths_norm(mask, cx, cy, r, eps=0.6, area_min=2, esc=1000.0):
    """Contornos da máscara (coordenadas do recorte) -> paths numa viewBox 0..esc centrada na esfera (raio = esc/2)."""
    ds = []
    f = esc / (2.0 * r)
    cnts, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None:
        return ds
    for i, c in enumerate(cnts):
        if cv2.contourArea(c) < area_min:
            continue
        a = cv2.approxPolyDP(c, eps, True)[:, 0, :].astype(np.float32)
        if len(a) < 3:
            continue
        ds.append("M" + "L".join("%.1f %.1f" % ((x - (cx - r)) * f, (y - (cy - r)) * f) for x, y in a) + "Z")
    return ds


def camadas_esfera(img, cx, cy, r, rb=1.0, debug=None):
    """Separa o que há dentro da esfera em 3 camadas vetoriais: rede (linhas finas), símbolo (ícone) e letra.
    Devolve dict com paths numa viewBox 0..1000 (centro 500,500, raio da esfera achada = 500) e medidas."""
    H, W = img.shape[:2]
    R = r * 1.02
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    ccx, ccy = cx - x0, cy - y0
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
    V8, S8 = hsv[:, :, 2], hsv[:, :, 1]
    h, w = V8.shape
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - ccx, yy - ccy) / r
    dentro = d <= rb * 0.97
    area_esf = math.pi * (r * rb) ** 2
    # --- letra: blocos quase brancos, grandes, na metade de baixo
    nuc = ((V8 > 225) & (S8 < 85) & dentro).astype(np.uint8)
    nuc = cv2.morphologyEx(nuc, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(nuc, 8)
    letra = np.zeros_like(nuc)
    simb_branco = np.zeros_like(nuc)
    for i in range(1, n):
        a = st[i, 4]
        if a < 0.0015 * area_esf:
            continue
        if cen[i][1] > ccy - 0.05 * r and a >= 0.006 * area_esf:
            letra[lab == i] = 1
        else:
            simb_branco[lab == i] = 1
    # --- "brancura": o que é luz (rede, ícone, letra) é mais BRANCO que o corpo (o corpo é saturado), mesmo quando o brilho é igual
    Wc = (V8.astype(np.float32) * (255.0 - S8.astype(np.float32)) / 255.0)
    Wc8 = np.clip(Wc, 0, 255).astype(np.uint8)
    el2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(r / 22)) | 1,) * 2)
    th2 = cv2.morphologyEx(Wc8, cv2.MORPH_TOPHAT, el2).astype(np.float32)
    finas = ((th2 > 10) & (Wc > 60) & (V8 > 120) & dentro & (letra == 0)).astype(np.uint8)
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, int(r / 8)) | 1,) * 2)
    th = cv2.morphologyEx(Wc8, cv2.MORPH_TOPHAT, el).astype(np.float32)
    grossas = ((th > 28) & (Wc > 90) & (V8 > 170) & dentro & (letra == 0)).astype(np.uint8)
    # --- região do ícone: aglomerado de traços brancos no alto/centro (a rede é rala e espalhada)
    k = max(3, int(r / 14)) | 1
    miolo_zona = (d <= 0.82 * rb).astype(np.uint8)          # o brilho do aro fica de fora (aro + glow começam ~0.85 rb)
    # só junta (dilata) os traços GROSSOS: o ícone tem traço grosso e vira um bloco compacto; a rede é fina e espalhada
    def _regiao_de(mask):
        agl = cv2.dilate(mask & miolo_zona, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        n, lab, st, cen = cv2.connectedComponentsWithStats(agl, 8)
        reg = np.zeros_like(agl)
        cand = []
        for i in range(1, n):
            x_, y_, w_, h_, a = st[i]
            if a < 0.012 * area_esf or a > 0.65 * area_esf:
                continue
            if math.hypot(cen[i][0] - ccx, cen[i][1] - (ccy - 0.3 * r)) > 0.55 * r:
                continue
            if max(w_, h_) > 1.25 * r:          # emaranhado espalhado: não é ícone
                continue
            cand.append((a, i))
        for _, i in sorted(cand, reverse=True)[:2]:
            reg[lab == i] = 1
        return reg
    regiao = _regiao_de(grossas | simb_branco)
    if regiao.sum() == 0:
        regiao = _regiao_de(grossas | finas | simb_branco)
    kk = max(3, int(r / 28)) | 1
    regiao = cv2.dilate(regiao, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kk, kk)))
    # o ícone fica no miolo: nada perto do aro entra (o brilho do aro é desenhado pelo motor 3D, não pelo símbolo)
    disco = ((np.hypot(xx - ccx, yy - (ccy - 0.28 * r)) <= 0.62 * r) & (d <= 0.72 * rb)).astype(np.uint8)
    regiao &= disco
    # símbolo = traços finos brancos + traços grossos que são FORMA (solidez baixa; mancha cheia de brilho sai) + miolo branco
    n3, lab3, st3, _ = cv2.connectedComponentsWithStats((grossas & regiao).astype(np.uint8), 8)
    def _solidez_nucleo(comp):
        """Solidez calculada no NÚCLEO branco do componente (tira o brilho difuso que gruda em volta e engana a forma)."""
        core = (comp & (Wc8 > 200)).astype(np.uint8)
        core = cv2.morphologyEx(core, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        alvo = core if core.sum() >= 20 else comp.astype(np.uint8)
        cnts, _ = cv2.findContours(alvo, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return 1.0, alvo
        c = max(cnts, key=cv2.contourArea)
        return float(alvo.sum()) / max(1.0, cv2.contourArea(cv2.convexHull(c))), alvo
    grossos_forma = np.zeros_like(grossas)
    for i in range(1, n3):
        a = st3[i, 4]
        if a < 0.002 * area_esf:
            continue
        comp = (lab3 == i)
        sol, nucleo_c = _solidez_nucleo(comp)
        # forma (solidez baixa no núcleo) OU traço muito branco e forte (glifo cheio como o cérebro): fica; mancha de brilho fraca: sai
        forte = float(np.median(th[comp])) > 60 and float(np.median(Wc[comp])) > 140
        if sol < 0.8:
            grossos_forma[nucleo_c > 0] = 1      # só o núcleo (a forma), sem o brilho grudado
        elif forte:
            grossos_forma[comp] = 1
    # miolo branco: só o núcleo pequeno (ponto do átomo) ou forma de solidez baixa; mancha grande cheia é brilho, não símbolo
    n4, lab4, st4, _ = cv2.connectedComponentsWithStats(simb_branco, 8)
    branco_ok = np.zeros_like(simb_branco)
    for i in range(1, n4):
        a = st4[i, 4]
        comp = (lab4 == i)
        sol, nucleo_c = _solidez_nucleo(comp)
        if a <= 0.006 * area_esf:
            branco_ok[comp] = 1
        elif sol < 0.8:
            branco_ok[nucleo_c > 0] = 1
    simbolo = ((finas | grossos_forma | branco_ok) & regiao).astype(np.uint8)
    simbolo = cv2.morphologyEx(simbolo, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))
    # --- rede: linhas finas brancas fora do ícone e da letra
    rede = (finas & (regiao == 0)).astype(np.uint8)
    densidade = float(rede.sum()) / max(1.0, dentro.sum())
    # cor da rede: mediana dos pixels de rede
    if rede.sum() > 10:
        b_, g_, r_ = np.median(rec[rede > 0], axis=0)
        cor_rede = [int(r_), int(g_), int(b_)]
    else:
        cor_rede = [255, 255, 255]
    if simbolo.sum() > 10:
        b_, g_, r_ = np.percentile(rec[simbolo > 0], 80, axis=0)
        cor_simb = [int(r_), int(g_), int(b_)]
    else:
        cor_simb = [255, 255, 255]
    # letra como texto? mede caixa para o tamanho da fonte
    caixa_letra = None
    if letra.sum() > 0:
        ys, xs = np.nonzero(letra)
        caixa_letra = [float(xs.min() - (ccx - r)) / (2 * r), float(ys.min() - (ccy - r)) / (2 * r),
                       float(xs.max() - xs.min()) / (2 * r), float(ys.max() - ys.min()) / (2 * r)]
    if debug is not None:
        debug.update(rec=rec, regiao=regiao, grossas=grossas, finas=finas, simb_branco=simb_branco, grossos_forma=grossos_forma,
                     branco_ok=branco_ok, letra=letra, simbolo=simbolo, rede=rede, rb=rb)
    return dict(_mask_simbolo=simbolo.copy(), _mask_letra=letra.copy(), _mask_regiao=regiao.copy(),
                rede=_paths_norm(rede, ccx, ccy, r, eps=0.5, area_min=1.5), simbolo=_paths_norm(simbolo, ccx, ccy, r, eps=0.5, area_min=2),
                letra=_paths_norm(letra, ccx, ccy, r, eps=0.4, area_min=2), densidade=densidade, cor_rede=cor_rede, cor_simb=cor_simb,
                caixa_letra=caixa_letra, n_rede=int(rede.sum()), n_simb=int(simbolo.sum()), n_letra=int(letra.sum()))


def satelites_em_volta(img, cx, cy, r, rb, W):
    """Bolinhas luminosas (esferas pequenas) em volta de uma esfera grande: redondas, claras e saturadas (ou brancas)."""
    H, Wimg = img.shape[:2]
    R = 2.4 * r
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(Wimg, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
    S8, V8 = hsv[:, :, 1], hsv[:, :, 2]
    m = (((S8 > 50) & (V8 > 150)) | (V8 > 225)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
    saida = []
    rmin, rmax = 0.005 * W, 0.03 * W
    for i in range(1, n):
        x, y, w, h, a = st[i]
        rr = math.sqrt(a / math.pi)
        if rr < rmin or rr > rmax or min(w, h) < 0.6 * max(w, h):
            continue
        gcx, gcy = cen[i][0] + x0, cen[i][1] + y0
        dist = math.hypot(gcx - cx, gcy - cy)
        if dist < (rb + 0.08) * r or dist > 2.3 * r:
            continue
        comp = (lab[y:y + h, x:x + w] == i).astype(np.uint8)
        cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cnts:
            continue
        c = max(cnts, key=cv2.contourArea)
        per = cv2.arcLength(c, True)
        circ = 4 * math.pi * a / max(1.0, per * per)
        if circ < 0.5:
            continue
        px = rec[lab == i]
        sat = cv2.cvtColor(px.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV)[:, 0, 1]
        sel = px[sat >= np.percentile(sat, 75)] if (sat > 60).sum() > 5 else px
        b_, g_, r_ = np.median(sel, axis=0)
        saida.append(dict(cx=float(gcx), cy=float(gcy), r=float(rr), cor=[int(r_), int(g_), int(b_)], circ=round(float(circ), 2)))
    # (10/11) contas presas nas linhas de órbita: a mancha clara se liga à linha e não passa no teste de redondeza;
    # o círculo pela borda (Hough) acha cada uma (página 12: 3 → 41 contas nas 3 esferas)
    try:
        g = cv2.GaussianBlur(cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY), (0, 0), 1.5)
        cs = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, dp=1, minDist=max(4, int(0.12 * r)), param1=90, param2=22,
                              minRadius=max(3, int(0.05 * r)), maxRadius=max(5, int(0.2 * r)))
    except Exception:
        cs = None
    for x, y, rr in (cs[0] if cs is not None else []):
        gcx, gcy = float(x) + x0, float(y) + y0
        dist = math.hypot(gcx - cx, gcy - cy)
        if dist < max(1.02, rb + 0.08) * r or dist > 2.4 * r:
            continue
        if any(math.hypot(gcx - q["cx"], gcy - q["cy"]) < 1.2 * max(rr, q["r"]) for q in saida):
            continue
        yi, xi = int(y), int(x)
        nucleo = rec[max(0, yi - 2):yi + 3, max(0, xi - 2):xi + 3]
        if nucleo.size == 0 or float(nucleo.max(axis=2).mean()) < 170:
            continue
        mk = np.zeros(rec.shape[:2], np.uint8)
        cv2.circle(mk, (xi, yi), max(2, int(rr)), 1, -1)
        px = rec[mk > 0]
        sat = cv2.cvtColor(px.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV)[:, 0, 1]
        sel = px[sat >= np.percentile(sat, 75)] if (sat > 60).sum() > 5 else px
        b_, g_, r_ = np.median(sel, axis=0)
        saida.append(dict(cx=gcx, cy=gcy, r=float(rr), cor=[int(r_), int(g_), int(b_)], circ=1.0, hough=True))
    return saida


def aneis_da_imagem(img, cx, cy, r, rb, outras=(), max_aneis=3):
    """LINHAS de órbita desenhadas na imagem em volta de uma esfera (10/11, Douglas: "fazer o percurso dessa linha").
    Procura elipses centradas na esfera (inclinação ±45°, achatamento 0,12–0,7, tamanho 1,05–2,4 raios) e mede a
    linha clara (top-hat do brilho) ao longo de cada uma, fora do disco da esfera e das outras esferas.
    Devolve até max_aneis anéis diferentes: dict(a, b em px, ang graus, forca, cor, larg)."""
    H, W = img.shape[:2]
    R = 2.6 * r
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    V = rec.max(axis=2)
    k = max(5, int(r / 8)) | 1
    th = cv2.morphologyEx(V, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    th = cv2.GaussianBlur(th, (0, 0), 1.0)
    hh, ww = th.shape
    t = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    ct, st = np.cos(t), np.sin(t)
    achados = []
    for ang in range(-45, 46, 3):
        an = math.radians(ang); ca, sa = math.cos(an), math.sin(an)
        for ach in np.arange(0.12, 0.71, 0.04):
            for a in np.arange(1.05, 2.41, 0.04):
                A_, B_ = a * r, a * r * ach
                X = cx + A_ * ct * ca - B_ * st * sa
                Y = cy + A_ * ct * sa + B_ * st * ca
                ok = (np.hypot(X - cx, Y - cy) > rb * r * 1.04) & (X >= x0) & (X < x1 - 1) & (Y >= y0) & (Y < y1 - 1)
                for (ox, oy, orr) in outras:
                    ok &= np.hypot(X - ox, Y - oy) > orr * 1.05
                if ok.sum() < 60:
                    continue
                v = th[(Y[ok] - y0).astype(int), (X[ok] - x0).astype(int)]
                # linha de verdade: clara em boa parte do caminho (mediana), não só em alguns pontos
                forca = float(np.percentile(v, 60))
                achados.append((forca, ang, float(ach), float(a)))
    if not achados:
        return []
    achados.sort(key=lambda q: -q[0])
    aneis = []
    for forca, ang, ach, a in achados:
        if forca < 18:
            break
        if any(abs(ang - g["ang"]) < 10 and abs(ach - g["b"] / g["a"]) < 0.1 and abs(a * r - g["a"]) < 0.15 * r for g in aneis):
            continue
        an = math.radians(ang)
        X = cx + a * r * ct * math.cos(an) - a * r * ach * st * math.sin(an)
        Y = cy + a * r * ct * math.sin(an) + a * r * ach * st * math.cos(an)
        ok = (np.hypot(X - cx, Y - cy) > rb * r * 1.04) & (X >= x0) & (X < x1 - 1) & (Y >= y0) & (Y < y1 - 1)
        px = rec[(Y[ok] - y0).astype(int), (X[ok] - x0).astype(int)]
        vv = th[(Y[ok] - y0).astype(int), (X[ok] - x0).astype(int)]
        cor = np.median(px[vv >= np.percentile(vv, 70)], axis=0) if len(px) else np.array([255, 255, 255])
        aneis.append(dict(a=a * r, b=a * r * ach, ang=float(ang), forca=round(forca, 1), cor=[int(cor[2]), int(cor[1]), int(cor[0])], larg=2))
        if len(aneis) >= max_aneis:
            break
    return aneis


def contas_nos_aneis(cx, cy, r, contas, aneis, volta_s=30.0, sentido=-1):
    """Cada conta que está EM CIMA de uma linha de órbita da imagem anda por ela (fase = ponto mais perto da linha).
    Conta fora de qualquer linha não entra (fica parada, como na imagem). Todas no mesmo sentido e velocidade."""
    saida = []
    t = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    for q in contas:
        melhor = None
        for g in aneis:
            an = math.radians(g["ang"])
            X = cx + g["a"] * np.cos(t) * math.cos(an) - g["b"] * np.sin(t) * math.sin(an)
            Y = cy + g["a"] * np.cos(t) * math.sin(an) + g["b"] * np.sin(t) * math.cos(an)
            d = np.hypot(X - q["cx"], Y - q["cy"])
            i = int(np.argmin(d))
            if melhor is None or d[i] < melhor[0]:
                melhor = (float(d[i]), g, math.degrees(t[i]))
        if melhor is None or melhor[0] > max(1.2 * q["r"], 0.06 * r):
            continue
        _, g, fase = melhor
        saida.append(dict(a=g["a"] / r, b=g["b"] / r, ang=g["ang"], fase=fase, sat=q, arcos=[], score=1.0, dur=volta_s, sentido=sentido, anel=g))
    return saida


def redesenhar_linha(fundo, rp):
    """Depois de tirar a conta do fundo (preenchimento), redesenha o pedaço da LINHA de órbita que passava por baixo
    dela, com a cor e a largura medidas na própria linha logo antes e depois do buraco (sem o borrão)."""
    H, W = fundo.shape[:2]
    cx, cy, a, b, ang = rp["cx"], rp["cy"], rp["a"], rp["b"], math.radians(rp["ang"])
    qx, qy, qr = rp["qx"], rp["qy"], rp["qr"]
    # buraco pequeno: preenchimento que CONTINUA as bordas (Telea) em vez da média lisa (o "borrão" que o Douglas viu)
    orig = rp.get("_img")
    if orig is not None:
        x0, y0 = int(max(0, qx - qr * 3)), int(max(0, qy - qr * 3))
        x1, y1 = int(min(W, qx + qr * 3)), int(min(H, qy + qr * 3))
        reg = orig[y0:y1, x0:x1].copy()
        mk = np.zeros(reg.shape[:2], np.uint8)
        cv2.circle(mk, (int(qx - x0), int(qy - y0)), int(qr), 255, -1)
        pint = cv2.inpaint(reg, mk, max(3, int(qr * 0.35)), cv2.INPAINT_TELEA)
        m = cv2.GaussianBlur((mk > 0).astype(np.float32), (0, 0), max(1.0, qr * 0.12))[:, :, None]
        fundo[y0:y1, x0:x1] = (fundo[y0:y1, x0:x1].astype(np.float32) * (1 - m) + pint.astype(np.float32) * m).astype(np.uint8)
    t = np.linspace(0, 2 * np.pi, 2000, endpoint=False)
    X = cx + a * np.cos(t) * math.cos(ang) - b * np.sin(t) * math.sin(ang)
    Y = cy + a * np.cos(t) * math.sin(ang) + b * np.sin(t) * math.cos(ang)
    d = np.hypot(X - qx, Y - qy)
    perto = (d > qr * 1.15) & (d < qr * 3.0) & (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
    if perto.sum() < 5:
        return
    px = fundo[Y[perto].astype(int), X[perto].astype(int)].astype(np.float32)
    v = px.max(axis=1)
    cor = np.median(px[v >= np.percentile(v, 60)], axis=0)
    if float(cor.max()) < 70:
        return                     # não há linha clara ali: só o preenchimento
    dentro = (d <= qr * 1.15) & (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
    if dentro.sum() < 2:
        return
    x0, y0 = int(max(0, qx - qr * 2)), int(max(0, qy - qr * 2))
    x1, y1 = int(min(W, qx + qr * 2)), int(min(H, qy + qr * 2))
    camada = np.zeros((y1 - y0, x1 - x0), np.float32)
    pts = np.stack([X[dentro] - x0, Y[dentro] - y0], axis=1).astype(np.int32)
    ordem = np.argsort(t[dentro])
    cv2.polylines(camada, [pts[ordem].reshape(-1, 1, 2)], False, 1.0, 2, cv2.LINE_AA)
    brilho = cv2.GaussianBlur(camada, (0, 0), 2.2) * 0.6 + camada      # fio + aura curta
    m = np.zeros_like(camada)
    cv2.circle(m, (int(qx - x0), int(qy - y0)), int(qr * 1.15), 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(1.0, qr * 0.15))
    alfa = np.clip(brilho, 0, 1) * m
    reg = fundo[y0:y1, x0:x1].astype(np.float32)
    reg = reg * (1 - alfa[:, :, None]) + cor[None, None, :] * alfa[:, :, None]
    fundo[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)


def aneis_das_contas(cx, cy, r, contas, volta_s=26.0):
    """Anéis de órbita das bolinhas (contas) em volta de uma esfera (10/11, pedido do Douglas).
    Ajusta UMA elipse centrada na esfera aos pontos das contas (cônica A x² + B xy + C y² = 1, mínimos quadrados) →
    inclinação e achatamento do anel da imagem. Cada conta ganha um anel parecido (mesma inclinação e achatamento)
    escalado para passar exatamente por ela; a fase é o ângulo dela no anel. Todas giram juntas no mesmo sentido e
    na mesma velocidade angular (mantém o desenho). Saída no formato das órbitas do motor (a, b em raios achados)."""
    if not contas:
        return []
    P = np.array([[q["cx"] - cx, q["cy"] - cy] for q in contas], np.float64)
    def _ajuste(Q):
        if len(Q) < 3:
            return None
        X = np.stack([Q[:, 0] ** 2, Q[:, 0] * Q[:, 1], Q[:, 1] ** 2], axis=1)
        try:
            A_, B_, C_ = np.linalg.lstsq(X, np.ones(len(Q)), rcond=None)[0]
        except Exception:
            return None
        Mt = np.array([[A_, B_ / 2], [B_ / 2, C_]])
        return Mt if np.linalg.eigvalsh(Mt).min() > 0 else None
    M = _ajuste(P)
    if M is not None and len(P) >= 5:
        # 2ª volta sem as contas fora do anel (as das hastes de cima/baixo puxavam a inclinação)
        s_ = np.einsum("ij,jk,ik->i", P, M, P)
        dentro = (s_ > 0.55) & (s_ < 1.8)
        if dentro.sum() >= 3 and dentro.sum() < len(P):
            M2 = _ajuste(P[dentro])
            if M2 is not None:
                M = M2
    if M is not None:
        ev, evec = np.linalg.eigh(M)            # menor autovalor = eixo maior
        a0, b0 = 1 / math.sqrt(ev[0]), 1 / math.sqrt(ev[1])
        ang = math.degrees(math.atan2(evec[1, 0], evec[0, 0]))
        ach = b0 / a0
    else:
        ang, ach = 0.0, 0.42
    if ang > 90:
        ang -= 180
    if ang < -90:
        ang += 180
    if M is None or abs(ang) > 40 or not (0.2 <= ach <= 0.85):
        # ajuste livre saiu de pé ou redondo (contas espalhadas em cruz): procura o anel deitado (±40°) que deixa
        # as contas mais "do mesmo tamanho de anel" (menor espalhamento do raio do anel de cada uma, sem as 25% piores)
        melhor = None
        for ang_t in range(-40, 41, 2):
            at = math.radians(ang_t); c_, s_ = math.cos(at), math.sin(at)
            u = P[:, 0] * c_ + P[:, 1] * s_; v = -P[:, 0] * s_ + P[:, 1] * c_
            for ach_t in np.arange(0.25, 0.86, 0.05):
                k = np.log(np.sqrt(u * u + (v / ach_t) ** 2) + 1e-6)
                k = np.sort(np.abs(k - np.median(k)))[: max(2, int(len(k) * 0.75 + 0.5))]
                custo = float(k.mean())
                if melhor is None or custo < melhor[0]:
                    melhor = (custo, ang_t, float(ach_t))
        _, ang, ach = melhor
    if ang > 90:
        ang -= 180
    if ang < -90:
        ang += 180
    an = math.radians(ang)
    ca, sa = math.cos(an), math.sin(an)
    anel_bom = M is not None and ach <= 0.7          # anel da imagem achatado o bastante para passar por trás
    saida = []
    for q, (x, y) in zip(contas, P):
        u, v = x * ca + y * sa, -x * sa + y * ca          # no referencial do anel
        a_i = math.sqrt(u * u + (v / ach) ** 2)           # o anel parecido que passa pela conta
        d_i = math.hypot(x, y)
        if anel_bom and 0.8 * d_i <= a_i <= 1.25 * d_i and a_i <= 2.5 * r:
            b_i = a_i * ach
            fase = math.degrees(math.atan2(v / b_i, u / a_i))
            saida.append(dict(a=a_i / r, b=b_i / r, ang=round(ang, 1), fase=fase, sat=q, arcos=[], score=1.0, dur=volta_s, sentido=1))
            continue
        # conta fora do anel comum: anel PRÓPRIO, deitado (achatamento 0,38) com o eixo maior apontando para ela —
        # ela começa na ponta do anel e, ao girar, a metade de trás passa atrás da esfera (como elétron num átomo)
        if d_i < 1e-6 or d_i > 2.5 * r:
            continue
        ang_i = math.degrees(math.atan2(y, x))
        if ang_i > 90:
            ang_i -= 180
        elif ang_i < -90:
            ang_i += 180
        fase = 0.0 if abs(math.degrees(math.atan2(y, x)) - ang_i) < 1 else 180.0
        saida.append(dict(a=d_i / r, b=d_i * 0.38 / r, ang=round(ang_i, 1), fase=fase, sat=q, arcos=[], score=0.8, dur=volta_s, sentido=1))
    return saida


def refinar_bolinha(img, cx, cy, r):
    """Centro e raio do CORPO de uma bolinha (satélite): círculo achado pela borda (Hough) perto do que o detector deu.
    O detector mede a mancha clara inteira (corpo + aura + pedaço da linha da órbita): na azul da página 12 dava
    r=22,6 px com o centro 10 px para a direita; o corpo de verdade tem 15,6 px (10/11)."""
    H, W = img.shape[:2]
    R = int(max(6, 2 * r))
    x0, y0, x1, y1 = max(0, int(cx) - R), max(0, int(cy) - R), min(W, int(cx) + R), min(H, int(cy) + R)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return cx, cy, r
    g = cv2.GaussianBlur(cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), (0, 0), 1.2)
    try:
        c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, dp=1, minDist=5, param1=80, param2=20,
                             minRadius=max(3, int(0.4 * r)), maxRadius=max(4, int(1.1 * r)))
    except Exception:
        c = None
    if c is None:
        return cx, cy, r
    nx, ny, nr = [float(v) for v in c[0][0]]
    nx, ny = nx + x0, ny + y0
    if math.hypot(nx - cx, ny - cy) > 0.8 * r:
        return cx, cy, r
    return nx, ny, nr


def fundo_da_esfera(img, cx, cy, r, rb):
    """Estimativa do 'vidro' da esfera sem nenhum desenho (o que fica atrás das linhas, do símbolo e da letra):
    abertura morfológica por canal (tira traços claros menores que o kernel) + suavização. Mesma resolução de img."""
    H, W = img.shape[:2]
    R = r * 1.05
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    k = max(7, int(r / 5)) | 1
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    base = np.dstack([cv2.morphologyEx(rec[:, :, c], cv2.MORPH_OPEN, el) for c in range(3)])
    base = cv2.GaussianBlur(base, (0, 0), max(1.0, k / 4))
    return base, (x0, y0)


def pontos_de_luz(img, cx, cy, r, rb, max_pontos=60):
    """Pontos de luz da esfera na imagem original: picos pequenos e fortes de brilho (top-hat da brancura), com tamanho,
    intensidade e cor do halo. Do miolo até um pouco fora do aro (brilhos onde as linhas de órbita cruzam o aro).
    Devolve lista de dict(x, y, d, ang, tam, int, cor) — d em frações do raio da esfera de verdade (rb·r)."""
    H, W = img.shape[:2]
    R = r * rb
    x0, y0 = int(max(0, cx - 1.12 * R)), int(max(0, cy - 1.12 * R))
    x1, y1 = int(min(W, cx + 1.12 * R)), int(min(H, cy + 1.12 * R))
    rec = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
    V = hsv[:, :, 2]
    Wc = (V.astype(np.float32) * (255.0 - hsv[:, :, 1].astype(np.float32)) / 255.0)
    k = max(5, int(R / 12)) | 1
    th = cv2.morphologyEx(np.clip(Wc, 0, 255).astype(np.uint8), cv2.MORPH_TOPHAT,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    cand = (th > 30) & (V > 225) & (d < 1.1)
    # ponto de luz é ISOLADO: em volta dele quase não há outro pixel branco (a estrela, a letra e as linhas densas têm muitos)
    claro = (th > 25).astype(np.float32)
    kr = max(5, int(R * 0.12)) | 1
    dens = cv2.blur(claro, (kr, kr))
    cand &= dens < 0.08
    dil = cv2.dilate(th, np.ones((max(3, int(R / 25)) | 1,) * 2, np.uint8))
    picos = cand & (th >= dil - 0.5)
    ys, xs = np.nonzero(picos)
    out = []
    for y, x in sorted(zip(ys, xs), key=lambda q: -th[q[0], q[1]]):
        gx, gy = x + x0, y + y0
        if any(math.hypot(gx - p["x"], gy - p["y"]) < max(6.0, R * 0.07) for p in out):
            continue
        pk = th[y, x]
        tam = 1.0
        for rr in range(1, int(R * 0.08) + 2):
            ring = th[max(0, y - rr):y + rr + 1, max(0, x - rr):x + rr + 1]
            if ring.size and ring.min() < pk * 0.5:
                tam = float(rr)
                break
        if 0.9 < d[y, x] < 1.05 and (pk < 45 or tam > R * 0.04):
            continue        # trecho do aro contínuo, não ponto
        ya, yb = max(0, y - int(tam * 3) - 2), y + int(tam * 3) + 3
        xa, xb = max(0, x - int(tam * 3) - 2), x + int(tam * 3) + 3
        viz = rec[ya:yb, xa:xb].reshape(-1, 3)
        sv = cv2.cvtColor(viz.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV)[:, 0, :]
        sel = viz[(sv[:, 1] > 80) & (sv[:, 2] > 150)]
        b_, g_, r_ = np.median(sel, axis=0) if len(sel) > 3 else np.median(viz, axis=0)
        out.append(dict(x=float(gx), y=float(gy), d=float(d[y, x]), ang=float(math.degrees(math.atan2(gy - cy, gx - cx))),
                        tam=round(tam, 1), int=int(pk), cor=[int(r_), int(g_), int(b_)]))
        if len(out) >= max_pontos:
            break
    return out


def perfil_aro(img, cx, cy, r, rb, n=36, stops=None):
    """Mede o ARO de verdade setor por setor (n setores): onde fica o pico, quão largo é o núcleo branco e o halo,
    quão branco é (na amarela o aro é fino e amarelo; na azul é branco quente), a cor do halo e quanta luz há
    por dentro da borda (faixa interna) acima do corpo. Tudo em frações do raio da esfera de verdade (rb·r).
    Devolve lista de n dict(pos, lb, lh, branco, int, cor, faixa)."""
    R = r * rb
    nr, na = 220, 720
    lim = 1.16 * R
    polar = cv2.warpPolar(img, (nr, na), (float(cx), float(cy)), lim, cv2.WARP_POLAR_LINEAR)   # linhas = ângulo, colunas = raio
    hsv = cv2.cvtColor(polar, cv2.COLOR_BGR2HSV).astype(np.float32)
    V, S = hsv[:, :, 2], hsv[:, :, 1]
    Wc = V * (255.0 - S) / 255.0
    dr = np.arange(nr) * lim / nr / R          # raio em frações de R
    corpo = None
    if stops:
        pc = np.array([s[0] for s in stops], np.float32) / 100.0
        cv_ = np.array([max(int(s[1][1:3], 16), int(s[1][3:5], 16), int(s[1][5:7], 16)) for s in stops], np.float32)
        corpo = np.interp(dr, pc, cv_)
    out = []
    por = na // n
    for k in range(n):
        sl = slice(k * por, (k + 1) * por)
        pv = np.percentile(V[sl], 75, axis=0)
        pw = np.percentile(Wc[sl], 75, axis=0)
        jan = (dr > 0.82) & (dr < 1.08)
        idx = np.nonzero(jan)[0]
        ip = idx[np.argmax(pw[idx] + 0.3 * pv[idx])]
        pk_w, pk_v = float(pw[ip]), float(pv[ip])
        base_w = float(np.percentile(pw[(dr > 0.6) & (dr < 0.8)], 30))
        base_v = float(np.percentile(pv[(dr > 1.1)], 30)) if (dr > 1.1).any() else 0.0

        def larg(p, pk, base):
            meio = base + (pk - base) * 0.5
            a = ip
            while a > 0 and p[a] > meio:
                a -= 1
            b = ip
            while b < nr - 1 and p[b] > meio:
                b += 1
            return (b - a) * lim / nr / R
        lb = larg(pw, pk_w, base_w)
        lh = larg(pv, pk_v, min(base_w, base_v))
        # cor do halo: pixels coloridos e acesos em volta do pico
        a0, a1 = max(0, ip - 8), min(nr, ip + 9)
        pix = polar[sl, a0:a1].reshape(-1, 3)
        sv = hsv[sl, a0:a1].reshape(-1, 3)
        sel = pix[(sv[:, 1] > 90) & (sv[:, 2] > 140)]
        b_, g_, r_ = np.median(sel, axis=0) if len(sel) > 5 else np.median(pix, axis=0)
        # cor do FIO do aro: mediana de todos os pixels no pico (na vermelha é vermelho/laranja; na azul, branco quente)
        nb, ng, nr_ = np.median(polar[sl, max(0, ip - 1):ip + 2].reshape(-1, 3), axis=0)
        branco_med = float(np.median(Wc[sl, max(0, ip - 1):ip + 2])) / max(1.0, float(np.median(V[sl, max(0, ip - 1):ip + 2])))
        # faixa interna: brilho médio da imagem acima do corpo entre 0.6 e 0.93
        fx = (dr > 0.6) & (dr < 0.93)
        med = np.mean(V[sl][:, fx], axis=0)
        exc = float(np.mean(np.maximum(0, med - corpo[fx]))) if corpo is not None else float(np.mean(med)) * 0.3
        out.append(dict(pos=round(float(dr[ip]), 3), lb=round(lb, 3), lh=round(lh, 3), branco=round(branco_med, 3), int=round(pk_v / 255.0, 3), nucleo=[int(nr_), int(ng), int(nb)],
                        cor=[int(r_), int(g_), int(b_)], faixa=round(exc / 255.0, 3)))
    return out


def luz_da_borda(img, cx, cy, r, rb, stops, n=48, aneis=(0.5, 0.6, 0.7, 0.78, 0.84, 0.88, 0.91, 0.94, 0.965, 0.985, 1.0)):
    """Luz que a imagem tem por dentro da borda, SETOR por SETOR e ANEL por ANEL, acima do corpo que o site desenha:
    luz = (imagem sem as linhas, mediana do setor/anel) − corpo. É uma medida (gradiente), não recorte.
    Na amarela a faixa logo dentro do aro é vidro quase branco; na azul é branco quente; o miolo fica escuro.
    Devolve dict(aneis=[...], setores=[[ [r,g,b] por anel ] ...]) com n setores (0° = direita, sentido horário)."""
    R = r * rb
    nr, na = 240, n * 16
    lim = 1.02 * R
    polar = cv2.warpPolar(img, (nr, na), (float(cx), float(cy)), lim, cv2.WARP_POLAR_LINEAR).astype(np.float32)
    dr = (np.arange(nr) + 0.5) * lim / nr / R
    pc = np.array([s[0] for s in stops], np.float32) / 100.0
    cols = np.array([[int(s[1][1:3], 16), int(s[1][3:5], 16), int(s[1][5:7], 16)] for s in stops], np.float32)  # RGB
    V = polar.max(axis=2)
    set_ = []
    for k in range(n):
        sl = slice(k * 16, (k + 1) * 16)
        lin = []
        for j, a in enumerate(aneis):
            lo = a - (a - aneis[j - 1]) / 2 if j else a - 0.04
            hi = a + ((aneis[j + 1] - a) / 2 if j + 1 < len(aneis) else 0.012)
            m = (dr >= lo) & (dr < hi)
            if not m.any():
                lin.append([0, 0, 0])
                continue
            pix = polar[sl][:, m].reshape(-1, 3)
            v = V[sl][:, m].reshape(-1)
            # sem as linhas: pixels até a mediana de brilho (as linhas são os mais claros e são desenhadas pela malha)
            sel = pix[v <= np.percentile(v, 55)]
            b_, g_, r_ = np.median(sel, axis=0)
            corpo = np.array([np.interp(a, pc, cols[:, c]) for c in range(3)])
            lin.append([int(max(0, r_ - corpo[0])), int(max(0, g_ - corpo[1])), int(max(0, b_ - corpo[2]))])
        set_.append(lin)
    return dict(aneis=list(aneis), setores=set_)


def poeira_de_luz(img, cx, cy, r, rb):
    """Quantos pontinhos minúsculos de luz (poeira) há no disco, por área: picos de 1–2 px acima do vizinho.
    Devolve densidade (pontos por raio²) e o brilho médio deles (0..1)."""
    R = r * rb
    H, W = img.shape[:2]
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    g = img[y0:y1, x0:x1].max(axis=2).astype(np.float32)
    viz = cv2.blur(g, (5, 5))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    pico = (g - viz > 18) & (g >= cv2.dilate(g, np.ones((3, 3), np.uint8))) & (d < 0.93) & (d > 0.15)
    n = int(pico.sum())
    return dict(densidade=round(n / (R * R), 4), brilho=round(float(g[pico].mean()) / 255.0 if n else 0.0, 3))


def mascara_icone_central(img, cx, cy, r, rb):
    """Ícone no MEIO da esfera (esferas do catálogo: átomo, estrela, engrenagem…), quando a busca do símbolo
    (feita para esfera grande com símbolo no alto + letra embaixo) não acha nada. Traços claros (top-hat) dentro
    de 0,72 do raio de verdade, sem pontinhos soltos. Devolve máscara do tamanho da imagem."""
    H, W = img.shape[:2]
    R = r * rb
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    V = img[y0:y1, x0:x1].max(axis=2)
    k = max(5, int(R / 3)) | 1
    th = cv2.morphologyEx(V, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    dentro = d < 0.72
    if dentro.sum() < 20:
        return np.zeros((H, W), np.uint8)
    lim = max(18.0, float(np.percentile(th[dentro], 70)))
    m = ((th > lim) & dentro).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    amin = max(4, int((R * 0.05) ** 2))
    limpa = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= amin:
            limpa[lab == i] = 1
    out = np.zeros((H, W), np.uint8)
    out[y0:y1, x0:x1] = limpa * 255
    return out


def mascara_desenho_central(img, cx, cy, r, rb, ate=0.86):
    """DESENHO do meio da esfera inteiro (10/11, Douglas: "o desenho no centro é superior, camada mais alta"; na 14 o
    átomo e a estrela saíam cortados em 0,72 do raio e viravam uma miniatura deles mesmos).
    Semente = traços MUITO claros perto do centro; cresce por histerese só por traço claro e quase branco ligado a ela,
    até `ate` do raio (fora fica o aro). A malha (fios coloridos e mais fracos) não passa no limiar alto."""
    H, W = img.shape[:2]
    R = r * rb
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    V = rec.max(axis=2).astype(np.float32)
    k = max(9, int(R * 0.3)) | 1          # traço do ícone é mais fino que 0,3 R; o vidro em volta vira o "fundo" do top-hat
    th = cv2.morphologyEx(V.astype(np.uint8), cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    dentro = d < ate
    if dentro.sum() < 50:
        return np.zeros((H, W), np.uint8)
    # o traço do desenho é GROSSO (4–8 px de neon); a malha são fios de 1–2 px: abertura morfológica separa os dois
    alto, _ = cv2.threshold(np.clip(th[dentro], 0, 255).astype(np.uint8).reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    claro = ((th > max(25.0, float(alto))) & (V > 140) & dentro).astype(np.uint8)
    ke = max(3, int(R * 0.035)) | 1
    grosso = cv2.morphologyEx(claro, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ke, ke)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(grosso, 8)
    amin = max(8, int((R * 0.07) ** 2))
    keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= amin
    for i in range(1, n):                 # só pedaços que chegam perto do meio (mancha colada no aro fica de fora)
        if keep[i] and d[lab == i].min() > 0.55:
            keep[i] = False
    grosso = keep[lab].astype(np.uint8)
    if grosso.sum() < 10:
        return np.zeros((H, W), np.uint8)
    # volta a borda do traço e a aura curta dele (só onde ainda é claro)
    baixo = float(np.percentile(th[dentro], 55))
    m = (cv2.dilate(grosso, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ke + 2, ke + 2))) > 0) & (th > max(15.0, baixo)) & dentro
    out = np.zeros((H, W), np.uint8)
    out[y0:y1, x0:x1] = m.astype(np.uint8) * 255
    return out


def pulso_de_tras(img, cx, cy, r, rb, minimo=55.0):
    """Aura forte em volta da esfera (raios de luz, brilho largo) → pulso de luz por trás nas cores dessa aura.
    Mede o anel 1,05–1,6 R contra o fundo de longe (1,9–2,3 R). Devolve dict(c1, c2, forca) ou None."""
    H, W = img.shape[:2]
    R = r * rb
    x0, y0 = int(max(0, cx - 2.3 * R)), int(max(0, cy - 2.3 * R))
    x1, y1 = int(min(W, cx + 2.3 * R)), int(min(H, cy + 2.3 * R))
    rec = img[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    V = rec.max(axis=2).astype(np.float32)
    halo, longe = (d > 1.05) & (d < 1.6), (d > 1.9) & (d < 2.3)
    if halo.sum() < 50 or longe.sum() < 50:
        return None
    forca = float(np.median(V[halo]) - np.median(V[longe]))
    if forca < minimo:
        return None
    px = rec[halo]; v = V[halo]
    top = px[v >= np.percentile(v, 70)].astype(np.float32)
    branco = px[v >= np.percentile(v, 95)].astype(np.float32)
    def viva(c):
        c = np.median(c, axis=0); m = max(1.0, float(c.max()))
        return [int(min(255, c[2] * 255 / m)), int(min(255, c[1] * 255 / m)), int(min(255, c[0] * 255 / m))]
    return dict(c1=viva(top), c2=viva(branco), forca=round(min(1.0, forca / 90.0), 2), dur=3.8)


def alfa_desenho_central(img, cx, cy, r, rb, ate=0.86):
    """Alpha SUAVE do desenho do meio (0..1, tamanho da imagem): quanto cada pixel brilha acima do vidro em volta
    (top-hat largo), normalizado pelo brilho típico do traço. Traço do ícone → 1; vidro → 0; fio fino da malha →
    pouco. Não depende de acertar um limiar (o recorte por limiar perdia setas, cubo e estrela na página 14)."""
    H, W = img.shape[:2]
    R = r * rb
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    V = rec.max(axis=2).astype(np.uint8)
    k = max(9, int(R * 0.35)) | 1
    th = cv2.morphologyEx(V, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    dentro = d < ate
    out = np.zeros((H, W), np.float32)
    if dentro.sum() < 50:
        return out
    ref = max(30.0, float(np.percentile(th[dentro], 92)))
    a = np.clip((th - 0.12 * ref) / (0.75 * ref), 0, 1) ** 0.8
    # fio fino (malha) pesa menos: abre com 3 px e usa o que sobrou como reforço
    fino = th - cv2.morphologyEx(th, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    a = np.clip(a - np.clip(fino / ref, 0, 1) * 0.6, 0, 1)
    # miolo claro LARGO (núcleo do átomo, centro da estrela) some no top-hat: entra pelo brilho quase branco perto do meio
    Vf = V.astype(np.float32)
    miolo = np.clip((Vf - 205.0) / 40.0, 0, 1) * np.clip((0.62 - d) / 0.12, 0, 1)
    miolo = cv2.GaussianBlur(miolo, (0, 0), 1.0)
    a = np.maximum(a, miolo)
    # (10/11 15:03, Douglas: "ainda borrado") traço mais OPACO: com alpha baixo a malha de baixo aparecia através do
    # desenho e o deixava borrado; o fecho de 3 px tapa as frestas dentro do próprio traço
    a = np.clip(a * 1.7, 0, 1) ** 0.6
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    borda = np.clip((ate - d) / 0.08, 0, 1)            # some devagar antes do aro
    out[y0:y1, x0:x1] = a * borda
    return out


def camada_traco(img, cx, cy, r, rb, mascara):
    """CÓPIA DO DESENHO (símbolo/letra) para a camada MAIS DE CIMA (correção do Douglas, 10/11: o desenho e a letra são a
    camada superficial; embaixo eles sofriam o apagado e a ponta saía cortada). Cor = pixel da imagem; alpha = traço.
    A máscara é reconstruída ao longo dos traços claros conectados (as pontas que a busca do símbolo deixou de fora
    voltam), sem nenhum corte pelo raio. Devolve (rgba, caixa_px) ou (None, None)."""
    H, W = img.shape[:2]
    R = r * rb
    m0 = (mascara > 0).astype(np.uint8)
    if m0.sum() == 0:
        return None, None
    ys, xs = np.nonzero(m0)
    pad = int(max(4, 0.14 * R))
    x0, y0 = max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad)
    x1, y1 = min(W, int(xs.max()) + pad + 1), min(H, int(ys.max()) + pad + 1)
    rec = img[y0:y1, x0:x1]
    sem = m0[y0:y1, x0:x1]
    V = rec.max(axis=2)
    k = max(5, int(R / 6)) | 1
    th = cv2.morphologyEx(V, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    claro = ((th > 30) & (V > 140) & (d < 0.99)).astype(np.uint8) | sem
    # reconstrução geodésica limitada (cresce só por traço claro conectado, até ~0,12 do raio além da máscara)
    m = sem.copy()
    el = np.ones((3, 3), np.uint8)
    # 0,06 R (10/11 madrugada) baixou a semelhança (visual sem texto 0,9101 → 0,9083 medido com a régua estável) e o
    # "risco" acima do cérebro existe na original (a linha que liga ao satélite de cima): volta para 0,12 R
    for _ in range(int(max(3, 0.12 * R))):
        m2 = cv2.dilate(m, el) & claro
        if np.array_equal(m2, m):
            break
        m = m2
    # borda suave de 1 px (antisserrilhado), núcleo opaco
    a = cv2.GaussianBlur(cv2.dilate(m, el).astype(np.float32), (0, 0), 0.8)
    a = np.clip(a * 1.5, 0, 1)
    rgba = np.dstack([rec, (a * 255).astype(np.uint8)])
    return rgba, [x0, y0, x1 - x0, y1 - y0]


def ajustar_aro_branco(img, cx, cy, r):
    """Centro e raio exatos da esfera pelo ARO BRANCO quente (pixels quase brancos num anel 0.8–1.15 r),
    ajuste de círculo por mínimos quadrados com descarte de fora. Devolve (cx, cy, raio_aro) ou None."""
    H, W = img.shape[:2]
    R = 1.2 * r
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    hsv = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / r
    m = (hsv[:, :, 1] < 90) & (hsv[:, :, 2] > 225) & (d > 0.7) & (d < 1.15)
    ys, xs = np.nonzero(m)
    if len(xs) < 60:
        return None
    # só ângulos bem distribuídos: precisa de aro em pelo menos 6 de 12 setores
    ang = (np.degrees(np.arctan2(ys + y0 - cy, xs + x0 - cx)) + 360) % 360
    if len(np.unique((ang // 30).astype(int))) < 6:
        return None
    P = np.stack([xs + x0, ys + y0], 1).astype(np.float64)
    for _ in range(4):
        A_ = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
        sol, *_ = np.linalg.lstsq(A_, (P ** 2).sum(1), rcond=None)
        ncx, ncy = sol[0], sol[1]
        nr = math.sqrt(max(1.0, sol[2] + ncx ** 2 + ncy ** 2))
        res = np.abs(np.hypot(P[:, 0] - ncx, P[:, 1] - ncy) - nr)
        P = P[res <= max(2.0, np.percentile(res, 75))]
        if len(P) < 40:
            break
    if abs(nr - r * 0.9) > 0.3 * r or math.hypot(ncx - cx, ncy - cy) > 0.2 * r:
        return None
    return float(ncx), float(ncy), float(nr)


def mapa_cores(img, cx, cy, r, rb, n=48):
    """Mapa de cor NEON da esfera por posição (n×n, cobre o disco da esfera de verdade): a cor de cada região
    (ex.: na vermelha, vermelho embaixo, laranja no alto, rosa à direita), bem saturada e estourada,
    para colorir as linhas, a aura das linhas e a borda. Devolve imagem BGR n×n."""
    R = r * rb
    H, W = img.shape[:2]
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1].astype(np.float32)
    hsv = cv2.cvtColor(rec.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    # só pixels coloridos e acesos entram (o preto do meio e o branco puro não dão cor)
    # as linhas e os brilhos (claros) mandam na cor do lugar, não o corpo escuro: peso = brilho ao cubo
    peso = ((hsv[:, :, 1] > 70) & (hsv[:, :, 2] > 120)).astype(np.float32) * (hsv[:, :, 2] / 255.0) ** 3
    s = max(2.0, R / 11.0)
    num = cv2.GaussianBlur(rec * peso[:, :, None], (0, 0), s)
    den = cv2.GaussianBlur(peso, (0, 0), s)[:, :, None]
    # onde não tem cor perto, espalha mais (cor da região maior)
    num2 = cv2.GaussianBlur(rec * peso[:, :, None], (0, 0), s * 3)
    den2 = cv2.GaussianBlur(peso, (0, 0), s * 3)[:, :, None]
    cor = np.where(den > 0.02, num / np.maximum(den, 1e-4), num2 / np.maximum(den2, 1e-4))
    cor = cv2.resize(np.clip(cor, 0, 255).astype(np.uint8), (n, n), interpolation=cv2.INTER_AREA)
    h2 = cv2.cvtColor(cor, cv2.COLOR_BGR2HSV).astype(np.float32)
    h2[:, :, 1] = np.clip(h2[:, :, 1] * 1.15 + 20, 0, 255)      # neon: satura
    h2[:, :, 2] = np.clip(np.maximum(h2[:, :, 2], 235), 0, 255)  # estourado: brilho alto
    return cv2.cvtColor(h2.astype(np.uint8), cv2.COLOR_HSV2BGR)


def perfil_fundo(img, cx, cy, r, rb, n=16):
    """Cores do corpo anel por anel a partir do FUNDO sem desenhos (o vidro escuro), do centro até a borda.
    No miolo usa um percentil baixo (o preto/escuro de verdade); perto da borda usa a mediana (a faixa clara do vidro).
    Devolve stops [[pct, '#rrggbb'], ...] com pct relativo ao raio da esfera de verdade (rb·r)."""
    base, (bx, by) = fundo_da_esfera(img, cx, cy, r, rb)
    h, w = base.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - (cx - bx), yy - (cy - by)) / (r * rb)
    V = base.max(axis=2)
    stops = []
    for k in range(n):
        a0, a1 = k / n, (k + 1) / n
        mk = (d >= a0) & (d < a1)
        if mk.sum() < 4:
            continue
        px = base[mk]
        v = V[mk]
        frac = (k + 0.5) / n
        pc = 30 if frac < 0.7 else (50 if frac < 0.88 else 65)
        sel = v <= np.percentile(v, pc) if frac < 0.88 else v >= np.percentile(v, 100 - pc)
        b_, g_, r_ = np.median(px[sel], axis=0) if sel.sum() > 3 else np.median(px, axis=0)
        stops.append([round(frac * 100, 1), "#%02x%02x%02x" % (int(r_), int(g_), int(b_))])
    return stops


def fundo_por_stops(shape, x0, y0, cx, cy, r, rb, stops):
    """Imagem (BGR float) do corpo que o site desenha embaixo: gradiente radial pelos stops (pct do raio rb·r)."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx + x0 - cx, yy + y0 - cy) / (r * rb) * 100.0
    pcts = np.array([s[0] for s in stops], np.float32)
    cols = np.array([[int(s[1][5:7], 16), int(s[1][3:5], 16), int(s[1][1:3], 16)] for s in stops], np.float32)  # BGR
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        out[:, :, c] = np.interp(d, pcts, cols[:, c])
    out[d > 100] = 0.0
    return out


def imagem_luz_borda(shape, x0, y0, cx, cy, R, borda):
    """A mesma luz da borda que o motor 3D desenha (setor×anel, interpolada), como imagem BGR float — para descontar
    do símbolo/letra (senão a luz entra duas vezes)."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx + x0 - cx, yy + y0 - cy
    d = np.hypot(dx, dy) / R
    th = np.mod(np.arctan2(dy, dx), 2 * np.pi)
    S = np.array(borda["setores"], np.float32)          # NS × NA × RGB
    NS = S.shape[0]
    an = np.array([borda["aneis"][0] - 0.08] + list(borda["aneis"]), np.float32)
    S = np.concatenate([np.zeros((NS, 1, 3), np.float32), S], 1)
    f = th / (2 * np.pi) * NS - 0.5
    s0 = np.floor(f).astype(int) % NS
    s1 = (s0 + 1) % NS
    u = (f - np.floor(f))[..., None]
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        a0 = np.stack([np.interp(d.ravel(), an, S[k, :, c]) for k in range(NS)], 0)   # NS × npx
        idx = np.arange(d.size)
        v = a0[s0.ravel(), idx] * (1 - u.ravel()) + a0[s1.ravel(), idx] * u.ravel()
        out[:, :, 2 - c] = v.reshape(h, w)             # setores em RGB -> BGR
    out[d > 1.0] = 0
    return out


def camada_emissao(img, cx, cy, r, mascara, rb=0.85, pad_frac=0.14, limiar=4.0, stops=None, borda=None):
    """Extrai só a LUZ do desenho (símbolo/letra), pixel a pixel: luz = imagem − fundo estimado (por canal, >= 0).
    Desenhada com mistura aditiva por cima do corpo, reproduz o traço fino E a aura exatamente como na original,
    sem levar junto a cor do fundo. Devolve (rgb_luz, caixa_px) na resolução de img (fundo preto = sem luz)."""
    H, W = img.shape[:2]
    m = (mascara > 0).astype(np.uint8)
    if m.sum() == 0:
        return None, None
    k = max(3, int(r * pad_frac)) | 1
    md = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    ys, xs = np.nonzero(md)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    rec = img[y0:y1, x0:x1].astype(np.float32)
    hh, ww = rec.shape[:2]
    if stops:
        # luz = imagem − exatamente o corpo que o site desenha por baixo -> corpo + luz = imagem (inclui a aura colorida)
        bg = fundo_por_stops((hh, ww), x0, y0, cx, cy, r, rb, stops)
        if borda:
            bg = bg + imagem_luz_borda((hh, ww), x0, y0, cx, cy, r * rb, borda)
    else:
        base, (bx, by) = fundo_da_esfera(img, cx, cy, r, rb)
        bg = np.zeros_like(rec)
        sy0, sx0 = y0 - by, x0 - bx
        bsub = base[max(0, sy0):sy0 + hh, max(0, sx0):sx0 + ww].astype(np.float32)
        bg[max(0, -sy0):max(0, -sy0) + bsub.shape[0], max(0, -sx0):max(0, -sx0) + bsub.shape[1]] = bsub
    luz = np.clip(rec - bg - limiar, 0, 255)
    # janela macia que segue o DESENHO (não um retângulo): peso cai com a distância ao traço (a aura fica, o resto some)
    dist = cv2.distanceTransform((1 - m[y0:y1, x0:x1]).astype(np.uint8), cv2.DIST_L2, 5)
    alcance = max(2.0, 0.06 * r)
    peso = np.exp(-(dist / alcance) ** 2)
    # zera na beirada do recorte (senão a luz que sobra vira um quadrado claro, como no alto da vermelha)
    borda_p = float(np.exp(-((k / 2.0) / alcance) ** 2))
    peso = np.clip((peso - borda_p) / max(1e-3, 1.0 - borda_p), 0, 1)
    # e só dentro da esfera (o aro e o brilho de fora são desenhados pelo motor 3D)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dd = np.hypot(xx - cx, yy - cy) / (r * rb)
    peso *= np.clip((0.8 - dd) / 0.12, 0, 1)      # some antes do aro: sem mancha borrada no alto da esfera
    luz *= peso[:, :, None]
    # PNG com transparência: alpha = intensidade da luz, cor = luz / alpha (despremultiplicada).
    # Somada (plus-lighter) dá exatamente a luz, tanto em cima do corpo quanto em cima de área transparente.
    a = luz.max(axis=2)
    cor = np.where(a[:, :, None] > 0, luz * (255.0 / np.maximum(a, 1e-3))[:, :, None], 0)
    rgba = np.dstack([np.clip(cor, 0, 255), a]).astype(np.uint8)
    return rgba, [x0, y0, x1 - x0, y1 - y0]


def camada_copiada(img, cx, cy, r, mascara, pad_frac=0.08, suavidade=18.0, branco=False):
    """Cópia em alta resolução do desenho (símbolo/letra) como camada com fundo transparente:
    alpha vem do quanto o pixel é mais claro que o corpo local da esfera (o vidro), só dentro da máscara dilatada.
    Devolve (rgba, caixa_px) na resolução ORIGINAL da imagem."""
    H, W = img.shape[:2]
    m = (mascara > 0).astype(np.uint8)
    if m.sum() == 0:
        return None, None
    k = max(3, int(r * pad_frac)) | 1
    md = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    ys, xs = np.nonzero(md)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    rec = img[y0:y1, x0:x1]
    V = rec.max(axis=2).astype(np.float32)
    # corpo local = abertura morfológica grande (tira o desenho, fica o vidro)
    kb = max(5, int(r / 6)) | 1
    base = cv2.morphologyEx(V.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kb, kb))).astype(np.float32)
    dif = V - base
    alpha = np.clip((dif - 6.0) / suavidade, 0, 1)
    # "brancura": o desenho/letra é branco (pouco saturado) em cima de um corpo saturado -> entra mesmo onde o brilho é igual
    S = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)[:, :, 1].astype(np.float32)
    Wc = V * (255.0 - S) / 255.0
    alpha_b = np.clip((Wc - 120.0) / 70.0, 0, 1)
    # o brilho difuso saturado do corpo (mancha) não é desenho: só entra o que tem alguma brancura
    alpha = alpha_b if branco else np.maximum(alpha * np.clip((Wc - 55.0) / 60.0, 0, 1), alpha_b * 0.9)
    # suaviza a borda do recorte (sem serrilhado) e realça o que é luz
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), 1.0)
    alpha = np.power(np.clip(alpha, 0, 1), 0.85)
    # borda macia da máscara (para não cortar a aura do desenho)
    soft = cv2.GaussianBlur(md[y0:y1, x0:x1].astype(np.float32), (0, 0), max(1.0, k / 3))
    alpha = alpha * np.clip(soft * 1.4, 0, 1)
    rgba = np.dstack([rec, (alpha * 255).astype(np.uint8)])
    return rgba, [x0, y0, x1 - x0, y1 - y0]


def orbitas_satelites(img, cx, cy, r, rb, sats):
    """Para cada esfera pequena em volta, acha a elipse de órbita (centrada na principal) que segue as linhas da imagem.
    Devolve lista de dict(a, b, ang_graus, fase_graus, sat) em unidades do raio r."""
    H, W = img.shape[:2]
    R = 2.4 * r
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    V8 = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)[:, :, 2]
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(r / 25)) | 1,) * 2)
    th = cv2.morphologyEx(V8, cv2.MORPH_TOPHAT, el).astype(np.float32)
    linhas = ((th > 14) & (V8 > 120)).astype(np.uint8)
    linhas = cv2.dilate(linhas, np.ones((3, 3), np.uint8))
    hh, ww = linhas.shape
    saida = []
    for s in sats:
        ux, uy = s["cx"] - cx, s["cy"] - cy
        dist = math.hypot(ux, uy)
        if dist < 0.3 * r:
            continue
        melhor = (0.0, dist, dist, 0.0)
        for ang in range(0, 180, 9):
            t = math.radians(ang)
            u = ux * math.cos(t) + uy * math.sin(t)
            v = -ux * math.sin(t) + uy * math.cos(t)
            for k in (0.22, 0.28, 0.35, 0.42, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
                a2 = u * u + (v * v) / (k * k)
                if a2 <= 0:
                    continue
                a = math.sqrt(a2); b = k * a
                if a > 2.3 * r or b < 0.25 * r:
                    continue
                hits = 0; tot = 0
                for q in np.linspace(0, 2 * math.pi, 72, endpoint=False):
                    px_ = a * math.cos(q); py_ = b * math.sin(q)
                    gx = cx + px_ * math.cos(t) - py_ * math.sin(t) - x0
                    gy = cy + px_ * math.sin(t) + py_ * math.cos(t) - y0
                    if math.hypot(gx + x0 - cx, gy + y0 - cy) < rb * r * 1.02:
                        continue        # parte escondida atrás da esfera não conta
                    tot += 1
                    ix, iy = int(gx), int(gy)
                    if 0 <= ix < ww and 0 <= iy < hh and linhas[iy, ix]:
                        hits += 1
                sc = hits / tot if tot else 0
                if sc > melhor[0]:
                    melhor = (sc, a, b, ang)
        sc, a, b, ang = melhor
        if sc < 0.3:
            a = b = dist; ang = 0.0
        t = math.radians(ang)
        u = ux * math.cos(t) + uy * math.sin(t)
        v = -ux * math.sin(t) + uy * math.cos(t)
        fase = math.degrees(math.atan2(v / max(1e-6, b), u / max(1e-6, a)))
        # trechos da órbita onde a linha existe na imagem (em graus do parâmetro), para desenhar só essa parte
        hits = []
        for q in range(0, 360, 3):
            qr = math.radians(q)
            px_ = a * math.cos(qr); py_ = b * math.sin(qr)
            gx = cx + px_ * math.cos(t) - py_ * math.sin(t) - x0
            gy = cy + px_ * math.sin(t) + py_ * math.cos(t) - y0
            ix, iy = int(gx), int(gy)
            hits.append(0 <= ix < ww and 0 <= iy < hh and bool(linhas[iy, ix]))
        arcos = []
        ini = None
        for q_i, hv in enumerate(hits + [False]):
            if hv and ini is None:
                ini = q_i * 3
            elif not hv and ini is not None:
                if q_i * 3 - ini >= 12:
                    arcos.append([ini - 3, q_i * 3 + 3])
                ini = None
        saida.append(dict(a=a / r, b=b / r, ang=ang, fase=fase, score=round(sc, 2), sat=s, arcos=arcos if sc >= 0.3 else []))
    return saida


def tracar_camadas(rec, regiao, k=22, eps=0.8, area_min=4, brilho_glow=0.62, prefixo="t"):
    """Vetoriza um recorte em k camadas de cor (como um traçador vetorial), empilhadas do escuro ao claro.
    Camadas claras ganham brilho (neon). Devolve (defs, grupos_svg, n_pontos)."""
    h, w = rec.shape[:2]
    suave = cv2.bilateralFilter(rec, 3, 25, 3)
    lab = cv2.cvtColor(suave, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    sel = regiao.reshape(-1) > 0
    if sel.sum() < k * 4:
        return "", "", 0
    amostra = lab[sel]
    if len(amostra) > 40000:
        amostra = amostra[np.random.default_rng(1).choice(len(amostra), 40000, replace=False)]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, _, cen = cv2.kmeans(amostra, k, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    dist = ((lab[:, None, :] - cen[None, :, :]) ** 2).sum(2)
    rot = dist.argmin(1).reshape(h, w).astype(np.uint8)
    rot = cv2.medianBlur(rot, 3)
    ordem = np.argsort(cen[:, 0])               # escuro -> claro
    cores = cv2.cvtColor(cen.reshape(1, -1, 3).astype(np.uint8), cv2.COLOR_LAB2BGR)[0]
    fid = _nid(prefixo + "g")
    grupos, n_pts = [], 0
    base_cor = cores[ordem[0]]
    for j, ci in enumerate(ordem):
        msk = (rot == ci) & (regiao > 0)
        if msk.sum() < area_min:
            continue
        if j > 0:
            msk = cv2.dilate(msk.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0
            msk &= regiao > 0
        ds = []
        for dpath, _c in _caminhos(msk, eps=eps, area_min=area_min, max_pts=20000):
            ds.append(dpath)
            n_pts += dpath.count("L") + 1
        if not ds:
            continue
        cor = _hex(_bgr2rgb(cores[ci]))
        claro = cen[ci][0] / 255.0 >= brilho_glow
        grupos.append('<path d="%s" fill="%s" fill-rule="evenodd"%s/>' % ("".join(ds), cor, ' filter="url(#%s)"' % fid if claro else ""))
    defs = ('<filter id="%s" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="%.2f" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>') % (fid, max(0.5, min(h, w) * 0.004))
    return defs, "".join(grupos), n_pts


def svg_esfera_camadas(img, cx, cy, r, rotulo="esfera", k=30):
    """Esfera multicamadas fiel: halo medido + k camadas de cor vetorizadas + brilho nas camadas claras."""
    m = medir_esfera(img, cx, cy, r)
    x0, y0, w, h = m["caixa"]
    c_x, c_y, rr = m["cx"], m["cy"], m["r"]
    rb = rr * max(1.07, m["raio_borda"] + 0.06)
    regiao = np.zeros((h, w), np.uint8)
    cv2.circle(regiao, (int(round(c_x)), int(round(c_y))), int(round(rb)), 1, -1)
    defs_t, grupos, n_pts = tracar_camadas(m["rec"], regiao, k=k, prefixo="e")
    hid = _nid("h")
    if m["halo"]:
        t0 = m["halo"][0]
        hs = '<stop offset="0" stop-color="%s" stop-opacity="%.2f"/>' % (_hex(t0[1]), t0[2])
        hs += "".join('<stop offset="%.3f" stop-color="%s" stop-opacity="%.2f"/>' % (t / 1.5, _hex(c), a) for t, c, a in m["halo"])
        hs += '<stop offset="1" stop-color="%s" stop-opacity="0"/>' % _hex(m["halo"][-1][1])
    else:
        hs = '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
    svg = ('<svg class="esfera-svg" viewBox="0 0 %d %d" preserveAspectRatio="none" role="img" aria-label="%s">'
           '<defs><radialGradient id="%s" gradientUnits="userSpaceOnUse" cx="%.1f" cy="%.1f" r="%.1f">%s</radialGradient>%s</defs>'
           '<circle class="halo" cx="%.1f" cy="%.1f" r="%.1f" fill="url(#%s)"/><g class="camadas">%s</g></svg>') % (
        w, h, rotulo.replace('"', "'"), hid, c_x, c_y, rr * 1.5, hs, defs_t, c_x, c_y, rr * 1.5, hid, grupos)
    return svg, [x0, y0, w, h], dict(m, pontos=n_pts)


# ------------------------------------------------------------------ botões / painéis
def _forma(h, w, raio):
    m = np.zeros((h, w), np.uint8)
    r = int(max(0, min(raio, w / 2, h / 2)))
    cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 1, -1)
    cv2.rectangle(m, (0, r), (w - 1, h - 1 - r), 1, -1)
    for c in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)):
        if r > 0:
            cv2.circle(m, c, r, 1, -1)
    return m


def medir_caixa(img, b, raio, texto_caixa=None):
    """Mede uma caixa de borda curva: cor/espessura da borda, brilho externo, gradiente interno."""
    H, W = img.shape[:2]
    x, y, w, h = [int(round(v)) for v in b]
    x, y = max(0, x), max(0, y)
    w, h = min(w, W - x), min(h, H - y)
    pad = int(max(4, 0.6 * h))
    X0, Y0, X1, Y1 = max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad)
    rec = img[Y0:Y1, X0:X1]
    V = rec.max(axis=2).astype(np.float32)
    forma = np.zeros(rec.shape[:2], np.uint8)
    forma[y - Y0:y - Y0 + h, x - X0:x - X0 + w] = _forma(h, w, raio)
    din = cv2.distanceTransform(forma, cv2.DIST_L2, 3)
    dout = cv2.distanceTransform(1 - forma, cv2.DIST_L2, 3)
    # borda: faixa onde o brilho é maior perto da linha da forma
    faixa = ((din > 0) & (din <= max(3, 0.12 * h))) | ((dout > 0) & (dout <= 2))
    vv = V[faixa]
    lim = np.percentile(vv, 85) if vv.size else 255
    cor_borda = _bgr2rgb(np.median(rec[faixa][vv >= lim], axis=0)) if vv.size else [255, 255, 255]
    # cor do neon (saturada) = brilho da borda que não é o fio branco do meio
    S_ = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)[:, :, 1]
    sel = faixa & (S_ > 120) & (V > np.percentile(vv, 40) if vv.size else True)
    cor_neon = _bgr2rgb(np.median(rec[sel], axis=0)) if sel.sum() > 5 else cor_borda
    # espessura: largura da faixa clara acima de 60% entre fundo e pico, na coluna do meio
    col = V[:, (x - X0) + w // 2]
    pico = float(col[max(0, y - Y0 - 3):y - Y0 + max(4, int(0.25 * h))].max()) if len(col) else 255
    fundo_out = float(np.median(V[dout > 0.45 * pad])) if (dout > 0.45 * pad).any() else 20
    meio = fundo_out + 0.6 * (pico - fundo_out)
    esp = int(((col[max(0, y - Y0 - 3):y - Y0 + int(0.3 * h)]) >= meio).sum())
    esp = max(1, min(int(0.18 * h), esp))
    # brilho externo: quanto o brilho cai saindo da forma
    glow = []
    for dd in range(2, pad, max(1, pad // 10)):
        m = (dout >= dd) & (dout < dd + max(1, pad // 10))
        if m.any():
            glow.append((dd, float(np.median(V[m])) - fundo_out))
    g0 = glow[0][1] if glow else 0
    raio_glow = next((dd for dd, e in glow if e < 0.35 * g0), pad) if g0 > 4 else 0
    forca_glow = float(np.clip(g0 / 120.0, 0, 1))
    # preenchimento: 8 faixas de cima para baixo, sem texto/ícone e sem a borda
    interior = din > max(esp + 1, 0.12 * h)
    if texto_caixa is not None:
        tx, ty, tw, th = [int(round(v)) for v in texto_caixa]
        interior[max(0, ty - Y0 - 2):ty - Y0 + th + 2, max(0, tx - X0 - 2):tx - X0 + tw + 2] = False
    faixas = []
    for k in range(8):
        a0, a1 = y - Y0 + int(h * k / 8), y - Y0 + int(h * (k + 1) / 8)
        m = interior.copy()
        m[:a0] = False
        m[a1:] = False
        px = rec[m]
        if len(px) > 5:
            vv = px.max(axis=1)
            px = px[vv <= np.percentile(vv, 70)]
            faixas.append(((k + 0.5) / 8, _bgr2rgb(np.median(px, axis=0))))
    # brilho interno junto da borda
    perto = (din > esp) & (din <= esp + max(2, 0.12 * h))
    longe = din > 0.3 * h
    inner = 0.0
    if perto.any() and longe.any():
        inner = float(np.clip((np.median(V[perto]) - np.median(V[longe])) / 120.0, 0, 1))
    return dict(cor_borda=cor_borda, cor_neon=cor_neon, espessura=esp, raio_glow=raio_glow, forca_glow=forca_glow,
                faixas=faixas, brilho_interno=inner, pico_borda=pico, fundo=fundo_out)


def svg_icone(img, b):
    """Vetoriza um ícone de traço neon (duas camadas: cor + núcleo claro)."""
    H, W = img.shape[:2]
    x, y, w, h = [int(round(v)) for v in b]
    x, y = max(0, x), max(0, y)
    rec = img[y:y + h, x:x + w]
    if rec.size == 0:
        return ""
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
    V = hsv[:, :, 2].astype(np.float32)
    S = hsv[:, :, 1].astype(np.float32)
    fundo = cv2.medianBlur(V.astype(np.uint8), max(3, (min(w, h) // 3) | 1)).astype(np.float32)
    luz = (V - fundo > 30) & (V > 120)
    nucleo = (V > 225) & (S < 110)
    fid = _nid("fi")
    partes = []
    for msk, cls in ((luz, "luz"), (nucleo, "nucleo")):
        for dpath, cnt in _caminhos(msk, eps=0.5, area_min=2):
            partes.append('<path class="%s" d="%s" fill="%s" fill-rule="evenodd"/>' % (cls, dpath, _hex(_cor_contorno(rec, msk, cnt))))
    if not partes:
        return ""
    return ('<svg class="icone-svg" viewBox="0 0 %d %d" aria-hidden="true"><defs><filter id="%s" x="-40%%" y="-40%%" width="180%%" height="180%%">'
            '<feGaussianBlur stdDeviation="%.2f" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
            '<g filter="url(#%s)">%s</g></svg>') % (w, h, fid, max(0.5, h * 0.03), fid, "".join(partes))
