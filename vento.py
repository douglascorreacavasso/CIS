# -*- coding: utf-8 -*-
"""VENTO (10/11 21:25, pedido do Douglas): "efeito de vento normal, vento cósmico 3D, ventos com leves tons e
sentidos direcionados". Um canvas por área marcada, por cima da imagem (screen), sem mexer no desenho:
  normal   — fios de ar finos e compridos, ondulando, na direção escolhida;
  cosmico  — poeira em perspectiva: nasce pequena perto de um ponto de fuga e vem crescendo/acelerando (3D);
  rajada   — como o normal, mas a força vai e volta (rajadas);
  espiral  — redemoinho leve em volta do centro da área;
  eterea / espirais / nevoa / asas — (11/11) FITAS de vento (curvas Bézier com halo, núcleo e purpurina andando nelas);
  brisa    — (10/11 21:07, Douglas) sutil: poeira macia, às vezes uma folhinha girando, vindo de LONGE pelo caminho
             (ou de baixo, subindo) e abrindo/crescendo até passar "na cara" de quem olha;
  magico   — (10/11 20:35, Douglas) partículas leves de purpurina, em MASSA, indo para a direção (ou seguindo um
             percurso ligado), com profundidade 3D: as de perto são maiores, mais rápidas e desfocadas; as de longe
             pequenas e lentas; todas piscam de leve (brilho de purpurina).
Com percurso ligado (seguir percurso) todos os tipos andam pelo caminho desenhado; "vem de longe" (prof) faz a
profundidade: pequeno e junto no começo do caminho, grande e aberto no fim.
"tons leves": cada fio tem um tom um pouco diferente em volta da cor base."""
import json, html

PADRAO = dict(tipo="normal", direcao=0, forca=5, quantidade=5, opacidade=4, cor="#dfefff", tons=True)


def aplicar(els, W, H, caminhos=None):
    nodos = []
    caminhos = caminhos or {}
    for el in els:
        if el.get("tipo") != "vento" or el.get("ignorar"):
            continue
        uv = el.get("vento") or {}
        cfg = dict(PADRAO, **uv)
        if cfg.get("tipo") == "brisa" and "direcao" not in uv:
            cfg["direcao"] = -90          # brisa sem percurso: nasce embaixo (longe) e sobe
        x, y, w, h = el["caixa"]
        c = caminhos.get(el.get("percurso_id") or "")
        if c is not None and len(c.get("pontos") or []) >= 2:
            # segue o percurso: o canvas cobre o caminho todo (com folga para o "espalhar") e leva os pontos nele
            pts = [[float(a), float(b)] for a, b in c["pontos"]]
            fol = 0.05 + 0.025 * float(cfg.get("largura") or 5)   # folga: a brisa abre perto do fim
            x0 = max(0.0, min(p[0] for p in pts) - fol); y0 = max(0.0, min(p[1] for p in pts) - fol * W / H)
            x1 = min(1.0, max(p[0] for p in pts) + fol); y1 = min(1.0, max(p[1] for p in pts) + fol * W / H)
            x, y, w, h = x0, y0, max(0.01, x1 - x0), max(0.01, y1 - y0)
            cfg["trilha"] = [[(a - x) / w, (b - y) / h] for a, b in pts]
            cfg["fechado"] = bool(c.get("fechado"))
            cfg["asp"] = (w * W) / max(1.0, h * H)
        if "lado_v" not in cfg:
            cx_ = x + w / 2
            cfg["lado_v"] = "ambos" if w > 0.6 else ("esquerda" if cx_ < 0.5 else "direita")
        if "prof" not in uv:   # profundidade padrão: brisa sempre; outros só num caminho aberto (num círculo não há "longe")
            cfg["prof"] = cfg.get("tipo") == "brisa" or ("trilha" in cfg and not cfg.get("fechado"))
        nodos.append((float(el.get("camada") or 1) + 0.4, (
            '<canvas class="vento-fx" aria-hidden="true" data-tipo="%s" data-vento="%s" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;z-index:%d"></canvas>') % (
            html.escape(str(cfg.get("tipo") or "normal"), quote=True), html.escape(json.dumps(cfg), quote=True), x * 100, y * 100, w * 100, h * 100, (2 * int(el["camada"]) + 1) if el.get("camada") else 3)))
    return nodos


CSS = """
.vento-fx{position:absolute;pointer-events:none;mix-blend-mode:screen}
.vento-fx[data-tipo="magico"]{mix-blend-mode:normal}
@media (prefers-reduced-motion:reduce){.vento-fx{display:none}}
"""

JS = r"""
(function(){
  // (11/11) tempo da animação: 1 = normal, 2 = leva o dobro do tempo (mais suave e delicado), 0,5 = mais rápido
  const RELOGIO = function(C, t){   // (11/11) relógio do vento: tempo da animação (lento) + variação (brisa alternada, quase aleatória)
    const k = 1 / Math.max(.1, +C.lento || 1), v = Math.max(0, Math.min(10, +C.variacao || 0)) / 10;
    if (C._u === undefined) { C._u = t; C._s = t * k; C._f = Math.random() * 50; return C._s; }
    const dt = Math.max(0, Math.min(100, t - C._u)); C._u = t; const s = t / 1000 + C._f;
    // 3 ondas lentas fora de fase = sopro que vem, acalma e volta sem repetir certinho
    const n = (Math.sin(s * .29) + .7 * Math.sin(s * .71 + 1.3) + .4 * Math.sin(s * 1.37 + 2.1)) / 2.1;
    C._s += dt * k * Math.max(.06, 1 + v * .92 * n); return C._s; };
  const hex = h => { const m = /^#?([0-9a-f]{6})$/i.exec(h || ''); const n = m ? parseInt(m[1], 16) : 0xdfefff; return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  const tom = (c, on) => { if (!on) return c; const j = () => (Math.random() - .5) * 46; return c.map(v => Math.max(0, Math.min(255, Math.round(v + j())))); };


  // trilha (percurso ligado): curva suave Catmull-Rom amostrada por comprimento; em(u) -> [x, y, normal x, normal y]
  function trilha(C){
    if (!(Array.isArray(C.trilha) && C.trilha.length >= 2)) return null;
      const P = C.trilha, n = P.length, fe = !!C.fechado, asp = +C.asp || 1, at = i => fe ? P[(i % n + n) % n] : P[Math.max(0, Math.min(n - 1, i))];
      const xs = [], ys = [], L = [0]; const segs = fe ? n : n - 1;
      for (let i = 0; i < segs; i++) { const p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2);
        for (let k = 0; k < 24; k++) { const t = k / 24, t2 = t * t, t3 = t2 * t;
          xs.push(.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3));
          ys.push(.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)); } }
      const ul = fe ? P[0] : P[n - 1]; xs.push(ul[0]); ys.push(ul[1]);
      for (let i = 1; i < xs.length; i++) L.push(L[i - 1] + Math.hypot((xs[i] - xs[i - 1]) * asp, ys[i] - ys[i - 1]));
      const tot = L[L.length - 1] || 1;
      return {fe, tot, asp, em(u){ u = fe ? ((u % 1) + 1) % 1 : Math.max(0, Math.min(1, u)); const alvo = u * tot; let a = 0, b = L.length - 1;
        while (b - a > 1) { const m = (a + b) >> 1; if (L[m] < alvo) a = m; else b = m; }
        const f = (alvo - L[a]) / Math.max(1e-9, L[b] - L[a]), x = xs[a] + (xs[b] - xs[a]) * f, y = ys[a] + (ys[b] - ys[a]) * f;
        let tx = (xs[b] - xs[a]) * asp, ty = ys[b] - ys[a]; const m_ = Math.hypot(tx, ty) || 1; tx /= m_; ty /= m_; return [x, y, -ty / asp, tx]; }};
    
  }

  // ---- BRISA (10/11 21:07, Douglas): sutil, vem de LONGE pelo caminho e chega "na cara" de quem olha ----
  // poucas partículas: poeira macia, às vezes uma folhinha girando, às vezes um brilho. No começo do caminho
  // elas são minúsculas, juntas e lentas; andando, crescem, abrem para os lados e aceleram (perspectiva).
  function brisa(cv, C){
    const g = cv.getContext('2d'), base = hex(C.cor), F = +C.forca || 5, Q = +C.quantidade || 5, OP = (+C.opacidade || 4) / 10;
    const ESP = (+C.largura || 5) / 10, FOL = C.folhas === undefined ? 1 : +C.folhas, PROF = !!C.prof;
    const ang = (C.direcao === undefined ? -90 : +C.direcao) * Math.PI / 180, dx = Math.cos(ang), dy = Math.sin(ang);
    let W = 0, H = 0, d = 1;
    const medir = () => { const r = cv.getBoundingClientRect(); d = Math.min(2, devicePixelRatio || 1); W = cv.width = Math.max(2, Math.round(r.width * d)); H = cv.height = Math.max(2, Math.round(r.height * d)); };
    medir(); addEventListener('resize', medir);
    // sem percurso: caminho reto atravessando a área no sentido da direção (padrão: de baixo, subindo)
    const T = trilha(C) || trilha({trilha: [[.5 - dx * .55, .5 - dy * .55], [.5 + dx * .55, .5 + dy * .55]], asp: (W / Math.max(1, H)) || 1});
    const poeira = (() => { const S = 48, s = document.createElement('canvas'); s.width = s.height = S; const q = s.getContext('2d'), c = base;
      const gr = q.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2); gr.addColorStop(0, `rgba(${c[0]},${c[1]},${c[2]},.9)`);
      gr.addColorStop(.35, `rgba(${c[0]},${c[1]},${c[2]},.35)`); gr.addColorStop(1, `rgba(${c[0]},${c[1]},${c[2]},0)`); q.fillStyle = gr; q.fillRect(0, 0, S, S); return s; })();
    const corFolha = () => { const v = [[96, 130, 70], [140, 120, 60], [170, 110, 70], [110, 90, 120], [80, 110, 95]][(Math.random() * 5) | 0];
      return v.map((x, i) => Math.round(x * .7 + base[i] * .3)); };   // folha escura, puxada um pouco para a cor do vento
    const N = Math.max(1, Math.round(.6 * Math.pow(Q, 1.7)));   // 1 = uma ou outra partícula; 10 = ~30
    let nFolhas = 0;
    const novo = (ini, kk) => { const r = Math.random(), k = kk || (r < .08 ? 'brilho' : 'poeira');
      const p = {k, u: ini ? Math.random() : -Math.random() * .15, vel: .6 + Math.random() * .8, lado: (Math.random() + Math.random() - 1), lado2: Math.random() - .5,
        ph: Math.random() * 6.28, giro: (Math.random() - .5) * 7, rot: Math.random() * 6.28, tam: .6 + Math.random() * .9, zj: (Math.random() - .5) * .25};
      if (k === 'folha') { p.c = corFolha(); p.tam *= 1.4; } return p; };
    const P = []; for (let i = 0; i < N; i++) P.push(novo(true));
    for (let i = 0; i < FOL; i++) P.push(Object.assign(novo(true, 'folha'), {u: Math.random() - (i ? i * .35 : 0)}));   // folhas: quantas você pediu, espaçadas
    let t0 = RELOGIO(C, performance.now());
    (function passo(t){ t = RELOGIO(C, t); const dt = Math.min(.05, (t - t0) / 1000); t0 = t; g.clearRect(0, 0, W, H); const ts = t / 1000;
      for (let i = 0; i < P.length; i++) { const p = P[i];
        // profundidade: z vai de longe (0.05) a perto (1) ao longo do caminho; perto anda mais rápido
        const zU = PROF ? Math.max(.04, Math.min(1.1, .05 + Math.max(0, p.u) * .95 + p.zj * .3)) : .55 + p.zj;
        p.u += dt * (.025 + F * .012) * p.vel * (PROF ? (.35 + 1.6 * zU * zU) : 1) * ritmo(Math.max(0, p.u), C.ritmo) / Math.max(.3, T.tot);
        if (p.u > 1.02 || (T.fe && p.u > 1)) { P[i] = Object.assign(novo(false, p.k === 'folha' ? 'folha' : null), p.k === 'folha' ? {u: -Math.random() * 1.2} : {}); continue; }
        if (p.u < 0) continue;
        const z = zU, [x, y, nx, ny] = T.em(p.u);
        // abre para os lados conforme chega perto (como um cone de ar vindo de longe)
        const abre = (PROF ? (.04 + .9 * z * z) : .3) * ESP * .45, bal = Math.sin(ts * (.7 + p.vel * .4) + p.ph) * .012 * (1 + 2 * z);
        const of = p.lado * abre + bal, X = (x + nx * of) * W, Y = (y + ny * of * T.asp) * H + Math.sin(ts * 1.3 + p.ph * 2) * 2 * d * z;
        const ent = Math.min(1, p.u / .12), sai = Math.min(1, (1.02 - p.u) / .18);      // aparece longe; some ao passar "na cara"
        const a = Math.min(1, OP * 1.7 * ent * sai * (.45 + .55 * Math.min(1, z * 1.3)));
        if (a <= .005) continue;
        if (p.k === 'folha') { const R = (2.5 + 18 * z * z) * d * p.tam; p.rot += p.giro * dt * (.4 + z);
          g.save(); g.translate(X, Y); g.rotate(p.rot); g.scale(1, .25 + .75 * Math.abs(Math.cos(ts * 2.2 + p.ph)));   // vira no ar
          g.globalAlpha = Math.min(1, a * 1.1); g.fillStyle = `rgb(${p.c[0]},${p.c[1]},${p.c[2]})`;
          g.beginPath(); g.moveTo(-R, 0); g.quadraticCurveTo(0, -R * .55, R, 0); g.quadraticCurveTo(0, R * .55, -R, 0); g.fill();
          g.globalAlpha = Math.min(1, a * .5); g.strokeStyle = `rgba(255,240,200,.6)`; g.lineWidth = Math.max(.5, R * .06); g.beginPath(); g.moveTo(-R * .9, 0); g.lineTo(R * .9, 0); g.stroke();
          g.restore(); continue; }
        const R = (p.k === 'brilho' ? 1.6 : 1) * (2 + 11 * z * z) * d * p.tam;
        g.globalCompositeOperation = 'lighter'; g.globalAlpha = Math.min(1, a * (z > .85 ? .5 : .85));   // bem perto: desfocada
        g.drawImage(poeira, X - R, Y - R, R * 2, R * 2);
        if (p.k === 'brilho') { const pis = Math.pow(.5 + .5 * Math.sin(ts * 4 + p.ph), 4); g.globalAlpha = Math.min(1, a * pis); g.drawImage(poeira, X - R * .5, Y - R * .5, R, R); }
        g.globalCompositeOperation = 'source-over';
      }
      g.globalAlpha = 1; requestAnimationFrame(passo); })(performance.now());
  }

  // ---- fios de ar (normal / rajada / cósmico) SEGUINDO o percurso desenhado, com profundidade opcional ----
  function fiosNaTrilha(cv, C){
    const g = cv.getContext('2d'), base = hex(C.cor), F = +C.forca || 5, Q = +C.quantidade || 5, OP = (+C.opacidade || 4) / 10, ESP = (+C.largura || 5) / 10, PROF = !!C.prof;
    let W = 0, H = 0, d = 1; const T = trilha(C);
    const medir = () => { const r = cv.getBoundingClientRect(); d = Math.min(2, devicePixelRatio || 1); W = cv.width = Math.max(2, Math.round(r.width * d)); H = cv.height = Math.max(2, Math.round(r.height * d)); };
    medir(); addEventListener('resize', medir);
    const N = Math.round(10 * Q), novo = ini => ({u: ini ? Math.random() : -Math.random() * .2, c: tom(base, C.tons !== false), lado: Math.random() * 2 - 1, vel: .6 + Math.random() * .8, ph: Math.random() * 6.28, L: (.04 + Math.random() * .08) * (.5 + F / 10), w: .6 + Math.random()});
    const P = []; for (let i = 0; i < N; i++) P.push(novo(true)); let t0 = RELOGIO(C, performance.now());
    (function passo(t){ t = RELOGIO(C, t); const dt = Math.min(.05, (t - t0) / 1000); t0 = t; g.clearRect(0, 0, W, H); g.lineCap = 'round'; const ts = t / 1000;
      const raj = C.tipo === 'rajada' ? .35 + .65 * Math.pow(.5 + .5 * Math.sin(ts * .9) * Math.sin(ts * .37 + 1), 2) : 1;
      P.forEach((p, i) => { const z = PROF ? Math.max(.05, Math.min(1, .05 + Math.max(0, p.u) * .95)) : .6;
        p.u += dt * (.04 + F * .02) * p.vel * raj * (PROF ? .4 + 1.4 * z : 1) / Math.max(.3, T.tot);
        if (p.u > 1.05) { P[i] = novo(false); return; } if (p.u < 0) return;
        const off = p.lado * (PROF ? .03 + .3 * z * z : .12) * ESP, a = OP * Math.min(1, p.u / .1) * Math.min(1, (1.05 - p.u) / .2) * (.4 + .6 * z);
        const L = p.L * (PROF ? .4 + 1.2 * z : 1), n = 10; g.strokeStyle = `rgba(${p.c[0]},${p.c[1]},${p.c[2]},${a})`; g.lineWidth = p.w * d * (PROF ? .5 + 2 * z : 1); g.beginPath();
        for (let k = 0; k <= n; k++) { const uu = p.u - L * k / n, [x, y, nx, ny] = T.em(Math.max(0, uu)), o = off + Math.sin(p.ph + ts * 1.1 + k * .3) * .004;
          const X = (x + nx * o) * W, Y = (y + ny * o * T.asp) * H; k ? g.lineTo(X, Y) : g.moveTo(X, Y); }
        g.globalAlpha = 1; g.stroke(); });
      requestAnimationFrame(passo); })(performance.now());
  }
  // ---- MÁGICO: purpurina em massa com profundidade (perto = grande/rápida/desfocada, longe = pequena/lenta) ----
  function magico(cv, C){
    const g = cv.getContext('2d'), cor = (C.cor && C.cor.toLowerCase() !== '#dfefff') ? C.cor : '#ffd37a', base = hex(cor);
    const F = +C.forca || 5, Q = +C.quantidade || 5, OP = (+C.opacidade || 4) / 10, ESP = (+C.largura || 5) / 10;
    const ang = (+C.direcao || 0) * Math.PI / 180, dx = Math.cos(ang), dy = Math.sin(ang);
    let W = 0, H = 0, d = 1;
    const medir = () => { const r = cv.getBoundingClientRect(); d = Math.min(2, devicePixelRatio || 1); W = cv.width = Math.max(2, Math.round(r.width * d)); H = cv.height = Math.max(2, Math.round(r.height * d)); };
    medir(); addEventListener('resize', medir);
    // sprites de brilho prontos (um por tom): miolo quase branco + halo da cor
    const tons = [];
    for (let k = 0; k < 6; k++) { const c = tom(base, C.tons !== false), S = 64, s = document.createElement('canvas'); s.width = s.height = S;
      const q = s.getContext('2d'), gr = q.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2), mi = c.map(v => Math.round(v + (255 - v) * .75));
      gr.addColorStop(0, `rgba(${mi[0]},${mi[1]},${mi[2]},1)`); gr.addColorStop(.12, `rgba(${mi[0]},${mi[1]},${mi[2]},.95)`); gr.addColorStop(.25, `rgba(${c[0]},${c[1]},${c[2]},.8)`);
      gr.addColorStop(.45, `rgba(${c[0]},${c[1]},${c[2]},.22)`); gr.addColorStop(1, `rgba(${c[0]},${c[1]},${c[2]},0)`);
      q.fillStyle = gr; q.fillRect(0, 0, S, S); tons.push(s); }
    const T = trilha(C);
    const N = Math.round(90 * Q * (T ? 1.2 : 1));
    const novo = ini => { const z = Math.pow(Math.random(), 1.7);      // (com 'vem de longe' o z segue o caminho) mais partículas longe, poucas bem perto (como na foto)
      const p = {z, sp: tons[(Math.random() * tons.length) | 0], fr: 1.5 + Math.random() * 5, ph: Math.random() * 6.28, vida: 0, max: 2.5 + Math.random() * 4};
      if (T) { p.u = ini ? Math.random() : (T.fe ? Math.random() : Math.random() * .08); p.o = (Math.random() + Math.random() + Math.random() - 1.5) * .09 * ESP * (1 + z);
        p.o2 = (Math.random() - .5) * .02; }
      else { const s = Math.random(); if (ini) { p.x = Math.random(); p.y = Math.random(); }
        else if (Math.abs(dx) > Math.abs(dy)) { p.x = dx > 0 ? -.05 : 1.05; p.y = s; } else { p.y = dy > 0 ? -.05 : 1.05; p.x = s; } }
      return p; };
    const P = []; for (let i = 0; i < N; i++) P.push(novo(true));
    let t0 = RELOGIO(C, performance.now());
    (function passo(t){ t = RELOGIO(C, t); const dt = Math.min(.05, (t - t0) / 1000); t0 = t; g.clearRect(0, 0, W, H); g.globalCompositeOperation = 'lighter';
      const ts = t / 1000, v = .035 + F * .022;
      for (let i = 0; i < P.length; i++) { let p = P[i]; p.vida += dt;
        if (T && C.prof) p.z = Math.max(.03, Math.min(1, .04 + Math.max(0, p.u) * .96 + (p.ph - 3.14) * .03));   // vem de longe e chega perto
        const vz = v * (.35 + 1.3 * p.z);                          // paralaxe: perto anda mais rápido
        let X, Y, vx, vy;
        if (T) { p.u += vz * dt / Math.max(.2, T.tot) * .9;
          if (!T.fe && p.u > 1.02) { P[i] = novo(false); continue; }
          const [x, y, nx, ny] = T.em(p.u), on = p.o * (C.prof ? (.15 + 1.6 * p.z) : 1) + Math.sin(ts * .9 + p.ph) * .012 * ESP + p.o2 * Math.sin(ts * 2.1 + p.ph * 3);
          X = x + nx * on; Y = y + ny * on * T.asp; vx = -ny; vy = nx; }
        else { // fluxo em massa na direção, com leve redemoinho (ondas de ar) que muda com o tempo
          const cu = Math.sin(p.y * 5.2 + ts * .55 + p.z * 2) * .55 + Math.sin(p.x * 3.1 - ts * .4) * .35;
          vx = dx - dy * cu * .45; vy = dy + dx * cu * .45;
          p.x += vx * vz * dt; p.y += vy * vz * dt * (W / Math.max(1, H));
          if (p.x < -.1 || p.x > 1.1 || p.y < -.1 || p.y > 1.1) { P[i] = novo(false); continue; } X = p.x; Y = p.y; }
        const ent = Math.min(1, p.vida / .8), pis = .45 + .55 * Math.pow(.5 + .5 * Math.sin(ts * p.fr + p.ph), 3);
        const a = OP * ent * (.55 + .45 * p.z) * pis * 2.2, R = (3 + 13 * p.z * p.z) * d * (.8 + .4 * pis);
        const px = X * W, py = Y * H;
        if (p.z > .85) g.globalAlpha = Math.min(1, a * .45);          // bem perto: grande e desfocada (bokeh)
        else g.globalAlpha = Math.min(1, a);
        g.drawImage(p.sp, px - R, py - R, R * 2, R * 2);
        if (p.z > .45 && p.z <= .85) { // rastro curto das do meio/perto (sensação de velocidade)
          const m = Math.hypot(vx, vy) || 1, ex = vx / m, ey = vy / m;
          for (let k = 1; k <= 3; k++) { g.globalAlpha = Math.min(1, a * (.5 - k * .12)); const rr = R * (1 - k * .18);
            g.drawImage(p.sp, px - ex * R * .7 * k - rr, py - ey * R * .7 * k - rr, rr * 2, rr * 2); } }
        if (pis > .975 && p.z > .3 && p.z <= .85) { g.globalAlpha = Math.min(1, a * .9); g.strokeStyle = '#fff8e0'; g.lineWidth = Math.max(.6, d * .6);
          const s = R * 1.3; g.beginPath(); g.moveTo(px - s, py); g.lineTo(px + s, py); g.moveTo(px, py - s); g.lineTo(px, py + s); g.stroke(); }  // cintilada
        if (!T && p.vida > p.max * 3) P[i] = novo(false);
      }
      g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; requestAnimationFrame(passo); })(performance.now());
  }

  // ---- FITAS DE VENTO (11/11, Douglas + guia do Gemini): 4 estilos no mesmo motor ----
  //   eterea   — Brisa Etérea do Horizonte: fitas suaves azul/lilás subindo pelas laterais (a mais discreta)
  //   espirais — Correntes Espirais Luminosas: filamentos finos, brilhantes, com redemoinhos nas pontas e faíscas
  //   nevoa    — Névoa de Seda Astral: véus largos e transparentes ondulando, quase sem brilho concentrado
  //   asas     — Asas de Vento Cósmico: dois fluxos que se abrem do centro de baixo (mar) em V, azul→violeta→rosa→dourado
  // Cada fita é uma curva Bézier cúbica que ondula devagar; é desenhada em até 3 passadas (halo largo, faixa colorida,
  // núcleo fino) com brilho aditivo. Pulsos de luz e purpurina espaçada andam AO LONGO da fita (não soltos na tela).
  // Com percurso ligado, as fitas acompanham o caminho desenhado (o começo do caminho = de onde o vento nasce).
  const FITAS = {
    eterea:   {fil: 6,  part: 34,  halo: 18, brilho: .57, vel: .55, giro: 0, cores: [[150, 220, 255], [190, 160, 255], [235, 225, 255]], nucleo: .7, banda: 0},
    espirais: {fil: 14, part: 115, halo: 11, brilho: .92, vel: 1.25, giro: 1, cores: [[120, 230, 255], [255, 120, 230], [255, 210, 120], [255, 255, 255], [170, 140, 255]], nucleo: 1, banda: 0},
    nevoa:    {fil: 7,  part: 28,  halo: 43, brilho: .39, vel: .3, giro: 0, cores: [[170, 180, 255], [210, 170, 255], [160, 210, 255]], nucleo: 0, banda: 1},
    asas:     {fil: 12, part: 95,  halo: 25, brilho: 1, vel: .8, giro: 0, cores: 'asas', nucleo: 1, banda: 0},
  };
  const corAsas = u => { const P = [[110, 170, 255], [160, 120, 255], [255, 120, 200], [255, 205, 120]], x = Math.max(0, Math.min(.999, u)) * (P.length - 1), i = x | 0, f = x - i;
    return P[i].map((v, k) => Math.round(v + (P[i + 1][k] - v) * f)); };
  const bez = (a, b, c, d, t) => { const m = 1 - t; return m * m * m * a + 3 * m * m * t * b + 3 * m * t * t * c + t * t * t * d; };
  // velocidade "acelera numa parte e depois vem suave": rápido perto de 30% do caminho, lento no fim
  const ritmo = (u, modo) => modo === 'constante' ? 1 : .45 + 1.6 * Math.exp(-Math.pow((u - .3) / .17, 2));
  function fitas(cv, C){
    const g = cv.getContext('2d'), P = FITAS[C.tipo] || FITAS.eterea;
    const F = +C.forca || 5, Q = +C.quantidade || 5, OP = (+C.opacidade || 5) / 5, ESP = (+C.largura || 5) / 5, PROF = !!C.prof;
    const corUs = C.cor && C.cor.toLowerCase() !== '#dfefff' ? hex(C.cor) : null;
    let W = 0, H = 0, d = 1, k = 1;
    const off = document.createElement('canvas'), go = off.getContext('2d');   // névoa: meia resolução = desfoque natural barato
    const medir = () => { const r = cv.getBoundingClientRect(); d = Math.min(2, devicePixelRatio || 1);
      W = cv.width = Math.max(2, Math.round(r.width * d)); H = cv.height = Math.max(2, Math.round(r.height * d));
      const pw = (cv.parentElement && cv.parentElement.clientWidth) || r.width; k = pw * d / 900;   // larguras do guia são p/ 900 px
      off.width = Math.max(2, W >> 2); off.height = Math.max(2, H >> 2); };
    medir(); addEventListener('resize', medir);
    const T = trilha(C);
    const rnd = (a, b) => a + Math.random() * (b - a);
    // ---- monta as fitas ----
    const nFil = Math.max(1, Math.round(P.fil * Q / 5)), L = [];
    const lados = C.lado_v === 'esquerda' ? [-1] : C.lado_v === 'direita' ? [1] : [-1, 1];
    const corDe = (j, n) => corUs ? tom(corUs, true) : (P.cores === 'asas' ? null : P.cores[j % P.cores.length]);
    if (T) {   // seguindo o percurso: feixe de fitas em volta do caminho
      for (let j = 0; j < nFil; j++) L.push({o: (j / Math.max(1, nFil - 1) - .5) * 2, c: corDe(j), w: rnd(.6, 1.4), ph: rnd(0, 6.28), v: rnd(.7, 1.3), amp: rnd(.4, 1)});
    } else for (const s of lados) for (let j = 0; j < nFil; j++) {
      const q = j / Math.max(1, nFil - 1), base = {s, c: corDe(j), w: rnd(.6, 1.4), ph: rnd(0, 6.28), v: rnd(.7, 1.3), amp: rnd(.4, 1)};
      const X = x => s < 0 ? x : 1 - x;    // espelha o lado direito
      if (C.tipo === 'asas') {   // nasce no centro de baixo e se abre em V para as bordas
        const a = q * .32;
        L.push(Object.assign(base, {p: [[.5, .995], [X(.42 - a * .1 + rnd(-.03, .03)), .975], [X(.2 - a * .25 + rnd(-.04, .04)), .93 - a * .3 + rnd(-.03, .03)], [X(-.02), .66 - a * 1.0 + rnd(-.04, .04)]]}));
      } else {                   // sobe pelas laterais vindo de baixo (do mar), curvando para fora
        // nasce embaixo, perto do meio (mar), abre para a borda e sobe por ela, curvando para dentro no alto
        L.push(Object.assign(base, {p: [[X(.3 + .12 * q + rnd(-.03, .03)), 1.01], [X(.1 + .04 * q + rnd(-.04, .04)), .97 - .1 * q + rnd(-.04, .04)], [X(-.05 + .03 * q + rnd(-.03, .05)), .7 - .22 * q + rnd(-.06, .06)], [X(.05 + .07 * q + rnd(-.03, .03)), .32 - .28 * q + rnd(-.05, .05)]]}));
      }
    }
    // ---- posição de um ponto da fita j em u (0 = origem, 1 = ponta), com a ondulação do tempo ----
    const em = (f, u, ts) => {
      const wv = Math.sin(ts * .55 * P.vel * f.v + f.ph + u * 3.2) * .012 * f.amp, wv2 = Math.sin(ts * .31 + f.ph * 2 + u * 5.1) * .006;
      if (T) { const [x, y, nx, ny] = T.em(u), abre = (PROF ? .015 + .11 * u * u : .05) * ESP * (P.banda ? 1.6 : 1), o = f.o * abre + wv + wv2;
        return [x + nx * o, y + ny * o * T.asp]; }
      const p = f.p; let x = bez(p[0][0], p[1][0], p[2][0], p[3][0], u), y = bez(p[0][1], p[1][1], p[2][1], p[3][1], u);
      const dx = bez(p[0][0], p[1][0], p[2][0], p[3][0], Math.min(1, u + .01)) - x, dy = bez(p[0][1], p[1][1], p[2][1], p[3][1], Math.min(1, u + .01)) - y, m = Math.hypot(dx, dy) || 1;
      const o = (wv + wv2) * (PROF ? .4 + 1.4 * u : 1) * ESP; return [x - dy / m * o, y + dx / m * o]; };
    const cor = (f, u) => f.c || corAsas(u);
    // ---- purpurina espaçada e pulsos que andam nas fitas ----
    const nPart = Math.max(0, Math.round(P.part * Math.pow(Q / 5, 1.6)));
    const novaP = ini => ({f: (Math.random() * L.length) | 0, u: ini ? Math.random() : rnd(-.15, 0), v: rnd(.6, 1.4), ph: rnd(0, 6.28), fr: rnd(2, 6), tam: rnd(.5, 1.3), lado: rnd(-1, 1)});
    const Pt = []; for (let i = 0; i < nPart; i++) Pt.push(novaP(true));
    const brilhoSpr = (() => { const S = 48, s = document.createElement('canvas'); s.width = s.height = S; const q = s.getContext('2d'), gr = q.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
      gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.2, 'rgba(255,255,255,.7)'); gr.addColorStop(.5, 'rgba(255,255,255,.15)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      q.fillStyle = gr; q.fillRect(0, 0, S, S); return s; })();
    // redemoinhos (espirais): centros perto das pontas das fitas, giram com raio diminuindo (y achatado 0,62)
    const giros = []; if (P.giro) L.forEach((f, j) => { if (j % 3) return; giros.push({f, u: rnd(.6, .9), r0: rnd(.01, .026), ph: rnd(0, 6.28), v: rnd(.8, 1.6) * (Math.random() < .5 ? -1 : 1)}); });
    const M = 56, env = u => Math.pow(Math.max(0, Math.sin(Math.PI * Math.min(1, Math.max(0, u)))), .8);   // nasce e some suave nas pontas
    let t0 = RELOGIO(C, performance.now()), ts = 0;
    (function passo(t){ t = RELOGIO(C, t);
      const dt = Math.min(.05, (t - t0) / 1000); t0 = t; ts += dt * (.4 + F * .12); g.clearRect(0, 0, W, H);
      const op = Math.min(1.6, OP * P.brilho);
      if (P.banda) {   // NÉVOA: faixas largas preenchidas entre duas bordas onduladas, em meia resolução (fica macia)
        const w4 = off.width, h4 = off.height; go.clearRect(0, 0, w4, h4); go.globalCompositeOperation = 'lighter';
        L.forEach((f, j) => { const A = [], B = [];
          for (let i = 0; i <= 28; i++) { const u = i / 28, [x, y] = em(f, u, ts), [x2, y2] = em(f, Math.min(1, u + .02), ts), nx = -(y2 - y), ny = x2 - x, m = Math.hypot(nx, ny) || 1;
            const bw = (P.halo * k * ESP * (.5 + f.w * .7)) / Math.max(1, W) * (PROF && T ? .3 + 1.4 * u : 1) * (1 + .35 * Math.sin(ts * .7 + f.ph + u * 6));
            A.push([(x + nx / m * bw) * w4, (y + ny / m * bw) * h4]); B.push([(x - nx / m * bw) * w4, (y - ny / m * bw) * h4]); }
          const c = cor(f, .5), gr = go.createLinearGradient(A[0][0], A[0][1], A[A.length - 1][0], A[A.length - 1][1]);
          gr.addColorStop(0, `rgba(${c[0]},${c[1]},${c[2]},0)`); gr.addColorStop(.35, `rgba(${c[0]},${c[1]},${c[2]},${.55 * op})`);
          gr.addColorStop(.7, `rgba(${c[0]},${c[1]},${c[2]},${.38 * op})`); gr.addColorStop(1, `rgba(${c[0]},${c[1]},${c[2]},0)`);
          go.fillStyle = gr; go.beginPath(); A.forEach((p, i) => i ? go.lineTo(p[0], p[1]) : go.moveTo(p[0], p[1])); for (let i = B.length - 1; i >= 0; i--) go.lineTo(B[i][0], B[i][1]); go.closePath(); go.fill(); });
        g.globalCompositeOperation = 'lighter'; g.imageSmoothingQuality = 'high'; g.drawImage(off, 0, 0, W, H); }
      // fitas: halo largo + faixa colorida + núcleo fino; o brilho varia ao longo dela (pulsos que andam da origem para a ponta)
      g.globalCompositeOperation = 'lighter'; g.lineCap = 'butt'; g.lineJoin = 'round';   // butt: sem 'contas' nas emendas
      const passes = P.banda ? [[P.halo * .25, .06], [1.2, .2]] : P.nucleo ? [[P.halo, .07], [P.halo * .28, .22], [1.1, .9 * P.nucleo]] : [[P.halo, .08], [P.halo * .3, .24]];
      L.forEach(f => { const pts = []; for (let i = 0; i <= M; i++) { const u = i / M, [x, y] = em(f, u, ts); pts.push([x * W, y * H, u]); }
        for (const [lw, al] of passes) { g.lineWidth = Math.max(.6 * d, lw * k * f.w * (lw > 2 ? ESP : 1));
          for (let i = 0; i < M; i += 2) { const u = pts[i][2], pul = .35 + .65 * Math.pow(.5 + .5 * Math.sin(6.28 * (u * 1.6 - ts * .22 * P.vel * f.v) + f.ph), 3);
            const a = al * op * env(u) * pul; if (a < .004) continue; const c = cor(f, u);
            g.strokeStyle = `rgba(${c[0]},${c[1]},${c[2]},${Math.min(1, a)})`; g.beginPath(); g.moveTo(pts[i][0], pts[i][1]);
            g.lineTo(pts[i + 1][0], pts[i + 1][1]); g.lineTo(pts[Math.min(M, i + 2)][0], pts[Math.min(M, i + 2)][1]); g.stroke(); } } });
      // redemoinhos: x = cx + r cos θ ; y = cy + 0,62 r sen θ, r diminuindo (espiral)
      giros.forEach(q => { const [cx, cy] = em(q.f, q.u, ts), c = cor(q.f, q.u); g.lineWidth = Math.max(.6 * d, 1.1 * k);
        for (let i = 0; i < 40; i++) { const s = i / 40, th = q.ph + ts * q.v + s * 9, r = q.r0 * (1 - s * .85), a = .5 * op * (1 - s) * Math.min(1, s * 6);
          const x = (cx + r * Math.cos(th)) * W, y = (cy + .62 * r * Math.sin(th) * W / Math.max(1, H)) * H, th2 = th + .22, r2 = q.r0 * (1 - (s + .025) * .85);
          g.strokeStyle = `rgba(${c[0]},${c[1]},${c[2]},${a})`; g.beginPath(); g.moveTo(x, y); g.lineTo((cx + r2 * Math.cos(th2)) * W, (cy + .62 * r2 * Math.sin(th2) * W / Math.max(1, H)) * H); g.stroke(); } });
      // purpurina espaçada andando nas fitas (acelera e depois vem suave, some na ponta)
      for (let i = 0; i < Pt.length; i++) { const p = Pt[i], f = L[p.f]; p.u += dt * .07 * P.vel * p.v * (.4 + F * .12) * ritmo(p.u, C.ritmo);
        if (p.u > 1) { Pt[i] = novaP(false); continue; } if (p.u < 0) continue;
        const [x, y] = em(f, p.u, ts), c = cor(f, p.u), pis = .3 + .7 * Math.pow(.5 + .5 * Math.sin(ts * p.fr * 2 + p.ph), 3);
        const R = (1.1 + 1.8 * p.tam * (PROF ? .5 + p.u : 1)) * k, a = Math.min(1, op * env(p.u) * pis * .9);
        g.globalAlpha = a; g.drawImage(brilhoSpr, x * W + p.lado * 3 * k - R, y * H - R, R * 2, R * 2);
        g.globalAlpha = a * .5; g.fillStyle = `rgb(${c[0]},${c[1]},${c[2]})`; g.beginPath(); g.arc(x * W + p.lado * 3 * k, y * H, R * .22, 0, 7); g.fill(); }
      g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; requestAnimationFrame(passo); })(performance.now());
  }

  document.querySelectorAll('canvas.vento-fx').forEach(cv => {
    let C; try { C = JSON.parse(cv.dataset.vento); } catch (e) { return; }
    if (FITAS[C.tipo]) return fitas(cv, C);
    if (C.tipo === 'magico') return magico(cv, C);
    if (C.tipo === 'brisa') return brisa(cv, C);
    if (C.trilha && (C.tipo === 'normal' || C.tipo === 'rajada' || C.tipo === 'cosmico')) return fiosNaTrilha(cv, C);
    const g = cv.getContext('2d'), base = hex(C.cor), F = +C.forca || 5, Q = +C.quantidade || 5, OP = (+C.opacidade || 4) / 10;
    const ang = (+C.direcao || 0) * Math.PI / 180, dx = Math.cos(ang), dy = Math.sin(ang);
    let W = 0, H = 0, P = [];
    const medir = () => { const r = cv.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1); W = cv.width = Math.max(2, Math.round(r.width * d)); H = cv.height = Math.max(2, Math.round(r.height * d)); };
    medir(); addEventListener('resize', medir);
    const N = Math.round((C.tipo === 'cosmico' ? 26 : 14) * Q);
    const novo = (ini) => { const p = {c: tom(base, C.tons !== false), vida: 0, max: 1.5 + Math.random() * 2.5, fase: Math.random() * 6.28, w: .5 + Math.random() * 1.3};
      if (C.tipo === 'cosmico') { p.z = ini ? Math.random() : 0.02 + Math.random() * .1; const a = Math.random() * 6.28, rr = Math.random() * .35; p.u = Math.cos(a) * rr; p.v = Math.sin(a) * rr; }
      else if (C.tipo === 'espiral') { p.a = Math.random() * 6.28; p.r = .08 + Math.random() * .45; }
      else { // nasce no lado de onde o vento vem
        const s = Math.random(); if (Math.abs(dx) > Math.abs(dy)) { p.x = dx > 0 ? -.1 : 1.1; p.y = s; } else { p.y = dy > 0 ? -.1 : 1.1; p.x = s; }
        if (ini) { p.x = Math.random(); p.y = Math.random(); } p.L = (.04 + Math.random() * .1) * (.5 + F / 10); }
      return p; };
    for (let i = 0; i < N; i++) P.push(novo(true));
    let t0 = RELOGIO(C, performance.now());
    (function passo(t){ t = RELOGIO(C, t); const dt = Math.min(.05, (t - t0) / 1000); t0 = t; g.clearRect(0, 0, W, H);
      const raj = C.tipo === 'rajada' ? .35 + .65 * Math.pow(.5 + .5 * Math.sin(t / 1000 * .9) * Math.sin(t / 1000 * .37 + 1), 2) : 1;
      const v = (.08 + F * .045) * raj;
      // ponto de fuga do cósmico: do lado oposto da direção
      const fx = .5 - dx * .3, fy = .5 - dy * .3;
      P.forEach((p, i) => { p.vida += dt; let a = Math.min(1, p.vida / .6, (p.max - p.vida) / .6); if (p.vida > p.max) { P[i] = novo(false); return; }
        a = Math.max(0, a) * OP; g.lineCap = 'round';
        if (C.tipo === 'cosmico') { p.z += dt * v * (0.6 + p.z * 2.2); if (p.z > 1.2) { P[i] = novo(false); return; }
          const k = p.z * p.z, X = (fx + (p.u + dx * .25) * k * 2.4) * W, Y = (fy + (p.v + dy * .25) * k * 2.4) * H, k0 = Math.max(0, p.z - .06), kk = k0 * k0;
          const X0 = (fx + (p.u + dx * .25) * kk * 2.4) * W, Y0 = (fy + (p.v + dy * .25) * kk * 2.4) * H;
          g.strokeStyle = `rgba(${p.c[0]},${p.c[1]},${p.c[2]},${a * Math.min(1, p.z * 1.6)})`; g.lineWidth = Math.max(.6, p.w * (.6 + p.z * 3.2));
          g.beginPath(); g.moveTo(X0, Y0); g.lineTo(X, Y); g.stroke(); return; }
        if (C.tipo === 'espiral') { p.a += dt * v * 2.4 / Math.max(.15, p.r); p.r += dt * .015 * F;
          const X = (.5 + Math.cos(p.a) * p.r) * W, Y = (.5 + Math.sin(p.a) * p.r * H / W * (W / H)) * H;
          g.strokeStyle = `rgba(${p.c[0]},${p.c[1]},${p.c[2]},${a})`; g.lineWidth = p.w; g.beginPath(); g.arc(.5 * W, .5 * H, p.r * Math.min(W, H) * 1.1, p.a - .35, p.a, false); g.stroke(); return; }
        p.x += dx * v * dt; p.y += dy * v * dt; if (p.x < -.3 || p.x > 1.3 || p.y < -.3 || p.y > 1.3) { P[i] = novo(false); return; }
        const n = 10, L = p.L, gr = g.createLinearGradient(p.x * W, p.y * H, (p.x - dx * L) * W, (p.y - dy * L) * H);
        gr.addColorStop(0, `rgba(${p.c[0]},${p.c[1]},${p.c[2]},${a})`); gr.addColorStop(1, `rgba(${p.c[0]},${p.c[1]},${p.c[2]},0)`);
        g.strokeStyle = gr; g.lineWidth = p.w; g.beginPath();
        for (let k = 0; k <= n; k++) { const s = k / n, ox = p.x - dx * L * s, oy = p.y - dy * L * s, onda = Math.sin(p.fase + t / 900 + s * 2.2) * .0045;
          const X = (ox - dy * onda) * W, Y = (oy + dx * onda) * H; k ? g.lineTo(X, Y) : g.moveTo(X, Y); }
        g.stroke(); });
      requestAnimationFrame(passo); })(performance.now());
  });
})();
"""


# ------------------------------------------------------------------------------------------------------------
# (11/11, Douglas) "identificar se uma imagem tem linhas de intenção de vento e já tentar colocar": acha fitas
# de vento desenhadas na imagem (cristas finas e compridas, todas na mesma direção, fora dos itens) e devolve
# sugestões ✨ de percurso + vento no estilo parecido. O gosto dele (estilos que ele usa) fica em
# aprendizado/vento.json e passa a ser o estilo preferido das sugestões.
import os
ARQ_APRENDE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado", "vento.json")


def _cristas(g):
    import cv2, numpy as np
    out = np.zeros_like(g)
    for sg in (1.5, 3):
        b = cv2.GaussianBlur(g, (0, 0), sg)
        dxx = cv2.Sobel(b, cv2.CV_32F, 2, 0, ksize=3); dyy = cv2.Sobel(b, cv2.CV_32F, 0, 2, ksize=3); dxy = cv2.Sobel(b, cv2.CV_32F, 1, 1, ksize=3)
        t = np.sqrt((dxx - dyy) ** 2 + 4 * dxy ** 2); l1 = (dxx + dyy - t) / 2; l2 = (dxx + dyy + t) / 2
        out = np.maximum(out, np.where(l1 < 0, -l1 * sg * sg, 0) * np.exp(-np.abs(l2) / (np.abs(l1) + 1e-3) * 2))
    return out / (np.percentile(out, 99.5) + 1e-6)


def aprender(els, chave="?"):
    """Guarda quais estilos de vento ele usa em cada trabalho (os dele, não as sugestões)."""
    try:
        meus = [(e.get("vento") or {}).get("tipo") or "normal" for e in els if e.get("tipo") == "vento" and not e.get("sugestao") and not e.get("ignorar")]
        d = json.load(open(ARQ_APRENDE, encoding="utf-8")) if os.path.exists(ARQ_APRENDE) else {}
        tr = d.setdefault("trabalhos", {})
        if tr.get(chave) == meus or (not meus and chave not in tr):
            return
        tr[chave] = meus
        c = {}
        for v in tr.values():
            for t in v:
                c[t] = c.get(t, 0) + 1
        d["estilos"] = c
        os.makedirs(os.path.dirname(ARQ_APRENDE), exist_ok=True)
        json.dump(d, open(ARQ_APRENDE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass


def _preferido():
    try:
        c = json.load(open(ARQ_APRENDE, encoding="utf-8")).get("estilos") or {}
        c = {k: v for k, v in c.items() if k in ("eterea", "espirais", "nevoa", "asas", "brisa")}
        return max(c, key=c.get) if c else None
    except Exception:
        return None


def detectar(img, elementos):
    """img BGR. Devolve lista de dict(percurso=..., vento=...) com sugestao=True (vazia se não há vento na arte)."""
    import cv2, numpy as np
    H0, W0 = img.shape[:2]
    im = cv2.resize(img, (900, max(2, int(H0 * 900 / W0))), interpolation=cv2.INTER_AREA); H, W = im.shape[:2]
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    r = np.clip(_cristas(g), 0, 1.5)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    S = lambda a: cv2.GaussianBlur(a, (0, 0), 10)
    jxx, jyy, jxy = S(gx * gx * r), S(gy * gy * r), S(gx * gy * r)
    e = S(r) * np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (jxx + jyy + 1e-3)    # cristas compridas e alinhadas
    livre = np.ones((H, W), bool); livre[: int(.4 * H)] = False                    # vento nasce embaixo / laterais
    for q in elementos:
        if q.get("ignorar") or not q.get("caixa") or q.get("tipo") in ("nuvem", "percurso", "vento", "efeito", "estrela"):
            continue
        x, y, w, h = q["caixa"]
        livre[max(0, int((y - .02) * H)): int((y + h + .02) * H), max(0, int((x - .02) * W)): int((x + w + .02) * W)] = False
    forte = (e > .12) & livre
    fr = float(forte.sum()) / max(1, livre.sum())
    if fr < .004:
        return []
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    n, lab, st, _ = cv2.connectedComponentsWithStats(forte.astype(np.uint8), 8)
    lados = {}
    for i in range(1, n):
        if st[i, 4] < 150:
            continue
        cxm = (st[i, 0] + st[i, 2] / 2) / W
        lado = "esquerda" if cxm < .5 else "direita"
        if lado not in lados or st[i, 4] > lados[lado][1]:
            lados[lado] = (i, st[i, 4])
    pref = _preferido()
    sat = float(hsv[forte][:, 1].mean()) if forte.any() else 0.0
    estilo = pref or ("espirais" if fr > .05 and sat > 110 else "eterea" if fr > .03 else "nevoa")
    # o caminho exato das fitas da imagem é difícil de medir; a sugestão usa as fitas do estilo subindo pelo(s)
    # lado(s) onde ele achou vento (ele ajusta ou liga um percurso depois)
    if len(lados) == 2:
        caixas = [("ambos", [0.0, 0.35, 1.0, 0.65])]
    else:
        caixas = [(l, [0.0, 0.35, 0.5, 0.65] if l == "esquerda" else [0.5, 0.35, 0.5, 0.65]) for l in lados]
    out = []
    for lado, cx_ in caixas:
        out.append(dict(vento=dict(tipo="vento", caixa=cx_, sugestao=True, texto="vento achado na imagem (✨ apague se não quiser)",
                                   vento=dict(tipo=estilo, forca=4, quantidade=4, opacidade=4, cor="#dfefff", tons=True, lado_v=lado),
                                   conf=round(fr, 3))))
    return out
