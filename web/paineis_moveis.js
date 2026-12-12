// (13/11, Douglas: "os painéis deviam ser todos com opção para mover") TODO painel flutuante ganha uma alça ⠿ para arrastar.
// window.tornarArrastavel(el, nome) serve para qualquer painel novo. Depois de arrastado, o painel fica onde a pessoa pôs
// (el.dataset.movido = '1': quem posiciona o painel sozinho, como a caixinha de texto, respeita isso). 📌 volta ao automático.
(function () {
  const st = document.createElement('style');
  st.textContent = `.pm-alca{cursor:move;user-select:none;font:11px Segoe UI,sans-serif;opacity:.7;display:flex;justify-content:space-between;align-items:center;
    gap:6px;padding:1px 4px 2px;margin:-2px 0 3px;border-bottom:1px dashed #fff3;touch-action:none}.pm-alca:hover{opacity:1}
    .pm-alca button{padding:0 4px;font-size:11px;line-height:1.3;cursor:pointer}.pm-arrastando{opacity:.85;transition:none!important}`;
  document.head.appendChild(st);

  function tornarArrastavel(el, nome) {
    if (!el || el.dataset.pmOk) return; el.dataset.pmOk = '1';
    const alca = document.createElement('div'); alca.className = 'pm-alca'; alca.title = 'arraste para mover este painel';
    alca.innerHTML = `<span>⠿ ${nome || 'arraste para mover'}</span><button type="button" title="voltar ao lugar automático" hidden>📌</button>`;
    el.insertBefore(alca, el.firstChild);
    // painel que reescreve o próprio conteúdo (innerHTML) perde a alça: põe de volta
    new MutationObserver(() => { if (alca.parentElement !== el) el.insertBefore(alca, el.firstChild); }).observe(el, {childList: true});
    const pino = alca.querySelector('button');
    pino.onclick = e => { e.stopPropagation(); delete el.dataset.movido; pino.hidden = true; el.dispatchEvent(new CustomEvent('pm-voltou')); };
    let arr = null;
    alca.addEventListener('pointerdown', e => { if (e.button !== 0 || e.target.closest('button')) return; e.preventDefault(); e.stopPropagation();
      const r = el.getBoundingClientRect(); arr = {dx: e.clientX - r.left, dy: e.clientY - r.top}; alca.setPointerCapture(e.pointerId); el.classList.add('pm-arrastando'); });
    alca.addEventListener('pointermove', e => { if (!arr) return; const w = el.offsetWidth, h = el.offsetHeight;
      if (!el.dataset.movido) { const r = el.getBoundingClientRect(); el.style.width = r.width + 'px'; if (r.height > innerHeight * 0.5) el.style.height = r.height + 'px'; }
      if (getComputedStyle(el).position !== 'fixed') { if (el.parentElement !== document.body) document.body.appendChild(el); el.style.position = 'fixed'; }
      el.style.right = 'auto'; el.style.bottom = 'auto'; el.style.transform = 'none';
      el.style.left = Math.max(0, Math.min(innerWidth - Math.min(w, 80), e.clientX - arr.dx)) + 'px';
      el.style.top = Math.max(0, Math.min(innerHeight - 24, e.clientY - arr.dy)) + 'px';
      el.dataset.movido = '1'; pino.hidden = false; });
    const fim = () => { if (!arr) return; arr = null; el.classList.remove('pm-arrastando'); };
    alca.addEventListener('pointerup', fim); alca.addEventListener('pointercancel', fim);
  }
  window.tornarArrastavel = tornarArrastavel;

  // painéis que aparecem sozinhos (criados depois): pega quando surgem
  const LISTA = [['txe', 'Texto'], ['ram-painel', 'Memória'], ['bib', 'Biblioteca'], ['cis-apr', 'Aprendizado']];
  const ver = () => LISTA.forEach(([id, nome]) => { const el = document.getElementById(id); if (el) tornarArrastavel(el, nome); });
  ver(); new MutationObserver(ver).observe(document.body, {childList: true});
})();
