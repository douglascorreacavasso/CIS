# -*- coding: utf-8 -*-
"""ESTRELA PULSANDO (10/11, pedido do Douglas): "estrelas ao fundo, bolinhas com uma luz projetada; quero que pisquem
dando pulsos de energia aproveitando o raio de luz desenhado nelas; ele analisa a direção do raio de luz, reproduz e
transforma numa piscada; posso aumentar ou diminuir o raio do pulso; frequências diferentes".

Para cada estrela marcada (tipo "estrela": centro + raio da área marcada):
  1. acha o centro de verdade (ponto mais brilhante perto da marca) e o tamanho da luz;
  2. separa a LUZ da estrela do fundo: imagem − fundo local (abertura morfológica grande + mediana) → camada de luz
     (cor + alfa), que no site é somada por cima (mix-blend screen) — a estrela original fica no fundo;
  3. acha as DIREÇÕES dos raios: perfil angular do brilho em coordenadas polares (anel entre 25% e 95% do raio),
     picos acima do nível médio → ângulos, força e comprimento de cada raio;
  4. o site faz o pulso: a camada de luz cresce/acende e cada raio é refeito como um feixe fino (gradiente) na mesma
     direção, que se estica e volta. Amplitude (quanto o raio cresce), período, intensidade, fase e forma do pulso
     são ajustáveis por estrela.
Devolve nodos (z, html), css e js."""
import os, json, math
import numpy as np, cv2

PADRAO = dict(amplitude=5, periodo=2.4, intensidade=6, fase="aleatoria", forma="pulso", raios=True, cor="auto")


def _luz(rec):
    """Camada de luz da estrela: o que está acima do fundo local. Devolve (rgba uint8, alfa 0..1 float)."""
    h, w = rec.shape[:2]
    k = max(9, (min(h, w) // 2) | 1)
    fundo = cv2.morphologyEx(rec, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    fundo = cv2.medianBlur(fundo, max(3, (k // 2) | 1))
    luz = np.clip(rec.astype(np.float32) - fundo.astype(np.float32), 0, 255)
    a = luz.max(axis=2) / 255.0
    a = np.clip((a - 0.03) / 0.6, 0, 1) ** 0.85
    # borda suave (nada de quadrado aparecendo): some perto da borda do recorte
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    a *= np.clip((1.0 - d) / 0.18, 0, 1)
    cor = np.where(a[..., None] > 1e-3, np.clip(luz / np.maximum(luz.max(axis=2, keepdims=True), 1) * 255, 0, 255), 0)
    rgba = np.dstack([cor.astype(np.uint8), (a * 255).astype(np.uint8)])
    return rgba, a, luz


def _raios(luz, cx, cy, R):
    """Direções dos raios de luz: picos do brilho por ângulo num anel. Devolve [(ang_graus, forca 0..1, comp 0..1)]."""
    L = cv2.cvtColor(np.clip(luz, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    n_ang, n_r = 360, max(16, int(R))
    pol = cv2.warpPolar(L, (n_r, n_ang), (cx, cy), R, cv2.WARP_POLAR_LINEAR)      # linhas = ângulo, colunas = raio
    r0, r1 = int(n_r * 0.25), int(n_r * 0.95)
    if r1 - r0 < 3:
        return []
    perfil = pol[:, r0:r1].mean(axis=1)
    perfil = np.convolve(np.r_[perfil[-4:], perfil, perfil[:4]], np.ones(5) / 5, mode="same")[4:-4]
    base, top = float(np.median(perfil)), float(perfil.max())
    if top - base < 6:
        return []
    lim = base + (top - base) * 0.35
    picos = []
    for a in range(n_ang):
        v = perfil[a]
        if v < lim:
            continue
        viz = [perfil[(a + d) % n_ang] for d in range(-9, 10) if d]
        if v >= max(viz):
            # comprimento: até onde o brilho naquele ângulo fica acima do fundo
            lin = pol[a, :]
            acima = np.where(lin > base + (top - base) * 0.2)[0]
            comp = float(acima.max() + 1) / n_r if len(acima) else 0.5
            picos.append((a, (v - base) / (top - base), min(1.0, comp)))
    # junta picos muito perto e fica com os 8 mais fortes
    picos.sort(key=lambda t: -t[1])
    fin = []
    for p in picos:
        if all(min(abs(p[0] - q[0]), 360 - abs(p[0] - q[0])) > 14 for q in fin):
            fin.append(p)
        if len(fin) >= 8:
            break
    return [(float(a), round(float(f), 3), round(float(c), 3)) for a, f, c in fin]


def aplicar(els, img, pasta, W, H):
    """img = imagem usada no site (W×H). Elementos tipo 'estrela' com cx, cy, r (frações; r da largura)."""
    nodos = []
    estrelas = [e for e in els if e.get("tipo") == "estrela" and not e.get("ignorar")]
    for e in estrelas:
        try:
            cx, cy, r = float(e["cx"]) * W, float(e["cy"]) * H, max(3.0, float(e["r"]) * W)
            # 1) centro de verdade: o ponto mais brilhante (suavizado) perto da marca
            R0 = int(r)
            x0, y0, x1, y1 = max(0, int(cx - R0)), max(0, int(cy - R0)), min(W, int(cx + R0)), min(H, int(cy + R0))
            V = cv2.GaussianBlur(img[y0:y1, x0:x1].max(axis=2).astype(np.float32), (0, 0), max(1.0, r * 0.06))
            _, _, _, mx = cv2.minMaxLoc(V)
            ccx, ccy = x0 + mx[0], y0 + mx[1]
            if math.hypot(ccx - cx, ccy - cy) < r * 0.6:
                cx, cy = float(ccx), float(ccy)
            # recorte com folga (os raios podem passar um pouco da marca)
            R = int(r * 1.25) + 2
            x0, y0, x1, y1 = int(cx - R), int(cy - R), int(cx + R), int(cy + R)
            pad = [max(0, -y0), max(0, y1 - H), max(0, -x0), max(0, x1 - W)]
            rec = img[max(0, y0):min(H, y1), max(0, x0):min(W, x1)]
            if any(pad):
                rec = cv2.copyMakeBorder(rec, pad[0], pad[1], pad[2], pad[3], cv2.BORDER_REFLECT)
            rgba, a, luz = _luz(rec)
            raios = _raios(luz, R, R, R * 0.98)
            # cor do núcleo (para os feixes): média ponderada pela luz perto do centro
            nuc = luz[max(0, R - 3):R + 4, max(0, R - 3):R + 4].reshape(-1, 3).mean(axis=0)
            nuc = nuc / max(1.0, nuc.max()) * 255
            cor = "rgb(%d %d %d)" % (int(nuc[2]), int(nuc[1]), int(nuc[0]))
            nome = "estrela_%s.png" % e["id"]
            big = cv2.resize(rgba, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4) if R < 60 else rgba
            cv2.imwrite(os.path.join(pasta, "assets", nome), big)
            cfg = dict(PADRAO); cfg.update({k: v for k, v in (e.get("estrela") or {}).items() if v not in (None, "")})
            if cfg.get("cor") in (None, "", "auto"):
                cfg["cor"] = cor
            cfg["raios_dir"] = raios if cfg.get("raios", True) else []
            e["_estrela_info"] = dict(centro=[cx / W, cy / H], raios=raios, cor=cor)
            left, top, size = (cx - R) / W * 100, (cy - R) / H * 100, 2 * R / W * 100
            nodos.append((float(e.get("camada") or 1.5), '<div class="el estrela-pulso" id="%s" data-tipo="estrela" data-z="%d" data-estrela=\'%s\' style="left:%.4f%%;top:%.4f%%;width:%.4f%%;aspect-ratio:1">'
                             '<img class="luz" src="assets/%s" alt="" draggable="false"></div>' % (
                e["id"], int(e.get("camada") or 1), json.dumps(cfg).replace("'", "&#39;"), left, top, size, nome)))
        except Exception as ex:
            print("estrela", e.get("id"), ex)
    return nodos, estrelas


CSS = """
.estrela-pulso{position:absolute;pointer-events:none;mix-blend-mode:screen}
.palco .el.estrela-pulso,.entrada3d.anim-css .el.estrela-pulso{animation:none!important}
.estrela-pulso .luz{position:absolute;inset:0;width:100%;height:100%;opacity:0;will-change:transform,opacity,filter}
.estrela-pulso .feixe{position:absolute;left:50%;top:50%;height:var(--esp,2px);width:var(--comp,40%);transform-origin:0 50%;
  border-radius:999px;opacity:0;background:linear-gradient(90deg,#fff,var(--cor) 30%,transparent);filter:blur(.4px) drop-shadow(0 0 3px var(--cor));will-change:transform,opacity}
"""

JS = r"""
(function(){
  if (/[?&]parado=1/.test(location.search) || document.body.classList.contains('anim-nenhuma')) return;
  document.querySelectorAll('.estrela-pulso[data-estrela]').forEach((el, i) => {
    let f = {}; try { f = JSON.parse(el.dataset.estrela); } catch (e) {}
    const A = Math.max(0, +f.amplitude || 5) / 5, I = Math.max(0, +f.intensidade || 6) / 6, P = Math.max(.2, +f.periodo || 2.4) * 1000;
    const fase = f.fase === 'aleatoria' || f.fase === undefined ? Math.random() : (+f.fase || 0);
    const luz = el.querySelector('.luz'), cor = f.cor || '#fff';
    el.style.setProperty('--cor', cor);
    const W = el.getBoundingClientRect().width || 40;
    const feixes = (f.raios_dir || []).map(([ang, forca, comp]) => { const d = document.createElement('div'); d.className = 'feixe';
      d.style.setProperty('--comp', (Math.max(.25, comp) * 50) + '%'); d.style.setProperty('--esp', Math.max(1, W * .025 * (.6 + forca)) + 'px');
      d.style.transform = `rotate(${-ang}deg) scaleX(.5)`; d.dataset.ang = -ang; d.dataset.forca = forca; el.appendChild(d); return d; });
    // forma do pulso: pulso (sobe rápido, desce devagar) | suave (respira) | cintilar (piscadas irregulares) | batida (duas batidas)
    const forma = f.forma || 'pulso';
    const kf = forma === 'suave' ? [0, .5, 1].map(o => ({offset: o, v: o === .5 ? 1 : 0}))
      : forma === 'batida' ? [{offset: 0, v: 0}, {offset: .08, v: 1}, {offset: .2, v: .15}, {offset: .3, v: .85}, {offset: .55, v: 0}, {offset: 1, v: 0}]
      : forma === 'cintilar' ? [{offset: 0, v: 0}, {offset: .1, v: .9}, {offset: .18, v: .2}, {offset: .27, v: 1}, {offset: .4, v: .1}, {offset: .62, v: .7}, {offset: .8, v: 0}, {offset: 1, v: 0}]
      : [{offset: 0, v: 0}, {offset: .12, v: 1}, {offset: .6, v: .1}, {offset: 1, v: 0}];
    const opts = {duration: P, iterations: Infinity, delay: -fase * P, easing: 'ease-in-out'};
    luz.animate(kf.map(k => ({offset: k.offset, opacity: Math.min(1, .15 + .85 * k.v * I), transform: `scale(${1 + .18 * A * k.v})`, filter: `brightness(${1 + .7 * I * k.v})`})), opts);
    feixes.forEach(d => { const a = d.dataset.ang, fo = +d.dataset.forca;
      d.animate(kf.map(k => ({offset: k.offset, opacity: Math.min(1, k.v * (.5 + .5 * fo) * I), transform: `rotate(${a}deg) scaleX(${.5 + 1.1 * A * k.v})`})), opts); });
  });
})();
"""


# ---------------------------------------------------------------- (10/11 21:25) aprendizado: achar estrelas parecidas
ARQ_MODELOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado", "estrelas_modelos.npy")
TAM_T = 21


def _tophat(V, k):
    k = max(3, int(k) | 1)
    return cv2.morphologyEx(V, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))


def _modelo(th, cx, cy, r):
    """Recorte normalizado (TAM_T x TAM_T) da luz da estrela, para comparar com outras."""
    H, W = th.shape
    R = max(2, int(round(r)))
    x0, y0, x1, y1 = int(cx - R), int(cy - R), int(cx + R) + 1, int(cy + R) + 1
    if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
        return None
    t = cv2.resize(th[y0:y1, x0:x1], (TAM_T, TAM_T), interpolation=cv2.INTER_AREA).astype(np.float32)
    return t if t.std() > 1 else None


def _feicao(img, V, cx, cy, r):
    """(nitidez do ponto, cor Lab do miolo): estrela = miolo bem mais claro que o anel em volta (ponto de luz)."""
    H, W = V.shape
    R = max(2.0, r)
    x0, y0, x1, y1 = int(cx - 2 * R), int(cy - 2 * R), int(cx + 2 * R) + 1, int(cy + 2 * R) + 1
    if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
        return None
    rec = V[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    miolo = d < max(1.5, 0.35 * R)
    anel = (d > 1.2 * R) & (d < 2 * R)
    if not miolo.any() or not anel.any():
        return None
    pico = float(rec[miolo].max()) - float(np.median(rec[anel]))
    lab = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2LAB).astype(np.float32)
    return pico, lab[miolo].mean(axis=0)


def sugerir_estrelas(img, analise, maximo=40):
    """As estrelas que o Douglas marcou viram modelo: procura na imagem as parecidas (correlação da luz, na mesma
    escala) e devolve elementos tipo "estrela" com sugestao=True. As que ele apagou não voltam (sugestoes_rejeitadas).
    Os modelos ficam guardados (aprendizado) para as próximas imagens."""
    els = analise["elementos"]
    H, W = img.shape[:2]
    minhas = [e for e in els if e.get("tipo") == "estrela" and not e.get("sugestao") and e.get("cx") is not None and not e.get("ignorar")]
    # sugestões apagadas por ele desde a última vez = rejeitadas (não voltam)
    feitas = analise.get("sugestoes_estrela") or []
    ids = {e["id"] for e in els}
    rej = analise.setdefault("sugestoes_rejeitadas", [])
    for s_ in feitas:
        if s_["id"] not in ids:
            rej.append([s_["cx"], s_["cy"]])
    V = img.max(axis=2).astype(np.float32)
    modelos, rs = [], []
    if minhas:
        rmed = float(np.median([e["r"] * W for e in minhas]))
        th = _tophat(V, rmed * 1.6)
        for e in minhas:
            m = _modelo(th, e["cx"] * W, e["cy"] * H, e["r"] * W)
            if m is not None:
                modelos.append(m); rs.append(e["r"] * W)
        try:          # guarda para as próximas imagens
            antigos = list(np.load(ARQ_MODELOS)) if os.path.exists(ARQ_MODELOS) else []
            todos = (antigos + modelos)[-60:]
            os.makedirs(os.path.dirname(ARQ_MODELOS), exist_ok=True)
            np.save(ARQ_MODELOS, np.array(todos, np.float32))
        except Exception:
            pass
        limiar = 0.72
    else:
        return []      # sem estrela marcada nesta imagem: não chuta (só sugere a partir do que ele mostrou)
    if not modelos:
        return []
    r0 = float(np.median(rs))
    esc = TAM_T / (2 * r0 + 1)
    pq = cv2.resize(th, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
    if min(pq.shape) <= TAM_T + 2:
        return []
    mapa = None
    for m in modelos:
        rr = cv2.matchTemplate(pq, m, cv2.TM_CCOEFF_NORMED)
        mapa = rr if mapa is None else np.maximum(mapa, rr)
    brilho_min = 0.45 * min(float(pq[int(e["cy"] * H * esc), int(e["cx"] * W * esc)]) for e in minhas
                            if 0 <= int(e["cy"] * H * esc) < pq.shape[0] and 0 <= int(e["cx"] * W * esc) < pq.shape[1]) if minhas else 20
    brilho_min = max(12.0, brilho_min)
    esferas = [e for e in els if e.get("tipo") in ("esfera", "particula", "planeta") and e.get("cx") is not None]
    fs_ = [f for f in (_feicao(img, V, e["cx"] * W, e["cy"] * H, e["r"] * W) for e in minhas) if f is not None]
    if not fs_:
        return []
    pico_min = 0.7 * min(f[0] for f in fs_)
    cores_ = np.array([f[1] for f in fs_])
    cor_ref = cores_.mean(axis=0)
    dist_cor = max(18.0, 1.6 * float(np.linalg.norm(cores_ - cor_ref, axis=1).max()))
    ocupado = [(e["caixa"]) for e in els if e.get("tipo") not in ("percurso", "nuvem", "area", "painel", "info", "intocado")]
    out = []
    mp = mapa.copy()
    meio = TAM_T // 2
    for _ in range(maximo * 4):
        _, v, _, (x, y) = cv2.minMaxLoc(mp)
        if v < limiar:
            break
        cv2.circle(mp, (x, y), TAM_T, -1, -1)
        cxn, cyn = (x + meio) / esc / W, (y + meio) / esc / H
        if pq[min(pq.shape[0] - 1, y + meio), min(pq.shape[1] - 1, x + meio)] < brilho_min:
            continue
        if any(b[0] <= cxn <= b[0] + b[2] and b[1] <= cyn <= b[1] + b[3] for b in ocupado):
            continue
        if any(math.hypot((cxn - a) * W, (cyn - b) * H) < 2.5 * r0 for a, b in rej):
            continue
        px_, py_ = cxn * W, cyn * H
        if any(math.hypot(px_ - e["cx"] * W, py_ - e["cy"] * H) < e.get("r", 0) * W * 2.2 + r0 for e in esferas):
            continue        # bolinhas em volta das esferas / satélites não são estrelas
        f_ = _feicao(img, V, px_, py_, r0)
        if f_ is None or f_[0] < pico_min or np.linalg.norm(f_[1] - cor_ref) > dist_cor:
            continue
        rn = r0 / W
        out.append(dict(tipo="estrela", cx=round(cxn, 5), cy=round(cyn, 5), r=round(rn, 5),
                        caixa=[cxn - rn, cyn - rn * W / H, 2 * rn, 2 * rn * W / H], estrela=dict(minhas[0].get("estrela") or {}),
                        sugestao=True, conf=round(float(v), 2)))
        if len(out) >= maximo:
            break
    return out
