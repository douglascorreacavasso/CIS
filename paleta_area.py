# -*- coding: utf-8 -*-
"""Paleta / padrão por ÁREA (12/11, Douglas): cada área marcada ganha a sua paleta (de uma imagem de referência, de uma
paleta pronta ou de uma cor) e/ou um padrão (listras, pontos, xadrez, hexágonos, ondas, grade), só nos objetos da área
ou na área inteira. Feito na imagem ANTES de gerar, então recortes, esferas e efeitos já nascem com as cores novas.

Elemento: {"tipo": "paleta", "caixa": [x,y,w,h], "contorno"?: [[x,y],...], "paleta": {"fonte": "preset"|"imagem"|"cor"|"fundo",
           "preset": "neon", "img": "assets/paleta_<id>.jpg", "cor": "#ff5ad1", "forca": 0..10, "onde": "objetos"|"tudo",
           "padrao": "nenhum"|"listras"|..., "padrao_forca": 0..10, "padrao_tam": px, "padrao_cor": "#ffffff", "padrao_ang": graus}}
"""
import os

import cv2
import numpy as np

PRESETS = {   # cores em RGB (a paleta vira a média/desvio de cor em Lab)
    "neon": ["#ff2fd1", "#22e4ff", "#7a3cff", "#fffb3d"], "por_do_sol": ["#ff7e3d", "#ffb24d", "#d6336c", "#5a2a7a"],
    "oceano": ["#0a4d8c", "#1fa2c9", "#7fe3e0", "#0b2545"], "floresta": ["#2d6a4f", "#74c69d", "#d8f3dc", "#1b4332"],
    "pastel": ["#ffd6e0", "#c3f0ca", "#cde7ff", "#fff1c1"], "fogo": ["#ff3d00", "#ffb300", "#ff6f00", "#3e0a00"],
    "gelo": ["#e0f7ff", "#9ad9ff", "#4aa3df", "#ffffff"], "ouro": ["#ffd166", "#c99a2e", "#7a5a12", "#fff3c4"],
    "galaxia": ["#2a0a5e", "#7b2cbf", "#e0aaff", "#10002b"], "retro": ["#f4a259", "#5b8e7d", "#bc4b51", "#f4e285"],
    "mono_frio": ["#0d1b2a", "#415a77", "#778da9", "#e0e1dd"], "mono_quente": ["#2b1d0e", "#7f5539", "#b08968", "#ede0d4"],
}
PADROES = ["nenhum", "listras", "pontos", "xadrez", "hexagonos", "ondas", "grade", "diagonal", "circulos", "ruido"]


def _rgb2bgr(h):
    h = str(h).lstrip("#")
    try:
        return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))
    except Exception:
        return (255, 90, 209)


def _ref_preset(nome):
    cores = PRESETS.get(nome) or PRESETS["neon"]
    im = np.zeros((40, 40 * len(cores), 3), np.uint8)
    for i, c in enumerate(cores):
        im[:, i * 40:(i + 1) * 40] = _rgb2bgr(c)
    return cv2.GaussianBlur(im, (0, 0), 8)


def _mascara_area(el, W, H):
    m = np.zeros((H, W), np.float32)
    if el.get("contorno") and len(el["contorno"]) >= 3:
        P = np.array([[p[0] * W, p[1] * H] for p in el["contorno"]], np.int32)
        cv2.fillPoly(m, [P], 1.0)
    else:
        x, y, w, h = [float(v) for v in el["caixa"]]
        cv2.rectangle(m, (int(x * W), int(y * H)), (int((x + w) * W), int((y + h) * H)), 1.0, -1)
    return m


def _objetos(img, area):
    """Dentro da área: o que se destaca do fundo (mais claro/saturado que a vizinhança), com borda macia."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    V, S = hsv[..., 2], hsv[..., 1]
    k = max(15, int(max(img.shape[:2]) / 40)) | 1
    dv = V - cv2.GaussianBlur(V, (k, k), 0)
    ds = S - cv2.GaussianBlur(S, (k, k), 0)
    o = np.clip((dv + ds * .5) / 40.0, 0, 1) * (V > 40)
    o = cv2.morphologyEx(o, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return cv2.GaussianBlur(o, (0, 0), 2) * area


def _transferir(img, peso, ref, forca):
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    R = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32).reshape(-1, 3)
    w = peso.reshape(-1)[:, None]
    sw = max(1e-3, float(w.sum()))
    Lf = L.reshape(-1, 3)
    mu = (Lf * w).sum(0) / sw
    sd = np.sqrt(((Lf - mu) ** 2 * w).sum(0) / sw) + 1e-3
    mr, sr = R.mean(0), R.std(0) + 1e-3
    T = (Lf - mu) * (sr / sd) + mr
    T[:, 0] = Lf[:, 0] * .65 + T[:, 0] * .35                    # luz quase igual: o desenho continua legível
    # a cor nova não pode sair mais "lavada" que a original (paleta clara deixava tudo esbranquiçado)
    co = np.hypot(Lf[:, 1] - 128, Lf[:, 2] - 128); ct = np.hypot(T[:, 1] - 128, T[:, 2] - 128) + 1e-3
    g = np.clip(np.maximum(1.0, co * .95 / ct), 1, 4)[:, None]
    T[:, 1:] = 128 + (T[:, 1:] - 128) * g
    k = min(1.0, forca / 10.0)
    T = Lf + (T - Lf) * (w * k)
    return cv2.cvtColor(np.clip(T.reshape(L.shape), 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def _padrao(nome, W, H, tam, ang):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.radians(ang or 0)
    u, v = xx * np.cos(a) + yy * np.sin(a), -xx * np.sin(a) + yy * np.cos(a)
    t = max(3.0, float(tam or 14))
    if nome == "listras":
        p = (np.sin(u / t * np.pi) > 0).astype(np.float32)
    elif nome == "diagonal":
        p = (np.sin((u + v) / t * np.pi) > .3).astype(np.float32)
    elif nome == "pontos":
        p = ((np.hypot((u % t) - t / 2, (v % t) - t / 2)) < t * .22).astype(np.float32)
    elif nome == "circulos":
        r = np.hypot((u % (2 * t)) - t, (v % (2 * t)) - t)
        p = (np.abs(r - t * .6) < t * .08).astype(np.float32)
    elif nome == "xadrez":
        p = (((u // t) + (v // t)) % 2).astype(np.float32)
    elif nome == "grade":
        p = (((u % t) < 1.2) | ((v % t) < 1.2)).astype(np.float32)
    elif nome == "ondas":
        p = (np.abs(np.sin(v / t * np.pi + np.sin(u / (t * 2)) * 2)) < .18).astype(np.float32)
    elif nome == "hexagonos":
        s = t
        q = (u * np.sqrt(3) / 3 - v / 3) / s
        r = v * 2 / 3 / s
        x, z = q, r
        y_ = -x - z
        rx, ry, rz = np.round(x), np.round(y_), np.round(z)
        d = np.maximum.reduce([np.abs(rx - x), np.abs(ry - y_), np.abs(rz - z)])
        p = (d > .42).astype(np.float32)
    elif nome == "ruido":
        rng = np.random.default_rng(7)
        n = rng.random((max(2, int(H / t)), max(2, int(W / t)))).astype(np.float32)
        p = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    else:
        return None
    return cv2.GaussianBlur(p, (0, 0), .6)


def aplicar_um(img, el, pasta):
    P = el.get("paleta") or {}
    H, W = img.shape[:2]
    area = _mascara_area(el, W, H)
    area = cv2.GaussianBlur(area, (0, 0), max(2, W / 400))
    peso = _objetos(img, area) if P.get("onde", "objetos") == "objetos" else area
    out = img
    fonte = P.get("fonte") or "preset"
    ref = None
    locks = []
    if fonte == "motriz":
        from motriz_visual.bridge import referencia
        ref, locks, _ = referencia(P, el, W, H)
    elif fonte == "imagem" and P.get("img"):
        ref = cv2.imread(os.path.join(pasta, "assets", os.path.basename(str(P["img"]))))
    elif fonte == "cor":
        c = np.array(_rgb2bgr(P.get("cor") or "#ff5ad1"), np.float32)
        ref = np.clip(np.stack([c * f for f in (.45, .75, 1.0, 1.15)])[None].repeat(10, 0), 0, 255).astype(np.uint8)
    elif fonte == "fundo":
        fora = img[area < .1]                                         # as cores de fora da área (harmoniza com o resto)
        ref = fora.reshape(-1, 1, 3) if len(fora) > 100 else img
    elif fonte == "preset":
        ref = _ref_preset(P.get("preset") or "neon")
    if ref is not None and float(P.get("forca", 7)) > 0:
        out = _transferir(out, peso, ref, float(P.get("forca", 7)))
    pd = P.get("padrao") or "nenhum"
    if pd != "nenhum" and float(P.get("padrao_forca", 4)) > 0:
        pat = _padrao(pd, W, H, P.get("padrao_tam"), P.get("padrao_ang"))
        if pat is not None:
            k = min(1.0, float(P.get("padrao_forca", 4)) / 10.0) * .85
            cor = np.array(_rgb2bgr(P.get("padrao_cor") or "#ffffff"), np.float32)
            a = (pat * peso * k)[..., None]
            o = out.astype(np.float32)
            scr = 255 - (255 - o) * (1 - cor / 255.0)                  # padrão claro por cima (screen), mantém o desenho
            out = np.clip(o * (1 - a) + scr * a, 0, 255).astype(np.uint8)
    if locks:
        locked = np.zeros((H, W), dtype=bool)
        for token in locks:
            locked |= np.all(img == np.array(_rgb2bgr(token), dtype=np.uint8), axis=2)
        out = out.copy(); out[locked] = img[locked]
    return out


def aplicar(els, img, pasta):
    for el in els:
        if el.get("tipo") == "paleta" and not el.get("ignorar") and el.get("caixa"):
            try:
                img = aplicar_um(img, el, pasta)
            except Exception:
                if (el.get("paleta") or {}).get("fonte") == "motriz": raise
                import traceback; traceback.print_exc()
    return img


def previa(img, el, pasta, lado=520):
    """Só o pedaço da área (antes | depois), pequeno, para o editor."""
    H, W = img.shape[:2]
    x, y, w, h = [float(v) for v in el["caixa"]]
    x0, y0, x1, y1 = max(0, int(x * W)), max(0, int(y * H)), min(W, int((x + w) * W)), min(H, int((y + h) * H))
    pad = int(max(W, H) * .01)
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    sub = img[Y0:Y1, X0:X1].copy()
    e2 = dict(el)
    e2["caixa"] = [(x0 - X0) / max(1, X1 - X0), (y0 - Y0) / max(1, Y1 - Y0), (x1 - x0) / max(1, X1 - X0), (y1 - y0) / max(1, Y1 - Y0)]
    if el.get("contorno"):
        e2["contorno"] = [[(p[0] * W - X0) / max(1, X1 - X0), (p[1] * H - Y0) / max(1, Y1 - Y0)] for p in el["contorno"]]
    r = aplicar_um(sub, e2, pasta)
    f = min(1.0, lado / max(r.shape[:2]))
    r = cv2.resize(r, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else r
    import base64
    ok, b = cv2.imencode(".jpg", r, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return dict(img="data:image/jpeg;base64," + base64.b64encode(b.tobytes()).decode(), caixa=[X0 / W, Y0 / H, (X1 - X0) / W, (Y1 - Y0) / H])
