# -*- coding: utf-8 -*-
"""COMPATIBILIDADE DO SITE (12/11, Douglas): o que roda num navegador e não em outro, e o que é "dinâmico".

Depois de montar a página, o gerador chama aplicar(pagina, pasta):
  1. CONSERTA sozinho o que dá: prefixos -webkit- (backdrop-filter, background-clip:text, mask, sticky, user-select,
     appearance), "inset" expandido em top/right/bottom/left, dvh/svh com fallback em vh, e um pequeno "kit" de JS
     (IntersectionObserver, ResizeObserver, requestIdleCallback, structuredClone, crypto.subtle fora de https,
     webkitAudioContext, matchMedia antigo, replaceAll/at/hasOwn) que só entra em ação se o navegador não tiver.
     Navegador antigo demais (Internet Explorer) ganha um aviso no topo em vez de uma página quebrada.
  2. AVISA o resto: recursos novos que não têm conserto automático, com a versão mínima de cada navegador.
  3. SITE DINÂMICO: aponta o que precisa de servidor ou de internet (fetch/API, formulário que envia, WebSocket,
     módulos, bibliotecas de CDN, iframes) e em qual forma de exportar cada coisa quebra.
O relatório vai para COMPATIBILIDADE.md (pasta do site) e compat.json; o resumo vai num comentário no <head>.
"""
import json
import os
import re

# recurso: (regex no CSS/JS, nome, versões mínimas (Chrome/Edge, Firefox, Safari), conserto automático?)
CSS_RECURSOS = [
    (r"backdrop-filter\s*:", "backdrop-filter (vidro fosco)", ("76", "103", "9 com -webkit- / 18"), "prefixo -webkit- acrescentado"),
    (r"background-clip\s*:\s*text", "background-clip: text (texto com degradê)", ("4 com -webkit- / 120", "49", "4 com -webkit-"), "prefixo -webkit- acrescentado"),
    (r"(?<![-\w])mask(-image)?\s*:", "mask / mask-image", ("4 com -webkit- / 120", "53", "15.4 (antes -webkit-)"), "prefixo -webkit- acrescentado"),
    (r"position\s*:\s*sticky", "position: sticky", ("56", "59", "13 (antes -webkit-)"), "-webkit-sticky acrescentado"),
    (r"(?<![-\w])inset\s*:", "inset (atalho de posição)", ("87", "66", "14.1"), "expandido em top/right/bottom/left"),
    (r"\d(dvh|svh|lvh|dvw|svw|lvw)\b", "unidades dvh/svh (altura real do celular)", ("108", "101", "15.4"), "fallback em vh/vw antes"),
    (r"aspect-ratio\s*:", "aspect-ratio", ("88", "89", "15"), None),
    (r"color-mix\(", "color-mix()", ("111", "113", "16.2"), None),
    (r":has\(", "seletor :has()", ("105", "121", "15.4"), None),
    (r"\d(cqw|cqh|cqi|cqmin|cqmax)\b|container-type\s*:", "container queries / cqw", ("105", "110", "16"), None),
    (r"conic-gradient\(", "conic-gradient()", ("69", "83", "12.1"), None),
    (r"@property\b", "@property (variáveis animáveis)", ("85", "128", "16.4"), None),
    (r"offset-path\s*:", "offset-path (movimento por caminho)", ("55", "72", "15.4"), None),
    (r"scroll-behavior\s*:\s*smooth", "scroll-behavior: smooth", ("61", "36", "15.4"), None),
    (r"text-wrap\s*:\s*(balance|pretty)", "text-wrap: balance/pretty", ("114", "121", "17.4"), None),
    (r"@layer\b", "@layer (camadas de CSS)", ("99", "97", "15.4"), None),
    (r"\{[^{}]*&[\s.:#\[]", "CSS aninhado (&)", ("120", "117", "17.2"), None),
    (r"(?<![-\w])(display\s*:\s*(inline-)?flex)[^}]*\bgap\s*:", "gap no flex", ("84", "63", "14.1"), None),
]
JS_RECURSOS = [
    (r"\bIntersectionObserver\b", "IntersectionObserver", ("51", "55", "12.1"), "kit: sem ele, tudo conta como visível"),
    (r"\bResizeObserver\b", "ResizeObserver", ("64", "69", "13.1"), "kit: sem ele, usa o resize da janela"),
    (r"\brequestIdleCallback\b", "requestIdleCallback", ("47", "55", "não tem (até 2024)"), "kit: troca por setTimeout"),
    (r"\bstructuredClone\b", "structuredClone", ("98", "94", "15.4"), "kit: cópia por JSON"),
    (r"crypto\.subtle", "crypto.subtle (senha com hash)", ("37 (só https/localhost)", "34 (só https)", "11 (só https)"), "kit: SHA-256 em JS fora de https"),
    (r"\bAudioContext\b", "AudioContext (som)", ("35", "25", "14.1 (antes webkitAudioContext)"), "kit: usa webkitAudioContext"),
    (r"\.replaceAll\(", "String.replaceAll", ("85", "77", "13.1"), "kit"),
    (r"\.at\(-?\d", "Array.at", ("92", "90", "15.4"), "kit"),
    (r"Object\.hasOwn\(", "Object.hasOwn", ("93", "92", "15.4"), "kit"),
    (r"\.animate\(\s*\[", "Web Animations (el.animate)", ("36", "48", "13.1"), None),
    (r"\?\.[\w\[(]|\?\?", "?. e ?? (JS moderno)", ("80", "74", "13.1"), None),
    (r"\bOffscreenCanvas\b", "OffscreenCanvas", ("69", "105", "16.4"), None),
    (r"getContext\(\s*['\"]webgl2?['\"]|THREE\.", "WebGL / 3D", ("9", "4", "8 (iPhone antigo pode ser lento)"), None),
    (r"navigator\.clipboard", "área de transferência", ("66 (só https)", "63", "13.1 (só https)"), None),
    (r"\bonpointer|pointerdown|pointermove", "Pointer Events (mouse/toque)", ("55", "59", "13"), None),
    (r"\bnavigator\.vibrate\b", "vibrar (celular)", ("32 Android", "não", "não"), None),
]
DINAMICO = [
    (r"\bfetch\(", "fetch() — busca dados de um servidor/API", "precisa de servidor (ou internet); aberto com 2 cliques (file://) o navegador bloqueia"),
    (r"\bXMLHttpRequest\b", "XMLHttpRequest — busca dados de um servidor", "precisa de servidor; em file:// é bloqueado"),
    (r"\bnew\s+WebSocket\(", "WebSocket — conversa em tempo real", "precisa de um servidor de WebSocket rodando"),
    (r"\bnew\s+EventSource\(", "EventSource — atualizações do servidor", "precisa de servidor"),
    (r"<form[^>]*\baction\s*=\s*['\"](?!#|javascript:)[^'\"]+", "formulário que ENVIA para outro endereço", "precisa do servidor que recebe (no CIS o formulário valida e mostra a mensagem, sem enviar)"),
    (r"<form[^>]*\bmethod\s*=\s*['\"]post", "formulário POST", "precisa de servidor que receba os dados"),
    (r"<script[^>]*type\s*=\s*['\"]module['\"]", "módulos JS (type=module)", "não abrem em file:// no Chrome/Edge; use a exportação em site (ZIP) e um servidor"),
    (r"\bserviceWorker\b", "service worker (offline/app)", "só funciona em https ou localhost"),
    (r"<script[^>]+src\s*=\s*['\"]https?://", "biblioteca de fora (CDN)", "precisa de internet para carregar; sem internet a parte que usa ela não funciona"),
    (r"<link[^>]+href\s*=\s*['\"]https?://[^'\"]+\.css", "estilo de fora (CDN/Google Fonts)", "precisa de internet; sem ela entra a fonte/estilo padrão"),
    (r"<iframe[^>]+src\s*=\s*['\"]https?://", "iframe de outro site", "o outro site pode bloquear ser mostrado dentro (X-Frame-Options)"),
    (r"\blocalStorage\b|\bindexedDB\b", "guarda dados no navegador", "fica só naquele navegador/aparelho; aba anônima apaga ao fechar"),
    (r"navigator\.geolocation|getUserMedia", "localização / câmera", "só em https e com permissão da pessoa"),
]

KIT_JS = r"""(function(w,d){'use strict';
if(!w.requestIdleCallback){w.requestIdleCallback=function(f){return setTimeout(function(){f({didTimeout:false,timeRemaining:function(){return 0}})},1)};w.cancelIdleCallback=clearTimeout;}
if(!w.structuredClone){w.structuredClone=function(o){return o===undefined?o:JSON.parse(JSON.stringify(o))};}
if(!String.prototype.replaceAll){String.prototype.replaceAll=function(a,b){return a instanceof RegExp?this.replace(a,b):this.split(a).join(typeof b==='function'?b(a):b)};}
if(!Array.prototype.at){Array.prototype.at=function(i){i=Math.trunc(i)||0;if(i<0)i+=this.length;return this[i]};}
if(!Object.hasOwn){Object.hasOwn=function(o,k){return Object.prototype.hasOwnProperty.call(o,k)};}
if(!w.AudioContext&&w.webkitAudioContext){w.AudioContext=w.webkitAudioContext;}
try{var mq=w.matchMedia&&w.matchMedia('(min-width:1px)');if(mq&&!mq.addEventListener&&mq.addListener){var P=Object.getPrototypeOf(mq);P.addEventListener=function(t,f){this.addListener(f)};P.removeEventListener=function(t,f){this.removeListener(f)};}}catch(e){}
if(!w.IntersectionObserver){w.IntersectionObserver=function(cb){var L=[],me=this;this.observe=function(el){L.push(el);setTimeout(function(){var r=el.getBoundingClientRect();cb([{target:el,isIntersecting:true,intersectionRatio:1,boundingClientRect:r,intersectionRect:r,rootBounds:null,time:Date.now()}],me)},30)};this.unobserve=function(el){L=L.filter(function(x){return x!==el})};this.disconnect=function(){L=[]};this.takeRecords=function(){return[]}};}
if(!w.ResizeObserver){w.ResizeObserver=function(cb){var L=[],me=this;function run(){cb(L.map(function(el){var r=el.getBoundingClientRect();return{target:el,contentRect:r}}),me)}w.addEventListener('resize',run);this.observe=function(el){L.push(el);setTimeout(run,30)};this.unobserve=function(el){L=L.filter(function(x){return x!==el})};this.disconnect=function(){L=[];w.removeEventListener('resize',run)}};}
// senha com hash fora de https (crypto.subtle só existe em https/localhost): SHA-256 em JS puro
if(!(w.crypto&&w.crypto.subtle)){var K=[1116352408,1899447441,3049323471,3921009573,961987163,1508970993,2453635748,2870763221,3624381080,310598401,607225278,1426881987,1925078388,2162078206,2614888103,3248222580,3835390401,4022224774,264347078,604807628,770255983,1249150122,1555081692,1996064986,2554220882,2821834349,2952996808,3210313671,3336571891,3584528711,113926993,338241895,666307205,773529912,1294757372,1396182291,1695183700,1986661051,2177026350,2456956037,2730485921,2820302411,3259730800,3345764771,3516065817,3600352804,4094571909,275423344,430227734,506948616,659060556,883997877,958139571,1322822218,1537002063,1747873779,1955562222,2024104815,2227730452,2361852424,2428436474,2756734187,3204031479,3329325298];
function sha(b){var H=[1779033703,3144134277,1013904242,2773480762,1359893119,2600822924,528734635,1541459225],n=b.length,m=new Uint8Array(((n+9+63)>>6)<<6);m.set(b);m[n]=128;var bits=n*8;for(var i=0;i<8;i++)m[m.length-1-i]=(bits/Math.pow(2,8*i))&255;var W=new Array(64);
for(var o=0;o<m.length;o+=64){for(i=0;i<16;i++)W[i]=(m[o+4*i]<<24)|(m[o+4*i+1]<<16)|(m[o+4*i+2]<<8)|m[o+4*i+3];for(i=16;i<64;i++){var x=W[i-15],y=W[i-2];W[i]=(W[i-16]+((x>>>7|x<<25)^(x>>>18|x<<14)^(x>>>3))+W[i-7]+((y>>>17|y<<15)^(y>>>19|y<<13)^(y>>>10)))|0}
var a=H[0],c=H[1],e=H[2],f=H[3],g=H[4],h=H[5],k=H[6],l=H[7];for(i=0;i<64;i++){var t1=(l+((g>>>6|g<<26)^(g>>>11|g<<21)^(g>>>25|g<<7))+((g&h)^(~g&k))+K[i]+W[i])|0,t2=(((a>>>2|a<<30)^(a>>>13|a<<19)^(a>>>22|a<<10))+((a&c)^(a&e)^(c&e)))|0;l=k;k=h;h=g;g=(f+t1)|0;f=e;e=c;c=a;a=(t1+t2)|0}
H[0]=(H[0]+a)|0;H[1]=(H[1]+c)|0;H[2]=(H[2]+e)|0;H[3]=(H[3]+f)|0;H[4]=(H[4]+g)|0;H[5]=(H[5]+h)|0;H[6]=(H[6]+k)|0;H[7]=(H[7]+l)|0}
var r=new Uint8Array(32);for(i=0;i<8;i++){r[4*i]=H[i]>>>24;r[4*i+1]=H[i]>>>16&255;r[4*i+2]=H[i]>>>8&255;r[4*i+3]=H[i]&255}return r.buffer}
if(!w.crypto){try{Object.defineProperty(w,'crypto',{configurable:true,value:{}})}catch(e){}}try{Object.defineProperty(w.crypto,'subtle',{configurable:true,value:{digest:function(alg,data){var u=data instanceof ArrayBuffer?new Uint8Array(data):new Uint8Array(data.buffer||data);return Promise.resolve(sha(u))}}})}catch(e){}}
d.documentElement.classList.add('js');try{if(!w.CSS||!CSS.supports('backdrop-filter','blur(2px)')&&!CSS.supports('-webkit-backdrop-filter','blur(2px)'))d.documentElement.classList.add('sem-blur')}catch(e){}
})(window,document);"""
AVISO_VELHO = """<script nomodule>(function(){if('noModule' in document.createElement('script'))return;var d=document.createElement('div');d.style.cssText='position:fixed;left:0;right:0;top:0;z-index:2147483647;padding:10px 14px;background:#2a1d00;color:#ffd77a;font:14px Arial;text-align:center';d.innerHTML='Seu navegador é antigo e pode não mostrar este site direito. Abra no Chrome, Edge, Firefox ou Safari atualizado.';(document.body||document.documentElement).appendChild(d)})();</script>"""
CSS_EXTRA = "\n/* (CIS) compatibilidade: sem vidro fosco, o painel fica mais opaco para o texto continuar legível */\nhtml.sem-blur .cc-cartao,html.sem-blur .cc-modal .cc-caixa{background-color:rgba(18,16,40,.92)!important}\n"


V = r"(?:url\([^)]*\)|\"[^\"]*\"|'[^']*'|[^;{}\"'])+"     # valor de CSS (url(data:...;base64) inteiro, sem cortar no ;)


def _prefixar_css(css):
    pref = lambda m: "-webkit-" + m.group(1).rstrip(";") + ";" + m.group(1)
    # -webkit- antes da propriedade sem prefixo (a com prefixo nunca casa, por causa do (?<![-\w]))
    css = re.sub(r"(?<![-\w])(backdrop-filter\s*:" + V + ";?)", pref, css)
    css = re.sub(r"(?<![-\w])(background-clip\s*:\s*text\s*;?)", lambda m: "-webkit-background-clip:text;" + m.group(1), css)
    css = re.sub(r"(?<![-\w])(mask(?:-image|-size|-position|-repeat|-mode)?\s*:" + V + ";?)", pref, css)
    css = re.sub(r"(?<![-\w])(position\s*:\s*sticky)", r"position:-webkit-sticky;\1", css)
    css = re.sub(r"(?<![-\w])(user-select\s*:" + V + ";?)", pref, css)
    # inset: 1 a 4 valores → top/right/bottom/left antes (navegadores sem "inset" usam esses)
    def inset(m):
        v = m.group(1).strip().replace("!important", "").split()
        if not 1 <= len(v) <= 4 or any("(" in x for x in v):
            return m.group(0)
        t, r_, b, l = (v * 4)[:1] * 4 if len(v) == 1 else (v[0], v[1], v[0], v[1]) if len(v) == 2 else (v[0], v[1], v[2], v[1]) if len(v) == 3 else v
        return "top:%s;right:%s;bottom:%s;left:%s;%s" % (t, r_, b, l, m.group(0))
    css = re.sub(r"(?<![-\w])inset\s*:\s*([^;{}]+)(?:;|(?=\}))", inset, css)
    # dvh/svh → vh antes
    css = re.sub(r"(?<![-\w])([a-z-]+)\s*:\s*([^;{}]*\d(?:d|s|l)v[hw][^;{}]*);",
                 lambda m: "%s:%s;%s:%s;" % (m.group(1), re.sub(r"(\d)(?:d|s|l)v([hw])", r"\1v\2", m.group(2)), m.group(1), m.group(2)), css)
    # o -webkit-webkit- que possa ter saído de prefixo duplo
    return css.replace("-webkit--webkit-", "-webkit-")


def _css_de(pagina):
    return "\n".join(re.findall(r"<style[^>]*>([\s\S]*?)</style>", pagina)) + "\n" + "\n".join(re.findall(r'style="([^"]*)"', pagina))


def _js_de(pagina):
    return "\n".join(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script>", pagina))


def analisar(pagina, pasta=None):
    css, js = _css_de(pagina), _js_de(pagina)
    if pasta:   # scripts próprios em assets/ (ex.: fx_objeto.js, esfera3d.js)
        for src in re.findall(r'<script[^>]+src="(assets/[^"]+\.js)"', pagina):
            p = os.path.join(pasta, src.replace("/", os.sep))
            if os.path.isfile(p):
                try:
                    js += "\n" + open(p, encoding="utf-8", errors="replace").read()
                except Exception:
                    pass
    rec = []
    for rx, nome, ver, fix in CSS_RECURSOS:
        if re.search(rx, css, re.I):
            rec.append(dict(nome=nome, tipo="css", chrome=ver[0], firefox=ver[1], safari=ver[2], corrigido=fix))
    for rx, nome, ver, fix in JS_RECURSOS:
        if re.search(rx, js):
            rec.append(dict(nome=nome, tipo="js", chrome=ver[0], firefox=ver[1], safari=ver[2], corrigido=fix))
    din = []
    for rx, nome, nota in DINAMICO:
        if re.search(rx, pagina if rx.startswith("<") else js, re.I):
            din.append(dict(nome=nome, nota=nota))
    return dict(recursos=rec, dinamico=din)


def relatorio_md(r):
    L = ["# Compatibilidade do site (gerado pelo CIS)", "",
         "Versões mínimas de cada navegador para cada recurso usado nesta página. **Corrigido** = o CIS já pôs o conserto ",
         "(prefixo, alternativa ou o kit de JS), então funciona também nos navegadores mais antigos. Sem conserto: nos ",
         "navegadores mais velhos que a versão da tabela essa parte aparece mais simples (sem o efeito), o resto da página funciona.", "",
         "| Recurso | Chrome / Edge | Firefox | Safari (Mac e iPhone) | Conserto |", "|---|---|---|---|---|"]
    for x in r["recursos"]:
        v = lambda t: t + "+" if re.fullmatch(r"[\d.]+", t) else t
        L.append("| %s | %s | %s | %s | %s |" % (x["nome"], v(x["chrome"]), v(x["firefox"]), v(x["safari"]), ("✓ " + x["corrigido"]) if x["corrigido"] else "aviso"))
    if not r["recursos"]:
        L.append("| (nenhum recurso novo) | | | | |")
    L += ["", "Samsung Internet acompanha o Chrome (≈ 2 versões atrás). Internet Explorer: a página mostra um aviso pedindo outro navegador.", "",
          "## Partes dinâmicas (precisam de servidor ou de internet)", ""]
    if r["dinamico"]:
        L += ["- **%s**: %s" % (x["nome"], x["nota"]) for x in r["dinamico"]]
    else:
        L.append("- Nenhuma: o site é estático e abre até com dois cliques no index.html.")
    L += ["", "## Formas de exportar", "",
          "- **site (ZIP)**: o melhor para publicar em qualquer hospedagem (GitHub Pages, Netlify, Hostinger...).",
          "- **arquivo único (.html)**: abre com dois cliques, mas o que estiver na lista de partes dinâmicas acima não funciona assim.", ""]
    return "\n".join(L)


def aplicar(pagina, pasta=None):
    """Conserta o que dá, injeta o kit e grava o relatório. Devolve a página nova."""
    try:
        pagina = re.sub(r"(<style[^>]*>)([\s\S]*?)(</style>)", lambda m: m.group(1) + _prefixar_css(m.group(2)) + m.group(3), pagina)
        pagina = re.sub(r'style="([^"]*)"', lambda m: 'style="%s"' % _prefixar_css(m.group(1)), pagina)
        if "</style>" in pagina:
            pagina = pagina.replace("</style>", CSS_EXTRA + "</style>", 1)
        r = analisar(pagina, pasta)          # antes do kit (o próprio kit não conta como recurso usado)
        kit = "<script>/* CIS: kit de compatibilidade (só age onde o navegador não tem o recurso) */\n" + KIT_JS + "</script>\n" + AVISO_VELHO + "\n"
        if "<head>" in pagina:
            m = re.search(r"<meta[^>]*charset[^>]*>", pagina)
            pagina = pagina[:m.end()] + "\n" + kit + pagina[m.end():] if m else pagina.replace("<head>", "<head>\n" + kit, 1)
        else:
            pagina = kit + pagina
        corr = [x["nome"] for x in r["recursos"] if x["corrigido"]]
        av = [x["nome"] for x in r["recursos"] if not x["corrigido"]]
        com = "<!-- CIS compatibilidade: corrigido: %s | aviso (versões novas): %s | dinâmico: %s. Detalhes em COMPATIBILIDADE.md -->" % (
            ", ".join(corr) or "nada", ", ".join(av) or "nada", ", ".join(x["nome"].split(" —")[0] for x in r["dinamico"]) or "nada")
        pagina = pagina.replace("<head>", "<head>\n" + com.replace("--", "–").replace("<!–", "<!--").replace("–>", "-->"), 1)
        if pasta:
            with open(os.path.join(pasta, "COMPATIBILIDADE.md"), "w", encoding="utf-8") as fh:
                fh.write(relatorio_md(r))
            with open(os.path.join(pasta, "compat.json"), "w", encoding="utf-8") as fh:
                json.dump(r, fh, ensure_ascii=False, indent=1)
    except Exception:
        import traceback
        traceback.print_exc()
    return pagina


if __name__ == "__main__":
    import sys
    p = sys.argv[1]
    t = open(p, encoding="utf-8").read()
    print(json.dumps(analisar(t, os.path.dirname(p)), ensure_ascii=False, indent=1))
