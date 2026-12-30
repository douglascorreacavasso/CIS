// (12/11, Douglas) ÁREA "REMOÇÃO DE MARCA D'ÁGUA": uma tela própria, separada do editor.
// 1) envia uma foto ou uma galeria  2) pinta por cima da marca (pincel vermelho), tira o que não é (borracha),
// protege o que não pode mudar (azul)  3) o escaneamento mostra letras (vermelho) e símbolos (laranja); clique numa
// parte para desligar  4) Remover: vários motores concorrem e o melhor é escolhido; dá para trocar e ensinar (👍/👎)
// 5) Executar em todas: a mesma marca é achada e tirada em todas as fotos da galeria.  6) Melhorar resolução (2×/4×).
(() => {
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const NOMES = {residual: 'Quarta receita (resíduos)', qualidade: 'Terceira receita (qualidade)', acabamento: 'Segunda receita (acabamento)', historico: 'Versão histórica', receita: 'Receita encadeada', carimbo: 'Carimbo (só a logo)', camada: 'Tirar a camada', frequencias: 'Frequências', particulas: 'Partículas', telea: 'Telea (OpenCV)', ns: 'Navier-Stokes',
  clonagem: 'Clonagem', lama: 'LaMa (rede neural)', varias_fotos: 'Várias fotos', tons: 'Tons → cores', grupos: 'Grupos de pixels', consenso: 'Consenso de todos',
  'camada~borda_larga': 'Ajuste: borda larga', 'camada~borda_justa': 'Ajuste: borda justa', 'camada~mais_textura': 'Ajuste: mais textura',
  'camada~menos_textura': 'Ajuste: menos textura', 'camada~pega_mais': 'Ajuste: pega mais marca', 'camada~pega_menos': 'Ajuste: pega menos marca', 'camada~duas_camadas': 'Ajuste: 2 camadas (contorno)'};
const DESC = {receita: 'vários motores em sequência, cada um sobre o resultado do anterior (ex.: tirar a camada, depois grupos na parte opaca, depois a camada de novo no que sobrou); a ordem vem do livro de receitas e só fica o passo que o juiz vê melhorar', carimbo: 'junta as suas marcações numa logo só, procura essa logo na foto toda e tira só ela, desfazendo a camada clara (a escada de baixo volta, nada é pintado)', camada: 'recupera a foto de baixo da camada semitransparente (pixels reais)', frequencias: 'tom do entorno + textura fina recuperada',
  particulas: 'cor dos vizinhos + textura em espelho de fora da borda', telea: 'preenchimento clássico, suave (pode borrar)',
  ns: 'preenchimento clássico por fluxo, suave', clonagem: 'copia o trecho mais parecido da foto e casa a luz',
  lama: 'rede neural de preenchimento: inventa detalhes plausíveis', varias_fotos: 'pixels reais de outra foto do mesmo cenário',
  tons: 'claro/escuro tirado da camada; a cor lavada pela marca volta das cores vizinhas (escala inversa de tons)',
  grupos: 'varre grupos de pixels 9×9 parecidos em volta e estima cada pixel pela média pesada dos 6 mais parecidos',
  consenso: 'mediana pesada de todos os motores, pixel a pixel (peso = nota prevista × o quanto você aprovou cada motor)'};
const css = `
#marca-area{position:fixed;inset:0;z-index:99995;display:grid;grid-template-columns:132px 1fr 330px;grid-template-rows:52px 1fr;background:#0b0a1c;color:#ecebff;font:13.5px/1.4 'Segoe UI',system-ui}
#marca-area[hidden],#marca-area [hidden]{display:none!important}
#marca-area .ma-top{grid-column:1/-1;display:flex;align-items:center;gap:8px;padding:0 12px;border-bottom:1px solid #2c2860;background:#141236}
#marca-area .ma-top b{font-size:16px;margin-right:8px}#marca-area .esp{flex:1}
#marca-area button,#marca-area select{background:#221e57;border:1px solid #3d3785;color:#ecebff;border-radius:8px;height:32px;padding:0 11px;cursor:pointer;font:inherit}
#marca-area button:hover{border-color:#8b5cff}#marca-area button.prim{background:#6d3df5;border-color:#8b5cff}#marca-area button.on{background:#3b2f8f;border-color:#b48aff}
#marca-area button:disabled{opacity:.45;cursor:default}
#marca-area .ma-gal{overflow:auto;padding:8px;border-right:1px solid #2c2860;display:flex;flex-direction:column;gap:8px}
#marca-area .ma-gal .ft{position:relative;width:112px;height:78px;border-radius:8px;border:2px solid #2f2b66;background:#000 center/cover no-repeat;cursor:pointer;flex:none}
#marca-area .ma-gal .ft.sel{border-color:#b48aff}#marca-area .ma-gal .ft i{position:absolute;right:4px;top:4px;width:10px;height:10px;border-radius:50%;background:#6b668f}
#marca-area .ma-gal .ft i.ok{background:#5ee0a0}#marca-area .ma-gal .ft i.rev{background:#ffcf5a}#marca-area .ma-gal .ft i.nao{background:#ff6a6a}
#marca-area .ma-gal .soltar{border:1px dashed #4a43a0;border-radius:8px;color:#a7a0dc;text-align:center;padding:12px 4px;cursor:pointer;font-size:12px}
#marca-area .ma-meio{position:relative;overflow:hidden;background:repeating-conic-gradient(#14122e 0 25%,#100e26 0 50%) 0 0/22px 22px}
#marca-area .ma-meio canvas{position:absolute;left:0;top:0;cursor:crosshair;touch-action:none}
#marca-area .ma-ferr{position:absolute;left:10px;top:10px;display:flex;gap:6px;flex-wrap:wrap;background:#141236e6;border:1px solid #2c2860;border-radius:10px;padding:6px;z-index:2;max-width:calc(100% - 20px)}
#marca-area .ma-ferr label{display:flex;align-items:center;gap:6px;color:#b2abe3;font-size:12px}
#marca-area .ma-vazio{position:absolute;inset:0;display:grid;place-items:center;color:#a7a0dc;text-align:center;padding:20px}
#marca-area .ma-lado{overflow:auto;padding:12px;border-left:1px solid #2c2860;background:#100e28;display:flex;flex-direction:column;gap:12px}
#marca-area .ma-lado h3{margin:0 0 6px;font-size:13px;color:#cfc8ff;text-transform:uppercase;letter-spacing:.04em}
#marca-area .bloco{background:#16143a;border:1px solid #2c2860;border-radius:10px;padding:10px}
#marca-area .dica{color:#8f88c9;font-size:12px}
#marca-area .partes{display:flex;flex-wrap:wrap;gap:4px;max-height:120px;overflow:auto}
#marca-area .partes span{padding:2px 7px;border-radius:999px;border:1px solid;cursor:pointer;font-size:11.5px}
#marca-area .partes span.l{color:#ff8a8a;border-color:#7a3030}#marca-area .partes span.s{color:#ffb070;border-color:#7a5530}#marca-area .partes span.off{color:#777;border-color:#444;text-decoration:line-through}
#marca-area .cands{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#marca-area .cand{border:2px solid #2f2b66;border-radius:9px;overflow:hidden;cursor:pointer;background:#0d0b22}
#marca-area .cand.sel{border-color:#5ee0a0}#marca-area .cand img{display:block;width:100%;height:74px;object-fit:cover}
#marca-area .cand div{padding:4px 6px;font-size:11.5px;display:flex;align-items:center;gap:4px}#marca-area .cand div b{flex:1;font-weight:600}
#marca-area .cand button{height:22px;padding:0 6px;font-size:12px}
#marca-area .barra{display:flex;height:10px;border-radius:5px;overflow:hidden;margin:6px 0 3px}
#marca-area .barra i{display:block}#marca-area .leg{display:flex;gap:10px;font-size:11.5px;color:#b2abe3}
#marca-area .leg b{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px}
#marca-area .aviso{color:#ffcf5a;font-size:12.5px}
#marca-area .carga{position:absolute;inset:0;display:grid;place-items:center;background:#0b0a1caa;z-index:5;font-size:15px}
#marca-area .carga[hidden]{display:none}
#marca-area .ma-toast{position:absolute;left:50%;bottom:22px;transform:translate(-50%,30px);opacity:0;pointer-events:none;z-index:9;max-width:min(720px,90vw);padding:10px 16px;border-radius:10px;background:#1f1b52;border:1px solid #6d5df5;color:#fff;box-shadow:0 10px 30px #000a;transition:.2s}
#marca-area .ma-toast.ver{opacity:1;transform:translate(-50%,0)}#marca-area .ma-toast.erro{border-color:#ff6a6a;background:#3a1630}
#marca-area.soltando::after{content:'Solte as fotos (ou uma pasta) em qualquer lugar';position:absolute;inset:8px;border:3px dashed #b48aff;border-radius:16px;background:#2a1f6a99;display:grid;place-items:center;font-size:22px;z-index:20;pointer-events:none}
#marca-area .logo-achada{display:block;max-width:100%;border-radius:8px;border:1px solid #3d3785;background:#181818;margin:6px 0}
#marca-area .esboco-min{display:block;max-width:100%;border-radius:8px;border:1px solid #2c2860;margin-top:6px;cursor:zoom-in}
#marca-area .reps{display:flex;flex-direction:column;gap:2px;max-height:110px;overflow:auto;margin-top:4px;font-size:12px}
#marca-area .reps span{display:flex;gap:6px;align-items:center;cursor:default;padding:1px 4px;border-radius:5px}#marca-area .reps span:hover{background:#2a2566}
#marca-area .reps i{display:inline-block;height:6px;border-radius:3px;background:#5ee0a0}
#marca-area .ma-apr{position:absolute;right:340px;top:60px;width:min(560px,calc(100vw - 380px));max-height:calc(100vh - 80px);overflow:auto;z-index:30;background:#141236;border:1px solid #4a43a0;border-radius:12px;padding:14px;box-shadow:0 14px 40px #000c}
#marca-area .ma-apr h4{margin:12px 0 4px;color:#cfc8ff}#marca-area .ma-apr code{background:#0d0b22;padding:1px 5px;border-radius:4px;font-size:12px;color:#d8ffe6}
#marca-area .ma-apr li{margin:3px 0}#marca-area .ma-apr .x{float:right}
@media (max-width:900px){#marca-area .ma-apr{right:8px;left:8px;width:auto}}
@media (max-width:900px){#marca-area{grid-template-columns:90px 1fr;grid-template-rows:52px 1fr 300px}#marca-area .ma-lado{grid-column:1/-1}#marca-area .ma-gal .ft{width:72px;height:54px}}`;
const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

// botão dedicado (entra no grupo "Ajustes da imagem" da tela nova) + atalho no menu
const btn = document.createElement('button'); btn.type = 'button'; btn.id = 'btn-marca';
btn.title = "Remoção de marca d'água e logotipo: abre uma área própria. Pinte por cima da marca, ele escaneia (texto/símbolo), tira a camada sem borrar e faz o mesmo na galeria inteira. Também melhora a resolução.";
btn.innerHTML = '<span class="ic"></span><span class="nm">Marca d\'água</span>'; btn.onclick = () => abrir();
const lugar = document.createElement('div'); lugar.hidden = true; lugar.appendChild(btn); document.body.appendChild(lugar);

const A = document.createElement('div'); A.id = 'marca-area'; A.hidden = true; document.body.appendChild(A);
A.innerHTML = `<div class="ma-top"><b>Remoção de marca d'água</b>
  <button data-a="fotos" class="prim">＋ Fotos</button><input type="file" accept="image/*,.heic,.heif,.avif,.jfif,.tif,.tiff,.tga,.psd,.ico,.svg" multiple hidden>
  <span class="esp"></span>
  <label class="dica">Resolução <select data-a="aum"><option value="0">original</option><option value="2">2× maior</option><option value="4">4× maior</option></select></label>
  <button data-a="galeria" disabled title="acha a mesma marca (inteira ou em parte) em todas as fotos e limpa todas">Executar em todas</button>
  <button data-a="baixar" disabled>Baixar</button><button data-a="baixartodas" disabled>Baixar todas</button>
  <button data-a="usar" disabled title="abre a foto limpa no editor para virar site">Usar na página</button>
  <button data-a="fechar" title="fechar (Esc)">✕</button></div>
<div class="ma-gal"><div class="soltar" data-a="fotos">Solte fotos aqui<br>ou clique</div></div>
<div class="ma-meio"><canvas></canvas>
  <div class="ma-ferr" hidden>
    <button data-t="pincel" class="on" title="pinte por cima da marca (B)">🖌 Marca</button>
    <button data-t="borracha" title="tira da pincelada o que não é marca (E)">⌫ Borracha</button>
    <button data-t="proteger" title="área protegida: nunca é alterada (rosto, detalhe importante) (P)">🛡 Proteger</button>
    <button data-t="defeito" title="pinte o que está estragado (risco, mancha, pedaço corrompido do arquivo): é preenchido com o entorno (D)">🩹 Defeito</button>
    <label>Ponta <input type="range" min="2" max="80" value="18" data-a="ponta"></label>
    <button data-v="antes" class="on" title="foto original">Antes</button><button data-v="depois" title="resultado (segure ESPAÇO para comparar com o antes)">Depois</button><button data-v="conf" title="verde = recuperado · amarelo = estimado · vermelho = inventado">Confiança</button>
    <button data-a="limpar" title="apaga as pinceladas desta foto">Limpar pincel</button></div>
  <div class="ma-vazio">Envie uma foto ou uma galeria inteira.<br><br><span class="dica">Solte as fotos em qualquer lugar desta tela (pode ser uma pasta inteira ou uma imagem arrastada do navegador), use ＋ Fotos ou cole com Ctrl+V.<br>Depois passe o pincel por cima da marca d'água ou do logotipo: ele escaneia sozinho e mostra o que achou.</span></div>
  <div class="carga" hidden>Trabalhando…</div></div>
<div class="ma-lado">
  <div class="bloco" data-b="r22"><h3>R22 · Restauração por máscara explícita</h3><div class="dica">Apenas imagens locais próprias/autorizadas. Pinte somente o defeito ou a marca que pode editar. Resultado estimado; não prova recuperação do conteúdo oculto. Originais intactos.</div>
<label class="dica"><input type="checkbox" data-r22="auth"> Confirmo ter direito de editar este material.</label>
<button data-r22="upload" style="width:100%">Importar arquivo autorizado R22</button><input type="file" data-r22="file" accept="image/png,image/jpeg,image/webp,image/tiff" hidden>
<select data-r22="method" style="width:100%;margin:6px 0"><option value="r22_harmonico">Harmônico (continuidade suave)</option><option value="r22_curvatura">Curvatura mínima (superfície)</option><option value="r22_quadratico">Quadrático robusto (iluminação)</option></select>
<button data-r22="preview" class="prim" style="width:100%" disabled>Gerar prévia da máscara</button><div style="display:flex;gap:6px;margin-top:6px"><button data-r22="undo" disabled>Desfazer prévia</button><button data-r22="export" disabled>Exportar nova imagem</button></div><p data-r22="status" role="status" class="dica">Importe um arquivo autorizado pelo botão acima.</p><div data-r22="links"></div></div>
  <div class="bloco" data-b="scan"><h3>1 · Marca encontrada</h3><div class="dica">Pinte por cima da marca. As partes aparecem aqui: clique para desligar o que não é marca.</div></div>
  <div class="bloco" data-b="rem"><h3>2 · Remover</h3><label class="dica"><input type="checkbox" data-a="repetir" checked> procurar a mesma marca no resto da foto</label><br>
    <button data-a="remover" class="prim" disabled style="margin-top:8px;width:100%">Remover marca desta foto</button>
    <div class="dica" style="margin-top:4px">Com a logo achada (carimbo), sai só a logo. <a href="#" data-a="antigos" style="color:#b48aff">Comparar com os motores antigos</a> · <a href="#" data-a="recomecar" style="color:#b48aff">Recomeçar desta foto do zero</a></div><div class="res"></div></div>
  <div class="bloco" data-b="cands" hidden><h3>3 · Resultados dos motores</h3><div class="dica">O seletor sugeriu um resultado. Compare antes de aprovar; clique em outro para trocar; 👍 ensina que ele foi o melhor, 👎 que ficou ruim.</div><div class="cands" style="margin-top:8px"></div>
    <div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap"><button data-a="outras" class="prim" title="ficou errado: a oficina monta combinações novas (outra ordem dos motores e outras variáveis) para esta foto; o que você aprovar vira receita">👎 Tá errado: outras combinações</button><button data-a="ajustar" title="nenhum ficou bom: roda a camada com outras variáveis (borda, textura, quanto pega) e o que você aprovar vira receita">👎 Tentar com ajustes</button>
    <button data-a="apr" title="fórmulas, receitas, regras e quanto o seletor já acerta as suas escolhas">📈 Aprendizado</button></div></div>
  <div class="bloco"><h3>4 · Segunda receita (acabamento)</h3><div class="dica">Trabalha na imagem já restaurada. A primeira versão permanece intacta até você aceitar uma prévia. Use a caneta Defeito para indicar regiões específicas, ou teste o acabamento conservador na seleção anterior.</div>
    <select data-a="acabamento_modo" style="width:100%;margin:6px 0"><option value="anterior">Seleção anterior · superfícies lisas</option><option value="marcado">Defeitos marcados · comparar variantes</option></select>
    <button data-a="acabamento" style="width:100%">Gerar segunda receita</button><div data-b="acabamento" hidden></div></div>
  <div class="bloco"><h3>5 · Terceira receita (qualidade)</h3><div class="dica">Depois do acabamento (ou use o realce seletivo diretamente na foto): corrige pixels isolados, conserva bordas e amplia com contenção de halos. A ampliação não recupera detalhe óptico perdido. Confira a prévia antes de aceitar.</div>
    <select data-a="qualidade_fator" style="width:100%;margin:6px 0"><option value="2">2× resolução</option><option value="1">Sem ampliação</option><option value="4">4× resolução</option></select>
    <select data-a="qualidade_modo" style="width:100%;margin:6px 0"><option value="classico">Ampliação clássica</option><option value="contornos">Contornos seguros (experimental)</option><option value="ampliar">Somente ampliar · preservar detalhes</option><option value="ampliar_contornos">Preservar detalhes + contornos seguros</option><option value="realce_detalhes">Realce seletivo de detalhes · sem ampliação</option><option value="cinema_float32">Cinema linear float32 · estética, sem reconstrução</option><option value="cinema_neon">Cinema NEON forte · brilho intensificado (estética)</option><option value="geometria_evidenciada">Retificar linhas e cantos evidenciados · sem ampliação</option></select><label class="dica">Intensidade cinema/geometria <input type="range" data-a="qualidade_cinema" min="0" max="1" step="0.05" value="0.5" disabled></label><button data-a="qualidade" style="width:100%">Gerar qualidade final</button><div data-b="qualidade" hidden></div></div>
  <div class="bloco"><h3>6 · Quarta receita (resíduos)</h3><div class="dica">Após a qualidade final, tenta corrigir pequenos artefatos nas áreas já restauradas. Compare antes de aceitar.</div><select data-a="residual_modo" style="width:100%;margin:6px 0"><option value="validado">Validado (conservador)</option><option value="curvo">Validado · superfícies curvas (experimental)</option><option value="legado">Método anterior (comparação)</option></select><button data-a="residual" style="width:100%">Gerar acabamento residual</button><div data-b="residual" hidden></div></div>
  <div class="bloco"><h3>Histórico de resultados</h3><div class="dica">Cada resultado anterior é guardado localmente. Compare e recupere uma versão sem treinar os motores.</div><button data-a="historico" style="width:100%;margin-top:6px">Ver versões anteriores</button><div data-b="historico" hidden></div></div>
  <div class="bloco"><h3>Resolução</h3><label class="dica">Como aumentar <select data-a="srmodo" style="width:100%;margin:4px 0 8px"><option value="rede">Rede FSRCNN (mais fiel na média)</option><option value="bordas">4 em 1 pelas bordas (linhas retas, sem escada)</option><option value="bordas+rede">As duas juntas</option></select></label>
  <button data-a="aumentar" disabled style="width:100%">Melhorar resolução da foto limpa (2×)</button><div class="dica" style="margin-top:6px">Roda sem internet. "4 em 1": cada pixel vira 4 seguindo a direção da borda (o novo pixel é estimado ao longo da linha, não atravessando ela). Medido em fotos reais: rede 31,6 dB, bordas 30,8 dB, bicúbico 30,5 dB.</div></div>
</div>`;
const cv = $('canvas', A), ctx = cv.getContext('2d'), meio = $('.ma-meio', A), inp = $('input[type=file]', A);
let S = {sessao: '', fotos: [], i: -1, ferr: 'pincel', ver: 'antes', ponta: 18, zoom: 1, ox: 0, oy: 0, aum: 0, comparar: false};
const F = () => S.fotos[S.i];
const carga = v => { $('.carga', A).hidden = !v; };
async function api(acao, corpo){ let r;
  try { r = await fetch('/api/marca/' + acao, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(Object.assign({sessao: S.sessao}, corpo))}); }
  catch (e) { throw new Error('o servidor do CIS não respondeu (a janela preta foi fechada?). Abra de novo pelo INICIAR.bat'); }
  let j = {}; try { j = await r.json(); } catch (e) { throw new Error('resposta estranha do servidor (' + r.status + ')'); }
  if (r.status === 404 && /rota desconhecida/.test(j.erro || '')) throw new Error('o servidor aberto é a versão ANTIGA (sem esta ferramenta). Feche a janela preta do CIS e abra de novo pelo INICIAR.bat');
  if (!r.ok || j.erro) throw new Error(j.erro || r.statusText); if (j.sessao) S.sessao = j.sessao; return j; }
// avisos dentro da própria área (o aviso do editor fica escondido atrás dela)
const toast = document.createElement('div'); toast.className = 'ma-toast'; A.appendChild(toast);
function aviso(m, erro){ toast.textContent = m; toast.className = 'ma-toast ver' + (erro ? ' erro' : ''); clearTimeout(aviso.t); aviso.t = setTimeout(() => toast.className = 'ma-toast', erro ? 9000 : 4500); }
function carregarImg(src){ return new Promise(ok => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ok(null); im.src = src; }); }
function novaMasc(w, h){ const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }

function abrir(){ A.hidden = false; if (window.fecharCentral) try { window.fecharCentral(); } catch (e) {} ajustar(); }
function fechar(){ A.hidden = true; }
window.CIS_abrirMarca = abrir;

const EXT_IMG = /\.(png|jpe?g|jfif|pjpeg|pjp|webp|bmp|dib|gif|tiff?|ico|cur|ppm|pgm|pbm|pnm|avif|heic|heif|svg|jp2|j2k|exr|hdr|tga|psd)$/i;
const ehImagem = f => (f.type || '').startsWith('image/') || EXT_IMG.test(f.name || '') || !f.type;
function lerDataURL(f){ return new Promise((ok, erro) => { const fr = new FileReader(); fr.onload = () => ok(fr.result); fr.onerror = () => erro(new Error('não deu para ler o arquivo')); fr.readAsDataURL(f); }); }
async function svgParaPng(f){ const url = URL.createObjectURL(f); const im = await carregarImg(url); URL.revokeObjectURL(url);
  if (!im) throw new Error('SVG inválido'); const w = im.naturalWidth || 1600, h = im.naturalHeight || 1200, e = Math.min(1, 4000 / Math.max(w, h)) * Math.max(1, 1200 / Math.max(w, h));
  const c = novaMasc(Math.round(w * e), Math.round(h * e)), x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(im, 0, 0, c.width, c.height); return c.toDataURL('image/png'); }
let _fila = Promise.resolve();
function enviar(itens){ _fila = _fila.then(() => enviarAgora(itens)); return _fila; }
async function enviarAgora(itens){ itens = itens.filter(Boolean); if (!itens.length) return; carga(true); let ok = 0; const erros = [], notas = [];
  try { for (let k = 0; k < itens.length; k++) { const it = itens[k]; $('.carga', A).textContent = `Enviando ${k + 1} de ${itens.length}…`;
      try { let j;
        if (typeof it === 'string') j = await api('enviar', {url: it});
        else { if (!ehImagem(it)) { erros.push(`${it.name}: não é imagem`); continue; }
          if (it.size > 80 * 1024 * 1024) { erros.push(`${it.name}: maior que 80 MB`); continue; }
          const dados = /\.svg$/i.test(it.name) || it.type === 'image/svg+xml' ? await svgParaPng(it) : await lerDataURL(it);
          j = await api('enviar', {nome: it.name, imagem: dados}); }
        const im = await carregarImg(j.url); if (!im) throw new Error('a foto foi lida mas não abriu na tela');
        const f = {idx: j.idx, nome: j.nome || it.name || 'foto', url: j.url, img: im, w: j.w, h: j.h, pincel: novaMasc(j.w, j.h), prot: novaMasc(j.w, j.h),
          defeito: novaMasc(j.w, j.h), desl: [], partes: [], estado: (j.avisos || []).length ? 'rev' : ''};
        if (j.defeito) { const md = await carregarImg(j.defeito); if (md) { const x = f.defeito.getContext('2d'); x.drawImage(md, 0, 0); const d = x.getImageData(0, 0, f.w, f.h);
            for (let q = 0; q < d.data.length; q += 4) { d.data[q + 3] = d.data[q] > 127 ? 255 : 0; } x.putImageData(d, 0, 0); f.temDefeito = true; } }
        S.fotos.push(f); ok++; if (S.i < 0) S.i = 0; desenharGal();
        [...(j.consertos || []), ...(j.avisos || [])].forEach(t => notas.push(`${f.nome}: ${t}`)); }
      catch (e) { erros.push(`${typeof it === 'string' ? it.slice(0, 60) : it.name}: ${e.message}`); } }
    if (S.i >= 0) selecionar(S.i); }
  finally { carga(false); $('.carga', A).textContent = 'Trabalhando…'; }
  const msg = (ok ? `${ok} foto(s) carregada(s).` : 'Nenhuma foto carregada.') + (notas.length ? ' ' + notas.join(' · ') : '') + (erros.length ? ' Não entrou: ' + erros.join(' · ') : '');
  aviso(msg, !ok || erros.length); }

// pasta solta: percorre as subpastas
function lerPasta(ent){ return new Promise(ok => { const out = []; const r = ent.createReader();
  const lote = () => r.readEntries(async es => { if (!es.length) return ok(out);
    for (const e of es) { if (e.isFile) out.push(await new Promise(o => e.file(o, () => o(null)))); else if (e.isDirectory) out.push(...await lerPasta(e)); } lote(); }, () => ok(out)); lote(); }); }
async function itensDoDrop(dt){ const out = [];
  const its = [...(dt.items || [])]; const entradas = its.map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
  if (entradas.length) { for (const e of entradas) { if (e.isDirectory) out.push(...await lerPasta(e)); else out.push(await new Promise(o => e.file(o, () => o(null)))); } }
  else out.push(...dt.files);
  if (!out.filter(Boolean).length) {    // imagem arrastada de uma página da internet (vem como link ou HTML)
    const html = dt.getData('text/html') || ''; const m = html.match(/<img[^>]+src=["']([^"']+)["']/i);
    let u = (m && m[1]) || (dt.getData('text/uri-list') || '').split(/\r?\n/).find(x => x && !x.startsWith('#')) || dt.getData('text/plain') || '';
    u = u.trim(); if (u.startsWith('data:image/')) { const b = await (await fetch(u)).blob(); out.push(new File([b], 'imagem_colada.' + (b.type.split('/')[1] || 'png'), {type: b.type})); }
    else if (/^https?:\/\//.test(u)) out.push(u); }
  return out.filter(Boolean); }

function desenharGal(){ const g = $('.ma-gal', A); g.innerHTML = '';
  S.fotos.forEach((f, k) => { const d = document.createElement('div'); d.className = 'ft' + (k === S.i ? ' sel' : ''); d.title = f.nome;
    d.style.backgroundImage = `url('${f.limpa || f.url}')`; d.innerHTML = `<i class="${f.estado}"></i>`; d.onclick = () => selecionar(k); g.appendChild(d); });
  const s = document.createElement('div'); s.className = 'soltar'; s.innerHTML = '＋ mais fotos'; s.onclick = () => inp.click(); g.appendChild(s);
  const tem = S.fotos.length > 0; $('.ma-vazio', A).hidden = tem; $('.ma-ferr', A).hidden = !tem;
  $('[data-a=galeria]', A).disabled = S.fotos.some(f=>f.r22) || !(S.fotos.length > 1 && S.fotos.some(f => f.partes.length));
  $('[data-a=baixartodas]', A).disabled = !S.fotos.some(f => f.limpa); }

function selecionar(k){ S.i = k; S.zoom = 0; S.ver = (F().limpa || F().r22Preview) ? 'depois' : 'antes'; marcarVer(); desenharGal(); painelScan(); painelRes(); ajustar(); r22Sync(); }
function ajustar(){ const r = meio.getBoundingClientRect(); cv.width = r.width; cv.height = r.height; const f = F();
  if (f && !S.zoom) { S.zoom = Math.min(r.width / f.w, r.height / f.h) * 0.94; S.ox = (r.width - f.w * S.zoom) / 2; S.oy = (r.height - f.h * S.zoom) / 2; }
  desenhar(); }
addEventListener('resize', () => { if (!A.hidden) { S.zoom = 0; ajustar(); } });

function desenhar(){ ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height); const f = F(); if (!f) return;
  ctx.setTransform(S.zoom, 0, 0, S.zoom, S.ox, S.oy); ctx.imageSmoothingEnabled = S.zoom < 2;
  let im = f.img; if (!S.comparar) { if (S.ver === 'depois' && f.r22Preview) im = f.r22Preview.image; else if (S.ver === 'depois' && f.imgLimpa) im = f.imgLimpa; else if (S.ver === 'conf' && f.imgConf) im = f.imgConf; else if (S.ver === 'antes' && f.imgCamada) im = f.imgCamada; }
  ctx.drawImage(im, 0, 0, f.w, f.h);
  if (S.ver === 'antes' && !S.comparar) { ctx.globalAlpha = f.imgCamada ? 0.22 : 0.42; tingir(f.pincel, '#ff3b3b'); ctx.globalAlpha = 1; }
  ctx.globalAlpha = 0.38; tingir(f.prot, '#3b8bff'); if (f.defeito && !(S.ver === 'depois' && !S.comparar)) { ctx.globalAlpha = 0.4; tingir(f.defeito, '#ffd23b'); } ctx.globalAlpha = 1;
  if (f.reps && f.reps.length && (S.ver === 'antes' || S.repLuz != null)) { ctx.lineWidth = 2 / S.zoom;
    f.reps.forEach((x, i) => { const [a, b, w, h] = x.caixa; ctx.strokeStyle = i === S.repLuz ? '#ffffff' : '#5ee0a0aa'; ctx.strokeRect(a, b, w, h);
      if (i === S.repLuz) { ctx.fillStyle = '#5ee0a033'; ctx.fillRect(a, b, w, h); } }); }
  if (S.cursor) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.strokeStyle = S.ferr === 'proteger' ? '#3b8bff' : S.ferr === 'borracha' ? '#fff' : '#ff3b3b'; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.arc(S.cursor[0], S.cursor[1], S.ponta * S.zoom / 2, 0, 7); ctx.stroke(); } }
const _tmp = document.createElement('canvas');
function tingir(m, cor){ _tmp.width = m.width; _tmp.height = m.height; const t = _tmp.getContext('2d'); t.clearRect(0, 0, m.width, m.height); t.drawImage(m, 0, 0);
  t.globalCompositeOperation = 'source-in'; t.fillStyle = cor; t.fillRect(0, 0, m.width, m.height); t.globalCompositeOperation = 'source-over'; ctx.drawImage(_tmp, 0, 0); }

// ---- pintura
let pintando = null, arrasto = null;
const ptImg = e => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left - S.ox) / S.zoom, (e.clientY - r.top - S.oy) / S.zoom]; };
cv.addEventListener('pointerdown', e => { const f = F(); if (!f) return; cv.setPointerCapture(e.pointerId);
  if (e.button === 1 || e.button === 2 || e.shiftKey) { arrasto = [e.clientX, e.clientY, S.ox, S.oy]; return; }
  const p = ptImg(e);
  // clique numa parte escaneada (sem arrastar) liga/desliga ela
  pintando = {pts: [p], alvo: S.ferr === 'proteger' ? f.prot : S.ferr === 'defeito' ? f.defeito : f.pincel, apagar: S.ferr === 'borracha', moveu: false};
  if (S.ferr === 'defeito') { f.temDefeito = true; $('[data-a=remover]', A).disabled = false; }
  if (S.ver !== 'antes') { S.ver = 'antes'; marcarVer(); } traco(p, p); });
cv.addEventListener('pointermove', e => { const r = cv.getBoundingClientRect(); S.cursor = [e.clientX - r.left, e.clientY - r.top];
  if (arrasto) { S.ox = arrasto[2] + e.clientX - arrasto[0]; S.oy = arrasto[3] + e.clientY - arrasto[1]; return desenhar(); }
  if (pintando) { const p = ptImg(e), q = pintando.pts[pintando.pts.length - 1]; if (Math.hypot(p[0] - q[0], p[1] - q[1]) > 1) pintando.moveu = true; traco(q, p); pintando.pts.push(p); }
  desenhar(); });
cv.addEventListener('pointerleave', () => { S.cursor = null; desenhar(); });
cv.addEventListener('pointerup', e => { if (arrasto) { arrasto = null; return; } if (!pintando) return; const p = pintando; pintando = null;
  if (!p.moveu && S.ferr === 'pincel' && clicouParte(p.pts[0])) return;
  if (F().r22) { F().r22Preview=null; r22Sync(); return; } if (p.alvo === F().pincel || S.ferr === 'proteger') escanearDepois(); });
cv.addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('wheel', e => { e.preventDefault(); const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
  const z = Math.max(0.05, Math.min(16, S.zoom * (e.deltaY < 0 ? 1.15 : 1 / 1.15))); S.ox = mx - (mx - S.ox) * z / S.zoom; S.oy = my - (my - S.oy) * z / S.zoom; S.zoom = z; desenhar(); }, {passive: false});
function traco(a, b){ if (pintando.apagar && F().defeito && pintando.alvo === F().pincel) { const d = F().defeito.getContext('2d'); d.globalCompositeOperation = 'destination-out'; d.lineCap = d.lineJoin = 'round'; d.lineWidth = S.ponta; d.beginPath(); d.moveTo(a[0], a[1]); d.lineTo(b[0] + 0.01, b[1]); d.stroke(); d.globalCompositeOperation = 'source-over'; }
  const c = pintando.alvo.getContext('2d'); c.globalCompositeOperation = pintando.apagar ? 'destination-out' : 'source-over';
  c.strokeStyle = c.fillStyle = '#fff'; c.lineCap = c.lineJoin = 'round'; c.lineWidth = S.ponta; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0] + 0.01, b[1]); c.stroke(); desenhar(); }
function clicouParte(p){ const f = F(); if (!f.partes.length) return false;
  const pt = f.partes.find(q => p[0] >= q.caixa[0] - 2 && p[0] <= q.caixa[0] + q.caixa[2] + 2 && p[1] >= q.caixa[1] - 2 && p[1] <= q.caixa[1] + q.caixa[3] + 2);
  if (!pt) return false; alternar(pt.id); return true; }
function alternar(id){ const f = F(); const k = f.desl.indexOf(id); if (k >= 0) f.desl.splice(k, 1); else f.desl.push(id); escanear(); }

let _te = null; function escanearDepois(){ clearTimeout(_te); _te = setTimeout(escanear, 250); }
async function escanear(){ const f = F(); if (!f) return;
  try { const j = await api('escanear', {idx: f.idx, pincel: f.pincel.toDataURL('image/png'), proteger: f.prot.toDataURL('image/png'), desligadas: f.desl});
    f.partes = j.partes; f.tipo = j.tipo; f.cor = j.cor; f.opac = j.opacidade; f.carimbo = j.carimbo || null; f.imgCamada = j.partes.length ? await carregarImg(j.camada) : null;
    painelScan(); desenhar(); desenharGal(); }
  catch (e) { aviso('Escanear: ' + e.message); } }

function painelScan(){ const b = $('[data-b=scan]', A), f = F(); const rem = $('[data-a=remover]', A);
  if (!f || !f.partes.length) { b.innerHTML = `<h3>1 · Marca encontrada</h3><div class="dica">${f ? 'Pinte por cima da marca (pincel vermelho). Pode pintar com folga: ele separa sozinho o que é marca do que é foto.' : 'Envie uma foto.'}</div>${f && f.temDefeito ? '<div class="aviso" style="margin-top:6px">🩹 Há defeito marcado em amarelo: “Remover” também conserta ele.</div>' : ''}`; rem.disabled = !(f && f.temDefeito); return; }
  const lig = f.partes.filter(p => p.ligada).length; const cb = f.carimbo;
  const blocoLogo = cb && !cb.erro ? `<div style="margin-bottom:8px"><b>Logo achada</b> (juntei ${cb.pinceladas.filter(q => q.usado).length} marcação(ões) num carimbo só${cb.mediana_de >= 3 ? ', limpo pela mediana de ' + cb.mediana_de + ' cópias' : ''}):
      <img class="logo-achada" src="${cb.logo}" alt="logo achada">
      <div>Achei essa logo em <b>${cb.copias}</b> lugar(es) da foto (contorno verde). Sai só o que está em vermelho, mais nada.</div>
      <div class="dica">Cena: ${esc(cb.cena)}${cb.planos ? ' (' + cb.planos + ' planos)' : ''}. Linhas compridas da cena não contam como marca.</div>
      <img class="esboco-min" src="${cb.esboco}" alt="esboço da cena" title="esboço da cena (clique para ampliar)"></div>`
    : cb && cb.erro ? `<div class="aviso" style="margin-bottom:6px">Carimbo: ${esc(cb.erro)}. Vou usar os motores antigos.</div>` : '';
  b.innerHTML = `<h3>1 · Marca encontrada</h3>${blocoLogo}<div><b>${esc(f.tipo)}</b> · ${lig} de ${f.partes.length} partes ligadas · opacidade vista ≈ ${Math.round((f.opac || 0) * 100)}%</div>
    <div class="dica" style="margin:4px 0 6px">Vermelho = letra, laranja = símbolo. Clique numa parte (aqui ou na foto) para desligar o que NÃO é marca. A borracha também ajuda.</div>
    <div class="partes">${f.partes.map(p => `<span class="${p.ligada ? (p.tipo === 'letra' ? 'l' : 's') : 'off'}" data-id="${p.id}" title="${p.caixa[2]}×${p.caixa[3]} px">${p.tipo === 'letra' ? 'letra' : 'símbolo'} ${p.id}</span>`).join('')}</div>`;
  b.querySelectorAll('.partes span').forEach(s => s.onclick = () => alternar(+s.dataset.id)); rem.disabled = !lig && !(cb && !cb.erro);
  const em = $('.esboco-min', b); if (em) em.onclick = () => window.open(em.src, '_blank'); }

async function remover(antigos){ const f = F(); if (!f) return; if(f.r22) return aviso('Use somente o painel R22 para esta importação.',true); carga(true);
  try { const j = await api('remover', {motor: antigos === true ? 'todos' : 'carimbo', idx: f.idx, proteger: f.prot.toDataURL('image/png'), defeito: f.temDefeito ? f.defeito.toDataURL('image/png') : '', repetir: $('[data-a=repetir]', A).checked, aumentar: S.aum, recomecar: !!f.recomecar});
    f.recomecar = false;
    await aplicarResultado(f, j.resultado, j.candidatos, j.relatorio, j.repeticoes); }
  catch (e) { aviso('Remover: ' + e.message); } finally { carga(false); } }
async function aplicarResultado(f, url, cands, rel, reps){ f.limpa = url; f.cands = cands || {}; f.rel = rel || {}; f.reps = reps || f.reps || []; f.escolhido = (rel || {}).escolhido;
  f.imgLimpa = await carregarImg(url); const cc = f.cands[f.escolhido]; f.imgConf = cc ? await carregarImg(cc.conf) : null;
  if (f.imgLimpa && (f.imgLimpa.naturalWidth !== f.w)) { f.escala = f.imgLimpa.naturalWidth / f.w; }
  if (f.imgLimpa && f.imgLimpa.naturalWidth === f.w) f.escala = 1;
  f.estado = (rel && rel.revisar && rel.revisar.length) ? 'rev' : 'ok'; S.ver = 'depois'; marcarVer(); painelRes(); desenharGal(); desenhar(); }

async function acabamento(){ const f=F(); if(!f || !f.limpa)return aviso('Execute a primeira restauração.');
  const box=$('[data-b=acabamento]',A); box.hidden=false; box.textContent='Gerando prévias…'; carga(true);
  try{
    const modo=$('[data-a=acabamento_modo]',A).value;
    const j=await api('acabamento',{idx:f.idx,modo,marcas:f.defeito ? f.defeito.toDataURL('image/png') : '',proteger:f.prot.toDataURL('image/png')});
    if(F()!==f){box.hidden=true;return;}
    box.replaceChildren();
    const nomes={plano:'Superfície lisa',lados:'Continuidade de linhas',lados_liso:'Interpolação direcional',entorno:'Preenchimento pelo entorno'};
    const original=document.createElement('button'); original.textContent='Ver primeira etapa';original.onclick=()=>window.open(j.base,'_blank');box.append(original);
    if(!Object.keys(j.candidatos).length){const p=document.createElement('p');p.textContent='Nenhuma prévia alterou a região. A primeira etapa foi preservada.';box.append(p);await qualidade();}
    for(const [variante,v] of Object.entries(j.candidatos)){
      const row=document.createElement('div');row.style.cssText='display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0';
      const img=document.createElement('img');img.src=v.img;img.alt=nomes[variante]||variante;img.style.cssText='width:96px;max-height:70px;object-fit:contain;cursor:zoom-in';img.onclick=()=>window.open(v.img,'_blank');
      const bt=document.createElement('button');bt.textContent='Aceitar '+(nomes[variante]||variante);bt.onclick=async()=>{
        if(F()!==f)return aviso('Selecione novamente a foto.');
        carga(true);try{
          const x=await api('aceitar_acabamento',{idx:f.idx,variante,base_sha:j.base_sha,sha:v.sha});
          await aplicarResultado(f,x.resultado,{}, {escolhido:'acabamento',revisar:['Acabamento escolhido manualmente; confira a qualidade']},[]);
          box.hidden=true;aviso('Segunda receita aplicada. Primeira etapa guardada no histórico.'); await qualidade();
        }catch(e){aviso(e.message,true)}finally{carga(false)}
      };row.append(img,bt);box.append(row);
    }
  }catch(e){box.textContent=e.message;aviso(e.message,true)}finally{carga(false)}
}
async function qualidade(){const f=F(),modo=$('[data-a=qualidade_modo]',A).value,direto=['realce_detalhes','cinema_float32','cinema_neon','geometria_evidenciada'].includes(modo);if(!f || (!f.limpa && !direto))return aviso('Execute a restauração primeiro, ou escolha um tratamento direto.');
  const box=$('[data-b=qualidade]',A);box.hidden=false;box.textContent='Gerando qualidade final…';carga(true);
  try{
    const fator=direto?1:Number($('[data-a=qualidade_fator]',A).value);
    const j=await api('qualidade',{idx:f.idx,fator,modo,intensidade:['cinema_float32','cinema_neon','geometria_evidenciada'].includes(modo)?Number($('[data-a=qualidade_cinema]',A).value):null,proteger:f.prot.toDataURL('image/png')});
    if(F()!==f){box.hidden=true;return;}
    box.replaceChildren();
    const p=document.createElement('p');p.textContent=j.info.largura+' × '+j.info.altura+' · '+(j.info.modo==='realce_detalhes'?j.info.pixels_realce_detalhes+' pixels realçados. Sem ampliação ou reconstrução óptica.':['cinema_float32','cinema_neon'].includes(j.info.modo)?j.info.pixels_cinema+' pixels tratados. Estética float32, sem reconstrução óptica.':j.info.modo==='geometria_evidenciada'?j.info.linhas_aceitas+' linhas e '+j.info.cantos+' cantos tratados; '+j.info.pixels_geometria+' pixels. Sem recriação de textura.':j.info.pixels_isolados_corrigidos+' pixels isolados corrigidos. Ampliação interpolada.');box.append(p);
    for(const [nome,url] of [['Etapa anterior',j.base],['Prévia final',j.previa]]){
      const b=document.createElement('button');b.textContent=nome;b.onclick=()=>window.open(url,'_blank');box.append(b);
    }
    const b=document.createElement('button');b.textContent='Aceitar qualidade final';b.onclick=async()=>{
      if(F()!==f)return aviso('Selecione novamente a foto.');
      carga(true);try{
        const x=await api('aceitar_qualidade',{idx:f.idx,base_sha:j.base_sha,sha:j.sha});
        await aplicarResultado(f,x.resultado,{}, {escolhido:'qualidade',revisar:['Confira a qualidade final em tamanho integral']},[]);
        box.hidden=true;if(direto){aviso('Tratamento aplicado. Original preservado.');}else{aviso('Terceira receita aplicada. Etapa anterior guardada no histórico.');await residual();}
      }catch(e){aviso(e.message,true)}finally{carga(false)}
    };box.append(b);
  }catch(e){box.textContent=e.message;aviso(e.message,true)}finally{carga(false)}
}
async function residual(){const f=F();if(!f || !f.limpa)return aviso('Execute as etapas anteriores.');
  const box=$('[data-b=residual]',A);box.hidden=false;box.textContent='Gerando acabamento residual…';carga(true);
  try{
    const j=await api('residual',{idx:f.idx,modo:$('[data-a=residual_modo]',A).value,proteger:f.prot.toDataURL('image/png')});
    if(F()!==f){box.hidden=true;return;}
    box.replaceChildren();
    const p=document.createElement('p');p.textContent=j.info.pixels_alterados+' pixels alterados; '+(j.info.pixels_recusados||0)+' rejeitados pela validação independente; '+(j.info.componentes_curvas||0)+' regiões com referência curva. Alteração não comprova melhora.';box.append(p);
    for(const [nome,url] of [['Antes',j.base],['Depois',j.previa]]){
      const b=document.createElement('button');b.textContent=nome;b.onclick=()=>window.open(url,'_blank');box.append(b);
    }
    if(j.info.pixels_alterados){
      const b=document.createElement('button');b.textContent='Aceitar quarta receita';b.onclick=async()=>{
        if(F()!==f)return aviso('Selecione novamente a foto.');
        carga(true);try{
          const x=await api('aceitar_residual',{idx:f.idx,base_sha:j.base_sha,sha:j.sha});
          await aplicarResultado(f,x.resultado,{}, {escolhido:'residual',revisar:['Confira a qualidade final']},[]);
          box.hidden=true;aviso('Quarta receita aplicada; terceira etapa guardada no histórico.');
        }catch(e){aviso(e.message,true)}finally{carga(false)}
      };box.append(b);
    }
  }catch(e){box.textContent=e.message;aviso(e.message,true)}finally{carga(false)}
}
async function historicoResultados(){ const f=F(); if(!f) return aviso('Selecione uma foto.');
  const box=$('[data-b=historico]',A); box.hidden=false; box.textContent='Carregando…'; carga(true);
  try { const j=await api('historico_resultados',{idx:f.idx});
    if(F()!==f){box.hidden=true;return;}
    box.replaceChildren();
    if(!j.versoes.length){box.textContent='Ainda não há versões anteriores.';return;}
    for(const v of j.versoes){
      const row=document.createElement('div');row.style.cssText='display:flex;align-items:center;gap:8px;margin:8px 0';
      const img=document.createElement('img');img.src=v.img;img.alt='Prévia de versão anterior';img.style.cssText='width:96px;max-height:70px;object-fit:contain;cursor:zoom-in';img.onclick=()=>window.open(v.img,'_blank');
      const bt=document.createElement('button');bt.textContent='Recuperar '+v.sha.slice(0,8);bt.onclick=async()=>{
        if(F()!==f)return aviso('Selecione novamente a foto.');
        carga(true);try{
          const x=await api('restaurar_versao',{idx:f.idx,sha:v.sha});
          await aplicarResultado(f,x.resultado,{}, {escolhido:'historico',revisar:['Versão recuperada; qualidade a conferir']},[]);
          box.hidden=true;aviso('Versão recuperada. O resultado substituído também está no histórico.');
        }catch(e){aviso(e.message,true)}finally{carga(false)}
      };row.append(img,bt);box.append(row);
    }
  }catch(e){box.textContent=e.message;aviso(e.message,true)}finally{carga(false)}
}
function painelRes(){ const f = F(), r = $('[data-b=rem] .res', A), cb = $('[data-b=cands]', A);
  ['baixar', 'usar', 'aumentar'].forEach(a => $(`[data-a=${a}]`, A).disabled = !(f && f.limpa));
  if (!f || !f.rel || !f.rel.escolhido) { r.innerHTML = ''; cb.hidden = true; return; }
  const c = f.rel.confianca || {}, pc = v => Math.round((v || 0) * 100);
  r.innerHTML = `<div style="margin-top:8px">Escolhido: <b>${esc(NOMES[f.escolhido] || f.escolhido)}</b>${f.rel.aprendeu ? '' : ' <span class="dica">(seletor ainda sem treino)</span>'}</div>
    <div class="barra"><i style="width:${pc(c.recuperado)}%;background:#3cc85a"></i><i style="width:${pc(c.estimado)}%;background:#f0c828"></i><i style="width:${pc(c.inventado)}%;background:#e63c3c"></i></div>
    <div class="leg"><span><b style="background:#3cc85a"></b>recuperado ${pc(c.recuperado)}%</span><span><b style="background:#f0c828"></b>estimado ${pc(c.estimado)}%</span><span><b style="background:#e63c3c"></b>inventado ${pc(c.inventado)}%</span></div>
    ${f.reps.length ? `<div class="dica" style="margin-top:4px">Identificou ${f.reps.length} regiões candidatas. Confira se ficaram resíduos:</div><div class="reps">${f.reps.map((x, i) => `<span data-rep="${i}">cópia ${i + 1}: <b>${x.pct != null ? x.pct : Math.round(x.nota * 100)}%</b> <i style="width:${Math.max(4, (x.pct != null ? x.pct : x.nota * 100) * 0.6)}px"></i>${x.cortada ? ' cortada na borda' : x.parcial ? ' parcial' : ' inteira'}</span>`).join('')}</div>` : ''}
    ${(f.rel.revisar || []).map(x => `<div class="aviso">⚠ ${esc(x)}: confira de perto.</div>`).join('')}
    ${painelReceita(f.rel.receita)}`;
  r.querySelectorAll('[data-rep]').forEach(sp => { sp.onmouseenter = () => { S.repLuz = +sp.dataset.rep; desenhar(); }; sp.onmouseleave = () => { S.repLuz = null; desenhar(); }; });
  cb.hidden = false; const ordem = (f.rel.ordem || Object.keys(f.cands)).concat(Object.keys(f.cands).filter(k => !(f.rel.ordem || []).includes(k)));
  $('.cands', cb).innerHTML = ordem.filter(k => f.cands[k]).map(k => `<div class="cand ${k === f.escolhido ? 'sel' : ''}" data-k="${k}" title="${esc(DESC[k] || f.cands[k].texto || '')}">
      <img src="${f.cands[k].img}" alt=""><div><b>${esc(NOMES[k] || (k.startsWith('receita~') ? 'Combinação nova ' + k.split('~')[1] : k))}</b><button data-ok="${k}" title="este ficou o melhor">👍</button><button data-ruim="${k}" title="este ficou ruim">👎</button></div></div>`).join('');
  cb.querySelectorAll('.cand').forEach(d => d.onclick = e => { if (e.target.closest('button')) return; trocar(d.dataset.k, false); });
  cb.querySelectorAll('[data-ok]').forEach(b => b.onclick = () => trocar(b.dataset.ok, true));
  cb.querySelectorAll('[data-ruim]').forEach(b => b.onclick = async () => { try { const j = await api('escolher', {idx: F().idx, motor: '', ensinar: true, recusados: [b.dataset.ruim]}); aviso(`Anotado: ${NOMES[b.dataset.ruim]} ficou ruim aqui (${j.experiencias} experiências).`); } catch (e) { aviso(e.message); } }); }
// (15/11) receita encadeada: o que ela fez, passo a passo, e a nota do juiz contra o jeito de sempre
function painelReceita(rc){ if (!rc) return ''; if (rc.erro) return `<div class="aviso">Receita encadeada falhou: ${esc(rc.erro)}</div>`;
  const num = v => v == null ? '—' : String(v).replace('.', ',');
  const passos = String(rc.texto || '').split(' → ').map((t, i) => `<li>${i + 1}. ${esc(t)}</li>`).join('');
  return `<div class="ma-rec" style="margin-top:8px;padding:7px 9px;border:1px solid #3d3785;border-radius:8px;background:#141236">
    <div><b>🧪 Receita encadeada</b> ${rc.ganhou ? '<span style="color:#5ee0a0">ganhou e foi usada</span>' : '<span class="dica">não ganhou: ficou o ' + esc(NOMES[rc.base] || rc.base) + '</span>'}</div>
    <ol style="margin:4px 0 4px 0;padding-left:4px;list-style:none">${passos}</ol>
    <div class="dica">Juiz: ${num(rc.nota)} dB na receita · ${num(rc.nota_base)} dB no ${esc(NOMES[rc.base] || rc.base)}${rc.juiz_treinado ? '' : ' (juiz ainda sem treino)'} · ${(rc.tentadas || []).length} receitas testadas em ${num(rc.segundos)} s · situação: ${esc(rc.situacao)}</div>
    ${rc.prova_juiz && !rc.ganhou ? `<div class="dica">O juiz ainda está aprendendo: acertou ${rc.prova_juiz.acerto == null ? '—' : Math.round(rc.prova_juiz.acerto * 100) + '%'} em ${rc.prova_juiz.n} cenários às cegas (precisa de 70% em 30). Até lá a receita fica como opção.</div>` : ''}
    <div class="dica">👍 ou 👎 no cartão "Receita encadeada" ensina esta ordem para fotos parecidas.</div></div>`; }
async function trocar(k, ensinar){ const f = F(); if(!f)return; carga(true);
  try { const j = await api('escolher', {idx: f.idx, motor: k, aumentar: S.aum, ensinar: !!ensinar, recusados: []});
    f.rel.escolhido = k; await aplicarResultado(f, j.resultado, f.cands, f.rel, f.reps);
    if (ensinar && j.aprendizado) aviso(`Aprovação registrada: ${NOMES[k] || k} (${j.experiencias} experiências guardadas).`); else aviso('Candidato selecionado para comparação. Nenhum voto registrado.'); }
  catch (e) { aviso(e.message); } finally { carga(false); } }

// (15/11) "tá errado": combinações novas (ordem + variáveis) para esta foto
async function outrasCombinacoes(){ const f = F(); if (!f || !f.limpa) return; carga(true); $('.carga', A).textContent = 'Montando combinações novas…';
  try { const j = await api('outras', {idx: f.idx, proteger: f.prot.toDataURL('image/png')});
    Object.keys(f.cands).filter(k => k.startsWith('receita~')).forEach(k => delete f.cands[k]);
    Object.assign(f.cands, j.candidatos); painelRes();
    const n = Object.keys(j.candidatos).length;
    aviso(n ? `${n} combinações novas. Dê 👍 na que ficou certa: ela vira receita e a oficina continua a partir dela.` : 'Não achei combinação melhor desta vez; a oficina segue tentando em segundo plano.'); }
  catch (e) { aviso('Outras combinações: ' + e.message); } finally { carga(false); $('.carga', A).textContent = 'Trabalhando…'; } }
function oficinaHtml(o){ if (!o) return ''; const v = o.variaveis || {};
  const jz = o.juiz || {};
  return `<div class="dica">Juiz às cegas: ${jz.n ? `acertou ${Math.round(jz.acerto * 100)}% em ${jz.n} cenários (ganho médio ${String(jz.ganho_medio).replace('.', ',')} dB; o melhor possível era ${String(jz.ganho_possivel).replace('.', ',')} dB)` : 'ainda sem cenários'} ${o.juiz_confiavel ? '· ✅ liberado para escolher' : '· ainda não escolhe sozinho'}</div><div class="dica">${o.ligada ? (o.rodando ? '🟢 trabalhando sozinha quando você não está usando' : '🟡 ligada, começa ao usar esta tela') : '⏸ pausada'} · ${o.cenarios} cenários · ${o.testes} receitas testadas · ${o.populacao} na população · ${o.promovidas} entraram no livro · ${v.unicas || '?'} variáveis no catálogo</div>
    <button data-of="${o.ligada ? 0 : 1}">${o.ligada ? '⏸ pausar a oficina' : '▶ ligar a oficina'}</button>
    <ul>${(o.melhores || []).map(r => `<li><code>${esc(r.receita)}</code> ${String(r.media_db).replace('.', ',')} dB em ${r.n} cenários</li>`).join('') || '<li class="dica">ainda medindo</li>'}</ul>
    ${(o.descobertas || []).length ? `<div class="dica">Últimas que entraram no livro:</div><ul>${o.descobertas.slice(-5).map(d => `<li>${esc(d.situacao)}: <code>${esc(d.receita)}</code> (+${String(d.ganho_db).replace('.', ',')} dB)</li>`).join('')}</ul>` : ''}`; }
async function ajustarVars(){ const f = F(); if (!f || !f.limpa) return; carga(true); $('.carga', A).textContent = 'Testando ajustes finos…';
  try { const j = await api('ajustar', {idx: f.idx, proteger: f.prot.toDataURL('image/png')});
    Object.assign(f.cands, j.candidatos); painelRes();
    aviso(`${Object.keys(j.candidatos).length} ajustes novos para "${j.situacao}". Dê 👍 no que ficou bom: vira receita para fotos parecidas.`); }
  catch (e) { aviso('Ajustes: ' + e.message); } finally { carga(false); $('.carga', A).textContent = 'Trabalhando…'; } }
function livroHtml(lv){ if (!lv) return '<div class="dica">—</div>'; const b = lv.busca || {};
  const geral = (lv.geral || []).map(r => `<li><code>${esc(r.receita)}</code> ${esc(r.texto)} · ${String(r.media_db).replace('.', ',')} dB em ${r.n} cenários</li>`).join('');
  const sits = Object.entries(lv.por_situacao || {}).map(([sit, rr]) => `<li><b>${esc(sit)}</b>: ${rr.map(r => `<code>${esc(r.receita)}</code> (+${String(r.ganho_db).replace('.', ',')} dB sobre o melhor motor sozinho)`).join(' · ')}</li>`).join('');
  const votos = Object.entries(lv.votos || {}).map(([sit, vv]) => Object.entries(vv).map(([k, n]) => `<li>${esc(sit)}: <code>${esc(k)}</code> 👍 ${n.bom} · 👎 ${n.ruim}</li>`).join('')).join('');
  return `<div class="dica">${b.cenarios ? `Busca de ${esc(b.quando)}: ${b.geracoes} gerações, ${b.cenarios} cenários, ${b.receitas_testadas} receitas testadas, juiz com ${b.exemplos_juiz} exemplos.` : 'Ainda sem busca: rode python testar_receitas_marca.py buscar 6 100'}</div>
    <ul>${geral || '<li class="dica">nenhuma ainda</li>'}</ul>${sits ? `<div class="dica">Por situação (só entra a que ganha do motor sozinho):</div><ul>${sits}</ul>` : ''}${votos ? `<div class="dica">Seus votos:</div><ul>${votos}</ul>` : ''}`; }
async function aprendizado(){ let j; try { j = await api('aprendizado', {}); } catch (e) { return aviso(e.message); }
  let box = $('.ma-apr', A); if (!box) { box = document.createElement('div'); box.className = 'ma-apr'; A.appendChild(box); }
  const c = j.curva_acerto || [], W = 240, H = 46;
  const svg = c.length > 1 ? `<svg width="${W}" height="${H}" style="background:#0d0b22;border-radius:6px"><polyline fill="none" stroke="#5ee0a0" stroke-width="2" points="${c.map((v, i) => `${(i / (c.length - 1)) * (W - 8) + 4},${H - 4 - v * (H - 8)}`).join(' ')}"/></svg>` : '<span class="dica">a curva aparece depois de 2 escolhas suas</span>';
  const pc = v => Math.round(v * 100) + '%';
  box.innerHTML = `<button class="x" data-x>✕</button><b>📈 Aprendizado da remoção de marca d'água</b>
    <div class="dica">Tudo fica guardado em aprendizado/ (nada é apagado). Arquivo legível: ${esc(j.arquivo)}</div>
    <h4>Evolução</h4><div>${j.experiencias} correções suas · seletor acerta ${c.length ? pc(c[c.length - 1]) : '—'} das suas escolhas sem ver a resposta</div>${svg}
    <div class="dica">Peso de cada motor pelas suas notas (👍 1 · sem marcar 0,5 · 👎 0,1): ${Object.entries(j.pesos || {}).map(([k, v]) => `${esc(NOMES[k] || k)} ${v.toFixed(2)}`).join(' · ') || '—'}</div>
    <h4>Regras (situação → motor que você aprovou)</h4><ul>${(j.regras || []).map(r => `<li>se <b>${esc(r.se)}</b> → ${esc(NOMES[r.entao] || r.entao)} (${r.vezes} de ${r.de})</li>`).join('') || '<li class="dica">ainda nenhuma: dê 👍 no melhor resultado</li>'}</ul>
    <h4>Receitas (ajustes finos por situação)</h4><ul>${Object.entries(j.receitas || {}).map(([sit, v]) => Object.entries(v).map(([k, n]) => `<li>${esc(sit)}: ${esc(NOMES['camada~' + k] || k)} 👍 ${n.bom} · 👎 ${n.ruim}</li>`).join('')).join('') || '<li class="dica">ainda nenhuma: use 👎 Tentar com ajustes</li>'}</ul>
    <h4>🛠 Oficina interna (ela mesma testa ordens e variáveis; só fica o que sobe)</h4><div class="ma-of">${oficinaHtml(j.oficina)}</div>
    <h4>🧪 Receitas encadeadas (livro do laboratório + seus votos)</h4>${livroHtml(j.livro)}
    <h4>Fórmulas</h4><ul>${(j.formulas || []).map(f => `<li><b>${esc(f.nome)}:</b> <code>${esc(f.formula)}</code>${f.obs ? ` <span class="dica">${esc(f.obs)}</span>` : ''}</li>`).join('')}</ul>`;
  box.querySelector('[data-x]').onclick = () => box.remove();
  const ligaOf = () => box.querySelectorAll('[data-of]').forEach(b => b.onclick = async () => { try { const o = await api('oficina', {ligar: b.dataset.of === '1'}); box.querySelector('.ma-of').innerHTML = oficinaHtml(o); ligaOf(); } catch (e) { aviso(e.message); } });
  ligaOf(); }

async function galeria(){ if(S.fotos.some(x=>x.r22))return aviso('Arquivos R22 não entram no processamento automático em galeria.',true); const f = F(); if (!f || !f.partes.length) return aviso('Escaneie a marca numa foto primeiro: ela serve de exemplo para as outras.');
  carga(true); $('.carga', A).textContent = `Limpando ${S.fotos.length} fotos…`;
  try { const j = await api('galeria', {idx: f.idx, proteger: f.prot.toDataURL('image/png'), aumentar: S.aum});
    let n = 0; for (const r of j.fotos) { const g = S.fotos.find(x => x.idx === r.idx); if (!g) continue;
      if (!r.achou) { g.estado = 'nao'; continue; } n++;
      await aplicarResultado(g, r.resultado, r.candidatos, {escolhido: r.escolhido, confianca: r.confianca, revisar: r.revisar, ordem: Object.keys(r.candidatos), aprendeu: true}, []); }
    const sem = j.fotos.filter(r => !r.achou).length;
    aviso(`Galeria: ${n} foto(s) limpas${sem ? `, ${sem} sem a marca encontrada (bolinha vermelha: pinte a marca nelas)` : ''}.`); }
  catch (e) { aviso('Galeria: ' + e.message); } finally { carga(false); $('.carga', A).textContent = 'Trabalhando…'; desenharGal(); painelRes(); desenhar(); } }

async function aumentar(){ const f = F(); if (!f || !f.limpa) return; carga(true);
  try { const j = await api('aumentar', {idx: f.idx, fator: 2, modo: $('[data-a=srmodo]', A).value}); f.limpa = j.resultado; f.imgLimpa = await carregarImg(j.resultado);
    aviso(`Resolução: ${j.w}×${j.h} px${j.rede ? ' (rede FSRCNN)' : ' (aumento clássico: arquivo do modelo não encontrado)'}.`); desenhar(); }
  catch (e) { aviso(e.message); } finally { carga(false); } }

function baixar(f){ const a = document.createElement('a'); a.href = f.limpa.split('?')[0]; a.download = (f.nome || 'foto').replace(/\.[^.]+$/, '') + '_limpa.png'; document.body.appendChild(a); a.click(); a.remove(); }
async function usar(){ const f = F(); if (!f || !f.limpa) return; const b = await (await fetch(f.limpa)).blob();
  const arq = new File([b], (f.nome || 'foto').replace(/\.[^.]+$/, '') + '_limpa.png', {type: 'image/png'}); fechar();
  if (window.lerArquivo) window.lerArquivo(arq); }

const r22Style=document.createElement('style');r22Style.textContent='#marca-area.r22-active .ma-lado .bloco:not([data-b=r22]){display:none}';document.head.appendChild(r22Style);
const R22 = key => A.querySelector('[data-r22="'+key+'"]');
function r22Sync(){ const f=F(),ok=!!(f&&f.r22); A.classList.toggle('r22-active',ok); R22('preview').disabled=!ok; R22('undo').disabled=!(ok&&f.r22Preview); R22('export').disabled=!(ok&&f.r22Preview); R22('links').replaceChildren(); R22('status').textContent=ok?(f.r22Preview?'Prévia estimada · '+f.r22Preview.receipt.quality.pixels+' pixels · fora da máscara intacto.':'Pinte a máscara com Marca e a área de veto com Proteger.'): 'Importe um arquivo autorizado pelo botão acima.'; }
R22('upload').onclick=()=>{if(!R22('auth').checked)return aviso('É necessária autorização explícita.',true);R22('file').click();};
R22('file').onchange=async()=>{const file=R22('file').files[0];if(!file||!R22('auth').checked)return; carga(true);try{const j=await api('r22-enviar',{autorizado:true,nome:file.name,imagem:await lerDataURL(file)});const im=await carregarImg(j.url);if(!im)throw Error('imagem não abriu');const f={idx:j.idx,nome:j.nome,url:j.url,img:im,w:j.w,h:j.h,pincel:novaMasc(j.w,j.h),prot:novaMasc(j.w,j.h),defeito:novaMasc(j.w,j.h),desl:[],partes:[],estado:'',r22:true};S.fotos.push(f);selecionar(S.fotos.length-1);$('.ma-ferr',A).hidden=false;$('.ma-vazio',A).hidden=true;}catch(e){aviso('R22: '+e.message,true);}finally{carga(false);R22('file').value='';}};
R22('preview').onclick=async()=>{const f=F();if(!f||!f.r22||!R22('auth').checked)return aviso('Selecione arquivo R22 autorizado.',true);R22('preview').disabled=true;carga(true);try{const j=await api('r22-preview',{autorizado:true,idx:f.idx,metodo:R22('method').value,mascara:f.pincel.toDataURL('image/png'),proteger:f.prot.toDataURL('image/png')});const im=await carregarImg(j.preview);if(!im)throw Error('prévia ilegível');f.r22Preview={image:im,receipt:j.receipt};if(F()===f){S.ver='depois';marcarVer();desenhar();r22Sync();}}catch(e){R22('status').textContent='Não gerado: '+e.message;aviso(e.message,true);}finally{carga(false);R22('preview').disabled=!(F()&&F().r22);}};
R22('undo').onclick=()=>{const f=F();if(!f||!f.r22)return;f.r22Preview=null;S.ver='antes';marcarVer();desenhar();r22Sync();};
R22('export').onclick=async()=>{const f=F();if(!f||!f.r22Preview||!R22('auth').checked)return;try{const j=await api('r22-export',{autorizado:true,idx:f.idx,id:f.r22Preview.receipt.id});if(F()!==f)return;const links=R22('links');links.replaceChildren();for(const [url,name,filename] of [[j.image,'Baixar nova PNG','restauro-r22.png'],[j.provenance,'Recibo JSON','restauro-r22.json'],[j.mask,'Máscara PNG','restauro-r22-mascara.png']]){const a=document.createElement('a');a.href=url;a.download=filename;a.textContent=name;a.style.display='block';links.appendChild(a);}R22('status').textContent='Exportação disponível em arquivo novo; original preservado.';}catch(e){aviso(e.message,true);}};

function marcarVer(){ A.querySelectorAll('[data-v]').forEach(b => b.classList.toggle('on', b.dataset.v === S.ver)); }
A.addEventListener('click', e => { const b = e.target.closest('[data-a],[data-t],[data-v]'); if (!b || b.tagName === 'SELECT' || b.tagName === 'INPUT' || b.tagName === 'LABEL') return;
  if (b.dataset.t) { S.ferr = b.dataset.t; A.querySelectorAll('[data-t]').forEach(x => x.classList.toggle('on', x === b)); if (S.ver !== 'antes') { S.ver = 'antes'; marcarVer(); desenhar(); } return; }
  if (b.dataset.v) { S.ver = b.dataset.v; marcarVer(); return desenhar(); }
  const a = b.dataset.a;
  if (a === 'acabamento') return acabamento();
  if (a === 'qualidade') return qualidade();
  if (a === 'residual') return residual();
  if (a === 'historico') return historicoResultados();
  if (a === 'ajustar') return ajustarVars(); if (a === 'outras') return outrasCombinacoes(); if (a === 'apr') return aprendizado();
  if (a === 'antigos') { e.preventDefault(); remover(true); return; }
  if (a === 'recomecar') { e.preventDefault(); const f = F(); if (f) { f.recomecar = true; aviso('Na próxima remoção esta foto começa do zero (o que foi removido antes não entra).'); } return; }
  if (a === 'fotos') inp.click(); else if (a === 'fechar') fechar(); else if (a === 'remover') remover(); else if (a === 'galeria') galeria();
  else if (a === 'baixar') baixar(F()); else if (a === 'baixartodas') S.fotos.filter(f => f.limpa).forEach((f, k) => setTimeout(() => baixar(f), k * 350));
  else if (a === 'usar') usar(); else if (a === 'aumentar') aumentar();
  else if (a === 'limpar') { const f = F(); if (!f) return; f.pincel.getContext('2d').clearRect(0, 0, f.w, f.h); f.desl = []; f.partes = []; f.imgCamada = null; painelScan(); desenhar(); } });
$('[data-a=ponta]', A).oninput = e => { S.ponta = +e.target.value; desenhar(); };
$('[data-a=qualidade_modo]',A).onchange=e=>{const f=$('[data-a=qualidade_fator]',A);f.disabled=['realce_detalhes','cinema_float32','cinema_neon','geometria_evidenciada'].includes(e.target.value);if(f.disabled)f.value='1';const i=$('[data-a=qualidade_cinema]',A);i.disabled=!['cinema_float32','cinema_neon','geometria_evidenciada'].includes(e.target.value);i.value=e.target.value==='geometria_evidenciada'?'1':'0.5';};
$('[data-a=aum]', A).onchange = e => { S.aum = +e.target.value; };
inp.onchange = () => { enviar([...inp.files]); inp.value = ''; };
let _sai = null;
['dragenter', 'dragover'].forEach(ev => addEventListener(ev, e => { if (A.hidden) return; e.preventDefault(); e.stopPropagation();
  if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy'; A.classList.add('soltando'); clearTimeout(_sai); _sai = setTimeout(() => A.classList.remove('soltando'), 400); }, true));
addEventListener('drop', async e => { if (A.hidden) return; e.preventDefault(); e.stopPropagation(); A.classList.remove('soltando');
  const its = await itensDoDrop(e.dataTransfer); if (!its.length) return aviso('Não veio nenhuma imagem nesse arraste. Tente arrastar o arquivo da pasta, ou use ＋ Fotos.', true); enviar(its); }, true);
addEventListener('paste', async e => { if (A.hidden || /INPUT|TEXTAREA/.test((e.target || {}).tagName || '')) return;
  const fs = [...(e.clipboardData.items || [])].filter(i => i.kind === 'file').map(i => i.getAsFile()).filter(Boolean);
  const u = (e.clipboardData.getData('text') || '').trim(); e.preventDefault(); e.stopPropagation();
  if (fs.length) enviar(fs.map((f, k) => f.name && f.name !== 'image.png' ? f : new File([f], `colada_${Date.now()}_${k}.png`, {type: f.type})));
  else if (/^https?:\/\/\S+$/.test(u)) enviar([u]); }, true);
addEventListener('keydown', e => { if (A.hidden || /INPUT|SELECT|TEXTAREA/.test((e.target || {}).tagName || '')) return;
  if (e.key === 'Escape') { e.stopPropagation(); if (window._maVoltar && window._maVoltar()) return; return fechar(); }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && window._maVoltar) { e.preventDefault(); e.stopPropagation(); window._maVoltar(); return; }
  if (e.key === ' ') { e.preventDefault(); e.stopPropagation(); if (!S.comparar) { S.comparar = true; desenhar(); } return; }
  const t = {b: 'pincel', e: 'borracha', p: 'proteger', d: 'defeito'}[e.key.toLowerCase()]; if (t) $(`[data-t=${t}]`, A).click();
  if (e.key === '[') { S.ponta = Math.max(2, S.ponta - 3); $('[data-a=ponta]', A).value = S.ponta; desenhar(); }
  if (e.key === ']') { S.ponta = Math.min(80, S.ponta + 3); $('[data-a=ponta]', A).value = S.ponta; desenhar(); } }, true);
addEventListener('keyup', e => { if (e.key === ' ' && S.comparar) { S.comparar = false; desenhar(); } });

// ======================= (13/11, Douglas) PASSO A PASSO DA MARCA D'ÁGUA =======================
// 0 · biblioteca: a logo desta foto já é conhecida? "É esta? Sim / Não"
// 1 · isole o símbolo inteiro (arraste um retângulo numa cópia completa): dá zoom ali
// 2 · a logo tem letras? escreva a palavra, ajuste o tamanho e arraste por cima das letras; depois pinte por cima da logo
// 3 · vira o carimbo · "Executar varredura inicial" só nessa área
// 4 · ajustar: marque com a caneta onde ficou diferente → "Tentar de novo"; nota bom / mais ou menos / ruim ensina
// 5 · OK → aplica na foto inteira → (opcional) em todas as fotos. Esc ou Ctrl+Z volta um passo.
(function () {
  const css = document.createElement('style');
  css.textContent = `#marca-area .ma-passo{position:absolute;left:12px;bottom:12px;z-index:25;width:min(380px,calc(100% - 24px));background:#17143aee;border:1px solid #6b5cff;border-radius:12px;padding:10px 12px;box-shadow:0 10px 30px #000a;font-size:13px;color:#e8e4ff}
    #marca-area .ma-passo h4{margin:0 0 4px;color:#ffd84d;font-size:14px}#marca-area .ma-passo .pp-n{color:#9f95ff;font-size:11.5px}
    #marca-area .ma-passo .pp-b{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}#marca-area .ma-passo button{padding:4px 10px;border-radius:7px;cursor:pointer}
    #marca-area .ma-passo button.prim{background:#6b5cff;color:#fff;border-color:#6b5cff}#marca-area .ma-passo input[type=text]{width:100%;padding:4px 6px;margin-top:6px}
    #marca-area .ma-passo .aviso2{margin-top:6px;padding:5px 7px;border:1px dashed #ffd84d88;border-radius:7px;color:#ffe9a8;font-size:12px}
    #marca-area .ma-passo .bib{display:flex;gap:8px;align-items:center;margin-top:6px}#marca-area .ma-passo .bib img{max-width:150px;max-height:70px;border-radius:6px;border:1px solid #4a43a0;background:#000}
    #marca-area .ma-passo .notas button{min-width:92px}
    #marca-area .ma-balao{position:absolute;left:50%;top:126px;transform:translateX(-50%);z-index:26;background:#2b2270f2;border:1px solid #ffd84d;color:#fff4c2;border-radius:14px;padding:8px 14px;font-size:14px;box-shadow:0 8px 24px #000a;max-width:min(560px,92%);text-align:center}#marca-area .ma-balao .bb{display:flex;gap:8px;justify-content:center;margin-top:6px}#marca-area .ma-balao button{padding:4px 12px;border-radius:8px;cursor:pointer}#marca-area .ma-balao .bs{font-size:11.5px;color:#cfc8ff;margin-top:4px}`;
  document.head.appendChild(css);
  const box = document.createElement('div'); box.className = 'ma-passo'; box.hidden = true; meio.appendChild(box);
  if (window.tornarArrastavel) window.tornarArrastavel(box, 'Passo a passo');
  const PP = S.pp = {passo: -1, rect: null, arr: null, texto: null, arrTexto: null, caneta: false, ultimaVar: null, bib: []};
/* ===== (27/11) BALÕES + MARCAÇÃO ACUMULATIVA + TREINO SOMADO (regras do Triângulo: PassosMarca) ===== */
// CIS: regras do passo a passo da marca d'água (tradução para o navegador do módulo passos_marca.py do modo desenvolver).
// Mesmas regras e mesmos casos de teste (testes/casos_especificacao.json). Diferença de propósito: etapa que não existe dá ERRO
// em proxima_etapa (o pedido pedia ValueError; a versão em Python devolvia "fim" e passou porque o exemplo não cobria isso).
(function (raiz) {
  "use strict";
  var BALOES = {
    identifique: "Identifique a marca d'água: pinte por cima dela.",
    removendo: "Removendo... aguarde.",
    avalie: "Avalie: ficou bom?",
    marque: "Há resquícios? Marque o que sobrou (a marcação anterior continua).",
    pincel: "Use o pincel mágico nos pontos que sobraram.",
    fim: "Pronto!"
  };
  function balao(etapa) {
    if (!Object.prototype.hasOwnProperty.call(BALOES, etapa)) throw new RangeError("etapa desconhecida: " + etapa);
    return BALOES[etapa];
  }
  function proxima_etapa(etapa, resposta, voltas) {
    if (etapa === "identifique") { if (resposta !== null && resposta !== undefined) throw new RangeError("identifique não tem resposta"); return "removendo"; }
    if (etapa === "removendo") return "avalie";
    if (etapa === "avalie") {
      if (resposta === "ficou_bom") return "fim";
      if (resposta === "tem_resquicio") return (Number(voltas) || 0) >= 3 ? "pincel" : "marque";
      throw new RangeError("resposta desconhecida: " + resposta);
    }
    if (etapa === "marque") return "removendo";
    if (etapa === "pincel") return "avalie";
    if (etapa === "fim") return "fim";
    throw new RangeError("etapa desconhecida: " + etapa);
  }
  function somar_marcacao(anterior, nova) {
    if (!Array.isArray(nova) || !nova.every(Array.isArray)) throw new RangeError("máscara inválida");
    if (anterior === null || anterior === undefined) return nova.map(function (l) { return l.slice(); });
    if (!Array.isArray(anterior) || anterior.length !== nova.length) throw new RangeError("tamanhos diferentes");
    return nova.map(function (l, i) {
      if (!Array.isArray(anterior[i]) || anterior[i].length !== l.length) throw new RangeError("tamanhos diferentes");
      return l.map(function (v, j) { return (v || anterior[i][j]) ? 1 : 0; });
    });
  }
  function area_marcada(m) { var n = 0; (m || []).forEach(function (l) { (l || []).forEach(function (v) { if (v === 1) n++; }); }); return n; }
  function somar_treino(treino, exemplo) {
    var t = treino ? {exemplos: (treino.exemplos || []).slice(), total: treino.total || 0} : {exemplos: [], total: 0};
    if (!exemplo || exemplo.id === undefined || exemplo.id === null) return t;
    if (t.exemplos.some(function (e) { return e && e.id === exemplo.id; })) return t;
    t.exemplos.push(exemplo); t.total += 1; return t;
  }
  var api = {balao: balao, proxima_etapa: proxima_etapa, somar_marcacao: somar_marcacao, area_marcada: area_marcada, somar_treino: somar_treino};
  if (typeof module !== "undefined" && module.exports) module.exports = api; else raiz.PassosMarca = api;
})(window);

  const ET = {etapa: null, voltas: 0, treino: (() => { try { return JSON.parse(localStorage.getItem('cis_treino_marca') || 'null'); } catch (e) { return null; } })()};
  const bal = document.createElement('div'); bal.className = 'ma-balao'; bal.hidden = true; meio.appendChild(bal);
  function etapa(e) { ET.etapa = e; if (!e) { bal.hidden = true; return; } bal.hidden = false; const n = ET.treino ? ET.treino.total : 0;
    bal.innerHTML = `<b>${esc(PassosMarca.balao(e))}</b>` +
      (e === 'avalie' ? `<div class="bb"><button data-bal="bom">👍 Ficou bom</button><button data-bal="resq">Há resquícios</button></div>` : '') +
      (e === 'marque' || e === 'pincel' ? `<div class="bs">Passe a caneta verde no que sobrou e clique em “Tentar de novo”. Em azul, o que você já marcou antes: continua valendo.</div>` : '') +
      (e === 'identifique' ? `<div class="bs">Siga o quadro do passo a passo embaixo.</div>` : '') +
      `<div class="bs">volta ${ET.voltas} · treino somado: ${n} resposta(s)</div>`;
    if (e === 'fim') setTimeout(() => { if (ET.etapa === 'fim') etapa(null); }, 2500); }
  function treinar(f, resposta) { ET.treino = PassosMarca.somar_treino(ET.treino, {id: (f.nome || 'foto') + '#' + f.idx + '#' + ET.voltas, foto: f.nome || String(f.idx), volta: ET.voltas, resposta, quando: new Date().toISOString()});
    try { localStorage.setItem('cis_treino_marca', JSON.stringify(ET.treino)); } catch (e) {} }
  function acumular(f) { if (!f.marcas || !temTinta(f.marcas)) return; f.marcasAcum = f.marcasAcum || novaMasc(f.w, f.h); f.marcasAcum.getContext('2d').drawImage(f.marcas, 0, 0); }
  function marcasJuntas(f) { if (!f.marcasAcum) return f.marcas; const c = novaMasc(f.w, f.h), g = c.getContext('2d'); g.drawImage(f.marcasAcum, 0, 0); if (f.marcas) g.drawImage(f.marcas, 0, 0); return c; }
  const proximaFerramenta = () => (PP.ordem || []).filter(v => !(PP.tentadas || []).includes(v))[0] || 'auto';
  bal.addEventListener('click', async e => { const b = e.target.closest('[data-bal]'); if (!b) return; const f = f_(); if (!f) return;
    try {
      if (b.dataset.bal === 'bom') { treinar(f, 'ficou_bom');
        if (PP.ultimaVar) { try { await api('nota', {idx: f.idx, variante: PP.ultimaVar, nota: 'bom', situacao: (f.carimbo && f.carimbo.cena) || ''}); } catch (er) {} }
        etapa(PassosMarca.proxima_etapa('avalie', 'ficou_bom', ET.voltas));
        const ok = box.querySelector('[data-pp=ok]') || box.querySelector('[data-pp=fim]'); if (ok) ok.click(); }
      else { treinar(f, 'tem_resquicio'); const prox = PassosMarca.proxima_etapa('avalie', 'tem_resquicio', ET.voltas);
        acumular(f); if (f.marcas) f.marcas.getContext('2d').clearRect(0, 0, f.w, f.h);
        if (PP.passo !== 4) ir(4); etapa(prox); desenhar(); }
    } catch (er) { aviso(er.message, true); } });
  window._maBaloes = {ET, etapa};

  const f_ = () => F();
  const zoomEm = r => { const R = meio.getBoundingClientRect(), [x, y, w, h] = r; S.zoom = Math.min(R.width / w, R.height / h) * 0.85; S.ox = (R.width - w * S.zoom) / 2 - x * S.zoom; S.oy = (R.height - h * S.zoom) / 2 - y * S.zoom; desenhar(); };
  const verTudo = () => { S.zoom = 0; ajustar(); };
  function ir(n) { PP.passo = n; PP.caneta = n === 4; mostrar(); desenhar(); }
  window._maVoltar = () => { if (PP.passo <= 0 || box.hidden) return false;
    if (PP.passo === 1 && PP.rect) { PP.rect = null; verTudo(); mostrar(); return true; }
    if (PP.passo === 2 && PP.texto) { PP.texto = null; mostrar(); desenhar(); return true; }
    const n = PP.passo - 1; if (n === 1) { PP.rect = null; verTudo(); } else if (PP.rect) zoomEm(PP.rect); ir(n); return true; };
  function mostrar() {
    const f = f_(); box.hidden = !f || PP.passo < 0; if (box.hidden) return; const n = PP.passo;
    const cab = (t) => `<div class="pp-n">Passo ${n} de 5 · Esc ou Ctrl+Z volta</div><h4>${t}</h4>`;
    if (n === 0) {
      box.innerHTML = cab('Esta logo já é conhecida?') + (PP.bib.length ? PP.bib.map(b => `<div class="bib"><img src="${b.logo}" alt=""><div>Achei <b>${b.copias}</b> cópia(s) dela nesta foto${b.escala !== 1 ? ` (tamanho ${Math.round(b.escala * 100)}%)` : ''}.<br>Esta imagem é igual à logo da sua foto?
        <div class="pp-b"><button class="prim" data-pp="bib-sim" data-id="${b.id}">Sim, é esta</button></div></div></div>`).join('') +
        `<div class="pp-b"><button data-pp="bib-nao">Não, é outra: fazer o carimbo</button></div>` : '<div>Procurando nas logos já guardadas…</div>');
    } else if (n === 1 && PP.reforco) {
      box.innerHTML = cab('Ficou alguma parte estranha?') + `<div>Arraste um retângulo em volta dela: dou zoom e você marca com a caneta o que está diferente (o carimbo já está pronto).</div>
        <div class="pp-b">${S.fotos.length > 1 ? '<button class="prim" data-pp="todas">Aplicar em todas as fotos</button>' : ''}<button data-pp="fim">Está tudo certo: fechar</button></div>`;
    } else if (n === 1) {
      box.innerHTML = cab('Isole o símbolo inteiro') + `<div>Ache na foto uma cópia da logo que esteja <b>completa</b> e arraste um retângulo em volta dela. Eu dou zoom ali.</div>
        ${PP.rect ? `<div class="pp-b"><button class="prim" data-pp="p2">Isso, seguir</button><button data-pp="refazer1">Marcar de novo</button></div>` : '<div class="aviso2">Clique e arraste na foto.</div>'}`;
    } else if (n === 2) {
      const t = PP.texto;
      box.innerHTML = cab('A logo tem letras?') + (PP.temLetras == null ? `<div class="pp-b"><button class="prim" data-pp="letras-sim">Sim</button><button data-pp="letras-nao">Não, só símbolo</button></div>` :
        (PP.temLetras ? `<div>Escreva exatamente a palavra da logo:</div><input type="text" data-pp="palavra" value="${t ? esc(t.str) : ''}" placeholder="ex.: Photopark">
          <label style="display:block;margin-top:6px">Tamanho da letra <input type="range" data-pp="tam" min="6" max="300" value="${t ? Math.round(t.px) : 40}"></label>
          <div class="dica">Clique e segure nas letras (em amarelo) e arraste para ficar exatamente por cima das letras da logo.</div>` : '') +
        `<div class="aviso2">Agora pinte por cima da logo (pincel 🖌 e borracha ⌫ embaixo). Procure deixar a sua linha cobrindo a logo o máximo possível, exatamente em cima dela.</div>
         <div class="pp-b"><button class="prim" data-pp="p3">Pronto: virar carimbo</button></div>`);
    } else if (n === 3) {
      const cb = f.carimbo;
      box.innerHTML = cab('Virou o carimbo') + (cb && !cb.erro ? `<div class="bib"><img src="${cb.logo}" alt=""><div>Achei essa logo em <b>${cb.copias}</b> lugar(es) da foto.</div></div>
        <div class="dica">${PP.rect ? 'Primeiro tiro só a cópia que você isolou, para ajustar com calma.' : 'Logo da biblioteca: tiro todas as cópias achadas nesta foto; depois você ajusta o que sobrou.'}</div>
        <div class="pp-b"><button class="prim" data-pp="varrer">${PP.rect ? 'Executar varredura inicial (só nesta foto, nesta área)' : 'Executar varredura (nesta foto inteira)'}</button></div>` :
        `<div class="aviso2">${cb && cb.erro ? esc(cb.erro) : 'Ainda não virou carimbo'}: pinte um pouco mais por cima da logo e tente de novo.</div><div class="pp-b"><button data-pp="voltar">Voltar</button></div>`);
    } else if (n === 4) {
      const v = PP.ultimaVar;
      box.innerHTML = cab('Hora de ajustar') + `<div>Compare (segure ESPAÇO para ver o antes). Onde ficou diferente, <b>passe a caneta</b> (verde) por cima e clique em “Tentar de novo”.</div>
        <div class="pp-b"><button class="prim" data-pp="tentar">Tentar de novo</button><button data-pp="limpar-caneta">Apagar caneta</button></div>
        ${v ? `<div style="margin-top:8px">Como ficou com <b>${esc(NOME_VAR[v] || v)}</b>?</div><div class="pp-b notas"><button data-pp="nota" data-n="bom">👍 Bom</button><button data-pp="nota" data-n="mais">😐 Mais ou menos</button><button data-pp="nota" data-n="ruim">👎 Ruim</button></div>` : ''}
        <div class="pp-b"><button class="prim" data-pp="ok" style="background:#2fae6b;border-color:#2fae6b">Ficou OK</button></div>`;
    } else if (n === 5) {
      box.innerHTML = cab('Aplicar no resto') + `<div>Agora faço a mesma sequência (já testada aqui) na foto inteira.</div>
        <div class="pp-b"><button class="prim" data-pp="foto-toda">Aplicar na foto inteira</button>${S.fotos.length > 1 ? '<button data-pp="todas">Aplicar em todas as fotos</button>' : ''}<button data-pp="fim">Fechar o passo a passo</button></div>
        <div class="dica" style="margin-top:6px">Se alguma outra parte ficar estranha: arraste um retângulo nela (passo 1) e faça o mesmo, ele junta o que aprendeu.</div>`;
    }
    const pal = box.querySelector('[data-pp=palavra]'); if (pal) pal.oninput = () => { const t = PP.texto || (PP.texto = novoTexto()); t.str = pal.value; desenhar(); };
    const tam = box.querySelector('[data-pp=tam]'); if (tam) tam.oninput = () => { const t = PP.texto || (PP.texto = novoTexto()); t.px = +tam.value; desenhar(); };
  }
  const NOME_VAR = {lados: 'reconstruir pelos lados (continua o padrão)', lados_liso: 'ligar as cores dos lados', entorno: 'preencher pelo entorno', plano: 'reconstruir iluminação em superfície lisa'};
  const novoTexto = () => { const r = PP.rect || [0, 0, f_().w, f_().h]; return {str: '', px: Math.max(8, r[3] * 0.35), x: r[0] + r[2] * 0.3, y: r[1] + r[3] * 0.7}; };
  async function iniciar() { const f = f_(); if (!f || f.r22 || f.limpa || f.carimbo) { box.hidden = true; PP.passo = -1; etapa(null); return; }
    PP.rect = null; PP.texto = null; PP.temLetras = null; PP.ultimaVar = null; PP.bib = []; PP.reforco = false; ir(0); ET.voltas = 0; etapa('identifique');
    try { const j = await api('biblioteca_procurar', {idx: f.idx}); PP.bib = j.achados || []; } catch (e) { PP.bib = []; }
    if (f_() !== f || PP.passo !== 0) return; if (!PP.bib.length) ir(1); else mostrar(); }
  // ---- cliques do painel
  box.addEventListener('click', async e => { const b = e.target.closest('[data-pp]'); if (!b) return; const a = b.dataset.pp, f = f_(); if (!f) return;
    try {
      if (a === 'bib-nao') ir(1);
      else if (a === 'bib-sim') { carga(true); const j = await api('biblioteca_usar', {idx: f.idx, id: b.dataset.id}); f.carimbo = j.carimbo; f.partes = []; f.imgCamada = await carregarImg(j.camada); f.bibId = b.dataset.id;
        painelScan(); $('[data-a=remover]', A).disabled = false; const c0 = j.carimbo; ir(3); aviso(`Usando a logo guardada: ${c0.copias} cópia(s) achada(s).`); }
      else if (a === 'refazer1') { PP.rect = null; verTudo(); mostrar(); }
      else if (a === 'p2') ir(2);
      else if (a === 'letras-sim') { PP.temLetras = true; PP.texto = PP.texto || novoTexto(); mostrar(); desenhar(); const i = box.querySelector('[data-pp=palavra]'); if (i) i.focus(); }
      else if (a === 'letras-nao') { PP.temLetras = false; PP.texto = null; mostrar(); }
      else if (a === 'p3') { if (PP.texto && PP.texto.str.trim()) gravarTexto(); carga(true); await escanear(); ir(3); }
      else if (a === 'voltar') window._maVoltar();
      else if (a === 'varrer') { etapa('removendo'); carga(true); await removerFoco(PP.rect); S.ver = 'depois'; marcarVer(); ir(4); ET.voltas++; etapa('avalie'); }
      else if (a === 'limpar-caneta') { if (f.marcas) f.marcas.getContext('2d').clearRect(0, 0, f.w, f.h); desenhar(); }
      else if (a === 'tentar') await tentar(ET.etapa === 'pincel' ? proximaFerramenta() : 'auto');
      else if (a === 'nota') { const n = b.dataset.n; await api('nota', {idx: f.idx, variante: PP.ultimaVar, nota: n, situacao: (f.carimbo && f.carimbo.cena) || ''});
        if (n === 'ruim') { const anterior = await api('desfazer_retoque', {idx: f.idx}); f.limpa = anterior.resultado; await recarregar(f); const prox = (PP.ordem || []).filter(v => v !== PP.ultimaVar && !(PP.tentadas || []).includes(v))[0];
          if (prox) { aviso('Anotado. Tentando outra ferramenta no mesmo lugar…'); await tentar(prox); } else { aviso('Anotado. Já tentei todas aqui: marque de novo com a caneta (mais justo ou mais largo) e tente outra vez.'); await recarregar(f); } }
        else { aviso(n === 'bom' ? 'Anotado: essa ferramenta sobe na lista.' : 'Anotado.'); guardarRetoque(f); PP.ultimaVar = null; acumular(f); if (f.marcas) f.marcas.getContext('2d').clearRect(0, 0, f.w, f.h); mostrar(); desenhar(); } }
      else if (a === 'ok') { if (PP.ultimaVar) { guardarRetoque(f); PP.ultimaVar = null; } try { await api('biblioteca_guardar', {idx: f.idx}); } catch (er) {} if (PP.reforco) { PP.rect = null; verTudo(); ir(1); } else ir(5); }
      else if (a === 'foto-toda') { etapa('removendo'); carga(true); await removerFoco(null);
        // (21/11) a foto inteira é refeita a partir da original: refaz por cima os retoques aprovados no passo 4 (antes eles se perdiam)
        for (const rt of (f.retoquesAceitos || [])) { $('.carga', A).textContent = 'Refazendo os seus ajustes do passo 4…';
          const jr = await api('retocar', {idx: f.idx, marcas: rt.marcas, proteger: f.prot.toDataURL('image/png'), variante: rt.variante}); if(jr.aceito) f.limpa = jr.resultado; }
        if ((f.retoquesAceitos || []).length) f.imgLimpa = await carregarImg(f.limpa);
        verTudo(); S.ver = 'depois'; marcarVer(); aviso('Pronto: a foto inteira foi limpa com o mesmo carimbo. Se algo ficou estranho, arraste um retângulo nele.'); PP.rect = null; ir(1); PP.reforco = true; mostrar(); ET.voltas++; etapa('avalie'); }
      else if (a === 'todas') { await todas(f); }
      else if (a === 'fim') { box.hidden = true; PP.passo = -1; if (ET.etapa !== 'fim') etapa(null); }
    } catch (er) { aviso(er.message, true); } finally { carga(false); } });
  async function removerFoco(rect) { const f = f_();
    const j = await api('remover', {motor: 'carimbo', idx: f.idx, proteger: f.prot.toDataURL('image/png'), defeito: '', repetir: true, aumentar: 0, foco: rect || null});
    await aplicarResultado(f, j.resultado, j.candidatos, j.relatorio, j.repeticoes); }
  function guardarRetoque(f) { if (!PP.ultimaVar || !f.marcas || !temTinta(f.marcas)) return;
    (f.retoquesAceitos = f.retoquesAceitos || []).push({marcas: f.marcas.toDataURL('image/png'), variante: PP.ultimaVar}); }
  async function recarregar(f) { f.limpa = f.limpa.split('?')[0] + '?t=' + Date.now(); f.imgLimpa = await carregarImg(f.limpa); desenhar(); }
  async function tentar(variante) { const f = f_(); if (!f.marcas || !temTinta(f.marcas)) return aviso('Passe a caneta verde onde ficou diferente.', true);
    etapa('removendo'); carga(true); try { const j = await api('retocar', {idx: f.idx, marcas: marcasJuntas(f).toDataURL('image/png'), proteger: f.prot.toDataURL('image/png'), variante});
      PP.ordem = j.ordem; PP.tentadas = variante === 'auto' ? [j.variante] : (PP.tentadas || []).concat(j.variante);
      if(j.aceito === false){ PP.ultimaVar = null; etapa('pincel'); aviso('Esta ferramenta não alterou a região. O resultado anterior foi mantido.'); return; }
      PP.ultimaVar = j.variante;
      f.limpa = j.resultado; f.imgLimpa = await carregarImg(j.resultado); S.ver = 'depois'; marcarVer(); mostrar(); desenhar(); ET.voltas++; etapa('avalie'); } finally { carga(false); } }
  const temTinta = c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; for (let i = 3; i < d.length; i += 4 * 7) if (d[i] > 20) return true; return false; };
  async function todas(f0) { let id = f0.bibId; if (!id) { const g = await api('biblioteca_guardar', {idx: f0.idx}); id = g.id; }
    let ok = 0; for (const f of S.fotos) { if (f === f0) continue; carga(true); $('.carga', A).textContent = `Foto ${ok + 1} de ${S.fotos.length - 1}…`;
      try { const j = await api('biblioteca_usar', {idx: f.idx, id}); f.carimbo = j.carimbo; const r = await api('remover', {motor: 'carimbo', idx: f.idx, proteger: f.prot.toDataURL('image/png'), defeito: '', repetir: true, aumentar: S.aum});
        await aplicarResultado(f, r.resultado, r.candidatos, r.relatorio, r.repeticoes); ok++; } catch (e) { aviso(`Foto ${f.nome}: ${e.message}`, true); } }
    carga(false); desenharGal(); aviso(`${ok} outra(s) foto(s) limpas com o mesmo carimbo. Abra cada uma: se algo ficou diferente, é o mesmo passo a passo nela.`); }
  function gravarTexto() { const f = f_(), t = PP.texto, c = f.pincel.getContext('2d'); c.save(); c.globalCompositeOperation = 'source-over';
    c.font = `bold ${t.px}px "Segoe UI", Arial, sans-serif`; c.fillStyle = c.strokeStyle = '#fff'; c.lineJoin = 'round'; c.lineWidth = Math.max(2, t.px * 0.18); c.strokeText(t.str, t.x, t.y); c.fillText(t.str, t.x, t.y); c.restore(); }
  // ---- desenho por cima (retângulo, texto, caneta)
  const desenharBase = desenhar;
  desenhar = function () { desenharBase(); const f = f_(); if (!f || PP.passo < 0) return; ctx.save(); ctx.setTransform(S.zoom, 0, 0, S.zoom, S.ox, S.oy);
    const r = PP.arr ? PP.arr.r : PP.rect; if (r && PP.passo >= 1) { ctx.lineWidth = 2 / S.zoom; ctx.setLineDash([6 / S.zoom, 4 / S.zoom]); ctx.strokeStyle = '#ffd84d'; ctx.strokeRect(r[0], r[1], r[2], r[3]); ctx.setLineDash([]); }
    if (PP.passo === 2 && PP.texto && PP.texto.str) { const t = PP.texto; ctx.font = `bold ${t.px}px "Segoe UI", Arial, sans-serif`; ctx.globalAlpha = 0.55; ctx.fillStyle = '#ffd84d'; ctx.fillText(t.str, t.x, t.y); ctx.globalAlpha = 1; ctx.lineWidth = 1 / S.zoom; ctx.strokeStyle = '#000'; ctx.strokeText(t.str, t.x, t.y); }
    if (f.marcasAcum && PP.passo === 4) { ctx.globalAlpha = 0.35; tingir(f.marcasAcum, '#5ab0ff'); ctx.globalAlpha = 1; }
    if (f.marcas && PP.passo === 4) { ctx.globalAlpha = 0.5; tingir(f.marcas, '#3bff7a'); ctx.globalAlpha = 1; }
    ctx.restore(); };
  const textoEm = p => { const t = PP.texto; if (!t || !t.str) return false; ctx.font = `bold ${t.px}px "Segoe UI", Arial, sans-serif`; const w = ctx.measureText(t.str).width;
    return p[0] >= t.x - 4 && p[0] <= t.x + w + 4 && p[1] >= t.y - t.px && p[1] <= t.y + t.px * 0.3; };
  cv.addEventListener('pointerdown', e => { if (PP.passo < 0 || box.hidden || e.button !== 0 || e.shiftKey) return; const f = f_(); if (!f) return; const p = ptImg(e);
    if (PP.passo === 1 && !PP.rect) { PP.arr = {p0: p, r: [p[0], p[1], 0, 0]}; }
    else if (PP.passo === 2 && textoEm(p)) { PP.arrTexto = {dx: p[0] - PP.texto.x, dy: p[1] - PP.texto.y}; }
    else if (PP.passo === 4) { f.marcas = f.marcas || novaMasc(f.w, f.h); PP.can = {u: p}; risco(p, p); }
    else return;
    e.stopImmediatePropagation(); e.preventDefault(); cv.setPointerCapture(e.pointerId); }, true);
  cv.addEventListener('pointermove', e => { if (!PP.arr && !PP.arrTexto && !PP.can) return; e.stopImmediatePropagation(); const p = ptImg(e);
    if (PP.arr) { const a = PP.arr.p0; PP.arr.r = [Math.min(a[0], p[0]), Math.min(a[1], p[1]), Math.abs(p[0] - a[0]), Math.abs(p[1] - a[1])]; }
    if (PP.arrTexto) { PP.texto.x = p[0] - PP.arrTexto.dx; PP.texto.y = p[1] - PP.arrTexto.dy; }
    if (PP.can) { risco(PP.can.u, p); PP.can.u = p; }
    desenhar(); }, true);
  cv.addEventListener('pointerup', e => { if (!PP.arr && !PP.arrTexto && !PP.can) return; e.stopImmediatePropagation();
    if (PP.arr) { const r = PP.arr.r; PP.arr = null; if (r[2] > 6 && r[3] > 6) { PP.rect = r.map(Math.round); zoomEm(PP.rect); if (PP.reforco) { S.ver = 'depois'; marcarVer(); PP.ultimaVar = null; return ir(4); } } mostrar(); }
    PP.arrTexto = null; PP.can = null; desenhar(); }, true);
  function risco(a, b) { const c = f_().marcas.getContext('2d'); c.strokeStyle = '#fff'; c.lineCap = c.lineJoin = 'round'; c.lineWidth = Math.max(3, S.ponta * 0.6); c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0] + 0.01, b[1]); c.stroke(); }
  // começa sozinho ao escolher uma foto ainda não limpa
  const selBase = selecionar;
  selecionar = function (k) { selBase(k); iniciar(); };
  window._maPassos = {iniciar, ir, PP};
  window._maConv = (x, y) => { const r = cv.getBoundingClientRect(); return [r.left + S.ox + x * S.zoom, r.top + S.oy + y * S.zoom]; };
})();
})();
