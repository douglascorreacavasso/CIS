// CIS — editar o código importado sem modificar o original.
(() => {
  const d = document.createElement('dialog'); d.id = 'cis-fonte';
  d.innerHTML = '<header><div><strong>Editar arquivos do site existente</strong><small>Cópia independente · original preservado</small></div><button data-a="fechar" aria-label="Fechar">✕</button></header>' +
    '<div class="ferr"><label>Arquivo <select aria-label="Arquivo do site"></select></label><button data-a="salvar" disabled>Salvar arquivo</button><button data-a="preview">Recarregar prévia</button><button data-a="zip">Exportar ZIP da cópia</button></div>' +
    '<p role="status" class="estado"></p><div class="painel"><textarea aria-label="Código do arquivo" spellcheck="false" disabled></textarea><iframe title="Prévia estática isolada" sandbox=""></iframe></div>' +
    '<footer>Prévia estática isolada: JavaScript e formulários ficam desativados aqui. Teste os scripts e a navegação do ZIP exportado em ambiente próprio.</footer>';
  const st = document.createElement('style');
  st.textContent = '#cis-fonte{width:min(1300px,96vw);height:90vh;max-height:90vh;border:1px solid #7566da;border-radius:14px;padding:16px;background:#15142b;color:#eee;box-sizing:border-box;overflow:auto}#cis-fonte[open]{display:flex;flex-direction:column;gap:10px}#cis-fonte::backdrop{background:#08091bdc}#cis-fonte header,#cis-fonte .ferr{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:transparent;height:auto;padding:0}#cis-fonte header>div{flex:1}#cis-fonte header small{display:block;color:#b9b5df;margin-top:4px}#cis-fonte select{max-width:45vw}#cis-fonte .painel{display:grid;grid-template-columns:1fr 1fr;min-height:200px;flex:1;gap:12px}#cis-fonte textarea{min-width:0;resize:none;background:#0b0c19;color:#e2e8ff;padding:12px;border:1px solid #5954a0;border-radius:8px;font:13px/1.5 monospace}#cis-fonte iframe{width:100%;height:100%;min-height:200px;border:1px solid #5954a0;border-radius:8px;background:white}#cis-fonte footer{font-size:12px;color:#b9b5df;padding:0;background:transparent;height:auto}#cis-fonte .estado{margin:0;min-height:1.4em;color:#80e7cd}@media(max-width:760px){#cis-fonte .painel{grid-template-columns:1fr;grid-template-rows:minmax(220px,1fr) minmax(220px,1fr)}#cis-fonte select{max-width:75vw}}';
  document.head.appendChild(st); document.body.appendChild(d);
  const $ = s => d.querySelector(s), select = $('select'), editor = $('textarea'), frame = $('iframe');
  const save = $('[data-a=salvar]'), zip = $('[data-a=zip]');
  let id = '', atual = '', entrada = '', sujo = false, ocupado = false;
  const estado = (m, erro = false) => { $('.estado').textContent = m; $('.estado').style.color = erro ? '#ff9e9e' : '#80e7cd'; };
  async function api(acao, extra = {}) {
    const r = await fetch('/api/site_fonte', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({id, acao, ...extra})});
    const j = await r.json(); if (!r.ok || j.erro) throw Error(j.erro || 'Falha HTTP ' + r.status); return j;
  }
  function controles() { select.disabled = ocupado; editor.disabled = ocupado || !atual; save.disabled = ocupado || !atual || !sujo; zip.disabled = ocupado || !entrada; }
  function previa() { if (!entrada) return; const html = /\.html?$/i.test(atual) ? atual : entrada;
    frame.src = '/api/site_fonte_preview/' + encodeURIComponent(id) + '/' + html.split('/').map(encodeURIComponent).join('/') + '?v=' + Date.now(); }
  async function ler(nome) { if (!nome) { estado('Nenhum arquivo de texto editável.', true); return; } ocupado = true; controles();
    try { const j = await api('ler', {arquivo:nome}); atual = nome; editor.value = j.texto; select.value = nome; sujo = false; previa(); estado('Arquivo aberto: ' + nome); }
    catch (e) { select.value = atual; estado(e.message, true); }
    finally { ocupado = false; controles(); }
  }
  select.onchange = () => { if (sujo && !confirm('Descartar alterações não salvas deste arquivo?')) { select.value = atual; return; } ler(select.value); };
  editor.oninput = () => { sujo = true; controles(); estado('Alterações ainda não salvas.'); };
  save.onclick = async () => { if (!atual || ocupado) return; ocupado = true; controles();
    try { await api('salvar', {arquivo:atual, texto:editor.value}); sujo = false; previa(); estado('Arquivo salvo na cópia: ' + atual); }
    catch(e) { estado(e.message, true); } finally { ocupado = false; controles(); }
  };
  $('[data-a=preview]').onclick = previa;
  zip.onclick = () => { if (sujo) return estado('Salve o arquivo antes de exportar.', true); location.href = '/api/site_fonte_zip?id=' + encodeURIComponent(id); };
  function fechar() { if (ocupado || (sujo && !confirm('Descartar alterações ainda não salvas?'))) return; frame.src = 'about:blank'; d.close(); }
  $('[data-a=fechar]').onclick = fechar; d.addEventListener('cancel', e => { e.preventDefault(); fechar(); });
  window.CIS_abrirFonte = async trabalho => {
    if (d.open || ocupado) return;
    id = trabalho; atual = entrada = ''; sujo = false; editor.value = ''; select.replaceChildren(); ocupado = true; controles(); d.showModal(); estado('Preparando cópia editável…');
    try { const j = await api('abrir'); entrada = j.entrada;
      j.arquivos.forEach(n => { const op = document.createElement('option'); op.value = n; op.textContent = n; select.appendChild(op); });
      await ler(j.arquivos.includes(entrada) ? entrada : j.arquivos[0]); }
    catch(e) { estado(e.message, true); }
    finally { ocupado = false; controles(); }
  };
})();
