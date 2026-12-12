// (12/11, Douglas) CIS – Redirecionador: tela para montar, sem programar, um "site de redirecionamento".
// O visitante abre o link; o site descobre o aparelho (iPhone, Android, PC...), o sistema, o navegador, o idioma,
// o horário, de onde veio etc., e manda cada um para um link diferente. Você monta os CAMINHOS em cartões
// (condições + destino), testa no simulador e o CIS escreve o index.html por baixo (motor em redirecionador_motor.js).
(function () {
'use strict';
const $ = s => document.querySelector(s);
const esc = t => String(t ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const LS = {get: (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
            set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }};
const M = window.CIS_REDIR;

// ======================= o que dá para perguntar sobre o visitante =======================
const CAMPOS = {
  aparelho:   {nome: 'Aparelho', tipo: 'lista', op: [['iphone', 'iPhone'], ['ipad', 'iPad'], ['android_celular', 'Celular Android'], ['android_tablet', 'Tablet Android'],
               ['pc_windows', 'PC Windows'], ['mac', 'Mac'], ['chromebook', 'Chromebook'], ['pc_linux', 'PC Linux'], ['outro', 'Outro']]},
  dispositivo:{nome: 'Tipo de aparelho', tipo: 'lista', op: [['celular', 'Celular'], ['tablet', 'Tablet'], ['computador', 'Computador']]},
  sistema:    {nome: 'Sistema', tipo: 'lista', op: [['ios', 'iOS (iPhone)'], ['ipados', 'iPadOS'], ['android', 'Android'], ['windows', 'Windows'], ['macos', 'macOS'],
               ['linux', 'Linux'], ['chromeos', 'ChromeOS'], ['outro', 'Outro']]},
  navegador:  {nome: 'Navegador / app', tipo: 'lista', op: [['chrome', 'Chrome'], ['safari', 'Safari'], ['firefox', 'Firefox'], ['edge', 'Edge'], ['samsung', 'Samsung Internet'],
               ['opera', 'Opera'], ['instagram', 'Dentro do Instagram'], ['facebook', 'Dentro do Facebook'], ['tiktok', 'Dentro do TikTok'], ['outro', 'Outro']]},
  idioma:     {nome: 'Idioma', tipo: 'texto', dica: 'pt, en, es… (ou pt-BR, en-US)', sug: ['pt', 'pt-BR', 'pt-PT', 'en', 'es', 'fr', 'de', 'it', 'ja', 'zh']},
  regiao:     {nome: 'País (pelo idioma)', tipo: 'texto', dica: 'BR, PT, US… (vem do idioma do aparelho)', sug: ['BR', 'PT', 'US', 'GB', 'ES', 'MX', 'AR', 'FR', 'DE']},
  fuso:       {nome: 'Fuso horário', tipo: 'texto', dica: 'America/Sao_Paulo, Europe/… (começa com)', sug: ['America/Sao_Paulo', 'America/', 'Europe/', 'Europe/Lisbon', 'Asia/']},
  hora:       {nome: 'Horário', tipo: 'hora'},
  dia:        {nome: 'Dia da semana', tipo: 'lista', op: [['1', 'Seg'], ['2', 'Ter'], ['3', 'Qua'], ['4', 'Qui'], ['5', 'Sex'], ['6', 'Sáb'], ['0', 'Dom']]},
  largura:    {nome: 'Largura da tela', tipo: 'largura'},
  origem:     {nome: 'Veio do site', tipo: 'texto', dica: 'instagram, google, facebook… (vazio = digitou o link direto)', sug: ['instagram', 'google', 'facebook', 't.co', 'youtube', 'linkedin']},
  param:      {nome: 'Parâmetro no link', tipo: 'param'},
  robo:       {nome: 'Robô / prévia de link', tipo: 'nada'},
};
const ROTULO = (campo, v) => { const o = (CAMPOS[campo].op || []).find(x => x[0] === v); return o ? o[1] : v; };

// ======================= modelos de caminho prontos =======================
const MODELOS = [
  ['iPhone e iPad → App Store', () => ({nome: 'iPhone e iPad', conds: [{campo: 'aparelho', op: 'e', valores: ['iphone', 'ipad']}], destinos: [{url: 'https://apps.apple.com/', peso: 100}]})],
  ['Android → Google Play', () => ({nome: 'Android', conds: [{campo: 'sistema', op: 'e', valores: ['android']}], destinos: [{url: 'https://play.google.com/store/apps/', peso: 100}]})],
  ['Computador', () => ({nome: 'Computador', conds: [{campo: 'dispositivo', op: 'e', valores: ['computador']}], destinos: [{url: 'https://', peso: 100}]})],
  ['Idioma inglês', () => ({nome: 'Quem fala inglês', conds: [{campo: 'idioma', op: 'e', valores: ['en']}], destinos: [{url: 'https://', peso: 100}]})],
  ['Abriu dentro do Instagram', () => ({nome: 'Dentro do Instagram', conds: [{campo: 'navegador', op: 'e', valores: ['instagram']}], destinos: [{url: 'https://', peso: 100}]})],
  ['Horário comercial', () => ({nome: 'Horário comercial', conds: [{campo: 'hora', op: 'e', de: 8, ate: 18}, {campo: 'dia', op: 'e', valores: ['1', '2', '3', '4', '5']}], destinos: [{url: 'https://', peso: 100}]})],
  ['Campanha (?utm_source=…)', () => ({nome: 'Campanha', conds: [{campo: 'param', op: 'e', nome: 'utm_source', valor: 'instagram'}], destinos: [{url: 'https://', peso: 100}]})],
  ['Teste A/B (metade para cada link)', () => ({nome: 'Teste A/B', conds: [], destinos: [{url: 'https://', peso: 50}, {url: 'https://', peso: 50}]})],
  ['Caminho em branco', () => ({nome: '', conds: [], destinos: [{url: 'https://', peso: 100}]})],
];
const condNova = campo => { const t = CAMPOS[campo].tipo;
  return t === 'hora' ? {campo, op: 'e', de: 8, ate: 18} : t === 'largura' ? {campo, op: 'e', min: '', max: 767} : t === 'param' ? {campo, op: 'e', nome: 'utm_source', valor: ''} :
    {campo, op: 'e', valores: []}; };

// ======================= aparelhos do simulador =======================
const UA = {
  iphone: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1',
  iphoneInsta: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 330.0.0.29.91 (iPhone14,5; iOS 17_5; pt_BR; pt; scale=3.00; 1170x2532)',
  ipad: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15',
  android: 'Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36',
  samsung: 'Mozilla/5.0 (Linux; Android 14; SM-A546E) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36',
  tabAndroid: 'Mozilla/5.0 (Linux; Android 13; SM-X710) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
  win: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
  edge: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0',
  mac: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15',
  linux: 'Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0',
  cros: 'Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
  robo: 'WhatsApp/2.24.12.78 A',
};
const APARELHOS = [
  ['iPhone · Safari', {ua: UA.iphone, toques: 5, largura: 390, idiomas: ['pt-BR']}],
  ['iPhone · dentro do Instagram', {ua: UA.iphoneInsta, toques: 5, largura: 390, idiomas: ['pt-BR'], origem: 'https://l.instagram.com/'}],
  ['iPad', {ua: UA.ipad, toques: 5, largura: 820, idiomas: ['pt-BR']}],
  ['Android · Chrome', {ua: UA.android, toques: 5, largura: 412, idiomas: ['pt-BR']}],
  ['Android · Samsung Internet', {ua: UA.samsung, toques: 5, largura: 384, idiomas: ['pt-BR']}],
  ['Tablet Android', {ua: UA.tabAndroid, toques: 10, largura: 800, idiomas: ['pt-BR']}],
  ['PC Windows · Chrome', {ua: UA.win, toques: 0, largura: 1920, idiomas: ['pt-BR', 'pt', 'en']}],
  ['PC Windows · Edge (inglês)', {ua: UA.edge, toques: 0, largura: 1536, idiomas: ['en-US', 'en']}],
  ['Mac · Safari', {ua: UA.mac, toques: 0, largura: 1440, idiomas: ['pt-BR']}],
  ['PC Linux · Firefox', {ua: UA.linux, toques: 0, largura: 1920, idiomas: ['es-ES', 'es']}],
  ['Chromebook', {ua: UA.cros, toques: 0, largura: 1366, idiomas: ['pt-BR']}],
  ['Robô de prévia (WhatsApp)', {ua: UA.robo, toques: 0, largura: 0, idiomas: ['']}],
];

// ======================= estado =======================
const NOVO = () => ({nome: 'Meu redirecionador', titulo: 'Redirecionando…', mensagem: 'Só um instante, levando você para o lugar certo…', espera: 0, repassar: true,
  padrao: 'https://', caminhos: [MODELOS[0][1](), MODELOS[1][1]()]});
let S = LS.get('cis_redir_rascunho', null) || NOVO();
let SIM = LS.get('cis_redir_sim', {aparelho: 0, idioma: '', hora: '', dia: '', origem: '', busca: ''});
let destaque = null;   // caminho que o simulador escolheu

const pegar = (o, p) => p === '' ? o : p.split('.').reduce((a, k) => a == null ? a : a[k], o);
const por = (o, p, v) => { const k = p.split('.'), u = k.pop(); pegar(o, k.join('.'))[u] = v; };
const guardar = () => { LS.set('cis_redir_rascunho', S); marcarSujo(true); };
let sujo = false; const marcarSujo = v => { sujo = v; $('#st-salvo').textContent = v ? '● alterações não salvas' : '✓ salvo'; $('#st-salvo').className = 'chip ' + (v ? 'tmp' : 'ok'); };

const arrumarURL = u => { u = String(u || '').trim(); if (!u || u === 'https://') return u;
  if (/^javascript:/i.test(u)) return '';
  if (!/^[a-z][a-z0-9+.-]*:|^\/|^\.\.?\/|^#/i.test(u)) u = 'https://' + u; return u; };
const urlOk = u => !!M.seguro(u) && u !== 'https://' && !/^https?:\/\/$/i.test(u);

// ======================= desenho dos cartões =======================
function htmlValor(c, p) {
  const C = CAMPOS[c.campo];
  if (C.tipo === 'lista') return `<div class="chips">${C.op.map(([v, n]) => `<button class="chip-op ${(c.valores || []).includes(v) ? 'on' : ''}" data-tog="${p}" data-v="${esc(v)}">${esc(n)}</button>`).join('')}</div>`;
  if (C.tipo === 'texto') return `<div class="txt"><input data-k="${p}.valores" data-lista="1" value="${esc((c.valores || []).join(', '))}" placeholder="${esc(C.dica)}">
      <div class="sug">${C.sug.map(s => `<button class="mini-sug" data-sug="${p}" data-v="${esc(s)}">+ ${esc(s)}</button>`).join('')}</div></div>`;
  if (C.tipo === 'hora') return `<div class="lin">das <input type="number" min="0" max="23" data-k="${p}.de" data-num="1" value="${esc(c.de)}"> h até as <input type="number" min="0" max="24" data-k="${p}.ate" data-num="1" value="${esc(c.ate)}"> h <small>(no relógio do visitante; dá para virar a noite: 22 até 6)</small></div>`;
  if (C.tipo === 'largura') return `<div class="lin">de <input type="number" min="0" data-k="${p}.min" data-num="1" value="${esc(c.min)}" placeholder="0"> até <input type="number" min="0" data-k="${p}.max" data-num="1" value="${esc(c.max)}" placeholder="sem limite"> px</div>`;
  if (C.tipo === 'param') return `<div class="lin">?<input data-k="${p}.nome" value="${esc(c.nome)}" placeholder="utm_source" style="width:120px"> = <input data-k="${p}.valor" value="${esc(c.valor)}" placeholder="qualquer valor" style="width:140px"></div>`;
  return `<div class="lin"><small>robôs do WhatsApp, Facebook, Google… que só leem o link para montar a prévia</small></div>`;
}
function htmlCond(c, i, j) {
  const p = `caminhos.${i}.conds.${j}`;
  return `<div class="cond"><div class="cab-cond">
      <select data-campo="${p}">${Object.entries(CAMPOS).map(([k, v]) => `<option value="${k}" ${k === c.campo ? 'selected' : ''}>${esc(v.nome)}</option>`).join('')}</select>
      <select data-k="${p}.op" data-re="1"><option value="e" ${c.op !== 'nao' ? 'selected' : ''}>é</option><option value="nao" ${c.op === 'nao' ? 'selected' : ''}>não é</option></select>
      <span class="esp"></span><button class="x" data-acao="rm-cond" data-i="${i}" data-j="${j}" title="tirar esta condição">✕</button></div>
    ${htmlValor(c, p)}</div>`;
}
function htmlCaminho(R, i) {
  const tot = (R.destinos || []).reduce((a, d) => a + (+d.peso || 0), 0), n = S.caminhos.length;
  return `<div class="no ${R.ativo === false ? 'desl' : ''} ${destaque === i ? 'bate' : ''}" data-i="${i}">
    <div class="no-cab"><span class="num">${i + 1}</span><input class="nome" data-k="caminhos.${i}.nome" value="${esc(R.nome)}" placeholder="Nome do caminho (ex.: iPhone)">
      <label class="liga" title="ligar/desligar este caminho"><input type="checkbox" data-k="caminhos.${i}.ativo" data-bool="1" ${R.ativo === false ? '' : 'checked'}> ativo</label>
      <button data-acao="sobe" data-i="${i}" ${i ? '' : 'disabled'} title="subir (vale antes)">↑</button><button data-acao="desce" data-i="${i}" ${i < n - 1 ? '' : 'disabled'} title="descer">↓</button>
      <button data-acao="dup" data-i="${i}" title="duplicar">⧉</button><button class="x" data-acao="rm" data-i="${i}" title="apagar caminho">🗑</button></div>
    <div class="se"><b>SE</b> o visitante atende a
      <select data-k="caminhos.${i}.modo" data-re="1"><option value="todas" ${R.modo !== 'qualquer' ? 'selected' : ''}>todas</option><option value="qualquer" ${R.modo === 'qualquer' ? 'selected' : ''}>qualquer uma</option></select>
      destas condições:</div>
    <div class="conds">${(R.conds || []).map((c, j) => htmlCond(c, i, j)).join('') || '<div class="vazio-c">Sem condição: todo mundo que chegar aqui vai por este caminho.</div>'}</div>
    <div class="add-cond">+ condição: ${['aparelho', 'sistema', 'dispositivo', 'navegador', 'idioma', 'hora'].map(k => `<button data-acao="add-cond" data-i="${i}" data-campo="${k}">${esc(CAMPOS[k].nome)}</button>`).join('')}
      <select data-acao-sel="add-cond" data-i="${i}"><option value="">mais…</option>${Object.entries(CAMPOS).map(([k, v]) => `<option value="${k}">${esc(v.nome)}</option>`).join('')}</select></div>
    <div class="entao"><b>ENTÃO</b> vai para:</div>
    ${(R.destinos || []).map((d, k) => { const u = d.url || ''; const ruim = u && u !== 'https://' && !urlOk(u);
      return `<div class="dest"><span class="seta">➜</span><input class="url ${ruim ? 'ruim' : ''}" data-k="caminhos.${i}.destinos.${k}.url" data-url="1" value="${esc(u)}" placeholder="https://seu-link.com">
        ${R.destinos.length > 1 ? `<input type="number" min="0" class="peso" data-k="caminhos.${i}.destinos.${k}.peso" data-num="1" value="${esc(d.peso)}" title="peso"><span class="pct">${tot ? Math.round((+d.peso || 0) * 100 / tot) : 0}%</span>
          <button class="x" data-acao="rm-dest" data-i="${i}" data-k="${k}" title="tirar este link">✕</button>` : ''}</div>`; }).join('')}
    <button class="link-b" data-acao="add-dest" data-i="${i}" title="dividir as visitas entre vários links (teste A/B)">+ dividir entre mais um link</button>
  </div>
  <div class="senao">não atendeu? ↓ segue para o próximo</div>`;
}
function desenhar() {
  const pad = S.padrao || '', padRuim = pad && pad !== 'https://' && !urlOk(pad);
  $('#fluxo').innerHTML = `<div class="ini">👤 <b>Visitante abre o link</b><small>o site vê o aparelho, o sistema, o navegador, o idioma e a hora dele</small></div><div class="senao">↓ confere os caminhos na ordem, o primeiro que servir ganha</div>
    ${S.caminhos.map(htmlCaminho).join('')}
    <div class="no fim ${destaque === -1 ? 'bate' : ''}"><div class="no-cab"><span class="num">★</span><b>Ninguém serviu? Link padrão</b></div>
      <div class="dest"><span class="seta">➜</span><input class="url ${padRuim ? 'ruim' : ''}" data-k="padrao" data-url="1" value="${esc(pad)}" placeholder="https://seu-site.com"></div>
      <small>Também é para onde vai quem está com o JavaScript desligado.</small></div>
    <div class="add-cam"><b>+ Novo caminho:</b> ${MODELOS.map((m, k) => `<button data-acao="modelo" data-m="${k}">${esc(m[0])}</button>`).join('')}</div>`;
  $('#o-nome').value = S.nome || ''; $('#o-titulo').value = S.titulo || ''; $('#o-msg').value = S.mensagem || '';
  $('#o-espera').value = S.espera || 0; $('#o-repassar').checked = !!S.repassar;
  atualizar();
}

// ======================= eventos (delegados) =======================
function aoDigitar(ev) {
  const el = ev.target, p = el.dataset.k; if (!p) return;
  let v = el.dataset.bool ? el.checked : el.value;
  if (el.dataset.num) v = v === '' ? '' : +v;
  if (el.dataset.lista) v = String(v).split(',').map(s => s.trim()).filter(Boolean);
  if (el.dataset.url && ev.type === 'change') { v = arrumarURL(v); el.value = v; }
  por(S, p, v); guardar();
  if (el.dataset.url) el.classList.toggle('ruim', !!v && v !== 'https://' && !urlOk(v));
  if (el.dataset.re || el.dataset.bool || (el.dataset.num && /peso$/.test(p) && ev.type === 'change')) desenhar(); else atualizar();
}
function aoClicar(ev) {
  const b = ev.target.closest('button'); if (!b) return;
  if (b.dataset.tog) { const c = pegar(S, b.dataset.tog); c.valores = c.valores || []; const v = b.dataset.v, k = c.valores.indexOf(v);
    k >= 0 ? c.valores.splice(k, 1) : c.valores.push(v); guardar(); b.classList.toggle('on', k < 0); return atualizar(); }
  if (b.dataset.sug) { const c = pegar(S, b.dataset.sug); c.valores = c.valores || []; if (!c.valores.includes(b.dataset.v)) c.valores.push(b.dataset.v); guardar(); return desenhar(); }
  const a = b.dataset.acao; if (!a) return; const i = +b.dataset.i, C = S.caminhos;
  if (a === 'modelo') { const R = MODELOS[+b.dataset.m][1](); R.ativo = true; R.modo = 'todas'; C.push(R); guardar(); desenhar();
    const nos = document.querySelectorAll('#fluxo .no[data-i]'); nos[nos.length - 1].scrollIntoView({behavior: 'smooth', block: 'center'}); return; }
  if (a === 'sobe' && i > 0) [C[i - 1], C[i]] = [C[i], C[i - 1]];
  if (a === 'desce' && i < C.length - 1) [C[i + 1], C[i]] = [C[i], C[i + 1]];
  if (a === 'dup') C.splice(i + 1, 0, JSON.parse(JSON.stringify(C[i])));
  if (a === 'rm' && confirm(`Apagar o caminho ${i + 1}${C[i].nome ? ' (' + C[i].nome + ')' : ''}?`)) C.splice(i, 1);
  if (a === 'add-cond') (C[i].conds = C[i].conds || []).push(condNova(b.dataset.campo));
  if (a === 'rm-cond') C[i].conds.splice(+b.dataset.j, 1);
  if (a === 'add-dest') { const ds = C[i].destinos = C[i].destinos || []; if (ds.length === 1 && +ds[0].peso === 100) ds[0].peso = 50; ds.push({url: 'https://', peso: 50}); }
  if (a === 'rm-dest') C[i].destinos.splice(+b.dataset.k, 1);
  guardar(); desenhar();
}
function aoTrocar(ev) {
  const el = ev.target;
  if (el.dataset.campo) { const k = el.dataset.campo.split('.'), j = +k.pop(); k.pop(); const R = pegar(S, k.join('.'));
    R.conds[j] = Object.assign(condNova(el.value), {op: R.conds[j].op}); guardar(); return desenhar(); }
  if (el.dataset.acaoSel === 'add-cond' && el.value) { const R = S.caminhos[+el.dataset.i]; (R.conds = R.conds || []).push(condNova(el.value)); guardar(); return desenhar(); }
  aoDigitar(ev);
}

// ======================= simulador =======================
function ambiente() {
  const ap = APARELHOS[SIM.aparelho] || APARELHOS[0], E = Object.assign({fuso: 'America/Sao_Paulo', origem: '', busca: ''}, ap[1]);
  const d = new Date(); E.hora = SIM.hora === '' ? d.getHours() : +SIM.hora; E.dia = SIM.dia === '' ? d.getDay() : +SIM.dia;
  if (SIM.aparelho === -1) Object.assign(E, M.coletar(), SIM.hora === '' ? {} : {hora: +SIM.hora}, SIM.dia === '' ? {} : {dia: +SIM.dia});
  if (SIM.idioma) E.idiomas = SIM.idioma.split(',').map(s => s.trim());
  if (SIM.origem) E.origem = SIM.origem; if (SIM.busca) E.busca = SIM.busca.startsWith('?') ? SIM.busca : '?' + SIM.busca;
  return E;
}
const descreve = D => `${ROTULO('aparelho', D.aparelho)} · ${ROTULO('sistema', D.sistema)} · ${ROTULO('navegador', D.navegador)} · idioma ${D.idioma || '—'}${D.regiao ? ' (' + D.regiao + ')' : ''}${D.robo ? ' · 🤖 robô' : ''}`;
function atualizar() {
  const cfg = limpo(), E = ambiente(), r = M.escolher(cfg, E, 0);
  const antes = destaque; destaque = r.caminho;
  document.querySelectorAll('#fluxo .no').forEach(n => n.classList.toggle('bate', n.classList.contains('fim') ? destaque === -1 : +n.dataset.i === destaque));
  $('#sim-res').innerHTML = `<div class="det">${esc(descreve(r.detectado))}</div>
    <div class="vai ${r.url ? '' : 'erro'}">${r.caminho >= 0 ? `Caminho <b>${r.caminho + 1}</b> · ${esc(r.nome)}` : '<b>Link padrão</b> (nenhum caminho serviu)'}<br>
    ➜ ${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.url)}</a>` : '<i>sem link válido: preencha o destino</i>'}</div>`;
  // teste rápido com todos os aparelhos
  const d = new Date();
  $('#sim-todos').innerHTML = APARELHOS.map(([n, a]) => { const e = Object.assign({fuso: 'America/Sao_Paulo', origem: '', busca: '', hora: d.getHours(), dia: d.getDay()}, a);
    const x = M.escolher(cfg, e, 0); return `<tr><td>${esc(n)}</td><td>${x.caminho >= 0 ? (x.caminho + 1) + '. ' + esc(x.nome) : 'padrão'}</td><td class="u">${esc(x.url || '—')}</td></tr>`; }).join('');
  $('#codigo').value = gerarHTML(cfg);
  void antes;
}

// ======================= o código gerado =======================
function limpo() {
  const c = JSON.parse(JSON.stringify(S));
  const pad = arrumarURL(c.padrao);
  return {padrao: urlOk(pad) ? pad : '', repassar: !!c.repassar, espera: Math.max(0, +c.espera || 0),
    caminhos: (c.caminhos || []).map(R => ({nome: R.nome || '', ativo: R.ativo !== false, modo: R.modo === 'qualquer' ? 'qualquer' : 'todas',
      conds: R.conds || [], destinos: (R.destinos || []).map(d => ({url: arrumarURL(d.url), peso: +d.peso || 0})).filter(d => urlOk(d.url))}))};
}
const jsonSeguro = o => JSON.stringify(o, null, 1).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
function gerarHTML(cfg) {
  const pad = urlOk(cfg.padrao) ? cfg.padrao : '', fontes = M.fontes.map(f => f.toString()).join('\n');
  const regra = cfg.caminhos.map((R, i) => `   ${i + 1}. ${R.nome || 'Caminho ' + (i + 1)}${R.ativo ? '' : ' (desligado)'} -> ${R.destinos.map(d => d.url).join(' | ') || '(sem link)'}`).join('\n');
  return `<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>${esc(S.titulo || 'Redirecionando…')}</title>
${pad ? `<noscript><meta http-equiv="refresh" content="0;url=${esc(pad)}"></noscript>\n` : ''}<style>
html,body{height:100%;margin:0}body{display:grid;place-items:center;background:#0f1022;color:#e9e8ff;font:16px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;text-align:center}
.c{padding:24px;max-width:420px}.g{width:38px;height:38px;margin:0 auto 18px;border:3px solid #ffffff22;border-top-color:#8b5cff;border-radius:50%;animation:g .8s linear infinite}
@keyframes g{to{transform:rotate(1turn)}}a{color:#b9a6ff}pre{text-align:left;background:#00000055;padding:12px;border-radius:8px;white-space:pre-wrap;font-size:13px}
</style>
</head>
<body>
<div class="c"><div class="g"></div><p id="m">${esc(S.mensagem || '')}</p><p><a id="l" href="${esc(pad || '#')}">Toque aqui se não abrir sozinho</a></p></div>
<script>
/* Site de redirecionamento gerado pelo CIS (Clone Imagem Site) – ${new Date().toLocaleString('pt-BR')}
   "${String(S.nome || '').replace(/\*\//g, '* /')}"
   Ordem dos caminhos (o primeiro que servir ganha):
${regra.replace(/\*\//g, '* /')}
   Link padrão -> ${pad || '(nenhum)'}
   Para TESTAR num aparelho sem ser levado embora, abra o link com ?cis_teste=1 no fim. */
(function () {
var CFG = ${jsonSeguro(cfg)};
${fontes}
var E = cisColetar(), R = cisEscolher(CFG, E), a = document.getElementById('l');
if (cisParam(E.busca, 'cis_teste') !== null) {
  var D = R.detectado, p = document.createElement('pre');
  p.textContent = 'MODO TESTE (nao redireciona)\\n\\nAparelho: ' + D.aparelho + '\\nTipo: ' + D.dispositivo + '\\nSistema: ' + D.sistema +
    '\\nNavegador: ' + D.navegador + '\\nIdioma: ' + (D.idioma || '-') + '  Pais: ' + (D.regiao || '-') + '\\nFuso: ' + (E.fuso || '-') +
    '\\nHora: ' + E.hora + 'h  Dia: ' + E.dia + '\\nLargura: ' + E.largura + 'px\\nVeio de: ' + (E.origem || '(direto)') +
    '\\n\\nCaminho: ' + (R.caminho >= 0 ? (R.caminho + 1) + '. ' + R.nome : 'link padrao') + '\\nDestino: ' + (R.url || '(nenhum)') + '\\n\\n' + E.ua;
  document.getElementById('m').textContent = ''; document.querySelector('.g').style.display = 'none'; document.querySelector('.c').insertBefore(p, a.parentNode);
  if (R.url) { a.href = R.url; a.textContent = 'Seguir para o destino'; }
  return;
}
if (!R.url) { document.getElementById('m').textContent = 'Nenhum destino configurado.'; return; }
a.href = R.url;
setTimeout(function () { location.replace(R.url); }, CFG.espera * 1000);
})();
</script>
</body>
</html>
`;
}

// ======================= salvar / abrir / baixar =======================
async function api(url, corpo) {
  const r = await fetch(url, corpo ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(corpo)} : {});
  const j = await r.json().catch(() => ({erro: 'resposta inválida'})); if (!r.ok || j.erro) throw new Error(j.erro || r.status); return j;
}
const aviso = (t, erro) => { const a = $('#aviso'); a.textContent = t; a.className = 'aviso on' + (erro ? ' erro' : ''); clearTimeout(aviso.t); aviso.t = setTimeout(() => a.className = 'aviso', 4200); };
async function listar() {
  try { const j = await api('/api/redir/lista'); $('#abrir').innerHTML = '<option value="">abrir salvo…</option>' + j.itens.map(x => `<option value="${esc(x.pasta)}">${esc(x.nome)} · ${esc(x.quando)}</option>`).join(''); }
  catch (e) { $('#abrir').innerHTML = '<option value="">(salvar no CIS indisponível)</option>'; }
}
async function salvar() {
  const cfg = limpo(), html = gerarHTML(cfg);
  if (!urlOk(cfg.padrao) && !cfg.caminhos.some(R => R.destinos.length)) return aviso('Coloque pelo menos um link de destino antes de salvar.', 1);
  try { const j = await api('/api/redir/salvar', {nome: S.nome || 'redirecionador', projeto: S, html});
    S.pasta = j.pasta; LS.set('cis_redir_rascunho', S); marcarSujo(false); listar();
    $('#link-salvo').innerHTML = `Salvo em <code>${esc(j.caminho)}</code> · <a href="${esc(j.url)}?cis_teste=1" target="_blank">abrir em modo teste</a> · <a href="${esc(j.url)}" target="_blank">abrir de verdade</a>`;
    aviso('Salvo. O site está na pasta saidas\\redirecionadores do CIS.'); }
  catch (e) { aviso('Não deu para salvar no CIS (' + e.message + '). Use “Baixar index.html”.', 1); }
}
function baixar() {
  const b = new Blob([gerarHTML(limpo())], {type: 'text/html'}), a = document.createElement('a');
  a.href = URL.createObjectURL(b); a.download = 'index.html'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

// ======================= início =======================
function iniciar() {
  const f = $('#fluxo'); f.addEventListener('input', aoDigitar); f.addEventListener('change', aoTrocar); f.addEventListener('click', aoClicar);
  ['#o-nome:nome', '#o-titulo:titulo', '#o-msg:mensagem'].forEach(x => { const [s, k] = x.split(':'); $(s).oninput = e => { S[k] = e.target.value; guardar(); atualizar(); }; });
  $('#o-espera').oninput = e => { S.espera = Math.max(0, +e.target.value || 0); guardar(); atualizar(); };
  $('#o-repassar').onchange = e => { S.repassar = e.target.checked; guardar(); atualizar(); };
  const sa = $('#sim-ap'); sa.innerHTML = '<option value="-1">Este computador (o seu de verdade)</option>' + APARELHOS.map((a, k) => `<option value="${k}">${esc(a[0])}</option>`).join('');
  sa.value = SIM.aparelho; const sDia = $('#sim-dia'); sDia.innerHTML = '<option value="">hoje</option>' + CAMPOS.dia.op.map(([v, n]) => `<option value="${v}">${n}</option>`).join('');
  [['#sim-ap', 'aparelho', 1], ['#sim-idioma', 'idioma'], ['#sim-hora', 'hora'], ['#sim-dia', 'dia'], ['#sim-origem', 'origem'], ['#sim-busca', 'busca']].forEach(([s, k, num]) => {
    const el = $(s); if (k !== 'aparelho') el.value = SIM[k] ?? ''; el.oninput = el.onchange = () => { SIM[k] = num ? +el.value : el.value; LS.set('cis_redir_sim', SIM); atualizar(); }; });
  document.querySelectorAll('.abas-d button').forEach(b => b.onclick = () => { document.querySelectorAll('.abas-d button').forEach(x => x.classList.toggle('on', x === b));
    document.querySelectorAll('.aba-d').forEach(p => p.hidden = p.id !== 'aba-' + b.dataset.aba); });
  $('#b-novo').onclick = () => { if (sujo && !confirm('Começar um redirecionador novo? O atual tem alterações não salvas.')) return; S = NOVO(); guardar(); marcarSujo(false); $('#link-salvo').textContent = ''; desenhar(); };
  $('#b-salvar').onclick = salvar; $('#b-baixar').onclick = baixar; $('#b-baixar2').onclick = baixar;
  $('#b-copiar').onclick = async () => { try { await navigator.clipboard.writeText($('#codigo').value); aviso('Código copiado.'); } catch (e) { $('#codigo').select(); document.execCommand('copy'); aviso('Código copiado.'); } };
  $('#abrir').onchange = async e => { const p = e.target.value; if (!p) return; if (sujo && !confirm('Abrir outro? O atual tem alterações não salvas.')) { e.target.value = ''; return; }
    try { const j = await api('/api/redir/abrir?pasta=' + encodeURIComponent(p)); S = j.projeto; S.pasta = p; LS.set('cis_redir_rascunho', S); marcarSujo(false);
      $('#link-salvo').innerHTML = `<a href="${esc(j.url)}?cis_teste=1" target="_blank">abrir em modo teste</a> · <a href="${esc(j.url)}" target="_blank">abrir de verdade</a>`; desenhar(); }
    catch (er) { aviso('Não abriu: ' + er.message, 1); } e.target.value = ''; };
  addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); salvar(); } });
  addEventListener('beforeunload', e => { if (sujo) { e.preventDefault(); e.returnValue = ''; } });
  desenhar(); marcarSujo(!!LS.get('cis_redir_rascunho', null) && !S.pasta); listar();
}
iniciar();
})();
