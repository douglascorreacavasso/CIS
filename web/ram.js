// (12/11, Douglas) ⏸ pausar o site do painel · 🧠 tabela de RAM · economia de RAM.
// Pausar: congela animações CSS, transições, vídeos e o requestAnimationFrame do site (fica parado até despausar,
// inclusive depois de recarregar). Economia de RAM: o desenho das marcações usa menos pixels e o site pausa sozinho
// enquanto você arrasta/pinta na imagem da esquerda (é o que mais trava).
(() => {
  const $ = s => document.querySelector(s);
  const CFG = (() => { try { return JSON.parse(localStorage.getItem('cis_ram') || '{}'); } catch (e) { return {}; } })();
  const salvar = () => { try { localStorage.setItem('cis_ram', JSON.stringify(CFG)); } catch (e) {} };
  let pausadoAuto = false;

  function docSite() { try { const f = $('#site'); return f && f.contentWindow && f.contentDocument ? [f.contentWindow, f.contentDocument] : [null, null]; } catch (e) { return [null, null]; } }

  function aplicarPausa() {
    const [w, d] = docSite(); if (!w || !d || !d.documentElement) return;
    const quer = !!CFG.pausado || pausadoAuto;
    let st = d.getElementById('cis-pausa');
    if (quer && !st) { st = d.createElement('style'); st.id = 'cis-pausa';
      st.textContent = '*,*::before,*::after{animation-play-state:paused!important;transition:none!important}'; (d.head || d.documentElement).appendChild(st); }
    if (!quer && st) st.remove();
    // requestAnimationFrame do site: segura os pedidos enquanto pausado e solta tudo ao despausar
    if (!w.__cisRaf) { const orig = w.requestAnimationFrame.bind(w), fila = [];
      w.__cisRaf = {orig, fila, pausado: false};
      w.requestAnimationFrame = cb => w.__cisRaf.pausado ? (fila.push(cb), -fila.length) : orig(cb); }
    w.__cisRaf.pausado = quer;
    if (!quer) { const f = w.__cisRaf.fila.splice(0); f.forEach(cb => w.__cisRaf.orig(cb)); }
    d.querySelectorAll('video,audio').forEach(v => { try { if (quer) { if (!v.paused) { v.dataset.cisTocava = '1'; v.pause(); } } else if (v.dataset.cisTocava) { delete v.dataset.cisTocava; v.play(); } } catch (e) {} });
    const b = $('#btn-pausar-site'); if (b) { b.textContent = quer ? '▶' : '⏸'; b.classList.toggle('prim', quer);
      b.title = quer ? 'continuar as animações do site' : 'pausar as animações do site (economiza processador e RAM enquanto você edita)'; }
  }
  window.pausarSite = v => { CFG.pausado = v === undefined ? !CFG.pausado : !!v; salvar(); aplicarPausa(); };

  // ---------- tabela de RAM (estimativa: imagem decodificada = largura × altura × 4 bytes)
  const MB = b => (b / 1048576).toFixed(1) + ' MB';
  function medir() {
    const linhas = [];
    const imgs = (d, onde) => d && d.querySelectorAll('img').forEach(i => { if (i.naturalWidth) linhas.push([onde, 'imagem', (i.getAttribute('src') || '').split('?')[0].split('/').pop().slice(0, 40) || i.id || '(sem nome)', i.naturalWidth + '×' + i.naturalHeight, i.naturalWidth * i.naturalHeight * 4]); });
    const cvs = (d, onde) => d && d.querySelectorAll('canvas').forEach(c => { if (c.width * c.height > 1) linhas.push([onde, 'canvas', c.id || c.className || '(canvas)', c.width + '×' + c.height, c.width * c.height * 4]); });
    imgs(document, 'editor'); cvs(document, 'editor');
    const [, d] = docSite(); imgs(d, 'site'); cvs(d, 'site');
    const css = d ? [...d.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e).backgroundImage; return s && s.startsWith('url('); }).length : 0;
    linhas.sort((a, b) => b[4] - a[4]);
    return {linhas, total: linhas.reduce((s, l) => s + l[4], 0), heap: performance.memory ? performance.memory.usedJSHeapSize : null, limite: performance.memory ? performance.memory.jsHeapSizeLimit : null, fundosCss: css};
  }
  function tabela() {
    let p = $('#ram-painel');
    if (p) { p.remove(); return; }
    p = document.createElement('div'); p.id = 'ram-painel';
    const pintar = () => { const m = medir(), vi = window.__visInfo;
      p.innerHTML = `<div class="rp-t"><b>🧠 Uso de RAM</b><button data-x="1" title="fechar">✕</button></div>
        <div class="rp-r">Imagens e canvas (estimado): <b>${MB(m.total)}</b>${m.heap ? ` · JavaScript: <b>${MB(m.heap)}</b> de ${MB(m.limite)}` : ''}${vi ? ` · marcações desenhando ${(vi.px / 1e6).toFixed(1)} Mpx (só a parte visível)` : ''}</div>
        <label class="rp-r"><input type="checkbox" id="ram-eco" ${CFG.economia ? 'checked' : ''}> Economia de RAM (marcações com menos pixels + site pausa sozinho enquanto você arrasta/pinta)</label>
        <table><tr><th>onde</th><th>o quê</th><th>nome</th><th>tamanho</th><th>RAM</th></tr>${m.linhas.slice(0, 40).map(l => `<tr><td>${l[0]}</td><td>${l[1]}</td><td>${l[2].replace(/</g, '&lt;')}</td><td>${l[3]}</td><td>${MB(l[4])}</td></tr>`).join('')}</table>
        ${m.linhas.length > 40 ? `<div class="rp-r">… e mais ${m.linhas.length - 40}</div>` : ''}<div class="rp-r" style="opacity:.7">Atualiza a cada 2 s enquanto está aberta.</div>`;
      p.querySelector('[data-x]').onclick = () => p.remove();
      p.querySelector('#ram-eco').onchange = e => { CFG.economia = e.target.checked; salvar(); window.__ramEco = CFG.economia; window.desenhar && window.desenhar(); }; };
    pintar(); document.body.appendChild(p);
    const t = setInterval(() => { if (!document.body.contains(p)) return clearInterval(t); if (!p.matches(':hover')) pintar(); }, 2000);
  }

  function montar() {
    const ref = $('#btn-recarregar-site'); if (!ref || $('#btn-pausar-site')) return;
    const b = document.createElement('button'); b.id = 'btn-pausar-site'; b.type = 'button'; b.className = 'ico'; b.onclick = () => window.pausarSite();
    const r = document.createElement('button'); r.id = 'btn-ram'; r.type = 'button'; r.className = 'ico'; r.textContent = '🧠'; r.title = 'tabela de uso de RAM e economia de RAM'; r.onclick = tabela;
    ref.parentNode.insertBefore(b, ref); ref.parentNode.insertBefore(r, ref);
    const f = $('#site'); if (f) f.addEventListener('load', () => { aplicarPausa(); });
    // economia: pausa o site enquanto você mexe na imagem da esquerda
    const sob = $('#sobre');
    if (sob) { sob.addEventListener('pointerdown', () => { if (CFG.economia && !CFG.pausado) { pausadoAuto = true; aplicarPausa(); } }, true);
      addEventListener('pointerup', () => { if (pausadoAuto) { pausadoAuto = false; aplicarPausa(); } }, true); }
    window.__ramEco = !!CFG.economia;
    const st = document.createElement('style'); st.textContent = `#ram-painel{position:fixed;right:16px;bottom:16px;z-index:9999;width:min(560px,calc(100vw - 32px));max-height:60vh;overflow:auto;
      background:#17122a;color:#eee;border:1px solid #b48aff55;border-radius:10px;padding:8px 10px;font-size:12px;box-shadow:0 8px 30px #000a}
      #ram-painel .rp-t{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px}#ram-painel .rp-r{margin:3px 0}
      #ram-painel table{width:100%;border-collapse:collapse;margin-top:4px}#ram-painel td,#ram-painel th{padding:2px 4px;border-bottom:1px solid #ffffff14;text-align:left;white-space:nowrap}
      #ram-painel td:nth-child(3){white-space:normal;word-break:break-all}`; document.head.appendChild(st);
    aplicarPausa();
  }
  // (12/11) sinal de vida para o servidor: fechou a janela do CIS = o servidor e a janela preta fecham juntos
  const vivo = s => { try { if (s) navigator.sendBeacon('/api/vivo?saindo=1'); else fetch('/api/vivo', {cache: 'no-store'}).catch(() => {}); } catch (e) {} };
  vivo(); setInterval(() => vivo(), 10000); addEventListener('pagehide', () => vivo(true));
  document.addEventListener('visibilitychange', () => { if (!document.hidden) vivo(); });
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', montar); else montar();
})();

// ===================== (17/11, doug) MOSTRADOR DE RAM no topo do site gerado + PESO do site (enxugar efeitos) =====================
// Sempre visível ao lado de "Site gerado / edição": quanto o site gerado pesa na RAM (imagens decodificadas + canvas +
// JavaScript) e quantas animações estão rodando. Clicando: escolher o peso — completo / médio / leve. Médio e leve
// enxugam AO VIVO (sem gerar de novo) e mostram quanto caiu; "gerar neste peso" grava no site (vale para exportar).
(() => {
  const $ = s => document.querySelector(s);
  const MB = b => (b / 1048576).toFixed(0) + ' MB';
  const PESOS = {
    completo: {nome: 'completo', desc: 'todos os efeitos, como você configurou'},
    medio: {nome: 'médio', desc: 'tira raios, brilhos pesados (desfoque/sombra de luz) e animações de fundo; botões e movimento das esferas ficam'},
    leve: {nome: 'leve', desc: 'site parado: sem animação, sem raios, sem 3D; só a imagem e os cliques (o mais leve possível)'},
  };
  let peso = (() => { try { return localStorage.getItem('cis_peso') || 'completo'; } catch (e) { return 'completo'; } })();
  const doc = () => { try { const f = $('#site'); return f && f.contentDocument; } catch (e) { return null; } };
  function medirSite() {
    const d = doc(); if (!d || !d.body) return null;
    let bytes = 0;
    d.querySelectorAll('img').forEach(i => { if (i.naturalWidth) bytes += i.naturalWidth * i.naturalHeight * 4; });
    d.querySelectorAll('canvas').forEach(c => { bytes += c.width * c.height * 4; });
    // fundos em CSS (url) contam como imagem: estimativa pelo tamanho na tela
    let fundos = 0;
    d.querySelectorAll('.palco, .el, body').forEach(e => { const s = getComputedStyle(e).backgroundImage; if (s && s.includes('url(')) { const r = e.getBoundingClientRect(); fundos += Math.max(1, r.width * r.height) * 4; } });
    let anim = 0; try { anim = d.getAnimations ? d.getAnimations().filter(a => a.playState === 'running').length : 0; } catch (e) {}
    let heap = null; try { const w = $('#site').contentWindow; heap = w.performance && w.performance.memory ? w.performance.memory.usedJSHeapSize : null; } catch (e) {}
    const total = bytes + fundos + (heap || 0);
    return {total, imagens: bytes + fundos, heap, anim};
  }
  function aplicarPeso() {
    const d = doc(); if (!d || !d.documentElement) return;
    let st = d.getElementById('cis-peso'); if (!st) { st = d.createElement('style'); st.id = 'cis-peso'; (d.head || d.documentElement).appendChild(st); }
    st.textContent = peso === 'leve'
      ? `*,*::before,*::after{animation:none!important;transition:none!important}.el *{filter:none!important}canvas{visibility:hidden!important}
         .raio,.relampago,[class*="raio"],[class*="relamp"],.pl-civ,.pl-luz,.particula,.fxo-aura,.fxo-borda{display:none!important}`
      : peso === 'medio'
        ? `.raio,.relampago,[class*="raio"],[class*="relamp"],.particula,.pl-civ{display:none!important}
           .el .mov{filter:none!important}.fxo-aura{display:none!important}.palco .el:not(.esfera):not(.botao):not(.so-clique) .mov{animation:none!important}`
        : '';
    // as regras do próprio site têm !important mais forte: usa a chave do site (anim-nenhuma) e pausa o resto
    if (d.body) { d.body.classList.toggle('anim-nenhuma', peso === 'leve'); }
    if (peso !== 'completo') st.textContent += peso === 'leve' ? '*,*::before,*::after{animation-play-state:paused!important}' : '.palco .el:not(.esfera):not(.botao):not(.so-clique) *{animation-play-state:paused!important}';
    d.querySelectorAll('canvas').forEach(c => { c.style.display = peso === 'leve' ? 'none' : ''; });
    // animações feitas por JavaScript (Web Animations): pausa no leve, volta no completo/médio
    try { (d.getAnimations ? d.getAnimations() : []).forEach(an => { if (peso === 'leve') { if (an.playState === 'running') { an.__cisPeso = 1; an.pause(); } } else if (an.__cisPeso) { an.__cisPeso = 0; an.play(); } }); } catch (e) {}
    const w = $('#site').contentWindow;
    try { if (w && w.__cisRaf) w.__cisRaf.pausado = peso === 'leve' || !!(JSON.parse(localStorage.getItem('cis_ram') || '{}').pausado); } catch (e) {}
  }
  function pintar() {
    const c = $('#ram-chip'); if (!c) return;
    const m = medirSite();
    if (!m) { c.innerHTML = '🧠 RAM: —'; c.className = ''; return; }
    const mb = m.total / 1048576;
    c.className = mb < 200 ? 'ok' : mb < 500 ? 'medio' : 'alto';
    c.innerHTML = `🧠 RAM <b>${MB(m.total)}</b> · ${m.anim} anim. · ${PESOS[peso].nome} ▾`;
    c.title = `Estimativa do que este site gerado pede de RAM ao renderizar: imagens e canvas ${MB(m.imagens)}${m.heap ? ' + JavaScript ' + MB(m.heap) : ''}. ` +
      'Clique para escolher um peso menor (menos efeitos, menos RAM).';
  }
  function menu() {
    let mm = $('#ram-menu'); if (mm) { mm.remove(); return; }
    mm = document.createElement('div'); mm.id = 'ram-menu';
    mm.innerHTML = `<div class="rm-t"><b>Peso do site</b><span style="flex:1"></span><button data-x title="fechar">✕</button></div>` +
      Object.entries(PESOS).map(([k, p]) => `<label class="rm-o"><input type="radio" name="cis-peso" value="${k}" ${k === peso ? 'checked' : ''}><span><b>${p.nome}</b><small>${p.desc}</small><em data-m="${k}"></em></span></label>`).join('') +
      `<div class="rm-l"><button data-a="gerar" title="grava este peso no site (o que for exportado já sai assim)">✓ gerar o site neste peso</button><button data-a="tabela" title="tabela detalhada: cada imagem e canvas">tabela</button></div>
       <small class="rm-d">Médio e leve mudam na hora a prévia (as animações caem já). A RAM das imagens e do 3D só cai de verdade depois de "gerar o site neste peso".</small>`;
    document.body.appendChild(mm);
    const r = $('#ram-chip').getBoundingClientRect(); mm.style.left = Math.min(innerWidth - 340, r.left) + 'px'; mm.style.top = (r.bottom + 6) + 'px';
    mm.querySelector('[data-x]').onclick = () => mm.remove();
    // quanto pesa cada nível: aplica, mede, volta
    const medidas = {}; const antes = peso;
    const medirNivel = async k => { peso = k; aplicarPeso(); await new Promise(rs => setTimeout(rs, 450)); const m = medirSite(); medidas[k] = m; const em = mm.querySelector(`[data-m="${k}"]`); if (em && m) em.textContent = `≈ ${MB(m.total)} · ${m.anim} animações`; };
    (async () => { for (const k of Object.keys(PESOS)) await medirNivel(k); peso = antes; aplicarPeso(); pintar(); })();
    mm.querySelectorAll('input[name="cis-peso"]').forEach(i => i.onchange = () => { peso = i.value; try { localStorage.setItem('cis_peso', peso); } catch (e) {} aplicarPeso(); setTimeout(pintar, 400);
      const o = $('#o-peso'); if (o) o.value = peso; });
    mm.querySelector('[data-a="gerar"]').onclick = () => { const o = $('#o-peso'); if (o) o.value = peso; mm.remove(); const b = $('#btn-regerar'); if (b) b.click(); else if (window.aviso) window.aviso('Clique em Atualizar para gerar neste peso.'); };
    mm.querySelector('[data-a="tabela"]').onclick = () => { const b = $('#btn-ram'); if (b) b.click(); };
  }
  function montarChip() {
    const tit = $('#dir .titulo'); if (!tit || $('#ram-chip')) return;
    const c = document.createElement('button'); c.type = 'button'; c.id = 'ram-chip'; c.onclick = menu;
    const ref = tit.querySelector('b'); ref.after(c);          // logo depois do título: sempre à vista
    if (!$('#o-peso')) { const o = document.createElement('input'); o.type = 'hidden'; o.id = 'o-peso'; o.value = peso; document.body.appendChild(o); }
    const st = document.createElement('style'); st.textContent = `
#dir>.titulo #selo-site{display:none}
#ram-chip{display:inline-flex;align-items:center;gap:4px;padding:3px 10px;border-radius:999px;font-size:12.5px;cursor:pointer;white-space:nowrap;
  background:#ffffff10;border:1px solid #ffffff2a;color:#e8e6ff;flex:none}
#ram-chip.ok{border-color:#7dd8a888;background:#7dd8a814}#ram-chip.medio{border-color:#e8c46a88;background:#e8c46a14}#ram-chip.alto{border-color:#e88a8a88;background:#e88a8a1a}
#ram-menu{position:fixed;z-index:9600;width:330px;background:#17143a;border:1px solid #8b7fe0;border-radius:12px;padding:8px 10px;color:#ece9ff;font-size:12.5px;box-shadow:0 10px 30px #000a}
#ram-menu .rm-t{display:flex;align-items:center;margin-bottom:6px}#ram-menu .rm-o{display:flex;gap:8px;align-items:flex-start;padding:5px;border-radius:8px;cursor:pointer}
#ram-menu .rm-o:hover{background:#ffffff0d}#ram-menu .rm-o span{display:flex;flex-direction:column;gap:2px}#ram-menu small{color:#c9c4ee}
#ram-menu em{font-style:normal;color:#9fe0c0;font-size:12px}#ram-menu .rm-l{display:flex;gap:6px;margin-top:6px}#ram-menu .rm-d{display:block;margin-top:4px}`;
    document.head.appendChild(st);
    const f = $('#site'); if (f) f.addEventListener('load', () => setTimeout(() => { aplicarPeso(); pintar(); }, 900));
    setInterval(() => { if (!document.hidden) pintar(); }, 3000);
    pintar();
  }
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', montarChip); else montarChip();
})();

// ===================== (17/11, doug) 🎨 VERSÃO EM OUTRA PALETA: "fazer versão modo claro; escolher a paleta" =====================
(() => {
  const $ = s => document.querySelector(s);
  function montar() {
    const chip = $('#ram-chip'); if (!chip || $('#btn-versao')) return setTimeout(montar, 800);
    const b = document.createElement('button'); b.type = 'button'; b.id = 'btn-versao'; b.textContent = '🎨 versão';
    b.title = 'Fazer uma versão desta página em outra paleta (modo claro, ou as cores de outra imagem). Usa os mesmos desenhos, só muda as cores, na resolução boa.';
    b.style.cssText = 'padding:3px 9px;border-radius:999px;font-size:12.5px;background:#ffffff10;border:1px solid #ffffff2a;color:#e8e6ff;cursor:pointer;flex:none';
    chip.after(b);
    b.onclick = () => {
      let m = $('#versao-menu'); if (m) { m.remove(); return; }
      m = document.createElement('div'); m.id = 'versao-menu';
      m.style.cssText = 'position:fixed;z-index:9600;width:300px;background:#17143a;border:1px solid #8b7fe0;border-radius:12px;padding:8px 10px;color:#ece9ff;font-size:12.5px;box-shadow:0 10px 30px #000a';
      m.innerHTML = `<div style="display:flex;align-items:center;margin-bottom:6px"><b>Versão desta página</b><span style="flex:1"></span><button data-x>✕</button></div>
        <button data-m="claro" style="display:block;width:100%;margin:4px 0;text-align:left">☀ Modo claro (fundo claro, letra escura, neon fica)</button>
        <button data-m="claro_ref" style="display:block;width:100%;margin:4px 0;text-align:left">☀ Modo claro com o tom de uma imagem…</button>
        <button data-m="paleta" style="display:block;width:100%;margin:4px 0;text-align:left">🎨 Cores de outra imagem…</button>
        <small style="display:block;margin-top:4px;color:#c9c4ee">Cria uma página nova ao lado desta, com os mesmos itens e efeitos. A original não muda.</small>
        <input type="file" accept="image/*" hidden>`;
      document.body.appendChild(m);
      const r = b.getBoundingClientRect(); m.style.left = Math.min(innerWidth - 310, r.left) + 'px'; m.style.top = (r.bottom + 6) + 'px';
      m.querySelector('[data-x]').onclick = () => m.remove();
      const fazer = async (modo, ref) => {
        if (!window.atual) return window.aviso && window.aviso('Abra uma página primeiro.', true);
        m.remove(); window.aviso && window.aviso('Fazendo a versão… (pode levar um minuto)');
        try {
          const j = await (await fetch('/api/versao_paleta', {method: 'POST', body: JSON.stringify({id: window.atual.id, modo, ref})})).json();
          if (j.erro) throw new Error(j.erro);
          window.aviso && window.aviso('Versão pronta: ' + j.id + '. Abrindo…');
          if (window.abrirTrabalho) await window.abrirTrabalho(j.id); else location.reload();
        } catch (e) { window.aviso && window.aviso('Não consegui fazer a versão: ' + e.message, true); } };
      const inp = m.querySelector('input[type=file]'); let modoArq = 'paleta';
      inp.onchange = () => { const f = inp.files[0]; if (!f) return; const fr = new FileReader(); fr.onload = () => fazer(modoArq, fr.result); fr.readAsDataURL(f); };
      m.querySelector('[data-m="claro"]').onclick = () => fazer('claro', null);
      m.querySelector('[data-m="claro_ref"]').onclick = () => { modoArq = 'claro'; inp.click(); };
      m.querySelector('[data-m="paleta"]').onclick = () => { modoArq = 'paleta'; inp.click(); };
    };
  }
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', montar); else montar();
})();
