// (12/11, Douglas) ✎ FERRAMENTA DE TEXTO no estilo da imagem + 🔬 aprender efeito de botão/lista.
// · Clique num texto (achado ou marcado) com a ferramenta Texto: abre uma caixinha EMBAIXO dele (nunca por cima).
//   Digite: as letras que mudaram são refeitas no MESMO estilo (fonte aprendida, mesmo tamanho, cor, peso, inclinação,
//   contorno); as que não mudaram ficam com os pixels de verdade. Prévia ao vivo na imagem.
// · Arraste com a ferramenta Texto por cima de letras: ele diz se pegou o texto inteiro ou letras inteiras
//   (letra esticada conta inteira; pedaço de letra vira a letra toda) e encaixa a seleção nas letras.
// · "📚 Aprender esta fonte": guarda a fórmula + as letras de verdade no banco de fontes (usado em qualquer texto).
// · Botão/lista/cartão com efeito que o CIS não conhece fica com ⚠ no painel; "🔬 Aprender este efeito" (ou marcar um
//   que você achou interessante) simula cenários e confere no navegador até achar a receita CSS.
(() => {
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
  const post = (u, d) => fetch(u, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(d)}).then(r => r.json());
  const els = () => (window.atual && window.atual.analise && window.atual.analise.elementos) || [];
  let caixa = null, ed = null, prev = null, sel0 = null, selAtual = null, estilo = null, tPrev = 0, modo = false, cobertura = null;

  // ---------- prévia desenhada por cima da imagem (sem mexer no resto do desenho)
  const extraAntigo = window.desenharExtra;
  window.desenharExtra = (c, w, h) => { if (extraAntigo) extraAntigo(c, w, h);
    if (prev && prev.img.complete && prev.img.naturalWidth) { const [x, y, bw, bh] = prev.r; c.save(); c.globalAlpha = 1; c.drawImage(prev.img, x * w, y * h, bw * w, bh * h); c.restore(); }
    if (selAtual) { const [x, y, bw, bh] = selAtual; c.save(); c.setLineDash([5, 4]); c.strokeStyle = '#7dffb0'; c.lineWidth = 2; c.strokeRect(x * w, y * h, bw * w, bh * h); c.restore(); }
    if (cobertura && cobertura.caixas) { c.save(); cobertura.caixas.forEach((b, i) => { const dentro = cobertura.letras.includes(i);
      c.strokeStyle = dentro ? '#7dffb0' : '#ffffff55'; c.lineWidth = dentro ? 1.5 : 1; c.strokeRect(b[0] * w, b[1] * h, b[2] * w, b[3] * h); }); c.restore(); } };

  // ---------- caixinha de texto (abaixo do texto; se não couber, acima — nunca cobre o que está editando)
  function caixinha() {
    if (caixa) return caixa;
    caixa = document.createElement('div'); caixa.id = 'txe'; caixa.hidden = true;
    // (17/11, doug: "a ferramenta de textos não tem X para fechar, nem dá para mover") barra de cima: arraste para mover, ✕ fecha
    caixa.innerHTML = `<div class="txe-cab" title="arraste aqui para mover"><span>⠿ ✏ Texto e fonte</span><span style="flex:1"></span><button id="txe-fechar" title="fechar (Esc)">✕</button></div><div class="txe-l"><input id="txe-in" spellcheck="false" placeholder="digite o texto novo"><button id="txe-ok" title="aplicar (vai para o site no Atualizar)">✓</button><button id="txe-x" title="fechar sem mudar">✕</button></div>
      <div class="txe-i" id="txe-info">medindo a fonte…</div>
      <div class="txe-l"><button id="txe-apr" title="guarda a fórmula desta fonte e as letras de verdade no banco de fontes do CIS">📚 Aprender esta fonte</button><span id="txe-cob" class="txe-i"></span></div>`;
    document.body.appendChild(caixa);
    if (window.tornarArrastavel) window.tornarArrastavel(caixa, 'Texto');   // (13/11) móvel como todos os painéis
    const st = document.createElement('style'); st.textContent = `#txe{position:fixed;z-index:9000;background:#17122a;color:#eee;border:1px solid #7dffb099;border-radius:9px;padding:6px 8px;
      box-shadow:0 8px 24px #000a;font-size:12px;display:flex;flex-direction:column;gap:4px;min-width:240px;max-width:min(420px,calc(100vw - 32px))}
      #txe[hidden]{display:none!important}
      #txe .txe-l{display:flex;gap:4px;align-items:center;flex-wrap:wrap}#txe input{flex:1;min-width:120px;font-size:14px;padding:3px 6px;background:#0d0a1c;color:#fff;border:1px solid #ffffff33;border-radius:6px}
      #txe .txe-cab{display:flex;align-items:center;gap:6px;margin:-6px -8px 2px;padding:4px 8px;background:#2a2050;border-radius:9px 9px 0 0;cursor:move;user-select:none;font-weight:600}
      #txe .txe-cab button{padding:0 7px;font-size:14px;line-height:20px}
      #txe button{padding:2px 8px;border-radius:6px;cursor:pointer}#txe .txe-i{color:#bdb6e6;font-size:11.5px}
      #props .efx-desc{margin:6px 0 0;padding:5px 7px;border:1px solid #ffb04d88;border-radius:7px;background:#ffb04d14;font-size:12px}
      #props .efx-desc button{margin-top:4px}`; document.head.appendChild(st);
    $('#txe-x').onclick = fechar;
    $('#txe-fechar').onclick = fechar;
    { const cab = caixa.querySelector('.txe-cab'); let arr = null;
      cab.addEventListener('pointerdown', e => { if (e.target.closest('button')) return; const r = caixa.getBoundingClientRect(); arr = {dx: e.clientX - r.left, dy: e.clientY - r.top}; cab.setPointerCapture(e.pointerId); e.preventDefault(); });
      cab.addEventListener('pointermove', e => { if (!arr) return; const x = Math.max(0, Math.min(innerWidth - 60, e.clientX - arr.dx)), y = Math.max(0, Math.min(innerHeight - 30, e.clientY - arr.dy));
        caixa.style.left = x + 'px'; caixa.style.top = y + 'px'; caixa.dataset.movida = '1'; try { localStorage.setItem('cis_txe_pos', JSON.stringify([x, y])); } catch (e_) {} });
      cab.addEventListener('pointerup', () => { arr = null; }); }
    $('#txe-in').oninput = () => { clearTimeout(tPrev); tPrev = setTimeout(previa, 380); };
    $('#txe-in').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); aplicar(); } if (e.key === 'Escape') fechar(); e.stopPropagation(); };
    $('#txe-ok').onclick = aplicar;
    $('#txe-apr').onclick = async () => { if (!ed) return; $('#txe-apr').disabled = true;
      try { const r = await post('/api/texto/aprender', {id: window.atual.id, caixa: ed.caixa, texto: ed.antigo});
        $('#txe-info').textContent = r.erro ? r.erro : `📚 aprendida: ${r.estilo.fonte_nome} · ${r.letras_novas} letra(s) nova(s) no banco`; if (!r.erro) ed.estiloId = r.id; }
      catch (e) { $('#txe-info').textContent = 'erro: ' + e.message; } $('#txe-apr').disabled = false; };
    return caixa;
  }
  function posicionar() {
    try { const sp = JSON.parse(localStorage.getItem('cis_txe_pos') || 'null'); if (sp) { caixa.style.left = Math.min(innerWidth - 60, sp[0]) + 'px'; caixa.style.top = Math.min(innerHeight - 30, sp[1]) + 'px'; return; } } catch (e_) {}   // (17/11) fica onde você deixou
    const sob = $('#sobre'); if (!sob || !ed || caixa.dataset.movido) return; /* a pessoa arrastou: fica onde ela pôs */ const r = sob.getBoundingClientRect(); const [x, y, w, h] = ed.caixa;
    const top = r.top + (y + h) * r.height + 8, cima = r.top + y * r.height - caixa.offsetHeight - 8;
    caixa.style.left = Math.max(8, Math.min(innerWidth - caixa.offsetWidth - 8, r.left + x * r.width)) + 'px';
    caixa.style.top = (top + caixa.offsetHeight < innerHeight - 8 || cima < 8 ? top : cima) + 'px';
  }
  // (17/11, doug: "cliquei por engano e o quadro de texto abriu de novo") fechar o quadro também desliga a ferramenta Texto
  function fechar() { if (caixa) caixa.hidden = true; ed = null; prev = null; selAtual = null; cobertura = null;
    if (modo) { modo = false; document.querySelectorAll('button[data-f="texto"]').forEach(x => x.classList.remove('on')); const s_ = document.querySelector('#sobre'); if (s_) s_.style.cursor = ''; }
    window.desenhar && window.desenhar(); }

  async function abrir(caixaTxt, antigo, el) {
    caixinha(); ed = {caixa: caixaTxt, antigo: antigo || '', el: el || null, estiloId: null}; prev = null; caixa.hidden = false;
    const inp = $('#txe-in'); inp.value = antigo || ''; posicionar(); setTimeout(() => { inp.focus(); inp.select(); }, 20);
    $('#txe-info').textContent = 'medindo a fonte…'; $('#txe-cob').textContent = cobertura ? textoCobertura(cobertura) : '';
    try { const r = await post('/api/texto/estilo', {id: window.atual.id, caixa: caixaTxt, texto: antigo || ''});
      if (r.erro) { $('#txe-info').textContent = r.erro; return; } estilo = r.estilo; ed.estiloId = estilo.no_banco ? estilo.id : null;
      $('#txe-info').innerHTML = `fonte parecida: <b>${esc(estilo.fonte_nome)}</b> (${Math.round(estilo.semelhanca * 100)}%) · ${estilo.altura_px}px · traço ${estilo.traco_px}px` +
        `${estilo.inclinacao ? ' · inclinada ' + Math.round(estilo.inclinacao) + '°' : ''}${estilo.contorno ? ' · com contorno' : ''}${estilo.no_banco ? ' · <b>já está no banco ✓</b>' : ''}`; }
    catch (e) { $('#txe-info').textContent = 'erro: ' + e.message; }
  }
  window.abrirEditorTexto = el => { if (!el || !el.caixa) return; abrir(el.caixa.slice(), el.texto || '', el); };

  async function previa() {
    if (!ed) return; const novo = $('#txe-in').value;
    if (novo === ed.antigo) { prev = null; window.desenhar(); return; }
    try { const r = await post('/api/texto/previa', {id: window.atual.id, caixa: ed.caixa, antigo: ed.antigo, novo, estilo: estilo && ed.estiloId ? Object.assign({}, estilo, {id: ed.estiloId}) : estilo});
      if (r.erro) return; const im = new Image(); im.onload = () => window.desenhar(); im.src = r.png; prev = {img: im, r: r.recorte};
      const u = r.info && r.info.letras; if (u) $('#txe-cob').textContent = `letras: ${u.original || 0} mantidas · ${u.glifo || 0} do banco · ${u.fonte || 0} pela fonte`; }
    catch (e) {}
  }
  function aplicar() {
    if (!ed) return; const novo = $('#txe-in').value; if (novo === ed.antigo) return fechar();
    window.guardarHist(); const L = els(); let n = 1; while (L.some(q => q.id === 'tx' + n)) n++;
    L.push({id: 'tx' + n, tipo: 'texto_editado', caixa: ed.caixa.slice(), texto_original: ed.antigo, texto: novo, estilo_id: ed.estiloId || null, manual: true, editado: true, camada: 9});
    if (ed.el && ed.el.tipo === 'texto' && ed.el.texto === ed.antigo) { ed.el.texto = novo; ed.el.editado = true; }   // o texto do site acompanha
    // aprende a fonte sozinho quando dá para casar letra por letra (fica no banco para qualquer texto)
    post('/api/texto/aprender', {id: window.atual.id, caixa: ed.caixa, texto: ed.antigo}).catch(() => {});
    fechar(); window.guardarEMudar(`Texto trocado para “${novo}” no mesmo estilo. Clique em Atualizar para ver no site.`);
  }
  function textoCobertura(c) {
    if (c.tipo === 'texto_inteiro') return `pegou o texto inteiro (${c.total} letras)`;
    if (c.tipo === 'nada') return 'a seleção não pegou letras';
    return `pegou ${c.letras.length} letra(s) inteira(s)${c.completadas.length ? ` (${c.completadas.length} só em parte: completei a letra)` : ''}`;
  }

  // ---------- modo da ferramenta Texto: clicar num texto abre a caixinha; arrastar seleciona letras
  const sob = $('#sobre');
  const pos = e => { const r = sob.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
  const dentro = (b, x, y) => b && x >= b[0] && y >= b[1] && x <= b[0] + b[2] && y <= b[1] + b[3];
  const textoEm = (x, y) => els().filter(q => !q.ignorar && q.caixa && (q.tipo === 'texto' || q.tipo === 'texto_editado' || q.texto) && dentro(q.caixa, x, y))
    .sort((a, b) => a.caixa[2] * a.caixa[3] - b.caixa[2] * b.caixa[3])[0];
  if (sob) {
    sob.addEventListener('pointerdown', e => { if (!modo || e.button !== 0) return; e.stopImmediatePropagation(); e.preventDefault(); sel0 = pos(e); selAtual = null; cobertura = null; sob.setPointerCapture(e.pointerId); }, true);
    sob.addEventListener('pointermove', e => { if (!modo || !sel0) return; e.stopImmediatePropagation(); const [x, y] = pos(e);
      selAtual = [Math.min(x, sel0[0]), Math.min(y, sel0[1]), Math.abs(x - sel0[0]), Math.abs(y - sel0[1])]; window.desenhar(); }, true);
    sob.addEventListener('pointerup', async e => { if (!modo || !sel0) return; e.stopImmediatePropagation(); const [x, y] = pos(e); const s0 = sel0; sel0 = null;
      const arrastou = selAtual && (selAtual[2] > 0.004 || selAtual[3] > 0.004);
      if (!arrastou) { selAtual = null; const t = textoEm(x, y); if (t) { window.selecionar && window.selecionar(t); return window.abrirEditorTexto(t); }
        window.aviso && window.aviso('Clique num TEXTO (ou arraste por cima das letras que quer trocar).'); return window.desenhar(); }
      // seleção: acha o texto por baixo (ou usa a própria seleção como caixa do texto) e encaixa nas letras inteiras
      const cx = selAtual[0] + selAtual[2] / 2, cy = selAtual[1] + selAtual[3] / 2, t = textoEm(cx, cy);
      const caixaTxt = t ? t.caixa : selAtual;
      try { const r = await post('/api/texto/letras', {id: window.atual.id, caixa: caixaTxt, sel: selAtual, texto: t ? t.texto : ''});
        cobertura = r.cobertura || null; let antigo = '';
        if (cobertura && t && t.texto) { const ch = [...t.texto].filter(c => !/\s/.test(c));
          if (ch.length === cobertura.total) antigo = cobertura.tipo === 'texto_inteiro' ? t.texto : cobertura.letras.map(i => ch[i]).join(''); }
        const caixaFinal = cobertura && cobertura.letras.length ? cobertura.encaixe : selAtual; selAtual = caixaFinal; window.desenhar();
        await abrir(caixaFinal, antigo, cobertura && cobertura.tipo === 'texto_inteiro' ? t : null);
        $('#txe-cob').textContent = cobertura ? textoCobertura(cobertura) : ''; }
      catch (err) { window.aviso && window.aviso('Erro: ' + err.message, true); } }, true);
  }
  // botão Texto da barra: liga/desliga o modo (sem item selecionado continua funcionando: clique ou arraste no texto)
  document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('button[data-f]'); if (!b) return;
    if (b.dataset.f === 'texto') { e.stopImmediatePropagation(); e.preventDefault();
      if (!window.atual) return window.aviso && window.aviso('Analise uma imagem primeiro.', true);
      modo = !modo; document.querySelectorAll('button[data-f="texto"]').forEach(x => x.classList.toggle('on', modo));
      if (sob) sob.style.cursor = modo ? 'text' : '';
      if (modo) { const s = window.selecionado; if (s && s.caixa && (s.tipo === 'texto' || s.texto)) window.abrirEditorTexto(s);
        window.aviso && window.aviso('✎ Texto: clique num texto para trocar (a caixinha abre embaixo dele) ou arraste por cima das letras. Esc sai.'); }
      else fechar(); }
    else if (modo) { modo = false; document.querySelectorAll('button[data-f="texto"]').forEach(x => x.classList.remove('on')); if (sob) sob.style.cursor = ''; fechar(); } }, true);
  addEventListener('keydown', e => { if (e.key === 'Escape' && caixa && !caixa.hidden) { fechar(); return; }
    if (e.key === 'Escape' && modo && !(caixa && !caixa.hidden)) { modo = false; document.querySelectorAll('button[data-f="texto"]').forEach(x => x.classList.remove('on')); fechar(); } });
  addEventListener('resize', () => { if (ed && caixa && !caixa.hidden) posicionar(); });
  const vz = $('#visor'); if (vz) vz.addEventListener('scroll', () => { if (ed && caixa && !caixa.hidden) posicionar(); }, {passive: true});

  // ---------- 🔬 efeito de botão/lista: aviso de desconhecido + aprender (no painel do item)
  const TIPOS = ['botao', 'botao_icone', 'cartao', 'lista', 'painel', 'campo'];
  const selAnt = window.selecionar;
  window.selecionar = el => { selAnt && selAnt(el); setTimeout(() => painelEfeito(el), 0); };
  function painelEfeito(el) {
    const P = $('#props'); if (!P || P.hidden || !el || !TIPOS.includes(el.tipo) || !el.caixa) return;
    if (P.querySelector('.efx-desc')) P.querySelector('.efx-desc').remove();
    const m = el.efeito_medido, d = document.createElement('div'); d.className = 'efx-desc';
    d.innerHTML = (el.efeito_desconhecido ? '⚠ <b>Efeito que o CIS ainda não conhece</b> (nem o melhor desenho em CSS bateu).<br>' : '') +
      (m ? `Visto: ${esc((m.efeitos || []).join(', ') || 'liso')} · ${m.nota_db} dB<br>` : '') +
      `<button type="button">🔬 ${el.efeito_aprendido ? 'Aprender de novo' : 'Aprender este efeito'}</button> <span class="txe-i"></span>`;
    P.appendChild(d);
    d.querySelector('button').onclick = async () => { const b = d.querySelector('button'), s = d.querySelector('span'); b.disabled = true; s.textContent = 'simulando cenários e conferindo no navegador…';
      try { const r = await post('/api/efeito/aprender', {id: window.atual.id, caixa: el.caixa, tipo: el.tipo, marcado: true});
        if (r.erro) throw new Error(r.erro); window.guardarHist();
        el.efeito_aprendido = {receita_css: r.receita_css, nota_db: r.nota_navegador_db || r.nota_db, regra: r.regra}; el.efeito_desconhecido = !!r.desconhecido; el.editado = true;
        s.innerHTML = `${r.desconhecido ? '⚠ ainda não bateu' : '✓ achei'}: ${esc(r.efeitos.join(', ') || 'liso')} · ${r.cenarios} cenários · ${r.nota_navegador_db != null ? 'navegador ' + r.nota_navegador_db : 'simulação ' + r.nota_db} dB (antes ${r.base_db}). Vai para a lista de aprendizado.`;
        window.guardarEMudar(); }
      catch (e) { s.textContent = 'erro: ' + e.message; } b.disabled = false; };
  }
})();
