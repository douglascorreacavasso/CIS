/* CIS · Clone Imagem Site — EFEITOS DE OBJETO (10/11, pedido do Douglas)
   Biblioteca de efeitos que vale para QUALQUER objeto do site (botão, esfera, texto, ícone, painel...).
   Cada objeto pode ter 1 efeito por categoria, guardado em el.fxo = {passar, clicar, sempre, mouse, site, cor, forca}:
     passar  = ao passar o mouse em cima          clicar = ao clicar nele
     sempre  = o tempo todo (em loop)             mouse  = reage ao mouse andando pelo site
     site    = reage a acontecimentos do site (clique em qualquer lugar, abrir, tecla, ficar parado, rolagem)
   Efeitos do site inteiro (cursor): data-cursor-fx no <body> = rastro | faiscas | neon | estrelas.
   O mesmo arquivo roda no editor (prévia ao vivo no painel ✨ efeitos) e no site gerado (assets/fx_objeto.js).
   Ideias juntadas de bibliotecas e técnicas conhecidas de CSS/JS: hover.css, animate.css, magic.css, "magnetic buttons",
   tilt 3D, ripple (Material), confete, glitch, conic-border neon, shine sweep, parallax, cursor trail. Tudo escrito aqui,
   sem biblioteca externa. Respeita "reduzir movimento" do sistema e ?parado=1. */
(function (G) {
  'use strict';
  const CAT = {
    passar: {titulo: 'Ao passar o mouse', icone: '🖱', itens: {
      levantar: 'Levantar (sobe com sombra)', crescer: 'Crescer', encolher: 'Encolher', neon: 'Neon (acende na cor)',
      inclinar3d: 'Inclinar 3D (segue o mouse)', magnetico: 'Magnético (puxa para o mouse)', varredura: 'Faixa de luz passando',
      contorno: 'Contorno neon girando', gelatina: 'Gelatina', balancar: 'Balançar', tremer: 'Tremer', quicar: 'Quicar',
      girar: 'Girar 360°', virar: 'Virar (3D)', arcoiris: 'Arco-íris', sombra_longa: 'Sombra longa colorida', glitch: 'Glitch (falha digital)',
      holofote: 'Holofote (o resto escurece)', afundar: 'Afundar (botão 3D)', aneis: 'Anéis saindo'}},
    clicar: {titulo: 'Ao clicar nele', icone: '👆', itens: {
      ondulacao: 'Ondulação (ripple)', confete: 'Confete', faiscas: 'Faíscas', apertar: 'Apertar (squash)', pulo: 'Pulo',
      giro: 'Giro', flash: 'Flash de luz', choque: 'Onda de choque', estrelas: 'Estrelas subindo', coracoes: 'Corações subindo', tremor: 'Tremor'}},
    sempre: {titulo: 'O tempo todo', icone: '♾', itens: {
      respirar: 'Respirar', flutuar: 'Flutuar', neon_pulsa: 'Neon pulsando', brilho_passa: 'Brilho passando de tempos em tempos',
      aura: 'Aura girando', cintilar: 'Estrelinhas cintilando em volta', balanco_leve: 'Balanço leve', arcoiris_lento: 'Arco-íris lento',
      sombra_danca: 'Sombra dançante', batimento: 'Batimento (coração)', piscar_neon: 'Neon falhando (letreiro)'}},
    mouse: {titulo: 'Com o mouse andando no site', icone: '🧲', itens: {
      seguir: 'Seguir o mouse', seguir_leve: 'Seguir de leve (perto de onde está)', olhar: 'Olhar para o mouse (gira apontando)',
      paralaxe: 'Profundidade (paralaxe)', fugir: 'Fugir do mouse', ima: 'Ímã (atrai quando chega perto)', inclinar: 'Inclinar com o mouse'}},
    site: {titulo: 'Acontecimentos do site', icone: '⚡', itens: {
      clique_pula: 'Clique em qualquer lugar → pula', clique_onda: 'Clique → onda (pula com atraso pela distância)',
      clique_vai: 'Clique → vai até o clique e volta', clique_gira: 'Clique → gira', abrir_cair: 'Ao abrir → cai quicando',
      abrir_zoom: 'Ao abrir → surge do zoom', parado_acena: 'Usuário parado 4 s → acena', tecla_pula: 'Tecla espaço → pula',
      rolagem_aparece: 'Ao rolar até ele → aparece'}},
  };
  const CURSOR = {rastro: 'Rastro de brilho', faiscas: 'Faíscas a cada clique', neon: 'Anel neon seguindo o cursor', estrelas: 'Estrelas no rastro'};
  const CSS = `
.fxo-a,.fxo-b{position:relative;width:100%;height:100%;transform-style:preserve-3d}
.fxo-b{will-change:transform,filter}
.fxo-cam{position:absolute;inset:0;pointer-events:none;overflow:hidden;border-radius:var(--fxo-raio,12%);z-index:5}
.fxo-brilho{position:absolute;top:-20%;bottom:-20%;width:38%;left:-60%;background:linear-gradient(100deg,transparent,rgb(255 255 255 / .75),transparent);
  mix-blend-mode:screen;filter:blur(2px);transform:skewX(-18deg);opacity:0}
.fxo-borda{position:absolute;inset:-3px;border-radius:var(--fxo-raio,12%);pointer-events:none;opacity:0;transition:opacity .25s;z-index:6;padding:3px;
  background:conic-gradient(from var(--fxo-ang,0deg),transparent 0 55%,var(--fxo-c) 70%,#fff 75%,var(--fxo-c) 80%,transparent 95%);
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;
  filter:drop-shadow(0 0 6px var(--fxo-c))}
@property --fxo-ang{syntax:'<angle>';inherits:false;initial-value:0deg}
@keyframes fxo-gira-ang{to{--fxo-ang:360deg}}
.fxo-borda.ligado{opacity:1;animation:fxo-gira-ang 1.6s linear infinite}
.fxo-onda{position:absolute;border-radius:50%;background:radial-gradient(circle,rgb(255 255 255 / .7),var(--fxo-c) 45%,transparent 70%);
  transform:translate(-50%,-50%) scale(0);pointer-events:none;mix-blend-mode:screen}
.fxo-part{position:fixed;left:0;top:0;pointer-events:none;z-index:99999;will-change:transform,opacity}
.fxo-anel{position:fixed;border-radius:50%;border:2px solid var(--fxo-c);box-shadow:0 0 12px var(--fxo-c),inset 0 0 8px var(--fxo-c);
  pointer-events:none;z-index:99998;transform:translate(-50%,-50%)}
.fxo-aura{position:absolute;inset:-14%;border-radius:50%;pointer-events:none;z-index:-1;filter:blur(10px);opacity:.75;mix-blend-mode:screen;
  background:conic-gradient(from 0deg,var(--fxo-c),transparent 30%,var(--fxo-c) 50%,transparent 80%,var(--fxo-c));animation:fxo-girar 4s linear infinite}
body.fxo-holofote .el:not(.fxo-foco){filter:brightness(.42) saturate(.6);transition:filter .35s}
body.fxo-holofote .el.fxo-foco{z-index:999!important}
.el:not(.fxo-foco){transition:filter .35s}
/* o tempo todo (camada A) */
@keyframes fxo-respirar{50%{transform:scale(calc(1 + .006 * var(--fxo-f,5)))}}
@keyframes fxo-flutuar{50%{transform:translateY(calc(-.8% * var(--fxo-f,5)))}}
@keyframes fxo-neon{50%{filter:brightness(1.3) drop-shadow(0 0 calc(2px * var(--fxo-f,5)) var(--fxo-c)) drop-shadow(0 0 calc(4px * var(--fxo-f,5)) var(--fxo-c))}}
@keyframes fxo-balanco{25%{transform:rotate(calc(-.6deg * var(--fxo-f,5)))}75%{transform:rotate(calc(.6deg * var(--fxo-f,5)))}}
@keyframes fxo-hue{to{filter:hue-rotate(360deg)}}
@keyframes fxo-sombra{0%,100%{filter:drop-shadow(-6px 6px 6px var(--fxo-c))}25%{filter:drop-shadow(6px 6px 8px var(--fxo-c))}50%{filter:drop-shadow(6px -6px 6px var(--fxo-c))}75%{filter:drop-shadow(-6px -6px 8px var(--fxo-c))}}
@keyframes fxo-bate{0%,40%,100%{transform:scale(1)}10%,30%{transform:scale(calc(1 + .02 * var(--fxo-f,5)))}20%{transform:scale(.98)}}
@keyframes fxo-letreiro{0%,18%,22%,25%,53%,57%,100%{filter:brightness(1.25) drop-shadow(0 0 10px var(--fxo-c))}20%,24%,55%{filter:brightness(.55)}}
@keyframes fxo-brilho-passa{0%,70%{left:-60%;opacity:0}72%{opacity:1}100%{left:130%;opacity:0}}
@keyframes fxo-girar{to{transform:rotate(360deg)}}
.fxo-s-respirar>.fxo-a{animation:fxo-respirar 3.2s ease-in-out infinite}
.fxo-s-flutuar>.fxo-a{animation:fxo-flutuar 3.6s ease-in-out infinite}
.fxo-s-neon_pulsa>.fxo-a{animation:fxo-neon 2.2s ease-in-out infinite}
.fxo-s-balanco_leve>.fxo-a{animation:fxo-balanco 3s ease-in-out infinite}
.fxo-s-arcoiris_lento>.fxo-a{animation:fxo-hue 9s linear infinite}
.fxo-s-sombra_danca>.fxo-a{animation:fxo-sombra 4s ease-in-out infinite}
.fxo-s-batimento>.fxo-a{animation:fxo-bate 1.6s ease-in-out infinite}
.fxo-s-piscar_neon>.fxo-a{animation:fxo-letreiro 4.5s linear infinite}
.fxo-s-brilho_passa .fxo-brilho{animation:fxo-brilho-passa 4.2s ease-in-out infinite}
.fxo-cursor-neon{position:fixed;left:0;top:0;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;border:2px solid #9be7ff;
  box-shadow:0 0 12px #6cf,inset 0 0 8px #6cf;pointer-events:none;z-index:99999;transition:width .15s,height .15s,margin .15s}
.fxo-cursor-neon.sobre{width:52px;height:52px;margin:-26px 0 0 -26px;border-color:#fff}
@media (prefers-reduced-motion: reduce){.fxo-a,.fxo-brilho,.fxo-aura{animation:none!important}}`;

  const PARADO = () => /[?&]parado=1/.test(location.search) || document.body.classList.contains('anim-nenhuma') ||
    (G.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  const ler = el => { try { return JSON.parse(el.dataset.fxo || '{}') || {}; } catch (e) { return {}; } };
  const rnd = (a, b) => a + Math.random() * (b - a);
  function css(doc) { doc = doc || document; if (doc.getElementById('fxo-css')) return; const s = doc.createElement('style'); s.id = 'fxo-css'; s.textContent = CSS; doc.head.appendChild(s); }
  function corDe(el, f) {
    if (f.cor && f.cor !== 'auto') return f.cor;
    const v = getComputedStyle(el).getPropertyValue('--c').trim(); if (v) return v.replace(/\/\s*[\d.]+\s*\)/, ')');
    return '#8ab4ff'; }
  function raioDe(el) { const t = el.dataset.tipo || '', r = el.getBoundingClientRect();
    if (t === 'esfera' || t === 'particula' || el.classList.contains('esfera')) return '50%';
    if (/botao|campo/.test(t)) return Math.max(4, Math.min(r.width, r.height) / 2) + 'px'; return '12%'; }

  // ---------- partículas (confete, faíscas, estrelas, corações) e anéis
  function particulas(x, y, cor, tipo, n, forca) {
    const k = (forca || 5) / 5, cores = [cor, '#ffffff', '#ffd84d', '#ff6bd5', '#6cf7ff', '#8cff8a'];
    for (let i = 0; i < n; i++) {
      const d = document.createElement('div'); d.className = 'fxo-part';
      let txt = '', w = 6, h = 6, br = '2px', bg = cores[i % cores.length], vida = rnd(700, 1200);
      if (tipo === 'faisca') { w = rnd(2, 3); h = rnd(10, 18); bg = i % 3 ? cor : '#fff'; vida = rnd(380, 650); br = '2px'; }
      if (tipo === 'estrela') txt = '✦'; if (tipo === 'coracao') txt = '❤';
      if (txt) { d.textContent = txt; d.style.cssText = `color:${i % 2 ? cor : '#fff'};font-size:${rnd(12, 22)}px;text-shadow:0 0 8px ${cor}`; }
      else d.style.cssText = `width:${w}px;height:${h}px;background:${bg};border-radius:${br};box-shadow:0 0 6px ${bg}`;
      document.body.appendChild(d);
      const ang = tipo === 'estrela' || tipo === 'coracao' ? rnd(-Math.PI * .8, -Math.PI * .2) : rnd(0, Math.PI * 2);
      const v = (tipo === 'faisca' ? rnd(50, 110) : rnd(60, 170)) * k, dx = Math.cos(ang) * v, dy = Math.sin(ang) * v;
      const queda = tipo === 'confete' ? rnd(60, 140) : tipo === 'faisca' ? 10 : -rnd(20, 60), rot = rnd(-540, 540);
      const rotFaisca = tipo === 'faisca' ? (ang * 180 / Math.PI + 90) : 0;
      d.animate([{transform: `translate(${x}px,${y}px) rotate(${rotFaisca}deg) scale(1)`, opacity: 1},
        {transform: `translate(${x + dx}px,${y + dy + queda}px) rotate(${rotFaisca + (tipo === 'faisca' ? 0 : rot)}deg) scale(${tipo === 'faisca' ? .3 : .7})`, opacity: 0}],
        {duration: vida, easing: 'cubic-bezier(.15,.7,.3,1)', fill: 'forwards'}).finished.then(() => d.remove(), () => d.remove()); } }
  function anel(x, y, cor, tam, dur) { const a = document.createElement('div'); a.className = 'fxo-anel'; a.style.setProperty('--fxo-c', cor);
    a.style.left = x + 'px'; a.style.top = y + 'px'; a.style.width = a.style.height = '10px'; document.body.appendChild(a);
    a.animate([{width: '10px', height: '10px', opacity: .95}, {width: tam + 'px', height: tam + 'px', opacity: 0}], {duration: dur || 700, easing: 'ease-out', fill: 'forwards'})
      .finished.then(() => a.remove(), () => a.remove()); }
  const centro = el => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r]; };

  // ---------- camadas: .el > .fxo-a (o tempo todo) > .fxo-b (passar/clicar) > conteúdo original ; .fxo-cam = luzes por cima
  function embrulhar(el) {
    if (el._fxo) return el._fxo;
    const cs = getComputedStyle(el), a = document.createElement('div'), b = document.createElement('div'), cam = document.createElement('div');
    a.className = 'fxo-a'; b.className = 'fxo-b'; cam.className = 'fxo-cam';
    if (/flex|grid/.test(cs.display)) [a, b].forEach(x => { x.style.display = cs.display; x.style.alignItems = cs.alignItems; x.style.justifyContent = cs.justifyContent; x.style.gap = cs.gap; });
    while (el.firstChild) b.appendChild(el.firstChild);
    const brilho = document.createElement('div'); brilho.className = 'fxo-brilho'; cam.appendChild(brilho);
    const borda = document.createElement('div'); borda.className = 'fxo-borda';
    b.appendChild(cam); b.appendChild(borda); a.appendChild(b); el.appendChild(a);
    el._fxo = {a, b, cam, brilho, borda, limpar: []}; return el._fxo; }
  function desligar(el) { const o = el._fxo; if (!o) return; o.limpar.forEach(fn => { try { fn(); } catch (e) {} }); o.limpar = [];
    [...el.classList].filter(c => c.startsWith('fxo-s-')).forEach(c => el.classList.remove(c));
    o.b.getAnimations().forEach(x => x.cancel()); o.b.style.transform = ''; o.b.style.filter = ''; el.style.translate = ''; el.style.rotate = '';
    o.cam.querySelectorAll('.fxo-onda,.fxo-aura').forEach(x => x.remove()); o.borda.classList.remove('ligado'); }
  const on = (o, alvo, ev, fn, opt) => { alvo.addEventListener(ev, fn, opt); o.limpar.push(() => alvo.removeEventListener(ev, fn, opt)); };

  // ---------- AO PASSAR O MOUSE
  function passar(el, o, nome, cor, F) {
    const b = o.b, k = F / 5; let anim = null, entrou = false;
    const tem = (q, d, e) => { if (anim) anim.cancel(); anim = b.animate(q, {duration: d || 260, easing: e || 'cubic-bezier(.2,.8,.2,1)', fill: 'forwards'}); };
    const sair = () => { if (anim) { const a0 = anim; a0.reverse(); a0.finished.then(() => { if (anim === a0) { a0.cancel(); anim = null; } }, () => {}); } };
    const umaVez = (q, d, e) => { b.animate(q, {duration: d, easing: e || 'ease-in-out'}); };
    const F1 = {
      levantar: () => tem([{transform: 'translateY(0) scale(1)', filter: 'drop-shadow(0 0 0 transparent)'}, {transform: `translateY(${-4 * k}%) scale(${1 + .02 * k})`, filter: `drop-shadow(0 ${6 * k}px ${7 * k}px rgb(0 0 0 / .6))`}]),
      crescer: () => tem([{transform: 'scale(1)'}, {transform: `scale(${1 + .04 * k})`}], 220, 'cubic-bezier(.34,1.56,.64,1)'),
      encolher: () => tem([{transform: 'scale(1)'}, {transform: `scale(${1 - .03 * k})`}]),
      neon: () => tem([{filter: 'brightness(1) drop-shadow(0 0 0 transparent) drop-shadow(0 0 0 transparent)'}, {filter: `brightness(${1 + .06 * k}) drop-shadow(0 0 ${3 * k}px ${cor}) drop-shadow(0 0 ${7 * k}px ${cor})`}]),
      arcoiris: () => { if (anim) anim.cancel(); anim = b.animate([{filter: 'hue-rotate(0deg) saturate(1)'}, {filter: 'hue-rotate(360deg) saturate(1.4)'}], {duration: 1600, iterations: Infinity}); },
      sombra_longa: () => tem([{filter: 'drop-shadow(0 0 0 transparent) drop-shadow(0 0 0 transparent)'}, {filter: `drop-shadow(${2 * k}px ${2 * k}px 0 ${cor}) drop-shadow(${4 * k}px ${4 * k}px ${2 * k}px rgb(0 0 0 / .5))`}]),
      afundar: () => tem([{transform: 'translateY(0) scale(1)', filter: 'brightness(1)'}, {transform: `translateY(${1.2 * k}%) scale(${1 - .012 * k})`, filter: `brightness(${1 - .04 * k})`}], 140),
      gelatina: () => umaVez([{transform: 'scale(1,1)'}, {transform: 'scale(1.18,.82)', offset: .3}, {transform: 'scale(.86,1.14)', offset: .45}, {transform: 'scale(1.08,.92)', offset: .6}, {transform: 'scale(.97,1.03)', offset: .78}, {transform: 'scale(1,1)'}], 750),
      balancar: () => umaVez([{transform: 'rotate(0)'}, {transform: `rotate(${-3 * k}deg)`, offset: .2}, {transform: `rotate(${2.4 * k}deg)`, offset: .4}, {transform: `rotate(${-1.6 * k}deg)`, offset: .6}, {transform: `rotate(${.8 * k}deg)`, offset: .8}, {transform: 'rotate(0)'}], 800),
      tremer: () => umaVez([0, 1, 2, 3, 4, 5, 6, 7, 8].map(i => ({transform: `translate(${i % 2 ? 1.2 * k : -1.2 * k}%, 0)`})).concat([{transform: 'translate(0,0)'}]), 420, 'linear'),
      quicar: () => umaVez([{transform: 'translateY(0)'}, {transform: `translateY(${-6 * k}%)`, offset: .3}, {transform: 'translateY(0)', offset: .55}, {transform: `translateY(${-2.4 * k}%)`, offset: .75}, {transform: 'translateY(0)'}], 700),
      girar: () => umaVez([{transform: 'rotate(0)'}, {transform: 'rotate(360deg)'}], 700, 'cubic-bezier(.5,0,.3,1)'),
      virar: () => umaVez([{transform: 'perspective(600px) rotateY(0)'}, {transform: 'perspective(600px) rotateY(360deg)'}], 800, 'cubic-bezier(.5,0,.3,1)'),
      glitch: () => umaVez([{transform: 'translate(0)', filter: 'none'}, {transform: `translate(${-1.5 * k}%, ${1 * k}%)`, filter: 'hue-rotate(90deg) saturate(2)', offset: .15},
        {transform: `translate(${1.5 * k}%, ${-.6 * k}%)`, filter: 'hue-rotate(-60deg) brightness(1.5)', offset: .3}, {transform: 'translate(0)', filter: 'none', offset: .45},
        {transform: `translate(${1 * k}%, 0) skewX(${4 * k}deg)`, filter: 'contrast(1.6)', offset: .6}, {transform: 'translate(0)', filter: 'none'}], 420, 'steps(6)'),
      varredura: () => o.brilho.animate([{left: '-60%', opacity: 0}, {left: '-40%', opacity: 1, offset: .1}, {left: '130%', opacity: 0}], {duration: 700, easing: 'ease-in-out'}),
      contorno: () => o.borda.classList.add('ligado'),
      holofote: () => { document.body.classList.add('fxo-holofote'); el.classList.add('fxo-foco'); tem([{filter: 'brightness(1)'}, {filter: `brightness(${1 + .04 * k}) drop-shadow(0 0 ${4 * k}px ${cor})`}]); },
      aneis: () => { const solta = () => { const [x, y, r] = centro(el); anel(x, y, cor, Math.max(r.width, r.height) * (1.2 + .1 * k), 900); };
        solta(); o._anel = setInterval(solta, 420); },
    };
    const SAIR = {contorno: () => o.borda.classList.remove('ligado'), holofote: () => { document.body.classList.remove('fxo-holofote'); el.classList.remove('fxo-foco'); sair(); },
      aneis: () => clearInterval(o._anel), arcoiris: () => { if (anim) { anim.cancel(); anim = null; } }};
    if (nome === 'inclinar3d' || nome === 'magnetico') {
      on(o, el, 'pointermove', e => { const [cx, cy, r] = centro(el), dx = (e.clientX - cx) / (r.width / 2), dy = (e.clientY - cy) / (r.height / 2);
        b.style.transition = 'transform .08s';
        b.style.transform = nome === 'inclinar3d' ? `perspective(700px) rotateX(${-dy * 6 * k}deg) rotateY(${dx * 6 * k}deg) scale(1.03)` : `translate(${dx * 4 * k}%, ${dy * 4 * k}%)`; });
      on(o, el, 'pointerleave', () => { b.style.transition = 'transform .45s cubic-bezier(.34,1.56,.64,1)'; b.style.transform = ''; });
      return; }
    if (!F1[nome]) return;
    on(o, el, 'pointerenter', () => { entrou = true; F1[nome](); });
    on(o, el, 'pointerleave', () => { if (!entrou) return; entrou = false; (SAIR[nome] || sair)(); });
    o.limpar.push(() => { clearInterval(o._anel); document.body.classList.remove('fxo-holofote'); el.classList.remove('fxo-foco'); });
  }

  // ---------- AO CLICAR NELE
  function clicar(el, o, nome, cor, F) {
    const b = o.b, k = F / 5;
    const umaVez = (q, d, e) => b.animate(q, {duration: d, easing: e || 'ease-out', composite: 'add'});
    on(o, el, 'pointerdown', e => {
      const [cx, cy, r] = centro(el);
      switch (nome) {
        case 'ondulacao': { const s = document.createElement('span'), br = o.cam.getBoundingClientRect(), t = Math.max(r.width, r.height) * 2.2;
          s.className = 'fxo-onda'; s.style.cssText = `left:${e.clientX - br.left}px;top:${e.clientY - br.top}px;width:${t}px;height:${t}px`;
          o.cam.appendChild(s); s.animate([{transform: 'translate(-50%,-50%) scale(0)', opacity: .85}, {transform: 'translate(-50%,-50%) scale(1)', opacity: 0}], {duration: 650, easing: 'ease-out'}).finished.then(() => s.remove(), () => s.remove()); break; }
        case 'confete': particulas(e.clientX, e.clientY, cor, 'confete', Math.round(18 + 4 * F), F); break;
        case 'faiscas': particulas(e.clientX, e.clientY, cor, 'faisca', Math.round(10 + 2 * F), F); break;
        case 'estrelas': particulas(e.clientX, e.clientY, cor, 'estrela', Math.round(6 + F), F); break;
        case 'coracoes': particulas(e.clientX, e.clientY, cor, 'coracao', Math.round(5 + F), F); break;
        case 'choque': anel(cx, cy, cor, Math.max(r.width, r.height) * (1.6 + .2 * k), 700); setTimeout(() => anel(cx, cy, '#ffffff', Math.max(r.width, r.height) * 1.3, 600), 90); break;
        case 'apertar': umaVez([{transform: 'scale(1,1)'}, {transform: `scale(${1 + .03 * k},${1 - .05 * k})`, offset: .25}, {transform: `scale(${1 - .02 * k},${1 + .03 * k})`, offset: .55}, {transform: 'scale(1,1)'}], 450, 'linear'); break;
        case 'pulo': umaVez([{transform: 'translateY(0) scale(1,1)'}, {transform: `translateY(0) scale(1.06,.9)`, offset: .12}, {transform: `translateY(${-9 * k}%) scale(.95,1.06)`, offset: .45}, {transform: 'translateY(0) scale(1.04,.94)', offset: .82}, {transform: 'translateY(0) scale(1,1)'}], 620, 'ease-in-out'); break;
        case 'giro': umaVez([{transform: 'rotate(0)'}, {transform: 'rotate(360deg)'}], 600, 'cubic-bezier(.5,0,.3,1)'); break;
        case 'flash': b.animate([{filter: `brightness(${1 + .3 * k}) drop-shadow(0 0 ${5 * k}px #fff) drop-shadow(0 0 ${10 * k}px ${cor})`}, {filter: 'brightness(1) drop-shadow(0 0 0 transparent) drop-shadow(0 0 0 transparent)'}], {duration: 520, easing: 'ease-out'}); break;
        case 'tremor': umaVez([0, 1, 2, 3, 4, 5].map(i => ({transform: `translate(${i % 2 ? 1.5 * k : -1.5 * k}%, ${i % 3 ? .6 * k : -.6 * k}%)`})).concat([{transform: 'translate(0,0)'}]), 380, 'linear'); break;
      } });
  }

  // ---------- O TEMPO TODO
  function sempre(el, o, nome, cor, F) {
    el.classList.add('fxo-s-' + nome);
    if (nome === 'aura') { const a = document.createElement('div'); a.className = 'fxo-aura'; o.b.insertBefore(a, o.b.firstChild); }
    if (nome === 'cintilar') { const t = setInterval(() => { if (document.hidden) return; const [cx, cy, r] = centro(el), ang = rnd(0, 6.283), rr = Math.max(r.width, r.height) * rnd(.45, .7);
        const s = document.createElement('div'); s.className = 'fxo-part'; s.textContent = '✦'; s.style.cssText = `color:#fff;font-size:${rnd(6, 13)}px;text-shadow:0 0 6px ${cor},0 0 12px ${cor}`;
        document.body.appendChild(s); const x = cx + Math.cos(ang) * rr, y = cy + Math.sin(ang) * rr;
        s.animate([{transform: `translate(${x}px,${y}px) scale(0) rotate(0)`, opacity: 0}, {transform: `translate(${x}px,${y}px) scale(1) rotate(90deg)`, opacity: 1, offset: .5}, {transform: `translate(${x}px,${y}px) scale(0) rotate(180deg)`, opacity: 0}], {duration: 1100})
          .finished.then(() => s.remove(), () => s.remove()); }, Math.max(140, 700 - 50 * F));
      o.limpar.push(() => clearInterval(t)); }
  }

  // ---------- COM O MOUSE ANDANDO PELO SITE (mexe no próprio .el com translate/rotate, que somam com o resto)
  const MOUSE = {x: -1e4, y: -1e4, tem: false}, ouvintes = new Set();
  let loopMouse = false;
  function garantirMouse() { if (loopMouse) return; loopMouse = true;
    addEventListener('pointermove', e => { MOUSE.x = e.clientX; MOUSE.y = e.clientY; MOUSE.tem = true; }, {passive: true});
    (function passo() { ouvintes.forEach(fn => fn()); requestAnimationFrame(passo); })(); }
  function mouse(el, o, nome, cor, F) {
    garantirMouse(); const k = F / 5; let tx = 0, ty = 0, rot = 0, base = null;
    const fn = () => {
      if (!MOUSE.tem) return; const r = el.getBoundingClientRect();
      if (!base || nome === 'olhar' || nome === 'inclinar') base = [r.left + r.width / 2 - tx, r.top + r.height / 2 - ty];
      const [bx, by] = base, dx = MOUSE.x - bx, dy = MOUSE.y - by, d = Math.hypot(dx, dy), R = Math.max(r.width, r.height);
      let alvoX = 0, alvoY = 0, lerp = .12;
      if (nome === 'seguir') { alvoX = dx; alvoY = dy; lerp = .02 + .02 * k; }
      else if (nome === 'seguir_leve') { const m = R * .12 * k; alvoX = Math.max(-m, Math.min(m, dx * .08)); alvoY = Math.max(-m, Math.min(m, dy * .08)); }
      else if (nome === 'paralaxe') { const W = innerWidth, H = innerHeight; alvoX = -(MOUSE.x / W - .5) * Math.min(14, R * .14) * k; alvoY = -(MOUSE.y / H - .5) * Math.min(14, R * .14) * k; }
      else if (nome === 'fugir') { const zona = R * (1 + .25 * k); if (d < zona && d > 0) { const f = (zona - d) / zona; alvoX = -dx / d * zona * f * 1.2; alvoY = -dy / d * zona * f * 1.2; } lerp = .18; }
      else if (nome === 'ima') { const zona = R * (1.6 + .3 * k); if (d < zona) { const f = (zona - d) / zona; alvoX = dx * .35 * f; alvoY = dy * .35 * f; } lerp = .15; }
      else if (nome === 'olhar') { const a = Math.atan2(dy, dx) * 180 / Math.PI; let dif = a - rot; dif = ((dif + 540) % 360) - 180; rot += dif * .15; el.style.rotate = rot.toFixed(2) + 'deg'; return; }
      else if (nome === 'inclinar') { const W = innerWidth, H = innerHeight, ax = (MOUSE.y / H - .5), ay = (MOUSE.x / W - .5), ang = Math.hypot(ax, ay) * 24 * k;
        el.style.rotate = `${(-ax).toFixed(3)} ${ay.toFixed(3)} 0 ${ang.toFixed(2)}deg`; return; }
      tx += (alvoX - tx) * lerp; ty += (alvoY - ty) * lerp; el.style.translate = `${tx.toFixed(1)}px ${ty.toFixed(1)}px`; };
    ouvintes.add(fn); o.limpar.push(() => { ouvintes.delete(fn); el.style.translate = ''; el.style.rotate = ''; });
  }

  // ---------- ACONTECIMENTOS DO SITE
  function site(el, o, nome, cor, F) {
    const b = o.b, k = F / 5;
    const pula = (atraso) => b.animate([{transform: 'translateY(0) scale(1,1)'}, {transform: 'scale(1.05,.92)', offset: .12}, {transform: `translateY(${-8 * k}%) scale(.96,1.05)`, offset: .45}, {transform: 'translateY(0) scale(1.03,.96)', offset: .8}, {transform: 'translateY(0) scale(1,1)'}],
      {duration: 600, delay: atraso || 0, easing: 'ease-in-out', composite: 'add'});
    const fora = e => !el.contains(e.target);
    if (nome === 'clique_pula') on(o, document, 'pointerdown', e => { if (fora(e)) pula(0); });
    else if (nome === 'clique_onda') on(o, document, 'pointerdown', e => { if (!fora(e)) return; const [cx, cy] = centro(el); pula(Math.hypot(e.clientX - cx, e.clientY - cy) * 1.1); });
    else if (nome === 'clique_gira') on(o, document, 'pointerdown', e => { if (fora(e)) b.animate([{transform: 'rotate(0)'}, {transform: 'rotate(360deg)'}], {duration: 700, easing: 'cubic-bezier(.5,0,.3,1)', composite: 'add'}); });
    else if (nome === 'clique_vai') on(o, document, 'pointerdown', e => { if (!fora(e)) return; const [cx, cy] = centro(el), dx = e.clientX - cx, dy = e.clientY - cy;
      el.animate([{translate: '0px 0px'}, {translate: `${dx}px ${dy}px`, offset: .45}, {translate: `${dx}px ${dy}px`, offset: .55}, {translate: '0px 0px'}], {duration: 1300 - 60 * F, easing: 'cubic-bezier(.45,0,.25,1)', composite: 'add'});
      setTimeout(() => particulas(e.clientX, e.clientY, cor, 'faisca', 10, F), (1300 - 60 * F) * .45); });
    else if (nome === 'tecla_pula') on(o, document, 'keydown', e => { if (e.key === ' ' && !/input|textarea/i.test((e.target.tagName || ''))) pula(0); });
    else if (nome === 'abrir_cair') b.animate([{transform: 'translateY(-120vh)', opacity: 0}, {transform: 'translateY(0)', opacity: 1, offset: .55}, {transform: `translateY(${-5 * k}%)`, offset: .72}, {transform: 'translateY(0)', offset: .86}, {transform: `translateY(${-1.5 * k}%)`, offset: .93}, {transform: 'translateY(0)'}],
      {duration: 1500, delay: 300 + Math.random() * 500, easing: 'ease-in', fill: 'backwards'});
    else if (nome === 'abrir_zoom') b.animate([{transform: 'scale(0)', opacity: 0, filter: 'blur(8px)'}, {transform: 'scale(1.08)', opacity: 1, filter: 'blur(0)', offset: .7}, {transform: 'scale(1)', opacity: 1, filter: 'blur(0)'}],
      {duration: 900, delay: 200 + Math.random() * 400, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards'});
    else if (nome === 'rolagem_aparece') { b.style.opacity = '0'; const io = new IntersectionObserver(es => es.forEach(x => { if (!x.isIntersecting) return; io.disconnect();
        b.style.opacity = ''; b.animate([{transform: 'translateY(18%)', opacity: 0}, {transform: 'translateY(0)', opacity: 1}], {duration: 700, easing: 'cubic-bezier(.2,.8,.2,1)'}); }), {threshold: .3});
      io.observe(el); o.limpar.push(() => { io.disconnect(); b.style.opacity = ''; }); }
    else if (nome === 'parado_acena') { let t = null; const acena = () => { b.animate([{transform: 'rotate(0)'}, {transform: `rotate(${-6 * k}deg)`, offset: .2}, {transform: `rotate(${5 * k}deg)`, offset: .4}, {transform: `rotate(${-4 * k}deg)`, offset: .6}, {transform: `rotate(${3 * k}deg)`, offset: .8}, {transform: 'rotate(0)'}], {duration: 900, composite: 'add'}); t = setTimeout(acena, 4000); };
      const mexeu = () => { clearTimeout(t); t = setTimeout(acena, 4000); }; mexeu();
      on(o, document, 'pointermove', mexeu, {passive: true}); on(o, document, 'keydown', mexeu); o.limpar.push(() => clearTimeout(t)); }
  }

  // ---------- ligar um objeto
  function ligar(el, cfg) {
    if (!el) return; css(); const f = cfg || ler(el); desligar(el);
    if (!f || !(f.passar || f.clicar || f.sempre || f.mouse || f.site)) return;
    if (PARADO()) return;
    const o = embrulhar(el), cor = corDe(el, f), F = Math.max(1, Math.min(10, +f.forca || 5));
    el.style.setProperty('--fxo-c', cor); el.style.setProperty('--fxo-f', F); el.style.setProperty('--fxo-raio', raioDe(el));
    if (f.passar || f.clicar) el.style.pointerEvents = 'auto';
    if (f.passar) passar(el, o, f.passar, cor, F);
    if (f.clicar) { clicar(el, o, f.clicar, cor, F); el.style.cursor = 'pointer'; }
    if (f.sempre) sempre(el, o, f.sempre, cor, F);
    if (f.mouse) mouse(el, o, f.mouse, cor, F);
    if (f.site) site(el, o, f.site, cor, F);
  }
  // ---------- efeitos do cursor (site inteiro)
  function cursor(tipo) {
    if (!tipo || PARADO()) return; css();
    const corC = getComputedStyle(document.body).getPropertyValue('--fxo-cursor').trim() || '#8fd8ff';
    if (tipo === 'faiscas') addEventListener('pointerdown', e => particulas(e.clientX, e.clientY, corC, 'faisca', 14, 5));
    if (tipo === 'rastro' || tipo === 'estrelas') { let ult = 0; addEventListener('pointermove', e => { const t = performance.now(); if (t - ult < (tipo === 'rastro' ? 16 : 45)) return; ult = t;
        const d = document.createElement('div'); d.className = 'fxo-part';
        if (tipo === 'rastro') d.style.cssText = `width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:${corC};box-shadow:0 0 10px ${corC},0 0 20px ${corC}`;
        else { d.textContent = '✦'; d.style.cssText = `color:#fff;font-size:${rnd(8, 14)}px;text-shadow:0 0 8px ${corC}`; }
        document.body.appendChild(d); const x = e.clientX, y = e.clientY;
        d.animate([{transform: `translate(${x}px,${y}px) scale(1)`, opacity: .9}, {transform: `translate(${x + rnd(-8, 8)}px,${y + (tipo === 'estrelas' ? 18 : 0)}px) scale(.1)`, opacity: 0}], {duration: tipo === 'rastro' ? 520 : 900, easing: 'ease-out'})
          .finished.then(() => d.remove(), () => d.remove()); }, {passive: true}); }
    if (tipo === 'neon') { const c = document.createElement('div'); c.className = 'fxo-cursor-neon'; document.body.appendChild(c); let x = -100, y = -100, cx = x, cy = y;
      addEventListener('pointermove', e => { x = e.clientX; y = e.clientY; c.classList.toggle('sobre', !!(e.target.closest && e.target.closest('[data-clicavel],button,a,.botao-css'))); }, {passive: true});
      (function p() { cx += (x - cx) * .25; cy += (y - cy) * .25; c.style.transform = `translate(${cx}px,${cy}px)`; requestAnimationFrame(p); })(); }
  }
  function iniciar(raiz) { css(); (raiz || document).querySelectorAll('[data-fxo]').forEach(el => { try { ligar(el); } catch (e) { console.warn('efeito', el.id, e); } });
    cursor(document.body.dataset.cursorFx); }
  G.FXO = {CAT, CURSOR, ligar, desligar, iniciar, css, particulas, anel};
})(window);
