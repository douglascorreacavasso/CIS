// Esfera 3D (fórmula do Douglas): malha de triângulos sobre a esfera, linhas finíssimas, bolinhas de luz em alguns nós,
// apagamento suave do centro para a beirada (translúcida no meio), luminosidade maior perto da borda,
// giro lento em 3D. Satélites percorrem a órbita inteira (elipse no ângulo da linha) e somem atrás da esfera.
// Tudo desenhado em canvas na resolução real da tela (devicePixelRatio), nada de imagem colada para a esfera.
(function () {
  const PARADO = /[?&]parado=1/.test(location.search) || document.body.classList.contains('anim-nenhuma');

  // ---------- malha: icosaedro subdividido (geodésica)
  function icosfera(sub) {
    const t = (1 + Math.sqrt(5)) / 2;
    let v = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]]
      .map(p => { const l = Math.hypot(...p); return p.map(c => c / l); });
    let f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
      [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
    for (let s = 0; s < sub; s++) {
      const cache = new Map(), nf = [];
      const meio = (a, b) => { const k = a < b ? a + '_' + b : b + '_' + a; if (cache.has(k)) return cache.get(k);
        const p = [0, 1, 2].map(i => (v[a][i] + v[b][i]) / 2); const l = Math.hypot(...p); v.push(p.map(c => c / l)); cache.set(k, v.length - 1); return v.length - 1; };
      f.forEach(([a, b, c]) => { const ab = meio(a, b), bc = meio(b, c), ca = meio(c, a); nf.push([a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]); });
      f = nf;
    }
    const arestas = new Set(); f.forEach(([a, b, c]) => [[a, b], [b, c], [c, a]].forEach(([x, y]) => arestas.add(x < y ? x + '_' + y : y + '_' + x)));
    return { v, arestas: [...arestas].map(k => k.split('_').map(Number)) };
  }
  const semente = (i, s) => { const x = Math.sin(i * 12.9898 + s * 78.233) * 43758.5453; return x - Math.floor(x); };
  const BASE_MALHA = icosfera(2);     // 162 vértices, 480 arestas: células grandes como na imagem (~8 células no diâmetro)
  function malhaOrganica(sem) {       // teia orgânica: nós deslocados e ~35% das arestas removidas -> células grandes, polígonos curvos irregulares
    const v = BASE_MALHA.v.map((p, i) => { const j = [0, 1, 2].map(k => p[k] + (semente(i * 3 + k, sem) - 0.5) * 0.22); const l = Math.hypot(...j); return j.map(c => c / l); });
    const arestas = BASE_MALHA.arestas.filter((_, i) => semente(i + 1000, sem) > 0.35);
    return { v, arestas };
  }
  // arco sobre a esfera entre dois vértices (as linhas da imagem são curvas, acompanham a superfície)
  function arco(a, b, n) { const pts = []; const d = Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2])); const om = Math.acos(d), so = Math.sin(om) || 1e-6;
    for (let i = 0; i <= n; i++) { const t = i / n, wa = Math.sin((1 - t) * om) / so, wb = Math.sin(t * om) / so; pts.push([a[0] * wa + b[0] * wb, a[1] * wa + b[1] * wb, a[2] * wa + b[2] * wb]); }
    return pts; }

  function cor(c, a) { return `rgba(${c[0]},${c[1]},${c[2]},${a})`; }
  function mix(a, b, t) { return [0, 1, 2].map(i => Math.round(a[i] * (1 - t) + b[i] * t)); }
  const BRANCO = [255, 255, 255];

  // ---------- uma esfera
  function montar(el) {
    const cv = el.querySelector('canvas.e4-malha'); if (!cv) return;
    const ctx = cv.getContext('2d');
    const fonte = el.querySelector('.e4[data-e4]') || el;      // a configuração fica no bloco .e4 dentro do elemento
    let cfg = {}; try { cfg = JSON.parse(fonte.dataset.e4 || '{}'); } catch (e) { cfg = {}; }
    const corP = cfg.cor || [120, 160, 255], corC = cfg.corClara || mix(corP, BRANCO, .5);
    const rb = cfg.raioBorda || 0.85;         // borda da esfera dentro do círculo achado
    const sem = cfg.semente || 1;
    // (10/11, Douglas) PULSO de luz vindo de TRÁS da esfera: suave mas forte, nas cores da aura dela (medidas na
    // imagem: a branca amarelada e branca, a preta roxa com azul e um pouco de branco). Fica atrás do corpo.
    if (cfg.pulso && !PARADO && !fonte.querySelector('.e4-pulso')) {
      const p = cfg.pulso, c1 = p.c1 || corP, c2 = p.c2 || BRANCO, f = Math.min(1, Math.max(.3, p.forca || .7));
      const d = document.createElement('div'); d.className = 'e4-pulso';
      const pct = 100 * rb * 2 / 3 * 1.9;      // ~1,9 do diâmetro da esfera (a caixa .e4 tem 3 raios achados)
      d.style.cssText = `position:absolute;left:50%;top:50%;width:${pct}%;height:${pct}%;transform:translate(-50%,-50%);border-radius:50%;pointer-events:none;` +
        `mix-blend-mode:screen;background:radial-gradient(circle closest-side, rgba(${c2.join(',')},${.75 * f}) 0%, rgba(${c1.join(',')},${.6 * f}) 38%, rgba(${c1.join(',')},${.18 * f}) 62%, rgba(0,0,0,0) 100%)`;
      fonte.insertBefore(d, fonte.firstChild);
      d.animate([{opacity:.35, transform:'translate(-50%,-50%) scale(.9)'}, {opacity:1, transform:'translate(-50%,-50%) scale(1.08)', offset:.45},
                 {opacity:.55, transform:'translate(-50%,-50%) scale(.98)', offset:.7}, {opacity:.35, transform:'translate(-50%,-50%) scale(.9)'}],
                {duration:(p.dur || 3.8) * 1000, iterations:Infinity, easing:'ease-in-out', delay:(sem % 5) * 300});
    }
    const MALHA = malhaOrganica(sem);
    const FINA = (() => { const m = icosfera(3); const v = m.v.map((p, i) => { const j = [0, 1, 2].map(k => p[k] + (semente(i * 7 + k, sem + 5) - 0.5) * 0.08); const l = Math.hypot(...j); return j.map(c => c / l); }); return { v, arestas: m.arestas.filter((_, i) => semente(i + 77, sem) > 0.55) }; })();
    const nos = MALHA.v.map((_, i) => semente(i, sem) < (cfg.densNos || 0.16));
    // medidas finas da imagem (quando existem): pontos de luz exatos, luz da borda setor×anel, aro por setor, poeira
    const PONTOS = cfg.pontos || [], BORDA = cfg.borda || null, ARO = cfg.aro || null;
    const POEIRA = []; if (cfg.poeira && cfg.poeira.n) { for (let i = 0; i < cfg.poeira.n; i++) {
      const u = semente(i * 3 + 1, sem + 21) * 2 - 1, th = semente(i * 3 + 2, sem + 21) * 2 * Math.PI, s = Math.sqrt(1 - u * u);
      POEIRA.push({ p: [s * Math.cos(th), u, s * Math.sin(th)], s: 0.5 + semente(i * 3 + 3, sem + 21) * 0.9, b: Math.min(1, (cfg.poeira.brilho || 0.8)) * (0.35 + 0.65 * semente(i, sem + 33)) }); } }
    const eixo = cfg.eixo || [0.35, 1, 0.2]; const le = Math.hypot(...eixo); const ex = eixo.map(c => c / le);
    const vel = (cfg.velocidade || 1) * 2 * Math.PI / 90;   // uma volta em ~90 s (devagar); velocidade/sentido/parada vêm da direção marcada
    // mapa de cor NEON por posição (tirado da imagem): cada lugar da esfera com a sua cor
    let mapa = null, mw = 0;
    if (cfg.mapaCores) { const im = new Image(); im.onload = () => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0); mapa = g.getImageData(0, 0, im.width, im.height).data; mw = im.width; quadro(performance.now()); }; im.src = cfg.mapaCores; }
    // névoa de luz por região (calibrada contra a original): imagem pequena esticada sobre o disco, somada
    let NEVOA = null; if (cfg.nevoa) { const im = new Image(); im.onload = () => { NEVOA = im; quadro(performance.now()); }; im.src = cfg.nevoa; }
    // máscara de fios finos (fixa na vista, como reflexos de vidro): arcos quase concêntricos densos na beirada,
    // riscos curtos brilhantes e alguns fios caóticos por dentro. Feita uma vez por tamanho.
    let LUZC = null, LUZC_R = 0;
    function luzConcentrada(R) {
      if (!NEVOA) return null;
      if (LUZC && Math.abs(LUZC_R - R) < 0.5) return LUZC;
      const lado = Math.ceil(2 * R + 4), m = document.createElement('canvas'); m.width = m.height = lado;
      const g = m.getContext('2d'), o = lado / 2; g.lineCap = 'round'; g.strokeStyle = '#fff';
      const fio = Math.max(0.6, R * 0.0045);
      const FIOS = cfg.fios || null, NF = FIOS ? FIOS.length : 1;
      const fs = (ang) => { if (!FIOS) return 1; const f = ((ang / (2 * Math.PI)) % 1 + 1) % 1 * NF - 0.5; const a = Math.floor(f), u = f - a;
        return (FIOS[(a + NF) % NF] * (1 - u) + FIOS[(a + 1) % NF] * u) / 2; };
      let k = 0; const sm = (a) => semente(k++ * 13 + a, sem + 51);
      // 1) arcos de vidro: raio 0,72–0,995, mais densos perto da borda; levemente fora de centro (reflexo)
      for (let i = 0; i < 170; i++) {
        const u = sm(1), rr = 0.995 - 0.14 * u * u, ini = sm(2) * 2 * Math.PI, comp = 0.15 + sm(3) * 1.1;
        const ex = (sm(4) - 0.5) * 0.03, ey = (sm(5) - 0.5) * 0.03;
        g.globalAlpha = Math.min(1, (0.35 + 0.65 * sm(6)) * fs(ini + comp / 2)); g.lineWidth = fio * (0.6 + sm(7) * 0.9);
        g.beginPath(); g.ellipse(o + ex * R, o + ey * R, rr * R, rr * R * (0.985 + sm(8) * 0.03), 0, ini, ini + comp); g.stroke(); }
      // 2) riscos curtos e fortes (luz concentrada) colados no aro
      for (let i = 0; i < 70; i++) {
        const rr = 0.93 + sm(9) * 0.065, ini = sm(10) * 2 * Math.PI, comp = 0.03 + sm(11) * 0.12;
        g.globalAlpha = Math.min(1, fs(ini)); g.lineWidth = fio * (1.2 + sm(12) * 1.4);
        g.beginPath(); g.arc(o, o, rr * R, ini, ini + comp); g.stroke(); }
      // 3) fios caóticos por dentro (curvas finas), mais perto da borda que do centro
      for (let i = 0; i < 20; i++) {
        const a0 = sm(13) * 2 * Math.PI, r0 = 0.72 + sm(14) * 0.25, a1 = a0 + (sm(15) - 0.5) * 1.4, r1 = 0.7 + sm(16) * 0.27;
        const am = (a0 + a1) / 2 + (sm(17) - 0.5) * 0.5, rm = Math.min(0.98, (r0 + r1) / 2 + 0.08);
        g.globalAlpha = Math.min(1, (0.3 + 0.5 * sm(18)) * fs(a0)); g.lineWidth = fio * 0.8;
        g.beginPath(); g.moveTo(o + Math.cos(a0) * r0 * R, o + Math.sin(a0) * r0 * R);
        g.quadraticCurveTo(o + Math.cos(am) * rm * R, o + Math.sin(am) * rm * R, o + Math.cos(a1) * r1 * R, o + Math.sin(a1) * r1 * R); g.stroke(); }
      // névoa medida × máscara: luz só nos fios (destination-in), somada 3× para render a mesma luz média em menos área
      const t = document.createElement('canvas'); t.width = t.height = lado; const tg = t.getContext('2d');
      tg.imageSmoothingEnabled = true; tg.imageSmoothingQuality = 'high';
      tg.drawImage(NEVOA, o - R, o - R, 2 * R, 2 * R);
      tg.globalCompositeOperation = 'destination-in'; tg.drawImage(m, 0, 0);
      const c = document.createElement('canvas'); c.width = c.height = lado; const cg = c.getContext('2d');
      cg.globalCompositeOperation = 'lighter'; for (let i = 0; i < 3; i++) cg.drawImage(t, 0, 0);
      LUZC = c; LUZC_R = R; return c;
    }
    function corEm(x, y) {   // x, y em -1..1 no disco da esfera
      if (!mapa) return corP; const i = Math.max(0, Math.min(mw - 1, Math.round((x + 1) / 2 * (mw - 1)))), j = Math.max(0, Math.min(mw - 1, Math.round((y + 1) / 2 * (mw - 1))));
      const o = (j * mw + i) * 4; return [mapa[o], mapa[o + 1], mapa[o + 2]]; }
    // FORÇA do neon por região (alpha do mapa, medida e calibrada contra a original): 1 = normal
    function forcaEm(x, y) {
      if (!mapa || !cfg.mapaForca) return 1; const i = Math.max(0, Math.min(mw - 1, Math.round((x + 1) / 2 * (mw - 1)))), j = Math.max(0, Math.min(mw - 1, Math.round((y + 1) / 2 * (mw - 1))));
      return mapa[(j * mw + i) * 4 + 3] / 255 * 1.6; }
    let w = 0, h = 0, dpr = 1;
    function medir() { const r = cv.getBoundingClientRect(); dpr = Math.min(2, devicePixelRatio || 1); w = Math.max(2, Math.round(r.width * dpr)); h = Math.max(2, Math.round(r.height * dpr)); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } }
    // rotação de Rodrigues em volta do eixo
    function rot(p, ang) { const c = Math.cos(ang), s = Math.sin(ang), d = p[0] * ex[0] + p[1] * ex[1] + p[2] * ex[2];
      const cr = [ex[1] * p[2] - ex[2] * p[1], ex[2] * p[0] - ex[0] * p[2], ex[0] * p[1] - ex[1] * p[0]];
      return [0, 1, 2].map(i => p[i] * c + cr[i] * s + ex[i] * d * (1 - c)); }
    function quadro(t) {
      medir(); ctx.clearRect(0, 0, w, h);
      const R = Math.min(w, h) / 3 * rb;           // o canvas tem 3 raios achados de largura; a esfera de verdade = raio achado × rb
      const cx = w / 2, cy = h / 2;
      // t vem em MILISSEGUNDOS: antes era t × vel → uma volta a cada 42 ms (Douglas 10/11: "girando em muita alta velocidade")
      const ang = PARADO || cfg.parada ? 0.6 : 0.6 + (cfg.sentido || 1) * (t / 1000) * vel;
      const P = MALHA.v.map(p => rot(p, ang));
      const PF = FINA.v.map(p => rot(p, ang));
      ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      // apagamento: forte na beirada, mais fraco (mas presente) no centro, como na imagem
      // translúcida no centro: as linhas somem indo para o meio (zero no centro), fortes na beirada
      // (a luz da borda entra mais para dentro: começa a acender mais cedo e sobe mais devagar)
      const alfa = (p) => { const rho = Math.hypot(p[0], p[1]); const a = Math.min(1, Math.max(0, (rho - 0.15) / 0.72)); return Math.pow(a, 1.6); };
      const lw = Math.max(0.7, 0.005 * R);          // fio de ~1 px em Full HD numa esfera de 220 px
      const tracar = (pa, pb) => { const pts = arco(pa, pb, 6); ctx.beginPath(); pts.forEach((q, i) => i ? ctx.lineTo(cx + q[0] * R, cy + q[1] * R) : ctx.moveTo(cx + q[0] * R, cy + q[1] * R)); ctx.stroke(); };
      // TUDO AQUI É LUZ: soma (aditiva) sobre o corpo. Pintar por cima lava a cor (véu leitoso); somar mantém o azul saturado da original.
      ctx.globalCompositeOperation = 'lighter';
      // luz calibrada por região, mas CONCENTRADA em fios finos e riscos de vidro junto da beirada (como na original),
      // nunca espalhada como névoa/fumaça: a névoa medida só aparece onde passa um fio
      if (NEVOA) { const c = luzConcentrada(R); if (c) ctx.drawImage(c, cx - c.width / 2, cy - c.height / 2); }
      // 1) costas (fracas, dá profundidade)
      ctx.lineWidth = lw;
      for (const [a, b] of MALHA.arestas) { const pa = P[a], pb = P[b]; if (pa[2] > 0 || pb[2] > 0) continue;
        const al = 0.10 * Math.min(alfa(pa), alfa(pb)) * forcaEm(pa[0], pa[1]); if (al < 0.01) continue; ctx.strokeStyle = cor(corEm(pa[0], pa[1]), al); tracar(pa, pb); }
      // 2) malha secundária finíssima (fios de 1 px, muitos, fracos) — a original tem muitas linhas finas além da malha grande
      ctx.lineWidth = Math.max(0.5, lw * 0.6);
      for (const [a, b] of FINA.arestas) { const pa = PF[a], pb = PF[b]; if (pa[2] <= 0 && pb[2] <= 0) continue;
        const al = Math.min(1, (BORDA ? 0.16 : 0.32) * Math.min(alfa(pa), alfa(pb)) * forcaEm((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)); if (al < 0.01) continue;
        ctx.strokeStyle = cor(mix(corEm((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2), BRANCO, .25), al); tracar(pa, pb); }
      // 3) malha principal: aura curta na cor + fio nítido claro (nada de nuvem larga: era ela que borrava)
      const passos = BORDA ? [[lw * 2.6, 0.2, 0], [lw * 0.85, 0.72, 1]] : [[lw * 3.5, 0.28, 0], [lw * 1.0, 0.9, 1]];
      for (const passo of passos) {
        ctx.lineWidth = passo[0];
        for (const [a, b] of MALHA.arestas) { const pa = P[a], pb = P[b]; if (pa[2] <= 0 && pb[2] <= 0) continue;
          const al = Math.min(1, passo[1] * Math.min(alfa(pa), alfa(pb)) * Math.min(1, Math.max(0, (Math.min(pa[2], pb[2]) + 0.25) / 0.5)) * forcaEm((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2));
          if (al < 0.01) continue;
          const cl = corEm((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2);
          ctx.strokeStyle = cor(passo[2] ? mix(cl, BRANCO, .7) : cl, al); tracar(pa, pb); }
      }
      // 4) linhas pontilhadas (meridianos de pontos, como na original)
      ctx.setLineDash([lw * 1.2, lw * 5]); ctx.lineWidth = lw * 1.3;
      for (let m = 0; m < 3; m++) {
        const lon = (m / 3) * Math.PI + 0.4 + sem;
        const pts = []; for (let k = 0; k <= 48; k++) { const la = -Math.PI / 2 + Math.PI * k / 48; pts.push(rot([Math.cos(la) * Math.cos(lon), Math.sin(la), Math.cos(la) * Math.sin(lon)], ang)); }
        ctx.beginPath(); let ok = false;
        pts.forEach(q => { if (q[2] <= 0.05) { ok = false; return; } const x = cx + q[0] * R, y = cy + q[1] * R; if (!ok) { ctx.moveTo(x, y); ok = true; } else ctx.lineTo(x, y); });
        ctx.strokeStyle = cor(mix(corC, BRANCO, .5), 0.55); ctx.stroke();
      }
      ctx.setLineDash([]);
      // 5) pontos de luz nos nós; alguns viram ESTRELA (núcleo branco + 4 raios), como os brilhos da original
      P.forEach((p, i) => { if (p[2] <= 0) return; const al = alfa(p) * Math.min(1, (p[2] + 0.2) / 0.6); if (al < 0.03) return;
        const x = cx + p[0] * R, y = cy + p[1] * R, cl = corEm(p[0], p[1]);
        const grande = nos[i]; const puls = PARADO ? 1 : 0.85 + 0.15 * Math.sin(t * 0.002 + i);
        const rr = (grande ? (1.6 + 1.6 * semente(i, sem + 3)) : 0.9) * lw * puls;
        const g = ctx.createRadialGradient(x, y, 0, x, y, rr * 3.5); g.addColorStop(0, cor(BRANCO, al)); g.addColorStop(0.25, cor(cl, al * 0.8)); g.addColorStop(1, cor(cl, 0));
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, rr * 3.5, 0, 7); ctx.fill();
        if (grande && semente(i, sem + 9) < 0.45) {        // estrela: raios finos em cruz
          const L = rr * 7; ctx.lineWidth = Math.max(0.5, lw * 0.6);
          for (const [dx, dy] of [[1, 0], [0, 1]]) { const gl = ctx.createLinearGradient(x - dx * L, y - dy * L, x + dx * L, y + dy * L);
            gl.addColorStop(0, cor(cl, 0)); gl.addColorStop(0.5, cor(BRANCO, al)); gl.addColorStop(1, cor(cl, 0));
            ctx.strokeStyle = gl; ctx.beginPath(); ctx.moveTo(x - dx * L, y - dy * L); ctx.lineTo(x + dx * L, y + dy * L); ctx.stroke(); } } });
      // 5b) poeira de pontinhos de luz (medida na imagem: quantos por área e o brilho), presa na superfície e girando junto
      if (POEIRA.length) {
        for (const q0 of POEIRA) { const p = rot(q0.p, ang); if (p[2] <= 0.05) continue;
          const al = q0.b * Math.min(1, Math.hypot(p[0], p[1]) / 0.35) * Math.min(1, p[2] / 0.3); if (al < 0.03) continue;
          const x = cx + p[0] * R, y = cy + p[1] * R, rr = Math.max(0.5, q0.s * lw);
          ctx.fillStyle = cor(mix(corEm(p[0], p[1]), BRANCO, .45), al); ctx.beginPath(); ctx.arc(x, y, rr, 0, 7); ctx.fill(); }
      }
      // 5c) PONTOS DE LUZ MEDIDOS: nos lugares exatos da imagem (nós brilhantes das linhas), com tamanho, cor e força medidos
      PONTOS.forEach((q, i) => {
        const x = cx + q.x * R, y = cy + q.y * R; const cl = q.cor || corEm(q.x, q.y);
        const tw = PARADO ? 1 : 0.8 + 0.2 * Math.sin(t * 0.0023 + i * 1.7);
        const al = Math.min(1, (q.i || 0.8)) * tw; const nuc = Math.max(0.8 * dpr, q.t * R);
        const rh = nuc * 4.5;
        const g = ctx.createRadialGradient(x, y, 0, x, y, rh); g.addColorStop(0, cor(BRANCO, al)); g.addColorStop(0.18, cor(mix(cl, BRANCO, .6), al * 0.85));
        g.addColorStop(0.45, cor(cl, al * 0.35)); g.addColorStop(1, cor(cl, 0));
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, rh, 0, 7); ctx.fill();
        if (al > 0.55) {          // brilho forte vira estrelinha (raios finos em cruz), como na original
          const L = nuc * 6; ctx.lineWidth = Math.max(0.5, lw * 0.5);
          for (const [dx, dy] of [[1, 0], [0, 1]]) { const gl = ctx.createLinearGradient(x - dx * L, y - dy * L, x + dx * L, y + dy * L);
            gl.addColorStop(0, cor(cl, 0)); gl.addColorStop(0.5, cor(BRANCO, al * 0.8)); gl.addColorStop(1, cor(cl, 0));
            ctx.strokeStyle = gl; ctx.beginPath(); ctx.moveTo(x - dx * L, y - dy * L); ctx.lineTo(x + dx * L, y + dy * L); ctx.stroke(); } }
      });
      const GOMOS = 72;
      if (BORDA) {
        // 6') LUZ DA BORDA MEDIDA setor × anel (imagem − corpo): na amarela é vidro quase branco logo dentro do aro, miolo escuro.
        //     Soma exata (rgba(..,1) em 'lighter' soma a cor). 3 fatias por setor, com a cor interpolada entre setores (sem degraus).
        const NS = BORDA.setores.length, AN = BORDA.aneis, a0r = AN[0], SUB = 3;
        for (let k = 0; k < NS * SUB; k++) {
          const f = k / SUB, s0 = Math.floor(f) % NS, s1 = (s0 + 1) % NS, u = f - Math.floor(f);
          const a0 = (k - 0.5) / (NS * SUB) * 2 * Math.PI + Math.PI / NS, a1 = (k + 0.5) / (NS * SUB) * 2 * Math.PI + Math.PI / NS;
          const gi = ctx.createRadialGradient(cx, cy, 0, cx, cy, R);
          gi.addColorStop(Math.max(0, a0r - 0.08), 'rgba(0,0,0,1)');      // nada de luz no miolo (preto somado = nada)
          AN.forEach((a, j) => { const c0 = BORDA.setores[s0][j], c1 = BORDA.setores[s1][j];
            gi.addColorStop(Math.min(1, a), `rgba(${Math.round(c0[0] * (1 - u) + c1[0] * u)},${Math.round(c0[1] * (1 - u) + c1[1] * u)},${Math.round(c0[2] * (1 - u) + c1[2] * u)},1)`); });
          ctx.fillStyle = gi; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, R, a0, a1); ctx.closePath(); ctx.fill();
        }
      } else
      // 6) luz por dentro da beirada: SATURADA (cor do lugar), somada; entra até ~55% do raio
      for (let k = 0; k < GOMOS; k++) {
        const a0 = k / GOMOS * 2 * Math.PI, a1 = (k + 1.08) / GOMOS * 2 * Math.PI, am = (a0 + a1) / 2;
        const cl = corEm(Math.cos(am) * 0.93, Math.sin(am) * 0.93);
        const gi = ctx.createRadialGradient(cx, cy, R * 0.55, cx, cy, R);
        gi.addColorStop(0, cor(cl, 0)); gi.addColorStop(0.6, cor(cl, 0.1)); gi.addColorStop(0.88, cor(cl, 0.32)); gi.addColorStop(1, cor(cl, 0.6));
        ctx.fillStyle = gi; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, R, a0, a1); ctx.closePath(); ctx.fill();
        // reforço curto da aura de fora (a aura verdadeira continua no fundo da imagem)
        const go = ctx.createRadialGradient(cx, cy, R * 0.98, cx, cy, R * 1.15);
        go.addColorStop(0, cor(cl, 0.5)); go.addColorStop(0.35, cor(cl, 0.12)); go.addColorStop(1, cor(cl, 0));
        ctx.fillStyle = go; ctx.beginPath(); ctx.arc(cx, cy, R * 1.15, a0, a1); ctx.arc(cx, cy, R * 0.98, a1, a0, true); ctx.closePath(); ctx.fill();
      }
      // 7) arcos de vidro concêntricos logo dentro do aro (2–3 fios finos, em trechos)
      ctx.lineCap = 'round';
      [[0.955, 0.6, 0.0, 4.2], [0.91, 0.4, 1.9, 3.1], [0.87, 0.28, 3.6, 2.2]].forEach(([fr, al, ini, comp]) => {
        ctx.lineWidth = Math.max(0.6, lw * 0.9); ctx.strokeStyle = cor(mix(corC, BRANCO, .55), al);
        ctx.beginPath(); ctx.arc(cx, cy, R * fr, ini + sem, ini + sem + comp); ctx.stroke(); });
      // 8) ARO BRANCO QUENTE (a original é quase branca no aro: saturação 9–60), com halo na cor; mais grosso no alto/esquerda (luz)
      if (ARO) {
        // 8') ARO MEDIDO setor por setor: fio claro com a largura e a brancura da imagem (na amarela é fino), halo curto na cor medida
        const NA = ARO.length;
        for (let k = 0; k < GOMOS; k++) {
          const a0 = k / GOMOS * 2 * Math.PI, a1 = (k + 1.08) / GOMOS * 2 * Math.PI, am = (a0 + a1) / 2;
          const f = ((am / (2 * Math.PI)) * NA - 0.5 + NA) % NA, s0 = Math.floor(f), s1 = (s0 + 1) % NA, u = f - s0;
          const q0 = ARO[s0], q1 = ARO[s1]; const lb = q0.lb * (1 - u) + q1.lb * u, br = q0.branco * (1 - u) + q1.branco * u;
          const cl = mix(q0.cor, q1.cor, u); const ra = R * Math.min(1.0, (q0.pos || 0.985) * (1 - u) + (q1.pos || 0.985) * u);
          ctx.lineCap = 'butt';
          ctx.lineWidth = Math.max(1.5, Math.min(0.06, lb * 0.55) * R); ctx.strokeStyle = cor(cl, BORDA ? 0.12 : 0.3); ctx.beginPath(); ctx.arc(cx, cy, ra, a0, a1); ctx.stroke();
          ctx.shadowColor = cor(mix(cl, BRANCO, .5), 1); ctx.shadowBlur = Math.max(1.5, 0.015 * R);
          ctx.lineWidth = Math.max(1, Math.min(BORDA ? 0.015 : 0.03, lb * 0.22) * R); ctx.strokeStyle = cor(q0.nucleo ? mix(mix(q0.nucleo, q1.nucleo, u), BRANCO, 0.15) : mix(cl, BRANCO, br * 0.85), BORDA ? 0.4 : 0.85); ctx.beginPath(); ctx.arc(cx, cy, ra, a0, a1); ctx.stroke();
          ctx.shadowBlur = 0;
        }
      } else
      for (let k = 0; k < GOMOS; k++) {
        const a0 = k / GOMOS * 2 * Math.PI, a1 = (k + 1.08) / GOMOS * 2 * Math.PI, am = (a0 + a1) / 2;
        const cl = corEm(Math.cos(am) * 0.93, Math.sin(am) * 0.93);
        const luz = 0.55 + 0.45 * Math.max(0, Math.cos(am - Math.PI * 1.25));      // mais forte no alto à esquerda (de onde vem a luz)
        ctx.lineCap = 'butt';
        ctx.lineWidth = Math.max(2, 0.075 * R); ctx.strokeStyle = cor(cl, 0.4 * luz); ctx.beginPath(); ctx.arc(cx, cy, R * 0.975, a0, a1); ctx.stroke();
        // núcleo branco macio: borrado de leve (shadowBlur) para não virar um anel duro
        ctx.shadowColor = cor(mix(cl, BRANCO, .6), 1); ctx.shadowBlur = Math.max(2, 0.03 * R);
        ctx.lineWidth = Math.max(1.2, 0.045 * R * luz); ctx.strokeStyle = cor(mix(cl, BRANCO, .92), 0.75 + 0.25 * luz); ctx.beginPath(); ctx.arc(cx, cy, R * 0.978, a0, a1); ctx.stroke();
        ctx.shadowBlur = 0;
      }
      ctx.lineCap = 'round';
      ctx.globalCompositeOperation = 'source-over';    }    // ---------- satélites e órbitas
    const co = el.querySelector('canvas.e4-orbitas:not(.e4-orbitas-tras)');
    const coT = el.querySelector('canvas.e4-orbitas-tras');     // atrás do corpo da esfera: a bolinha passa POR BAIXO dela
    // bolinha = MINIATURA da esfera (10/11, Douglas): corpo escuro com a cor nas bordas, malha fina, aro neon claro
    // com aura na cor e um brilho pequeno no alto; sem letra nem símbolo. k = luz (1 na frente, menos atrás).
    function miniEsfera(c2, x, y, rr, corS, k, giro){
      const corC = mix(corS, BRANCO, .55), esc = mix(corS, [0, 0, 0], .72);
      c2.save();
      c2.shadowColor = cor(corS, .85 * k); c2.shadowBlur = rr * 1.1;                 // aura curta na cor
      const g = c2.createRadialGradient(x, y, 0, x, y, rr);
      g.addColorStop(0, cor(esc, k)); g.addColorStop(.55, cor(mix(corS, [0, 0, 0], .5), k)); g.addColorStop(.86, cor(corS, k)); g.addColorStop(1, cor(corC, k));
      c2.fillStyle = g; c2.beginPath(); c2.arc(x, y, rr, 0, 7); c2.fill(); c2.shadowBlur = 0;
      c2.beginPath(); c2.arc(x, y, rr * .97, 0, 7); c2.clip();
      c2.globalCompositeOperation = 'lighter'; c2.lineWidth = Math.max(.5, rr * .045);
      for (let i = 0; i < 3; i++) {                                                 // malha fina girando junto
        const a = giro + i * 1.05; c2.strokeStyle = cor(corC, .45 * k);
        c2.beginPath(); c2.ellipse(x, y, rr * .95, rr * (.25 + .3 * Math.abs(Math.sin(a))), a, 0, Math.PI * 2); c2.stroke(); }
      c2.strokeStyle = cor(corC, .35 * k); c2.beginPath(); c2.ellipse(x, y, rr * .95, rr * .95 * Math.abs(Math.cos(giro)), Math.PI / 2, 0, Math.PI * 2); c2.stroke();
      const gb = c2.createRadialGradient(x, y, rr * .55, x, y, rr);                  // faixa de luz por dentro da borda
      gb.addColorStop(0, cor(corS, 0)); gb.addColorStop(1, cor(corC, .55 * k)); c2.fillStyle = gb; c2.fillRect(x - rr, y - rr, 2 * rr, 2 * rr);
      c2.restore(); c2.save(); c2.globalCompositeOperation = 'lighter';
      c2.shadowColor = cor(corS, k); c2.shadowBlur = rr * .5;                         // aro neon: fio quase branco
      c2.strokeStyle = cor(mix(corC, BRANCO, .6), .9 * k); c2.lineWidth = Math.max(.7, rr * .1); c2.beginPath(); c2.arc(x, y, rr * .96, 0, 7); c2.stroke();
      const gh = c2.createRadialGradient(x - rr * .38, y - rr * .42, 0, x - rr * .38, y - rr * .42, rr * .45);   // brilho do vidro no alto
      gh.addColorStop(0, cor(BRANCO, .7 * k)); gh.addColorStop(1, cor(BRANCO, 0)); c2.fillStyle = gh; c2.fillRect(x - rr, y - rr, 2 * rr, 2 * rr);
      c2.restore(); }
    const orbitas = cfg.orbitas || [];
    let ow = 0, oh = 0;
    function quadroOrbitas(t) {
      if (!co) return; const r = co.getBoundingClientRect(); const d = Math.min(2, devicePixelRatio || 1);
      ow = Math.max(2, Math.round(r.width * d)); oh = Math.max(2, Math.round(r.height * d)); if (co.width !== ow || co.height !== oh) { co.width = ow; co.height = oh; }
      const c2 = co.getContext('2d'); c2.clearRect(0, 0, ow, oh);
      let cT = null; if (coT) { if (coT.width !== ow || coT.height !== oh) { coT.width = ow; coT.height = oh; } cT = coT.getContext('2d'); cT.clearRect(0, 0, ow, oh); }
      const esc = cfg.escalaOrbita || 9;            // o canvas das órbitas tem 300% da caixa (3 raios) = 9 raios achados de largura (era 5: satélites saíam 1,8× longe)
      const Rach = ow / esc;                         // raio achado (círculo da detecção) em px
      const Resf = Rach * rb;                        // raio da esfera de verdade
      const cx = ow / 2, cy = oh / 2;
      orbitas.forEach((o, i) => {
        const a = o.a * Rach, b = o.b * Rach, ang = o.ang * Math.PI / 180;
        const ca = Math.cos(ang), sa = Math.sin(ang);
        const ponto = q => { const px = a * Math.cos(q), py = b * Math.sin(q); return [cx + px * ca - py * sa, cy + px * sa + py * ca, Math.sin(q) * Math.sqrt(Math.max(0, 1 - (b / a) * (b / a)))]; };
        const corS = o.cor || corP; const corSc = mix(corS, BRANCO, .55);
        const rs = Math.max(2, (o.r || 0.04) * Rach);
        // trecho de linha que existe na imagem (arcos medidos); só a parte da frente
        c2.lineWidth = Math.max(0.6, 0.004 * Rach); c2.lineCap = 'round';
        // só os trechos de linha que existem na imagem; sem arco medido, não desenha linha (o satélite anda sozinho)
        (o.arcos || []).forEach(([q0, q1]) => {
          c2.beginPath(); let primeiro = true;
          for (let q = q0; q <= q1; q += 2) { const p = ponto(q * Math.PI / 180);
            const atras = p[2] < 0 && Math.hypot(p[0] - cx, p[1] - cy) < Resf * 1.02;
            if (atras) { primeiro = true; continue; }
            if (primeiro) { c2.moveTo(p[0], p[1]); primeiro = false; } else c2.lineTo(p[0], p[1]); }
          c2.strokeStyle = cor(corSc, 0.55); c2.shadowColor = cor(corS, 0.9); c2.shadowBlur = c2.lineWidth * 3; c2.stroke(); c2.shadowBlur = 0; });
        // satélite percorrendo a órbita inteira; some atrás da esfera grande
        const dur = (o.dur || 12) * 1000, sentido = (o.sentido || 1) * (cfg.sentido || 1);
        const q = PARADO || cfg.parada ? (o.fase || 0) * Math.PI / 180 : ((o.fase || 0) * Math.PI / 180) + sentido * (t / dur) * 2 * Math.PI;
        const p = ponto(q);
        if (o.mini) {
          // metade de trás do anel: desenhada na camada de BAIXO (o corpo da esfera cobre aos poucos pela borda);
          // metade da frente: camada de cima, passando por cima da esfera
          const prof = 0.8 + 0.2 * p[2], rr = Math.max(2, (o.r || 0.04) * Rach) * prof, k = 0.75 + 0.25 * Math.max(0, p[2]);
          const giro = PARADO ? 0.4 : t / 1400;
          if (p[2] < 0) { if (cT) miniEsfera(cT, p[0], p[1], rr, corS, k * 0.9, giro); }
          else miniEsfera(c2, p[0], p[1], rr, corS, k, giro);
          return; }
        const atras = p[2] < 0 && Math.hypot(p[0] - cx, p[1] - cy) < Resf * 1.02;
        if (atras) return;
        const prof = 0.75 + 0.25 * Math.max(0, p[2]);     // mais longe = um pouco menor/escuro
        const rr = rs * prof, lum = (o.lum || 1) * prof;
        // bolinha de vidro: miolo mais escuro na cor, aro claro, brilho pequeno no alto, aura curta em volta
        const g = c2.createRadialGradient(p[0] - rr * .35, p[1] - rr * .35, 0, p[0], p[1], rr);
        g.addColorStop(0, cor(BRANCO, lum)); g.addColorStop(0.18, cor(corSc, lum)); g.addColorStop(0.5, cor(mix(corS, [0, 0, 0], .35), lum)); g.addColorStop(0.85, cor(corS, lum)); g.addColorStop(1, cor(corSc, lum));
        c2.shadowColor = cor(corS, 0.9 * lum); c2.shadowBlur = rr * 1.6;
        c2.fillStyle = g; c2.beginPath(); c2.arc(p[0], p[1], rr, 0, 7); c2.fill(); c2.shadowBlur = 0;
        c2.strokeStyle = cor(mix(corSc, BRANCO, .5), 0.85 * lum); c2.lineWidth = Math.max(0.6, rr * 0.1); c2.stroke();
      });
    }
    function loop(t) { quadro(t); quadroOrbitas(t); if (!PARADO) requestAnimationFrame(loop); }
    requestAnimationFrame(loop);
    addEventListener('resize', () => { medir(); quadro(0); quadroOrbitas(0); });
  }
  document.querySelectorAll('.el.esfera.v4').forEach(montar);
})();
