# -*- coding: utf-8 -*-
"""RÉPLICA DE VENTO (11/11, Douglas: "clonar esse estilo de vento separado da imagem... quero igual").
Recebe a SUA imagem (sem vento) e a mesma imagem COM vento (gerada no GPT) e:
  1. alinha as duas (ECC afim: o GPT redesenha com ~1% de escala e ~10 px de deslocamento);
  2. acha o que é vento: estrutura fina e clara que é NOVA (não existe na sua), com direção bem definida
     (tensor de estrutura), fora de botões/textos/esferas, em pedaços com forma de fita;
  3. separa a imagem com vento em FUNDO (vento tirado, inpaint) + CAMADA (a luz do vento) — fundo + camada = a
     imagem do GPT (conferido: 98,9% a 99,5% igual nas 4 referências);
  4. mede o "tempo ao longo da fita" (distância por dentro do vento, a partir de baixo, de onde ele nasce);
  5. no site, a camada é desenhada por WebGL com pulsos de luz andando ao longo das fitas, ondulação leve e a
     purpurina (pontos mais claros) piscando. A média do brilho é a da imagem, então parado ela fica igual à do GPT.
Perto de botões, textos e esferas fica a SUA imagem (a do GPT tem esses itens um pouco deslocados)."""
import os, json
import numpy as np
import cv2
from vento import _cristas

def extrair(limpa, vento, elementos, caixa=None):
    """limpa e vento: BGR. Devolve tudo NO ESPAÇO DA LIMPA: va (vento alinhado), fundo (va sem o vento), camada (luz do vento),
    alfa (onde é vento, 0..1), fase (tempo ao longo da fita), M (alinhamento), cc."""
    H, W = limpa.shape[:2]
    g1 = cv2.cvtColor(limpa, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    vr = cv2.resize(vento, (W, H), interpolation=cv2.INTER_AREA) if vento.shape[:2] != (H, W) else vento
    g2 = cv2.cvtColor(vr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    M = np.eye(2, 3, dtype=np.float32)
    cc, M = cv2.findTransformECC(cv2.GaussianBlur(g1, (0, 0), 2), cv2.GaussianBlur(g2, (0, 0), 2), M, cv2.MOTION_AFFINE, (3, 200, 1e-6), None, 5)
    va = cv2.warpAffine(vr, M, (W, H), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    L1 = cv2.cvtColor(limpa, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32); L2 = cv2.cvtColor(va, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    hp = lambda L: cv2.GaussianBlur(L, (0, 0), 1.0) - cv2.GaussianBlur(L, (0, 0), 10)
    mais = hp(L2) - np.maximum(hp(L1), 0) * 1.2
    cr = np.clip(_cristas(L2), 0, 2)
    gx = cv2.Sobel(L2, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(L2, cv2.CV_32F, 0, 1, ksize=3)
    S = lambda a: cv2.GaussianBlur(a, (0, 0), 6)
    jxx, jyy, jxy = S(gx * gx * cr), S(gy * gy * cr), S(gx * gy * cr)
    coer = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (jxx + jyy + 1e-3)
    ang = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2       # direção AO LONGO da fita
    fora = np.ones((H, W), bool)
    for q in elementos:
        if q.get('ignorar') or not q.get('caixa') or q.get('tipo') in ('nuvem', 'percurso', 'vento', 'efeito', 'estrela', 'nitido'): continue
        x, y, w, h = q['caixa']; fora[max(0, int(y * H - 16)):int((y + h) * H + 16), max(0, int(x * W - 16)):int((x + w) * W + 16)] = False
    if caixa:   # só dentro da área marcada
        x, y, w, h = caixa; lim = np.zeros((H, W), bool); lim[max(0, int(y * H)):int((y + h) * H), max(0, int(x * W)):int((x + w) * W)] = True; fora &= lim
    reg = cv2.GaussianBlur(((mais > 10) & (coer > .45) & fora).astype(np.float32), (0, 0), 10)
    area = (reg > .08) & fora
    nuc = area & (mais > 4)
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(nuc.astype(np.uint8), 8)
    bom = np.zeros(n_, bool)
    for i in range(1, n_):
        if st_[i, 4] < 20: continue
        ys, xs = np.where(lab_ == i); P = np.stack([xs, ys], 1).astype(np.float32)
        sv = np.linalg.svd(P - P.mean(0), full_matrices=False)[1]
        comp = 3.46 * sv[0] / np.sqrt(len(xs)); esp = len(xs) / max(1.0, comp)
        co = float(coer[ys, xs].mean())
        bom[i] = (sv[0] > 1.8 * sv[1] and esp < 14) or co > .6
    nuc = bom[lab_]
    m = cv2.dilate(nuc.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    fundo = cv2.inpaint(va, m * 255, 7, cv2.INPAINT_TELEA)
    alfa = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5)
    camada = np.clip(va.astype(np.float32) - fundo.astype(np.float32), 0, 255) * np.clip(alfa * 1.3, 0, 1)[..., None]
    # região de troca: perto do vento a base vira o fundo da própria imagem com vento (para o vento ficar idêntico)
    # (perto de botões, textos e esferas fica a SUA imagem: a do GPT tem esses itens um pouco deslocados)
    longe = cv2.GaussianBlur(cv2.erode(fora.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 6)
    troca = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((31, 31), np.uint8)).astype(np.float32), (0, 0), 12) * 1.4, 0, 1) * longe
    # fase: distância geodésica dentro do vento, a partir de baixo (o vento nasce embaixo e sobe)
    s = 4; mk = cv2.resize(m, (W // s, H // s), interpolation=cv2.INTER_NEAREST) > 0
    mk = cv2.dilate(mk.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    fase = np.full(mk.shape, -1.0, np.float32); fr = np.zeros_like(mk)
    fr[-3:, :] = mk[-3:, :]
    ys, xs = np.where(mk)
    if len(ys):   # sementes: o ponto mais baixo de cada pedaço
        n2, l2, st2, _ = cv2.connectedComponentsWithStats(mk.astype(np.uint8), 8)
        for i in range(1, n2):
            yy, xx = np.where(l2 == i); k = np.argmax(yy); fr[yy[k], xx[k]] = True
    fase[fr] = 0; it = 0; atual = fr.copy(); vis = fr.copy()
    while atual.any() and it < 2000:
        it += 1
        viz = cv2.dilate(atual.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        novo = viz & mk & ~vis
        fase[novo] = it; vis |= novo; atual = novo
    fase[fase < 0] = 0
    fase = cv2.resize(fase * s / W, (W, H), interpolation=cv2.INTER_LINEAR)   # em "larguras de tela"
    return dict(va=va, fundo=fundo, camada=camada, alfa=alfa, troca=troca, fase=fase, ang=ang, M=M, cc=float(cc), mascara=m)


def aplicar(ventos, img, fundo, els, pasta, W, H):
    """ventos: elementos tipo vento com vento.tipo == 'replica' e vento.ref (arquivo na pasta do trabalho).
    Muda o fundo perto do vento (fundo da imagem com vento) e devolve nodos do site."""
    from analisador import escrever_imagem
    nodos = []
    for el in ventos:
        cfg = el.get("vento") or {}
        ref = os.path.join(pasta, os.path.basename(cfg.get("ref") or ""))
        if not cfg.get("ref") or not os.path.exists(ref):
            continue
        v = cv2.imread(ref, cv2.IMREAD_COLOR)
        if v is None:
            continue
        cx = el.get("caixa")
        cx = None if not cx or (cx[2] > .98 and cx[3] > .98) else cx
        R = extrair(img, v, [q for q in els if q is not el], cx)
        t = R["troca"][..., None]
        fundo[:] = np.clip(fundo.astype(np.float32) * (1 - t) + R["fundo"].astype(np.float32) * t, 0, 255).astype(np.uint8)
        cam = np.clip(R["camada"], 0, 255).astype(np.uint8)
        a = np.clip(R["alfa"] * 1.3, 0, 1)
        fase = np.clip(R["fase"] / 1.5, 0, 1)
        fb = cv2.GaussianBlur(R["fase"].astype(np.float32), (0, 0), 6)
        gxf = cv2.Sobel(fb, cv2.CV_32F, 1, 0, ksize=5); gyf = cv2.Sobel(fb, cv2.CV_32F, 0, 1, ksize=5)
        ca, sa = np.cos(R["ang"]), np.sin(R["ang"])
        sg = np.sign(ca * gxf + sa * gyf); sg[np.abs(ca * gxf + sa * gyf) < 1e-6] = 0
        sg = np.where(sg == 0, np.where(sa > 0, -1.0, 1.0), sg)          # sem fase: aponta para cima
        ca, sa = ca * sg, sa * sg
        aux = np.dstack([(ca * .5 + .5) * 255, (sa * .5 + .5) * 255, fase * 255, a * 255]).astype(np.uint8)  # BGRA: B=cos G=sin R=fase A=alfa
        arq_c = "assets/vento_rep_%s.png" % el["id"]; arq_a = "assets/vento_aux_%s.png" % el["id"]
        escrever_imagem(os.path.join(pasta, arq_c), cam); escrever_imagem(os.path.join(pasta, arq_a), aux)
        el["replica_info"] = dict(alinhamento=round(R["cc"], 3), area=round(float((R["mascara"] > 0).mean()), 4))
        c = dict(vel=float(cfg.get("forca") or 5), pulso=float(cfg.get("opacidade") or 5), onda=float(cfg.get("largura") or 5), pisca=float(cfg.get("quantidade") or 5), lento=float(cfg.get("lento") or 1), variacao=float(cfg.get("variacao") or 0))
        nodos.append((float(el.get("camada") or 1) + 0.45,
                      '<canvas class="vento-rep" aria-hidden="true" data-cam="%s" data-aux="%s" data-cfg=\'%s\' style="z-index:%d"></canvas>' % (
                          arq_c, arq_a, json.dumps(c), (2 * int(el["camada"]) + 1) if el.get("camada") else 3)))
    return nodos


CSS = """
.vento-rep{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;mix-blend-mode:plus-lighter}
@supports not (mix-blend-mode:plus-lighter){.vento-rep{mix-blend-mode:screen}}
.vento-rep.parado{opacity:1}
"""

JS = r"""
(function(){
  document.querySelectorAll('canvas.vento-rep').forEach(cv => {
    const C = JSON.parse(cv.dataset.cfg || '{}'), gl = cv.getContext('webgl', {premultipliedAlpha: false, alpha: true});
    const imC = new Image(), imA = new Image(); let prontas = 0;
    const parado = matchMedia('(prefers-reduced-motion: reduce)').matches || document.body.classList.contains('anim-nenhuma');
    const semGL = () => { // sem WebGL: mostra a camada parada (fica igual à imagem do GPT)
      const im = document.createElement('img'); im.src = cv.dataset.cam; im.className = 'vento-rep'; im.alt = ''; cv.replaceWith(im); };
    if (!gl) { semGL(); return; }
    const vs = 'attribute vec2 p;varying vec2 uv;void main(){uv=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p,0.,1.);}';
    const fs = `precision mediump float;varying vec2 uv;uniform sampler2D cam,aux;uniform float t,vel,pulso,onda,pisca;uniform vec2 res;
      float h(vec2 q){return fract(sin(dot(q,vec2(127.1,311.7)))*43758.5453);}
      vec3 pega(vec2 q){vec4 x=texture2D(aux,q);return texture2D(cam,q).rgb*step(.004,x.a);}
      void main(){
        vec4 x=texture2D(aux,uv); float a=x.a;
        vec2 dir=vec2(x.b*2.-1.,x.g*2.-1.); dir.y*=res.x/res.y; float f=x.r*1.5;
        // 1) FLUXO: o desenho da fita desliza ao longo dela (duas fases cruzadas, sem pulo)
        float vv=.35+vel*.09, L=.018+onda*.0035;
        float p1=fract(t*vv), p2=fract(t*vv+.5), w1=1.-abs(2.*p1-1.);
        vec2 per=vec2(-dir.y,dir.x);
        float on=sin(f*30.-t*1.7)*.0012*onda/5.;
        vec3 c=pega(uv-dir*(p1-.5)*L+per*on)*w1+pega(uv-dir*(p2-.5)*L+per*on)*(1.-w1);
        // 2) ONDAS: frentes de vento chegam uma atrás da outra, de onde ele nasce até a ponta
        float k=pulso/5.;
        float onda1=pow(.5+.5*sin(6.2832*(f*2.4-t*(.18+vel*.035))),2.);
        float onda2=pow(.5+.5*sin(6.2832*(f*5.3-t*(.31+vel*.05))+1.7),3.);
        float m=mix(1.,.22+1.5*onda1+.55*onda2,k);
        // 3) purpurina: os pontos mais claros piscam, cada grãozinho no seu tempo
        float l=max(c.r,max(c.g,c.b)); vec2 cel=floor(uv*res/3.);
        float tw=.5+.5*sin(t*(2.+h(cel)*4.)+h(cel+7.)*40.);
        m*=mix(1.,.3+1.4*tw,smoothstep(.55,.9,l)*pisca/5.);
        gl_FragColor=vec4(c*m,1.);
      }`;
    const sh = (tp, s) => { const o = gl.createShader(tp); gl.shaderSource(o, s); gl.compileShader(o); return o; };
    const pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { semGL(); return; }
    gl.useProgram(pr);
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1,1,-1,-1,1,1,1]), gl.STATIC_DRAW);
    const lp = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 2, gl.FLOAT, false, 0, 0);
    const U = n => gl.getUniformLocation(pr, n);
    const tex = (im, un) => { const tx = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + un); gl.bindTexture(gl.TEXTURE_2D, tx);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); };
    const medir = () => { const r = cv.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1);
      cv.width = Math.max(2, Math.round(r.width * d)); cv.height = Math.max(2, Math.round(r.height * d)); gl.viewport(0, 0, cv.width, cv.height); };
    const inicio = () => { tex(imC, 0); tex(imA, 1); gl.uniform1i(U('cam'), 0); gl.uniform1i(U('aux'), 1);
      gl.uniform1f(U('vel'), +C.vel || 5); gl.uniform1f(U('pulso'), parado ? 0 : (+C.pulso || 5)); gl.uniform1f(U('onda'), parado ? 0 : (+C.onda || 5)); gl.uniform1f(U('pisca'), parado ? 0 : (+C.pisca || 5));
      medir(); addEventListener('resize', medir); const t0 = performance.now(), RELOGIO = function(C, t){   // (11/11) relógio do vento: tempo da animação (lento) + variação (brisa alternada, quase aleatória)
    const k = 1 / Math.max(.1, +C.lento || 1), v = Math.max(0, Math.min(10, +C.variacao || 0)) / 10;
    if (C._u === undefined) { C._u = t; C._s = t * k; C._f = Math.random() * 50; return C._s; }
    const dt = Math.max(0, Math.min(100, t - C._u)); C._u = t; const s = t / 1000 + C._f;
    // 3 ondas lentas fora de fase = sopro que vem, acalma e volta sem repetir certinho
    const n = (Math.sin(s * .29) + .7 * Math.sin(s * .71 + 1.3) + .4 * Math.sin(s * 1.37 + 2.1)) / 2.1;
    C._s += dt * k * Math.max(.06, 1 + v * .92 * n); return C._s; }, R0 = RELOGIO(C, t0);
      (function q(tt){ gl.uniform1f(U('t'), (RELOGIO(C, tt) - R0) / 1000); gl.uniform2f(U('res'), cv.width, cv.height); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); if (!parado) requestAnimationFrame(q); })(t0); };
    const ok = () => { if (++prontas === 2) inicio(); };
    imC.onload = ok; imA.onload = ok; imC.onerror = imA.onerror = semGL; imC.src = cv.dataset.cam; imA.src = cv.dataset.aux;
  });
})();
"""
