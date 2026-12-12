// (07/12, Claude, pedido do doug: "efeitos para fazer mini joguinhos dentro dos sites") PEÇAS DE MINI JOGO DO SITE —
// código próprio (JavaScript puro + canvas), nenhuma biblioteca, nada baixado. Cada peça só existe porque foi MARCADA
// no editor (grupo "Mini jogos" da barra). As peças conversam por um estado só, o CIS_JOGO (o mesmo objeto que já tem
// CIS_JOGO.barra, CIS_JOGO.controle e CIS_JOGO.fila):
//   CIS_JOGO.estado ............ {pontos, vidas, tempo, meta, rodando, acabou}
//   CIS_JOGO.iniciar() ......... começa/recomeça (zera pontos, devolve vidas, liga o cronômetro)
//   CIS_JOGO.pontuar(n) ........ soma (ou tira) pontos        CIS_JOGO.perderVida(n) ... tira vidas
//   CIS_JOGO.fim(motivo, msg) .. termina (vitoria | derrota | tempo | quiz)
//   document 'jogo' ............ acontecimento a cada mudança: detail = {tipo: inicio|pontos|vidas|tempo|fim, estado}
// Peças: jogo_botao, placar, vidas, cronometro, alvo, peca_arrastar + zona_soltar, colisao, quiz, roleta, barra_jogo_prog.
// Regra: com o Botão Jogar na página o jogo só começa nele; sem ele, começa na primeira jogada.
(function () {
  'use strict';
  const L = [...document.querySelectorAll('.cc[data-jg]')]; if (!L.length) return;
  const palco = document.querySelector('.palco') || document.body;
  const num = (v, d) => { const x = parseFloat(String(v).replace(',', '.')); return isFinite(x) ? x : d; };
  const lim = (v, a, b) => Math.max(a, Math.min(b, v));
  const cfgDe = el => { try { return JSON.parse(el.dataset.cfg || '{}'); } catch (e) { return {}; } };
  const novo = (pai, cls, tag, txt) => { const d = document.createElement(tag || 'div'); d.className = cls || ''; if (txt != null) d.textContent = txt; pai.appendChild(d); return d; };
  const st = document.createElement('style'); st.textContent = `
.cc[data-jg]{overflow:visible!important;border-radius:.7em;background:none;border:0;display:grid;place-items:center;text-align:center;user-select:none;-webkit-user-select:none}
.jg-cx{width:100%;height:100%;box-sizing:border-box;display:flex;align-items:center;justify-content:center;gap:.5em;padding:.2em .7em;border-radius:.7em;background:rgba(20,17,48,.72);border:1px solid rgba(255,255,255,.16);
  color:#f4f1ff;-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);font-variant-numeric:tabular-nums;white-space:nowrap}
.jg-cx small{opacity:.75;font-size:.8em}.jg-cx b{font-size:1.35em}.jg-rec{font-size:.72em;opacity:.7;margin-left:.3em}
.jg-vd i{font-style:normal;font-size:1.3em;color:#ff8fa8;transition:opacity .3s,transform .3s}.jg-vd i.fora{opacity:.22;transform:scale(.8);color:#c9c4e6}
.jg-bt{width:100%;height:100%;border:0;border-radius:.7em;cursor:pointer;font:inherit;font-weight:700;font-size:1.1em;color:#fff;background:var(--cc1);background:linear-gradient(180deg,var(--cc1),color-mix(in srgb,var(--cc1) 62%,#1a1440));box-shadow:0 .25em .9em rgba(0,0,0,.3);transition:transform .15s,filter .15s}
.jg-bt:hover{filter:brightness(1.1);transform:translateY(-1px)}.jg-bt:active{transform:translateY(1px)}.jg-bt.chama{outline:2px solid #ffe9a8;outline-offset:3px}
.jg-cova{position:absolute;inset:0;border-radius:.5em;background:#0c0b1a center/100% 100% no-repeat;filter:brightness(.3) saturate(.6)}
.jg-spr{position:absolute;inset:0;border-radius:.5em;background:center/100% 100% no-repeat;display:grid;place-items:center;font-size:1.8em;cursor:pointer;transition:transform .18s,opacity .25s;touch-action:none;color:#fff}
.jg-spr.sem{background:radial-gradient(circle at 35% 30%,#fff,var(--cc2) 38%,var(--cc1) 78%);border-radius:50%;box-shadow:0 .2em .8em rgba(0,0,0,.3)}
.jg-spr.ruim.sem{background:radial-gradient(circle at 35% 30%,#fff,#ff9c9c 38%,#a3324c 78%)}
.jg-spr:hover{transform:scale(1.05)}.jg-spr.fora{opacity:0;pointer-events:none;transform:scale(.6)}.jg-spr.toque{transform:scale(.9)}
.jg-spr.arrasta{cursor:grab}.jg-spr.indo{cursor:grabbing;transition:none;z-index:50;filter:drop-shadow(0 .5em .8em rgba(0,0,0,.45))}.jg-spr.certo{cursor:default;box-shadow:0 0 0 2px rgba(150,240,190,.8)}
.jg-zona{width:100%;height:100%;box-sizing:border-box;border-radius:.6em;display:grid;place-items:center;color:rgba(255,255,255,.75);font-size:.85em;transition:box-shadow .2s,background .2s}
.jg-zona.ver{border:2px dashed rgba(255,255,255,.5);background:rgba(20,17,48,.28)}.jg-zona.sobre{box-shadow:0 0 0 3px rgba(255,255,255,.55);background:rgba(120,110,220,.25)}.jg-zona.cheia{border-style:solid;border-color:rgba(150,240,190,.8)}
.jg-pts{position:absolute;z-index:60;pointer-events:none;font-weight:700;color:#fff;text-shadow:0 1px 4px rgba(0,0,0,.6);animation:jgsobe .8s forwards}@keyframes jgsobe{to{transform:translateY(-1.8em);opacity:0}}
.jg-treme{animation:jgtreme .35s}@keyframes jgtreme{25%{transform:translateX(-5px)}75%{transform:translateX(5px)}}
.jg-arena{position:absolute;inset:0;border-radius:.7em;overflow:hidden;touch-action:none;cursor:crosshair}.jg-arena.esc{background:rgba(12,10,32,.6);border:1px solid rgba(255,255,255,.14)}.jg-arena canvas{width:100%;height:100%;display:block}
.jg-quiz{width:100%;height:100%;box-sizing:border-box;display:flex;flex-direction:column;gap:.5em;padding:.8em;border-radius:.8em;background:rgba(20,17,48,.78);border:1px solid rgba(255,255,255,.16);color:#f4f1ff;-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);overflow:auto}
.jg-quiz h4{margin:0;font-size:1.1em;line-height:1.3}.jg-quiz small{opacity:.7}.jg-ops{display:grid;gap:.4em;margin-top:.2em}
.jg-ops button{font:inherit;color:#f4f1ff;text-align:left;padding:.5em .8em;border-radius:.6em;border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.07);cursor:pointer;transition:background .2s,border-color .2s}
.jg-ops button:hover{background:rgba(255,255,255,.14)}.jg-ops button.ok{background:rgba(110,210,160,.32);border-color:rgba(150,240,190,.9)}.jg-ops button.nao{background:rgba(230,110,130,.28);border-color:rgba(255,160,175,.9)}
.jg-rol{width:100%;height:100%;display:flex;flex-direction:column;align-items:center;gap:.4em}.jg-rol .roda{position:relative;flex:1;aspect-ratio:1;max-width:100%;min-height:0}
.jg-rol canvas{width:100%;height:100%;border-radius:50%;box-shadow:0 .3em 1em rgba(0,0,0,.35);transition:transform var(--giro,4s) cubic-bezier(.12,.6,.1,1)}
.jg-rol .seta{position:absolute;left:50%;top:-2%;width:0;height:0;border:.55em solid transparent;border-top:1em solid #fff;transform:translateX(-50%);filter:drop-shadow(0 2px 3px rgba(0,0,0,.5));z-index:2}
.jg-rol .res{min-height:1.4em;font-weight:600;color:#fff;text-shadow:0 1px 4px rgba(0,0,0,.6)}.jg-rol .jg-bt{height:auto;width:auto;padding:.35em 1.2em}
.jg-barra{width:100%;height:100%;box-sizing:border-box;border-radius:999px;background:rgba(20,17,48,.7);border:1px solid rgba(255,255,255,.18);position:relative;overflow:hidden}
.jg-barra i{position:absolute;left:0;top:0;bottom:0;width:0;border-radius:999px;background:linear-gradient(90deg,var(--cc1),var(--cc2));transition:width .35s ease}
.jg-barra span{position:absolute;inset:0;display:grid;place-items:center;color:#fff;font-size:.8em;text-shadow:0 1px 3px rgba(0,0,0,.6)}
.jg-fim{position:absolute;inset:0;z-index:9500;display:grid;place-items:center;background:rgba(8,7,22,.5);pointer-events:auto}
.jg-fim>div{min-width:min(22em,80%);padding:1.2em 1.6em;border-radius:1em;background:rgba(24,20,58,.95);border:1px solid rgba(255,255,255,.2);color:#f4f1ff;text-align:center;font:500 16px/1.4 'Segoe UI',system-ui,sans-serif;box-shadow:0 1em 3em rgba(0,0,0,.5)}
.jg-fim h3{margin:0 0 .3em;font-size:1.3em}.jg-fim p{margin:.2em 0 .9em;opacity:.85}.jg-fim .jg-bt{width:auto;height:auto;padding:.5em 1.4em;font-size:1em;--cc1:#8f7bff}`;
  document.head.appendChild(st);
  const J = window.CIS_JOGO = window.CIS_JOGO || {};
  const E = J.estado = {pontos: 0, vidas: null, tempo: null, meta: 0, rodando: false, acabou: false};
  const pecas = L.map(el => ({el, c: cfgDe(el), t: el.dataset.jg}));
  const de = t => pecas.filter(p => p.t === t);
  const pl = de('placar')[0], vd = de('vidas')[0], cr = de('cronometro')[0], botoes = de('jogo_botao');
  const P0 = pl ? num(pl.c.inicio, 0) : 0, V0 = vd ? Math.max(1, Math.round(num(vd.c.quantas, 3))) : null;
  const T0 = cr ? (cr.c.modo === 'progressiva' ? 0 : Math.max(3, num(cr.c.tempo, 30))) : null;
  E.meta = pl ? Math.max(0, num(pl.c.meta, 0)) : 0; E.pontos = P0; E.vidas = V0; E.tempo = T0;
  const chaveRec = 'cis_jogo_rec_' + location.pathname; let recorde = 0; try { recorde = +localStorage.getItem(chaveRec) || 0; } catch (e) {}
  const ouvintes = [];
  const avisar = tipo => { ouvintes.forEach(f => { try { f(tipo); } catch (e) { console.warn('CIS jogo', e); } }); document.dispatchEvent(new CustomEvent('jogo', {detail: {tipo, estado: Object.assign({}, E)}})); };
  let relogio = null, fimEl = null;
  const fecharFim = () => { if (fimEl) { fimEl.remove(); fimEl = null; } };
  J.iniciar = () => { fecharFim(); clearInterval(relogio); E.pontos = P0; E.vidas = V0; E.tempo = T0; E.rodando = true; E.acabou = false; avisar('inicio');
    if (cr) relogio = setInterval(() => { if (!E.rodando) return; E.tempo += cr.c.modo === 'progressiva' ? 1 : -1; avisar('tempo'); if (cr.c.modo !== 'progressiva' && E.tempo <= 0) J.fim('tempo'); }, 1000); };
  J.reiniciar = J.iniciar;
  // a jogada vale? (com Botão Jogar na página, só depois dele; sem botão, a primeira jogada começa o jogo)
  J.ativo = () => { if (E.rodando) return true; if (botoes.length || E.acabou) { const b = (fimEl && fimEl.querySelector('button')) || (botoes[0] && botoes[0].el.querySelector('button'));
      if (b) { b.classList.add('chama'); setTimeout(() => b.classList.remove('chama'), 900); } return false; } J.iniciar(); return true; };
  J.pontuar = n => { if (!J.ativo()) return; E.pontos = Math.max(0, E.pontos + num(n, 0)); avisar('pontos'); if (E.meta > 0 && E.pontos >= E.meta) J.fim('vitoria'); };
  J.perderVida = n => { if (!J.ativo()) return; if (E.vidas === null) return; E.vidas = Math.max(0, E.vidas - (n == null ? 1 : n)); avisar('vidas'); if (E.vidas <= 0) J.fim('derrota'); };
  J.fim = (motivo, msg) => { if (!E.rodando) return; E.rodando = false; E.acabou = true; clearInterval(relogio);
    let rec = false; if (E.pontos > recorde && (!pl || pl.c.recorde !== false)) { recorde = E.pontos; rec = true; try { localStorage.setItem(chaveRec, recorde); } catch (e) {} }
    avisar('fim');
    const tit = motivo === 'vitoria' ? 'Você conseguiu!' : motivo === 'derrota' ? ((vd && vd.c.fim) || 'Fim de jogo') : motivo === 'tempo' ? ((cr && cr.c.fim) || 'Tempo esgotado') : 'Fim';
    fimEl = novo(palco, 'jg-fim'); const cx = novo(fimEl, ''); novo(cx, '', 'h3', tit);
    novo(cx, '', 'p', (msg ? msg + ' ' : '') + (pl || E.pontos ? E.pontos + ' ponto' + (E.pontos === 1 ? '' : 's') + '.' : '') + (rec && E.pontos ? ' Novo recorde!' : ''));
    const b = novo(cx, 'jg-bt', 'button', (botoes[0] && botoes[0].c.de_novo) || 'Jogar de novo'); b.type = 'button'; b.onclick = () => J.iniciar(); };
  const flutua = (x, y, txt) => { const r = palco.getBoundingClientRect(), s = novo(palco, 'jg-pts', 'i', txt); s.style.left = (x - r.left) + 'px'; s.style.top = (y - r.top) + 'px'; setTimeout(() => s.remove(), 800); };
  const ganhar = (n, x, y) => { n = num(n, 0); if (x != null && n) flutua(x, y, (n > 0 ? '+' : '') + n); J.pontuar(n); };
  const errar = (el, vida, n) => { if (el) { el.classList.remove('jg-treme'); void el.offsetWidth; el.classList.add('jg-treme'); } if (vida && E.vidas !== null) J.perderVida(1); else if (n) J.pontuar(n); };

  const ini = {
    jogo_botao(el, c) { const b = novo(el, 'jg-bt', 'button', c.texto || 'Jogar'); b.type = 'button'; b.onclick = () => J.iniciar();
      ouvintes.push(t => { if (t === 'inicio') b.textContent = c.de_novo || 'Jogar de novo'; }); },
    placar(el, c) { const cx = novo(el, 'jg-cx'); novo(cx, '', 'small', c.rotulo || 'Pontos'); const n = novo(cx, '', 'b', P0); const rc = c.recorde !== false ? novo(cx, 'jg-rec', 'span') : null;
      const pinta = () => { n.textContent = E.pontos + (E.meta > 0 ? ' / ' + E.meta : ''); if (rc) rc.textContent = recorde ? 'recorde ' + recorde : ''; }; ouvintes.push(pinta); pinta(); },
    vidas(el, c) { const cx = novo(el, 'jg-cx jg-vd'); const I = []; for (let k = 0; k < V0; k++) I.push(novo(cx, '', 'i', c.simbolo || '♥')); el.setAttribute('aria-label', 'vidas');
      ouvintes.push(() => I.forEach((i, k) => i.classList.toggle('fora', k >= E.vidas))); },
    cronometro(el, c) { const cx = novo(el, 'jg-cx'); novo(cx, '', 'small', '⏱'); const n = novo(cx, '', 'b');
      const pinta = () => { const s = Math.max(0, Math.round(E.tempo == null ? T0 : E.tempo)); n.textContent = s >= 60 ? Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0') : s + ' s'; }; ouvintes.push(pinta); pinta(); },
    alvo(el, c) { const p = num(c.pontos, 1), ruim = p < 0; if (c.img) { const cv = novo(el, 'jg-cova'); cv.style.backgroundImage = `url("${c.img}")`; }
      const s = novo(el, 'jg-spr' + (ruim ? ' ruim' : '')); if (c.img) s.style.backgroundImage = `url("${c.img}")`; else { s.classList.add('sem'); s.textContent = c.texto || ''; }
      s.setAttribute('role', 'button'); s.tabIndex = 0; s.setAttribute('aria-label', ruim ? 'armadilha' : 'alvo'); let volta = null;
      const acerta = e => { if (!J.ativo()) return; const r = s.getBoundingClientRect(), x = e && e.clientX ? e.clientX : r.left + r.width / 2, y = e && e.clientY ? e.clientY : r.top;
        if (ruim) { flutua(x, y, c.tira_vida !== false && E.vidas !== null ? '−♥' : String(p)); errar(s, c.tira_vida !== false, p); } else ganhar(p, x, y);
        if (!E.rodando) return; const d = c.depois || 'some_volta';
        if (d === 'fica') { s.classList.add('toque'); setTimeout(() => s.classList.remove('toque'), 160); }
        else if (d === 'some') s.classList.add('fora');
        else if (d === 'pula') { s.classList.add('fora'); volta = setTimeout(() => { const R = palco.getBoundingClientRect(), r2 = el.getBoundingClientRect();
            const nx = Math.random() * (R.width - r2.width), ny = Math.random() * (R.height - r2.height); s.style.left = (nx - (r2.left - R.left)) + 'px'; s.style.top = (ny - (r2.top - R.top)) + 'px'; s.style.right = 'auto'; s.style.bottom = 'auto';
            s.style.width = r2.width + 'px'; s.style.height = r2.height + 'px'; s.classList.remove('fora'); }, 260); }
        else { s.classList.add('fora'); volta = setTimeout(() => s.classList.remove('fora'), Math.max(.2, num(c.tempo_volta, 1.5)) * 1000); } };
      s.addEventListener('pointerdown', e => { e.preventDefault(); acerta(e); }); s.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); acerta(); } });
      ouvintes.push(t => { if (t === 'inicio') { clearTimeout(volta); s.classList.remove('fora'); ['left', 'top', 'right', 'bottom', 'width', 'height'].forEach(k => s.style[k] = ''); } if (t === 'fim') clearTimeout(volta); }); },
    zona_soltar(el, c) { const z = novo(el, 'jg-zona' + (c.visivel !== false ? ' ver' : ''), 'div', c.visivel !== false ? (c.rotulo || '') : ''); el._zona = {el, z, grupo: String(c.grupo || 'A').trim().toUpperCase(), varias: !!c.varias, cheia: 0};
      ouvintes.push(t => { if (t === 'inicio') { el._zona.cheia = 0; z.classList.remove('cheia'); } }); },
    peca_arrastar(el, c) { if (c.img) { const cv = novo(el, 'jg-cova'); cv.style.backgroundImage = `url("${c.img}")`; }
      const s = novo(el, 'jg-spr arrasta'); if (c.img) s.style.backgroundImage = `url("${c.img}")`; else { s.classList.add('sem'); s.style.borderRadius = '.5em'; s.style.fontSize = '1em'; s.textContent = c.texto || ''; }
      const grupo = String(c.grupo || 'A').trim().toUpperCase(); let arr = null, posta = null; el._peca = {posta: () => !!posta};
      const zonas = () => L.map(z => z._zona).filter(Boolean);
      const sobre = e => zonas().find(z => { const r = z.el.getBoundingClientRect(); return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom; });
      const voltar = () => { s.style.transition = 'transform .3s ease'; s.style.transform = ''; setTimeout(() => s.style.transition = '', 320); };
      s.addEventListener('pointerdown', e => { if (posta || !J.ativo()) return; e.preventDefault(); arr = {x: e.clientX, y: e.clientY}; s.setPointerCapture(e.pointerId); s.classList.add('indo'); });
      s.addEventListener('pointermove', e => { if (!arr) return; s.style.transform = `translate(${e.clientX - arr.x}px,${e.clientY - arr.y}px) scale(1.05)`; const z = sobre(e); zonas().forEach(q => q.z.classList.toggle('sobre', q === z)); });
      const soltar = e => { if (!arr) return; const z = sobre(e); arr = null; s.classList.remove('indo'); zonas().forEach(q => q.z.classList.remove('sobre'));
        if (z && z.grupo === grupo && (z.varias || !z.cheia)) { const a = el.getBoundingClientRect(), b = z.el.getBoundingClientRect();
          s.style.transition = 'transform .2s ease'; s.style.transform = `translate(${(b.left + b.width / 2) - (a.left + a.width / 2)}px,${(b.top + b.height / 2) - (a.top + a.height / 2)}px)`;
          posta = z; z.cheia++; z.z.classList.add('cheia'); s.classList.add('certo'); ganhar(num(c.pontos, 1), e.clientX, e.clientY);
          const P = L.map(q => q._peca).filter(Boolean); if (E.rodando && E.meta <= 0 && P.every(q => q.posta())) J.fim('vitoria', 'Tudo no lugar!'); }
        else { voltar(); if (z) errar(s, !!c.erra_vida, 0); } };
      s.addEventListener('pointerup', soltar); s.addEventListener('pointercancel', () => { arr = null; s.classList.remove('indo'); voltar(); });
      ouvintes.push(t => { if (t === 'inicio') { posta = null; s.classList.remove('certo'); s.style.transition = ''; s.style.transform = ''; } }); },
    colisao(el, c) { const ar = novo(el, 'jg-arena' + (c.fundo !== false ? ' esc' : '')), cv = novo(ar, '', 'canvas'), g = cv.getContext('2d');
      let W = 1, H = 1, jx = .5, O = [], t0 = 0, acB = 0, acR = 0; const tecla = {};
      const medir = () => { const r = ar.getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1); W = cv.width = Math.max(10, r.width * k); H = cv.height = Math.max(10, r.height * k); }; medir(); addEventListener('resize', medir);
      const cor = n => getComputedStyle(el).getPropertyValue(n).trim() || '#b48aff';
      const mover = e => { const r = ar.getBoundingClientRect(); jx = lim((e.clientX - r.left) / r.width, .04, .96); };
      ar.addEventListener('pointermove', mover); ar.addEventListener('pointerdown', e => { mover(e); J.ativo(); });
      addEventListener('keydown', e => { tecla[e.key.toLowerCase()] = true; if (['arrowleft', 'arrowright', 'a', 'd'].includes(e.key.toLowerCase()) && !E.rodando && !E.acabou && !botoes.length) { const r = ar.getBoundingClientRect(); if (r.top < innerHeight && r.bottom > 0) J.ativo(); } });
      addEventListener('keyup', e => { tecla[e.key.toLowerCase()] = false; });
      const desenha = () => { g.clearRect(0, 0, W, H); const R = Math.min(W, H) * .045, jy = H - R * 1.8, c1 = cor('--cc1'), c2 = cor('--cc2');
        O.forEach(o => { g.beginPath(); if (o.ruim) { g.fillStyle = '#e8788f'; g.save(); g.translate(o.x * W, o.y * H); g.rotate(o.y * 6); g.rect(-o.r * .85, -o.r * .85, o.r * 1.7, o.r * 1.7); g.fill(); g.restore(); }
          else { const gr = g.createRadialGradient(o.x * W - o.r * .3, o.y * H - o.r * .3, 0, o.x * W, o.y * H, o.r); gr.addColorStop(0, '#fff'); gr.addColorStop(.5, c2); gr.addColorStop(1, c1); g.fillStyle = gr; g.arc(o.x * W, o.y * H, o.r, 0, 7); g.fill(); } });
        g.beginPath(); g.fillStyle = '#fff'; g.arc(jx * W, jy, R, 0, 7); g.fill(); g.beginPath(); g.strokeStyle = c1; g.lineWidth = R * .35; g.arc(jx * W, jy, R * 1.25, 0, 7); g.stroke();
        if (!E.rodando) { g.fillStyle = 'rgba(255,255,255,.85)'; g.font = `${Math.max(12, H * .06)}px Segoe UI, sans-serif`; g.textAlign = 'center'; g.fillText(E.acabou ? '' : botoes.length ? 'clique em Jogar' : 'mova o mouse e clique para começar', W / 2, H * .45); }
        return {R, jy}; };
      const passo = t => { const dt = Math.min(.05, (t - t0) / 1000 || 0); t0 = t; const v = lim(num(c.velocidade, 5), 1, 10);
        if (E.rodando) { if (tecla.arrowleft || tecla.a) jx = lim(jx - dt * .9, .04, .96); if (tecla.arrowright || tecla.d) jx = lim(jx + dt * .9, .04, .96);
          acB += dt * Math.max(0, num(c.bons, 1.2)); acR += dt * Math.max(0, num(c.ruins, .6));
          const cria = ruim => O.push({x: .06 + Math.random() * .88, y: -.05, r: Math.min(W, H) * (ruim ? .04 : .035), ruim, vy: (.16 + Math.random() * .1) * (.5 + v / 5)});
          while (acB >= 1) { acB--; cria(false); } while (acR >= 1) { acR--; cria(true); }
          O.forEach(o => o.y += o.vy * dt); }
        const {R, jy} = desenha();
        if (E.rodando) { const r0 = ar.getBoundingClientRect(), k = W / Math.max(1, r0.width);
          O = O.filter(o => { if (o.y > 1.1) return false; const d = Math.hypot(o.x * W - jx * W, o.y * H - jy);
            if (d < o.r + R) { const px = r0.left + o.x * W / k, py = r0.top + o.y * H / k; if (o.ruim) { flutua(px, py, E.vidas !== null ? '−♥' : '−2'); errar(ar, true, -2); } else ganhar(num(c.pontos, 1), px, py); return false; } return true; }); }
        requestAnimationFrame(passo); };
      ouvintes.push(t => { if (t === 'inicio') { O = []; acB = acR = 0; } }); requestAnimationFrame(passo); },
    quiz(el, c) { const cx = novo(el, 'jg-quiz'), Q = String(c.itens || '').split('\n').map(l => l.split('|').map(x => x.trim()).filter(Boolean)).filter(l => l.length >= 3);
      let i = 0, certas = 0, trava = false;
      const mostra = () => { cx.innerHTML = ''; if (!Q.length) { novo(cx, '', 'small', 'Escreva as perguntas no painel: pergunta | certa | errada | errada'); return; }
        if (i >= Q.length) { novo(cx, '', 'h4', `Você acertou ${certas} de ${Q.length}.`); const b = novo(cx, 'jg-bt', 'button', 'De novo'); b.type = 'button'; b.style.cssText = 'width:auto;height:auto;padding:.4em 1.2em;align-self:start'; b.onclick = () => J.iniciar(); return; }
        const q = Q[i]; novo(cx, '', 'small', `Pergunta ${i + 1} de ${Q.length}`); novo(cx, '', 'h4', q[0]); const ops = novo(cx, 'jg-ops');
        q.slice(1).map((t, k) => ({t, ok: k === 0})).sort(() => Math.random() - .5).forEach(o => { const b = novo(ops, '', 'button', o.t); b.type = 'button';
          b.onclick = e => { if (trava || !J.ativo()) return; trava = true; b.classList.add(o.ok ? 'ok' : 'nao');
            if (o.ok) { certas++; ganhar(num(c.pontos, 10), e.clientX, e.clientY); } else { [...ops.children].forEach(x => { if (x !== b && x._ok) x.classList.add('ok'); }); errar(cx, c.tira_vida !== false, 0); }
            setTimeout(() => { trava = false; if (!E.rodando) return; i++; mostra(); if (i >= Q.length) J.fim('quiz', `Você acertou ${certas} de ${Q.length}.`); }, 900); }; b._ok = o.ok; }); };
      ouvintes.push(t => { if (t === 'inicio') { i = 0; certas = 0; trava = false; mostra(); } }); mostra(); },
    roleta(el, c) { const cx = novo(el, 'jg-rol'), roda = novo(cx, 'roda'); novo(roda, 'seta', 'i'); const cv = novo(roda, '', 'canvas'), res = novo(cx, 'res'), bt = novo(cx, 'jg-bt', 'button', c.botao || 'Girar'); bt.type = 'button';
      const F = String(c.itens || '').split('\n').map(l => l.split('|').map(x => x.trim())).filter(l => l[0]); if (F.length < 2) { res.textContent = 'Escreva 2 fatias ou mais no painel.'; return; }
      const N = F.length, CORES = ['#8f7bff', '#5fb8d9', '#e0a25c', '#6fc79a', '#d77ba6', '#7f8fe0', '#c9b458', '#5cc2b4'];
      const desenha = () => { const S = cv.width = cv.height = 600, g = cv.getContext('2d'), r = S / 2; g.clearRect(0, 0, S, S);
        F.forEach((f, k) => { const a0 = -Math.PI / 2 + k * 2 * Math.PI / N, a1 = a0 + 2 * Math.PI / N; g.beginPath(); g.moveTo(r, r); g.arc(r, r, r - 4, a0, a1); g.closePath(); g.fillStyle = CORES[k % CORES.length]; g.fill(); g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 3; g.stroke();
          g.save(); g.translate(r, r); g.rotate((a0 + a1) / 2); g.fillStyle = '#fff'; g.font = `600 ${Math.max(20, Math.min(38, 300 / Math.max(6, f[0].length) * 1.7))}px Segoe UI, sans-serif`; g.textAlign = 'right'; g.textBaseline = 'middle';
          g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 5; g.fillText(f[0].slice(0, 18), r - 26, 0); g.restore(); });
        g.beginPath(); g.arc(r, r, 30, 0, 7); g.fillStyle = '#fff'; g.fill(); }; desenha();
      let ang = 0, girando = false; const T = lim(num(c.tempo, 4), 1, 12); cv.style.setProperty('--giro', T + 's');
      bt.onclick = () => { if (girando || !J.ativo()) return; girando = true; res.textContent = ''; const k = Math.floor(Math.random() * N), meio = (k + .5) * 360 / N, folga = (Math.random() - .5) * (360 / N) * .7;
        const base = Math.ceil(ang / 360) * 360 + 360 * 5; ang = base + (360 - meio) + folga; cv.style.transform = `rotate(${ang}deg)`;
        setTimeout(() => { girando = false; const f = F[k], p = num(f[1], 0); res.textContent = f[0]; document.dispatchEvent(new CustomEvent('roleta', {detail: {indice: k, texto: f[0], pontos: p}}));
          if (p && E.rodando) { const r = roda.getBoundingClientRect(); ganhar(p, r.left + r.width / 2, r.top); } }, T * 1000 + 80); };
      ouvintes.push(t => { if (t === 'inicio') res.textContent = ''; }); },
    barra_jogo_prog(el, c) { const b = novo(el, 'jg-barra'), i = novo(b, '', 'i'), s = novo(b, '', 'span'); const meta = Math.max(1, num(c.meta, 10));
      const pinta = () => { let f = 0, tx = c.rotulo || '';
        if (c.de === 'tempo') { f = T0 ? (E.tempo == null ? 1 : E.tempo / T0) : 0; if (cr && cr.c.modo === 'progressiva') f = lim((E.tempo || 0) / Math.max(1, num(cr.c.tempo, 30)), 0, 1); }
        else if (c.de === 'vidas') f = V0 ? (E.vidas == null ? 1 : E.vidas / V0) : 0; else { const m = E.meta > 0 ? E.meta : meta; f = E.pontos / m; if (!tx) tx = E.pontos + ' / ' + m; }
        i.style.width = (lim(f, 0, 1) * 100).toFixed(1) + '%'; s.textContent = tx; }; ouvintes.push(pinta); pinta(); },
  };
  pecas.forEach(p => { try { (ini[p.t] || (() => {}))(p.el, p.c); } catch (e) { console.warn('CIS peça de jogo', p.el.id, e); } });
  avisar('pronto');
  if (cr && cr.c.comeca === 'abrir' && !botoes.length) setTimeout(() => J.iniciar(), 400);
})();
