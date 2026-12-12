# -*- coding: utf-8 -*-
"""FAZER NUVENS (10/11, pedido do Douglas): gera nuvens realistas no estilo das imagens dele (cúmulos "couve-flor"
de pintura digital), nos dois tons: CLARA (pêssego/rosa iluminada por cima, sombra lavanda/violeta) e ESCURA
(índigo/violeta com borda azul-violeta). Serve para qualquer site: devolve um PNG com transparência.

Como funciona (sem rede neural, só geometria + luz):
  1. FORMA: um "monte" de bolhas (esferas) grandes distribuídas pelo contorno da forma escolhida
     (cumulo, torre, faixa, monte, bolinhas);
  2. DETALHE: cada bolha ganha bolhas filhas menores na superfície de cima/de fora, em vários níveis
     (1 = simples e liso … 10 = muito detalhada, couve-flor);
  3. ALTURA: cada pixel guarda a altura da bolha mais alta (z-buffer de esferas) → normal da superfície;
  4. LUZ: luz "envolvente" (wrap) da direção escolhida + oclusão nas dobras + escurece em baixo
     → rampa de cores da paleta (sombra → meio → luz → brilho);
  5. borda que brilha (luz atravessando a borda), granulado leve de pintura e borda suave no alfa.
"""
import math
import numpy as np, cv2

PALETAS = {
    # sombra profunda → sombra → meio → luz → brilho (medido nas nuvens das imagens do Douglas)
    "claro": ["#2a2c86", "#563f9c", "#93509f", "#cc66a0", "#ec8c9a", "#f8b593", "#fddca2", "#fff3d6"],
    "escuro": ["#070a30", "#0e1250", "#171a66", "#1f2580", "#2b3299", "#4442b5", "#7a5ccc", "#b070d0"],
    "branco": ["#50587a", "#7d86a6", "#a9b1c9", "#cdd3e3", "#e6e9f2", "#f5f6fa", "#ffffff"],
    "tempestade": ["#121218", "#1e1f29", "#2c2e3b", "#3e4152", "#585c70", "#7a7f94", "#a2a7ba"],
    "por_do_sol": ["#3b1d4a", "#7a2f5a", "#c24d5a", "#ef7f52", "#fbaa5c", "#ffd27e", "#fff0c4"],
}
FORMAS = ("cumulo", "torre", "faixa", "monte", "bolinhas")
TONS = ("claro", "escuro", "misto", "branco", "tempestade", "por_do_sol")
PADRAO = dict(forma="cumulo", tom="claro", detalhe=6, semente=1, luz=-60, suavidade=5, brilho_borda=5, cor_luz="", cor_sombra="")


def _hex(h):
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], np.float32)


def _rampa(s, cores):
    """s 0..1 → cor RGB pela rampa (paradas iguais)."""
    st = np.linspace(0, 1, len(cores))
    C = np.stack([_hex(c) for c in cores])
    return np.stack([np.interp(s, st, C[:, k]) for k in range(3)], axis=-1)


def _ruido(h, w, rng, oitavas=4, base=6):
    """Ruído de valor em várias escalas (0..1)."""
    out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(oitavas):
        n = base * (2 ** o)
        g = rng.random((n + 1, max(2, int(n * w / max(h, 1)) + 1))).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= 0.5
    return np.clip(out / tot, 0, 1)


def _bolhas_base(forma, W, H, rng):
    """Bolhas grandes (cx, cy, r, z) que desenham a silhueta da forma."""
    b = []
    if forma == "faixa":
        n = 9
        for i in range(n):
            x = W * (0.08 + 0.84 * i / (n - 1)) + rng.normal(0, W * 0.02)
            r = H * rng.uniform(0.22, 0.34)
            b.append((x, H * 0.62 - rng.uniform(0, H * 0.12), r, 0))
    elif forma == "torre":
        n = 9
        for i in range(n):
            t = i / (n - 1)
            larg = 0.32 - 0.12 * t + 0.08 * math.sin(t * 3)
            for s in (-1, 1):
                b.append((W * (0.5 + s * larg * 0.5 + rng.normal(0, 0.02)), H * (0.84 - 0.6 * t), W * rng.uniform(0.11, 0.15) * (1 - 0.3 * t), t * 20))
        b.append((W * 0.5, H * 0.22, W * 0.15, 30))
        for i in range(6):
            b.append((W * 0.5 + rng.normal(0, W * 0.04), H * (0.8 - 0.11 * i), W * 0.16, 25 + i))
    elif forma == "monte":
        # banco de nuvem que sobe da parte de baixo (como nas imagens): vários morros encostados
        picos = rng.uniform(0.28, 0.55, 4)
        for i in range(14):
            x = W * (i / 13.0)
            pk = np.interp(x / W, np.linspace(0, 1, 4), picos)
            r = W * rng.uniform(0.1, 0.16)
            b.append((x + rng.normal(0, W * 0.02), H * (pk + 0.15) + r * 0.3, r, 0))
            b.append((x + rng.normal(0, W * 0.03), H * 0.92, r * 1.2, -10))
    elif forma == "bolinhas":
        for i in range(rng.integers(4, 8)):
            r = min(W, H) * rng.uniform(0.1, 0.17)
            b.append((rng.uniform(0.2, 0.8) * W, rng.uniform(0.35, 0.72) * H, r, 0))
    else:  # cumulo: domo com base meio reta
        n = 8
        for i in range(n):
            t = i / (n - 1)
            x = W * (0.16 + 0.68 * t) + rng.normal(0, W * 0.015)
            topo = 1 - ((t - 0.5) * 2) ** 2
            r = W * (0.1 + 0.08 * topo) * rng.uniform(0.85, 1.15)
            b.append((x, H * (0.72 - 0.3 * topo) + rng.normal(0, H * 0.02), r, topo * 10))
        b.append((W * 0.5, H * 0.38, W * 0.17, 12))
        for i in range(5):
            b.append((W * (0.2 + 0.15 * i), H * 0.8, W * 0.11, -5))
    fora = []
    for (x, y, r, z) in b:
        r = min(r, W * 0.48, H * 0.6)
        fora.append((min(max(x, r * 0.9), W - r * 0.9), min(max(y, r * 0.9), H - r * 0.35), r, z))
    return fora


def gerar(cfg=None, largura=640, altura=420):
    """Devolve a nuvem como RGBA uint8 (ordem BGRA do OpenCV)."""
    c = dict(PADRAO); c.update({k: v for k, v in (cfg or {}).items() if v not in (None, "")})
    W, H = max(32, int(largura)), max(32, int(altura))
    rng = np.random.default_rng(int(c.get("semente") or 1))
    forma = c["forma"] if c["forma"] in FORMAS else "cumulo"
    det = max(1, min(10, int(float(c.get("detalhe") or 6))))
    niveis = 1 + det // 4                            # 1..3 níveis de bolhas filhas
    filhos = 2 + (det + 1) // 3
    base = _bolhas_base(forma, W, H, rng)
    todas = [(x, y, r, z, 0) for x, y, r, z in base]
    atual = list(todas)
    luz_a = math.radians(float(c.get("luz") or -60))   # -90 = de cima
    lx, ly = math.cos(luz_a), math.sin(luz_a)
    cxN = float(np.mean([t[0] for t in base])); cyN = float(np.mean([t[1] for t in base]))
    for nv in range(1, niveis + 1):
        prox = []
        for (x, y, r, z, _) in atual:
            for k in range(filhos):
                # direção na superfície: mais para cima e para o lado da luz (é onde a couve-flor cresce)
                # para fora do centro da nuvem e mais para cima (é onde a couve-flor cresce)
                fora = math.atan2(y - cyN, (x - cxN) * 0.8)
                a = (fora if rng.random() < 0.55 else -math.pi / 2) + rng.normal(0, 0.9)
                if math.sin(a) > 0.5 and rng.random() < 0.7:
                    a = -a
                rr = r * rng.uniform(0.34, 0.55)
                d = r * rng.uniform(0.7, 0.95)
                nx, ny = x + math.cos(a) * d, y + math.sin(a) * d
                if ny > H * 0.97 or rr < 1.5 or ny - rr < 1 or nx - rr < 1 or nx + rr > W - 1:
                    continue
                prox.append((nx, ny, rr, z + r * 0.25, nv))
        todas += prox; atual = prox
        if len(todas) > 6000:
            break
    # PINTURA de bolinhas macias (como pintura digital): de trás para a frente, cada bolinha tem o topo aceso,
    # a parte de baixo na sombra e borda fofa; antes de pintar, ela faz sombra no que já está atrás (as dobras fundas).
    tom = c.get("tom") or "claro"
    # misto (como nas imagens do Douglas): a parte de cima clara e as bolinhas de baixo escuras, na frente
    cores = list(PALETAS.get("claro" if tom == "misto" else tom, PALETAS["claro"]))
    cores_e = list(PALETAS["escuro"])
    corte = 0.58 + rng.uniform(-0.06, 0.06)
    if c.get("cor_sombra"):
        cores[0] = cores[1] = c["cor_sombra"]
    if c.get("cor_luz"):
        cores[-2] = c["cor_luz"]
    suav = max(0.3, float(c.get("suavidade") or 5) / 5)
    rgb = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32)
    ytop = min(t[1] - t[2] for t in todas); ybot = max(t[1] + t[2] for t in todas)
    span = max(1.0, ybot - ytop)
    rmed = float(np.median([t[2] for t in todas]))
    fluf = cv2.GaussianBlur(_ruido(H, W, rng, 3, max(4, int(min(W, H) / max(3.0, rmed * 1.2)))), (0, 0), 1.2)
    gran = _ruido(H, W, rng, 3, max(6, int(min(W, H) / 6)))
    Lv = np.array([lx * 0.8, ly * 0.8, 0.45], np.float32); Lv /= np.linalg.norm(Lv)
    somb = _hex(cores[2]) * 0.8
    rmax = max(t[2] for t in todas)
    ordem = sorted(todas, key=lambda t: t[1] + t[2] * 0.35 + rng.normal(0, t[2] * 0.15))   # de cima para baixo: a de baixo fica na frente
    rmin = max(2.5, rmax * 0.05)
    for (x, y, r, z, nv) in ordem:
        if r < rmin:
            continue           # bolinha minúscula vira pontilhado: fica de fora
        m_ = r * 1.25 + 2
        x0, x1 = int(max(0, x - m_)), int(min(W, x + m_ + 1)); y0, y1 = int(max(0, y - m_)), int(min(H, y + m_ + 1))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = (xx - x) / r, (yy - y) / r
        fl = fluf[y0:y1, x0:x1]
        d = np.sqrt(dx * dx + dy * dy) * (1 + (fl - 0.5) * (0.16 + det * 0.018))
        borda = 0.14 + 0.12 * suav
        ins = np.clip((1.0 - d) / borda, 0, 1); ins = ins * ins * (3 - 2 * ins)
        if ins.max() <= 0:
            continue
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        dif = np.clip((dx * Lv[0] + dy * Lv[1] + nz * Lv[2]) * 0.62 + 0.38, 0, 1) ** 1.35
        vg = np.clip(1 - (yy - ytop) / span, 0, 1)
        s = dif * 0.66 + vg * 0.3 * (0.5 + 0.5 * dif) + (gran[y0:y1, x0:x1] - 0.5) * 0.08
        s = np.clip((s - 0.1) / 0.9, 0, 1)
        escura = tom == "escuro" or (tom == "misto" and y + r * 0.3 + rng.normal(0, span * 0.1) > ytop + span * corte)
        col = _rampa(s ** 1.2, cores_e) if escura else _rampa(s ** 1.1, cores)
        # sombra no que está atrás: a bolinha deslocada para o lado contrário da luz, desfocada
        sh = cv2.GaussianBlur(ins, (0, 0), max(0.8, r * 0.18))
        M = np.float32([[1, 0, -lx * r * 0.08], [0, 1, -ly * r * 0.08]])
        sh = cv2.warpAffine(sh, M, (x1 - x0, y1 - y0), borderMode=cv2.BORDER_CONSTANT)
        sub = rgb[y0:y1, x0:x1]; subA = A[y0:y1, x0:x1]
        k_ = (0.42 * min(1.0, (r / (rmax * 0.45)) ** 1.5) * sh * subA * (1 - ins))[..., None]   # bolinha pequena quase não faz sombra (senão vira pontilhado)
        sub[:] = sub * (1 - k_) + somb * k_          # escurece puxando para a cor da sombra (não para o cinza)
        sub[:] = col * ins[..., None] + sub * (1 - ins[..., None])
        subA[:] = ins + subA * (1 - ins)
    # borda acesa (luz atravessando a borda fina) do lado da luz
    esc = max(2.0, min(W, H) * 0.02)
    Ab = cv2.GaussianBlur(A, (0, 0), esc)
    gy, gx = np.gradient(Ab)
    vira = np.clip(-(gx * lx + gy * ly) / (np.hypot(gx, gy) + 1e-4), 0, 1)
    borda = np.clip((1 - Ab) * 2.2, 0, 1) * A * vira
    bb = float(c.get("brilho_borda") or 5) / 5
    cor_b = _hex(cores[-1]) if tom not in ("escuro",) else _hex("#8a6ae0")
    gw = (borda * bb * (0.85 if tom == "escuro" else 0.7))[..., None]
    rgb = rgb * (1 - gw) + cor_b * gw
    # base esfumaçada (menos em "monte", que sai de baixo do quadro)
    yyg = np.mgrid[0:H, 0:W][0].astype(np.float32)
    if forma != "monte":
        fade = np.clip((ybot - yyg) / max(4.0, span * 0.18), 0, 1)
        A = A * (0.35 + 0.65 * np.clip(fade * (1.0 + 1.6 * gran), 0, 1))   # só esfumaça perto da base (nunca fura o meio)
    # nada encosta reto na borda do quadro (exceto a base do "monte")
    xxg = np.mgrid[0:H, 0:W][1].astype(np.float32); mg = max(3.0, min(W, H) * 0.03)
    bq = np.clip(xxg / mg, 0, 1) * np.clip((W - 1 - xxg) / mg, 0, 1) * np.clip(yyg / mg, 0, 1)
    if forma != "monte":
        bq = bq * np.clip((H - 1 - yyg) / mg, 0, 1)
    A = A * bq
    out = np.dstack([np.clip(rgb[..., ::-1], 0, 255).astype(np.uint8), (np.clip(A, 0, 1) * 255).astype(np.uint8)])
    return out


def gerar_png(cfg=None, largura=640, altura=420):
    img = gerar(cfg, largura, altura)
    ok, buf = cv2.imencode(".png", img)
    return buf.tobytes()


def aplicar(els, pasta, W, H):
    """Elementos tipo 'nuvem_gerada' (caixa em frações) → nodos (z, html) com o PNG gerado em assets/."""
    import os, json
    nodos = []
    for e in els:
        if e.get("tipo") != "nuvem_gerada" or e.get("ignorar"):
            continue
        try:
            x, y, w, h = e["caixa"]
            cfg = dict(PADRAO); cfg.update(e.get("nuvem") or {})
            pw, ph = max(32, int(w * W)), max(32, int(h * H))
            k = min(1.5, 1600.0 / max(pw, ph)) if max(pw, ph) < 1600 else 1.0
            img = gerar(cfg, pw * k, ph * k)
            nome = "nuvem_gerada_%s.png" % e["id"]
            cv2.imwrite(os.path.join(pasta, "assets", nome), img)
            mov = cfg.get("mover") or "deriva"
            nodos.append((float(e.get("camada") or 3.5),
                          '<div class="el nuvem-gerada" id="%s" data-tipo="nuvem_gerada" data-z="%d" data-mov-nuvem="%s" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;--vel:%.1fs">'
                          '<img src="assets/%s" alt="" draggable="false"></div>' % (
                              e["id"], int(e.get("camada") or 3), mov, x * 100, y * 100, w * 100, h * 100,
                              max(6.0, 60.0 / max(0.2, float(cfg.get("velocidade") or 5) / 5)), nome)))
        except Exception as ex:
            print("nuvem gerada", e.get("id"), ex)
    return nodos


CSS = """
.nuvem-gerada{position:absolute;pointer-events:none}
.palco .el.nuvem-gerada,.entrada3d.anim-css .el.nuvem-gerada{animation:none!important}
.nuvem-gerada img{width:100%;height:100%;display:block;object-fit:fill}
body:not(.anim-nenhuma) .nuvem-gerada[data-mov-nuvem="deriva"] img{animation:nuvem-deriva var(--vel,60s) ease-in-out infinite alternate}
body:not(.anim-nenhuma) .nuvem-gerada[data-mov-nuvem="respirar"] img{animation:nuvem-resp calc(var(--vel,60s)/6) ease-in-out infinite alternate}
@keyframes nuvem-deriva{from{transform:translateX(-2.5%)}to{transform:translateX(2.5%)}}
@keyframes nuvem-resp{from{transform:scale(1)}to{transform:scale(1.025) translateY(-.6%)}}
"""
