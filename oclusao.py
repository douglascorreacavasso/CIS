# -*- coding: utf-8 -*-
"""OCLUSÃO DE ESFERAS / PLANETAS (10/11 20:15, pedido do Douglas).

"Quando pega uma área num objeto assim, o correto é transformar em camadas": o planeta que está ATRÁS de uma nuvem
(ou de outro planeta) não está inteiro na imagem. Então:
  1. acha o que está na frente dele dentro do disco (achar):
       · a borda do planeta é medida por ângulo: onde a borda aparece (gradiente forte no raio) o planeta está à
         vista; onde ela some, alguma coisa está na frente;
       · o modelo de cor do planeta vem do lado oposto ao escondido (k-means no a/b do Lab, sem o brilho, para a luz
         da borda não contar como "outra coisa");
       · o que foge desse modelo (cor bem diferente ou bem mais claro), ligado à borda escondida, é o objeto da frente;
       · outro planeta na frente é geométrico (o disco dele);
  2. reconstrói a parte escondida do planeta com a superfície do próprio planeta (reconstruir): espelha o lado
     visível e corrige a luz pela diferença suave entre os dois lados (não fica torto, nem com emenda);
  3. a parte do objeto da frente que cobria o planeta vira uma camada recortada POR CIMA (frente_png);
  4. quem_na_frente(A, B): entre dois discos que se cruzam, o da frente é o que tem a borda visível no cruzamento."""
import math
import numpy as np, cv2

NB = 36


def _bins(ang):
    return ((ang + math.pi) / (2 * math.pi) * NB).astype(int) % NB


def achar(img, cx, cy, r, outros=()):
    """outros = discos (cx, cy, r) que estão NA FRENTE deste. Devolve dict ou None."""
    H, W = img.shape[:2]
    P = int(r * 1.5) + 4
    x0, y0, x1, y1 = max(0, int(cx - P)), max(0, int(cy - P)), min(W, int(cx + P)), min(H, int(cy + P))
    rec = img[y0:y1, x0:x1]
    h, w = rec.shape[:2]
    if h < 8 or w < 8 or r < 6:
        return None
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - (cx - x0), yy - (cy - y0))
    ang = np.arctan2(yy - (cy - y0), xx - (cx - x0))
    b = _bins(ang)
    lab = cv2.cvtColor(cv2.GaussianBlur(rec, (0, 0), 1.0), cv2.COLOR_BGR2LAB).astype(np.float32)
    g = cv2.GaussianBlur(cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    rad = np.abs(gx * np.cos(ang) + gy * np.sin(ang))
    banda = (d > 0.9 * r) & (d < 1.1 * r)
    vis = np.array([np.percentile(rad[banda & (b == i)], 90) if (banda & (b == i)).any() else 0 for i in range(NB)])
    vs = np.convolve(np.r_[vis[-2:], vis, vis[:2]], np.ones(3) / 3, "same")[2:-2]
    visivel = vs > 0.45 * np.percentile(vs, 80)
    disco = d < 0.97 * r
    oc_geo = np.zeros((h, w), bool)
    for (ox, oy, orr) in outros:
        oc_geo |= np.hypot(xx - (ox - x0), yy - (oy - y0)) < orr
    inv = ~visivel
    ca = (np.arange(NB) + 0.5) / NB * 2 * math.pi - math.pi
    if inv.any() and inv.sum() < NB * 0.8:
        mx, my = np.cos(ca[inv]).sum(), np.sin(ca[inv]).sum()
        n_ = math.hypot(mx, my) + 1e-6
        lado = (np.cos(ang) * mx / n_ + np.sin(ang) * my / n_) < -0.15
    else:
        lado = np.ones((h, w), bool)
    modelo = disco & (d > 0.2 * r) & (d < 0.85 * r) & lado & ~oc_geo
    if modelo.sum() < 50:
        modelo = disco & (d < 0.6 * r) & ~oc_geo
    oc = np.zeros((h, w), bool)
    # o que esconde a borda já é outro planeta na frente? então não procura nuvem (não inventa recorte)
    so_geo = False
    if outros and inv.any():
        em_geo = 0
        for i in np.where(inv)[0]:
            px_, py_ = cx + r * math.cos(ca[i]), cy + r * math.sin(ca[i])
            em_geo += any(math.hypot(px_ - ox, py_ - oy) < orr * 1.05 for (ox, oy, orr) in outros)
        so_geo = em_geo >= 0.5 * inv.sum()
    if modelo.sum() >= 30 and not so_geo:
        AB = lab[..., 1:3]
        pts = AB[modelo].astype(np.float32)
        K = min(4, max(1, len(pts) // 20))
        _, _, cen = cv2.kmeans(pts, K, None, (3, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
        D = np.min(np.linalg.norm(AB[..., None, :] - cen[None, None], axis=-1), axis=-1)
        dm = float(np.percentile(D[modelo], 90))
        Lm = float(np.percentile(lab[..., 0][modelo], 97))
        rimvis = visivel[b] & (d > 0.72 * r)
        forte = ((D > max(20, dm * 1.8)) | ((lab[..., 0] > Lm + 20) & ~rimvis)) & disco
        forte = cv2.morphologyEx(forte.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        fraco = (D > max(10, dm * 1.2)) & disco
        fr = cv2.morphologyEx(fraco.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(fr)
        borda = (d > 0.8 * r) & disco & (~visivel[b])
        nd = disco.sum()
        for i in range(1, n):
            comp = lb == i
            if (comp & forte).sum() > 0.003 * nd and (comp & borda).sum() > max(6, 0.002 * nd):
                # continua para fora do disco (nuvem passa na frente e segue): mesma cor logo depois da borda
                bs = np.unique(b[comp & borda])
                anel = (d > 1.04 * r) & (d < 1.3 * r) & np.isin(b, bs)
                if anel.sum() >= 8:
                    mc = AB[comp & forte].mean(axis=0)
                    perto = np.linalg.norm(AB[anel] - mc, axis=1) < max(14.0, 0.5 * float(np.linalg.norm(AB[comp & forte] - mc, axis=1).mean()) + 8)
                    if perto.mean() < 0.07:
                        continue
                oc |= comp
        oc = cv2.morphologyEx(oc.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
        oc &= disco
    so_cor = oc.copy()
    oc |= oc_geo & (d < 1.02 * r)
    frac = float(oc[disco].mean()) if disco.any() else 0.0
    return dict(x0=x0, y0=y0, cx=cx - x0, cy=cy - y0, r=r, oc=oc, frente=so_cor, visivel=visivel, frac=frac,
                frac_frente=float(so_cor[disco].mean()) if disco.any() else 0.0)


def reconstruir(img, info):
    """Cópia da imagem com a parte escondida do planeta refeita com a superfície dele mesmo."""
    out = img.copy()
    x0, y0, oc = info["x0"], info["y0"], info["oc"]
    if not oc.any():
        return out
    h, w = oc.shape
    rec = out[y0:y0 + h, x0:x0 + w].astype(np.float32)
    cx, cy, r = info["cx"], info["cy"], info["r"]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    disco = np.hypot(dx, dy) < r * 1.02
    preenchido = np.zeros((h, w), bool)
    # a correção de luz só aprende longe do que está na frente e longe da borda (não puxa cor da nuvem)
    longe = (cv2.erode((~oc).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & (np.hypot(dx, dy) < r * 0.85)
    fonte = np.zeros_like(rec)
    corr_val = np.zeros_like(rec)
    corr_peso = np.zeros((h, w), np.float32)
    # espelhos e giros do disco: o primeiro que cai em superfície visível vale
    for (ax, ay, bx, by) in ((-1, 0, 0, 1), (1, 0, 0, -1), (-1, 0, 0, -1), (0, -1, 1, 0), (0, 1, -1, 0)):
        sx = cx + ax * dx + ay * dy
        sy = cy + bx * dx + by * dy
        mx_, my_ = sx.astype(np.float32), sy.astype(np.float32)
        amostra = cv2.remap(rec, mx_, my_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        si, sj = np.clip(np.round(sy).astype(int), 0, h - 1), np.clip(np.round(sx).astype(int), 0, w - 1)
        ok_fonte = ~oc[si, sj] & (np.hypot(sx - cx, sy - cy) < r * 0.98)
        usar = oc & disco & ~preenchido & ok_fonte
        fonte[usar] = amostra[usar]
        preenchido |= usar
        # diferença de luz entre o lado de cá (visível) e o espelho dele (também visível): corrige a iluminação
        par = longe & ok_fonte
        corr_val[par] += (rec - amostra)[par]
        corr_peso[par] += 1
        if preenchido[oc & disco].all():
            break
    sig = max(2.0, r / 4.0)
    num = cv2.GaussianBlur(corr_val, (0, 0), sig)
    den = cv2.GaussianBlur(corr_peso, (0, 0), sig)[..., None]
    corr = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0)
    fonte = np.clip(fonte + np.clip(corr, -28, 28), 0, 255)
    resto = oc & disco & ~preenchido
    m = (oc & disco).astype(np.float32)
    a = cv2.GaussianBlur(m, (0, 0), 1.6)[..., None] * disco[..., None]
    novo = rec * (1 - a) + fonte * a
    if resto.any():
        nv = np.clip(novo, 0, 255).astype(np.uint8)
        nv = cv2.inpaint(nv, resto.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA)
        novo = nv.astype(np.float32)
    out[y0:y0 + h, x0:x0 + w] = np.clip(novo, 0, 255).astype(np.uint8)
    return out


def frente_png(img, info, folga=2):
    """A parte do objeto da frente que cobria o planeta, recortada (BGRA) para ir por cima. (png, [x, y, w, h])"""
    m = info["frente"]
    if not m.any():
        return None, None
    h, w = m.shape
    d = np.hypot(*np.mgrid[0:h, 0:w][::-1] - np.array([info["cx"], info["cy"]])[:, None, None])
    mk = cv2.dilate(m.astype(np.uint8), np.ones((2 * folga + 1, 2 * folga + 1), np.uint8)).astype(np.float32)
    # a borda do disco atrás da nuvem também fica coberta (senão a beirada do planeta aparece riscando a nuvem)
    yy, xx = np.mgrid[0:h, 0:w]
    b = _bins(np.arctan2(yy - info["cy"], xx - info["cx"]))
    perto_borda = m & (d > info["r"] * 0.8)
    bs = np.unique(b[perto_borda]) if perto_borda.any() else []
    if len(bs):
        anel = (d > info["r"] * 0.85) & (d < info["r"] * 1.1) & np.isin(b, bs)
        mk = np.maximum(mk, anel.astype(np.float32))
    mk *= (d < info["r"] * 1.12)
    a = cv2.GaussianBlur(mk, (0, 0), 1.2)
    ys, xs = np.where(a > 0.02)
    if len(xs) == 0:
        return None, None
    X0, X1, Y0, Y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    x0, y0 = info["x0"], info["y0"]
    rec = img[y0 + Y0:y0 + Y1, x0 + X0:x0 + X1]
    png = np.dstack([rec, (np.clip(a[Y0:Y1, X0:X1], 0, 1) * 255).astype(np.uint8)])
    return png, [x0 + X0, y0 + Y0, X1 - X0, Y1 - Y0]


def cortar_halo(sprite, bb, info):
    """No sprite do planeta, a luz de fora do disco só vale onde a borda dele aparece (não leva pedaço de nuvem)."""
    h, w = sprite.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = info["cx"] + info["x0"] - bb[0], info["cy"] + info["y0"] - bb[1]
    d = np.hypot(xx - cx, yy - cy)
    b = _bins(np.arctan2(yy - cy, xx - cx))
    vis = info["visivel"].astype(np.float32)
    vis = np.convolve(np.r_[vis[-1:], vis, vis[:1]], np.ones(3) / 3, "same")[1:-1]
    k = np.where(d > info["r"] * 1.0, vis[b], 1.0)
    out = sprite.copy()
    out[..., 3] = (out[..., 3].astype(np.float32) * k).astype(np.uint8)
    return out


def quem_na_frente(img, A, B):
    """A, B = (cx, cy, r) em pixels. Devolve 'A', 'B' ou None (não se cruzam)."""
    (ax, ay, ar), (bx, by, br) = A, B
    if math.hypot(ax - bx, ay - by) >= ar + br or math.hypot(ax - bx, ay - by) < 1:
        return None
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    H, W = g.shape

    def forca(c, o):
        (cx, cy, r), (ox, oy, orr) = c, o
        vals = []
        for t in np.linspace(0, 2 * math.pi, 240, endpoint=False):
            x, y = cx + r * math.cos(t), cy + r * math.sin(t)
            if math.hypot(x - ox, y - oy) < orr * 0.95 and 0 <= int(x) < W and 0 <= int(y) < H:
                vals.append(abs(gx[int(y), int(x)] * math.cos(t) + gy[int(y), int(x)] * math.sin(t)))
        return float(np.median(vals)) if vals else 0.0
    fa, fb = forca(A, B), forca(B, A)
    return "A" if fa >= fb else "B"
