// (10/11 22:12, Douglas) TELA NOVA do CIS: faixa de ferramentas em grupos (estilo CorelDRAW / Photoshop), páginas do
// projeto, links entre páginas, camadas, código ao vivo em 3 colunas (HTML · CSS · JS), estrutura do site e status.
(function(){
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const aviso = (t, e) => window.aviso && window.aviso(t, e);
const els = () => (window.atual && window.atual.analise && window.atual.analise.elementos) || [];
const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));

// ---------------- faixa: as ferramentas do editor saem da lateral e vão para a faixa de cima
const ferr = $('#ferramentas'); if (ferr) $('#faixa-ferr').appendChild(ferr);
// zoom e ajuda já têm lugar próprio na faixa
['zoommais', 'zoommenos'].forEach(k => { const b = ferr && ferr.querySelector(`[data-f="${k}"]`); if (b) b.style.display = 'none'; });
$$('[data-aba-ir]').forEach(b => b.onclick = () => abrirAba(b.dataset.abaIr));
function abrirAba(n){ const b = document.querySelector(`.abas [data-aba="${n}"]`); if (b) b.click(); }
window.abrirAbaCIS = abrirAba;
$('#fx-efeitos').onclick = () => { const p = document.querySelector('#props [data-a="fxo"]'); if (window.selecionado && p) p.click(); else window.usarFerramenta && window.usarFerramenta('efeito'); };
$('#fx-anotacao').onclick = () => { const b = $('#btn-marcar'); if (b.disabled) return aviso('Gere o site primeiro.', true); b.click(); };
$('#fx-trava').onclick = () => { if (!window.selecionado && !window.travaSel) return aviso('Selecione um item primeiro (depois clique em 🎯 Só este ou aperte T).', true); window.setTrava(!window.travaSel); };
$('#fx-opcoes').onclick = () => { $('#painel-opcoes').hidden = !$('#painel-opcoes').hidden; };
$('#fechar-opcoes').onclick = () => { $('#painel-opcoes').hidden = true; };
addEventListener('keydown', e => { if (e.key === 'Escape') $('#painel-opcoes').hidden = true; });
$('#btn-salvar-proj').onclick = () => { if (!window.atual) return aviso('Nada para salvar ainda.', true); proj().salvo = Date.now(); salvarProjeto(); window.salvarProjetoArquivo(false); };
$('#btn-recarregar-site').onclick = () => { const f = $('#site'); if (f.src && f.src !== 'about:blank') f.src = f.src.replace(/([?&])v=\d+/, '$1v=' + Date.now()); };

// ---------------- zoom da imagem (faixa)
$$('[data-zoom]').forEach(b => b.onclick = () => { if (!window.setZoomImg) return; const z = window.zoomImg();
  window.setZoomImg(b.dataset.zoom === 'mais' ? z * 1.25 : b.dataset.zoom === 'menos' ? z / 1.25 : 1); });
setInterval(() => { if (window.zoomImg) $('#zoom-faixa').textContent = Math.round(window.zoomImg() * 100) + '%'; }, 500);

// ---------------- responsivo / ajustar / preencher
$$('#resp [data-resp]').forEach(b => b.onclick = () => { $$('#resp [data-resp]').forEach(x => x.classList.toggle('on', x === b));
  const s = $('#o-cel'); s.value = b.dataset.resp; s.dispatchEvent(new Event('change')); });
$('#o-cel').addEventListener('change', () => $$('#resp [data-resp]').forEach(x => x.classList.toggle('on', x.dataset.resp === $('#o-cel').value)));
const tela = v => { $('#o-tela').value = v; $('#btn-regerar').classList.add('prim'); aviso(v === 'preencher' ? 'Preencher: o site ocupa a tela toda. Clique em "Gerar de novo".' : 'Ajustar: o site aparece inteiro. Clique em "Gerar de novo".'); };
$('#btn-ajustar').onclick = () => tela('bordas'); $('#btn-preencher').onclick = () => tela('preencher');

// ---------------- alinhar / distribuir / igualar / organizar (2+ itens: Shift + clique)
function sel(min){ const L = (window.multiSel ? window.multiSel() : []).filter(q => q.caixa); if (L.length < min) { aviso(`Selecione ${min} ou mais itens (Shift + clique).`, true); return null; } return L; }
const pos = (q, x, y) => window.moverEl(q, x - q.caixa[0], y - q.caixa[1]);
$$('[data-alinhar]').forEach(b => b.onclick = () => { const L = sel(2); if (!L) return; window.guardarHist();
  const x0 = Math.min(...L.map(q => q.caixa[0])), x1 = Math.max(...L.map(q => q.caixa[0] + q.caixa[2])), y0 = Math.min(...L.map(q => q.caixa[1])), y1 = Math.max(...L.map(q => q.caixa[1] + q.caixa[3]));
  L.forEach(q => { const [x, y, w, h] = q.caixa; const m = b.dataset.alinhar;
    if (m === 'esq') pos(q, x0, y); if (m === 'dir') pos(q, x1 - w, y); if (m === 'cx') pos(q, (x0 + x1) / 2 - w / 2, y);
    if (m === 'topo') pos(q, x, y0); if (m === 'base') pos(q, x, y1 - h); if (m === 'cy') pos(q, x, (y0 + y1) / 2 - h / 2); q.editado = true; q.editado_area = true; });
  window.guardarEMudar(`${L.length} itens alinhados.`); });
$$('[data-distribuir]').forEach(b => b.onclick = () => { const L = sel(3); if (!L) return; window.guardarHist(); const h = b.dataset.distribuir === 'h', i = h ? 0 : 1;
  L.sort((a, c) => a.caixa[i] - c.caixa[i]); const ini = L[0].caixa[i], fim = L[L.length - 1].caixa[i] + L[L.length - 1].caixa[i + 2];
  const livre = (fim - ini - L.reduce((s, q) => s + q.caixa[i + 2], 0)) / (L.length - 1); let c = ini;
  L.forEach(q => { if (h) pos(q, c, q.caixa[1]); else pos(q, q.caixa[0], c); c += q.caixa[i + 2] + livre; q.editado = true; q.editado_area = true; });
  window.guardarEMudar(`${L.length} itens com espaço igual.`); });
$$('[data-igualar]').forEach(b => b.onclick = () => { const L = sel(2); if (!L) return; window.guardarHist(); const k = b.dataset.igualar === 'w' ? 2 : 3, ref = L[L.length - 1].caixa[k];
  L.forEach(q => { if (q.cx !== undefined && q.r) return; q.caixa[k] = ref; q.editado = true; q.editado_area = true; }); window.guardarEMudar('Mesmo tamanho.'); });
$$('[data-organizar]').forEach(b => b.onclick = () => { const L = (window.multiSel ? window.multiSel() : []); if (!L.length) return aviso('Selecione um item.', true); window.guardarHist();
  L.forEach(q => { const c = +q.camada || 5, m = b.dataset.organizar; q.camada = m === 'frente' ? 9 : m === 'tras' ? 1 : Math.max(1, Math.min(9, c + (m === 'subir' ? 1 : -1))); q.editado = true; });
  window.guardarEMudar(`Camada: ${L.map(q => q.id + ' → ' + q.camada).join(', ')}.`); camadas(); });

// ---------------- guias e grade por cima da imagem
const gcv = document.createElement('canvas'); gcv.className = 'guias-cv'; $('#quadro').appendChild(gcv);
function guias(){ const q = $('#quadro'), w = q.clientWidth, h = q.clientHeight; if (!w) return; gcv.width = w; gcv.height = h; const g = gcv.getContext('2d'); g.clearRect(0, 0, w, h);
  if ($('#ver-grade').checked) { g.strokeStyle = '#ffffff1c'; g.lineWidth = 1; const p = Math.max(16, w / 24); g.beginPath();
    for (let x = p; x < w; x += p) { g.moveTo(x + .5, 0); g.lineTo(x + .5, h); } for (let y = p; y < h; y += p) { g.moveTo(0, y + .5); g.lineTo(w, y + .5); } g.stroke(); }
  if ($('#ver-guias').checked) { g.setLineDash([6, 5]); g.strokeStyle = '#b48aff66'; g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke();
    g.strokeStyle = '#b48aff2a'; g.beginPath(); [1, 2].forEach(k => { g.moveTo(w * k / 3, 0); g.lineTo(w * k / 3, h); g.moveTo(0, h * k / 3); g.lineTo(w, h * k / 3); }); g.stroke(); } }
['#ver-guias', '#ver-grade'].forEach(s => $(s).addEventListener('change', guias));
new ResizeObserver(guias).observe($('#quadro'));

// ================= PÁGINAS DO PROJETO =================
let PJ = {projetos: {}, atual: ''};
const proj = () => { if (!PJ.atual || !PJ.projetos[PJ.atual]) { PJ.atual = PJ.atual || 'Meu site'; PJ.projetos[PJ.atual] = PJ.projetos[PJ.atual] || {paginas: [{id: null, nome: 'Página 1 – Inicial'}], aberta: 0}; } return PJ.projetos[PJ.atual]; };
window.CIS_paginas = () => proj().paginas;   // (12/11) janelas em órbita usam as páginas do projeto
async function carregarProjeto(){ try { PJ = await (await fetch('/api/projeto')).json(); } catch (e) {} PJ.projetos = PJ.projetos || {}; proj(); desenharPaginas(); }
let _tPj = null; function salvarProjeto(){ try { proj().editado = Date.now(); } catch (e) {} clearTimeout(_tPj); _tPj = setTimeout(() => fetch('/api/projeto', {method: 'POST', body: JSON.stringify(PJ)}).catch(() => {}), 300); }
function desenharPaginas(){ const P = proj();
  $('#lista-paginas').innerHTML = P.paginas.map((p, i) => `<div class="pg ${i === P.aberta ? 'on' : ''}" data-i="${i}" title="${p.id ? 'trabalho ' + esc(p.id) : 'página vazia: jogue uma imagem'}">${i === 0 ? '⌂' : '▭'} <span>${esc(p.nome)}</span><span class="esp"></span>${p.id ? '' : '<small>vazia</small>'}<span class="lk" title="botões que levam para esta página">${linksPara(p.id)}</span></div>`).join('');
  $$('#lista-paginas .pg').forEach(d => d.onclick = () => irPagina(+d.dataset.i));
  $('#sel-pagina').innerHTML = P.paginas.map((p, i) => `<option value="${i}" ${i === P.aberta ? 'selected' : ''}>${esc(p.nome)}</option>`).join('');
  $('#chip-projeto').textContent = '✓ Projeto: ' + PJ.atual; $('#chip-paginas').textContent = P.paginas.length + (P.paginas.length > 1 ? ' páginas' : ' página');
  const sv = $('#sel-vincular'); sv.innerHTML = '<option value="">' + (window.selecionado ? `${window.selecionado.id} leva para…` : 'Selecione um botão…') + '</option><option value="-">— nenhuma página —</option>' +
    P.paginas.map((p, i) => `<option value="${i}" ${p.id && window.selecionado && window.selecionado.link_pagina === p.id ? 'selected' : ''} ${p.id ? '' : 'disabled'}>${esc(p.nome)}${p.id ? '' : ' (vazia)'}</option>`).join('');
  status(); }
function linksPara(id){ if (!id) return ''; let n = 0; Object.values(PJ.projetos).forEach(() => {}); els().forEach(e => { if (e.link_pagina === id) n++; }); return n ? '🔗' + n : ''; }
async function irPagina(i){ const P = proj(); if (i < 0 || i >= P.paginas.length || i === P.aberta && window.atual && P.paginas[i].id === window.atual.id) return;
  if (window.atual) await window.salvarAgora();
  P.aberta = i; salvarProjeto(); const p = P.paginas[i];
  if (p.id) { try { await window.abrirTrabalho(p.id); } catch (e) { aviso('Não abriu: ' + e.message, true); } } else limparTela();
  desenharPaginas(); }
function limparTela(){ if (window.CIS_resetEntrada) window.CIS_resetEntrada(); window.atual = null; window.selecionado = null; $('#quadro').style.display = 'none'; $('#soltar').style.display = ''; $('#img-orig').removeAttribute('src');
  $('#site').removeAttribute('srcdoc'); $('#site').src = 'about:blank'; $('#vazio-site').style.display = ''; $('#vazio-site').textContent = 'Página nova: jogue a imagem desta página (arraste para a esquerda ou "Escolher imagem") e clique em "Analisar imagem".';
  ['#btn-regerar', '#btn-aba', '#btn-zip', '#btn-pasta', '#btn-marcar', '#btn-exp-marcas'].forEach(s => $(s).disabled = true); $('#btn-analisar').disabled = true;
  $('#aba-elementos').innerHTML = '<p style="color:var(--fraco)">Página nova, ainda sem imagem.</p>'; $('#info-site').textContent = ''; $('#info-img').textContent = ''; $('#selo-site').hidden = true;
  const pr = $('#props'); if (pr) pr.hidden = true; if (window.desenhar) window.desenhar(); camadas(); links(); carregarCodigo(); }
window.CIS_vincularRascunho = id => { const P = proj(), p = P.paginas[P.aberta]; if (p && !p.id) { p.id = id; salvarProjeto(); desenharPaginas(); } };
const nova = (modo) => { const P = proj(); modo = typeof modo === 'string' ? modo : ((P.paginas[P.aberta] || {}).modo || 'imagem');
  P.paginas.push({id: null, nome: `Página ${P.paginas.length + 1}`, modo}); const r = irPagina(P.paginas.length - 1);
  aviso(modo === 'zero' ? 'Página nova (do zero): escolha o tamanho e a cor do retângulo e monte o site dentro dele.' : modo === 'site' ? 'Página nova (por site): escolha a pasta do site.' : 'Página nova criada: jogue a próxima imagem.'); return r; };
// (12/11, Douglas) a tela nova (ui_nova.js) usa o projeto daqui: central de projetos, abas de página e o modo de cada página
window.CIS_PJ = {get PJ(){ return PJ; }, proj, salvar: salvarProjeto, ir: irPagina, desenhar: desenharPaginas, limpar: limparTela, nova, carregar: carregarProjeto};
$('#pg-nova').onclick = () => nova(); $('#pg-nova2').onclick = () => nova();
$('#pg-ant').onclick = () => irPagina(proj().aberta - 1); $('#pg-prox').onclick = () => irPagina(proj().aberta + 1);
$('#sel-pagina').onchange = e => irPagina(+e.target.value);
$('#pg-renomear').onclick = () => { const P = proj(), p = P.paginas[P.aberta]; const n = prompt('Nome da página:', p.nome); if (n) { p.nome = n.trim(); salvarProjeto(); desenharPaginas(); } };
const trocar = d => { const P = proj(), i = P.aberta, j = i + d; if (j < 0 || j >= P.paginas.length) return; [P.paginas[i], P.paginas[j]] = [P.paginas[j], P.paginas[i]]; P.aberta = j; salvarProjeto(); desenharPaginas(); };
$('#pg-subir').onclick = () => trocar(-1); $('#pg-descer').onclick = () => trocar(1);
$('#pg-tirar').onclick = () => { const P = proj(); if (P.paginas.length <= 1) return aviso('O projeto precisa de pelo menos uma página.', true);
  if (!confirm(`Tirar "${P.paginas[P.aberta].nome}" do projeto? (o trabalho continua salvo em "abrir trabalho salvo")`)) return;
  P.paginas.splice(P.aberta, 1); P.aberta = Math.max(0, P.aberta - 1); salvarProjeto(); irPagina(P.aberta); desenharPaginas(); };
// a página aberta recebe o trabalho que acabou de ser analisado / aberto
const _receber = window.receber;
window.receber = function(j){ _receber(j); const P = proj(), p = P.paginas[P.aberta];
  if (p && !p.id) { p.id = j.id; salvarProjeto(); }
  else if (p && p.id !== j.id) { const k = P.paginas.findIndex(q => q.id === j.id); if (k >= 0) P.aberta = k; else { if (!confirm('Pôr este trabalho como uma página nova do projeto? (Cancelar = trocar a imagem da página aberta)')) { p.id = j.id; } else { P.paginas.push({id: j.id, nome: `Página ${P.paginas.length + 1}`, modo: p.modo || 'imagem'}); P.aberta = P.paginas.length - 1; } } salvarProjeto(); }
  $('#selo-site').hidden = !j.url || j.url === 'about:blank'; $('#st-analise').textContent = $('#selo-site').hidden ? '● Rascunho salvo' : '● Site pronto';
  desenharPaginas(); camadas(); links(); carregarCodigo(); if (!$('#aba-estrutura').hidden) arvore(); };
// opção de links para a geração
const _opcoes = window.opcoes;
window.opcoes = function(){ const o = _opcoes(); return o; };
// vincular botão à página
$('#sel-vincular').onchange = e => { const q = window.selecionado, v = e.target.value; if (!q) { aviso('Selecione um botão no desenho primeiro.', true); e.target.value = ''; return; }
  if (v === '') return; window.guardarHist(); const P = proj();
  if (v === '-') { delete q.link_pagina; window.guardarEMudar(`${q.id} não leva mais para outra página.`); }
  else { const p = P.paginas[+v]; if (!p.id) return aviso('Essa página ainda está vazia (jogue a imagem dela primeiro).', true);
    if (window.atual && p.id === window.atual.id) return aviso('É a própria página.', true);
    q.link_pagina = p.id; q.editado = true; window.guardarEMudar(`${q.id} → ${p.nome}. Clique em "Gerar de novo"; no site o botão já leva para lá.`); }
  desenharPaginas(); links(); };
const _sel = window.selecionar; window.selecionar = el => { if (!el && window.travaSel) window.setTrava(false); _sel(el); desenharPaginas(); marcarCamada(); };
// exportar site com TODAS as páginas do projeto
const bz = $('#btn-zip'); const _zip = bz.onclick;
bz.onclick = async () => { const P = proj(), id = window.atual && window.atual.id;
  if (!id || window.atual.rascunho) return aviso('Gere a página antes de exportar.', true);
  if ($('#btn-regerar').classList.contains('prim')) {
    if (!confirm('Há alterações visuais ainda não aplicadas. Atualizar esta página antes de exportar?')) return;
    if (!await window.CIS_atualizarSite() || !window.atual || window.atual.id !== id) return;
  }
  const ids = P.paginas.map(p => p.id).filter(Boolean);
  if (ids.length > 1 && $('#exp-tipo').value === 'site') { try {
    const estados = await Promise.all(ids.map(async id => { const r = await fetch('/api/trabalho?id=' + encodeURIComponent(id)); return r.json(); }));
    if (estados.some(j => j.erro || !j.tem_site)) return aviso('Há páginas em rascunho: gere todas antes de exportar o projeto.', true);
    if (proj() !== P || !window.atual || window.atual.id !== id) return;
    location.href = '/api/exportar_projeto?ids=' + encodeURIComponent(ids.join(',')) + '&nome=' + encodeURIComponent(PJ.atual); $('#st-exp').textContent = '✓ exportado ' + ids.length + ' páginas'; $('#st-exp').className = 'chip ok'; } catch(e) { aviso('Não foi possível verificar as páginas: ' + e.message, true); } return; }
  _zip && _zip(); };

// ================= CAMADAS (estilo Corel / Photoshop) =================
const NOMEZ = {1: 'fundo', 2: 'linhas', 3: 'painéis', 4: 'cartões', 5: 'meio', 6: 'esferas', 7: 'setas', 8: 'ícones', 9: 'botões (frente)'};
const ZP = {percurso: 2, painel: 3, info: 3, area: 3, cartao: 4, texto: 5, particula: 5, trajetoria: 2, orbita: 2, esfera: 6, seta: 7, botao_icone: 8, campo: 8, botao: 9, estrela: 1, nuvem: 1, galaxia: 1, nitido: 9, sumir: 1, vento: 5, manter: 9};
// (12/11, Douglas) camadas em GRUPOS: por camada (como antes) ou por EFEITO (todos os anti-borrão juntos, todas as esferas...).
// Cada grupo: ▾ recolhe a lista · 👁 esconde da TELA (só deixa de desenhar na imagem, o site não muda) · 🚫 tira/volta todos do site.
const CAMG = (() => { try { return JSON.parse(localStorage.getItem('cis_camadas_grupos') || '{}'); } catch (e) { return {}; } })();
CAMG.modo = CAMG.modo || 'camada'; CAMG.fechados = CAMG.fechados || {}; CAMG.tela = CAMG.tela || {}; CAMG.item = CAMG.item || {};
const salvarCamG = () => { try { localStorage.setItem('cis_camadas_grupos', JSON.stringify(CAMG)); } catch (e) {} };
// (17/11, doug) o olho de um ITEM vence o do grupo: esconde o grupo inteiro e deixa visível só aquele (ou o contrário)
window.ocultoNaTela = el => { const it = CAMG.item[el.id]; if (it) return it === 'h';
  return !!CAMG.tela['t:' + el.tipo] || !!CAMG.tela['c:' + (+(el.camada || ZP[el.tipo] || 5))]; };
function camadas(){ const L = els(); $('#n-cam').textContent = L.length ? `(${L.length})` : '';
  if (!L.length) { $('#lista-camadas').innerHTML = '<p style="color:var(--fraco)">Sem camadas ainda.</p>'; return; }
  const z = e => +(e.camada || ZP[e.tipo] || 5); const grupos = {};
  const chave = e => CAMG.modo === 'efeito' ? 't:' + e.tipo : 'c:' + z(e);
  L.forEach(e => (grupos[chave(e)] = grupos[chave(e)] || []).push(e));
  const nomeG = k => k[0] === 't' ? ((window.NOMES || {})[k.slice(2)] || k.slice(2)) : `Camada ${k.slice(2)} · ${NOMEZ[+k.slice(2)] || ''}`;
  const ordem = Object.keys(grupos).sort((a, b) => CAMG.modo === 'efeito' ? nomeG(a).localeCompare(nomeG(b)) : (+b.slice(2)) - (+a.slice(2)));
  const item = e => `<div class="cam ${window.selecionado === e ? 'sel' : ''}" data-id="${esc(e.id)}"><button data-c="olho" class="olho" title="mostrar / esconder da TELA (o site não muda)">${window.ocultoNaTela(e) ? '<span class="off">👁</span>' : '👁'}</button>
      <button data-c="site" title="${e.ignorar ? 'voltar para o site' : 'tirar do site'}">${e.ignorar ? '↩' : '🚫'}</button>
      <button data-c="trava" title="FIXAR: está do jeito que você quer. O CIS não mexe (revisão, identificação, reverificação, aprendizado, refazer) e não dá para mover nem apagar sem querer">${e.travado ? '🔒' : '<span class="off">🔓</span>'}</button><span class="z">${esc(e.id)}</span>
      <span class="nm ${e.ignorar ? 'off' : ''}">${esc((window.NOMES || {})[e.tipo] || e.tipo)}${e.texto ? ' · ' + esc(String(e.texto).slice(0, 40)) : ''}${e.link_pagina ? ' 🔗' : ''}</span>
      <button data-c="subir" title="subir uma camada">↑</button><button data-c="descer" title="descer uma camada">↓</button></div>`;
  $('#lista-camadas').innerHTML = `<div class="cam-modo">Agrupar: <button data-m="camada" class="${CAMG.modo === 'camada' ? 'on' : ''}">por camada</button><button data-m="efeito" class="${CAMG.modo === 'efeito' ? 'on' : ''}">por efeito</button>
      <span class="dica">👁 do grupo esconde só da tela (o site não muda) · 🚫 tira do site</span></div>` +
    ordem.map(k => { const g = grupos[k], fech = !!CAMG.fechados[k], oc = !!CAMG.tela[k], fora = g.every(e => e.ignorar);
      return `<div class="cam-grupo ${oc ? 'escondido' : ''}" data-g="${esc(k)}"><button data-gc="abrir" title="recolher / abrir a lista">${fech ? '▸' : '▾'}</button>
        <button data-gc="tela" class="olho" title="${oc ? 'mostrar o grupo na tela de novo' : 'esconder o grupo inteiro da TELA (o site continua igual)'}">${oc ? '<span class="off">👁</span>' : '👁'}</button>
        <span class="gn">${esc(nomeG(k))} (${g.length})</span>
        <button data-gc="site" title="${fora ? 'voltar todos para o site' : 'tirar todos do site'}">${fora ? '↩' : '🚫'}</button>
        <button data-gc="trava" title="${g.every(e => e.travado) ? 'soltar o grupo inteiro' : 'FIXAR o grupo inteiro: o CIS não mexe em nenhum'}">${g.every(e => e.travado) ? '🔒' : '<span class="off">🔓</span>'}</button></div>` + (fech ? '' : g.map(item).join('')); }).join('');
  $$('#lista-camadas .cam-modo [data-m]').forEach(b => b.onclick = () => { CAMG.modo = b.dataset.m; salvarCamG(); camadas(); });
  $$('#lista-camadas .cam-grupo').forEach(d => { const k = d.dataset.g, g = grupos[k];
    d.querySelectorAll('[data-gc]').forEach(b => b.onclick = ev => { ev.stopPropagation(); const c = b.dataset.gc;
      if (c === 'abrir') { CAMG.fechados[k] = !CAMG.fechados[k]; salvarCamG(); return camadas(); }
      if (c === 'tela') { CAMG.tela[k] = !CAMG.tela[k]; if (!CAMG.tela[k]) delete CAMG.tela[k]; g.forEach(e => delete CAMG.item[e.id]); salvarCamG(); camadas(); return window.desenhar && window.desenhar(); }
      if (c === 'site') { window.guardarHist(); const fora = g.every(e => e.ignorar); g.forEach(e => { e.ignorar = !fora; e.editado = true; }); window.guardarEMudar(); return camadas(); }
      if (c === 'trava') { window.guardarHist(); const tudo = g.every(e => e.travado); g.forEach(e => { e.travado = !tudo; }); window.guardarEMudar(); if (window.aviso) window.aviso(tudo ? 'Grupo solto: o CIS pode ajustar de novo.' : `${g.length} itens fixados: o CIS não mexe mais neles.`); return camadas(); } }); });
  $$('#lista-camadas .cam').forEach(d => { const e = els().find(q => q.id === d.dataset.id); if (!e) return;
    d.querySelector('.nm').onclick = () => window.selecionar(e);
    d.onmouseenter = () => { window.realce = e.id; window.desenhar && window.desenhar(); if (window.piscarElemento) window.piscarElemento(e.id); };
    d.onmouseleave = () => { if (window.piscarElemento) window.piscarElemento(null); };
    d.querySelectorAll('[data-c]').forEach(b => b.onclick = ev => { ev.stopPropagation(); const c = b.dataset.c;
      if (c === 'olho') { CAMG.item[e.id] = window.ocultoNaTela(e) ? 'v' : 'h'; salvarCamG(); camadas(); return window.desenhar && window.desenhar(); }
      window.guardarHist();
      if (c === 'site') e.ignorar = !e.ignorar; if (c === 'trava') { e.travado = !e.travado; if (window.aviso) window.aviso(e.travado ? `${e.id} fixado: o CIS não mexe mais nele.` : `${e.id} solto: o CIS pode ajustar de novo.`); }
      if (c === 'subir' || c === 'descer') e.camada = Math.max(1, Math.min(9, z(e) + (c === 'subir' ? 1 : -1)));
      e.editado = true; window.guardarEMudar(); camadas(); }); });
  if (!document.getElementById('cam-grupos-css')) { const st = document.createElement('style'); st.id = 'cam-grupos-css'; st.textContent = `
    #lista-camadas .cam-modo{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:0 0 6px}#lista-camadas .cam-modo button{padding:2px 9px;border-radius:7px;cursor:pointer}
    #lista-camadas .cam-modo button.on{background:#5b2bd0;color:#fff;border-color:#b48aff}#lista-camadas .cam-modo .dica{color:var(--fraco);font-size:12px}
    #lista-camadas .cam-grupo{display:flex;align-items:center;gap:6px}#lista-camadas .cam-grupo .gn{flex:1}
    #lista-camadas .cam-grupo button{padding:0 6px;height:22px;line-height:1;background:transparent;border:1px solid #ffffff22;border-radius:6px;cursor:pointer;color:inherit}
    #lista-camadas .cam-grupo .off,#lista-camadas .cam .off{opacity:.3}
    #lista-camadas .cam-grupo{margin-top:6px;padding:3px 4px;border-radius:8px;background:#ffffff08}
    #lista-camadas .cam-grupo.escondido .gn{opacity:.5;text-decoration:line-through}
    #lista-camadas .olho{min-width:28px;font-size:14px;border-color:#b48aff66!important;background:#b48aff1a!important}`; document.head.appendChild(st); } }
function marcarCamada(){ $$('#lista-camadas .cam').forEach(d => d.classList.toggle('sel', window.selecionado && d.dataset.id === window.selecionado.id)); }

// ================= LINKS =================
function links(){ const P = proj(), L = els().filter(e => ['botao', 'botao_icone', 'cartao', 'esfera', 'campo'].includes(e.tipo) && !e.ignorar);
  const n = L.filter(e => e.link_pagina).length; $('#n-links').textContent = n ? `(${n})` : '';
  const nomeP = id => { const p = P.paginas.find(q => q.id === id); return p ? p.nome : (id ? '(fora do projeto)' : '—'); };
  $('#lista-links').innerHTML = L.length ? `<table><thead><tr><th>ID</th><th>Tipo</th><th>Texto</th><th>Leva para</th></tr></thead><tbody>${L.map(e => `<tr data-id="${esc(e.id)}"><td>${esc(e.id)}</td><td>${esc((window.NOMES || {})[e.tipo] || e.tipo)}</td><td>${esc(e.texto || '')}</td>
    <td><select data-id="${esc(e.id)}"><option value="">— nenhuma —</option>${P.paginas.map(p => p.id && (!window.atual || p.id !== window.atual.id) ? `<option value="${esc(p.id)}" ${e.link_pagina === p.id ? 'selected' : ''}>${esc(p.nome)}</option>` : '').join('')}</select></td></tr>`).join('')}</tbody></table>
    <p style="color:var(--fraco)">Depois de mudar, clique em "Gerar de novo". No "Exportar site" as páginas vão juntas e os links já apontam para o arquivo certo.</p>` : '<p style="color:var(--fraco)">Nenhum botão nesta página.</p>';
  $$('#lista-links select').forEach(s => s.onchange = () => { const e = els().find(q => q.id === s.dataset.id); window.guardarHist(); if (s.value) e.link_pagina = s.value; else delete e.link_pagina; e.editado = true; window.guardarEMudar(); desenharPaginas(); });
  $$('#lista-links tr[data-id]').forEach(tr => tr.onmouseenter = () => { window.realce = tr.dataset.id; window.desenhar && window.desenhar(); });
  status(); }

// ================= ESTRUTURA DO SITE (árvore) =================
async function arvore(){ if (!window.atual) { $('#arvore').innerHTML = '<p style="color:var(--fraco)">Sem site ainda.</p>'; return; }
  const trabalho = window.atual.id;
  const j = await (await fetch('/api/arquivos?id=' + encodeURIComponent(trabalho))).json(); if (!window.atual || window.atual.id !== trabalho) return; const it = j.itens || [];
  const raiz = {}; it.forEach(f => { const ps = f.caminho.split('/'); let n = raiz; ps.forEach((p, k) => { if (k === ps.length - 1) (n.__f = n.__f || []).push(f); else n = n[p] = n[p] || {}; }); });
  const tam = b => b > 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB';
  const ic = n => /\.html?$/.test(n) ? '🟧' : /\.css$/.test(n) ? '🟦' : /\.js$/.test(n) ? '🟨' : /\.(png|jpe?g|webp|svg)$/.test(n) ? '🖼' : /\.json$/.test(n) ? '{}' : '📄';
  const r = (n, d) => Object.keys(n).filter(k => k !== '__f').sort().map(k => `<div class="no" style="padding-left:${8 + d * 14}px" data-pasta>📁 ${esc(k)}/</div>` + r(n[k], d + 1)).join('') +
    (n.__f || []).map(f => `<div class="no" style="padding-left:${8 + d * 14}px" data-arq="${esc(f.caminho)}">${ic(f.caminho)} ${esc(f.caminho.split('/').pop())} <small style="color:var(--fraco)">${tam(f.tamanho)}</small></div>`).join('');
  const h = window.atual.analise && window.atual.analise.hierarquia_ui;
  const hNos = h && Array.isArray(h.nos) ? h.nos : [];
  const hMap = new Map(); hNos.forEach(n => { if (!hMap.has(n.pai)) hMap.set(n.pai, []); hMap.get(n.pai).push(n); });
  const feitos = new Set();
  const relevo = new Map((h && h.relevo || []).map(q => [q.id,q]));
  function visual(pai, prof) { return (hMap.get(pai) || []).map(n => {
    if (feitos.has(n.id)) return ''; feitos.add(n.id);
    return `<div class="no" style="padding-left:${8+Math.min(prof,12)*14}px" title="Hipótese espacial; origem: ${esc(n.origem)}"><b>${esc(n.papel)}</b> ${esc(n.texto || n.id)}${n.efeito_sugerido ? ' <small>· sugestão: '+esc(n.efeito_sugerido)+'</small>' : ''}${relevo.has(n.id) ? ' <small>· '+(relevo.get(n.id).origem==='dom' ? 'sombra CSS' : 'sombra provável')+'</small>' : ''}</div>` + visual(n.id, prof+1);
  }).join(''); }
  const grupos = h && Array.isArray(h.formularios) ? h.formularios : [];
  const porId = new Map(hNos.map(n => [n.id,n]));
  const nomes = ids => (ids || []).map(id => esc((porId.get(id)||{}).texto || id)).join(', ');
  const forms = grupos.length ? '<details><summary>Grupos de formulário</summary>' + grupos.map(g => '<div class="no" style="padding:8px"><b>'+esc(g.origem==='alinhamento_sem_borda'?'Sem borda · hipótese':g.origem==='dom'?'Formulário medido':'Agrupamento espacial')+'</b><br>Campos: '+nomes(g.campos)+'<br>Ações: '+nomes(g.acoes)+'</div>').join('')+'</details>' : '';
  const cam = h && h.camadas;
  const sobre = cam && Array.isArray(cam.pares) ? cam.pares : [];
  const estilos = cam && Array.isArray(cam.estilos) ? cam.estilos : [];
  const camUI = cam ? '<details><summary>Camadas e efeitos · '+sobre.length+' sobreposições · '+estilos.length+' estilos medidos</summary><p style="padding:8px;color:var(--fraco)">Interseção de caixas não determina qual camada está à frente.'+(cam.truncado?' Lista limitada.':'')+'</p>'+sobre.map(p=>'<div class="no">Sobreposição: '+nomes([p.a,p.b])+'</div>').join('')+estilos.map(p=>'<div class="no">'+nomes([p.id])+': '+esc(p.sinais.join(', '))+'</div>').join('')+'</details>' : '';
  const painel = h ? `<details open><summary>Hierarquia visual · ${hNos.length} itens · ${(h.formularios || []).length} grupos de formulário</summary><p style="padding:8px;color:var(--fraco)">Organização provável após Atualizar; efeitos sugeridos não são efeitos comprovados.${h.truncado ? ' Lista limitada a 2.000 itens.' : ''}</p>${forms}${camUI}${visual(null,1)}</details>` : '';
  $('#arvore').innerHTML = painel + `<div class="no">📁 <b>${esc(PJ.atual)}</b> · ${esc(proj().paginas[proj().aberta].nome)}</div>` + r(raiz, 1);
  $('#st-tam').textContent = 'Total: ' + tam(it.reduce((s, f) => s + f.tamanho, 0));
  $$('#arvore [data-arq]').forEach(d => d.onclick = async () => { $$('#arvore .no').forEach(x => x.classList.remove('on')); d.classList.add('on'); const c = d.dataset.arq, url = `/saidas/${encodeURIComponent(window.atual.id)}/${c}`;
    if (/\.(png|jpe?g|webp|svg)$/.test(c)) $('#arq-ver').innerHTML = `<p><b>${esc(c)}</b></p><img src="${url}?v=${Date.now()}">`;
    else if (c === 'index.html') { abrirAba('codigo'); }
    else { const t = await (await fetch(url)).text(); $('#arq-ver').innerHTML = `<p><b>${esc(c)}</b></p><pre>${esc(t.slice(0, 60000))}</pre>`; } }); }

// ================= CÓDIGO AO VIVO (HTML · CSS · JS) =================
const COL = {}; ['html', 'css', 'js'].forEach(l => { const c = document.querySelector(`.cod-col[data-l="${l}"]`); COL[l] = {col: c, ta: c.querySelector('textarea'), num: c.querySelector('.num'), real: c.querySelector('.real'), info: c.querySelector('.info')}; });
let FONTE = null, PARTES = null, BOM = null, GERADO = null, _tCod = null, _carregado = null;
// separa o index.html em: estilos (<style>), scripts embutidos (<script> sem src) e o resto (HTML com marcadores)
function separar(t){ const css = [], js = []; let h = t.replace(/<style([^>]*)>([\s\S]*?)<\/style>/g, (m, a, c) => { css.push({a, c}); return `<!--CIS:css:${css.length - 1}-->`; });
  h = h.replace(/<script(?![^>]*\bsrc=)([^>]*)>([\s\S]*?)<\/script>/g, (m, a, c) => { js.push({a, c}); return `<!--CIS:js:${js.length - 1}-->`; });
  return {h, css, js}; }
const SEPC = i => `/* ===== bloco de estilo ${i + 1} ===== */`, SEPJ = i => `// ===== script ${i + 1} =====`;
function juntarTexto(lst, sep){ return lst.map((b, i) => sep(i) + '\n' + b.c.replace(/^\n+|\n+$/g, '')).join('\n\n'); }
function lerTexto(txt, sepRe, n0){ const out = []; const partes = txt.split(sepRe); // [antes, i, conteúdo, i, conteúdo...]
  for (let k = 1; k < partes.length; k += 2) out[+partes[k] - 1] = partes[k + 1].replace(/^\n/, '').replace(/\n+$/, ''); return out; }
function compor(){ const p = PARTES; if (!p) return FONTE;
  const css = lerTexto(COL.css.ta.value, /\/\* ===== bloco de estilo (\d+) ===== \*\//), js = lerTexto(COL.js.ta.value, /\/\/ ===== script (\d+) =====/);
  let h = COL.html.ta.value;
  h = h.replace(/<!--CIS:css:(\d+)-->/g, (m, i) => `<style${(p.css[+i] || {a: ''}).a}>\n${css[+i] ?? (p.css[+i] || {c: ''}).c}\n</style>`);
  h = h.replace(/<!--CIS:js:(\d+)-->/g, (m, i) => `<script${(p.js[+i] || {a: ''}).a}>\n${js[+i] ?? (p.js[+i] || {c: ''}).c}\n</script>`);
  return h; }
function numeros(l){ const c = COL[l], n = c.ta.value.split('\n').length; let s = ''; for (let i = 1; i <= n; i++) s += i + '\n'; c.num.textContent = s; c.info.textContent = n + ' linhas'; }
function encher(t, gerado){ FONTE = t; PARTES = separar(t); if (gerado) GERADO = t; BOM = t;
  COL.html.ta.value = PARTES.h; COL.css.ta.value = juntarTexto(PARTES.css, SEPC); COL.js.ta.value = juntarTexto(PARTES.js, SEPJ);
  ['html', 'css', 'js'].forEach(l => { numeros(l); COL[l].col.classList.remove('mexido', 'quebrou'); COL[l].real.innerHTML = ''; }); estado('código do site · ' + Math.round(t.length / 1024) + ' KB'); }
async function carregarCodigo(){ if (!window.atual || !window.atual.url || window.atual.url === 'about:blank') { _carregado = null; FONTE = PARTES = BOM = GERADO = null; ['html','css','js'].forEach(l => { COL[l].ta.value = ''; numeros(l); }); return; } const id = window.atual.id; try { const r = await fetch(window.atual.url.split('?')[0] + '?v=' + Date.now()); if (!r.ok) throw Error('Código indisponível'); const t = await r.text(); if (!window.atual || window.atual.id !== id) return;
  _carregado = id; encher(t, true); $('#codigo').textContent = t; } catch (e) {} }
function estado(t, erro){ const s = $('#cod-status'); s.textContent = t; s.className = 'chip' + (erro ? '' : ' ok'); s.style.color = erro ? 'var(--erro)' : ''; }
['html', 'css', 'js'].forEach(l => { const c = COL[l];
  c.ta.addEventListener('scroll', () => { c.num.scrollTop = c.ta.scrollTop; c.real.style.transform = `translateY(${-c.ta.scrollTop}px)`; });
  c.ta.addEventListener('input', () => { numeros(l); c.col.classList.add('mexido'); if ($('#cod-auto').checked) { clearTimeout(_tCod); _tCod = setTimeout(aplicar, 900); } });
  c.ta.addEventListener('keydown', e => { if (e.key === 'Tab') { e.preventDefault(); const a = c.ta.selectionStart; c.ta.setRangeText('  ', a, c.ta.selectionEnd, 'end'); }
    if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); aplicar(); } }); });
// aplica no site de cima (sem gravar): o iframe recebe o código novo com a base da pasta do site
function aplicar(){ if (!window.atual || !PARTES || _carregado !== window.atual.id) return; const html = compor(), base = `/saidas/${encodeURIComponent(window.atual.id)}/`;
  const erros = []; const f = $('#site');
  const comBase = html.replace(/(["'(]\s*)(\.\/)?assets\//g, `$1${base}assets/`).replace(/<head([^>]*)>/i, `<head$1><base href="${base}"><script>window.__cisErros=[];addEventListener('error',e=>{__cisErros.push({m:e.message,l:e.lineno})});<\/script>`);
  f.removeAttribute('src'); f.srcdoc = comBase;
  f.onload = () => { setTimeout(() => { let er = []; try { er = f.contentWindow.__cisErros || []; } catch (e) {}
    ['html', 'css', 'js'].forEach(l => COL[l].col.classList.remove('quebrou'));
    if (er.length) { COL.js.col.classList.add('quebrou'); estado('⚠ parou de funcionar: ' + er[0].m + ' — use "↶ voltar ao anterior"', true); }
    else { BOM = html; estado('✓ aplicado no site (ainda não gravado)'); }
    ligarInspecao(); }, 400); }; }
$('#cod-aplicar').onclick = aplicar;
$('#cod-voltar').onclick = () => { if (!BOM) return; encher(BOM); aplicar(); aviso('Voltou ao último código que funcionava.'); };
$('#cod-original').onclick = () => { if (!GERADO) return; encher(GERADO); aplicar(); aviso('Voltou ao código que o gerador fez.'); };
$('#cod-salvar').onclick = async () => { if (!window.atual || !PARTES || _carregado !== window.atual.id) return estado('Abra o código desta página primeiro.', true); const html = compor();
  const j = await (await fetch('/api/salvar_codigo', {method: 'POST', body: JSON.stringify({id: window.atual.id, html})})).json();
  if (j.ok) { estado('✓ gravado no index.html'); ['html', 'css', 'js'].forEach(l => COL[l].col.classList.remove('mexido')); aviso('Código gravado no site. Atenção: "Gerar de novo" refaz o código (o seu fica em index_editado.html).'); } else estado('não gravou: ' + (j.erro || ''), true); };
$('#btn-copiar').onclick = () => navigator.clipboard.writeText(PARTES ? compor() : $('#codigo').textContent).then(() => aviso('Código copiado.'));
window.aoAbrirAba = n => { if (n === 'codigo' && window.atual && _carregado !== window.atual.id) carregarCodigo(); if (n === 'estrutura') arvore(); if (n === 'camadas') camadas(); if (n === 'links') links(); };

// marcar as linhas (num painel) que casam com um teste
function marcarLinhas(l, teste, rolar){ const c = COL[l], ls = c.ta.value.split('\n'), achou = []; ls.forEach((t, i) => { if (teste(t)) achou.push(i); });
  c.real.innerHTML = achou.slice(0, 60).map(i => `<i style="top:${4 + i * 18}px"></i>`).join('');
  if (achou.length && rolar) { c.ta.scrollTop = Math.max(0, achou[0] * 18 - 40); c.num.scrollTop = c.ta.scrollTop; c.real.style.transform = `translateY(${-c.ta.scrollTop}px)`; }
  c.info.textContent = `${ls.length} linhas · ${achou.length ? achou.length + ' marcada(s)' : 'nada aqui'}`; return achou.length; }
// clicar no site (com "Inspecionar" ligado ou Alt + clique) marca o HTML, o CSS e o JS daquele objeto
function inspecionar(alvo){ let el = alvo; while (el && el !== el.ownerDocument.body && !el.id) el = el.parentElement; if (!el || !el.id) return;
  if (window.atual && _carregado !== window.atual.id) { carregarCodigo().then(() => inspecionar(alvo)); return; }
  const id = el.id, cls = [...el.classList].filter(c => !['ver', 'on', 'selecionada', 'el', 'mov'].includes(c)), tipo = el.dataset.tipo || '';
  abrirAba('codigo'); const reId = new RegExp(`id="${id}"`);
  marcarLinhas('html', t => reId.test(t), true);
  const reC = new RegExp(`#${id}\\b` + (cls.length ? '|\\.(' + cls.map(c => c.replace(/[-]/g, '\\-')).join('|') + ')\\b' : '') + (tipo ? `|data-tipo="?${tipo}` : ''));
  marcarLinhas('css', t => reC.test(t), true);
  const reJ = new RegExp(`['"#]${id}['"\\]]` + (cls.length ? `|\\.(${cls.join('|')})\\b` : '') + (tipo ? `|['"]${tipo}['"]` : '') + '|data-clicavel');
  marcarLinhas('js', t => reJ.test(t), true);
  const q = els().find(e => e.id === id); if (q) window.selecionar(q);
  aviso(`${id}: HTML, CSS e JS dele marcados na aba Código.`); }
function ligarInspecao(){ try { const d = $('#site').contentWindow.document; if (d.__cisInsp) return; d.__cisInsp = true;
  // esfera "sem reação" (padrão no site) não recebe clique; no Inspecionar ela precisa ser clicável para ser escolhida
  const st = d.createElement('style'); st.textContent = 'body.cis-insp .el.sem-reacao{pointer-events:auto!important}'; d.head.appendChild(st);
  const sincr = () => d.body && d.body.classList.toggle('cis-insp', $('#ver-inspecionar').checked); sincr(); $('#ver-inspecionar').addEventListener('change', sincr);
  d.addEventListener('click', e => { if (!$('#ver-inspecionar').checked && !e.altKey) return; e.preventDefault(); e.stopPropagation(); inspecionar(e.target); }, true);
  d.addEventListener('mouseover', e => { if (!$('#ver-inspecionar').checked) return; let el = e.target; while (el && !el.id && el !== d.body) el = el.parentElement;
    d.querySelectorAll('[data-cis-sobre]').forEach(x => { x.style.outline = ''; delete x.dataset.cisSobre; }); if (el && el.id && el !== d.body) { el.dataset.cisSobre = 1; el.style.outline = '2px solid #b48aff'; } }, true);
} catch (e) {} }
$('#site').addEventListener('load', ligarInspecao);

// ================= STATUS =================
function status(){ const a = window.atual, P = proj(), L = els();
  $('#st-elem').textContent = a ? `• ${L.length} elementos` : '• sem imagem'; $('#n-elem').textContent = a ? `(${L.length})` : '';
  $('#st-pags').textContent = `• ${P.paginas.length} página${P.paginas.length > 1 ? 's' : ''}`;
  $('#st-site').textContent = a && a.url && a.url !== 'about:blank' ? '• Site gerado (HTML/CSS/JS)' : '';
  const lk = []; P.paginas.forEach(p => {}); const n = L.filter(e => e.link_pagina).length; $('#st-links').textContent = n ? `• ${n} botão(ões) ligados a outras páginas` : '';
  if (!a) $('#st-analise').textContent = '● aguardando imagem'; }
setInterval(status, 2000);
carregarProjeto();
})();

// (22:40) a imagem da esquerda cabe inteira no painel; a área de baixo muda de altura arrastando a borda de cima
(function(){
  const area = document.getElementById('area-esq'); if (!area) return;
  const ajustar = () => { if (document.body.classList.contains('foco')) { document.documentElement.style.removeProperty('--hq'); return; }
    const h = area.clientHeight; if (h > 60) document.documentElement.style.setProperty('--hq', (h - 6) + 'px');
    if (window.desenhar) requestAnimationFrame(() => window.desenhar()); };
  new ResizeObserver(ajustar).observe(area); ajustar();
  const gav = document.getElementById('gaveta'), pega = document.getElementById('gav-pega'); if (!gav || !pega) return;
  try { const h = +localStorage.getItem('cis_gaveta_h'); if (h > 80) gav.style.height = h + 'px'; } catch (e) {}
  let ini = null;
  pega.addEventListener('pointerdown', e => { ini = {y: e.clientY, h: gav.offsetHeight}; pega.setPointerCapture(e.pointerId); e.preventDefault(); });
  pega.addEventListener('pointermove', e => { if (!ini) return; const h = Math.max(120, Math.min(innerHeight * 0.7, ini.h - (e.clientY - ini.y))); gav.style.height = h + 'px'; });
  pega.addEventListener('pointerup', () => { if (!ini) return; ini = null; try { localStorage.setItem('cis_gaveta_h', gav.offsetHeight); } catch (e) {} });
})();

// (12/11, Douglas) 🧠 o que o CIS aprendeu: registro da última semana + rede de fórmulas, regras e receitas (separada do Nerael)
(function(){ const $ = s => document.querySelector(s), op = $('#fx-opcoes'); if (!op) return;
  const b = document.createElement('button'); b.className = 'fx-b'; b.id = 'fx-aprendizado'; b.title = 'O que ele aprendeu: registro da última semana e as fórmulas, regras e receitas tiradas dele';
  b.innerHTML = '<span class="ic">🧠</span><span class="nm">Aprendizado</span>'; op.after(b);
  const st = document.createElement('style'); st.textContent = `#cis-apr{position:fixed;inset:6vh 8vw;z-index:9500;background:#141230f6;border:1px solid #7b62ff;border-radius:14px;color:#e8e4ff;font:13px/1.45 'Segoe UI',system-ui;display:flex;flex-direction:column;box-shadow:0 20px 60px #000b}
#cis-apr header{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid #ffffff1f}#cis-apr header b{font-size:15px;color:#ffd84d}#cis-apr header .esp{flex:1}
#cis-apr .corpo{overflow:auto;padding:12px 16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}#cis-apr section{background:#ffffff0a;border:1px solid #ffffff14;border-radius:10px;padding:10px 12px}
#cis-apr h4{margin:0 0 6px;color:#bfe6ff;font-size:13px}#cis-apr ul{margin:0;padding-left:18px}#cis-apr li{margin:2px 0}#cis-apr small{opacity:.7}#cis-apr button,#cis-apr a.bt{background:#ffffff14;color:#fff;border:1px solid #ffffff33;border-radius:999px;padding:4px 12px;cursor:pointer;text-decoration:none;font-size:12px}`;
  document.head.appendChild(st);
  const esc = t => String(t ?? '').replace(/[&<>]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;'}[c]));
  b.onclick = async () => { let j; try { j = await (await fetch('/api/aprendizado')).json(); } catch (e) { return window.aviso && window.aviso('Não consegui ler o aprendizado.', true); }
    let d = $('#cis-apr'); if (d) d.remove(); d = document.createElement('div'); d.id = 'cis-apr'; const R = j.rede || {};
    const lista = (L, f, vazio) => L && L.length ? '<ul>' + L.map(x => '<li>' + f(x) + '</li>').join('') + '</ul>' : `<small>${vazio}</small>`;
    d.innerHTML = `<header><b>🧠 O que o CIS aprendeu</b><small>${R.nos || 0} nós · ${R.ligacoes || 0} ligações · rede separada do Nerael (${esc(R.versao || '')})</small><span class="esp"></span>
      <a class="bt" href="/api/aprendizado?baixar=1" download="rede_cis.json" title="a rede inteira, para usar no projeto maior">⬇ baixar a rede</a><button data-x>fechar</button></header>
      <div class="corpo">
      <section><h4>Registro da última semana</h4>${lista(j.semana, s => `<b>${esc(s.dia)}</b>: ${s.linhas} linha(s) — ${Object.entries(s.eventos).map(([k, v]) => esc(k) + ' ' + v).join(', ')}`, 'Ainda vazio: analise ou gere um site.')}
        <small>Fica só a última semana; antes de sair, cada linha já foi digerida na rede.</small></section>
      <section><h4>Regras (SE … ENTÃO …)</h4>${lista(R.regras, r => `${esc(r.regra)} <small>(${Math.round(r.confianca * 100)}%, ${r.vezes}×)</small>`, 'Aparecem quando um jeito de imagem leva à mesma escolha 3 vezes ou mais.')}</section>
      <section><h4>Receitas (ferramentas usadas juntas)</h4>${lista(R.receitas, r => `${esc(r.receita)} <small>(${r.vezes}×)</small>`, 'Ainda nenhuma combinação repetida.')}</section>
      <section><h4>Fórmulas (valores típicos)</h4>${lista(R.formulas, f => esc(f.formula), 'Ainda sem valores repetidos.')}</section>
      <section><h4>Ligações mais fortes</h4>${lista(R.ligacoes_fortes, l => `${esc(l.ligacao)} <small>(${l.peso})</small>`, '—')}</section>
      ${(() => { const C = j.cerebro || {}, r = C.resumo || {}; const nome = x => esc(String(x).replace(/^acao:/, '').replace(/^tipo:/, '').replace(/^motor:/, 'motor '));
        return `<section style="grid-column:1/-1"><h4>🕸 Cérebro que decide (grafo: ${r.nos || 0} nós · ${r.arestas || 0} ligações · ${r.regras || 0} regras nascidas)</h4>
        <small>Cada vez que você apaga, esconde, ajusta ou mantém uma detecção, as ligações entre o jeito dela (tipo, tamanho, lugar, luz, cor) e o que você fez ficam mais fortes ou mais fracas. No “Analisar”, as detecções novas acendem esses nós e a energia corre pelas ligações: a ação mais acesa é a opinião do grafo (com força ≥ 0,6 e 5+ vezes vistas, a detecção já entra escondida).</small>
        ${lista(C.regras, x => `se <b>${nome(x.se)}</b> → <b>${nome(x.entao)}</b> <small>(peso ${x.peso}, ${x.vezes}×)</small>`, 'Nenhuma regra nasceu ainda: elas aparecem com 3+ confirmações.')}
        ${C.regras_marca && C.regras_marca.length ? '<h4 style="margin-top:8px">Marca d’água: situação → motor</h4>' + lista(C.regras_marca, x => `${nome(x.se)} → <b>${nome(x.entao)}</b> <small>(peso ${x.peso}, ${x.vezes}×)</small>`, '') : ''}
        <small>Arquivo: ${esc(C.arquivo || '')}</small></section>`; })()}
      </div>`;
    document.body.appendChild(d); d.querySelector('[data-x]').onclick = () => d.remove(); };
  addEventListener('keydown', e => { if (e.key === 'Escape' && $('#cis-apr')) $('#cis-apr').remove(); });
})();
