// (17/11, doug: "os itens do catálogo são botões que se arrastam para a fila de combinação") FILA DE ARRASTAR.
// window.CIS_FILA = {itens: [{id, caixa, desenho:[x,y,w,h], nome, valor}], vagas: [{id, caixa}]}
//  • cada item (cartão do catálogo) se arrasta com o mouse ou o dedo; o que anda é o DESENHO dele (a esfera), recortado da imagem;
//  • solto numa vaga, a vaga mostra o desenho e guarda o item (ordem = ordem das vagas); clique na vaga cheia = esvazia;
//  • o jogo lê e muda pela API: CIS_JOGO.fila() → [{vaga, item, nome, valor}], CIS_JOGO.fila.limpar(), CIS_JOGO.fila.por(i, idItem);
//  • a cada mudança o site solta o acontecimento 'fila' (detail = a lista) no document.
(function(){
  const F = window.CIS_FILA; if (!F || !(F.itens || []).length || !(F.vagas || []).length) return;
  const palco = document.querySelector('.palco'); if (!palco) return;
  const fundo = new Image(); fundo.src = 'assets/fundo.jpg';
  const css = document.createElement('style');
  css.textContent = `.cis-vaga{position:absolute;z-index:30;border-radius:12px;cursor:pointer;display:grid;place-items:center}
  .cis-vaga.alvo{box-shadow:0 0 0 2px #ffffffb0,0 0 18px 4px #b48cff99}
  .cis-vaga canvas{position:absolute;left:7%;top:7%;width:86%;height:86%;pointer-events:none}
  .cis-arrastavel{cursor:grab;touch-action:none}
  .cis-fantasma{position:fixed;z-index:9999;pointer-events:none;opacity:.92;filter:drop-shadow(0 6px 14px #000a);transform:translate(-50%,-50%) scale(1.04)}`;
  document.head.appendChild(css);
  const pc = v => (v * 100).toFixed(4) + '%';
  const estado = F.vagas.map(() => null);
  function desenho(it, alvoCanvas){ const [x, y, w, h] = it.desenho || it.caixa; const W = fundo.naturalWidth, H = fundo.naturalHeight; if (!W) return;
    const t = alvoCanvas.getContext('2d'); alvoCanvas.width = Math.max(1, Math.round(w * W)); alvoCanvas.height = Math.max(1, Math.round(h * H));
    t.clearRect(0, 0, alvoCanvas.width, alvoCanvas.height);
    // recorte redondo (o desenho do item, sem o nome de baixo)
    t.save(); t.beginPath(); t.ellipse(alvoCanvas.width / 2, alvoCanvas.height / 2, alvoCanvas.width / 2, alvoCanvas.height / 2, 0, 0, 2 * Math.PI); t.clip();
    t.drawImage(fundo, x * W, y * H, w * W, h * H, 0, 0, alvoCanvas.width, alvoCanvas.height); t.restore(); }
  const vagasEl = F.vagas.map((v, i) => { const d = document.createElement('div'); d.className = 'cis-vaga'; d.id = 'vaga_' + (v.id || i);
    d.style.cssText = `left:${pc(v.caixa[0])};top:${pc(v.caixa[1])};width:${pc(v.caixa[2])};height:${pc(v.caixa[3])}`;
    d.title = 'vaga ' + (i + 1) + ' da fila (solte um item aqui; clique para esvaziar)';
    d.addEventListener('click', () => { if (estado[i]) { estado[i] = null; d.innerHTML = ''; d.style.background = ''; mudou(); } });
    palco.appendChild(d); return d; });
  function por(i, it){ estado[i] = it; const c = document.createElement('canvas'); vagasEl[i].innerHTML = ''; vagasEl[i].appendChild(c);
    vagasEl[i].style.background = 'radial-gradient(circle, #0b0820 55%, #0b082000 72%)'; desenho(it, c); mudou(); }
  function mudou(){ const L = estado.map((it, i) => it ? {vaga: i + 1, item: it.id, nome: it.nome || '', valor: it.valor || ''} : null).filter(Boolean);
    window.CIS_FILA_ESTADO = L; document.dispatchEvent(new CustomEvent('fila', {detail: L})); }
  window.CIS_JOGO = window.CIS_JOGO || {};
  const api = () => (window.CIS_FILA_ESTADO || []).slice();
  api.limpar = () => { estado.forEach((_, i) => { estado[i] = null; vagasEl[i].innerHTML = ''; vagasEl[i].style.background = ''; }); mudou(); };
  api.por = (i, idItem) => { const it = F.itens.find(q => q.id === idItem); if (it && vagasEl[i - 1]) por(i - 1, it); };
  api.adicionar = idItem => { const k = estado.findIndex(q => !q); if (k >= 0) api.por(k + 1, idItem); };
  window.CIS_JOGO.fila = api;
  // arrastar
  F.itens.forEach(it => { const el = document.getElementById(it.id) || (() => { const d = document.createElement('div'); d.className = 'el';
      d.style.cssText = `position:absolute;left:${pc(it.caixa[0])};top:${pc(it.caixa[1])};width:${pc(it.caixa[2])};height:${pc(it.caixa[3])};z-index:25`; palco.appendChild(d); return d; })();
    el.classList.add('cis-arrastavel'); el.style.pointerEvents = 'auto'; el.dataset.filaItem = it.id;
    el.addEventListener('pointerdown', ev => { if (ev.button !== 0) return; ev.preventDefault(); const x0 = ev.clientX, y0 = ev.clientY; let g = null, sobre = -1;
      const mover = e2 => { if (!g && Math.hypot(e2.clientX - x0, e2.clientY - y0) < 6) return;
        if (!g) { g = document.createElement('canvas'); g.className = 'cis-fantasma'; desenho(it, g); const b = palco.getBoundingClientRect();
          g.style.width = (it.desenho || it.caixa)[2] * b.width + 'px'; document.body.appendChild(g); }
        g.style.left = e2.clientX + 'px'; g.style.top = e2.clientY + 'px';
        sobre = vagasEl.findIndex(v => { const r = v.getBoundingClientRect(); return e2.clientX >= r.left && e2.clientX <= r.right && e2.clientY >= r.top && e2.clientY <= r.bottom; });
        vagasEl.forEach((v, i) => v.classList.toggle('alvo', i === sobre)); };
      const soltar = () => { removeEventListener('pointermove', mover); removeEventListener('pointerup', soltar);
        vagasEl.forEach(v => v.classList.remove('alvo'));
        if (g) { g.remove(); if (sobre >= 0) por(sobre, it); }
        else el.dispatchEvent(new CustomEvent('escolhido', {detail: it, bubbles: true})); };
      addEventListener('pointermove', mover); addEventListener('pointerup', soltar); }); });
  fundo.onload = () => estado.forEach((it, i) => { if (it) por(i, it); });
})();
