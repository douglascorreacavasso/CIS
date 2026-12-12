// (07/12, Claude, pedido do doug: "efeitos tridimensionais para serem adicionados") EFEITOS 3D DO SITE — código próprio,
// só CSS 3D e JavaScript puro (nenhuma biblioteca, nada baixado). Cada efeito só existe porque foi MARCADO no editor
// (grupo "Efeitos 3D" da barra) e aparece na lista de elementos; nada se mexe sem estar marcado.
//   tilt3d ...... a peça inclina para onde o mouse vai (brilho suave por cima)
//   virar3d ..... a peça vira e mostra o verso (texto) ao clicar ou ao passar o mouse
//   camada3d .... a peça é uma camada com profundidade: anda com o mouse e/ou com a rolagem (paralaxe por camadas)
//   cubo3d ...... cubo que gira (sozinho e/ou arrastando); a frente é o desenho da imagem
//   anel3d ...... carrossel 3D em anel; a fileira marcada é cortada em painéis iguais
//   rolagem3d ... a peça chega do fundo / levanta / abre como porta conforme a página rola até ela
// A peça usa o pedaço da imagem que foi marcado (cfg.img); por baixo fica a "cova" (o mesmo pedaço escurecido), para o
// lugar não mostrar a figura duas vezes. Respeita "reduzir movimento" do sistema, ?parado=1 e o peso leve do medidor de RAM.
(function () {
  'use strict';
  const L = [...document.querySelectorAll('.cc[data-x3]')]; if (!L.length) return;
  const num = (v, d) => { const x = parseFloat(v); return isFinite(x) ? x : d; };
  const lim = (v, a, b) => Math.max(a, Math.min(b, v));
  const cfg = el => { try { return JSON.parse(el.dataset.cfg || '{}'); } catch (e) { return {}; } };
  const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const reduz = (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) || /[?&]parado=1/.test(location.search);
  const parado = () => reduz || document.body.classList.contains('anim-nenhuma') || document.body.dataset.peso === 'leve';
  const st = document.createElement('style'); st.textContent = `
.cc[data-x3]{overflow:visible!important;border-radius:0!important;background:none!important;border:0!important;-webkit-backdrop-filter:none!important;backdrop-filter:none!important;--x3r:.5em}
.x3-cena{position:absolute;inset:0;perspective:900px;-webkit-perspective:900px}
.x3-cova{position:absolute;inset:0;border-radius:var(--x3r);background:#0c0b1a center/100% 100% no-repeat;filter:brightness(.32) saturate(.7);box-shadow:inset 0 0 1.2em rgba(0,0,0,.6)}
.x3-face{position:absolute;inset:0;border-radius:var(--x3r);background:linear-gradient(135deg,var(--cc1),var(--cc2));background-size:100% 100%;background-repeat:no-repeat;display:grid;place-items:center;text-align:center;
  padding:.5em;box-sizing:border-box;color:#fff;font-weight:600;line-height:1.25;text-shadow:0 1px 3px rgba(0,0,0,.45);box-shadow:0 .5em 1.4em rgba(0,0,0,.32);will-change:transform;transform-origin:50% 50%;
  -webkit-backface-visibility:hidden;backface-visibility:hidden;overflow:hidden;user-select:none}
.x3-face.x3-img{padding:0;color:transparent;text-shadow:none}
.x3-luz{position:absolute;inset:0;border-radius:inherit;pointer-events:none;opacity:0;transition:opacity .3s}
.x3-gira{position:absolute;inset:0;transform-style:preserve-3d;-webkit-transform-style:preserve-3d;transition:transform .7s cubic-bezier(.3,.7,.2,1);cursor:pointer}
.x3-verso{background:var(--x3v,#241d55);color:#f4f1ff;font-weight:500;padding:.8em;white-space:pre-line}
.x3-cubo{position:absolute;left:50%;top:50%;width:0;height:0;transform-style:preserve-3d;-webkit-transform-style:preserve-3d}
.x3-cubo .x3-face{inset:auto;left:calc(var(--l) / -2);top:calc(var(--l) / -2);width:var(--l);height:var(--l);-webkit-backface-visibility:visible;backface-visibility:visible;border-radius:.3em;box-shadow:inset 0 0 0 1px rgba(255,255,255,.18)}
.x3-anel{position:absolute;left:50%;top:50%;width:0;height:0;transform-style:preserve-3d;-webkit-transform-style:preserve-3d}
.x3-anel .x3-face{inset:auto;-webkit-backface-visibility:visible;backface-visibility:visible;border-radius:.4em;box-shadow:inset 0 0 0 1px rgba(255,255,255,.2),0 .4em 1em rgba(0,0,0,.3);cursor:pointer}
.x3-pega{cursor:grab;touch-action:pan-y}.x3-pega.x3-arr{cursor:grabbing}`;
  document.head.appendChild(st);
  const novo = (pai, cls, tag) => { const d = document.createElement(tag || 'div'); d.className = cls; pai.appendChild(d); return d; };
  const fundoImg = c => c.img ? `url("${c.img}")` : '';
  // peça = cova (o lugar escurecido) + cena com perspectiva + face (o desenho que se mexe)
  function peca(el, c, op) { op = op || {};
    if (c.img && op.cova !== false) { const cv = novo(el, 'x3-cova'); cv.style.backgroundImage = fundoImg(c); }
    const cena = novo(el, 'x3-cena'); const f = novo(op.em ? op.em(cena) : cena, 'x3-face');
    if (c.img) { f.classList.add('x3-img'); f.style.backgroundImage = fundoImg(c); } else f.innerHTML = esc(op.texto != null ? op.texto : c.texto);
    return {cena, f}; }
  const camadas = [], rolam = [];
  const ini = {
    tilt3d(el, c) { const {f} = peca(el, c), luz = novo(f, 'x3-luz', 'i'), F = lim(num(c.forca, 12), 0, 40), S = 1 + lim(num(c.levantar, 4), 0, 30) / 100;
      // o clique atravessa a peça (o botão da imagem que está embaixo continua funcionando): o mouse é lido na página
      el.style.pointerEvents = 'none'; let dentro = false;
      const sair = () => { if (!dentro) return; dentro = false; f.style.transition = 'transform .55s ease'; f.style.transform = ''; luz.style.opacity = '0'; };
      addEventListener('pointermove', e => { const r = el.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) return sair();
        dentro = true; const dx = (e.clientX - r.left) / r.width - .5, dy = (e.clientY - r.top) / r.height - .5;
        f.style.transition = 'transform .09s linear'; f.style.transform = `rotateY(${(dx * F).toFixed(2)}deg) rotateX(${(-dy * F).toFixed(2)}deg) scale(${S})`;
        if (c.brilho !== false) { luz.style.opacity = '1'; luz.style.background = `radial-gradient(circle at ${((dx + .5) * 100).toFixed(1)}% ${((dy + .5) * 100).toFixed(1)}%,rgba(255,255,255,.26),rgba(255,255,255,0) 58%)`; } 
      }, {passive: true}); document.addEventListener('pointerleave', sair); },
    virar3d(el, c) { let gira; const {f} = peca(el, c, {texto: c.frente, em: cena => (gira = novo(cena, 'x3-gira'))});
      const v = novo(gira, 'x3-face x3-verso'); v.textContent = c.verso || ''; v.style.setProperty('--x3v', c.cor_verso || '#241d55');
      const eixo = c.eixo === 'x' ? 'X' : 'Y'; v.style.transform = `rotate${eixo}(180deg)`; f.style.boxShadow = v.style.boxShadow = '0 .4em 1.2em rgba(0,0,0,.3)';
      let virado = false; const por = s => { virado = s; gira.style.transform = s ? `rotate${eixo}(180deg)` : ''; el.setAttribute('aria-pressed', s ? 'true' : 'false'); };
      el.setAttribute('role', 'button'); el.tabIndex = 0; el.setAttribute('aria-label', 'cartão que vira');
      if (c.quando === 'mouse') { el.addEventListener('pointerenter', () => por(true)); el.addEventListener('pointerleave', () => por(false)); }
      el.addEventListener('click', () => { if (c.quando !== 'mouse' || !matchMedia('(hover: hover)').matches) por(!virado); });
      el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); por(!virado); } }); },
    camada3d(el, c) { const {f} = peca(el, c); f.style.transition = 'transform .18s ease-out'; el.style.pointerEvents = 'none';
      camadas.push({f, p: lim(num(c.profundidade, 4), -10, 10), com: c.com || 'mouse'}); },
    cubo3d(el, c) { const cena = novo(el, 'x3-cena x3-pega'), cubo = novo(cena, 'x3-cubo'), T = String(c.itens || '').split('\n').map(t => t.trim()).filter(Boolean).slice(0, 5);
      const faces = [0, 1, 2, 3, 4, 5].map(k => { const f = novo(cubo, 'x3-face'); const tx = k === 0 ? '' : T[k - 1];
        if (c.img && (k === 0 || !T.length)) { f.classList.add('x3-img'); f.style.backgroundImage = fundoImg(c); }
        else { f.textContent = tx || (k === 0 ? (T[0] || 'Cubo') : ''); f.style.background = `linear-gradient(${120 + k * 40}deg,var(--cc1),var(--cc2))`; f.style.filter = `brightness(${(.78 + .07 * (k % 4)).toFixed(2)})`; }
        return f; });
      let l = 0; const medir = () => { const r = el.getBoundingClientRect(); l = Math.max(20, Math.min(r.width, r.height) * .56); cubo.style.setProperty('--l', l + 'px'); cena.style.perspective = (l * 4.2) + 'px';
        const z = `translateZ(${l / 2}px)`; faces.forEach((f, k) => f.style.transform = (k < 4 ? `rotateY(${k * 90}deg) ` : `rotateX(${k === 4 ? 90 : -90}deg) `) + z); };
      medir(); addEventListener('resize', medir);
      let rx = -18, ry = 28, arr = null, t0 = performance.now(); const vel = 360 / Math.max(3, num(c.tempo, 14));
      const pinta = () => { cubo.style.transform = `rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg)`; }; pinta();
      if (c.girar !== 'sozinho') { cena.addEventListener('pointerdown', e => { arr = {x: e.clientX, y: e.clientY, rx, ry}; cena.setPointerCapture(e.pointerId); cena.classList.add('x3-arr'); });
        cena.addEventListener('pointermove', e => { if (!arr) return; ry = arr.ry + (e.clientX - arr.x) * .5; rx = lim(arr.rx - (e.clientY - arr.y) * .5, -80, 80); pinta(); });
        ['pointerup', 'pointercancel'].forEach(n => cena.addEventListener(n, () => { arr = null; cena.classList.remove('x3-arr'); })); } else cena.classList.remove('x3-pega');
      if (c.girar !== 'arrastar') { const f = t => { const dt = Math.min(.1, (t - t0) / 1000); t0 = t; if (!arr && !parado()) { ry += vel * dt; pinta(); } requestAnimationFrame(f); }; requestAnimationFrame(f); } },
    anel3d(el, c) { const T = String(c.itens || '').split('\n').map(t => t.trim()).filter(Boolean);
      const N = lim(Math.round(T.length >= 3 && !c.img ? T.length : num(c.partes, 5)), 3, 12), cena = novo(el, 'x3-cena' + (c.arrastar !== false ? ' x3-pega' : '')), anel = novo(cena, 'x3-anel');
      if (c.img) { const cv = document.createElement('div'); cv.className = 'x3-cova'; cv.style.backgroundImage = fundoImg(c); el.insertBefore(cv, cena); }
      const P = []; for (let k = 0; k < N; k++) { const f = novo(anel, 'x3-face');
        if (c.img) { f.classList.add('x3-img'); f.style.backgroundImage = fundoImg(c); f.style.backgroundSize = (N * 100) + '% 100%'; f.style.backgroundPosition = (N > 1 ? k / (N - 1) * 100 : 0) + '% 0'; if (T[k]) { f.classList.remove('x3-img'); f.style.color = '#fff'; f.textContent = T[k]; f.style.alignItems = 'end'; } }
        else { f.textContent = T[k] || String(k + 1); f.style.background = `linear-gradient(${130 + k * 25}deg,var(--cc1),var(--cc2))`; }
        P.push(f); }
      let raio = 0, a = 0, alvo = null, arr = null, pausa = false, t0 = performance.now(); const passo = 360 / N, vel = 360 / Math.max(4, num(c.tempo, 20));
      const medir = () => { const r = el.getBoundingClientRect(), pw = Math.max(24, r.width * (N <= 4 ? .42 : .34)), ph = Math.max(20, r.height * .78); raio = pw / 2 / Math.tan(Math.PI / N) + 6;
        cena.style.perspective = Math.max(500, raio * 3.4) + 'px'; P.forEach((f, k) => { f.style.width = pw + 'px'; f.style.height = ph + 'px'; f.style.left = (-pw / 2) + 'px'; f.style.top = (-ph / 2) + 'px'; f.style.transform = `rotateY(${k * passo}deg) translateZ(${raio.toFixed(1)}px)`; }); pinta(); };
      const pinta = () => { anel.style.transform = `translateZ(${(-raio).toFixed(1)}px) rotateY(${a.toFixed(2)}deg)`; };
      medir(); addEventListener('resize', medir);
      P.forEach((f, k) => f.addEventListener('click', () => { if (arr && arr.andou) return; const d = (((-k * passo - a) % 360) + 540) % 360 - 180; alvo = a + d; }));
      if (c.arrastar !== false) { cena.addEventListener('pointerdown', e => { arr = {x: e.clientX, a, andou: false}; });
        addEventListener('pointermove', e => { if (!arr) return; const d = e.clientX - arr.x; if (Math.abs(d) > 4) { arr.andou = true; cena.classList.add('x3-arr'); alvo = null; a = arr.a + d * .35; pinta(); } });
        addEventListener('pointerup', () => { if (arr) setTimeout(() => { arr = null; cena.classList.remove('x3-arr'); }, 0); }); }
      if (c.pausar !== false) { el.addEventListener('pointerenter', () => pausa = true); el.addEventListener('pointerleave', () => pausa = false); }
      const f = t => { const dt = Math.min(.1, (t - t0) / 1000); t0 = t;
        if (alvo !== null) { a += (alvo - a) * Math.min(1, dt * 6); if (Math.abs(alvo - a) < .2) { a = alvo; alvo = null; } pinta(); }
        else if (!arr && !pausa && !parado()) { a -= vel * dt; pinta(); }
        requestAnimationFrame(f); }; requestAnimationFrame(f); },
    rolagem3d(el, c) { const {f} = peca(el, c); el.style.pointerEvents = 'none'; rolam.push({el, f, modo: c.modo || 'aproximar', F: lim(num(c.forca, 5), 1, 10) / 5}); },
  };
  L.forEach(el => { const c = cfg(el); try { (ini[c.tipo] || (() => {}))(el, c); } catch (e) { console.warn('CIS efeito 3D', el.id, e); } });
  // ---------- paralaxe por camadas: uma conta só para todas as camadas da página
  if (camadas.length) { let mx = 0, my = 0, pend = false;
    const rol = () => { const H = document.documentElement.scrollHeight - innerHeight; return H > 4 ? scrollY / H - .5 : 0; };
    const pinta = () => { pend = false; const s = rol(), ok = !parado();
      camadas.forEach(k => { const m = ok && k.com !== 'rolagem' ? 1 : 0, r = ok && k.com !== 'mouse' ? 1 : 0;
        const x = -mx * k.p * 7 * m, y = -my * k.p * 7 * m - s * k.p * 26 * r;
        k.f.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) scale(${(1 + Math.max(0, k.p) * .004).toFixed(4)})`; }); };
    const pedir = () => { if (!pend) { pend = true; requestAnimationFrame(pinta); } };
    addEventListener('pointermove', e => { mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5; pedir(); }, {passive: true});
    addEventListener('scroll', pedir, {passive: true}); pinta(); }
  // ---------- profundidade na rolagem: p = 0 (ainda longe) … 1 (chegou). Página que não rola: toca uma vez ao abrir
  if (rolam.length) { const rola = () => document.documentElement.scrollHeight - innerHeight > 40;
    const por = (k, p) => { const q = 1 - p, F = k.F;
      k.f.style.transformOrigin = k.modo === 'abrir' ? '0 50%' : k.modo === 'inclinar' ? '50% 100%' : '50% 50%';
      k.f.style.transform = p >= .999 ? '' : k.modo === 'inclinar' ? `rotateX(${(q * 62 * F).toFixed(2)}deg)` : k.modo === 'abrir' ? `rotateY(${(-q * 78 * F).toFixed(2)}deg)` : `translateZ(${(-q * 420 * F).toFixed(1)}px)`;
      k.f.style.opacity = (.2 + .8 * p).toFixed(3); };
    const medir = () => rolam.forEach(k => { const r = k.el.getBoundingClientRect(); por(k, parado() ? 1 : lim((innerHeight - r.top) / (innerHeight * .7), 0, 1)); });
    if (rola()) { addEventListener('scroll', medir, {passive: true}); addEventListener('resize', medir); medir(); }
    else if (parado()) rolam.forEach(k => por(k, 1));
    else { const t0 = performance.now(); const f = t => { const p = lim((t - t0 - 250) / 1100, 0, 1), s = 1 - Math.pow(1 - p, 3); rolam.forEach(k => por(k, s)); if (p < 1) requestAnimationFrame(f); }; rolam.forEach(k => por(k, 0)); requestAnimationFrame(f); } }
})();
