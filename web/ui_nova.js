// (12/11, Douglas) TELA NOVA do CIS: central de projetos ao abrir, uma barra só de projeto (com as abas das páginas),
// MODO POR PÁGINA (Imagem → Site = duas telas; Por site e Do zero = uma tela só; troca a qualquer hora sem perder nada),
// ferramentas agrupadas por função e postas em ARCO (enche a faixa de cima, depois a coluna da esquerda, depois a da
// direita), ícones no mesmo traço, biblioteca pesquisável de componentes, barra contextual do item selecionado e
// gaveta de baixo recolhível. Não cria ferramenta nova duplicada: os botões que já existiam são MOVIDOS para o lugar novo.
(function(){
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const aviso = (t, e) => window.aviso && window.aviso(t, e);
const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const LS = {get: (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
            set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }};
const PJ = () => window.CIS_PJ;

// ======================= ÍCONES (24×24, traço 1,8, pontas redondas; a cor vem do grupo) =======================
const I = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const IC = {
  vaga: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><rect x="3.5" y="3.5" width="17" height="17" rx="3" stroke-dasharray="3 2.5"/><path d="M12 8v8M8 12h8"/></svg>',
  pulso_raio: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="5" cy="18" r="2" fill="currentColor" stroke="none"/><path d="M7 16L19 5"/><path d="M15 5h4v4"/></svg>',
  aneis: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><ellipse cx="12" cy="13" rx="9" ry="5"/><ellipse cx="12" cy="13" rx="5" ry="2.6"/><circle cx="12" cy="13" r="1" fill="currentColor"/></svg>',
  plasma: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="12" cy="12" r="3" fill="currentColor" stroke="none"/><path d="M12 9C10 6 7 6 5 4M15 12c3-1 4-3 6-4M12 15c1 3 0 5 1 7M9 12c-3 1-5 0-7 2"/></svg>',
  deslizante: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M3 12h18"/><circle cx="14" cy="12" r="3.2" fill="currentColor" stroke="none"/></svg>',
  chave: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="2.5" y="7" width="19" height="10" rx="5"/><circle cx="16.5" cy="12" r="3.2" fill="currentColor" stroke="none"/></svg>',
  selecionar: I('<path d="M5 3.5l13 7.2-5.6 1.6-2.4 5.4z"/><path d="M12.6 12.4l4.6 4.6"/>'),
  area: I('<rect x="4" y="4" width="16" height="16" rx="1.5" stroke-dasharray="3 2.4"/><path d="M4 9V4h5M15 20h5v-5"/>'),
  separar: I('<rect x="2.5" y="5" width="19" height="14" rx="1.5" stroke-dasharray="3 2.2"/><rect x="5.5" y="8.5" width="5" height="7" rx="1.5"/><rect x="13.5" y="8.5" width="5" height="7" rx="1.5"/>'),
  varinha: I('<path d="M4 20l10-10"/><path d="M12.5 8.5l3 3"/><path d="M17 3v3M15.5 4.5h3M20 8v2M19 9h2M10 3.5v1.5M9.25 4.25h1.5"/>'),
  treino: I('<path d="M4 20l3.5-1 10-10-2.5-2.5-10 10z"/><path d="M14 6.5l2.5 2.5"/><circle cx="17.5" cy="17.5" r="3.5" stroke-dasharray="2.4 1.6"/>'),
  laco: I('<ellipse cx="12" cy="9.5" rx="8" ry="5.5" stroke-dasharray="3 2.2"/><path d="M8.5 14.3c-1.4 1.8-1.3 3.9.6 5.2"/><circle cx="9.6" cy="19.8" r="1"/>'),
  trava: I('<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r=".8" fill="currentColor"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>'),
  lixeira: I('<path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13"/><path d="M10 11v5M14 11v5"/>'),
  desfazer: I('<path d="M9 7L4.5 11.5 9 16"/><path d="M5 11.5h9a5 5 0 0 1 0 10h-2"/>'),
  texto: I('<path d="M5 6V4.5h14V6M12 4.5v15M9 19.5h6"/>'),
  seta: I('<path d="M4 18c4-1 9-5 13-12"/><path d="M11.5 6.5L17 6l.6 5.5"/>'),
  anotacao: I('<path d="M4 20l1-4L15.5 5.5l3 3L8 19z"/><path d="M13.5 7.5l3 3"/><path d="M14 20h6"/>'),
  pincel: I('<path d="M14.5 4.5l5 5-6.5 6.5-5-5z"/><path d="M8 11l-1.2 1.2c-1.2 1.2-.8 3-2.8 4.8 2.6.6 5 .2 6.8-1.8L12 14"/>'),
  botao: I('<rect x="3" y="6" width="18" height="9" rx="4.5"/><path d="M8 10.5h5"/><path d="M15.5 14l4.5 6.5-2 .2-1 1.8z"/>'),
  biblioteca: I('<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><circle cx="16.5" cy="16.5" r="3"/><path d="M18.7 18.7L21 21"/>'),
  efeito: I('<path d="M12 3l1.9 4.7L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.8z"/><path d="M18.5 15.5l.8 1.9 1.9.8-1.9.8-.8 1.9-.8-1.9-1.9-.8 1.9-.8z"/>'),
  movimento: I('<circle cx="15" cy="12" r="5"/><path d="M3 9h5M2 12h5M3 15h5"/>'),
  esfera: I('<circle cx="12" cy="12" r="8.5"/><path d="M8 8.5a4.5 4.5 0 0 1 4-2" /><ellipse cx="12" cy="12" rx="8.5" ry="3" opacity=".55"/>'),
  v3: I('<circle cx="12" cy="12" r="5.5"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-25 12 12)"/><circle cx="19.6" cy="8.6" r="1.1" fill="currentColor"/>'),
  estrela: I('<path d="M12 2.5c.6 5 1.5 6.5 9.5 9.5-8 3-8.9 4.5-9.5 9.5-.6-5-1.5-6.5-9.5-9.5 8-3 8.9-4.5 9.5-9.5z"/>'),
  nuvem: I('<path d="M7 16.5h10a3.8 3.8 0 0 0 .3-7.6A5.6 5.6 0 0 0 6.6 9.8 3.4 3.4 0 0 0 7 16.5z"/><path d="M12.5 13.5l-1.8 3.2h2.4L11.3 21"/>'),
  fazernuvem: I('<path d="M6.5 18h10a3.8 3.8 0 0 0 .3-7.6A5.6 5.6 0 0 0 6.1 11.3 3.4 3.4 0 0 0 6.5 18z"/><path d="M19 2.5v5M16.5 5h5"/>'),
  vento: I('<path d="M3 8h11a3 3 0 1 0-3-3"/><path d="M3 12h15a3 3 0 1 1-3 3"/><path d="M3 16h7"/>'),
  percurso: I('<path d="M4 18c2-7 6-1 8-7s6-6 8-6" stroke-dasharray="2.6 2.4"/><circle cx="4" cy="18" r="2"/><circle cx="20" cy="5" r="2"/>'),
  paleta: I('<path d="M12 3a9 9 0 1 0 0 18c1.2 0 1.6-1 1.1-1.9-.6-1 .1-2.1 1.2-2.1H17a4 4 0 0 0 4-4c0-5.5-4-10-9-10z"/><circle cx="7.5" cy="11" r="1.1" fill="currentColor"/><circle cx="10" cy="7" r="1.1" fill="currentColor"/><circle cx="15" cy="7.5" r="1.1" fill="currentColor"/>'),
  janelas: I('<ellipse cx="12" cy="13" rx="10" ry="4.5" opacity=".6"/><rect x="8" y="5" width="8" height="7" rx="1"/><path d="M8 7.3h8"/>'),
  nitido: I('<path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4"/><path d="M12 7.5l4 4.5-4 4.5-4-4.5z"/>'),
  manter: I('<path d="M3 15l9 4.5 9-4.5"/><path d="M12 3.5l1.5 3.1 3.4.5-2.5 2.4.6 3.4-3-1.6-3 1.6.6-3.4-2.5-2.4 3.4-.5z"/>'),
  sumir: I('<path d="M13 4l7 7-5.5 5.5-7-7z"/><path d="M8 10l-4.5 4.5c-.8.8-.8 2 0 2.8l1.2 1.2c.8.8 2 .8 2.8 0L12 14"/><path d="M19 17.5l.7 1.6 1.6.7-1.6.7-.7 1.6-.7-1.6-1.6-.7 1.6-.7z"/>'),
  btn_marca: I('<path d="M4 17.5c3-1 5-1 8 0s5 1 8 0"/><path d="M7 7.5h10M12 7.5v7" opacity=".55"/><path d="M16.5 3.5l4 4-6.5 6.5h-4v-4z"/>'),
  tirarfundo: I('<rect x="3" y="3.5" width="18" height="17" rx="2" stroke-dasharray="2.8 2.4"/><circle cx="12" cy="10" r="3"/><path d="M6.5 18.5c1-3 3-4.3 5.5-4.3s4.5 1.3 5.5 4.3"/>'),
  intocado: I('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M6.5 15.5l3.5-3.5 2.5 2.5 2-2 3 3"/><rect x="14.5" y="2" width="6" height="5" rx="1"/>'),
  ignorartudo: I('<rect x="3.5" y="3.5" width="17" height="17" rx="2" opacity=".55"/><path d="M7 7l10 10M17 7L7 17"/>'),
  camadas: I('<path d="M12 3.5l9 4.5-9 4.5L3 8z"/><path d="M3 12l9 4.5 9-4.5"/><path d="M3 16l9 4.5 9-4.5"/>'),
  codigo: I('<path d="M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5M13.5 4.5l-3 15"/>'),
  estrutura: I('<rect x="9" y="3" width="6" height="4.5" rx="1"/><rect x="3" y="16.5" width="6" height="4.5" rx="1"/><rect x="15" y="16.5" width="6" height="4.5" rx="1"/><path d="M12 7.5v4.5M6 16.5V12h12v4.5"/>'),
  links: I('<path d="M10 14a4.2 4.2 0 0 0 6 0l3-3a4.2 4.2 0 0 0-6-6l-1 1"/><path d="M14 10a4.2 4.2 0 0 0-6 0l-3 3a4.2 4.2 0 0 0 6 6l1-1"/>'),
  opcoes: I('<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>'),
  aprendizado: I('<circle cx="6" cy="7" r="2"/><circle cx="18" cy="6" r="2"/><circle cx="12" cy="13" r="2.4"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="18" r="2"/><path d="M7.6 8.3l2.7 3M16.5 7.4l-3 3.6M10.3 14.8l-2.8 2.9M13.9 14.5l2.6 2.3"/>'),
  ajuda: I('<circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.4 2.4c-.7.3-1 .8-1 1.6v.4"/><circle cx="12" cy="16.9" r=".6" fill="currentColor"/>'),
  teclas: I('<rect x="2.5" y="6" width="19" height="12" rx="2"/><path d="M6 10h.01M9 10h.01M12 10h.01M15 10h.01M18 10h.01M7 14h10"/>'),
  mouse: I('<rect x="8" y="7" width="8" height="13" rx="4"/><path d="M12 7v4M5 4l1.5 1.5M19 4l-1.5 1.5M12 2v2"/>'),
  modal: I('<rect x="2.5" y="4" width="19" height="16" rx="2" opacity=".5"/><rect x="6.5" y="8" width="11" height="8" rx="1.5"/><path d="M15 10l-1.5 1.5M13.5 10l1.5 1.5"/>'),
  topo: I('<path d="M5 4h14"/><path d="M12 20V8M7 13l5-5 5 5"/>'),
  leitura: I('<rect x="3" y="10" width="18" height="4" rx="2"/><path d="M3 12h10" stroke-width="4"/>'),
  inicio: I('<path d="M3.5 11L12 4l8.5 7"/><path d="M6 9.5V20h12V9.5"/><path d="M10 20v-5h4v5"/>'),
  salvar: I('<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>'),
  exportar: I('<path d="M12 15V3.5M7.5 8L12 3.5 16.5 8"/><path d="M4.5 13v6.5h15V13"/>'),
  analisar: I('<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/><path d="M8 10.5h5M10.5 8v5"/>'),
  regerar: I('<path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3"/><path d="M19.5 4v4.5H15"/>'),
  imagem: I('<rect x="3" y="4.5" width="18" height="15" rx="2"/><circle cx="8.5" cy="9.5" r="1.8"/><path d="M3.5 17.5l5-5 4 4 3-3 5 5"/>'),
  site: I('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.8 3 2.8 15 0 18M12 3c-2.8 3-2.8 15 0 18"/>'),
  zero: I('<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M12 8.5v7M8.5 12h7"/>'),
  pasta: I('<path d="M3 7.5V18a1.5 1.5 0 0 0 1.5 1.5h15A1.5 1.5 0 0 0 21 18V9a1.5 1.5 0 0 0-1.5-1.5H12L10 5H4.5A1.5 1.5 0 0 0 3 6.5z"/>'),
  novo: I('<path d="M6 3.5h8l4 4v13H6z"/><path d="M14 3.5v4h4M12 11v6M9 14h6"/>'),
  editar: I('<path d="M4 20l1-4L15.5 5.5l3 3L8 19z"/>'),
  olho: I('<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>'),
  mais: I('<path d="M12 5v14M5 12h14"/>'),
  menu: I('<path d="M4 7h16M4 12h16M4 17h16"/>'),
  desktop: I('<rect x="3" y="4.5" width="18" height="12" rx="1.5"/><path d="M9 20h6M12 16.5V20"/>'),
  tablet: I('<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M11 18h2"/>'),
  celular: I('<rect x="7.5" y="3" width="9" height="18" rx="2"/><path d="M11 18h2"/>'),
  deitado: I('<rect x="3" y="7.5" width="18" height="9" rx="2"/><path d="M18 11v2"/>'),
  duplicar: I('<rect x="8" y="8" width="12" height="12" rx="1.5"/><path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8"/>'),
  frente: I('<rect x="9" y="9" width="11" height="11" rx="1.5"/><path d="M4 15V5.5A1.5 1.5 0 0 1 5.5 4H15" stroke-dasharray="2.4 2"/>'),
  tras: I('<rect x="4" y="4" width="11" height="11" rx="1.5" stroke-dasharray="2.4 2"/><path d="M9 20h9.5a1.5 1.5 0 0 0 1.5-1.5V9"/>'),
  estrelinha: I('<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.9z"/>'),
};

// ======================= GRUPOS (ordem = ordem do arco: em cima → esquerda → direita) =======================
// cada item: data-f de uma ferramenta do editor, ou '#id' de um botão que já existia, ou '@acao' (botão desta tela)
const CATS = [
  {id: 'selecao', nome: 'Seleção e navegação', cor: '#cfd9ff', itens: ['selecionar', 'area', 'separar', 'varinha', 'laco', '#fx-trava', 'lixeira', '@zoom']},
  {id: 'desenho', nome: 'Desenho e texto', cor: '#9fc3ff', itens: ['texto', 'seta', '#fx-anotacao', 'pincel', 'treino']},
  {id: 'comp', nome: 'Componentes', cor: '#ffc061', itens: ['botao', 'deslizante', 'chave', 'vaga', '@favoritos', '@biblioteca']},
  {id: 'efeitos', nome: 'Efeitos especiais', cor: '#ff79e1', itens: ['efeito', 'movimento', 'esfera', 'v3', 'percurso', 'estrela', 'pulso_raio', 'aneis', 'plasma', 'nuvem', 'fazernuvem', 'vento', 'paleta', 'comp_janelas']},
  {id: 'ajustes', nome: 'Ajustes da imagem', cor: '#5fe3ff', itens: ['nitido', 'manter', 'sumir', 'tirarfundo', '#btn-marca', 'intocado', 'ignorartudo']},
  {id: 'inter', nome: 'Interações', cor: '#ff9f5a', itens: ['comp_mouse', 'comp_teclas', 'comp_modal', 'comp_topo', 'comp_leitura', 'comp_carregamento', '[data-aba-ir="links"]']},
  {id: 'estr', nome: 'Estrutura', cor: '#b99bff', itens: ['[data-aba-ir="camadas"]', '[data-aba-ir="codigo"]', '[data-aba-ir="estrutura"]', '#fx-opcoes', '#fx-aprendizado', 'ajuda']},
];
const INTERACOES = new Set(CATS.find(c => c.id === 'inter').itens.filter(k => k.startsWith('comp_')));
const NOME_CURTO = {fx_trava: 'Só este', comp_janelas: 'Janelas órbita', comp_mouse: 'Efeito mouse', comp_teclas: 'Teclas', comp_modal: 'Pop-up', comp_topo: 'Voltar topo', comp_leitura: 'Leitura', comp_carregamento: 'Carregando',
  nuvem: 'Raios', fazernuvem: 'Fazer nuvem', v3: 'Esfera 3D', tirarfundo: 'Tirar fundo', btn_marca: 'Marca d\'água', sumir: 'Pincel mágico', nitido: 'Anti-borrão', manter: 'Por cima', ignorartudo: 'Ignorar tudo', paleta: 'Paleta área', treino: 'Treino focado'};
const ICONE_DE = {'#fx-trava': 'trava', '#fx-anotacao': 'anotacao', '#fx-opcoes': 'opcoes', '#fx-aprendizado': 'aprendizado', '[data-aba-ir="links"]': 'links', '[data-aba-ir="camadas"]': 'camadas',
  '[data-aba-ir="codigo"]': 'codigo', '[data-aba-ir="estrutura"]': 'estrutura', comp_janelas: 'janelas', comp_mouse: 'mouse', comp_teclas: 'teclas', comp_modal: 'modal', comp_topo: 'topo', comp_leitura: 'leitura'};

// ======================= ESTILO =======================
const st = document.createElement('style'); st.textContent = `
:root{--cis-roxo:#8b5cff;--cis-roxo2:#5b2bd0;--cis-fundo:#0b0c1d;--cis-painel:#13122c;--cis-linha:#2c2a55}
body.cis-nova #topo,body.cis-nova #acoes,body.cis-nova #faixa,body.cis-nova #linha-paginas,body.cis-nova #paginas{display:none!important}
body.cis-nova .gav-corpo{grid-template-columns:1fr!important}
#barra-proj{display:flex;align-items:center;gap:6px;padding:6px 10px;background:linear-gradient(180deg,#17143a,#110f2b);border-bottom:1px solid var(--cis-linha);min-height:48px;flex-wrap:nowrap;overflow:hidden}
#barra-proj .marca2{display:flex;align-items:center;gap:7px;font:700 16px 'Segoe UI',system-ui;color:#fff;margin-right:4px;white-space:nowrap}
#barra-proj .marca2 img{width:24px;height:24px}
#barra-proj .bp{display:inline-flex;align-items:center;gap:6px;height:34px;padding:0 10px;border-radius:9px;border:1px solid #3a3570;background:#1b1842;color:#e6e3ff;font:13px 'Segoe UI',system-ui;white-space:nowrap;cursor:pointer}
#barra-proj .bp svg{width:18px;height:18px;flex:none}
#barra-proj .bp:hover{border-color:#8b5cff;background:#241f57}
#barra-proj .bp.prim{background:linear-gradient(180deg,#8b5cff,#5b2bd0);border-color:#a98bff;color:#fff;font-weight:600}
#barra-proj .bp.prim:disabled,#barra-proj .bp:disabled{opacity:.42;cursor:default;filter:saturate(.4)}
#barra-proj .bp.ico{padding:0 8px}
#barra-proj .div{width:1px;height:26px;background:#2f2b5e;margin:0 3px;flex:none}
#barra-proj .esp{flex:0 1 0;min-width:4px}
#bp-abas{display:flex;align-items:center;gap:3px;overflow-x:auto;min-width:120px;flex:1 1 0;scrollbar-width:thin}
#barra-proj.aperta1 #bp-modo .rot,#barra-proj.aperta2 .bp.so-ic span,#barra-proj.aperta3 #bp-ver button span,#barra-proj.aperta4 .bp.so-ic3 span,#barra-proj.aperta5 #bp-modo button span,#barra-proj.aperta6 .marca2 span{display:none}#barra-proj.aperta6 #bp-abas{min-width:80px}
#barra-proj > *:not(#bp-abas):not(.esp){flex-shrink:0}
#bp-abas .aba{display:inline-flex;align-items:center;gap:5px;height:30px;padding:0 9px;border-radius:8px;border:1px solid #332f66;background:#16143a;color:#cfc8ff;font:12.5px 'Segoe UI';white-space:nowrap;cursor:pointer}
#bp-abas .aba svg{width:15px;height:15px;opacity:.9}#bp-abas .aba.on{background:linear-gradient(180deg,#6d3cf0,#4b22b8);border-color:#a98bff;color:#fff}
#bp-abas .aba.vazia{font-style:italic;opacity:.8}
#bp-modo{display:flex;border:1px solid #3a3570;border-radius:10px;overflow:hidden;flex:none}
#bp-modo button{display:inline-flex;align-items:center;gap:5px;height:32px;padding:0 9px;border:0;border-radius:0;background:#16143a;color:#bdb5ff;font:12.5px 'Segoe UI';white-space:nowrap}
#bp-modo button+button{border-left:1px solid #3a3570}#bp-modo button svg{width:16px;height:16px}
#bp-modo button.on[data-m="imagem"]{background:#1d4f8f;color:#fff}#bp-modo button.on[data-m="site"]{background:#126b66;color:#fff}#bp-modo button.on[data-m="zero"]{background:#5b2bd0;color:#fff}
#bp-modo .rot{display:flex;align-items:center;padding:0 7px;font:11px 'Segoe UI';color:#8f88c9;background:#100e28}
#bp-ver{display:none;border:1px solid #3a3570;border-radius:10px;overflow:hidden;flex:none}body.unico #bp-ver{display:flex}
#bp-ver button{height:32px;padding:0 9px;border:0;border-radius:0;background:#16143a;color:#bdb5ff;font:12.5px 'Segoe UI';display:inline-flex;align-items:center;gap:5px}#bp-ver button svg{width:16px;height:16px}
#bp-ver button.on{background:#2b2670;color:#fff}
#bp-resp{display:flex;gap:2px}#bp-resp button{width:32px;height:32px;padding:0;display:grid;place-items:center;border-radius:8px;background:#16143a;border:1px solid #332f66;color:#bdb5ff}
#bp-resp button svg{width:17px;height:17px}#bp-resp button.on{background:#4b22b8;color:#fff;border-color:#a98bff}
#bp-zoom{display:flex;align-items:center;gap:2px}#bp-zoom button{height:30px;min-width:30px;padding:0 6px;border-radius:8px}
#barra-proj #chip-salvo{flex:none}
.bp-menu{position:fixed;z-index:9500;min-width:240px;max-height:80vh;overflow:auto;padding:6px;border-radius:12px;background:#17143a;border:1px solid #6f55e8;box-shadow:0 14px 40px #000b;display:flex;flex-direction:column;gap:2px}
.bp-menu[hidden]{display:none}
.bp-menu .mi{display:flex;align-items:center;gap:9px;padding:7px 10px;border-radius:8px;border:0;background:transparent;color:#e6e3ff;font:13px 'Segoe UI';text-align:left;cursor:pointer;width:100%}
.bp-menu .mi:hover{background:#ffffff12}.bp-menu .mi svg{width:17px;height:17px;flex:none;color:#b99bff}.bp-menu .mi small{margin-left:auto;color:#8f88c9}
.bp-menu .mt{font:600 11px 'Segoe UI';color:#ffd84d;padding:6px 10px 2px}.bp-menu hr{border:0;border-top:1px solid #2f2b5e;margin:4px 2px}
.bp-menu .linha{display:flex;align-items:center;gap:6px;padding:4px 10px;flex-wrap:wrap}.bp-menu .linha > *{font-size:12.5px}
/* ---- arco de ferramentas ---- */
#arco-topo{display:flex;align-items:stretch;gap:6px;padding:5px 8px;background:#0f0d26;border-bottom:1px solid var(--cis-linha);overflow:hidden;flex:none}
#arco-esq,#arco-dir{display:flex;flex-direction:column;gap:6px;padding:6px 5px;overflow-y:auto;overflow-x:hidden;flex:none;scrollbar-width:thin;background:#0f0d26}
#arco-esq{border-right:1px solid var(--cis-linha)}#arco-dir{border-left:1px solid var(--cis-linha)}
#arco-esq:empty,#arco-dir:empty{display:none}
.ab{display:flex;flex-direction:column;border:1px solid color-mix(in srgb,var(--cat) 35%,transparent);border-radius:11px;background:#141233;padding:2px 3px 3px;flex:none}
.ab-t{font:600 10px 'Segoe UI',system-ui;color:var(--cat);padding:1px 5px 2px;letter-spacing:.2px;white-space:nowrap}
.ab-b{display:flex;gap:1px}.vert .ab-b{display:grid;grid-template-columns:54px} /* (12/11) colunas da lateral: um item por linha */
.vert .ab-t{white-space:normal;width:54px;text-align:center;line-height:1.15;padding:2px 0 3px}
#arco-topo.cheio > .ab{flex-grow:1}#arco-topo.cheio .ab-b{justify-content:space-around}
.ab-b > .bt-zoom{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;width:54px;height:46px}
.bt-zoom .zl{display:flex;gap:2px}.bt-zoom button{width:24px;height:20px;padding:0!important;border-radius:6px;font:13px/1 'Segoe UI';background:#1b1842;border:1px solid #3a3570;color:#dfe2ff}
.bt-zoom #zoom-faixa{width:52px;height:20px;font-size:11px}
.ab-b > button,.ab-b > .bt-x{display:flex!important;flex-direction:column!important;align-items:center;justify-content:flex-start;gap:2px;width:54px;height:46px;padding:4px 1px 2px!important;
  border-radius:9px!important;border:1px solid transparent!important;background:transparent!important;color:color-mix(in srgb,var(--cat) 80%,#fff)!important;cursor:pointer;font:inherit;margin:0!important;box-shadow:none!important}
.ab-b > button:hover{background:#ffffff10!important;border-color:#ffffff1c!important}
.ab-b > button.on{background:linear-gradient(180deg,#7a45f0,#5b2bd0)!important;border-color:#c0a4ff!important;color:#fff!important;box-shadow:0 0 12px #8b5cff88!important}
.ab-b > button .ic{width:21px!important;height:21px!important;display:block;font-size:0!important;line-height:0}.ab-b > button .ic svg{width:100%;height:100%}
.ab-b > button .nm{font:9.5px/1.1 'Segoe UI',system-ui!important;color:#dfe2ff;max-width:53px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:block}
.ab-b > button.on .nm{color:#fff}
.ab-b > button.sem{opacity:.35}
/* ---- modos da página ---- */
body.unico #divisor,body.unico #dir{display:none!important}body.unico #esq{flex:1 1 auto!important}
body.unico.ver-site #esq{display:none!important}body.unico.ver-site #dir{display:flex!important;flex:1 1 auto!important}
#vazio-modo{position:absolute;inset:0;z-index:8;display:grid;place-items:center;background:#0b0a1cee}
#vazio-modo[hidden]{display:none}
#vazio-modo .cx{width:min(560px,92%);padding:22px 24px;border-radius:16px;background:#17143a;border:1px solid #4b3fa0;box-shadow:0 20px 50px #0009;color:#e6e3ff;font:14px/1.45 'Segoe UI'}
#vazio-modo h3{margin:0 0 4px;font-size:18px;display:flex;align-items:center;gap:8px}#vazio-modo h3 svg{width:22px;height:22px;color:#b99bff}
#vazio-modo p{margin:4px 0 12px;color:#aaa3df}
#vazio-modo .tams{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:8px 0 12px}
#vazio-modo .tams button{display:flex;flex-direction:column;align-items:center;gap:4px;padding:10px 4px;border-radius:10px;border:1px solid #3a3570;background:#1b1842;color:#e6e3ff;font:12px 'Segoe UI'}
#vazio-modo .tams button.on{border-color:#a98bff;background:#2b2270}#vazio-modo .tams i{display:block;border:1.5px solid #b99bff;border-radius:2px}
#vazio-modo .ln{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:6px 0}
#vazio-modo .acoes{display:flex;gap:8px;justify-content:flex-end;margin-top:14px}
#vazio-modo .acoes button{height:36px;padding:0 14px;border-radius:9px}#vazio-modo .acoes .prim{background:linear-gradient(180deg,#8b5cff,#5b2bd0);border-color:#a98bff;color:#fff;font-weight:600}
/* ---- barra contextual (no título da tela de edição: não cobre o item) ---- */
#ctx{display:none;align-items:center;gap:3px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;min-width:0}
#esq .titulo.com-ctx > b{display:none}#esq .titulo.com-ctx #ctx{display:flex}
#ctx .ctx-n{font:600 12px 'Segoe UI';color:#ffd84d;white-space:nowrap;margin-right:4px}
#ctx button,#ctx select{height:28px;padding:0 8px;border-radius:7px;font:12px 'Segoe UI';display:inline-flex;align-items:center;gap:4px;white-space:nowrap;flex:none}
#ctx button svg{width:15px;height:15px}#ctx .sepc{width:1px;height:20px;background:#3a3570;flex:none;margin:0 2px}
#ctx .grp-al{display:none;gap:2px}#ctx.multi .grp-al{display:inline-flex}#ctx .grp-al button{padding:0 6px;min-width:26px}
#ctx #sel-vincular{max-width:190px}
/* ---- biblioteca de componentes ---- */
#bib{position:fixed;z-index:9400;width:min(460px,94vw);max-height:76vh;display:flex;flex-direction:column;border-radius:14px;background:#15123a;border:1px solid #c98a2e;box-shadow:0 18px 50px #000c;color:#eee;font:13px 'Segoe UI'}
#bib[hidden]{display:none}
#bib .cab{display:flex;align-items:center;gap:8px;padding:10px 12px 6px}#bib .cab b{color:#ffc061;font-size:14px}#bib .cab .esp{flex:1}
#bib input[type=search]{margin:0 12px 6px;padding:8px 10px;border-radius:9px;border:1px solid #3a3570;background:#0f0d26;color:#fff;font:13px 'Segoe UI'}
#bib .corpo{overflow:auto;padding:0 8px 10px}#bib h5{margin:8px 6px 4px;font:600 11px 'Segoe UI';color:#ffd84d;letter-spacing:.3px}
#bib .it{display:flex;align-items:center;gap:10px;padding:7px 8px;border-radius:9px;cursor:pointer}
#bib .it:hover{background:#ffffff10}#bib .it .ic{width:24px;height:24px;color:#ffc061;flex:none}#bib .it .ic svg{width:100%;height:100%}
#bib .it .tx{flex:1;min-width:0}#bib .it .tx b{display:block;font-size:13px}#bib .it .tx small{display:block;color:#a9a3d6;font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#bib .it .fav{background:none;border:0;padding:3px;color:#6e66a8;width:26px;height:26px}#bib .it .fav.on{color:#ffd84d}#bib .it .fav svg{width:18px;height:18px}
#bib .it .cp{font-size:10px;color:#ffb36b;border:1px solid #6b4a2a;border-radius:6px;padding:0 4px}
/* ---- central de projetos ---- */
#central{position:fixed;inset:0;z-index:99990;display:grid;place-items:center;background:radial-gradient(1200px 700px at 70% -10%,#3a1d8a55,transparent),radial-gradient(900px 600px at 0% 110%,#123a8a44,transparent),#0a0918f2;backdrop-filter:blur(3px)}
#central[hidden]{display:none}
#central .cx{width:min(780px,94vw);max-height:94vh;overflow:auto;padding:22px 24px 16px;border-radius:18px;background:#141236;border:1px solid #352f73;box-shadow:0 30px 80px #000c;color:#ecebff;font:14px/1.4 'Segoe UI',system-ui}
#central .topo{display:flex;align-items:center;gap:12px;padding-bottom:14px;border-bottom:1px solid #2c2860}
#central .topo img{width:34px;height:34px}#central .topo b{font-size:22px}#central .topo small{display:block;color:#a7a0dc;font-size:12.5px;margin-top:-2px}
#central .topo .esp{flex:1}#central .topo button{background:transparent;border:1px solid #3a3570;border-radius:9px;color:#cfc8ff;height:34px}
#central h2{margin:16px 0 10px;font-size:22px}
#central .cards{display:grid;grid-template-columns:1fr 1fr;gap:12px}
#central .card{display:flex;flex-direction:column;gap:6px;text-align:left;padding:16px;border-radius:14px;border:1px solid #3a3577;background:#1c1946;color:#fff;cursor:pointer;transition:.15s}
#central .card:hover{border-color:var(--c);box-shadow:0 0 0 1px var(--c),0 0 22px color-mix(in srgb,var(--c) 40%,transparent);transform:translateY(-1px)}
#central .card svg{width:24px;height:24px;color:var(--c)}#central .card b{font-size:15px}#central .card span{color:#b2abe3;font-size:13px}
#central .rec-cab{display:flex;align-items:center;gap:10px;margin:18px 0 8px}#central .rec-cab b{font-size:15px}#central .rec-cab .esp{flex:1}
#central .rec-cab a{color:#b9b2ef;font-size:13px;cursor:pointer;text-decoration:none}#central .rec-cab a:hover{color:#fff;text-decoration:underline}
#central .rec-cab input{background:#0f0d26;border:1px solid #3a3570;border-radius:8px;color:#fff;padding:5px 9px;width:170px}
#central .rec{display:flex;align-items:center;gap:12px;width:100%;padding:9px 12px;margin-bottom:8px;border-radius:12px;border:1px solid #2f2b66;background:#1a1744;color:#fff;cursor:pointer;text-align:left}
#central .rec:hover{border-color:#8b5cff;background:#221e57}
#central .rec .mini{width:92px;height:52px;border-radius:7px;background:#0d0b22 center/cover no-repeat;border:1px solid #39357a;flex:none;display:grid;place-items:center;color:#7d74c9}
#central .rec .mini svg{width:22px;height:22px}#central .rec .tx{flex:1;min-width:0}#central .rec .tx b{display:block;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#central .rec .tx small{color:#a9a2db;font-size:12px}#central .rec .qd{color:#a9a2db;font-size:12px;white-space:nowrap}
#central .rec .stt{font-size:11.5px;padding:2px 9px;border-radius:999px;border:1px solid;white-space:nowrap}
#central .rec .stt.ok{color:#5ee0a0;border-color:#2f7a58}#central .rec .stt.tmp{color:#ffcf5a;border-color:#7a6430}
#central .rec .seta2{color:#8f88c9;font-size:18px}
#central .dica{color:#8f88c9;font-size:12px;margin-top:6px}
#central .vazio{color:#8f88c9;padding:14px;text-align:center;border:1px dashed #39357a;border-radius:12px}
@media (max-width:620px){#central .cards{grid-template-columns:1fr}#central .rec .qd{display:none}}
`;
document.head.appendChild(st);
document.body.classList.add('cis-nova');

// ======================= BARRA DE PROJETO (uma só) =======================
const bp = document.createElement('div'); bp.id = 'barra-proj';
const mk = (cls, ic, txt, title) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'bp ' + (cls || ''); b.innerHTML = (ic ? IC[ic] : '') + (txt ? `<span>${txt}</span>` : ''); if (title) b.title = title; return b; };
bp.innerHTML = `<div class="marca2"><img src="/web/cis.png" alt=""><span>CIS</span></div>`;
const bInicio = mk('ico', 'inicio', 'Início', 'Central de projetos: novo, a partir de imagem ou site, recentes');
const bProj = mk('', 'pasta', 'Projeto', 'O projeto aberto: renomear, importar/exportar, abrir trabalho salvo…');
const abas = document.createElement('div'); abas.id = 'bp-abas';
const bNovaPg = mk('ico', 'mais', '', 'Nova página (escolha: do zero, por imagem ou por site)');
const modo = document.createElement('div'); modo.id = 'bp-modo';
modo.innerHTML = `<span class="rot" title="O modo é só desta página; dá para trocar a qualquer momento sem perder nada">Modo da página</span>
  <button data-m="imagem" title="Imagem → Site: duas telas (a imagem à esquerda, o site à direita)">${IC.imagem}<span>Imagem→Site</span></button>
  <button data-m="site" title="Por site: uma tela só, editando um site importado">${IC.site}<span>Por site</span></button>
  <button data-m="zero" title="Do zero: uma tela só, um retângulo em branco onde você monta o site">${IC.zero}<span>Do zero</span></button>`;
const ver = document.createElement('div'); ver.id = 'bp-ver';
ver.innerHTML = `<button data-v="editar" class="on" title="editar (as ferramentas)">${IC.editar}<span>Editar</span></button><button data-v="site" title="ver o site gerado">${IC.olho}<span>Site</span></button>`;
const bEntrada = mk('', 'imagem', 'Importar imagem', 'Importar a imagem desta página'); bEntrada.id = 'bp-entrada';
const bAnalisar = mk('prim', 'analisar', 'Analisar', 'Lê a imagem do zero (primeira vez ou imagem nova)');
const bRegerar = mk('', 'regerar', 'Atualizar', 'Atualiza o site com os seus ajustes: refaz só o que mudou (e os vizinhos atingidos). Nada mudou = na hora.');
const bDesf = mk('ico', 'desfazer', '', 'Desfazer (Ctrl+Z)');
const bSalvar = mk('', 'salvar', 'Salvar', 'Salvar projeto (atualiza o mesmo arquivo; o automático continua)');
const bExport = mk('', 'exportar', 'Exportar', 'Exportar o site (todas as páginas)');
const bFonte = mk('', 'codigo', 'Arquivos', 'Editar HTML, CSS e JS do site original em uma cópia separada');
bFonte.id = 'bp-fonte'; bFonte.hidden = true; bFonte.onclick = () => { if (window.atual) window.CIS_abrirFonte(window.atual.id); else aviso('Importe um site primeiro.', true); };
const resp = document.createElement('div'); resp.id = 'bp-resp';
resp.innerHTML = [['', 'desktop', 'computador'], ['1024x768', 'tablet', 'tablet'], ['390x844', 'celular', 'celular em pé'], ['844x390', 'deitado', 'celular deitado']]
  .map(([v, ic, t]) => `<button data-r="${v}" title="${t}">${IC[ic]}</button>`).join('');
const zoomBox = document.createElement('div'); zoomBox.id = 'bp-zoom';
const bAjuda = mk('ico', 'ajuda', '', 'Ajuda');
const sp = () => { const d = document.createElement('span'); d.className = 'div'; return d; };
const esp = document.createElement('span'); esp.className = 'esp';
bp.append(bInicio, bProj, sp(), abas, bNovaPg, sp(), modo, ver, esp, bEntrada, bAnalisar, bRegerar, bDesf, sp(), bSalvar);
const chipSalvo = $('#chip-salvo'); if (chipSalvo) bp.appendChild(chipSalvo);
const bStudy=mk('', 'site', 'Aprender design', 'Aprender efeitos CSS ou extrair HTML'); bStudy.id='bp-study'; bStudy.onclick=()=>document.getElementById('btn-site-study')?.click();
const bCAIN=mk('',null,'✧ CAIN','Criar e explorar propostas CAIN sem aplicar ao projeto'); bCAIN.id='bp-cain-r23'; bCAIN.onclick=()=>document.getElementById('btn-cain-r23')?.click();
bp.append(bExport,bFonte,bStudy,bCAIN,sp(),resp);
[bInicio, bEntrada].forEach(b => b.classList.add('so-ic')); [bRegerar, bSalvar, bExport].forEach(b => b.classList.add('so-ic3'));
// o zoom da imagem vira uma peça do grupo Seleção e navegação
{ zoomBox.className = 'bt-zoom'; zoomBox.title = 'zoom da imagem (Ctrl + rodinha; Ctrl+0 cabe na tela)'; const z = s => $(`[data-zoom="${s}"]`); const l = document.createElement('div'); l.className = 'zl';
  if (z('cab')) zoomBox.appendChild(z('cab')); if (z('menos')) l.appendChild(z('menos')); if (z('mais')) l.appendChild(z('mais')); zoomBox.appendChild(l); }
const AP = ['aperta1', 'aperta2', 'aperta3', 'aperta4', 'aperta5', 'aperta6'];
function caber(){ for (let n = 0; n <= AP.length; n++) { bp.classList.remove(...AP); for (let k = 0; k < n; k++) bp.classList.add(AP[k]); if (bp.scrollWidth <= bp.clientWidth + 1) return; } }
addEventListener('resize', caber);
document.body.insertBefore(bp, document.body.firstChild);
const topoBand = document.createElement('div'); topoBand.id = 'arco-topo'; bp.after(topoBand);
const main = $('main'); const colE = document.createElement('div'); colE.id = 'arco-esq'; const colD = document.createElement('div'); colD.id = 'arco-dir';
main.insertBefore(colE, main.firstChild); main.appendChild(colD);

// botões novos chamam os antigos (os antigos continuam fazendo o trabalho; ficam escondidos)
const espelho = (novo, antigo) => { const a = $(antigo); if (!a) { novo.hidden = true; return; } novo.onclick = () => a.click();
  const sync = () => { novo.disabled = a.disabled; novo.classList.toggle('pulsa', a.classList.contains('prim')); };
  new MutationObserver(sync).observe(a, {attributes: true, attributeFilter: ['disabled', 'class']}); sync(); };
espelho(bAnalisar, '#btn-analisar'); espelho(bRegerar, '#btn-regerar'); espelho(bSalvar, '#btn-salvar-proj'); espelho(bExport, '#btn-zip');
bDesf.onclick = () => window.usarFerramenta && window.usarFerramenta('desfazer');
bAjuda.onclick = () => window.usarFerramenta && window.usarFerramenta('ajuda');
bRegerar.addEventListener('click', () => { if (document.body.classList.contains('unico')) setTimeout(() => setVer('site'), 400); });
// responsivo: os botões antigos (#resp) fazem a troca
const marcarResp = () => { const on = $('#resp button.on'); $$('#bp-resp button').forEach(b => b.classList.toggle('on', !!on && b.dataset.r === on.dataset.resp)); };
$$('#bp-resp button').forEach(b => b.onclick = () => { const a = $(`#resp button[data-resp="${b.dataset.r}"]`); if (a) a.click(); setTimeout(marcarResp, 30); });
marcarResp();

// ---------- menu do projeto
const menu = document.createElement('div'); menu.className = 'bp-menu'; menu.hidden = true; document.body.appendChild(menu);
let menuDe = null;
const fecharMenu = () => { menu.hidden = true; menuDe = null; };
addEventListener('pointerdown', e => { if (!menu.hidden && !menu.contains(e.target) && !(menuDe && menuDe.contains(e.target))) fecharMenu(); }, true);
addEventListener('keydown', e => { if (e.key === 'Escape') { fecharMenu(); fecharBib(); } });
function abrirMenu(de, itens){ if (menuDe === de && !menu.hidden) return fecharMenu(); menu.innerHTML = ''; itens.forEach(it => {
    if (it === '-') { menu.appendChild(document.createElement('hr')); return; }
    if (it.t) { const d = document.createElement('div'); d.className = 'mt'; d.textContent = it.t; menu.appendChild(d); return; }
    if (it.el) { const d = document.createElement('div'); d.className = 'linha'; it.el.forEach(x => x && d.appendChild(x)); menu.appendChild(d); return; }
    const b = document.createElement('button'); b.className = 'mi'; b.type = 'button'; b.innerHTML = (IC[it.ic] || '') + `<span>${it.n}</span>` + (it.k ? `<small>${it.k}</small>` : ''); if (it.d) b.disabled = true;
    b.onclick = () => { fecharMenu(); it.f(); }; menu.appendChild(b); });
  menu.hidden = false; menuDe = de; const r = de.getBoundingClientRect(); menu.style.left = Math.max(6, Math.min(innerWidth - menu.offsetWidth - 6, r.left)) + 'px'; menu.style.top = (r.bottom + 5) + 'px'; }
const clicar = s => { const b = $(s); if (b) { if (b.disabled) return aviso('Ainda não dá: gere o site desta página primeiro.', true); b.click(); } };
const abrirSalvo = $('#trabalhos'), expTipo = $('#exp-tipo');
bProj.onclick = () => abrirMenu(bProj, [
  {t: 'Projeto: ' + ((PJ() && PJ().PJ.atual) || '—')},
  {n: 'Central de projetos', ic: 'inicio', f: () => abrirCentral()},
  {n: 'Renomear o projeto…', ic: 'editar', f: renomearProjeto},
  '-',
  {n: 'Importar projeto (arquivo .json)', ic: 'pasta', f: () => clicar('#btn-imp-marcas')},
  {n: 'Exportar projeto (salvar como…)', ic: 'exportar', f: () => clicar('#btn-exp-marcas')},
  {el: [txt('Abrir trabalho salvo:'), abrirSalvo]},
  '-',
  {t: 'Site'},
  {el: [txt('Exportar como:'), expTipo]},
  {n: 'Abrir o site numa aba nova', ic: 'site', f: () => clicar('#btn-aba')},
  {n: 'Abrir a pasta do site', ic: 'pasta', f: () => clicar('#btn-pasta')},
  {n: 'Ajustar (o site inteiro aparece)', ic: 'desktop', f: () => clicar('#btn-ajustar')},
  {n: 'Preencher (o site ocupa a tela)', ic: 'desktop', f: () => clicar('#btn-preencher')},
  '-',
  {n: 'Configurações da geração', ic: 'opcoes', f: () => clicar('#fx-opcoes')},
  {n: 'Ajuda', ic: 'ajuda', f: () => bAjuda.click()},
]);
function txt(t){ const s = document.createElement('span'); s.textContent = t; s.style.color = '#aaa3df'; return s; }
function renomearProjeto(){ const C = PJ(); if (!C) return; const ant = C.PJ.atual, n = (prompt('Nome do projeto:', ant) || '').trim(); if (!n || n === ant) return;
  if (C.PJ.projetos[n]) return aviso('Já existe um projeto com esse nome.', true);
  C.PJ.projetos[n] = C.PJ.projetos[ant]; delete C.PJ.projetos[ant]; C.PJ.atual = n; C.salvar(); C.desenhar(); aviso(`Projeto renomeado para "${n}".`); }

// ======================= ABAS DAS PÁGINAS + MODO DA PÁGINA =======================
const pagAtual = () => { const C = PJ(); if (!C) return null; const P = C.proj(); return P.paginas[P.aberta] || null; };
const modoDe = p => (p && p.modo) || 'imagem';
window.CIS_modo = () => modoDe(pagAtual());
const ICM = {imagem: 'imagem', site: 'site', zero: 'zero'};
function desenharAbas(){ const C = PJ(); if (!C) return; const P = C.proj();
  abas.innerHTML = P.paginas.map((p, i) => `<button class="aba ${i === P.aberta ? 'on' : ''} ${p.id ? '' : 'vazia'}" data-i="${i}" title="${esc(p.nome)} · ${({imagem: 'Imagem → Site', site: 'por site', zero: 'do zero'})[modoDe(p)]}${p.id ? '' : ' (vazia)'}\nduplo clique: renomear · clique direito: mais">${IC[ICM[modoDe(p)]]}<span>${esc(p.nome.replace(/^Página\s*/i, 'Pág. '))}</span></button>`).join('');
  $$('#bp-abas .aba').forEach(b => { const i = +b.dataset.i;
    b.onclick = () => C.ir(i);
    b.ondblclick = () => { if (i === C.proj().aberta) clicar('#pg-renomear'); };
    b.oncontextmenu = e => { e.preventDefault(); if (i !== C.proj().aberta) { C.ir(i); return; }
      abrirMenu(b, [{n: 'Renomear', ic: 'editar', f: () => clicar('#pg-renomear')}, {n: 'Mover para a esquerda', ic: 'desfazer', f: () => clicar('#pg-subir')},
        {n: 'Mover para a direita', ic: 'regerar', f: () => clicar('#pg-descer')}, '-', {n: 'Tirar do projeto (o trabalho continua salvo)', ic: 'lixeira', f: () => clicar('#pg-tirar')}]); }; });
  const a = abas.querySelector('.aba.on'); if (a) a.scrollIntoView({block: 'nearest', inline: 'nearest'});
  aplicarModo(); caber(); }
bNovaPg.onclick = () => abrirMenu(bNovaPg, [{t: 'Nova página'},
  {n: 'Do zero (em branco)', ic: 'zero', f: () => PJ().nova('zero')},
  {n: 'A partir de imagem', ic: 'imagem', f: async () => { await PJ().nova('imagem'); $('#arquivo').click(); }},
  {n: 'A partir de site (link ou pasta)', ic: 'site', f: async () => { await PJ().nova('site'); (window.CIS_escolherSite || (() => $('#arq-site').click()))(); }}]);
$$('#bp-modo button').forEach(b => b.onclick = () => window.CIS_setModo(b.dataset.m));
window.CIS_setModo = m => { const p = pagAtual(); if (!p || !ICM[m]) return; if (modoDe(p) === m) return aplicarModo(); p.modo = m; PJ().salvar(); desenharAbas();
  aviso(m === 'imagem' ? 'Modo Imagem → Site: duas telas (nada da página mudou).' : m === 'site' ? 'Modo Por site: uma tela só (nada da página mudou).' : 'Modo Do zero: uma tela só (nada da página mudou).'); };
function setVer(v){ document.body.classList.toggle('ver-site', v === 'site'); $$('#bp-ver button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  setTimeout(() => { dispatchEvent(new Event('resize')); window.desenhar && window.desenhar(); }, 30); }
$$('#bp-ver button').forEach(b => b.onclick = () => setVer(b.dataset.v));
function aplicarModo(){ const p = pagAtual(), m = modoDe(p), un = m !== 'imagem';
  const antes = document.body.classList.contains('unico');
  ['imagem', 'site', 'zero'].forEach(k => document.body.classList.toggle('modo-' + k, m === k)); document.body.classList.toggle('unico', un);
  if (!un) document.body.classList.remove('ver-site');
  $$('#bp-modo button').forEach(b => b.classList.toggle('on', b.dataset.m === m));
  // o botão de "entrada" segue o modo: imagem / pasta do site / retângulo em branco
  bEntrada.innerHTML = IC[m === 'site' ? 'pasta' : m === 'zero' ? 'zero' : 'imagem'] + `<span>${m === 'site' ? 'Importar site' : m === 'zero' ? 'Em branco' : 'Importar imagem'}</span>`;
  bAnalisar.hidden = m === 'zero'; bFonte.hidden = m !== 'site'; bFonte.disabled = !p || !p.id;
  bAnalisar.title = 'Detectar elementos da imagem e gerar o site';
  bRegerar.title = 'Aplicar ajustes e gerar HTML, CSS e JavaScript';
  bEntrada.title = m === 'site' ? 'Importar a pasta do site desta página' : m === 'zero' ? 'Trocar o retângulo em branco desta página (tamanho e cor)' : 'Escolher a imagem desta página';
  bEntrada.onclick = () => m === 'site' ? (window.CIS_escolherSite || (() => $('#arq-site').click()))() : m === 'zero' ? mostrarVazio(true) : $('#arquivo').click();
  const tit = $('#esq .titulo > b'); if (tit) tit.innerHTML = m === 'imagem' ? 'Imagem original / edição <small>(com detecção)</small>' : m === 'site' ? 'Site importado / edição' : 'Página do zero / edição';
  mostrarVazio(false);
  if (antes !== un) setTimeout(() => { dispatchEvent(new Event('resize')); window.desenhar && window.desenhar(); }, 40); }

// ---------- página vazia nos modos de uma tela
const vazio = document.createElement('div'); vazio.id = 'vazio-modo'; vazio.hidden = true; $('#area-esq').appendChild(vazio);
const TAMS = [['1440×900', 1440, 900, 'computador'], ['1920×1080', 1920, 1080, 'tela cheia'], ['1440×2600', 1440, 2600, 'página longa'], ['390×844', 390, 844, 'celular']];
let tamSel = LS.get('cis_zero_tam', 0), corSel = LS.get('cis_zero_cor', '#0b0d1f');
function mostrarVazio(forcar){ const p = pagAtual(), m = modoDe(p); const sem = !p || !p.id;
  if (!forcar && (!sem || m === 'imagem')) { vazio.hidden = true; return; }
  if (m === 'site') { vazio.innerHTML = `<div class="cx"><h3>${IC.site} Página por site</h3><p>Importe uma pasta HTML ou URL autorizada. O CIS preserva uma cópia dos arquivos importados, captura o visual e reconstrói uma página editável. Serviços de servidor não são clonados.</p>
      <div class="acoes"><button data-x="img">Usar uma imagem em vez disso</button><button class="prim" data-x="pasta">${'Escolher pasta ou URL'}</button></div></div>`;
    vazio.querySelector('[data-x=pasta]').onclick = () => window.CIS_escolherSite(); vazio.querySelector('[data-x=img]').onclick = () => { window.CIS_setModo('imagem'); $('#arquivo').click(); }; }
  else { vazio.innerHTML = `<div class="cx"><h3>${IC.zero} Página do zero</h3><p>Um retângulo em branco é a página. Você monta o site dentro dele com as ferramentas (componentes, botões, efeitos, esferas…).</p>
      <div class="tams">${TAMS.map(([n, w, h, d], i) => `<button data-i="${i}" class="${i === tamSel ? 'on' : ''}"><i style="width:${Math.round(34 * Math.min(1, w / h))}px;height:${Math.round(34 * Math.min(1, h / w))}px"></i>${n}<small style="color:#a9a3d6">${d}</small></button>`).join('')}</div>
      <div class="ln"><label>Cor do fundo <input type="color" value="${corSel}" data-x="cor"></label>
        <label><input type="checkbox" data-x="degrade" ${LS.get('cis_zero_deg', true) ? 'checked' : ''}> leve degradê</label></div>
      <div class="acoes">${p && p.id ? '<button data-x="fechar">Cancelar</button>' : ''}<button class="prim" data-x="criar">Criar a página em branco</button></div></div>`;
    vazio.querySelectorAll('.tams button').forEach(b => b.onclick = () => { tamSel = +b.dataset.i; LS.set('cis_zero_tam', tamSel); vazio.querySelectorAll('.tams button').forEach(x => x.classList.toggle('on', x === b)); });
    vazio.querySelector('[data-x=cor]').oninput = e => { corSel = e.target.value; LS.set('cis_zero_cor', corSel); };
    vazio.querySelector('[data-x=degrade]').onchange = e => LS.set('cis_zero_deg', e.target.checked);
    const fc = vazio.querySelector('[data-x=fechar]'); if (fc) fc.onclick = () => { vazio.hidden = true; };
    vazio.querySelector('[data-x=criar]').onclick = criarEmBranco; }
  vazio.hidden = false; }
window.CIS_criarEmBranco = () => criarEmBranco();
function criarEmBranco(){ const [, w, h] = TAMS[tamSel] || TAMS[0]; const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  g.fillStyle = corSel; g.fillRect(0, 0, w, h);
  if (LS.get('cis_zero_deg', true)) { const gr = g.createLinearGradient(0, 0, w * .3, h); gr.addColorStop(0, 'rgba(255,255,255,0.05)'); gr.addColorStop(1, 'rgba(0,0,0,0.18)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }
  c.toBlob(async bl => {
    if (!bl) return aviso('Não consegui criar o fundo da página.', true);
    const f = new File([bl], 'pagina_do_zero.png', {type: 'image/png'});
    vazio.hidden = true;
    const r = await window.lerArquivo(f);
    if (!r) { mostrarVazio(true); return; }
    const j = await window.CIS_analisarEntrada(true);
    if (!j) { mostrarVazio(true); return; }
    aviso('Página em branco criada. Adicione os componentes, atualize, salve e exporte.');
  }, 'image/png'); }

// ======================= ARCO DE FERRAMENTAS =======================
const guarda = document.createElement('div'); guarda.hidden = true; document.body.appendChild(guarda);   // componentes (vão para a biblioteca)
const registro = {};    // data-f → botão (os comp_* ficam aqui)
function botao(k){
  if (k.startsWith('@')) return extras[k.slice(1)] || null;
  if (k.startsWith('#') || k.startsWith('[')) return $(k);
  return registro[k] || document.querySelector(`button[data-f="${k}"]`); }
function vestir(b, k){ if (!b || b._vestido) return; b._vestido = true;
  const chave = ICONE_DE[k] || (k.startsWith('comp_') ? null : k.replace(/^[#@]/, '').replace(/-/g, '_'));
  let ic = b.querySelector('.ic'); if (!ic) { ic = document.createElement('span'); ic.className = 'ic'; b.prepend(ic); }
  const svg = IC[chave] || IC[chave && chave.replace(/^fx_/, '')]; if (svg) ic.innerHTML = svg;
  let nm = b.querySelector('.nm'); if (!nm) { nm = document.createElement('span'); nm.className = 'nm'; b.appendChild(nm); }
  const curto = NOME_CURTO[k.replace(/^#/, '').replace(/-/g, '_')] || NOME_CURTO[k]; if (curto) nm.textContent = curto;
  b.classList.remove('fx-b'); }
const extras = {};
extras.biblioteca = (() => { const b = document.createElement('button'); b.type = 'button'; b.title = 'Biblioteca de componentes: pesquise, marque favoritos, veja os mais usados'; b.innerHTML = `<span class="ic">${IC.biblioteca}</span><span class="nm">Biblioteca</span>`; b.onclick = () => abrirBib(b); return b; })();
extras.favoritos = null;
extras.zoom = zoomBox;  // os favoritos entram como botões diretos (abaixo)
function blocos(){ return CATS.map(c => {
  const d = document.createElement('div'); d.className = 'ab'; d.dataset.cat = c.id; d.style.setProperty('--cat', c.cor);
  d.innerHTML = `<div class="ab-t">${c.nome}</div><div class="ab-b"></div>`; const bx = d.querySelector('.ab-b');
  c.itens.forEach(k => { if (k === '@favoritos') { favBotoes().forEach(b => bx.appendChild(b)); return; }
    const b = botao(k); if (!b) return; vestir(b, k); b.hidden = false; b.style.display = ''; bx.appendChild(b); });
  return bx.children.length ? d : null; }).filter(Boolean); }
let _lay = 0;
function montarArco(){ const L = blocos(); topoBand.innerHTML = ''; colE.innerHTML = ''; colD.innerHTML = '';
  let alvo = 'topo';
  L.forEach(d => {
    if (alvo === 'topo') { d.classList.remove('vert'); topoBand.appendChild(d); if (topoBand.scrollWidth > topoBand.clientWidth + 1) { alvo = 'esq'; } else return; }
    d.classList.add('vert');
    if (alvo === 'esq') { colE.appendChild(d); if (colE.scrollHeight > colE.clientHeight + 1 && colE.children.length > 1) { alvo = 'dir'; } else return; }
    colD.appendChild(d); });
  // o que sobrou em cima: blocos menores que ainda cabem sobem; o resto do espaço se espalha entre os grupos
  [...colE.children, ...colD.children].forEach(d => { const de = d.parentNode; d.classList.remove('vert'); topoBand.appendChild(d); if (topoBand.scrollWidth > topoBand.clientWidth + 1) { d.classList.add('vert'); de.appendChild(d); } });
  topoBand.classList.toggle('cheio', colE.children.length > 0);
  // se a esquerda ficou maior que a direita, tudo bem: é o arco (cima → esquerda → direita, bem no canto)
  if (window.desenhar) requestAnimationFrame(() => window.desenhar()); }
function reArco(){ clearTimeout(_lay); _lay = setTimeout(() => { montarArco(); }, 60); }
addEventListener('resize', reArco);

// ---------- componentes: biblioteca pesquisável (os de interação vão para o grupo Interações)
window.CIS_GRUPOS = CATS;
window.CIS_addSub = (g, b) => { const f = b.dataset.f; registro[f] = b;
  b.addEventListener('click', () => { const u = LS.get('cis_uso', {}); u[f] = (u[f] || 0) + 1; LS.set('cis_uso', u); fecharBib(); });
  if (!INTERACOES.has(f) && f !== 'comp_janelas') guarda.appendChild(b);
  reArco(); };
const favs = () => LS.get('cis_favs', ['comp_formulario', 'comp_carrossel']);
function favBotoes(){ return favs().slice(0, 4).map(f => registro[f]).filter(Boolean).map(b => { const c = b._clone || (b._clone = (() => {
    const x = document.createElement('button'); x.type = 'button'; x.dataset.fav = b.dataset.f; x.title = '★ favorito: ' + b.title; x.innerHTML = b.innerHTML; x.onclick = () => b.click();
    new MutationObserver(() => x.classList.toggle('on', b.classList.contains('on'))).observe(b, {attributes: true, attributeFilter: ['class']}); return x; })()); return c; }); }
const bib = document.createElement('div'); bib.id = 'bib'; bib.hidden = true; document.body.appendChild(bib);
bib.innerHTML = `<div class="cab">${IC.biblioteca.replace('<svg', '<svg style="width:20px;height:20px;color:#ffc061"')}<b>Biblioteca de componentes</b><span class="esp"></span><button type="button" data-x>✕</button></div>
  <input type="search" placeholder="Pesquisar: formulário, carrossel, senha, vídeo…"><div class="corpo"></div>`;
bib.querySelector('[data-x]').onclick = () => fecharBib();
const busca = bib.querySelector('input'); busca.oninput = () => desenharBib();
function fecharBib(){ bib.hidden = true; }
addEventListener('pointerdown', e => { if (!bib.hidden && !bib.contains(e.target) && !(e.target.closest && e.target.closest('button') === extras.biblioteca)) fecharBib(); }, true);
function abrirBib(de){ if (!bib.hidden) return fecharBib(); bib.hidden = false; busca.value = ''; desenharBib(); const r = de.getBoundingClientRect();
  bib.style.left = Math.max(6, Math.min(innerWidth - bib.offsetWidth - 6, r.left)) + 'px'; bib.style.top = Math.min(innerHeight - 200, r.bottom + 6) + 'px'; setTimeout(() => busca.focus(), 30); }
function desenharBib(){ const cat = window.CAT_COMP; const corpo = bib.querySelector('.corpo'); if (!cat) { corpo.innerHTML = '<p style="padding:10px;color:#a9a3d6">Carregando…</p>'; return; }
  const q = busca.value.trim().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''), F = favs(), U = LS.get('cis_uso', {});
  const todos = Object.entries(cat.tipos).map(([k, t]) => ({f: 'comp_' + k, t})).filter(x => registro[x.f] && !INTERACOES.has(x.f) && x.f !== 'comp_janelas');   // os de interação e as janelas ficam nos grupos deles (sem duplicar)
  const casa = x => !q || (x.t.nome + ' ' + x.t.desc).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').includes(q);
  const item = x => `<div class="it" data-f="${x.f}" title="${esc(x.t.desc)}"><span class="ic">${(registro[x.f].querySelector('.ic') || {}).innerHTML || ''}</span><span class="tx"><b>${esc(x.t.nome)} ${(x.t.compat || []).length ? '<span class="cp" title="' + esc(x.t.compat.join('; ')) + '">⚠ compat.</span>' : ''}</b><small>${esc(x.t.desc)}</small></span><button type="button" class="fav ${F.includes(x.f) ? 'on' : ''}" title="favorito (aparece direto na barra)">${IC.estrelinha}</button></div>`;
  const L = todos.filter(casa); let h = '';
  if (!q) { const fv = L.filter(x => F.includes(x.f)); if (fv.length) h += '<h5>★ FAVORITOS</h5>' + fv.map(item).join('');
    const mu = L.filter(x => U[x.f]).sort((a, b) => U[b.f] - U[a.f]).slice(0, 4); if (mu.length) h += '<h5>MAIS USADOS</h5>' + mu.map(item).join(''); }
  h += `<h5>${q ? 'ACHADOS' : 'TODOS'} (${L.length})</h5>` + (L.length ? L.map(item).join('') : '<p style="padding:8px;color:#a9a3d6">Nada com esse nome.</p>');
  corpo.innerHTML = h;
  corpo.querySelectorAll('.it').forEach(d => { d.onclick = e => { if (e.target.closest('.fav')) return; const b = registro[d.dataset.f]; fecharBib(); if (b) b.click(); };
    d.querySelector('.fav').onclick = e => { e.stopPropagation(); const f = d.dataset.f, L2 = favs(); const i = L2.indexOf(f); if (i >= 0) L2.splice(i, 1); else L2.unshift(f); LS.set('cis_favs', L2.slice(0, 8)); desenharBib(); reArco(); }; }); }

// ======================= BARRA CONTEXTUAL (item selecionado) =======================
const titEsq = $('#esq .titulo'); const ctx = document.createElement('div'); ctx.id = 'ctx';
if (titEsq) titEsq.insertBefore(ctx, titEsq.children[1] || null);
const cb = (ic, t, f, title) => { const b = document.createElement('button'); b.type = 'button'; b.innerHTML = IC[ic] + (t ? `<span>${t}</span>` : ''); b.title = title || t; b.onclick = f; return b; };
const prop = a => { const b = document.querySelector(`#props [data-a="${a}"]`); if (b) { b.click(); return true; } return false; };
const ctxNome = document.createElement('span'); ctxNome.className = 'ctx-n';
const vinc = $('#sel-vincular');
const grpAl = document.createElement('span'); grpAl.className = 'grp-al';
$$('[data-alinhar],[data-distribuir],[data-igualar]').forEach(b => grpAl.appendChild(b));
ctx.append(ctxNome,
  cb('texto', 'Texto', () => window.usarFerramenta && window.usarFerramenta('texto'), 'editar o texto do item'),
  cb('efeito', 'Efeito', () => $('#fx-efeitos').click(), 'efeito do item: pulsar, girar, ritmo, quando acontece, ação ao clicar'),
  cb('movimento', 'Movimento', () => window.usarFerramenta && window.usarFerramenta('movimento'), 'como o item se move'));
const sepc = () => { const s = document.createElement('span'); s.className = 'sepc'; return s; };
if (vinc) { ctx.append(sepc()); const l = document.createElement('span'); l.innerHTML = IC.links; l.title = 'leva para a página…'; l.style.cssText = 'width:16px;height:16px;color:#b99bff;flex:none;display:inline-block'; ctx.append(l, vinc); }
ctx.append(sepc(),
  cb('duplicar', '', () => { if (!prop('dup')) document.dispatchEvent(new KeyboardEvent('keydown', {key: 'd', ctrlKey: true, bubbles: true})); }, 'duplicar (Ctrl+D)'),
  cb('frente', '', () => { const b = $('[data-organizar="frente"]'); b && b.click(); }, 'trazer para a frente'),
  cb('tras', '', () => { const b = $('[data-organizar="tras"]'); b && b.click(); }, 'mandar para trás'),
  cb('lixeira', '', () => window.usarFerramenta && window.usarFerramenta('lixeira'), 'apagar (Delete)'),
  sepc(), grpAl);
let _ultSel = '';
function ctxAtualizar(){ const s = window.selecionado, n = window.multiSel ? window.multiSel().length : 0;
  const chave = (s ? s.id + s.tipo : '') + '|' + n; if (chave === _ultSel) return; _ultSel = chave;
  const on = !!s && s.tipo !== 'tirar_fundo'; if (titEsq) titEsq.classList.toggle('com-ctx', on);
  ctx.classList.toggle('multi', n >= 2);
  if (on) ctxNome.textContent = (n >= 2 ? n + ' itens' : ((window.NOMES && window.NOMES[s.tipo]) || s.tipo) + ' ' + s.id); }
setInterval(ctxAtualizar, 250);

// ======================= GAVETA DE BAIXO: recolhida enquanto a página está vazia =======================
const gav = $('#gaveta');
const recolher = f => { if (!gav) return; gav.classList.toggle('fechada', f); const b = $('#btn-gaveta'); if (b) b.textContent = f ? '▴' : '▾'; setTimeout(() => window.desenhar && window.desenhar(), 50); };
if (gav && !window.atual && LS.get('cis_gav_auto', true)) recolher(true);

// ======================= CENTRAL DE PROJETOS =======================
const central = document.createElement('div'); central.id = 'central'; central.hidden = true; document.body.appendChild(central);
const HOJE = () => new Date().toDateString();
const quando = t => { if (!t) return '—'; const d = new Date(t), z = n => String(n).padStart(2, '0'), hm = `${z(d.getHours())}:${z(d.getMinutes())}`;
  if (d.toDateString() === HOJE()) return 'Hoje, ' + hm; const o = new Date(Date.now() - 864e5); if (d.toDateString() === o.toDateString()) return 'Ontem, ' + hm;
  return `${z(d.getDate())}/${z(d.getMonth() + 1)}/${d.getFullYear()}, ${hm}`; };
let HIST = {};
async function abrirCentral(){ fecharMenu(); central.hidden = false; desenharCentral();
  try { const j = await (await fetch('/api/historico')).json(); HIST = {}; const ano = new Date().getFullYear();
    (j.itens || []).forEach(t => { const m = /^(\d\d)\/(\d\d) (\d\d):(\d\d)$/.exec(t.quando || ''); if (m) HIST[t.id] = new Date(ano, +m[2] - 1, +m[1], +m[3], +m[4]).getTime(); });
    desenharCentral(); } catch (e) {} }
function fecharCentral(){ central.hidden = true; LS.set('cis_central_visto', Date.now()); }
function listaProjetos(){ const C = PJ(); if (!C) return []; return Object.entries(C.PJ.projetos).map(([nome, P]) => {
    const ids = (P.paginas || []).map(p => p.id).filter(Boolean); const t = Math.max(P.editado || 0, ...ids.map(i => HIST[i] || 0), 0);
    return {nome, P, ids, t, salvo: !!P.salvo}; }).sort((a, b) => b.t - a.t); }
function desenharCentral(){ const C = PJ(); const q = (central.querySelector('#c-busca') || {}).value || ''; const L = listaProjetos();
  const F = q ? L.filter(x => x.nome.toLowerCase().includes(q.toLowerCase())) : L; const mostrar = F.slice(0, q ? 30 : 5);
  const card = (id, c, ic, t, s) => `<button class="card" data-c="${id}" style="--c:${c}">${IC[ic]}<b>${t}</b><span>${s}</span></button>`;
  central.innerHTML = `<div class="cx"><div class="topo"><img src="/web/cis.png" alt=""><div><b>CIS</b><small>Seu espaço de criação</small></div><span class="esp"></span>
      ${C && C.PJ.atual && window.atual ? `<button data-c="voltar" title="voltar para o que estava aberto">↩ Continuar “${esc(C.PJ.atual)}”</button>` : ''}<button data-c="fechar" title="fechar (Esc)">✕</button></div>
    <h2>O que vamos criar?</h2>
    <div class="cards">${card('zero', '#b48aff', 'novo', 'Novo projeto', 'Do zero')}${card('imagem', '#5ab8ff', 'imagem', 'A partir de imagem', 'Converter imagem em site')}
      ${card('site', '#46e0c0', 'site', 'A partir de site', 'Editar ou reconstruir site')}${card('study', '#46e0c0', 'site', 'Aprender com site', 'Design, efeitos CSS, preferências e pacote HTML')}${card('importar', '#ffc061', 'pasta', 'Importar projeto', 'Continuar trabalho salvo')}
      <button class="card" data-c="marca" style="--c:#8fef6a;grid-column:1/-1;flex-direction:row;align-items:center;gap:12px">${IC.btn_marca}<span style="display:flex;flex-direction:column;gap:2px"><b>Remover marca d'água</b><span>Limpe uma foto ou uma galeria inteira antes de virar site (e melhore a resolução)</span></span></button></div>
    <div class="rec-cab"><b>Projetos recentes</b><span class="esp"></span><input id="c-busca" type="search" placeholder="Buscar projeto…" value="${esc(q)}"><a data-c="temp" title="cópias automáticas (queda de luz, esqueceu de salvar)">Recuperação automática</a></div>
    ${mostrar.length ? mostrar.map(x => { const n = (x.P.paginas || []).length, ic = modoDe((x.P.paginas || [])[0]);
      return `<button class="rec" data-p="${esc(x.nome)}"><span class="mini" ${x.ids[0] ? `style="background-image:url('/api/miniatura?id=${encodeURIComponent(x.ids[0])}')"` : ''}>${x.ids[0] ? '' : IC[ICM[ic]]}</span>
        <span class="tx"><b>${esc(x.nome)}</b><small>${n} ${n === 1 ? 'página' : 'páginas'}${x.nome === (C && C.PJ.atual) ? ' · aberto agora' : ''}</small></span>
        <span class="qd">${quando(x.t)}</span><span class="stt ${x.salvo ? 'ok' : 'tmp'}" title="${x.salvo ? 'salvo com Salvar projeto' : 'rascunho de recuperação: guardado sozinho, mesmo sem clicar em Salvar'}">${x.salvo ? '✓ salvo' : '◷ temporário'}</span><span class="seta2">›</span></button>`; }).join('')
      : `<div class="vazio">${q ? 'Nenhum projeto com esse nome.' : 'Ainda não tem projeto. Escolha uma das opções acima.'}</div>`}
    ${!q && F.length > 5 ? `<div class="dica">Mostrando os 5 mais recentes de ${F.length}. Use a busca para achar os outros.</div>` : ''}
    <div class="dica">Cada página do projeto pode ter uma origem diferente: uma do zero, outra por imagem, outra por site. O modo de cada página muda a qualquer hora na barra de cima.</div></div>`;
  const bu = central.querySelector('#c-busca'); bu.oninput = () => { const pos = bu.selectionStart; desenharCentral(); const n = central.querySelector('#c-busca'); n.focus(); n.setSelectionRange(pos, pos); };
  central.querySelectorAll('[data-c]').forEach(b => b.onclick = () => acaoCentral(b.dataset.c));
  central.querySelectorAll('.rec').forEach(b => b.onclick = () => abrirProjeto(b.dataset.p)); }
function nomeNovo(){ const C = PJ(), d = new Date(), z = n => String(n).padStart(2, '0'); let n = `Projeto ${z(d.getDate())}-${z(d.getMonth() + 1)} ${z(d.getHours())}h${z(d.getMinutes())}`, k = 2;
  while (C.PJ.projetos[n]) n = n.replace(/ \(\d+\)$/, '') + ` (${k++})`; return n; }
async function criarProjeto(modoP){ const C = PJ(); if (window.atual && window.salvarAgora) await window.salvarAgora(); const n = nomeNovo();
  C.PJ.projetos[n] = {paginas: [{id: null, nome: 'Página 1 – Inicial', modo: modoP}], aberta: 0, criado: Date.now(), editado: Date.now()}; C.PJ.atual = n; C.salvar();
  fecharCentral(); await C.ir(0); desenharAbas(); }
async function acaoCentral(c){ if(c==='study'){ fecharCentral(); return document.getElementById('btn-site-study')?.click(); } const C = PJ(); if (!C) return;
  if (c === 'fechar') return fecharCentral();
  if (c === 'voltar') return fecharCentral();
  if (c === 'marca') { fecharCentral(); return window.CIS_abrirMarca && window.CIS_abrirMarca(); }
  if (c === 'temp') { fecharCentral(); return window.menuTemporarios ? window.menuTemporarios() : chipSalvo && chipSalvo.click(); }
  if (c === 'zero') { await criarProjeto('zero'); aviso('Projeto novo criado. Escolha o tamanho e a cor da página (clique no nome do projeto para renomear).'); return; }
  if (c === 'imagem') { await criarProjeto('imagem'); $('#arquivo').click(); return; }
  if (c === 'site') { await criarProjeto('site'); (window.CIS_escolherSite || (() => $('#arq-site').click()))(); return; }
  if (c === 'importar') { fecharCentral(); clicar('#btn-imp-marcas'); } }
async function abrirProjeto(nome){ const C = PJ(); if (!C || !C.PJ.projetos[nome]) return; fecharCentral();
  if (C.PJ.atual !== nome) { if (window.atual && window.salvarAgora) await window.salvarAgora(); C.PJ.atual = nome; C.salvar(); }
  const P = C.proj(); const p = P.paginas[P.aberta];
  if (p && p.id && (!window.atual || window.atual.id !== p.id)) { try { await window.abrirTrabalho(p.id); } catch (e) { aviso('Não abriu: ' + e.message, true); } }
  else if (p && !p.id) C.limpar();
  C.desenhar(); desenharAbas(); aviso(`Projeto "${nome}" aberto.`); }
addEventListener('keydown', e => { if (e.key === 'Escape' && !central.hidden) fecharCentral(); });
bInicio.onclick = abrirCentral;

// ======================= LIGAR TUDO =======================
// a lista de páginas muda → as abas acompanham (o tela.js redesenha o select; observamos ele)
const selPg = $('#sel-pagina'); if (selPg) new MutationObserver(() => desenharAbas()).observe(selPg, {childList: true, subtree: true, attributes: true});
const chipP = $('#chip-projeto'); if (chipP) new MutationObserver(() => { const n = PJ() && PJ().PJ.atual; bProj.innerHTML = IC.pasta + `<span>${esc(n || 'Projeto')}</span>`; }).observe(chipP, {childList: true, characterData: true, subtree: true});
// a página recebe trabalho (analisar / importar site): sai o aviso de vazio, a gaveta pode abrir
const _rec = window.receber; if (_rec) window.receber = function(j){ const r = _rec.apply(this, arguments); vazio.hidden = true;
  setTimeout(desenharAbas, 50); setTimeout(caber, 60); return r; };
setTimeout(() => { montarArco(); desenharAbas(); caber(); }, 0);
setTimeout(montarArco, 900);   // depois que os componentes carregam
// a central abre sozinha ao abrir o programa (como os programas oficiais); ?direto pula
if (!/[?&]direto/.test(location.search)) setTimeout(abrirCentral, 350);
})();


// ======================= (13/11, Douglas) FERRAMENTAS APAGADAS ATÉ TER IMAGEM + O BOTÃO QUE FALTA PISCA =======================
// Imagem→Site sem imagem: as ferramentas ficam levemente escurecidas e o "Importar imagem" pisca. Clicar numa ferramenta apagada
// faz o botão que falta piscar forte. Com a imagem já dá para marcar à mão (o Analisar depois só completa, sem mexer no que você marcou).
// Do zero: as ferramentas valem já (se a página não existe, clicar numa ferramenta cria a página em branco).
(function () {
  const st = document.createElement('style');
  st.textContent = `@keyframes cis-pulsa{0%,100%{box-shadow:0 0 0 0 #ffd84d00;filter:brightness(1)}50%{box-shadow:0 0 0 6px #ffd84d66,0 0 22px #ffd84dcc;filter:brightness(1.25)}}
    .cis-pulsa{animation:cis-pulsa 1.1s ease-in-out infinite!important;position:relative;z-index:2}
    .cis-pulsa-forte{animation:cis-pulsa .45s ease-in-out 6!important}
    #barra-proj .bp.cis-pulsa span,#barra-proj .bp.cis-pulsa-forte span{display:inline!important}
    body.cis-sem-imagem button[data-f]:not([data-f=ajuda]){opacity:.38;filter:grayscale(.85)}
    body.cis-sem-imagem button[data-f]:not([data-f=ajuda]):hover{opacity:.6}`;
  document.head.appendChild(st);
  const alvo = q => q === 'analisar' ? document.querySelector('#barra-proj .bp.prim') || document.getElementById('btn-analisar') : document.getElementById('bp-entrada');
  window.CIS_pulsar = q => { const b = alvo(q); if (!b) return; b.classList.remove('cis-pulsa-forte'); void b.offsetWidth; b.classList.add('cis-pulsa-forte');
    setTimeout(() => b.classList.remove('cis-pulsa-forte'), 2800); };
  function ver() {
    const b = document.body, m = b.classList.contains('modo-zero') ? 'zero' : b.classList.contains('modo-site') ? 'site' : 'imagem';
    const tem = !!(window.atual || (window.temImagem && window.temImagem()));
    const semImg = !tem && m !== 'zero';
    b.classList.toggle('cis-sem-imagem', semImg);
    const e = document.getElementById('bp-entrada'); if (e) e.classList.toggle('cis-pulsa', semImg);
  }
  setInterval(ver, 400); ver();
})();
