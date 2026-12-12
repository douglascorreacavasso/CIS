// (01/12/2026, padrão do doug para todos os programas) PRÉ-MANUAL EM BALÕES: na primeira vez que a tela abre, balões
// apontam cada controle na ordem de uso ("primeiro você faz assim, depois assim"). O botão "❔ Como usar" (canto de
// baixo, à direita) mostra de novo a qualquer hora. As ferramentas do editor têm o próprio "? Ajuda" (editor.js);
// este passeio é o caminho inteiro da tela. Manual em documento: MANUAL DO CIS.docx (pasta do programa).
(function () {
  'use strict';
  var CHAVE = 'cis_tour_inicio_v1';
  function porTexto(re) {
    var bs = document.querySelectorAll('button, a, [role="button"]');
    for (var i = 0; i < bs.length; i++) { if (re.test(bs[i].textContent || '') || re.test(bs[i].title || '')) return bs[i]; }
    return null;
  }
  // tela de entrada ("O que vamos criar?"): os cartões, em ordem
  var CENTRAL = [
    {q: 'button.card[data-c="imagem"]', t: 'Comece por aqui: a partir de imagem', d: 'Escolha o print ou a foto do site que você quer copiar. O CIS lê a imagem e monta o site.'},
    {q: 'button.card[data-c="site"]', t: 'A partir de site', d: 'Pelo link ou pela pasta de um site pronto: o CIS mede os botões, links e campos de verdade, e você edita.'},
    {q: 'button.card[data-c="zero"]', t: 'Novo projeto do zero', d: 'Uma página em branco para montar puxando as peças.'},
    {q: 'button.card[data-c="importar"]', t: 'Importar projeto', d: 'Continua um trabalho salvo antes (arquivo exportado pelo CIS).'},
    {q: 'button.card[data-c="marca"]', t: 'Remover marca d’água', d: 'Limpa uma foto ou uma galeria inteira antes de virar site. Pincele uma cópia da marca; o CIS acha as outras.'},
    {q: '#c-busca', t: 'Projetos recentes', d: 'Os últimos projetos ficam aqui. Clique para abrir; a busca acha os outros. "Recuperação automática" guarda cópias mesmo sem salvar.'}
  ];
  // tela principal (barra nova): o caminho inteiro, na ordem de uso. Acha cada controle pelo rótulo visível
  function rot(textos) {
    return function () {
      var bs = document.querySelectorAll('button, a, [role="button"], [data-aba]');
      for (var k = 0; k < textos.length; k++) for (var m = 0; m < bs.length; m++) {
        var b = bs[m], r = b.getBoundingClientRect(), tx = (b.textContent || '').replace(/\s+/g, ' ').trim();
        if (r.width > 0 && r.height > 0 && (tx === textos[k] || (textos[k].slice(-1) === '*' && tx.indexOf(textos[k].slice(0, -1)) === 0))) return b;
      }
      return null;
    };
  }
  var PASSOS = [
    {f: rot(['Imagem']), t: '1. Escolha a imagem', d: 'Clique aqui e escolha o print ou a foto do site que você quer copiar. Também dá para arrastar a imagem para o lado esquerdo.'},
    {f: rot(['Analisar']), t: '2. Analisar', d: 'Lê a imagem do zero: acha textos, botões, fotos, campos e o tipo do site. À esquerda aparecem as detecções; à direita, o site já funcionando.'},
    {f: rot(['Botão']), t: '3. Marque o que faltou', d: 'As ferramentas de cima marcam o que o CIS não achou: botão, campo, carrossel, formulário… Arraste na imagem da esquerda.'},
    {f: rot(['Efeitos']), t: 'Efeitos', d: 'Selecione um item e escolha o efeito (subir e brilhar, pulsar, girar…). Botões iguais recebem o mesmo efeito sozinhos.'},
    {f: rot(["Marca d'águ*", 'Marca d’águ*', 'Marca d*']), t: 'Marca d’água', d: 'Pincele uma cópia da marca: o CIS acha as outras (inclusive em mosaico) e tira todas. Siga os balões do passo a passo.'},
    {f: rot(['Atualizar']), t: '4. Atualizar o site', d: 'Gera o site de novo aplicando os seus ajustes, sem ler a imagem de novo.'},
    {f: rot(['Anotação']), t: '5. Ensinar o que está errado', d: 'Marque no site onde está errado e escreva o que deveria ser: cada anotação vira regra para os próximos sites.'},
    {f: rot(['Salvar']), t: '6. Salvar', d: 'Salva o projeto (ele também guarda sozinho a cada mudança).'},
    {f: rot(['Exportar']), t: '7. Exportar', d: 'Baixa o site pronto: todas as páginas, só os arquivos usados e um LEIA-ME.'},
    {f: rot(['Ajuda']), t: 'Ajuda de cada ferramenta', d: 'Ligue e clique em qualquer ferramenta para ver um balão de como ela funciona. Tem também o passeio por todas.'},
    {f: rot(['? Manual']), t: 'Manual', d: 'O manual completo da tela. O mesmo texto, com fotos, está no documento MANUAL DO CIS.docx, na pasta do programa.'}
  ];
  var css = document.createElement('style');
  css.textContent =
    '#tour-cis{position:fixed;z-index:100000;max-width:320px;padding:12px 14px 10px;border-radius:12px;background:#1c1840;color:#fff;' +
    'font:13px/1.45 "Segoe UI",system-ui,sans-serif;box-shadow:0 10px 30px #000b;border:1px solid #8f7bff}' +
    '#tour-cis h4{margin:0 0 4px;font-size:14px;color:#ffd84d}#tour-cis .n{color:#bfb6ff;font-size:11px;margin-top:6px}' +
    '#tour-cis .nav{display:flex;gap:6px;justify-content:flex-end;margin-top:8px;flex-wrap:wrap}' +
    '#tour-cis button{background:#ffffff14;color:#fff;border:1px solid #ffffff33;border-radius:999px;padding:4px 11px;cursor:pointer;font-size:12px;min-height:30px}' +
    '#tour-cis button.prim{background:#6d3df5;border-color:#8b5cff}' +
    '#tour-cis::before{content:"";position:absolute;width:12px;height:12px;background:#1c1840;border-left:1px solid #8f7bff;border-top:1px solid #8f7bff;' +
    'left:var(--sx,24px);top:-7px;transform:rotate(45deg)}#tour-cis.cima::before{top:auto;bottom:-7px;transform:rotate(225deg)}' +
    '.tour-alvo{outline:3px solid #ffd84d!important;outline-offset:3px;border-radius:6px;position:relative;z-index:99999}' +
    '#tour-cis-abrir{position:fixed;right:14px;bottom:14px;z-index:99990;background:#6d3df5;color:#fff;border:1px solid #8b5cff;border-radius:999px;' +
    'padding:8px 14px;font:600 13px "Segoe UI",system-ui;cursor:pointer;box-shadow:0 6px 18px #0008}';
  document.head.appendChild(css);
  var bal = document.createElement('div'); bal.id = 'tour-cis'; bal.hidden = true; bal.setAttribute('role', 'dialog');
  document.body.appendChild(bal);
  var abrir = document.createElement('button'); abrir.id = 'tour-cis-abrir'; abrir.type = 'button'; abrir.textContent = '❔ Como usar';
  abrir.title = 'Mostra de novo os balões de como usar esta tela'; document.body.appendChild(abrir);
  var i = -1, alvo = null, lista = [], ctx = 'principal';
  function chave() { return CHAVE + '_' + ctx; }
  function jaViu(c) { try { return localStorage.getItem(CHAVE + '_' + c) === '1'; } catch (e) { return false; } }
  function visiveis() {
    var c = document.querySelector('button.card[data-c="imagem"]'), rc = c && c.getBoundingClientRect();
    var central = !!(rc && rc.width > 0 && rc.height > 0);
    ctx = central ? 'central' : 'principal';
    var fonte = central ? CENTRAL : PASSOS;      // a tela de entrada aberta tem o seu passeio
    return fonte.map(function (p) {
      var el = p.f ? p.f() : document.querySelector(p.q);
      if (!el) return null;
      var r = el.getBoundingClientRect();
      return (r.width > 0 && r.height > 0) ? {p: p, el: el} : null;
    }).filter(Boolean);
  }
  function fechar(naoMais) {
    bal.hidden = true; if (alvo) alvo.classList.remove('tour-alvo'); alvo = null; i = -1;
    if (naoMais) { try { localStorage.setItem(chave(), '1'); } catch (e) {} }
  }
  function mostrar(k) {
    if (alvo) alvo.classList.remove('tour-alvo');
    if (k < 0 || k >= lista.length) { fechar(true); return; }
    i = k; var s = lista[k]; alvo = s.el; alvo.classList.add('tour-alvo');
    try { alvo.scrollIntoView({block: 'nearest', inline: 'nearest'}); } catch (e) {}
    bal.innerHTML = '';
    var h = document.createElement('h4'); h.textContent = s.p.t; bal.appendChild(h);
    var d = document.createElement('div'); d.textContent = s.p.d; bal.appendChild(d);
    var n = document.createElement('div'); n.className = 'n'; n.textContent = (k + 1) + ' de ' + lista.length; bal.appendChild(n);
    var nav = document.createElement('div'); nav.className = 'nav';
    function bt(txt, fn, prim) { var b = document.createElement('button'); b.type = 'button'; b.textContent = txt; if (prim) b.className = 'prim'; b.onclick = fn; nav.appendChild(b); }
    bt('Não mostrar de novo', function () { fechar(true); });
    if (k > 0) bt('◀ Anterior', function () { mostrar(i - 1); });
    bt(k === lista.length - 1 ? 'Pronto ✓' : 'Próximo ▶', function () { mostrar(i + 1); }, true);
    bal.appendChild(nav); bal.hidden = false;
    var r = alvo.getBoundingClientRect(), bw = bal.offsetWidth, bh = bal.offsetHeight;
    var x = Math.min(Math.max(8, r.left + r.width / 2 - 30), innerWidth - bw - 8);
    var y = r.bottom + 12, cima = false;
    if (y + bh > innerHeight - 8) { y = r.top - bh - 12; cima = true; }
    bal.classList.toggle('cima', cima);
    bal.style.left = x + 'px'; bal.style.top = Math.max(8, y) + 'px';
    bal.style.setProperty('--sx', Math.min(bw - 20, Math.max(10, r.left + r.width / 2 - x - 6)) + 'px');
  }
  function comecar() { lista = visiveis(); if (lista.length) mostrar(0); }
  abrir.onclick = comecar;
  addEventListener('keydown', function (e) { if (e.key === 'Escape' && !bal.hidden) fechar(false); });
  addEventListener('resize', function () { if (!bal.hidden) mostrar(i); });
  // primeira vez em cada tela (entrada e principal): começa sozinho; depois, só pelo "❔ Como usar"
  setInterval(function () {
    if (!bal.hidden) return;
    var c = document.querySelector('button.card[data-c="imagem"]'), rc = c && c.getBoundingClientRect();
    var agora = (rc && rc.width > 0 && rc.height > 0) ? 'central' : 'principal';
    if (!jaViu(agora)) comecar();
  }, 1500);
})();
