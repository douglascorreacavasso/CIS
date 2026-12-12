# -*- coding: utf-8 -*-
"""Ferramenta de TEXTO do CIS + banco de fontes aprendidas (12/11, Douglas).

  letras(img, caixa)            acha cada letra do texto (caixa de cada uma, a linha de base e a altura)
  cobertura(img, caixa, sel)    a seleção pega o texto inteiro? quais letras INTEIRAS? (letra esticada conta inteira)
                                e devolve a seleção "encaixada" nas letras inteiras
  estilo(img, caixa, texto)     mede o estilo (cor, altura, traço, inclinação, espaçamento, contorno) e acha a fonte
                                mais parecida desenhando o mesmo texto em cada fonte do computador e comparando
  aprender(...)                 guarda a fórmula da fonte + as letras de verdade (glifos) no banco de fontes
  reescrever(img, caixa, antigo, novo)
                                apaga só as letras que mudaram, mantém as outras como estão (pixels originais) e
                                escreve as novas no MESMO estilo: com a letra aprendida (glifo) se já existe no banco,
                                senão com a fonte mais parecida ajustada (tamanho, peso, inclinação, cor, espaçamento)

Banco: aprendizado/fontes_cis.json (fórmulas) + aprendizado/fontes_glifos/<id>/<código>.png (letras de verdade).
Tudo vai para o aprendizado do CIS (lista, fórmula, receita e regra) e para o cérebro em grafo.
"""
import difflib
import glob
import hashlib
import json
import os
import platform
import threading
import time

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.abspath(__file__))
BANCO = os.path.join(RAIZ, "aprendizado", "fontes_cis.json")
GLIFOS = os.path.join(RAIZ, "aprendizado", "fontes_glifos")
_TRAVA = threading.Lock()
_FONTES = None


# ------------------------------------------------------------------ fontes do computador
def fontes_do_sistema(maximo=80):
    """Arquivos de fonte (.ttf/.otf) do sistema: Windows, Mac e Linux. As comuns vêm primeiro."""
    global _FONTES
    if _FONTES is not None:
        return _FONTES
    pastas = []
    so = platform.system().lower()
    if so.startswith("win"):
        pastas += [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
                   os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts")]
    elif so == "darwin":
        pastas += ["/System/Library/Fonts", "/Library/Fonts", os.path.expanduser("~/Library/Fonts")]
    else:
        pastas += ["/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts")]
    pastas.append(os.path.join(RAIZ, "fontes"))
    arqs = []
    for p in pastas:
        if p and os.path.isdir(p):
            for ext in ("ttf", "otf", "TTF", "OTF"):
                arqs += glob.glob(os.path.join(p, "**", "*." + ext), recursive=True)
    preferidas = ("arial", "segoe", "verdana", "tahoma", "times", "georgia", "impact", "trebuc", "calibri", "cambria",
                  "consola", "comic", "montserrat", "roboto", "opensans", "inter", "poppins", "bebas", "oswald", "liberation",
                  "dejavu", "free", "noto", "carlito", "caladea", "lato", "raleway", "playfair", "orbitron")
    ruins = ("emoji", "symbol", "wingding", "webding", "marlett", "holomdl", "segmdl", "ipag", "kacst", "lohit")
    arqs = [a for a in sorted(set(arqs)) if not any(r in os.path.basename(a).lower() for r in ruins)]
    arqs.sort(key=lambda a: (min([i for i, k in enumerate(preferidas) if k in os.path.basename(a).lower()] or [99]), len(a)))
    _FONTES = arqs[:maximo]
    return _FONTES


def _pil_fonte(arq, px):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(arq, max(4, int(px)))
    except Exception:
        return None


# ------------------------------------------------------------------ letras
def _px(caixa, W, H):
    x, y, w, h = [float(v) for v in caixa]
    x0, y0 = max(0, int(round(x * W))), max(0, int(round(y * H)))
    x1, y1 = min(W, max(x0 + 1, int(round((x + w) * W)))), min(H, max(y0 + 1, int(round((y + h) * H))))
    return x0, y0, x1, y1


def tinta(crop):
    """Máscara da tinta (letras) num recorte: Otsu na luminância, escolhendo a polaridade pela borda (borda = fundo)."""
    g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    g = cv2.GaussianBlur(g, (3, 3), 0)
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    borda = np.concatenate([b[0], b[-1], b[:, 0], b[:, -1]])
    if borda.mean() > 127:                       # borda clara = fundo claro: a tinta é o escuro
        b = 255 - b
    return b > 0


def letras(img, caixa, esperado=None):
    """Caixas de cada letra (normalizadas na imagem), em ordem da esquerda para a direita, + linha de base e altura.
    esperado = quantas letras o texto tem: letras grudadas (serifa, contorno) são separadas na coluna de menos tinta."""
    H, W = img.shape[:2]
    x0, y0, x1, y1 = _px(caixa, W, H)
    crop = img[y0:y1, x0:x1]
    if crop.size == 0:
        return dict(letras=[], base=None, altura=0)
    m = tinta(crop).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    comps = [list(st[i, :4]) for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= max(3, m.size * 0.0004)]
    if not comps:
        return dict(letras=[], base=None, altura=0)
    # junta pedaços da mesma letra (pingo do i/j, acento, letra quebrada): sobreposição grande na horizontal
    comps.sort(key=lambda c: c[0])
    grupos = []
    for c in comps:
        if grupos:
            g = grupos[-1]
            ini, fim = max(g[0], c[0]), min(g[0] + g[2], c[0] + c[2])
            if fim - ini >= 0.6 * min(g[2], c[2]):
                gx0, gy0 = min(g[0], c[0]), min(g[1], c[1])
                gx1, gy1 = max(g[0] + g[2], c[0] + c[2]), max(g[1] + g[3], c[1] + c[3])
                grupos[-1] = [gx0, gy0, gx1 - gx0, gy1 - gy0]
                continue
        grupos.append(list(c))
    # letras grudadas: corta a mais larga (em relação à altura) na coluna com menos tinta, até bater o número esperado
    while esperado and len(grupos) < esperado:
        i = max(range(len(grupos)), key=lambda k: grupos[k][2] / max(1, grupos[k][3]))
        gx, gy, gw, gh = grupos[i]
        if gw < 6:
            break
        prof = m[gy:gy + gh, gx:gx + gw].sum(0).astype(float)
        a, b = int(gw * 0.25), int(gw * 0.75)
        corte = a + int(np.argmin(prof[a:b])) if b > a else gw // 2
        esq, dir_ = m[gy:gy + gh, gx:gx + corte], m[gy:gy + gh, gx + corte:gx + gw]
        def aperta(sub, ox):
            ys_, xs_ = np.nonzero(sub)
            return [ox + int(xs_.min()), gy + int(ys_.min()), int(xs_.max() - xs_.min() + 1), int(ys_.max() - ys_.min() + 1)] if len(ys_) else None
        e_, d_ = aperta(esq, gx), aperta(dir_, gx + corte)
        if not e_ or not d_:
            break
        grupos[i:i + 1] = [e_, d_]
    alturas = np.array([g[3] for g in grupos], float)
    base = float(np.median([g[1] + g[3] for g in grupos]))
    out = [dict(caixa=[(x0 + g[0]) / W, (y0 + g[1]) / H, g[2] / W, g[3] / H], px=[int(x0 + g[0]), int(y0 + g[1]), int(g[2]), int(g[3])]) for g in grupos]
    return dict(letras=out, base=(y0 + base) / H, base_px=y0 + base, altura=float(np.median(alturas)), recorte=[x0, y0, x1, y1])


def cobertura(img, caixa_texto, sel, esperado=None):
    """Quanto a seleção pega: texto inteiro, letras inteiras (mesmo esticadas) ou pedaço. Encaixa a seleção nas letras."""
    L = letras(img, caixa_texto, esperado)["letras"]
    sx, sy, sw, sh = [float(v) for v in sel]
    pegas, parciais = [], []
    for i, l in enumerate(L):
        x, y, w, h = l["caixa"]
        ix = max(0.0, min(x + w, sx + sw) - max(x, sx))
        iy = max(0.0, min(y + h, sy + sh) - max(y, sy))
        f = ix * iy / max(1e-12, w * h)
        fx = ix / max(1e-12, w)
        if f >= 0.9 or (fx >= 0.9 and iy > 0):                 # letra alta/esticada: pegou toda a largura = letra inteira
            pegas.append(i)
        elif f > 0.05:
            parciais.append(i)
    usar = sorted(set(pegas) | set(parciais))                  # pedaço de letra vira a letra inteira
    if usar:
        xs = [L[i]["caixa"][0] for i in usar]; ys = [L[i]["caixa"][1] for i in usar]
        xe = [L[i]["caixa"][0] + L[i]["caixa"][2] for i in usar]; ye = [L[i]["caixa"][1] + L[i]["caixa"][3] for i in usar]
        enc = [min(xs), min(ys), max(xe) - min(xs), max(ye) - min(ys)]
    else:
        enc = list(sel)
    tipo = "texto_inteiro" if L and len(usar) == len(L) else ("letras" if usar else "nada")
    return dict(tipo=tipo, letras=usar, inteiras=pegas, completadas=parciais, encaixe=enc, total=len(L), caixas=[l["caixa"] for l in L])


# ------------------------------------------------------------------ estilo e fonte
def _render(texto, arq, px, larg_traco=0, inclinacao=0.0, espaco=0.0):
    """Desenha o texto (branco no preto) e devolve a máscara recortada na tinta."""
    from PIL import Image, ImageDraw
    f = _pil_fonte(arq, px)
    if f is None:
        return None
    W = int(px * (len(texto) + 2) * 1.2 + abs(espaco) * len(texto) + 20); H = int(px * 2.2 + 20)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    if espaco:
        x = 10.0
        for ch in texto:
            d.text((x, 10), ch, font=f, fill=255, stroke_width=int(larg_traco), stroke_fill=255)
            x += f.getlength(ch) + espaco
    else:
        d.text((10, 10), texto, font=f, fill=255, stroke_width=int(larg_traco), stroke_fill=255)
    a = np.array(im)
    if inclinacao:
        M = np.float32([[1, -np.tan(np.radians(inclinacao)), np.tan(np.radians(inclinacao)) * H * 0.5], [0, 1, 0]])
        a = cv2.warpAffine(a, M, (W, H))
    ys, xs = np.nonzero(a > 100)
    if not len(ys):
        return None
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _parecido(alvo, cand):
    """IoU das máscaras depois de pôr o candidato no tamanho do alvo (forma das letras), 0..1."""
    if cand is None or alvo.sum() == 0:
        return 0.0
    c = cv2.resize(cand, (alvo.shape[1], alvo.shape[0]), interpolation=cv2.INTER_AREA) > 100
    a = alvo > 0
    # pequena tolerância de 1 px (anti-serrilhado)
    k = np.ones((3, 3), np.uint8)
    ad, cd = cv2.dilate(a.astype(np.uint8), k) > 0, cv2.dilate(c.astype(np.uint8), k) > 0
    inter = (a & cd).sum() + (c & ad).sum()
    return float(inter) / max(1.0, a.sum() + c.sum())


def medir(img, caixa):
    """Medidas do estilo do texto na imagem."""
    H, W = img.shape[:2]
    x0, y0, x1, y1 = _px(caixa, W, H)
    crop = img[y0:y1, x0:x1]
    m = tinta(crop)
    if m.sum() < 5:
        return None
    ys, xs = np.nonzero(m)
    cor_t = np.median(crop[m].reshape(-1, crop.shape[2] if crop.ndim == 3 else 1), 0)
    cor_f = np.median(crop[~m].reshape(-1, crop.shape[2] if crop.ndim == 3 else 1), 0) if (~m).any() else 255 - cor_t
    dt = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3)
    traco = float(2 * np.median(dt[dt > 0])) if (dt > 0).any() else 1.0
    # inclinação: ângulo que deixa as colunas de tinta mais "estreitas" (letras em pé)
    melhor, inc = 1e18, 0.0
    mm = m.astype(np.uint8) * 255
    hh, ww = mm.shape
    for a in range(-20, 21, 2):
        M = np.float32([[1, np.tan(np.radians(a)), -np.tan(np.radians(a)) * hh * 0.5], [0, 1, 0]])
        p = cv2.warpAffine(mm, M, (ww, hh)).sum(0)
        v = float((p > 0).sum())
        if v < melhor - 0.5:
            melhor, inc = v, float(a)
    # contorno: borda de cor diferente em volta da tinta
    anel = (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~m
    cor_anel = np.median(crop[anel].reshape(-1, crop.shape[2] if crop.ndim == 3 else 1), 0) if anel.any() else cor_f
    contorno = float(np.abs(cor_anel.astype(float) - cor_f.astype(float)).mean()) > 40 and float(np.abs(cor_anel.astype(float) - cor_t.astype(float)).mean()) > 40
    L = letras(img, caixa)
    esp = 0.0
    if len(L["letras"]) >= 2:
        gaps = [L["letras"][i + 1]["px"][0] - (L["letras"][i]["px"][0] + L["letras"][i]["px"][2]) for i in range(len(L["letras"]) - 1)]
        esp = float(np.median(gaps))
    return dict(cor=[int(v) for v in cor_t], fundo=[int(v) for v in cor_f], traco_px=round(traco, 2), altura_px=int(ys.max() - ys.min() + 1),
                altura_letra_px=round(L["altura"], 1), inclinacao=-inc, contorno=bool(contorno), cor_contorno=[int(v) for v in cor_anel],
                espaco_px=round(esp, 1), peso=round(traco / max(1.0, L["altura"] or 1), 3), n_letras=len(L["letras"]))


def estilo(img, caixa, texto, maximo_fontes=40):
    """Mede o estilo e acha a fonte mais parecida (desenha o mesmo texto em cada fonte e compara a forma)."""
    med = medir(img, caixa)
    if not med:
        return None
    H, W = img.shape[:2]
    x0, y0, x1, y1 = _px(caixa, W, H)
    m = tinta(img[y0:y1, x0:x1])
    ys, xs = np.nonzero(m)
    alvo = (m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).astype(np.uint8)
    texto = (texto or "").strip()
    resultado = []
    if texto:
        px = max(8, med["altura_px"])
        for arq in fontes_do_sistema()[:maximo_fontes]:
            c = _render(texto, arq, px, 0, med["inclinacao"])
            s = _parecido(alvo, c)
            # proporção largura/altura também conta (fonte larga x estreita)
            if c is not None:
                r1, r2 = alvo.shape[1] / max(1, alvo.shape[0]), c.shape[1] / max(1, c.shape[0])
                s *= min(r1, r2) / max(r1, r2)
            resultado.append((s, arq))
        resultado.sort(reverse=True)
    melhor = resultado[0] if resultado else (0.0, (fontes_do_sistema() or [None])[0])
    # peso: engrossa o traço da fonte até bater a espessura medida
    traco_extra = 0
    if texto and melhor[1]:
        px = max(8, med["altura_px"])
        base = _render(texto, melhor[1], px, 0, med["inclinacao"])
        best = _parecido(alvo, base)
        for t in (1, 2, 3):
            s = _parecido(alvo, _render(texto, melhor[1], px, t, med["inclinacao"]))
            if s > best + 0.01:
                best, traco_extra = s, t
    # tamanho da fonte (em px) que dá a MESMA altura de tinta do texto original
    px_fonte = float(med["altura_px"])
    if texto and melhor[1]:
        r_ = _render(texto, melhor[1], 100, 0, 0)
        if r_ is not None and r_.shape[0] > 0:
            px_fonte = 100.0 * med["altura_px"] / r_.shape[0]
    return dict(med, px_fonte=round(px_fonte, 1), fonte=melhor[1], fonte_nome=os.path.splitext(os.path.basename(melhor[1] or "?"))[0], semelhanca=round(float(melhor[0]), 3),
                traco_extra=traco_extra, outras=[dict(fonte=os.path.splitext(os.path.basename(a))[0], semelhanca=round(float(s), 3)) for s, a in resultado[1:5]])


# ------------------------------------------------------------------ banco de fontes
def banco():
    try:
        return json.load(open(BANCO, encoding="utf-8"))
    except Exception:
        return dict(fontes={}, historico=[])


def _salvar_banco(b):
    os.makedirs(os.path.dirname(BANCO), exist_ok=True)
    with open(BANCO + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(b, fh, ensure_ascii=False, indent=1)
    os.replace(BANCO + ".tmp", BANCO)


def assinatura(est):
    """Id do estilo: fonte + peso + inclinação + contorno + cor (arredondados), para juntar exemplos do mesmo estilo."""
    k = "%s|%d|%d|%d|%s" % (est.get("fonte_nome"), round(est.get("peso", 0) * 40), round(est.get("inclinacao", 0) / 4), est.get("contorno"),
                           "-".join(str(int(v) // 32) for v in est.get("cor", [])))
    return hashlib.md5(k.encode()).hexdigest()[:10]


def aprender(img, caixa, texto, est=None, origem=""):
    """Guarda a fórmula do estilo + as letras de verdade (quando o número de letras bate com o texto)."""
    est = est or estilo(img, caixa, texto)
    if not est:
        return None
    sid = assinatura(est)
    chars = [c for c in (texto or "") if not c.isspace()]
    L = letras(img, caixa, len(chars))["letras"]
    novos = 0
    H_, W_ = img.shape[:2]
    bx0, by0, bx1, by1 = _px(caixa, W_, H_)
    Tm = np.zeros((H_, W_), bool); Tm[by0:by1, bx0:bx1] = tinta(img[by0:by1, bx0:bx1])
    if est.get("contorno"):                                   # letra com contorno: o contorno faz parte da letra
        Tm = cv2.dilate(Tm.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if L and len(L) == len(chars):
        pasta = os.path.join(GLIFOS, sid)
        os.makedirs(pasta, exist_ok=True)
        for l, ch in zip(L, chars):
            x, y, w, h = l["px"]
            g = img[y:y + h, x:x + w]
            m = Tm[y:y + h, x:x + w]
            rgba = np.dstack([g[:, :, :3] if g.ndim == 3 else cv2.cvtColor(g, cv2.COLOR_GRAY2BGR), (m * 255).astype(np.uint8)])
            arq = os.path.join(pasta, "%05x.png" % ord(ch))
            if not os.path.isfile(arq):
                novos += 1
            cv2.imwrite(arq, rgba)
            # posição em relação à linha de base (para reescrever alinhado)
    with _TRAVA:
        b = banco()
        f = b["fontes"].get(sid) or dict(id=sid, criado=time.strftime("%Y-%m-%d %H:%M"), exemplos=0, letras="")
        f.update(formula=dict(fonte=est["fonte_nome"], arquivo=est["fonte"], peso=est["peso"], traco_extra=est["traco_extra"],
                              inclinacao=est["inclinacao"], contorno=est["contorno"], cor=est["cor"], cor_contorno=est["cor_contorno"],
                              espaco_rel=round(est["espaco_px"] / max(1.0, est["altura_letra_px"]), 3)),
                 semelhanca=est["semelhanca"], exemplos=f["exemplos"] + 1, atualizado=time.strftime("%Y-%m-%d %H:%M"))
        f["letras"] = "".join(sorted(set(f.get("letras", "")) | (set(chars) if L and len(L) == len(chars) else set())))
        if origem:
            f["origem"] = origem
        b["fontes"][sid] = f
        b["historico"] = (b.get("historico") or [])[-300:] + [dict(quando=time.strftime("%Y-%m-%d %H:%M"), estilo=sid, texto=(texto or "")[:40], letras_novas=novos)]
        _salvar_banco(b)
    try:
        import cerebro_cis as CER
        g = CER.grafo()
        with CER._TRAVA:
            g.experiencia(["texto:fonte:" + est["fonte_nome"], "texto:peso:%d" % round(est["peso"] * 20), "texto:incl:%d" % round(est["inclinacao"] / 5),
                           "texto:contorno:%s" % est["contorno"]], "estilo:" + sid, 1.0)
        CER.salvar()
    except Exception:
        pass
    return dict(id=sid, letras_novas=novos, estilo=est)


def _glifo(sid, ch):
    if not sid:
        return None
    p = os.path.join(GLIFOS, sid, "%05x.png" % ord(ch))
    return cv2.imread(p, cv2.IMREAD_UNCHANGED) if os.path.isfile(p) else None


# ------------------------------------------------------------------ reescrever
def _letra_desenhada(ch, est, alt_px):
    """Letra nova no estilo: glifo aprendido (letra de verdade) ou a fonte parecida com peso/inclinação/cor."""
    g = _glifo(est.get("id"), ch)
    if g is not None and g.shape[2] == 4:
        esc = alt_px / max(1, est.get("altura_letra_px") or g.shape[0])
        if abs(esc - 1) > 0.05:
            g = cv2.resize(g, (max(1, int(g.shape[1] * esc)), max(1, int(g.shape[0] * esc))), interpolation=cv2.INTER_CUBIC)
        return g[:, :, :3], g[:, :, 3].astype(np.float32) / 255.0, "glifo"
    px = max(6, int(round(est.get("px_fonte") or est.get("altura_px") or alt_px)))
    m = _render(ch, est.get("fonte"), px, est.get("traco_extra", 0), est.get("inclinacao", 0)) if est.get("fonte") else None
    if m is None:
        return None
    a = m.astype(np.float32) / 255.0
    cor = np.array(est.get("cor") or [255, 255, 255], np.float32)
    rgb = np.ones(m.shape + (3,), np.float32) * cor[None, None, :]
    if est.get("contorno"):
        k = max(1, int(round(px / 26)))
        anel = cv2.dilate((a > 0.3).astype(np.uint8), np.ones((2 * k + 1, 2 * k + 1), np.uint8)).astype(np.float32)
        anel = np.pad(anel, 0)
        cc = np.array(est.get("cor_contorno") or [0, 0, 0], np.float32)
        rgb = rgb * a[:, :, None] + cc[None, None, :] * (1 - a[:, :, None])
        a = np.maximum(a, anel)
    return np.clip(rgb, 0, 255).astype(np.uint8), a, "fonte"


def _acima_da_base(ch, est, h):
    """Quantos px da letra ficam acima da linha de base (pela métrica da fonte: g, j, p, q, y descem)."""
    f = _pil_fonte(est.get("fonte"), max(6, int(round(est.get("px_fonte") or h)))) if est.get("fonte") else None
    if f is None:
        return h * (0.78 if ch in "gjpqy,;" else 1.0)
    try:
        x0, y0, x1, y1 = f.getbbox(ch, anchor="ls")       # y relativo à linha de base (negativo = acima)
        return float(-y0) * (h / max(1.0, y1 - y0))
    except Exception:
        return h * (0.78 if ch in "gjpqy,;" else 1.0)


def reescrever(img, caixa, antigo, novo, est=None):
    """Troca o texto mantendo o estilo. Letras iguais ficam com os pixels de verdade; só as que mudaram são refeitas."""
    import sumir as SM
    H, W = img.shape[:2]
    antigo = antigo or ""; novo = novo or ""
    est = dict(est or estilo(img, caixa, antigo) or {})
    if not est:
        return img, dict(erro="não achei letras nesta caixa")
    est.setdefault("id", assinatura(est) if est.get("fonte_nome") else None)
    ch_a = [c for c in antigo if not c.isspace()]
    Linfo = letras(img, caixa, len(ch_a))
    L = Linfo["letras"]
    alt = Linfo["altura"] or est.get("altura_letra_px") or 12
    base = Linfo.get("base_px") or _px(caixa, W, H)[3]
    esp = est.get("espaco_px") or max(1.0, alt * 0.12)
    larg_espaco = alt * 0.35
    # posição de cada caractere antigo (letras de verdade); espaços entre palavras ficam pelas lacunas grandes
    pos_ant = []
    if L and len(L) == len(ch_a):
        k = 0
        for c in antigo:
            if c.isspace():
                pos_ant.append(None)
            else:
                pos_ant.append(L[k]); k += 1
    else:
        pos_ant = None                                         # não deu para casar letra a letra: refaz tudo
    out = img.copy()
    x0, y0, x1, y1 = _px(caixa, W, H)
    TINTA = np.zeros((H, W), bool)
    TINTA[y0:y1, x0:x1] = tinta(img[y0:y1, x0:x1])          # tinta medida na caixa INTEIRA (num recorte de 1 letra a
    if est.get("contorno"):
        TINTA = cv2.dilate(TINTA.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    tinta_em = lambda x, y, w, h: TINTA[y:y + h, x:x + w]   # polaridade pela borda erraria: a letra enche o recorte)
    sm = difflib.SequenceMatcher(a=antigo, b=novo, autojunk=False)
    # 1) apaga só a tinta das letras que mudaram (ou tudo, se não casou)
    apagar = np.zeros((H, W), bool)
    if pos_ant is None:
        apagar[y0:y1, x0:x1] = tinta(img[y0:y1, x0:x1])
    else:
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op in ("replace", "delete"):
                for i in range(i1, i2):
                    l = pos_ant[i]
                    if l:
                        x, y, w, h = l["px"]
                        apagar[y:y + h, x:x + w] |= tinta_em(x, y, w, h)
    # depois das letras apagadas, as que vêm à direita podem precisar andar: refaz tudo da primeira mudança em diante
    primeira = None
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            primeira = (i1, j1); break
    if primeira is None:
        return img, dict(mudou=0)
    if pos_ant is not None:
        for i in range(primeira[0], len(antigo)):
            l = pos_ant[i]
            if l:
                x, y, w, h = l["px"]
                apagar[y:y + h, x:x + w] |= tinta_em(x, y, w, h)
    apagar = cv2.dilate(apagar.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    if apagar.any():
        # "placa" do fundo: tira TODAS as letras da caixa de uma vez (assim o preenchimento não copia pedaço de letra
        # vizinha) e usa essa placa só onde as letras mudaram; as que ficam continuam com os pixels de verdade
        todas = np.zeros((H, W), bool)
        todas[:] = TINTA
        todas = (cv2.dilate(todas.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) | apagar
        placa = SM.preencher(img, todas, semente=3)
        out[apagar] = placa[apagar]
    # 2) escreve do ponto da primeira mudança em diante: letras iguais = pixels de verdade, novas = estilo aprendido
    if pos_ant is not None and primeira[0] > 0:
        prev = next((pos_ant[i] for i in range(primeira[0] - 1, -1, -1) if pos_ant[i]), None)
        x = (prev["px"][0] + prev["px"][2] + esp) if prev else x0
        if primeira[0] > 0 and antigo[primeira[0] - 1].isspace() and prev:
            x += larg_espaco
    else:
        x = (L[0]["px"][0] if L else x0)
    ant_map = {}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for d in range(i2 - i1):
                ant_map[j1 + d] = i1 + d
    usados = dict(glifo=0, fonte=0, original=0)
    ult_i, pend = None, 0.0                                   # última letra ORIGINAL posta (índice antigo) e espaços pendentes
    if pos_ant is not None and primeira[0] > 0:
        ult_i = next((k for k in range(primeira[0] - 1, -1, -1) if pos_ant[k]), None)
        x = (pos_ant[ult_i]["px"][0] + pos_ant[ult_i]["px"][2] + esp) if ult_i is not None else x
        pend = 0.0
    for j in range(primeira[1], len(novo)):
        c = novo[j]
        if c.isspace():
            pend += larg_espaco; continue
        i = ant_map.get(j)
        original = pos_ant is not None and i is not None and pos_ant[i]
        if original:
            lx, ly, lw, lh = pos_ant[i]["px"]
            # vizinha de antes também é original e era a anterior no texto antigo: mantém a distância de verdade
            k_ant = next((k for k in range(i - 1, -1, -1) if pos_ant[k]), None)
            if ult_i is not None and k_ant == ult_i:
                x = (x - esp) + (lx - (pos_ant[k_ant]["px"][0] + pos_ant[k_ant]["px"][2]))   # fim da anterior + vão original
            else:
                x += pend
            pad_ = 2 if est.get("contorno") else 0
            gx, gy, gw, gh = max(0, lx - pad_), max(0, ly - pad_), lw + 2 * pad_, lh + 2 * pad_
            rgb = img[gy:gy + gh, gx:gx + gw]
            a = cv2.GaussianBlur(tinta_em(gx, gy, gw, gh).astype(np.float32), (0, 0), 0.6)
            top = gy; usados["original"] += 1
            xi = int(round(x)) - pad_
            ult_i = i
        else:
            r = _letra_desenhada(c, est, alt)
            if r is None:
                x += alt * 0.5; pend = 0.0; continue
            rgb, a, como = r
            usados[como] += 1
            top = int(round(base - _acima_da_base(c, est, rgb.shape[0])))
            x += pend + max(0.0, alt * 0.1 - esp)             # letra nova: folga mínima (a fonte tem "respiro" em volta)
            xi = int(round(x))
            ult_i = None
        pend = 0.0
        h_, w_ = a.shape[:2]
        ya, yb = max(0, top), min(H, top + h_)
        xa, xb = max(0, xi), min(W, xi + w_)
        if yb > ya and xb > xa:
            aa = a[ya - top:yb - top, xa - xi:xb - xi][:, :, None]
            out[ya:yb, xa:xb] = np.clip(rgb[ya - top:yb - top, xa - xi:xb - xi].astype(np.float32) * aa + out[ya:yb, xa:xb].astype(np.float32) * (1 - aa), 0, 255).astype(np.uint8)
        x = (xi + (2 if (original and est.get("contorno")) else 0)) + (w_ - (4 if (original and est.get("contorno")) else 0)) + esp
    return out, dict(mudou=1, estilo=est.get("id"), fonte=est.get("fonte_nome"), letras=usados, caixa_final=[x0 / W, y0 / H, (max(x, x1) - x0) / W, (y1 - y0) / H])


def aplicar(els, img, pasta=None):
    """Gerador: aplica as edições de texto (tipo "texto_editado") na imagem, antes de tudo (como o pincel mágico)."""
    eds = [e for e in els if e.get("tipo") == "texto_editado" and not e.get("ignorar") and e.get("caixa") is not None]
    for e in eds:
        try:
            est = None
            if e.get("estilo_id"):
                f = banco()["fontes"].get(e["estilo_id"])
                if f:
                    fo = f["formula"]
                    est = estilo(img, e["caixa"], e.get("texto_original") or "") or {}
                    est.update(id=e["estilo_id"], fonte=fo.get("arquivo") or est.get("fonte"), fonte_nome=fo.get("fonte"),
                               traco_extra=fo.get("traco_extra", 0), contorno=fo.get("contorno"), cor_contorno=fo.get("cor_contorno"))
            img, _ = reescrever(img, e["caixa"], e.get("texto_original") or "", e.get("texto") or "", est)
        except Exception:
            import traceback; traceback.print_exc()
    return img
