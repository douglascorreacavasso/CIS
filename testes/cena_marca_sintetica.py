# -*- coding: utf-8 -*-
"""(13/11, Douglas) Cenas de teste COM resposta certa para a marca d'água:
escada em perspectiva (madeira + espelho claro + sombra) e uma marca em mosaico (símbolo + palavra + ®), girada,
semitransparente, como a da foto do Douglas. Devolve foto marcada, foto limpa, alfa verdadeiro e pinceladas de pessoa."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import glob

FONTES = [f for f in glob.glob("/usr/share/fonts/**/*.ttf", recursive=True) if "Sans" in f or "sans" in f] or \
         glob.glob("/usr/share/fonts/**/*.ttf", recursive=True)


def escada(H, W, rs):
    img = np.zeros((H, W, 3), np.float32)
    madeira = np.array([30, 45, 75], np.float32) * rs.uniform(0.8, 1.3)
    # veios de madeira: ruído esticado na horizontal
    vei = cv2.resize(rs.normal(0, 1, (H // 2 + 1, W // 40 + 1)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    img[:] = madeira + 14 * vei[..., None]
    n = rs.integers(5, 9)
    y = rs.uniform(0.02, 0.1) * H
    inc = rs.uniform(-0.12, 0.12)
    passo = H / n
    for i in range(n):
        y0 = y + i * passo
        espelho = rs.uniform(0.18, 0.3) * passo
        xs = np.arange(W)
        topo = (y0 + inc * (xs - W / 2) * (0.6 + 0.08 * i)).astype(np.float32)
        Y = np.arange(H)[:, None]
        faixa = (Y >= topo[None]) & (Y < topo[None] + espelho)
        cor = np.array([200, 205, 210], np.float32) * rs.uniform(0.75, 1.05)
        grad = np.clip((Y - topo[None]) / max(espelho, 1), 0, 1)[..., None]
        img = np.where(faixa[..., None], cor * (1 - 0.15 * grad), img)
        sombra = (Y >= topo[None] + espelho) & (Y < topo[None] + espelho + 0.12 * passo)
        img = np.where(sombra[..., None], img * 0.35, img)
        linha = np.abs(Y - topo[None]) < 1.2
        img = np.where(linha[..., None], img * 0.5, img)
    # pessoa / objeto escuro no canto (algo que não é marca)
    if rs.random() < 0.7:
        cx = int(rs.uniform(0.05, 0.25) * W)
        cv2.ellipse(img, (cx, int(H * 0.6)), (int(W * 0.08), int(H * 0.5)), 0, 0, 360, (45, 60, 95), -1)
    img += rs.normal(0, 2.5, img.shape).astype(np.float32)
    return np.clip(img, 0, 255).astype(np.uint8)


def logo(alt, rs, palavra="Fotomarca"):
    """Símbolo (quadrado arredondado com câmera) + palavra + ® pequeno. Devolve alfa 0..1."""
    f = ImageFont.truetype(FONTES[0], int(alt * 0.9))
    larg = int(alt * 1.3 + f.getlength(palavra) + alt * 0.6)
    im = Image.new("L", (larg, int(alt * 1.4)), 0)
    d = ImageDraw.Draw(im)
    t = max(2, alt // 9)
    d.rounded_rectangle([t, int(alt * 0.15), alt, int(alt * 1.15)], radius=alt // 4, outline=255, width=t)
    d.ellipse([alt * 0.35, alt * 0.5, alt * 0.75, alt * 0.9], outline=255, width=t)
    d.text((int(alt * 1.25), int(alt * 0.2)), palavra, font=f, fill=255)
    rx = int(alt * 1.3 + f.getlength(palavra))
    d.ellipse([rx, int(alt * 0.05), rx + alt // 4, int(alt * 0.05) + alt // 4], outline=255, width=1)
    return np.asarray(im, np.float32) / 255.0


def mosaico(H, W, rs, alt=None, ang=None):
    alt = alt or int(rs.uniform(0.045, 0.075) * min(H, W) * 1.6)
    ang = rs.uniform(-4, 14) if ang is None else ang
    L = logo(alt, rs)
    lh, lw = L.shape
    A = np.zeros((H * 2, W * 2), np.float32)
    px, py = int(lw * rs.uniform(1.1, 1.4)), int(lh * rs.uniform(2.0, 2.8))
    copias = []
    for j, yy in enumerate(range(0, 2 * H - lh, py)):
        off = (j % 2) * px // 2
        for xx in range(-off, 2 * W - lw, px):
            if xx < 0:
                continue
            A[yy:yy + lh, xx:xx + lw] = np.maximum(A[yy:yy + lh, xx:xx + lw], L)
            copias.append((xx + lw / 2, yy + lh / 2))
    M = cv2.getRotationMatrix2D((W, H), ang, 1.0)
    A = cv2.warpAffine(A, M, (2 * W, 2 * H), flags=cv2.INTER_LINEAR)
    x0, y0 = W // 2, H // 2
    A = A[y0:y0 + H, x0:x0 + W]
    cs = []
    for cx, cy in copias:
        p = M @ np.array([cx, cy, 1.0])
        if 0 <= p[0] - x0 < W and 0 <= p[1] - y0 < H:
            cs.append((p[0] - x0, p[1] - y0))
    return A, cs, dict(alt=alt, ang=ang, lw=lw, lh=lh)


def cena(seed, H=560, W=680, opac=None):
    rs = np.random.default_rng(seed)
    limpa = escada(H, W, rs)
    A, cs, info = mosaico(H, W, rs)
    s = rs.uniform(0.22, 0.6) if opac is None else opac
    a = (A * s)[..., None]
    marcada = np.clip(limpa.astype(np.float32) * (1 - a) + 235 * a + rs.normal(0, 1.5, limpa.shape), 0, 255).astype(np.uint8)
    # JPEG leve, como foto da internet
    ok, b = cv2.imencode(".jpg", marcada, [cv2.IMWRITE_JPEG_QUALITY, int(rs.uniform(80, 95))])
    marcada = cv2.imdecode(b, cv2.IMREAD_COLOR)
    # pinceladas de pessoa: 2 a 4 cópias, borrão gordo (pega fundo junto) e às vezes só parte da logo
    pincel = np.zeros((H, W), np.uint8)
    dentro = [c for c in cs if info["lw"] * 0.3 < c[0] < W - info["lw"] * 0.3 and info["lh"] * 0.6 < c[1] < H - info["lh"] * 0.6]
    rs.shuffle(dentro)
    for cx, cy in dentro[:int(rs.integers(2, 5))]:
        m = ((A > 0.15) * 255).astype(np.uint8)
        caixa = np.zeros_like(m)
        fr = rs.uniform(0.5, 1.0)
        hw, hh = int(info["lw"] * 0.55 * fr), int(info["lh"] * 0.6)
        caixa[max(0, int(cy) - hh):int(cy) + hh, max(0, int(cx) - hw):int(cx) + hw] = 255
        r = int(rs.uniform(4, 10))
        pincel |= cv2.dilate(m & caixa, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    return dict(marcada=marcada, limpa=limpa, alfa=A * s, forma=A, pincel=pincel, copias=cs, info=dict(info, opac=s))


if __name__ == "__main__":
    import sys
    c = cena(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    cv2.imwrite(sys.argv[2] if len(sys.argv) > 2 else "cena.png",
                np.hstack([c["marcada"], cv2.cvtColor(c["pincel"], cv2.COLOR_GRAY2BGR) // 2 + c["marcada"] // 2]))
