# -*- coding: utf-8 -*-
"""
Esfera no esquema do "NERAEL — Editor de Esfera V3" do Douglas (editor_esfera_v3.html):
7 camadas CSS (núcleo escuro + rampa de cor, faixa colorida externa, faixa colorida interna, faixa interna de cor,
dissolução branca para dentro, dissolução branca para fora, vidro, letra) + mini esferas em órbita.
Os parâmetros têm os MESMOS nomes do V3 (dá para colar o JSON do V3 no programa).
Aqui os valores são medidos da própria imagem; o usuário pode ajustar no painel do item.
Tudo em código (CSS), nenhum recorte da imagem.
"""
import math, json
import numpy as np
import cv2

BASE = 222.0   # tamanho da esfera de referência do V3 (px): todos os px do V3 são relativos a isso

PADRAO = dict(
    labelText="", sphereSize=222, labelSize=86, labelWeight=500,
    colorMain="#34d96b", colorLight="#c0ffd0", colorDeep="#09160d", colorWhite="#ffffff", labelColor="#ffffff",
    borderWidth=3.9, borderOpacity=0.87,
    whiteInnerGlow=16.7, whiteOuterGlow=31.1, whiteInnerBlur=1.7, whiteOuterBlur=4,
    innerColorStrength=100, outerColorStrength=92.4, innerColorBlur=7.4, outerColorBlur=9.7,
    mainGlow=93.3, highlightOpacity=1, highlightBlur=3.8,
    labelGlow=34, darkCoreStop=28, colorRampStop=83,
    whiteFrontSpread=9, whiteBackSpread=11, colorInnerBand=52, colorInnerBandBlur=5.2,
    depth=1.0,            # extra: 1 = corpo escuro como no V3; 0 = corpo todo na cor principal (medido da imagem)
    efeito=1.0,           # extra: força das camadas de efeito (branco/faixas/vidro); 1 = V3 cheio, 0 = só o corpo medido
    raioBorda=1.0,        # extra: onde fica a borda da esfera dentro do círculo achado (fração do raio)
    usarPerfil=1,         # extra: 1 = corpo com as cores medidas anel por anel (tom exato); 0 = rampa do V3
)
# rótulos em português (para o painel do programa), na ordem do V3
CAMPOS = [
    ("labelText", "Texto central", "text", None, None, None), ("labelSize", "Tamanho da letra", "range", 10, 180, 1),
    ("labelWeight", "Peso da letra", "range", 100, 900, 100),
    ("colorMain", "Cor principal", "color", None, None, None), ("colorLight", "Cor clara", "color", None, None, None),
    ("colorDeep", "Cor profunda", "color", None, None, None), ("colorWhite", "Cor branca", "color", None, None, None),
    ("labelColor", "Cor da letra", "color", None, None, None),
    ("borderWidth", "Espessura da borda branca", "range", 0, 8, 0.1), ("borderOpacity", "Opacidade da borda", "range", 0, 1, 0.01),
    ("whiteInnerGlow", "Glow branco interno", "range", 0, 60, 0.1), ("whiteOuterGlow", "Glow branco externo", "range", 0, 80, 0.1),
    ("whiteInnerBlur", "Blur branco interno", "range", 0, 20, 0.1), ("whiteOuterBlur", "Blur branco externo", "range", 0, 20, 0.1),
    ("innerColorStrength", "Faixa colorida interna", "range", 0, 140, 0.1), ("outerColorStrength", "Faixa colorida externa", "range", 0, 140, 0.1),
    ("innerColorBlur", "Blur faixa interna", "range", 0, 20, 0.1), ("outerColorBlur", "Blur faixa externa", "range", 0, 24, 0.1),
    ("mainGlow", "Glow geral", "range", 0, 160, 0.1), ("highlightOpacity", "Opacidade do vidro", "range", 0, 1, 0.01),
    ("highlightBlur", "Blur do vidro", "range", 0, 10, 0.1), ("labelGlow", "Glow da letra", "range", 0, 80, 0.1),
    ("darkCoreStop", "Núcleo escuro (%)", "range", 0, 60, 0.1), ("colorRampStop", "Transição de cor (%)", "range", 30, 95, 0.1),
    ("whiteFrontSpread", "Dissolução branca para dentro", "range", 0, 30, 0.1), ("whiteBackSpread", "Dissolução branca para fora", "range", 0, 30, 0.1),
    ("colorInnerBand", "Faixa colorida entre branco e núcleo", "range", 0, 100, 0.1), ("colorInnerBandBlur", "Blur da faixa colorida interna", "range", 0, 20, 0.1),
    ("depth", "Profundidade escura do corpo (0 = cheio de cor, 1 = V3)", "range", 0, 1, 0.01),
    ("efeito", "Força das camadas de efeito (0 = só o tom medido, 1 = V3 cheio)", "range", 0, 1, 0.01),
    ("raioBorda", "Onde fica a borda (fração do círculo achado)", "range", 0.6, 1.1, 0.01),
    ("usarPerfil", "Corpo com as cores medidas anel por anel (1) ou rampa do V3 (0)", "range", 0, 1, 1),
]


# ---------------------------------------------------------------- cores (iguais às funções do V3)
def _rgb(hx):
    h = hx.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    n = int(h, 16)
    return (n >> 16) & 255, (n >> 8) & 255, n & 255


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in rgb)


def rgba(hx, a):
    r, g, b = _rgb(hx)
    return "rgba(%d, %d, %d, %s)" % (r, g, b, ("%.3f" % a).rstrip("0").rstrip("."))


def mix(a, b, t):
    ca, cb = _rgb(a), _rgb(b)
    return _hex([round(ca[i] * (1 - t) + cb[i] * t) for i in range(3)])


def lighten(c, t):
    return mix(c, "#ffffff", t)


# ---------------------------------------------------------------- medição da imagem -> parâmetros V3
def medir(img, cx, cy, r, letra="", particulas=None):
    """Devolve (params, satelites) medidos na esfera da imagem (coordenadas em px da imagem)."""
    H, W = img.shape[:2]
    R = 1.5 * r
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    rec = img[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / r
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
    S, V = hsv[:, :, 1].astype(np.float32), hsv[:, :, 2].astype(np.float32)
    p = dict(PADRAO)
    # cor principal: pixels saturados dentro da esfera (fora do núcleo branco)
    m = (d < 0.95) & (S > 90) & (V > 90)
    if m.sum() > 20:
        px = rec[m]
        vv = px.max(axis=1)
        sel = vv >= np.percentile(vv, 55)
        b, g, rr_ = np.median(px[sel], axis=0)
        main = _hex([rr_, g, b])
    else:
        b, g, rr_ = np.median(rec[d < 0.9], axis=0) if (d < 0.9).any() else (120, 120, 200)
        main = _hex([rr_, g, b])
    p["colorMain"] = main
    # cor clara: a mais clara ainda saturada do corpo (não um branco lavado)
    m2 = (d < 0.95) & (S > 60) & (V > 150)
    if m2.sum() > 20:
        px2 = rec[m2]
        v2 = px2.max(axis=1)
        b2, g2, r2 = np.median(px2[v2 >= np.percentile(v2, 85)], axis=0)
        p["colorLight"] = mix(_hex([r2, g2, b2]), "#ffffff", 0.25)
    else:
        p["colorLight"] = lighten(main, 0.5)
    p["colorDeep"] = mix(main, "#020309", 0.82)
    # perfil radial do brilho "de fundo" (sem traços): abertura morfológica
    base = cv2.morphologyEx(V.astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, int(r / 8)) | 1,) * 2)).astype(np.float32)
    prof = []
    for k in range(20):
        mk = (d >= k / 20) & (d < (k + 1) / 20)
        prof.append(float(np.median(base[mk])) if mk.sum() > 3 else (prof[-1] if prof else 0))
    prof = np.array(prof)
    vmax = max(1.0, prof[:19].max())
    cent = prof[:3].mean()
    # núcleo escuro: até onde o brilho fica abaixo de 45% do máximo
    i = int(np.argmax(prof >= 0.45 * vmax)) if (prof >= 0.45 * vmax).any() else 0
    p["darkCoreStop"] = float(max(0, min(60, (i / 20) * 100 - 4))) if cent < 0.6 * vmax else 6.0
    j = int(np.argmax(prof >= 0.85 * vmax)) if (prof >= 0.85 * vmax).any() else 16
    p["colorRampStop"] = float(max(30, min(95, (j / 20) * 100)))
    # profundidade: quanto o meio é mais escuro que a parte mais clara do corpo (0 = cheio de cor)
    meio = float(prof[2:12].mean())
    p["depth"] = round(float(max(0.0, min(1.0, 1.0 - meio / vmax))), 2)
    # onde está a borda de verdade: pico de brilho entre 0.7 e 1.05 do círculo achado
    melhor, rb = -1, 1.0
    for t in np.linspace(0.7, 1.05, 36):
        mk = (d >= t - 0.015) & (d < t + 0.015)
        if mk.sum() > 8:
            val = float(np.percentile(V[mk], 70))
            if val > melhor:
                melhor, rb = val, float(t)
    p["raioBorda"] = round(rb, 3)
    # cores do corpo anel por anel (só o "vidro", sem os traços luminosos), do centro até a borda
    stops = []
    for k in range(14):
        a0, a1 = rb * k / 14, rb * (k + 1) / 14
        mk = (d >= a0) & (d < a1)
        if mk.sum() < 4:
            continue
        # no miolo fica o "vidro" (a metade mais escura do anel: sem rede, ícone, letra); perto da borda a faixa clara É o vidro
        if k < 9:
            vk = V[mk]
            sel = (vk <= np.percentile(vk, 88)) & ((V - base)[mk] < 20)
            if sel.sum() <= 3:
                sel = vk <= np.percentile(vk, 88)
        else:
            sel = np.ones(int(mk.sum()), bool)
        pxk = rec[mk][sel] if sel.sum() > 3 else rec[mk]
        b_, g_, r_ = np.median(pxk, axis=0)
        stops.append([round((k + 0.5) / 14 * 100, 1), _hex([r_, g_, b_])])
    p["bodyStops"] = stops
    # cor do brilho de fora (anel logo depois da borda) e da faixa branca da borda
    mk = (d >= rb + 0.04) & (d <= rb + 0.16)
    if mk.sum() > 8:
        b_, g_, r_ = np.median(rec[mk], axis=0)
        p["glowColor"] = _hex([r_, g_, b_])
    mk = (d >= rb - 0.02) & (d <= rb + 0.02)
    if mk.sum() > 8:
        vv = V[mk]
        b_, g_, r_ = np.median(rec[mk][vv >= np.percentile(vv, 70)], axis=0)
        p["colorWhite"] = _hex([r_, g_, b_])
    # borda branca: brilho e largura do anel em volta da borda achada
    anel = (d >= rb - 0.06) & (d <= rb + 0.06)
    vb = float(np.percentile(V[anel], 85)) if anel.any() else 200
    sb = float(np.median(S[anel][V[anel] >= np.percentile(V[anel], 70)])) if anel.any() else 100
    rim = float(max(0.0, min(1.0, (vb - 120) / 135)))          # 0 = sem borda clara (planeta), 1 = borda branca forte
    p["borderOpacity"] = round(0.15 + 0.85 * rim, 2)
    larg = ((d >= rb - 0.12) & (d <= rb + 0.12) & (V >= 0.85 * vb)).sum() / max(1.0, 2 * math.pi * r * rb)  # px médios de largura
    p["borderWidth"] = round(float(max(1.0, min(12.0, larg * BASE / (2 * r * rb) * 0.7))) * (0.4 + 0.6 * rim), 2)
    for k, fator in (("whiteInnerGlow", 0.45), ("whiteOuterGlow", 1.0), ("whiteFrontSpread", 0.5), ("whiteBackSpread", 1.0)):
        p[k] = round(PADRAO[k] * fator * rim * rim, 1)
    p["innerColorStrength"] = 60.0
    p["colorInnerBand"] = 30.0
    # força das camadas de efeito: pouca, para não lavar o tom medido (o usuário pode subir no painel)
    p["efeito"] = 0.25
    p["usarPerfil"] = 1
    # halo de fora (logo depois da borda achada) -> glow geral
    halo = (d > rb + 0.05) & (d < rb + 0.25)
    longe = (d > 1.38) & (d < 1.5)
    glow = float(np.median(V[halo]) - np.median(V[longe])) if halo.any() and longe.any() else 20
    p["mainGlow"] = float(max(0, min(160, 10 + glow * 1.1)))
    p["glowForca"] = round(float(max(0.0, min(1.0, glow / 160))), 2)
    p["whiteOuterGlow"] = round(float(max(0, min(80, (8 + glow * 0.5) * rim))), 1)
    p["outerColorStrength"] = round(float(max(0, min(140, 30 + glow * 1.2))), 1)
    # vidro: brilho claro no alto
    alto = (d < 0.85) & (yy < cy - 0.25 * r)
    gl = float(np.clip((np.percentile(V[alto], 75) - np.median(V[d < 0.85])) / 120, 0, 1)) if alto.any() else 0.0
    p["highlightOpacity"] = round(0.9 * gl, 2)
    p["labelText"] = letra or ""
    p["labelSize"] = 86 if letra else 0
    # mini esferas: partículas perto da esfera viram satélites em órbita (coordenadas no sistema do V3: px de 222)
    sats = []
    esc = BASE / (2 * r)
    for k, pt in enumerate(particulas or []):
        dx, dy = pt["cx"] - cx, pt["cy"] - cy
        dist = math.hypot(dx, dy)
        if dist > 1.9 * r or dist < 0.6 * r:
            continue
        ang = math.degrees(math.atan2(dy, dx))
        corp = pt.get("cor") or _rgb(main)
        sats.append(dict(id="sat%d" % (k + 1), anchor="right", orbitWidth=round(2 * dist * esc), orbitHeight=round(2 * dist * esc),
                         orbitRotate=0, duration=round(7 + (k % 5) * 1.7, 1), direction="normal" if k % 2 == 0 else "reverse",
                         phase=round(ang), size=round(max(3, 2 * pt["r"] * esc)), color=_hex(corp), light=lighten(_hex(corp), 0.62),
                         border="#ffffff", glow=18, opacity=0.9, zIndex=25 if dy < 0 else 35, offsetX=0, offsetY=0))
    return p, sats[:8]


# ---------------------------------------------------------------- HTML/CSS (mesma receita do V3, em cqw)
def html(p, sats, r_cqw, detalhe_svg="", unidade="cqw", orbitas_svg=""):
    """p: parâmetros V3; r_cqw: raio em cqw. Devolve HTML da esfera com as 7 camadas + satélites."""
    extras = {k: v for k, v in (p or {}).items() if k in ("bodyStops", "glowColor", "glowForca")}
    p = dict(PADRAO, **{k: v for k, v in (p or {}).items() if k in PADRAO})
    rb = float(max(0.5, min(1.2, p.get("raioBorda", 1.0))))
    size = 2 * r_cqw * rb                # a esfera de verdade fica na borda medida; o resto do círculo é brilho
    u = size / BASE                      # 1 px do V3 = u cqw
    px = lambda v: "%.3f%s" % (float(v) * u, unidade)
    s = p
    ef = float(max(0.0, min(1.0, s.get("efeito", 1.0))))   # força das camadas de efeito
    A = lambda a: a * ef                                      # alfa das camadas de efeito
    cm, cl, cw = s["colorMain"], s["colorLight"], s["colorWhite"]
    cg = extras.get("glowColor") or cm
    dcs, crs = float(s["darkCoreStop"]), float(s["colorRampStop"])
    dp = float(max(0.0, min(1.0, s.get("depth", 1.0))))     # 1 = receita exata do V3
    stops = extras.get("bodyStops")
    if stops and int(s.get("usarPerfil", 1)):
        # tom exato: as cores medidas anel por anel (o raio do gradiente é a própria esfera)
        fundo = "radial-gradient(circle closest-side at 50%% 50%%, %s, %s 100%%)" % (
            ", ".join("%s %.1f%%" % (c, pct) for pct, c in stops), stops[-1][1])
    else:
        fundo = ("radial-gradient(circle at 50%% 53%%, %s 0 %.1f%%, %s %.1f%%, %s %.1f%%, %s %.1f%%, %s %.1f%%, %s 94%%, %s 100%%)" % (
            mix(cm, "#000103", dp), dcs, mix(cm, "#020309", .10 * dp), min(100, dcs + 12), mix(cm, "#020309", .34 * dp), min(100, dcs + 25),
            mix(cm, "#020309", .65 * dp), min(100, crs - 12), mix(cm, "#03050a", .88 * dp), crs, cl, cw))
    mg = float(s["mainGlow"])
    sombra = ("0 0 %s %s, 0 0 %s %s, 0 0 %s %s, 0 0 %s %s, 0 0 %s %s, inset 0 0 %s %s, inset 0 0 %s %s" % (
        px(12), rgba(cw, A(.96)), px(28), rgba(cw, A(.28)), px(max(18, mg * .36)), rgba(cg, .52), px(max(28, mg * .72)), rgba(cg, .62),
        px(max(44, mg * 1.08)), rgba(cg, .36), px(18), rgba(cw, A(.08)), px(38), rgba(cg, A(.24))))
    ocs, ics = float(s["outerColorStrength"]), float(s["innerColorStrength"])
    cib = float(s["colorInnerBand"])
    camadas = []
    camadas.append('<span class="v3l" style="inset:%s;filter:blur(%s);box-shadow:0 0 %s %s, 0 0 %s %s, 0 0 %s %s;z-index:1"></span>' % (
        px(-3), px(s["outerColorBlur"]), px(max(2, ocs * .08)), rgba(cl, A(.55)), px(max(4, ocs * .18)), rgba(cg, A(.78)), px(max(8, ocs * .32)), rgba(cg, A(.34))))
    camadas.append('<span class="v3l" style="inset:%s;filter:blur(%s);background:radial-gradient(circle at 50%% 54%%, transparent 0 56%%, %s 67%%, %s 76%%, %s 84%%, transparent 96%%);z-index:2"></span>' % (
        px(8), px(s["colorInnerBandBlur"]), rgba(cm, A(cib / 380)), rgba(cm, A(cib / 220)), rgba(cl, A(cib / 250))))
    camadas.append('<span class="v3l" style="inset:%s;filter:blur(%s);box-shadow:inset 0 0 %s %s, inset 0 0 %s %s, inset 0 0 %s %s;z-index:3"></span>' % (
        px(11), px(s["innerColorBlur"]), px(max(1, ics * .18)), rgba(cm, A(.28)), px(max(2, ics * .42)), rgba(cm, A(.22)), px(max(4, ics * .65)), rgba(cl, A(.12))))
    bw, bo = float(s["borderWidth"]), float(s["borderOpacity"])
    wfs, wbs = float(s["whiteFrontSpread"]), float(s["whiteBackSpread"])
    camadas.append('<span class="v3l" style="inset:%s;filter:blur(%s);box-shadow:inset 0 0 0 %s %s, inset 0 0 %s %s, inset 0 0 %s %s, inset 0 0 %s %s;z-index:4"></span>' % (
        px(1), px(s["whiteInnerBlur"]), px(max(.5, bw * .75)), rgba(cw, min(1, bo)), px(max(0, s["whiteInnerGlow"])), rgba(cw, A(.72)),
        px(max(0, wfs)), rgba(cw, A(.45)), px(max(0, wfs * 2.2)), rgba(cw, A(.18))))
    wog = float(s["whiteOuterGlow"])
    camadas.append('<span class="v3l" style="inset:%s;filter:blur(%s);box-shadow:0 0 %s %s, 0 0 %s %s, 0 0 %s %s, 0 0 %s %s;z-index:5"></span>' % (
        px(-2), px(s["whiteOuterBlur"]), px(max(0, wog * .20)), rgba(cw, A(.96)), px(max(0, wog * .42)), rgba(cw, A(.58)),
        px(max(0, wbs)), rgba(cw, A(.34)), px(max(0, wbs * 2.4)), rgba(cw, A(.14))))
    if detalhe_svg:
        camadas.append('<span class="v3l v3-detalhe" style="inset:0;z-index:6">%s</span>' % detalhe_svg)
    ho = float(s["highlightOpacity"])
    camadas.append('<span class="v3l" style="top:7%%;left:14%%;width:70%%;height:27%%;background:linear-gradient(180deg, %s 0%%, %s 38%%, transparent 100%%);filter:blur(%s);z-index:7"></span>' % (
        rgba("#ffffff", ho), rgba("#ffffff", ho * .42), px(s["highlightBlur"])))
    if s.get("labelText"):
        lg = float(s["labelGlow"])
        camadas.append('<span class="v3-rotulo" style="font-size:%s;font-weight:%s;color:%s;text-shadow:0 0 %s %s, 0 0 %s %s, 0 0 %s %s">%s</span>' % (
            px(s["labelSize"]), int(s["labelWeight"]), s["labelColor"], px(10), rgba(cw, .96), px(max(8, lg * .42)), rgba(cl, .84), px(max(10, lg)), rgba(cm, .82),
            str(s["labelText"]).replace("<", "&lt;")))
    esfera = '<div class="v3-esfera" style="width:%s;height:%s;border:%s solid %s;background:%s;box-shadow:%s">%s</div>' % (
        px(BASE), px(BASE), px(bw), rgba(cw, bo), fundo, sombra, "".join(camadas))
    # o halo colorido de fora da borda (medido) — camada própria, por baixo da esfera
    gf = float(extras.get("glowForca", 0.5))
    halo = '<div class="v3-halo" style="width:%s;height:%s;background:radial-gradient(circle closest-side, %s 0 %.0f%%, %s %.0f%%, %s %.0f%%, %s 100%%)"></div>' % (
        "%.3f%s" % (2 * r_cqw * 1.5, unidade), "%.3f%s" % (2 * r_cqw * 1.5, unidade), rgba(cg, 0), rb / 1.5 * 100 * 0.9,
        rgba(cg, min(0.75, 0.2 + gf * 0.7)), (rb + 0.05) / 1.5 * 100, rgba(cg, min(0.35, 0.05 + gf * 0.4)), (rb + 0.16) / 1.5 * 100, rgba(cg, 0))
    orbitas = []
    for sat in sorted(sats or [], key=lambda q: q.get("zIndex", 0)):
        sz = float(sat["size"]); col, lig, bor = sat["color"], sat["light"], sat["border"]; gl = float(sat["glow"])
        half = sz / 2; anc = sat.get("anchor", "right"); ox, oy = float(sat.get("offsetX", 0)), float(sat.get("offsetY", 0))
        if anc == "top":
            pos = "left:50%%;top:%s;transform:translateX(-50%%) translateX(%s) rotate(%sdeg)" % (px(-half + oy), px(ox), sat["phase"])
        elif anc == "bottom":
            pos = "left:50%%;bottom:%s;transform:translateX(-50%%) translateX(%s) rotate(%sdeg)" % (px(-half - oy), px(ox), sat["phase"])
        elif anc == "left":
            pos = "left:%s;top:50%%;transform:translateY(-50%%) translateY(%s) rotate(%sdeg)" % (px(-half + ox), px(oy), sat["phase"])
        else:
            pos = "right:%s;top:50%%;transform:translateY(-50%%) translateY(%s) rotate(%sdeg)" % (px(-half - ox), px(oy), sat["phase"])
        core = ('<div class="v3-sat" style="width:%s;height:%s;border:%s solid %s;background:radial-gradient(circle at 32%% 28%%, %s 0 8%%, %s 24%%, %s 48%%, %s 74%%, %s 100%%);'
                'box-shadow:0 0 %s %s, 0 0 %s %s, 0 0 %s %s, inset 0 0 %s %s"></div>') % (
            px(sz), px(sz), px(1), rgba(bor, .95), rgba("#ffffff", 1), rgba(lig, .98), rgba(lighten(col, .15), .95), rgba(mix(col, "#020309", .42), .96),
            rgba(mix("#020309", col, .18), 1), px(max(1.5, gl * .12)), rgba("#ffffff", .95), px(max(3, gl * .26)), rgba("#ffffff", .45),
            px(max(5, gl * .56)), rgba(col, .65), px(max(1, gl * .1)), rgba("#ffffff", .10))
        orbitas.append('<div class="v3-orbita" style="width:%s;height:%s;animation-duration:%ss;animation-direction:%s;opacity:%s;z-index:%s;--rot:%sdeg"><div class="v3-sat-h" style="%s">%s</div></div>' % (
            px(sat["orbitWidth"]), px(sat["orbitHeight"]), sat["duration"], "reverse" if sat.get("direction") == "reverse" else "normal",
            sat.get("opacity", 1), sat.get("zIndex", 10), sat.get("orbitRotate", 0), pos, core))
    if orbitas_svg:
        orbitas = []          # órbitas medidas (SVG) substituem as órbitas CSS do V3
    return '<div class="v3-palco">%s%s%s%s</div>' % (halo, "".join(orbitas), esfera, orbitas_svg)


_SEQ = [0]


def _uid():
    _SEQ[0] += 1
    return "k%d" % _SEQ[0]


def svg_camadas(cam, rede_master, cor_main, cor_light, rb, letra_texto=None):
    """SVG do interior: rede (replicada, recolorida), símbolo e letra, em camadas, viewBox 0..1000 (raio achado = 500)."""
    u = _uid()
    partes = []
    cl = cor_light
    # rede e símbolo são luz: mais claros que o corpo (senão somem em cima dele)
    cr = lighten("#%02x%02x%02x" % tuple(cam.get("cor_rede") or _rgb(cl)), 0.45)
    cs = lighten("#%02x%02x%02x" % tuple(cam.get("cor_simb") or [255, 255, 255]), 0.55)
    rede = rede_master or cam.get("rede") or []
    if rede:
        partes.append('<g class="rede" fill="%s" stroke="%s" stroke-width="3.5" stroke-linejoin="round" fill-rule="evenodd" filter="url(#fr%s)" opacity=".8"><path d="%s"/></g>' % (cr, cr, u, "".join(rede)))
    if cam.get("simbolo"):
        partes.append('<g class="simbolo" fill="%s" stroke="%s" stroke-width="16" stroke-linejoin="round" fill-rule="evenodd" filter="url(#fs%s)"><path d="%s"/></g>' % (cs, cs, u, "".join(cam["simbolo"])))
    if letra_texto and cam.get("caixa_letra"):
        x, y, w, h = cam["caixa_letra"]
        partes.append('<text class="letra" x="%.0f" y="%.0f" text-anchor="middle" font-size="%.0f" font-weight="700" fill="#ffffff" filter="url(#fl%s)">%s</text>' % (
            (x + w / 2) * 1000, (y + h) * 1000, h * 1000 * 1.1, u, letra_texto.replace("<", "&lt;")))
    elif cam.get("letra"):
        partes.append('<g class="letra" fill="#ffffff" fill-rule="evenodd" filter="url(#fl%s)"><path d="%s"/></g>' % (u, "".join(cam["letra"])))
    if not partes:
        return ""
    rr = rb * 500 * 0.985
    return ('<svg viewBox="0 0 1000 1000" preserveAspectRatio="none" style="width:100%%;height:100%%;display:block;overflow:visible">'
            '<defs><filter id="fr%s" x="-10%%" y="-10%%" width="120%%" height="120%%"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<filter id="fs%s" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="6" result="b"/><feFlood flood-color="%s" flood-opacity=".9"/><feComposite in2="b" operator="in"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<filter id="fl%s" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="7" result="b"/><feFlood flood-color="%s" flood-opacity=".95"/><feComposite in2="b" operator="in"/><feMerge><feMergeNode/><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<clipPath id="cc%s"><circle cx="500" cy="500" r="%.0f"/></clipPath></defs><g clip-path="url(#cc%s)">%s</g></svg>') % (
        u, u, cs, u, cl, u, rr, u, "".join(partes))


def svg_orbitas(orbitas, cor_light, dur_base=9.0):
    """Órbitas das esferas menores: elipse fina + satélite que percorre a elipse (SVG animateMotion). viewBox 0..3000 = caixa 3r."""
    if not orbitas:
        return ""
    E = 1000.0           # 1 raio = 1000 unidades; centro em 1500,1500
    u = _uid()
    gs = []
    for i, o in enumerate(orbitas):
        a, b, ang, fase = o["a"] * E, o["b"] * E, o["ang"], o["fase"]
        s = o["sat"]
        rs = max(14.0, s["r"] / max(1e-6, o["_r"]) * E) if o.get("_r") else 28.0
        col = "#%02x%02x%02x" % tuple(s.get("cor") or _rgb(cor_light))
        path = "M%.1f 0 A%.1f %.1f 0 1 1 %.1f 0 A%.1f %.1f 0 1 1 %.1f 0" % (a, a, b, -a, a, b, a)
        dur = dur_base + (i % 4) * 1.6
        sentido = 'keyPoints="1;0" keyTimes="0;1"' if i % 2 else 'keyPoints="0;1" keyTimes="0;1"'
        inicio = -(fase % 360) / 360.0 * dur
        gs.append(('<g transform="translate(1500 1500) rotate(%.1f)"><path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-opacity=".55" filter="url(#fo%s)"/>'
                   '<g><circle r="%.1f" fill="url(#gsat%s%d)" filter="url(#fsat%s)"/><circle r="%.1f" cx="%.1f" cy="%.1f" fill="#fff" opacity=".85"/>'
                   '<animateMotion dur="%.1fs" repeatCount="indefinite" begin="%.2fs" calcMode="linear" %s><mpath href="#orb%s%d"/></animateMotion></g>'
                   '<path id="orb%s%d" d="%s" fill="none" stroke="none"/></g>') % (
            ang, path, col, u, rs, u, i, u, rs * 0.28, -rs * 0.3, -rs * 0.3, dur, inicio, sentido, u, i, u, i, path))
    grads = "".join('<radialGradient id="gsat%s%d" cx="35%%" cy="30%%" r="70%%"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="%s"/><stop offset="1" stop-color="%s"/></radialGradient>' % (
        u, i, lighten("#%02x%02x%02x" % tuple(o["sat"].get("cor") or _rgb(cor_light)), .1), mix("#%02x%02x%02x" % tuple(o["sat"].get("cor") or _rgb(cor_light)), "#000", .2)) for i, o in enumerate(orbitas))
    return ('<svg class="v3-orbitas" viewBox="0 0 3000 3000" preserveAspectRatio="none"><defs>%s'
            '<filter id="fo%s" x="-10%%" y="-10%%" width="120%%" height="120%%"><feGaussianBlur stdDeviation="2.5"/></filter>'
            '<filter id="fsat%s" x="-60%%" y="-60%%" width="220%%" height="220%%"><feGaussianBlur stdDeviation="9" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>%s</svg>') % (grads, u, u, "".join(gs))


def html_v4(cfg, r_cqw, simbolo_img=None, letra_img=None, letra_txt=None, caixa_letra=None, unidade="cqw"):
    """Esfera V4 (fórmula do Douglas): corpo medido + canvas 3D (malha/nós/apagamento) + símbolo e letra copiados com aura
    + canvas das órbitas. cfg: dict com cor, corClara, raioBorda, bodyStops, glowColor, orbitas, semente."""
    rb = float(cfg.get("raioBorda", 0.85))
    cor = cfg.get("cor") or [120, 160, 255]
    corC = cfg.get("corClara") or [int(c + (255 - c) * 0.5) for c in cor]
    cg = cfg.get("glowColor") or cor
    stops = cfg.get("bodyStops") or []
    if stops:
        fundo = "radial-gradient(circle closest-side, %s, %s 100%%)" % (", ".join("%s %.1f%%" % (c, pct) for pct, c in stops), stops[-1][1])
    else:
        fundo = "radial-gradient(circle closest-side, %s, %s)" % (_hex(cor), _hex([int(c * 0.3) for c in cor]))
    corpo_pct = rb * 100 / 1.5          # a esfera fica dentro do círculo achado (caixa = 1.5 r de cada lado)
    # camada de TRÁS das órbitas (antes do corpo): a bolinha que passa atrás fica POR BAIXO da esfera e some pela borda
    partes = ['<canvas class="e4-orbitas e4-orbitas-tras"></canvas>', '<div class="e4-corpo" style="width:%.3f%%;height:%.3f%%;background:%s"></div>' % (corpo_pct, corpo_pct, fundo)]
    # (11/11, rebarba) a malha soma luz (plus-lighter), mas só dentro do grupo da esfera: fora do corpo o "fundo" do grupo
    # é transparente e os pixels escuros da malha viravam um ANEL PRETO por cima da imagem. Recorte exato no corpo.
    partes.append('<canvas class="e4-malha" style="clip-path:circle(%.3f%% at 50%% 50%%)"></canvas>' % (rb * 100 / 3 - 0.05))
    if simbolo_img and simbolo_img.get("src"):
        x, y, w, h = simbolo_img["caixa"]       # fração do círculo achado (0..1 em 2r), convertido para a caixa 3r
        partes.append('<img class="e4-simbolo" src="%s" alt="" draggable="false" style="left:%.3f%%;top:%.3f%%;width:%.3f%%;height:%.3f%%;--c:%s">' % (
            simbolo_img["src"], (x * 2 + 0.5) / 3 * 100, (y * 2 + 0.5) / 3 * 100, w * 2 / 3 * 100, h * 2 / 3 * 100, rgba(_hex(cor), 0.9)))
    if letra_img:
        x, y, w, h = letra_img["caixa"]
        partes.append('<img class="e4-letra-img" src="%s" alt="%s" draggable="false" style="left:%.3f%%;top:%.3f%%;width:%.3f%%;height:%.3f%%;--c:%s">' % (
            letra_img["src"], (letra_txt or "").replace('"', "'"), (x * 2 + 0.5) / 3 * 100, (y * 2 + 0.5) / 3 * 100, w * 2 / 3 * 100, h * 2 / 3 * 100, rgba(_hex(cor), 0.9)))
    elif letra_txt and caixa_letra:
        x, y, w, h = caixa_letra
        partes.append('<div class="e4-letra" style="left:%.3f%%;top:%.3f%%;width:%.3f%%;height:%.3f%%;font-size:%.3f%s;--c:%s">%s</div>' % (
            (x * 2 + 0.5) / 3 * 100, (y * 2 + 0.5) / 3 * 100, w * 2 / 3 * 100, h * 2 / 3 * 100, h * 2 * r_cqw * 1.05, unidade, rgba(_hex(cor), 0.9), letra_txt.replace("<", "&lt;")))
    partes.append('<canvas class="e4-orbitas"></canvas>')
    # DESENHO e LETRA por cima de tudo (camada superficial: não sofrem o apagado nem a malha por cima)
    for item, cls in ((simbolo_img, "simbolo"), (letra_img, "letra")):
        t = (item or {}).get("traco")
        if t:
            x, y, w, h = t["caixa"]
            partes.append('<img class="e4-traco e4-traco-%s" src="%s" alt="" draggable="false" style="left:%.3f%%;top:%.3f%%;width:%.3f%%;height:%.3f%%">' % (
                cls, t["src"], (x * 2 + 0.5) / 3 * 100, (y * 2 + 0.5) / 3 * 100, w * 2 / 3 * 100, h * 2 / 3 * 100))
    dados = dict(cor=cor, corClara=corC, raioBorda=rb, orbitas=cfg.get("orbitas") or [], semente=cfg.get("semente", 1),
                 densNos=cfg.get("densNos", 0.08 if cfg.get("pontos") else 0.2), velocidade=cfg.get("velocidade", 1), escalaOrbita=9,
                 mapaCores=cfg.get("mapaCores"))
    for k in ("pontos", "borda", "aro", "poeira", "mapaForca", "nevoa", "fios", "sentido", "parada", "pulso"):     # medidas finas da imagem (mimetismo) + direção marcada
        if cfg.get(k):
            dados[k] = cfg[k]
    return '<div class="e4" data-e4=\'%s\'>%s</div>' % (json.dumps(dados).replace("'", "&#39;"), "".join(partes))


CSS_V4 = """
.palco .el.esfera.v4[data-mov] .mov{border-radius:0;overflow:visible;animation:none!important;transform:none!important;transform-style:flat}
/* mistura aditiva não funciona dentro de contexto 3D (preserve-3d): a esfera V4 fica plana (o 3D é desenhado no canvas) */
.palco .el.esfera.v4{transform-style:flat}
.e4{position:absolute;inset:0;display:grid;place-items:center}
.e4-corpo{position:absolute;left:50%%;top:50%%;transform:translate(-50%%,-50%%);border-radius:50%%}
.e4-malha{position:absolute;inset:0;width:100%%;height:100%%;pointer-events:none;mix-blend-mode:plus-lighter}
/* símbolo e letra = só a luz extraída (fundo preto = nada); soma por cima do corpo, como luz de verdade */
.e4-simbolo,.e4-letra-img{position:absolute;pointer-events:none;mix-blend-mode:plus-lighter;image-rendering:auto}
@supports not (mix-blend-mode:plus-lighter){.e4-simbolo,.e4-letra-img{mix-blend-mode:screen}}
.e4-letra{position:absolute;display:grid;place-items:center;color:#fff;font-weight:700;line-height:1;pointer-events:none;
  text-shadow:0 0 .2cqw #fff,0 0 .5cqw var(--c),0 0 1.2cqw var(--c)}
.e4-orbitas{position:absolute;left:-100%%;top:-100%%;width:300%%;height:300%%;pointer-events:none}
.e4-traco{position:absolute;pointer-events:none;mix-blend-mode:normal;image-rendering:auto}
.esfera.v4:hover .e4-corpo{filter:brightness(1.1)}
"""


CSS = """
.v3-orbitas{position:absolute;inset:0;width:100%%;height:100%%;overflow:visible;pointer-events:none;z-index:20}
.v3-palco{position:absolute;inset:0;display:grid;place-items:center;transform-style:preserve-3d}
.v3-esfera{position:relative;border-radius:50%%;overflow:hidden;display:grid;place-items:center;box-sizing:border-box;z-index:10}
.v3-halo{position:absolute;border-radius:50%%;pointer-events:none;z-index:0}
.v3l{position:absolute;border-radius:50%%;pointer-events:none}
.v3-detalhe svg{width:100%%;height:100%%;display:block}
.v3-rotulo{position:relative;z-index:20;user-select:none;line-height:1}
.v3-orbita{position:absolute;border-radius:50%%;pointer-events:none;animation:v3-giro linear infinite;transform:rotate(var(--rot))}
.v3-sat-h{position:absolute}.v3-sat{position:relative;border-radius:50%%;box-sizing:border-box}
.v3-sat:before{content:"";position:absolute;left:14%%;top:10%%;width:54%%;height:28%%;border-radius:50%%;background:linear-gradient(180deg, rgba(255,255,255,.92), rgba(255,255,255,0));filter:blur(.7px);opacity:.88}
@keyframes v3-giro{from{transform:rotate(var(--rot)) rotate(0deg)}to{transform:rotate(var(--rot)) rotate(360deg)}}
/* giro 3D lento: a luz (vidro + detalhe) anda e o corpo inclina de leve, como uma esfera girando */
body:not(.anim-nenhuma) .el.esfera.v3[data-mov="girar3d"] .mov{animation:none!important;transform:none!important}
body:not(.anim-nenhuma) .el[data-mov="girar3d"] .v3-esfera{animation:v3-corpo 12s ease-in-out infinite}
body:not(.anim-nenhuma) .el[data-mov="girar3d"] .v3-detalhe svg{animation:v3-luz 12s ease-in-out infinite}
@keyframes v3-corpo{0%%,100%%{transform:perspective(80cqw) rotateY(-7deg) rotateX(2deg)}50%%{transform:perspective(80cqw) rotateY(7deg) rotateX(-2deg)}}
@keyframes v3-luz{0%%,100%%{transform:translateX(-4%%) scaleX(.96)}50%%{transform:translateX(4%%) scaleX(.96)}}
"""
