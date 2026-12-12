// (12/11, Douglas) Porta de entrada do Redirecionador dentro do CIS, sem mexer no ui_nova.js:
// um cartão "Site de redirecionamento" na central de projetos (O que vamos criar?) e um botão no topo.
(function () {
const IR = () => { location.href = '/web/redirecionador.html'; };
const ICONE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="4.5" cy="12" r="2"/><path d="M6.5 12h4"/><path d="M10.5 12c2 0 2.5-6 5-6h3M10.5 12c2 0 2.5 6 5 6h3M10.5 12h8"/><path d="M17 4l2 2-2 2M17 10l2 2-2 2M17 16l2 2-2 2"/></svg>';

function cartao() {
  const cards = document.querySelector('#central .cards');
  if (!cards || cards.querySelector('[data-redir]')) return;
  const b = document.createElement('button');
  b.className = 'card'; b.dataset.redir = '1'; b.style.cssText = '--c:#ff7ad9;grid-column:1/-1';
  b.title = 'Um link só que descobre o aparelho do visitante (iPhone, Android, PC, idioma…) e manda cada um para um link diferente';
  b.innerHTML = ICONE + '<b>Site de redirecionamento</b><span>Cada aparelho vai para um link: iPhone, Android, PC, idioma, horário…</span>';
  b.onclick = IR; cards.appendChild(b);
}
function botaoTopo() {
  const topo = document.querySelector('#topo'); if (!topo || topo.querySelector('#chip-redir')) return;
  const b = document.createElement('button');
  b.id = 'chip-redir'; b.className = 'chip'; b.type = 'button'; b.textContent = '↗ Redirecionador';
  b.title = 'Montar um site de redirecionamento (cada aparelho vai para um link)';
  b.style.cssText = 'cursor:pointer;background:transparent;color:#ff9be3;border:1px solid #7a3a6a';
  b.onclick = IR;
  const ref = topo.querySelector('#chip-projeto'); ref ? topo.insertBefore(b, ref) : topo.appendChild(b);
}
function ligar() {
  botaoTopo(); cartao();
  new MutationObserver(() => { cartao(); botaoTopo(); }).observe(document.body, {childList: true, subtree: true});
}
document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', ligar) : ligar();
})();
