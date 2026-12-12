# -*- coding: utf-8 -*-
"""PINCÉIS DE VENTO (11/11, Douglas): "4 estilos, iguais aos da imagem, só que animados; eu desenho o percurso".

Aprender um estilo (aprender_estilo):
  da imagem COM vento + a SUA sem vento, a réplica (vento_replica.extrair) separa a camada do vento. Aqui cada fita
  dessa camada é "desentortada": anda-se pela linha do meio da fita (ordem = tempo ao longo da fita, de baixo para
  cima) e lê-se a faixa de um lado ao outro. Sai uma TEXTURA RETA da fita (comprimento × largura) com as cores, o
  brilho, o núcleo e a purpurina do jeito que o GPT desenhou. As melhores fitas viram o PINCEL do estilo
  (aprendizado/ventos/estilos/<nome>/fita_N.png + estilo.json com larguras, quantidade de fitas e cores).

Usar no site (aplicar + JS):
  o percurso que você desenha vira a direção. Ele gera um FEIXE de fitas em volta do caminho (abrindo para os lados
  como nas imagens) e, se o caminho for reto, curva as fitas no jeito do estilo; se tiver curvas, suaviza para não
  sair do estilo. Cada fita é desenhada colando a textura aprendida ao longo da curva (fatias giradas), e as
  rajadas ANDAM pelo caminho: nascem no começo, correm até a ponta e somem, uma depois da outra (ondas alternadas).
  Cores: "auto" = as do próprio estilo; "paleta" = cores do site (tiradas da imagem); "cor" = a cor que você escolher.
"""
import os, json, glob
import numpy as np
import cv2

RAIZ = os.path.dirname(os.path.abspath(__file__))
PASTA_ESTILOS = os.path.join(RAIZ, "aprendizado", "ventos", "estilos")
NOMES = {
    "astral": "Brisa astral suave",
    "purpurina": "Purpurina e linhas brancas",
    "colorido": "Correntes coloridas",
    "prisma": "Aura prisma",
}


def _linha_do_meio(comp, fase):
    """Pontos da linha do meio de uma fita, em ordem (do começo para a ponta), + espessura em cada ponto."""
    ys, xs = np.where(comp)
    if len(xs) < 40:
        return None
    f = fase[ys, xs]
    if f.max() - f.min() < 1e-6:
        P = np.stack([xs, ys], 1).astype(np.float32); c = P.mean(0)
        vt = np.linalg.svd(P - c, full_matrices=False)[2]
        f = (P - c) @ vt[0]
    o = np.argsort(f); xs, ys, f = xs[o], ys[o], f[o]
    n = max(4, int(np.hypot(xs.max() - xs.min(), ys.max() - ys.min()) / 6))
    cortes = np.linspace(f[0], f[-1], n + 1)
    dt = cv2.distanceTransform(comp.astype(np.uint8), cv2.DIST_L2, 3)
    pts, esp = [], []
    for a, b in zip(cortes[:-1], cortes[1:]):
        sel = (f >= a) & (f <= b)
        if sel.sum() < 2:
            continue
        pts.append([xs[sel].mean(), ys[sel].mean()]); esp.append(float(dt[ys[sel], xs[sel]].max()))
    if len(pts) < 5:
        return None
    pts = np.array(pts, np.float32)
    for _ in range(3):   # suaviza (média móvel) sem mexer nas pontas
        pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
    return pts, np.array(esp, np.float32)


def _sem_voltas(pts, maxgiro=50):
    """Quebra a linha do meio onde ela dá meia-volta ou dobra seco (era isso que fazia as 'cruzes')."""
    d = np.diff(pts, axis=0); n = np.hypot(d[:, 0], d[:, 1]); ok = n > 0.5
    pts = np.vstack([pts[:1], pts[1:][ok]]); d = np.diff(pts, axis=0)
    if len(d) < 3:
        return []
    a = np.degrees(np.arctan2(d[:, 1], d[:, 0])); g = np.abs((np.diff(a) + 180) % 360 - 180)
    cortes = [0] + [i + 1 for i in np.where(g > maxgiro)[0]] + [len(pts) - 1]
    return [pts[p:q + 1] for p, q in zip(cortes[:-1], cortes[1:]) if q - p >= 6]


def _desentortar(cam, pts, meia):
    """Lê a camada ao longo da linha do meio: saída (2*meia+1) × comprimento, reta."""
    seg = np.diff(pts, axis=0); L = np.hypot(seg[:, 0], seg[:, 1]); s = np.concatenate([[0], np.cumsum(L)])
    tot = float(s[-1])
    if tot < 60:
        return None
    n = int(tot)
    u = np.linspace(0, tot, n)
    x = np.interp(u, s, pts[:, 0]); y = np.interp(u, s, pts[:, 1])
    tx = np.gradient(x); ty = np.gradient(y); m = np.hypot(tx, ty) + 1e-6; tx /= m; ty /= m
    tx = cv2.GaussianBlur(tx.reshape(1, -1).astype(np.float32), (0, 0), 6).ravel(); ty = cv2.GaussianBlur(ty.reshape(1, -1).astype(np.float32), (0, 0), 6).ravel()
    m = np.hypot(tx, ty) + 1e-6; tx /= m; ty /= m
    nx, ny = -ty, tx
    v = np.arange(-meia, meia + 1, dtype=np.float32)
    mapx = (x[None, :] + nx[None, :] * v[:, None]).astype(np.float32)
    mapy = (y[None, :] + ny[None, :] * v[:, None]).astype(np.float32)
    return cv2.remap(cam, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def _qualidade(tira):
    """(deitada, centro): quanto as linhas correm ao longo da tira e quanto a luz fica no meio dela."""
    g = cv2.cvtColor(tira, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    xx = cv2.GaussianBlur(gx * gx, (0, 0), 3); yy = cv2.GaussianBlur(gy * gy, (0, 0), 3)
    w = g + 1
    deitada = float(((yy - xx) / (yy + xx + 1e-3) * w).sum() / w.sum())
    h = g.shape[0]; y = np.abs(np.arange(h) - h / 2.0)[:, None]
    centro = float((g * (y < h * 0.3)).sum() / (g.sum() + 1e-3))
    borda = float((g * (y > h * 0.36)).sum() / (g.sum() + 1e-3))
    return deitada, centro, borda


def aprender_estilo(nome, limpa, com_vento, elementos, maximo=8):
    """Aprende o pincel do estilo `nome` e grava em aprendizado/ventos/estilos/<nome>/. Devolve o estilo.json."""
    import vento_replica as VR
    R = VR.extrair(limpa, com_vento, elementos)
    cam = np.clip(R["camada"], 0, 255).astype(np.uint8)
    m = R["mascara"] > 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    fitas = []
    for i in range(1, n):
        if st[i, 4] < 120:
            continue
        r_ = _linha_do_meio(lab == i, R["fase"])
        if r_ is None:
            continue
        pts0, esp = r_
        meia = int(np.clip(np.percentile(esp, 70) * 2.2 + 4, 6, 40))
        for pts in _sem_voltas(pts0):
          tira = _desentortar(cam, pts, meia)
          if tira is None:
            continue
          # corta em pedaços e guarda só os que são fita de verdade (linhas deitadas ao longo da tira)
          L = tira.shape[1]; passo = 420
          for a in range(0, max(1, L - 120), passo):
              pd = tira[:, a:a + passo + 60]
              if pd.shape[1] < 140:
                  continue
              q = _qualidade(pd)
              if q[0] < 0.45 or q[1] < 0.35 or q[2] > 0.16:
                  continue
              brilho = float(pd.astype(np.float32).mean())
              fitas.append((pd.shape[1] * brilho * q[0] ** 2 * q[1], pd, meia, pts))
    fitas.sort(key=lambda t: -t[0])
    pasta = os.path.join(PASTA_ESTILOS, nome)
    os.makedirs(pasta, exist_ok=True)
    for f in glob.glob(os.path.join(pasta, "fita_*.png")):
        os.remove(f)
    info = dict(nome=nome, titulo=NOMES.get(nome, nome), fitas=[], largura_ref=int(limpa.shape[1]))
    hsv_tot = []
    for k, (_, tira, meia, pts) in enumerate(fitas[:maximo]):
        # pontas suaves: a fita nasce e some sem corte
        L = tira.shape[1]; e = np.clip(np.minimum(np.arange(L), L - 1 - np.arange(L)) / max(8.0, L * .08), 0, 1).astype(np.float32)
        tira = (tira.astype(np.float32) * e[None, :, None]).astype(np.uint8)
        cv2.imwrite(os.path.join(pasta, "fita_%d.png" % k), tira)
        ang = np.degrees(np.arctan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0]))
        info["fitas"].append(dict(arq="fita_%d.png" % k, comprimento=int(L), largura=int(2 * meia + 1), angulo=round(float(ang), 1)))
        hv = cv2.cvtColor(tira, cv2.COLOR_BGR2HSV).reshape(-1, 3); hv = hv[hv[:, 2] > 60]
        if len(hv):
            hsv_tot.append(hv)
    if hsv_tot:
        hv = np.concatenate(hsv_tot)
        info["saturacao"] = round(float(hv[:, 1].mean()), 1)
        info["matizes"] = [int(x) for x in np.percentile(hv[:, 0], [10, 50, 90])]
    info["quantas"] = len(info["fitas"])
    info["area"] = round(float(m.mean()), 4)
    json.dump(info, open(os.path.join(pasta, "estilo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return info


def estilos():
    out = {}
    for p in sorted(glob.glob(os.path.join(PASTA_ESTILOS, "*", "estilo.json"))):
        try:
            d = json.load(open(p, encoding="utf-8")); out[d["nome"]] = d
        except Exception:
            pass
    return out


def paleta_do_site(img, n=5):
    """Cores vivas da imagem (para o modo 'paleta do site')."""
    hsv = cv2.cvtColor(cv2.resize(img, (240, 135)), cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float32)
    sel = hsv[(hsv[:, 1] > 110) & (hsv[:, 2] > 150)]
    if len(sel) < n * 4:
        return ["#a8c8ff", "#c8a8ff", "#ffd6f0"]
    bgr = cv2.cvtColor(sel.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_HSV2BGR).reshape(-1, 3).astype(np.float32)
    _, lab, cen = cv2.kmeans(bgr, n, None, (3, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    cont = np.bincount(lab.ravel(), minlength=n); o = np.argsort(-cont)
    return ["#%02x%02x%02x" % (int(c[2]), int(c[1]), int(c[0])) for c in cen[o]]


def aplicar(ventos, img, pasta, W, H, caminhos):
    """ventos: elementos tipo vento com vento.tipo == 'pincel'. Copia as texturas do estilo para assets e devolve nodos."""
    import shutil
    nodos = []
    E = estilos()
    pal = None
    for el in ventos:
        cfg = dict(el.get("vento") or {})
        est = E.get(cfg.get("estilo") or "") or (next(iter(E.values())) if E else None)
        if not est:
            continue
        src = os.path.join(PASTA_ESTILOS, est["nome"])
        texs = []
        for f in est["fitas"]:
            dst = "assets/vp_%s_%s" % (est["nome"], f["arq"])
            if not os.path.exists(os.path.join(pasta, dst)):
                shutil.copyfile(os.path.join(src, f["arq"]), os.path.join(pasta, dst))
            # embutida (data:): o WebGL recusa imagem de arquivo local; assim o vento aparece até abrindo o index.html direto
            import base64
            with open(os.path.join(pasta, dst), "rb") as fh_:
                uri = "data:image/png;base64," + base64.b64encode(fh_.read()).decode()
            texs.append(dict(src=uri, c=f["comprimento"], l=f["largura"]))
        if (cfg.get("cores") or "auto") == "paleta":
            pal = pal or paleta_do_site(img)
        c = caminhos.get(el.get("percurso_id") or "")
        trilha = [[float(a), float(b)] for a, b in c["pontos"]] if c is not None and len(c.get("pontos") or []) >= 2 else None
        x, y, w, h = el.get("caixa") or [0, 0, 1, 1]
        if trilha is None:   # sem percurso: nasce embaixo, no meio da caixa, e sobe para o lado de fora (como nas imagens)
            lados = [-1, 1] if w > .6 else ([-1] if x + w / 2 < .5 else [1])
            trilha = [[[x + w * (.5 + s * .08), y + h * .98], [x + w * (.5 + s * .45), y + h * .45]] for s in lados]
        else:
            trilha = [trilha]
        dados = dict(texs=texs, trilhas=trilha, ref=est.get("largura_ref", 1672), n=int(cfg.get("quantidade") or 5),
                     vel=float(cfg.get("forca") or 5), vis=float(cfg.get("opacidade") or 5), esp=float(cfg.get("largura") or 5),
                     curva=cfg.get("curva") or "auto", cores=cfg.get("cores") or "auto", cor=cfg.get("cor") or "#dfefff", paleta=pal or [],
                     fechado=bool(c.get("fechado")) if c is not None else False,
                     prof=cfg.get("prof", True) is not False, longe=float(cfg.get("longe") or 6), tempo=float(cfg.get("tempo") or 0), lento=float(cfg.get("lento") or 1), variacao=float(cfg.get("variacao") or 0))
        nodos.append((float(el.get("camada") or 1) + 0.45,
                      '<canvas class="vento-pincel" aria-hidden="true" data-v=\'%s\' style="z-index:%d"></canvas>' % (
                          json.dumps(dados).replace("'", "&#39;"), (2 * int(el["camada"]) + 1) if el.get("camada") else 3)))
    return nodos


CSS = """
.vento-pincel{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;mix-blend-mode:plus-lighter}
@supports not (mix-blend-mode:plus-lighter){.vento-pincel{mix-blend-mode:screen}}
"""

JS = r"""
(function(){
  const hex = h => { const m = /^#?([0-9a-f]{6})$/i.exec(h || ''); const n = m ? parseInt(m[1], 16) : 0xdfefff; return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  // troca as cores da textura mantendo o brilho (o núcleo claro continua claro)
  function recolorir(im, modo, cor, paleta, idx){
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0);
    if (modo === 'auto') return c;
    const d = g.getImageData(0, 0, c.width, c.height), p = d.data;
    let P = (modo === 'paleta' && paleta.length ? paleta : [cor]).map(hex);
    if (P.length > 2) { const a = idx % P.length; P = [P[a], P[(a + 1) % P.length]]; }   // cada fita pega um par de cores da paleta
    for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) { const i = (y * c.width + x) * 4, l = Math.max(p[i], p[i + 1], p[i + 2]) / 255;
      if (l < .01) continue; const k = P.length > 1 ? (x / c.width) * (P.length - 1) : 0, a = Math.floor(k), f = k - a, A = P[a], B = P[Math.min(P.length - 1, a + 1)];
      const cc = [0, 1, 2].map(j => A[j] + (B[j] - A[j]) * f), w = Math.pow(l, 2.4);   // o mais claro vira quase branco (núcleo)
      for (let j = 0; j < 3; j++) p[i + j] = Math.min(255, (cc[j] * (1 - w) + 255 * w) * l * 1.2); }
    g.putImageData(d, 0, 0); return c; }
  // Catmull-Rom: caminho suave por todos os pontos
  function suave(P, n){ if (P.length < 3) { const o = []; for (let i = 0; i <= n; i++) { const t = i / n; o.push([P[0][0] + (P[1][0] - P[0][0]) * t, P[0][1] + (P[1][1] - P[0][1]) * t]); } return o; }
    const o = [], at = i => P[Math.max(0, Math.min(P.length - 1, i))], seg = P.length - 1;
    for (let i = 0; i <= n; i++) { const u = i / n * seg, k = Math.min(seg - 1, Math.floor(u)), t = u - k, p0 = at(k - 1), p1 = at(k), p2 = at(k + 1), p3 = at(k + 2), t2 = t * t, t3 = t2 * t;
      o.push([0, 1].map(j => .5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3))); }
    return o; }
  // corrige o traço da pessoa para o jeito do vento: tira tremidas e dobras secas (curvas largas, sem bico)
  function corrigir(P, W, H, forca){
    let Q = P.map(p => [p[0] * W, p[1] * H]);
    for (let it = 0; it < forca; it++) { const R = Q.map(p => p.slice()); for (let i = 1; i < Q.length - 1; i++) for (let j = 0; j < 2; j++) R[i][j] = (Q[i - 1][j] + 2 * Q[i][j] + Q[i + 1][j]) / 4; Q = R; }
    return Q.map(p => [p[0] / W, p[1] / H]); }
  const rnd = (a, b) => a + Math.random() * (b - a);
  const RELOGIO = function(C, t){   // (11/11) relógio do vento: tempo da animação (lento) + variação (brisa alternada, quase aleatória)
    const k = 1 / Math.max(.1, +C.lento || 1), v = Math.max(0, Math.min(10, +C.variacao || 0)) / 10;
    if (C._u === undefined) { C._u = t; C._s = t * k; C._f = Math.random() * 50; return C._s; }
    const dt = Math.max(0, Math.min(100, t - C._u)); C._u = t; const s = t / 1000 + C._f;
    // 3 ondas lentas fora de fase = sopro que vem, acalma e volta sem repetir certinho
    const n = (Math.sin(s * .29) + .7 * Math.sin(s * .71 + 1.3) + .4 * Math.sin(s * 1.37 + 2.1)) / 2.1;
    C._s += dt * k * Math.max(.06, 1 + v * .92 * n); return C._s; };

  const VS = 'attribute vec2 aP;attribute vec2 aU;varying vec2 vU;void main(){vU=aU;gl_Position=vec4(aP.x*2.-1.,1.-aP.y*2.,0.,1.);}';
  // u: posição ao longo do caminho (0..1); v: atravessando a fita (0..1)
  const FS = 'precision mediump float;varying vec2 vU;uniform sampler2D uT;uniform vec3 uG;uniform vec3 uG2;uniform float uA;uniform float uBase;uniform float uFlu;uniform float uL0;' +
    'float borda(float u){return smoothstep(0.,.07,u)*(1.-smoothstep(.86,1.,u));}' +
    'vec3 raj(vec3 g){float l=(vU.x-(g.x-g.y))/g.y; if(l<0.||l>1.) return vec3(0.); return texture2D(uT,vec2(l,vU.y)).rgb*g.z;}' +
    'void main(){float b=borda(vU.x)*mix(uL0,1.,vU.x);' +                   // longe = mais apagado (ar no meio)
    'vec3 c=raj(uG)+raj(uG2);' +                                           // duas rajadas defasadas (ondas alternadas)
    'vec3 f=texture2D(uT,vec2(fract(vU.x*1.7-uFlu),vU.y)).rgb*uBase;' +    // correnteza fraca e constante deslizando pela fita
    'vec3 o=min((c+f)*b*uA,vec3(1.));gl_FragColor=vec4(o,max(o.r,max(o.g,o.b)));}';

  document.querySelectorAll('canvas.vento-pincel').forEach(cv => {
    let D; try { D = JSON.parse(cv.dataset.v); } catch (e) { return; }
    const parado = matchMedia('(prefers-reduced-motion: reduce)').matches || document.body.classList.contains('anim-nenhuma');
    const gl = cv.getContext('webgl', {premultipliedAlpha: true, alpha: true, antialias: true});
    if (!gl) return;
    let W = 0, H = 0, k = 1;
    const medir = () => { const r = cv.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1); W = cv.width = Math.max(2, Math.round(r.width * d)); H = cv.height = Math.max(2, Math.round(r.height * d)); k = W / D.ref; gl.viewport(0, 0, W, H); };
    medir();
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
    const pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return;
    gl.useProgram(pr);
    const loc = n => gl.getUniformLocation(pr, n), aP = gl.getAttribLocation(pr, 'aP'), aU = gl.getAttribLocation(pr, 'aU');
    const uG = loc('uG'), uG2 = loc('uG2'), uA = loc('uA'), uBase = loc('uBase'), uFlu = loc('uFlu');
    const uL0 = loc('uL0');
    // perspectiva: no começo do caminho (longe) a fita é pequena; vai crescendo até o tamanho cheio na ponta (perto)
    const s0 = D.prof ? 1 / (1 + D.longe * .45) : 1, esc = u => s0 + (1 - s0) * Math.pow(Math.max(0, Math.min(1, u)), 1.25);
    const T = []; let prontas = 0;
    D.texs.forEach((t, i) => { const im = new Image(); im.onload = () => { T[i] = im; if (++prontas === D.texs.length) comecar(); }; im.src = t.src; });
    let F = [];
    function montar(){
      // feixe de fitas em volta de cada caminho: abrem para os lados e curvam no jeito do vento
      F.forEach(f => { gl.deleteBuffer(f.buf); });
      F = [];
      D.trilhas.forEach((tr, ti) => {
        const base = suave(D.curva === 'reta' ? tr : corrigir(tr, W, H, tr.length > 2 ? 4 : 0), 90);
        const nF = Math.max(2, Math.round(D.n * 1.4));
        for (let j = 0; j < nF; j++) {
          const q = nF > 1 ? j / (nF - 1) - .5 : 0, s0 = j * 7.31 + ti * 3.1, R = x => (Math.sin(s0 * 12.9898 + x * 78.233) * 43758.5453) % 1;
          const ra = (a, b, x) => a + Math.abs(R(x)) * (b - a);
          const ab = ra(.03, .11, 1) * (D.esp / 5) * (q < 0 ? -1 : 1) * (.3 + Math.abs(q) * 2.4);          // abre perto da ponta
          const forte = D.curva === 'forte' ? 1.9 : D.curva === 'reta' ? 0 : 1;
          const c1 = (ra(.035, .06, 2) + q * .03) * forte * (ti % 2 ? -1 : 1), c2 = ra(.008, .025, 4) * forte, fr = ra(.7, 1.3, 5);   // S do vento (como nas imagens)
          const pts = base.map((p, i) => { const u = i / (base.length - 1), a = base[Math.max(0, i - 1)], b = base[Math.min(base.length - 1, i + 1)];
            let tx = (b[0] - a[0]) * W, ty = (b[1] - a[1]) * H; const m = Math.hypot(tx, ty) || 1; tx /= m; ty /= m;
            const o = (ab * u * u + c1 * Math.sin(Math.PI * u * fr) + c2 * Math.sin(2 * Math.PI * u * fr + j)) * H * esc(u);   // em px; longe = feixe junto
            return [p[0] * W - ty * o, p[1] * H + tx * o]; });
          const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
          const tot = L[L.length - 1] || 1, ti_ = (j + ti * 3) % T.length, im = T[ti_];
          const lw = im.height * k * ra(.75, 1.3, 6) * (D.esp / 5) * 1.05;
          const v = [];
          for (let i = 0; i < pts.length; i++) {
            const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
            let tx = b[0] - a[0], ty = b[1] - a[1]; const m = Math.hypot(tx, ty) || 1; tx /= m; ty /= m;
            const u = L[i] / tot, gros = lw * esc(i / (pts.length - 1)) * (.55 + .45 * Math.sin(Math.PI * Math.min(1, u * 1.2)));     // afina nas pontas; longe = fino
            v.push((pts[i][0] + ty * gros / 2) / W, (pts[i][1] - tx * gros / 2) / H, u, 0, (pts[i][0] - ty * gros / 2) / W, (pts[i][1] + tx * gros / 2) / H, u, 1);
          }
          const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
          F.push({buf, n: pts.length * 2, tex: ti_, vel: ra(.8, 1.25, 7), fase: Math.abs(R(8)), dur: ra(.35, .6, 9), alfa: ra(.7, 1, 10), tot});
        } });
    }
    let TX = [];
    function comecar(){
      TX = T.map((im, i) => { const c = recolorir(im, D.cores, D.cor, D.paleta, i), t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); return t; });
      montar();
      addEventListener('resize', () => { medir(); montar(); });
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);   // luz soma luz
      const t0 = performance.now(), RELOGIO0 = RELOGIO(D, t0);
      (function passo(tt){
        const ts = parado ? 0 : (RELOGIO(D, tt) - RELOGIO0) / 1000;   // tempo da animação (2 = o dobro, mais suave)
        gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
        F.forEach(f => {
          const ciclo = (D.tempo > 0 ? D.tempo : (2.4 + 22 / (D.vel + 1))) / f.vel, G = [];
          for (let r = 0; r < 2; r++) {
            let fz = ((ts / ciclo) + f.fase + r * .5) % 1; if (parado) fz = .55 + r * .25;
            if (D.prof) fz = Math.pow(fz, 1.5);                    // vindo de longe: devagar lá atrás, acelera ao chegar perto
            const comp = f.dur, cab = fz * (1 + comp);            // a cabeça da rajada anda do começo até passar da ponta
            G.push([cab, comp, Math.sin(Math.PI * fz) * 1.7]);
          }
          gl.bindBuffer(gl.ARRAY_BUFFER, f.buf);
          gl.enableVertexAttribArray(aP); gl.vertexAttribPointer(aP, 2, gl.FLOAT, false, 16, 0);
          gl.enableVertexAttribArray(aU); gl.vertexAttribPointer(aU, 2, gl.FLOAT, false, 16, 8);
          gl.bindTexture(gl.TEXTURE_2D, TX[f.tex]);
          gl.uniform3fv(uG, G[0]); gl.uniform3fv(uG2, G[1]);
          gl.uniform1f(uA, f.alfa * D.vis / 5); gl.uniform1f(uBase, .32); gl.uniform1f(uFlu, ts / ciclo * .6 + f.fase); gl.uniform1f(uL0, D.prof ? Math.max(.25, 1 - D.longe * .07) : 1);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, f.n);
        });
        if (!parado) requestAnimationFrame(passo); })(t0);
    }
  });
})();
"""
