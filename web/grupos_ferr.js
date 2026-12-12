// (12/11, Douglas) FERRAMENTAS COM SUBFERRAMENTAS, estilo AutoCAD: cada grupo mostra a última subferramenta usada;
// o ▾ (ou clique direito, ou segurar o clique) abre a lista. Em cima ficam as ferramentas de SITE (seleção, componentes,
// apagar/recortar, nitidez, efeitos); na PALETA da direita ficam as especiais do CIS (esfera, 3D, raios, nuvem, estrela,
// percurso, vento). A paleta pode ser arrastada pelo ⠿ e lembra onde ficou.
(function(){
const $ = s => document.querySelector(s);
const barra = $('#ferramentas'); if (!barra) return;
const GRUPOS = [
  ['selecao', 'Seleção', ['selecionar', 'area', 'varinha', 'laco']],
  ['site', 'Componentes do site', ['botao', 'texto']],
  ['apagar', 'Apagar / recortar', ['sumir', 'tirarfundo', 'intocado', 'ignorartudo']],
  ['nitidez', 'Nitidez', ['nitido', 'manter']],
  ['efeitos', 'Efeitos', ['efeito', 'pincel', 'paleta', 'movimento']],
];
const ESPECIAIS = ['esfera', 'v3', 'nuvem', 'fazernuvem', 'estrela', 'percurso', 'vento'];
window.CIS_GRUPOS = GRUPOS;            // a biblioteca de componentes (parte 8) acrescenta subferramentas em "site"
const st = document.createElement('style'); st.textContent = `
.gf{position:relative;display:flex}.gf>.gf-cab{position:relative;padding-right:14px!important}
.gf>.gf-cab .gf-seta{position:absolute;right:1px;bottom:1px;width:12px;height:12px;font-size:9px;line-height:12px;text-align:center;color:#b9a8ff;border-radius:3px}
.gf>.gf-cab .gf-seta:hover{background:#ffffff22;color:#fff}
.gf-menu{position:fixed;z-index:9000;display:flex;flex-direction:column;gap:2px;padding:5px;border-radius:10px;background:#16133a;border:1px solid #7b62ff;box-shadow:0 10px 28px #0009}
.gf-menu[hidden]{display:none}.gf-menu{max-height:72vh;overflow:auto}
.gf-menu button{display:flex!important;flex-direction:row!important;align-items:center;gap:7px;justify-content:flex-start!important;min-width:170px;padding:5px 8px!important;border-radius:7px;border:1px solid transparent;background:transparent;color:#dcd6ff;cursor:pointer;font:12px 'Segoe UI',system-ui}
.gf-menu button:hover{background:#ffffff14;border-color:#ffffff22}.gf-menu button.on{background:#5b2bd0;color:#fff}
.gf-menu button .ic{width:18px;height:18px;flex:none}.gf-menu button .ic svg{width:100%;height:100%}.gf-menu button .nm{font-size:12px!important}
.gf-menu .gf-tit{font:600 11px 'Segoe UI';color:#ffd84d;padding:2px 6px 4px;letter-spacing:.3px}
#paleta-cis{position:fixed;z-index:60;display:flex;flex-direction:column;gap:2px;padding:4px;border-radius:12px;background:#141230ee;border:1px solid #7b62ff88;box-shadow:0 8px 24px #0008}
#paleta-cis .pc-pega{cursor:grab;color:#8fb0ff;text-align:center;font-size:14px;user-select:none;touch-action:none;line-height:1;padding:2px 0}
#paleta-cis .pc-tit{font:600 9px 'Segoe UI';color:#ffd84d;text-align:center;letter-spacing:.4px}
#paleta-cis button{display:flex;flex-direction:column;align-items:center;gap:1px;width:50px;padding:4px 2px;border-radius:9px;border:1px solid transparent;background:transparent;color:#cfc8ff;cursor:pointer}
#paleta-cis button:hover{background:#ffffff14;border-color:#ffffff22}#paleta-cis button.on{background:linear-gradient(180deg,#7a45f0,#5b2bd0);border-color:#b48aff;color:#fff}
#paleta-cis button .ic{width:20px;height:20px}#paleta-cis button .ic svg{width:100%;height:100%}#paleta-cis button .nm{font-size:9.5px;line-height:1.1;text-align:center}
#paleta-cis.recolhida button{display:none}`;
document.head.appendChild(st);
const btn = k => barra.querySelector(`button[data-f="${k}"]`);
let menuAberto = null;
const fechar = () => { if (menuAberto) { menuAberto.hidden = true; menuAberto = null; } };
addEventListener('pointerdown', e => { if (menuAberto && !menuAberto.contains(e.target) && !(e.target.closest && e.target.closest('.gf-cab'))) fechar(); }, true);
addEventListener('keydown', e => { if (e.key === 'Escape') fechar(); });
const lembrado = (g, d) => { try { return localStorage.getItem('cis_gf_' + g) || d; } catch (e) { return d; } };
function montarGrupo([g, titulo, lista]){
  const bs = lista.map(btn).filter(Boolean); if (!bs.length) return null;
  const caixa = document.createElement('div'); caixa.className = 'gf'; caixa.dataset.g = g;
  bs[0].before(caixa);
  const cab = document.createElement('button'); cab.className = 'gf-cab'; cab.type = 'button';
  const menu = document.createElement('div'); menu.className = 'gf-menu'; menu.hidden = true; menu.innerHTML = `<div class="gf-tit">${titulo}</div>`; document.body.appendChild(menu);
  caixa.appendChild(cab);
  let atual = lembrado(g, lista[0]); if (!lista.includes(atual)) atual = lista[0];
  const pintar = () => { const b = btn(atual) || bs[0];
    cab.innerHTML = b.innerHTML + '<span class="gf-seta" title="mais ferramentas deste grupo">▾</span>'; cab.title = `${titulo}: ${b.title}\n(▾, clique direito ou segurar: as outras do grupo)`; cab.dataset.cur = atual; };
  const abrir = () => { fechar(); const r = cab.getBoundingClientRect(); menu.hidden = false; menu.style.left = Math.min(innerWidth - 200, r.left) + 'px'; menu.style.top = (r.bottom + 4) + 'px'; menuAberto = menu; };
  bs.forEach(b => { menu.appendChild(b); b.addEventListener('click', () => { atual = b.dataset.f; try { localStorage.setItem('cis_gf_' + g, atual); } catch (e) {} pintar(); fechar(); }); });
  cab.addEventListener('click', e => { if (e.target.classList.contains('gf-seta')) { e.stopPropagation(); return menu.hidden ? abrir() : fechar(); } const b = btn(atual); if (b) b.click(); });
  cab.addEventListener('contextmenu', e => { e.preventDefault(); abrir(); });
  let seg = null; cab.addEventListener('pointerdown', () => { seg = setTimeout(() => { seg = null; abrir(); }, 450); });
  ['pointerup', 'pointerleave'].forEach(ev => cab.addEventListener(ev, () => { if (seg) { clearTimeout(seg); seg = null; } }));
  caixa._pintar = pintar; caixa._lista = lista; caixa._menu = menu; caixa._marcar = () => { const on = [...menu.querySelectorAll('button[data-f]')].find(b => b.classList.contains('on'));
    cab.classList.toggle('on', !!on); if (on && on.dataset.f !== atual) { atual = on.dataset.f; pintar(); } };
  pintar(); return caixa;
}
const caixas = GRUPOS.map(montarGrupo).filter(Boolean);
// acrescentar subferramenta num grupo depois (biblioteca de componentes)
window.CIS_addSub = (g, b) => { const c = caixas.find(x => x.dataset.g === g); if (!c) { barra.appendChild(b); return; } c._menu.appendChild(b); c._lista.push(b.dataset.f);
  b.addEventListener('click', () => { fechar(); }); };
// paleta da direita: ferramentas especiais do CIS
const pal = document.createElement('div'); pal.id = 'paleta-cis';
pal.innerHTML = '<div class="pc-pega" title="arraste para mudar a paleta de lugar; duplo clique recolhe">⠿</div><div class="pc-tit">CIS</div>';
ESPECIAIS.map(btn).filter(Boolean).forEach(b => pal.appendChild(b));
document.body.appendChild(pal);
let posP = null; try { posP = JSON.parse(localStorage.getItem('cis_paleta_pos') || 'null'); } catch (e) {}
const colocar = () => { const w = pal.offsetWidth || 60, h = pal.offsetHeight || 400;
  if (posP) { pal.style.left = Math.max(4, Math.min(innerWidth - w - 4, posP.left)) + 'px'; pal.style.top = Math.max(4, Math.min(innerHeight - h - 4, posP.top)) + 'px'; }
  else { pal.style.left = (innerWidth - w - 6) + 'px'; pal.style.top = Math.max(60, (innerHeight - h) / 2) + 'px'; } };
colocar(); addEventListener('resize', colocar);
{ const pg = pal.querySelector('.pc-pega'); let arr = null;
  pg.addEventListener('pointerdown', e => { const r = pal.getBoundingClientRect(); arr = {dx: e.clientX - r.left, dy: e.clientY - r.top}; pg.setPointerCapture(e.pointerId); e.preventDefault(); });
  pg.addEventListener('pointermove', e => { if (!arr) return; posP = {left: e.clientX - arr.dx, top: e.clientY - arr.dy}; colocar(); });
  pg.addEventListener('pointerup', () => { if (!arr) return; arr = null; try { localStorage.setItem('cis_paleta_pos', JSON.stringify(posP)); } catch (e) {} });
  pg.addEventListener('dblclick', () => { pal.classList.toggle('recolhida'); colocar(); }); }
// o "aceso" acompanha a ferramenta em uso (marcarBarra do editor mexe nos botões originais)
const marcar = () => caixas.forEach(c => c._marcar());
const ob = new MutationObserver(marcar); caixas.forEach(c => ob.observe(c._menu, {subtree: true, attributes: true, attributeFilter: ['class']}));
marcar();
})();
