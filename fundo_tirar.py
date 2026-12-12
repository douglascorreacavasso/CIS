# -*- coding: utf-8 -*-
"""Tirar o plano de fundo (12/11, Douglas), como no Word: marca-texto MANTER (verde) / REMOVER (vermelho), ponta fina,
seleção inteligente ao vivo (GrabCut a partir dos objetos que o CIS já achou + os traços da pessoa).

Elemento: {"tipo": "tirar_fundo", "tracos": [[[x,y],...],...], "modos": ["+"|"-", ...], "raios": [r, ...],
           "novo": "importado"|"cor"|"gradiente"|"borrado"|"escuro", "fundo_img": "assets/fundo_usuario.jpg",
           "cor": "#101830", "cor2": "#3a1060", "inteligente": 0..10, "brilho_volta": true,
           "paleta": "assets/paleta_ref.jpg", "paleta_forca": 0..10}
O que fica (objetos) vai por cima do fundo novo; o "fundo inteligente" usa as cores do fundo novo para iluminar a borda
dos objetos (luz de contorno) e puxar um pouco o tom deles; a "paleta" passa as cores de uma imagem de referência para
os objetos mantidos (transferência de cor em Lab).
"""
import base64
import hashlib
import json
import os

import cv2
import numpy as np

S_TRAB = 820          # lado maior da imagem de trabalho do GrabCut (prévia e site usam a mesma, para dar igual)
FG_TIPOS = {"botao", "esfera", "planeta", "texto", "campo", "botao_icone", "cartao", "painel", "area", "manter",
            "nitido", "efeito", "galaxia", "logo", "titulo", "icone"}
_cache = {}


def _hex(c, d=(20, 16, 40)):
    try:
        c = str(c).lstrip("#")
        return (int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16))
    except Exception:
        return d


def _chave(el, els, shape):
    caixas = [[e.get("tipo"), [round(float(v), 4) for v in (e.get("caixa") or [])]] for e in els
              if e.get("tipo") in FG_TIPOS and not e.get("ignorar") and e.get("caixa")]
    s = json.dumps([el.get("tracos"), el.get("modos"), el.get("raios"), el.get("raio"), caixas, list(shape[:2]), "v2"])
    return hashlib.md5(s.encode()).hexdigest()


def mascara(img, el, els):
    """alfa 0..1 (H×W da imagem) do que FICA. Os traços mandam; o resto vem do GrabCut."""
    H, W = img.shape[:2]
    k = _chave(el, els, img.shape)
    if k in _cache:
        return _cache[k]
    f = min(1.0, S_TRAB / max(H, W))
    sm = cv2.resize(img, (max(8, int(W * f)), max(8, int(H * f))), interpolation=cv2.INTER_AREA) if f < 1 else img.copy()
    h, w = sm.shape[:2]
    m = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
    tem = False
    for e in els:
        if e.get("tipo") not in FG_TIPOS or e.get("ignorar") or not e.get("caixa"):
            continue
        x, y, bw, bh = [float(v) for v in e["caixa"]]
        if bw * bh > 0.6:            # caixa da tela inteira não diz nada
            continue
        if e.get("cx") is not None and e.get("r"):
            cv2.circle(m, (int(e["cx"] * w), int(e["cy"] * h)), max(1, int(e["r"] * w)), cv2.GC_PR_FGD, -1)
        else:
            cv2.rectangle(m, (int(x * w), int(y * h)), (int((x + bw) * w), int((y + bh) * h)), cv2.GC_PR_FGD, -1)
        tem = True
    if not tem:
        cv2.rectangle(m, (int(.12 * w), int(.12 * h)), (int(.88 * w), int(.88 * h)), cv2.GC_PR_FGD, -1)
    # letras são finas: o GrabCut sozinho perde. Dentro da caixa de um texto, o que é mais claro que o fundo dela fica com certeza
    Vs = sm.max(axis=2).astype(np.float32)
    letras = np.zeros((h, w), np.uint8)
    for e in els:
        if e.get("tipo") != "texto" or e.get("ignorar") or not e.get("caixa"):
            continue
        x, y, bw, bh = [float(v) for v in e["caixa"]]
        x0, y0, x1, y1 = max(0, int(x * w)), max(0, int(y * h)), min(w, int((x + bw) * w) + 1), min(h, int((y + bh) * h) + 1)
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        b = Vs[y0:y1, x0:x1]
        g = (b > np.median(b) + max(18, 0.8 * b.std())).astype(np.uint8)
        g = cv2.dilate(g, np.ones((2, 2), np.uint8))
        letras[y0:y1, x0:x1] |= g
    tracos, modos, raios = el.get("tracos") or [], el.get("modos") or [], el.get("raios") or []
    for i, t in enumerate(tracos):
        mo = modos[i] if i < len(modos) else "+"
        r = max(1, int(round(float(raios[i] if i < len(raios) else (el.get("raio") or .01)) * w)))
        v = cv2.GC_FGD if mo == "+" else cv2.GC_BGD
        P = np.array([[p[0] * w, p[1] * h] for p in t], np.int32)
        if len(P) == 1:
            cv2.circle(m, tuple(int(q) for q in P[0]), r, int(v), -1)
        else:
            cv2.polylines(m, [P], False, int(v), 2 * r)
            for p in (P[0], P[-1]):
                cv2.circle(m, tuple(int(q) for q in p), r, int(v), -1)
    duro = (m == cv2.GC_FGD) | (m == cv2.GC_BGD)
    try:
        if (m == cv2.GC_PR_FGD).any() or (m == cv2.GC_FGD).any():
            bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
            cv2.grabCut(sm, m, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        pass
    fgm = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    fgm[(letras > 0) & (m != cv2.GC_BGD)] = 1          # (fora do GrabCut, senão ele puxa o fundo escuro em volta junto)
    # pedacinhos soltos que nenhum traço verde tocou somem; buracos pequenos dentro dos objetos fecham
    n, lab, st, _ = cv2.connectedComponentsWithStats(fgm, 8)
    verde = ((m == cv2.GC_FGD) & duro) | (letras > 0)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < h * w * 0.0006 and not verde[lab == i].any():
            fgm[lab == i] = 0
    inv = 1 - fgm
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 4)
    for i in range(1, n):
        x_, y_, bw_, bh_, ar = st[i]
        if ar < h * w * 0.0015 and x_ > 0 and y_ > 0 and x_ + bw_ < w and y_ + bh_ < h and not ((m == cv2.GC_BGD) & (lab == i)).any():
            fgm[lab == i] = 1
    a = cv2.resize(fgm.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    s = max(0.6, 0.5 / f)
    a = cv2.GaussianBlur(a, (0, 0), s)
    a = np.clip((a - 0.5) * 2.2 + 0.5, 0, 1)        # borda firme mas macia (sem serrilhado do redimensionar)
    if len(_cache) > 12:
        _cache.clear()
    _cache[k] = a
    return a


def _cobrir(u, W, H):
    s = max(W / u.shape[1], H / u.shape[0])
    u = cv2.resize(u, (int(u.shape[1] * s + 1), int(u.shape[0] * s + 1)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y0, x0 = (u.shape[0] - H) // 2, (u.shape[1] - W) // 2
    return u[y0:y0 + H, x0:x0 + W]


def novo_fundo(img, el, pasta, a):
    H, W = img.shape[:2]
    modo = el.get("novo") or ("importado" if el.get("fundo_img") else "borrado")
    if modo == "importado" and el.get("fundo_img") and pasta:
        u = cv2.imread(os.path.join(pasta, "assets", os.path.basename(str(el["fundo_img"]))))
        if u is not None:
            return _cobrir(u, W, H).astype(np.float32)
        modo = "borrado"
    if modo == "cor":
        return np.full((H, W, 3), _hex(el.get("cor")), np.float32)
    if modo == "gradiente":
        c1, c2 = np.array(_hex(el.get("cor")), np.float32), np.array(_hex(el.get("cor2"), (60, 16, 58)), np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = np.clip(np.hypot((xx - W / 2) / W, (yy - H * .45) / H) * 1.6, 0, 1)[..., None]
        return c1 * (1 - t) + c2 * t
    # borrado / escuro: o próprio fundo, sem os objetos (puxado de fora para dentro) e desfocado
    f = min(1.0, 600 / max(H, W))
    sm = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    am = cv2.resize(a, (sm.shape[1], sm.shape[0]))
    buraco = (cv2.dilate((am > .2).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0).astype(np.uint8) * 255
    sm = cv2.inpaint(sm, buraco, 7, cv2.INPAINT_TELEA)
    sm = cv2.GaussianBlur(sm, (0, 0), 18 * f * max(H, W) / 600)
    b = cv2.resize(sm, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    return b * (0.45 if modo == "escuro" else 0.85)


def _paleta(obj, a, ref, forca):
    """Reinhard em Lab, só nos objetos (média e desvio ponderados pelo alfa)."""
    if ref is None or forca <= 0:
        return obj
    L = cv2.cvtColor(np.clip(obj, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    R = cv2.cvtColor(cv2.resize(ref, (256, int(256 * ref.shape[0] / ref.shape[1]) or 1)), cv2.COLOR_BGR2LAB).astype(np.float32).reshape(-1, 3)
    w = a.reshape(-1)[:, None]
    sw = max(1e-3, w.sum())
    Lf = L.reshape(-1, 3)
    mu = (Lf * w).sum(0) / sw
    sd = np.sqrt(((Lf - mu) ** 2 * w).sum(0) / sw) + 1e-3
    mr, sr = R.mean(0), R.std(0) + 1e-3
    escala = sr / sd
    escala[0] = 1 + (escala[0] - 1) * 0.5        # luz muda menos que a cor (o desenho continua legível)
    T = (Lf - mu) * escala + mr
    T[:, 0] = Lf[:, 0] * 0.6 + T[:, 0] * 0.4
    k = min(1.0, forca / 10.0)
    T = Lf * (1 - k) + T * k
    out = cv2.cvtColor(np.clip(T.reshape(L.shape), 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    return out


def compor(img, a, el, pasta):
    H, W = img.shape[:2]
    fundo = novo_fundo(img, el, pasta, a)
    obj = img.astype(np.float32)
    if el.get("paleta") and pasta:
        ref = cv2.imread(os.path.join(pasta, "assets", os.path.basename(str(el["paleta"]))))
        obj = _paleta(obj, a, ref, float(el.get("paleta_forca") or 7))
    intel = float(el.get("inteligente") or 0)
    A = a[..., None]
    if intel > 0:
        k = intel / 10.0
        sg = max(4, W / 60)
        luz = cv2.GaussianBlur(fundo, (0, 0), sg)                       # a cor do fundo que chega perto de cada ponto
        aro = np.clip(a - cv2.erode(a, np.ones((max(3, int(W / 260)) | 1,) * 2, np.uint8)), 0, 1)
        aro = cv2.GaussianBlur(aro, (0, 0), max(1.2, W / 900))[..., None]
        obj = 255 - (255 - obj) * (1 - luz / 255 * aro * 0.9 * k)       # luz de contorno (screen)
        # puxa o tom dos objetos para o do fundo, sem mexer na luz
        Lo = cv2.cvtColor(np.clip(obj, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
        Lb = cv2.cvtColor(np.clip(luz, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
        Lo[..., 1:] = Lo[..., 1:] * (1 - 0.18 * k) + Lb[..., 1:] * 0.18 * k
        obj = cv2.cvtColor(np.clip(Lo, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    out = fundo * (1 - A) + obj * A
    if el.get("brilho_volta", True):
        # o brilho (glow) que os objetos tinham em volta vem junto, por cima do fundo novo (screen: o escuro não conta)
        anel = np.clip(cv2.GaussianBlur(a, (0, 0), max(3, W / 70)) * 1.6 - a, 0, 1)[..., None]
        g = img.astype(np.float32) * anel
        out = 255 - (255 - out) * (1 - g / 255)
    return np.clip(out, 0, 255).astype(np.uint8)


def _png64(im, ext=".png", q=None):
    ok, b = cv2.imencode(ext, im, [cv2.IMWRITE_JPEG_QUALITY, q] if q else [])
    return ("data:image/png;base64," if ext == ".png" else "data:image/jpeg;base64,") + base64.b64encode(b.tobytes()).decode()


def previa(img, el, els, pasta):
    """Para o editor: camada por cima (removido escurecido, mantido verde, contorno) e o resultado pequeno."""
    a = mascara(img, el, els)
    H, W = img.shape[:2]
    f = min(1.0, 900 / max(H, W))
    sa = cv2.resize(a, (int(W * f), int(H * f)))
    ov = np.zeros(sa.shape + (4,), np.uint8)
    ov[..., 3] = (150 * (1 - sa) + 46 * sa).astype(np.uint8)          # removido bem apagado, mantido com véu verde
    ov[..., 1] = (230 * sa).astype(np.uint8); ov[..., 0] = (110 * sa).astype(np.uint8); ov[..., 2] = (60 * sa).astype(np.uint8)
    bd = cv2.morphologyEx((sa > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    ov[bd] = (120, 255, 120, 235)
    res = cv2.resize(compor(img, a, el, pasta), (sa.shape[1], sa.shape[0]), interpolation=cv2.INTER_AREA)
    return dict(camada=_png64(ov), resultado=_png64(res, ".jpg", 82), mantido=round(float(a.mean()), 4))


def aplicar(els, img, pasta):
    """Para o gerador: troca o fundo da imagem antes de tudo (os objetos mantidos ficam por cima do fundo novo)."""
    el = next((e for e in els if e.get("tipo") == "tirar_fundo" and not e.get("ignorar") and e.get("tracos") is not None), None)
    if el is None:
        return img, []
    a = mascara(img, el, els)
    out = compor(img, a, el, pasta)
    try:
        cv2.imwrite(os.path.join(pasta, "assets", "tirar_fundo_mascara.png"), (a * 255).astype(np.uint8))
    except Exception:
        pass
    # o que ficava no fundo que saiu (nuvem, estrela, planeta...) não pode continuar animando no site
    H, W = a.shape[:2]
    fora = []
    for e in els:
        if e.get("tipo") in ("percurso", "vento", "nuvem_gerada", "seta", "tirar_fundo", "sumir") or not e.get("caixa"):
            continue
        if e.get("cx") is not None:
            cx, cy = float(e["cx"]), float(e["cy"])
        else:
            x, y, bw, bh = [float(v) for v in e["caixa"]]
            cx, cy = x + bw / 2, y + bh / 2
        xi, yi = min(W - 1, max(0, int(cx * W))), min(H - 1, max(0, int(cy * H)))
        if a[yi, xi] < 0.25:
            fora.append(e.get("id"))
    return out, fora
