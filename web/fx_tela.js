// (17/11, doug) EFEITOS DE TELA marcados no editor — cada um só existe porque você marcou (nada se mexe sem estar na lista):
//  • pulso_raio  — RAIO DE PULSO: você arrasta da ORIGEM até a PONTA; um pulso de luz corre por esse caminho (direção e
//                  tamanho = o arrasto). Fonte "imagem": acende o próprio raio desenhado na imagem (escaneado); fonte
//                  "zero": desenha um feixe novo na cor escolhida. Vários feixes = leque em volta da direção.
//  • aneis       — ANÉIS DE LUZ / ÁGUA: a elipse marcada é um anel da imagem; "pulsar" acende esse anel no MESMO tom
//                  (pego da imagem), sutil, por cima; "ondas" solta anéis que crescem do centro, como água.
//  • plasma      — PULSO DE PLASMA: dentro da área (nuvem, montanha), de tempos em tempos nasce um pulso de plasma:
//                  bolha de luz com filamentos que se abre e some (roxo por padrão).
// Respeita o medidor de RAM do CIS: com animações desligadas (body.anim-nenhuma) ou peso leve, nada é desenhado.
(function(){
  const L = window.FX_TELA || []; if (!L.length) return;
  const palco = document.querySelector('.palco'); if (!palco) return;
  const cv = document.createElement('canvas'); cv.id = 'fx-tela'; cv.setAttribute('aria-hidden', 'true');
  cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:6;mix-blend-mode:screen';
  palco.appendChild(cv); const g = cv.getContext('2d');
  const ajustar = () => { const b = palco.getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1); cv.width = Math.max(1, b.width * k); cv.height = Math.max(1, b.height * k); };
  addEventListener('resize', ajustar); ajustar();
  const fundo = new Image(); fundo.src = 'assets/fundo.jpg';
  const num = (v, d) => { const x = parseFloat(v); return isFinite(x) ? x : d; };
  const rgb = h => { const m = /^#?([0-9a-f]{6})$/i.exec(h || ''); if (!m) return [255, 255, 255]; const n = parseInt(m[1], 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  const rgba = (c, a) => `rgba(${c[0]|0},${c[1]|0},${c[2]|0},${Math.max(0, Math.min(1, a)).toFixed(3)})`;
  const parado = () => document.body.classList.contains('anim-nenhuma') || document.body.dataset.peso === 'leve';
  // ---------- raio de pulso
  const tmp = document.createElement('canvas'), tg = tmp.getContext('2d');
  function feixe(e, t, W, H){
    const c = e.raio || {}, de = e.de || [e.caixa[0], e.caixa[1]], ate = e.ate || [e.caixa[0] + e.caixa[2], e.caixa[1] + e.caixa[3]];
    const per = Math.max(.3, num(c.periodo, 2.5)) * 1000, pausa = Math.max(0, num(c.pausa, .6)) * 1000, ciclo = per + pausa;
    const fase = ((t + num(c.atraso, 0) * 1000) % ciclo) / per; if (fase > 1) return;
    const X0 = de[0] * W, Y0 = de[1] * H, X1 = ate[0] * W, Y1 = ate[1] * H, comp = Math.hypot(X1 - X0, Y1 - Y0); if (comp < 2) return;
    const ang0 = Math.atan2(Y1 - Y0, X1 - X0), n = Math.max(1, Math.round(num(c.feixes, 1))), ab = num(c.abertura, 0) * Math.PI / 180;
    const larg = Math.max(1, comp * .02 * num(c.largura, 5) / 5), forca = num(c.forca, 6) / 6, cor = rgb(c.cor || '#ffffff');
    const volta = c.sentido === 'volta', p = volta ? 1 - fase : fase;
    for (let k = 0; k < n; k++) {
      const a = n === 1 ? ang0 : ang0 - ab / 2 + ab * k / (n - 1), ex = Math.cos(a), ey = Math.sin(a);
      const cab = p * comp, cauda = Math.max(0, cab - comp * .45);
      const hx = X0 + ex * cab, hy = Y0 + ey * cab, tx = X0 + ex * cauda, ty = Y0 + ey * cauda;
      const env = Math.sin(Math.PI * fase) * forca;
      if (c.fonte !== 'zero' && fundo.complete && fundo.naturalWidth) {
        // o raio da própria imagem acende: recorta a imagem num feixe estreito que anda e soma por cima
        const R = Math.max(larg * 3, 6), x0 = Math.min(hx, tx) - R, y0 = Math.min(hy, ty) - R, w = Math.abs(hx - tx) + 2 * R, h = Math.abs(hy - ty) + 2 * R;
        tmp.width = Math.max(1, Math.ceil(w)); tmp.height = Math.max(1, Math.ceil(h)); tg.clearRect(0, 0, tmp.width, tmp.height);
        const sx = fundo.naturalWidth / W, sy = fundo.naturalHeight / H;
        tg.globalCompositeOperation = 'source-over'; tg.drawImage(fundo, x0 * sx, y0 * sy, w * sx, h * sy, 0, 0, tmp.width, tmp.height);
        tg.globalCompositeOperation = 'destination-in'; tg.lineCap = 'round';
        const lg = tg.createLinearGradient(tx - x0, ty - y0, hx - x0, hy - y0); lg.addColorStop(0, 'rgba(0,0,0,0)'); lg.addColorStop(.8, 'rgba(0,0,0,1)'); lg.addColorStop(1, 'rgba(0,0,0,.2)');
        tg.strokeStyle = lg; tg.lineWidth = larg * 2.6; tg.beginPath(); tg.moveTo(tx - x0, ty - y0); tg.lineTo(hx - x0, hy - y0); tg.stroke();
        g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = Math.min(1, .9 * env); g.drawImage(tmp, x0, y0); g.globalAlpha = Math.min(1, .5 * env); g.drawImage(tmp, x0, y0); g.restore();
      }
      // núcleo do pulso (as duas fontes): feixe que afina na cauda e uma cabeça mais acesa
      g.save(); g.globalCompositeOperation = 'lighter'; g.lineCap = 'round';
      const lg = g.createLinearGradient(tx, ty, hx, hy); lg.addColorStop(0, rgba(cor, 0)); lg.addColorStop(.85, rgba(cor, .55 * env)); lg.addColorStop(1, rgba(cor, .9 * env));
      g.strokeStyle = lg; g.lineWidth = larg * (c.fonte === 'zero' ? 1 : .5); g.shadowColor = rgba(cor, env); g.shadowBlur = larg * 4;
      g.beginPath(); g.moveTo(tx, ty); g.lineTo(hx, hy); g.stroke();
      const rg = g.createRadialGradient(hx, hy, 0, hx, hy, larg * 3); rg.addColorStop(0, rgba([255, 255, 255], .8 * env)); rg.addColorStop(.35, rgba(cor, .5 * env)); rg.addColorStop(1, rgba(cor, 0));
      g.fillStyle = rg; g.beginPath(); g.arc(hx, hy, larg * 3, 0, 2 * Math.PI); g.fill(); g.restore();
    }
    // origem acende um pouco a cada pulso
    const o = Math.sin(Math.PI * Math.min(1, fase * 3)) * forca * .6, Ro = Math.max(4, comp * .06 * num(c.largura, 5) / 5);
    const og = g.createRadialGradient(X0, Y0, 0, X0, Y0, Ro); og.addColorStop(0, rgba([255, 255, 255], .7 * o)); og.addColorStop(1, rgba(cor, 0));
    g.save(); g.globalCompositeOperation = 'lighter'; g.fillStyle = og; g.beginPath(); g.arc(X0, Y0, Ro, 0, 2 * Math.PI); g.fill(); g.restore();
  }
  // ---------- anéis de luz / água
  function aneis(e, t, W, H){
    const c = e.aneis || {}, [x, y, w, h] = e.caixa, cx = (x + w / 2) * W, cy = (y + h / 2) * H, rx = w / 2 * W, ry = h / 2 * H;
    const cor = rgb(c.cor && c.cor !== 'auto' ? c.cor : (e.cor_auto || '#bfe6ff')), forca = num(c.forca, 4) / 6, per = Math.max(.5, num(c.periodo, 4)) * 1000;
    const esp = Math.max(1, Math.min(rx, ry) * .025 * num(c.espessura, 4) / 4);
    g.save(); g.globalCompositeOperation = 'lighter';
    if ((c.modo || 'pulsar') === 'pulsar') {
      // o anel marcado acende no mesmo tom, devagar (sutil)
      const a = (.5 - .5 * Math.cos(2 * Math.PI * ((t + num(c.atraso, 0) * 1000) % per) / per)) * forca;
      g.strokeStyle = rgba(cor, .55 * a); g.lineWidth = esp; g.shadowColor = rgba(cor, a); g.shadowBlur = esp * 5;
      g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, 2 * Math.PI); g.stroke();
      g.strokeStyle = rgba([255, 255, 255], .25 * a); g.lineWidth = Math.max(.6, esp * .35); g.shadowBlur = 0;
      g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, 2 * Math.PI); g.stroke();
    } else {
      // ondas: anéis que nascem no centro e crescem até a borda marcada, sumindo
      const n = Math.max(1, Math.round(num(c.n, 3)));
      for (let k = 0; k < n; k++) { const f = (((t / per) + k / n) % 1), a = Math.sin(Math.PI * f) * forca;
        g.strokeStyle = rgba(cor, .5 * a); g.lineWidth = esp * (1.4 - f * .8); g.shadowColor = rgba(cor, a); g.shadowBlur = esp * 4;
        g.beginPath(); g.ellipse(cx, cy, Math.max(1, rx * f), Math.max(1, ry * f), 0, 0, 2 * Math.PI); g.stroke(); }
    }
    g.restore();
  }
  // ---------- pulso de plasma
  const PL = new Map();
  function plasma(e, t, W, H){
    const c = e.plasma || {}, [x, y, w, h] = e.caixa, cor = rgb(c.cor || '#b46bff'), forca = num(c.forca, 6) / 6;
    let st = PL.get(e.id); if (!st) { st = {prox: t + 400 + Math.random() * 1500, vivos: []}; PL.set(e.id, st); }
    if (t >= st.prox) {
      const n = Math.max(1, Math.round(num(c.pulsos, 1)));
      for (let k = 0; k < n; k++) {
        const px = (x + w * (.15 + .7 * Math.random())) * W, py = (y + h * (.15 + .7 * Math.random())) * H, R = Math.min(w * W, h * H) * (.16 + .12 * Math.random()) * num(c.tamanho, 5) / 5;
        const fil = []; const nf = 5 + Math.floor(Math.random() * 5);
        for (let i = 0; i < nf; i++) { const a0 = Math.random() * 2 * Math.PI, pts = [];
          for (let s = 0; s <= 8; s++) pts.push([a0 + (Math.random() - .5) * .5 + s * .05, .2 + s / 8 * (.8 + Math.random() * .4)]); fil.push(pts); }
        st.vivos.push({px, py, R, ini: t + k * 120, dur: 650 + Math.random() * 400, fil});
      }
      st.prox = t + 1000 * (num(c.intervalo, 2.5) * (.6 + Math.random() * .8));
    }
    g.save(); g.globalCompositeOperation = 'lighter';
    st.vivos = st.vivos.filter(v => t - v.ini < v.dur);
    for (const v of st.vivos) { const e2 = (t - v.ini) / v.dur; if (e2 < 0) continue;
      const a = Math.sin(Math.PI * Math.min(1, e2 * 1.4)) * forca, R = v.R * (.4 + .9 * e2);
      const rg = g.createRadialGradient(v.px, v.py, 0, v.px, v.py, R); rg.addColorStop(0, rgba([255, 240, 255], .75 * a)); rg.addColorStop(.3, rgba(cor, .6 * a)); rg.addColorStop(1, rgba(cor, 0));
      g.fillStyle = rg; g.beginPath(); g.arc(v.px, v.py, R, 0, 2 * Math.PI); g.fill();
      g.strokeStyle = rgba(cor, .9 * a); g.lineWidth = Math.max(1, R * .045); g.shadowColor = rgba(cor, a); g.shadowBlur = R * .25;
      for (const f of v.fil) { g.beginPath(); f.forEach((q, i) => { const rr = q[1] * R * 1.1, X = v.px + Math.cos(q[0] + e2 * .6) * rr, Y = v.py + Math.sin(q[0] + e2 * .6) * rr * .8;
          i ? g.lineTo(X, Y) : g.moveTo(X, Y); }); g.stroke(); }
    }
    g.restore();
  }
  window.FX_TELA_CONTA = {pulso_raio: 0, aneis: 0, plasma: 0};
  L.forEach(e => window.FX_TELA_CONTA[e.tipo] = (window.FX_TELA_CONTA[e.tipo] || 0) + 1);
  (function loop(t){
    g.clearRect(0, 0, cv.width, cv.height);
    if (!parado()) { const W = cv.width, H = cv.height;
      for (const e of L) { try { if (e.tipo === 'pulso_raio') feixe(e, t, W, H); else if (e.tipo === 'aneis') aneis(e, t, W, H); else if (e.tipo === 'plasma') plasma(e, t, W, H); } catch (er) {} } }
    requestAnimationFrame(loop);
  })(0);
})();
