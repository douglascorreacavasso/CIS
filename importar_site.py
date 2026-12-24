# -*- coding: utf-8 -*-
"""Importar uma PASTA DE SITE (12/11, Douglas): o CIS abre o index.html num navegador sem janela, tira a foto da página
inteira (vira a imagem do trabalho) e MEDE os elementos de verdade (botões e links com texto e destino, campos de
formulário, títulos, imagens, menus). Depois a análise normal roda na foto e os itens medidos entram no lugar dos
detectados — no editor dá para mexer em tudo como em qualquer imagem.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

EXT_OK = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".ico",
          ".woff", ".woff2", ".ttf", ".otf", ".mp4", ".webm", ".mp3", ".txt", ".xml"}
LARG = 1440
ALT_MAX = 4200

MEDIR = r"""<script>(function(){ function go(){ try {
  const S = 'a,button,[role=button],[role=link],input,select,textarea,h1,h2,h3,h4,img,video,nav,form,label,p,li';
  const vis = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.display !== 'none' && s.visibility !== 'hidden' && +s.opacity > 0.05 && r.width > 6 && r.height > 6; };
  // Só lê o popup explicitamente associado ao botão; não executa cliques.
  const menu = (e, vistos=new Set(), nivel=0, limite={n:80}) => {
    if (nivel>3 || limite.n<=0) return [];
    const popup = e.getAttribute('aria-haspopup');
    if (!['true','menu'].includes(popup)) return [];
    const ids = (e.getAttribute('aria-controls') || '').trim().split(/\s+/);
    if (ids.length !== 1 || !ids[0]) return [];
    const alvo = document.getElementById(ids[0]);
    if (!alvo || alvo === e || alvo.contains(e) || vistos.has(alvo)) return [];
    const caminho = new Set(vistos); caminho.add(alvo);
    const seletor='a[href],button,[role=menuitem]';
    const todos=Array.from(alvo.querySelectorAll(seletor));
    // Evita repetir opções de um submenu aninhado no container pai.
    const subAlvos=todos.filter(q=>['true','menu'].includes(q.getAttribute('aria-haspopup'))).map(q=>document.getElementById(q.getAttribute('aria-controls')||'')).filter(q=>q && q!==alvo && alvo.contains(q));
    const diretos=todos.filter(q=>!subAlvos.some(a=>a.contains(q)) && !q.parentElement.closest(seletor));
    const saida=[];
    for(const q of diretos.slice(0,40)){
      if(limite.n<=0)break;
      limite.n--;
      const item={texto:(q.getAttribute('aria-label') || q.textContent || '').trim().slice(0,120),
        href:q.getAttribute('href') || '',desativado:q.matches(':disabled') || q.getAttribute('aria-disabled')==='true'};
      const filhos=menu(q,caminho,nivel+1,limite);
      if(filhos.length)item.filhos=filhos;
      saida.push(item);
    }
    return saida;
  };
  const L = []; document.querySelectorAll(S).forEach(e => { if (!vis(e)) return; const r = e.getBoundingClientRect();
    if (e.closest('a,button') && e.closest('a,button') !== e && !/^(IMG)$/.test(e.tagName)) return;
    const cs = getComputedStyle(e), tag = e.tagName.toLowerCase(), role = e.getAttribute('role') || '';
    // Não copiar valores digitados, selecionados ou pré-preenchidos para a análise.
    const control = /^(input|textarea|select)$/.test(tag);
    const tipo = e.getAttribute('type') || '';
    const labels = e.labels ? Array.from(e.labels).map(l=>l.innerText || l.textContent || '').join(' ') : '';
    const ref = (e.getAttribute('aria-labelledby') || '').trim().split(/\s+/).filter(Boolean).slice(0,8).map(id=>document.getElementById(id)).filter(Boolean).map(l=>l.innerText || l.textContent || '').join(' ');
    const rotulo = ref || e.getAttribute('aria-label') || labels || e.placeholder || '';
    const texto = control ? (rotulo || (/^(submit|button|reset)$/i.test(tipo) ? e.getAttribute('value') : '') || '') : (e.innerText || e.getAttribute('aria-label') || e.alt || '');
    // Opções declaradas/visíveis: só rótulos e estado estrutural, nunca value, selected ou dados digitados.
    const opcoes_campo = tag==='select' ? Array.from(e.options || []).filter(q=>!q.hidden && !(q.parentElement && q.parentElement.hidden) && q.getAttribute('aria-hidden')!=='true').slice(0,40).map(q=>({rotulo:(q.label || q.textContent || '').trim().slice(0,120),desativado:q.disabled===true || (q.parentElement && q.parentElement.tagName==='OPTGROUP' && q.parentElement.disabled===true)})) : [];
    L.push({tag, role, x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height, texto: texto.trim().slice(0, 120),
      href: e.getAttribute('href') || '', tipo, nome: e.getAttribute('name') || e.id || '', src: e.getAttribute('src') || '',
      rotulo_campo:control ? rotulo.trim().slice(0,120) : '', placeholder_campo:control ? (e.placeholder || '').trim().slice(0,120) : '', obrigatorio:control && e.required===true, somente_leitura:control && e.readOnly===true, multiplo:tag==='select' && e.multiple===true, opcoes_campo,
      cor: cs.color, fundo: cs.backgroundColor, fonte: cs.fontFamily.split(',')[0].replace(/["']/g, ''), tam: parseFloat(cs.fontSize) || 0, peso_fonte: cs.fontWeight, estilo_fonte: cs.fontStyle, espacamento_letra: cs.letterSpacing, altura_linha: cs.lineHeight, alinhamento: cs.textAlign, transformacao_texto: cs.textTransform, padding: cs.padding, espaco_flex: cs.columnGap, alinhamento_flex: cs.justifyContent, alinhamento_vertical: cs.alignItems, display: cs.display, quebra_texto: cs.whiteSpace, raio: cs.borderRadius, borda_largura: cs.borderWidth, borda_cor: cs.borderColor, borda_estilo: cs.borderStyle, sombra: cs.boxShadow, z: cs.zIndex, posicao: cs.position, cursor: cs.cursor, transicao: cs.transitionDuration, imagem_fundo: cs.backgroundImage, opacidade: cs.opacity, filtro_fundo: cs.backdropFilter, transformacao: cs.transform, animacao: cs.animationName, expandido: e.getAttribute('aria-expanded'), popup: e.getAttribute('aria-haspopup'), menu: menu(e), desativado: e.matches(':disabled') || e.getAttribute('aria-disabled')==='true'}); });
  const H = Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0);
  const o = document.createElement('script'); o.type = 'application/json'; o.id = 'cis-medidas';
  o.textContent = JSON.stringify({H, W: innerWidth, titulo: document.title, itens: L}).replace(/</g, '\\u003c'); document.body.appendChild(o);
 } catch (er) { document.title = 'CISERRO ' + er; } }
 function rolar(k){ const H = document.documentElement.scrollHeight; if (k * innerHeight < H && k < 12) { scrollTo(0, k * innerHeight); setTimeout(() => rolar(k + 1), 250); } else { scrollTo(0, 0); setTimeout(go, 500); } }
 if (document.readyState === 'complete') setTimeout(() => rolar(1), 600); else addEventListener('load', () => setTimeout(() => rolar(1), 600)); })();</script>"""


def salvar_arquivos(arquivos, destino):
    """arquivos: [{caminho, dados(base64 ou dataURL)}] → grava em destino mantendo as pastas (sem sair dela)."""
    os.makedirs(destino, exist_ok=True)
    n = 0
    vistos = set()
    for a in arquivos:
        rel = str(a.get("caminho") or "").replace("\\", "/")
        partes = rel.split("/")
        if any(p in ("", ".", "..") or ":" in p for p in partes):
            raise ValueError("Caminho de importação inválido: " + rel)
        if not partes or os.path.splitext(partes[-1])[1].lower() not in EXT_OK:
            continue
        if any(p.startswith(".") or p == "node_modules" for p in partes):
            continue
        alvo = os.path.join(destino, *partes)
        if not os.path.abspath(alvo).startswith(os.path.abspath(destino) + os.sep):
            continue
        chave = os.path.normcase(os.path.abspath(alvo))
        if chave in vistos:
            raise ValueError("Arquivo duplicado na importação: " + rel)
        vistos.add(chave)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        d = str(a.get("dados") or "")
        d = d.split(",", 1)[1] if d.startswith("data:") else d
        with open(alvo, "wb") as fh:
            fh.write(base64.b64decode(d))
        n += 1
    # se tudo veio dentro de uma pasta só (a pasta escolhida), ela vira a raiz
    return n


def achar_entrada(raiz):
    melhores = []
    for d, _subs, fs in os.walk(raiz):
        for f in fs:
            if f.lower().endswith((".html", ".htm")):
                prof = os.path.relpath(os.path.join(d, f), raiz).count(os.sep)
                melhores.append((0 if f.lower() in ("index.html", "index.htm") else 1, prof, os.path.join(d, f)))
    return sorted(melhores)[0][2] if melhores else None


def _com_medidor(entrada):
    """Cópia do html com o medidor no fim (na mesma pasta, para os caminhos relativos funcionarem)."""
    txt = open(entrada, encoding="utf-8", errors="replace").read()
    txt = re.sub(r"</body\s*>", lambda _: MEDIR + "</body>", txt, count=1, flags=re.I) if re.search(r"</body\s*>", txt, re.I) else txt + MEDIR
    fd, cop = tempfile.mkstemp(prefix="__cis_medir_", suffix=".html", dir=os.path.dirname(entrada))
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(txt)
    return cop


def _uri(p):
    return Path(p).resolve().as_uri()


def medir_e_fotografar(entrada, png):
    """Devolve (medidas, caminho da foto). Edge sem janela; se não tiver Edge, tenta o Playwright do Node."""
    cop = _com_medidor(entrada)
    try:
        import calibrar as CAL
        edge = CAL.EDGE if os.path.exists(CAL.EDGE) else None
    except Exception:
        edge = None
    perfil = tempfile.mkdtemp(prefix="cis_edge_")
    try:
        extra = ["--no-first-run", "--no-default-browser-check"] + (["--no-sandbox"] if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0 else [])
        if edge:
          try:
            r = subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + perfil, "--window-size=%d,900" % LARG] + extra + [
                                "--virtual-time-budget=12000", "--dump-dom", _uri(cop)], capture_output=True, timeout=90)
            dom = r.stdout.decode("utf-8", "replace")
            m = re.search(r'<script type="application/json" id="cis-medidas">(.*?)</script>', dom, re.S)
            med = json.loads(m.group(1)) if m else {"H": 900, "itens": []}
            H = int(min(ALT_MAX, max(600, med.get("H") or 900)))
            subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + perfil, "--window-size=%d,%d" % (LARG, H)] + extra + [
                            "--virtual-time-budget=8000", "--screenshot=" + png, _uri(entrada)], capture_output=True, timeout=90)
            med["H_foto"] = H
            if m and os.path.exists(png) and med.get("itens") is not None:
                # Repetir medidas com o tamanho final da captura (vh, sticky e media queries).
                r2 = subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + perfil, "--window-size=%d,%d" % (LARG, H)] + extra + [
                                    "--virtual-time-budget=12000", "--dump-dom", _uri(cop)], capture_output=True, timeout=90)
                m2 = re.search(r'<script type="application/json" id="cis-medidas">(.*?)</script>', r2.stdout.decode("utf-8", "replace"), re.S)
                if m2:
                    med = json.loads(m2.group(1))
                    med["H_foto"] = H
                    return med, png
          except Exception:
            pass                      # (12/11) navegador travou (Mac/Linux sem sandbox, perfil preso): tenta o Playwright
        js = os.path.join(perfil, "medir.js")
        with open(js, "w", encoding="utf-8") as fh:
            fh.write("""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:%d,height:900}});
await p.goto(%s);await p.waitForFunction(()=>document.getElementById('cis-medidas'),null,{timeout:20000});const t=await p.evaluate(()=>{const e=document.getElementById('cis-medidas');return e?e.textContent:null});
let m=t?JSON.parse(t):{H:900,itens:[]};const H=Math.min(%d,Math.max(600,m.H||900));await p.setViewportSize({width:%d,height:H});await p.goto(%s);
await p.waitForFunction(()=>document.getElementById('cis-medidas'),null,{timeout:20000});m=JSON.parse(await p.locator('#cis-medidas').textContent());m.H_foto=H;
await p.screenshot({path:%s});console.log(JSON.stringify(m));await b.close();})();""" % (LARG, json.dumps(_uri(cop)), ALT_MAX, LARG, json.dumps(_uri(cop)), json.dumps(png)))
        env = os.environ.copy()
        local_modules = os.path.join(os.path.dirname(os.path.abspath(__file__)), "node_modules")
        env["NODE_PATH"] = os.pathsep.join(filter(None, [local_modules, env.get("NODE_PATH")]))
        r = subprocess.run(["node", js], capture_output=True, timeout=180, env=env)
        if r.returncode or not r.stdout.strip():
            raise ValueError("Falha ao capturar o site. Instale Edge/Chrome ou Playwright com Chromium. " +
                             r.stderr.decode("utf-8", "replace")[-500:])
        med = json.loads(r.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
        return med, (png if os.path.exists(png) else None)
    finally:
        shutil.rmtree(perfil, ignore_errors=True)
        try:
            os.remove(cop)
        except OSError:
            pass


def elementos_medidos(med):
    """Medidas do navegador → elementos do CIS (caixas 0..1 da foto)."""
    W, H = float(med.get("W") or LARG), float(med.get("H_foto") or med.get("H") or 900)
    out, n = [], 0
    for it in med.get("itens") or []:
        x, y, w, h = it["x"] / W, it["y"] / H, it["w"] / W, it["h"] / H
        x1, y1 = min(1.0, x + w), min(1.0, y + h)
        x, y = max(0.0, x), max(0.0, y)
        w, h = x1 - x, y1 - y
        if w <= 0 or h <= 0:
            continue
        tg = it.get("tag")
        base = dict(caixa=[round(x, 5), round(y, 5), round(w, 5), round(h, 5)], manual=True, editado=True, do_site=True,
                    estilo_site={k: it.get(k) for k in ("cor", "fundo", "fonte", "tam", "peso_fonte", "estilo_fonte", "espacamento_letra", "altura_linha", "alinhamento", "transformacao_texto", "padding", "espaco_flex", "alinhamento_flex", "alinhamento_vertical", "display", "quebra_texto", "raio", "borda_largura", "borda_cor", "borda_estilo", "sombra", "z", "posicao", "cursor", "transicao", "imagem_fundo", "opacidade", "filtro_fundo", "transformacao", "animacao", "expandido", "popup")})
        if tg in ("a", "button") or it.get("role") in ("button", "link") or (tg == "input" and it.get("tipo") in ("submit", "button", "reset")):
            if not it.get("texto") and w * h < 1e-4:
                continue
            e = dict(base, tipo="botao", texto=it.get("texto") or "", link=it.get("href") or "")
            from menus_dom import itens
            menu = itens(it.get("menu"))
            if menu:
                e["menu_site"] = menu
            if it.get("desativado"):
                e["desativado_site"] = True
        elif tg in ("input", "select", "textarea"):
            from campos_dom import metadados
            e = dict(base, tipo="campo", texto=it.get("texto") or it.get("nome") or "", campo_tipo=it.get("tipo") or tg,
                     campo_dom=metadados(it))
        elif tg in ("h1", "h2", "h3", "h4"):
            e = dict(base, tipo="texto", texto=it.get("texto") or "", nivel=tg)
        elif tg in ("img", "video"):
            if w * h < 0.0004:
                continue
            e = dict(base, tipo="imagem", texto=it.get("texto") or "", src_site=it.get("src") or "")
        elif tg == "nav":
            e = dict(base, tipo="area", texto="menu")
        elif tg == "form":
            e = dict(base, tipo="painel", texto="formulário")
        else:
            continue
        n += 1
        e["id"] = "s%d" % n
        out.append(e)
    return out


def _iou(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    ix, iy = max(0, min(ax + aw, bx + bw) - max(ax, bx)), max(0, min(ay + ah, by + bh) - max(ay, by))
    i = ix * iy
    return i / max(1e-9, aw * ah + bw * bh - i)


def juntar(analise, medidos):
    """Os itens medidos no site mandam: o que o detector achou no mesmo lugar (botão/texto/campo) sai."""
    tipos_sub = {"botao", "botao_icone", "texto", "campo", "imagem", "painel", "area", "info", "cartao"}
    els = []
    for e in analise.get("elementos") or []:
        if e.get("tipo") in tipos_sub and e.get("caixa") and any(_iou(e["caixa"], m["caixa"]) > .3 for m in medidos):
            continue
        els.append(e)
    analise["elementos"] = els + medidos
    analise["site_importado"] = True
    return analise


def dinamico(raiz):
    """(12/11) O que o site importado tem de dinâmico (API, formulário que envia, WebSocket, CDN...) e de recurso novo."""
    try:
        import compat_site as CS
        txt = []
        for d, _s, fs in os.walk(raiz):
            for f in fs:
                if f.lower().endswith((".html", ".htm", ".js", ".mjs", ".css")) and not f.startswith("__cis"):
                    try:
                        with open(os.path.join(d, f), encoding="utf-8", errors="replace") as fh:
                            t = fh.read(2000000)
                        txt.append("<script>%s</script>" % t if f.lower().endswith((".js", ".mjs")) else "<style>%s</style>" % t if f.lower().endswith(".css") else t)
                    except Exception:
                        pass
        return CS.analisar("\n".join(txt))
    except Exception:
        return dict(recursos=[], dinamico=[])
