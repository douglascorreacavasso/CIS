# -*- coding: utf-8 -*-
"""(21/12, pedido do doug) ESPELHO DO SITE — o que o CIS aprendeu estudando o HTTrack Website Copier pelo RIP.

O baixar_site.py copia UMA página montada (Edge). Este módulo copia o SITE: segue os links até a profundidade
pedida, baixa páginas e recursos, troca os endereços por caminhos locais (navegação offline) e, na segunda vez,
só baixa o que mudou (ETag / Last-Modified → resposta 304).

Comportamentos reproduzidos do HTTrack (documentação, opções -r -a -d -S -D -n -R -C -A -%c -E -M -s e regras
+/-), com CÓDIGO PRÓPRIO: o HTTrack é GPL-3 e nada do código dele entra aqui.

Uso:
    import espelho_site as E
    rel = E.espelhar("https://exemplo.com/", r"E:\\saida\\exemplo", profundidade=2, regras="-*.zip -*/admin/*")

Limites padrão: 2.000 arquivos, 500 MB, 30 min, 1 pedido a cada 0,5 s (ou o Crawl-delay do robots.txt, se maior).
Respeita robots.txt. Não envia cookies, não faz login, não contorna bloqueio.
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

AGENTE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) CIS-Espelho/1.0"
PASTA_CACHE = ".cis_espelho"
_INVALIDOS = re.compile(r'[<>:"|?*\x00-\x1f]')

# ---------------------------------------------------------------- regras de varredura (+ / -), estilo HTTrack
class Regras:
    """'+*.png -*.zip -*/admin/*': curinga * casa qualquer trecho; a ÚLTIMA regra que casa decide.
    Sem regra que case, vale o escopo (mesmo endereço, domínio...)."""
    def __init__(self, texto=""):
        self.itens = []
        for parte in str(texto or "").split():
            if parte[0] not in "+-" or len(parte) < 2:
                raise ValueError("regra inválida (use +padrão ou -padrão): " + parte)
            rx = re.compile("^" + ".*".join(re.escape(p) for p in parte[1:].split("*")) + "$", re.I)
            self.itens.append((parte[0] == "+", rx, parte))

    def decide(self, url):
        """True/False se alguma regra casar; None se nenhuma casar."""
        alvo = re.sub(r"^https?://", "", url, flags=re.I)
        veredito = None
        for permite, rx, _ in self.itens:
            if rx.match(alvo) or rx.match(url):
                veredito = permite
        return veredito

# ---------------------------------------------------------------- escopo
def _dominio(host):
    partes = host.lower().split(".")
    if len(partes) >= 3 and len(partes[-1]) == 2 and partes[-2] in ("com", "org", "net", "gov", "edu", "co"):
        return ".".join(partes[-3:])          # exemplo.com.br
    return ".".join(partes[-2:])

def no_escopo(url, raiz, modo="endereco"):
    """endereco = mesmo host (-a); dominio = mesmo domínio principal (-d); pasta = mesma pasta (-S);
    abaixo = mesma pasta e subpastas (-D)."""
    u, r = urllib.parse.urlsplit(url), urllib.parse.urlsplit(raiz)
    if u.scheme not in ("http", "https"):
        return False
    if modo == "dominio":
        return _dominio(u.hostname or "") == _dominio(r.hostname or "")
    if (u.hostname or "").lower() != (r.hostname or "").lower():
        return False
    pasta = r.path.rsplit("/", 1)[0] + "/"
    if modo == "pasta":
        return u.path.rsplit("/", 1)[0] + "/" == pasta
    if modo == "abaixo":
        return u.path.startswith(pasta)
    return True

# ---------------------------------------------------------------- nomes locais
def caminho_local(url, eh_html=None):
    """URL → caminho relativo dentro do espelho: host/pasta/arquivo. Pasta vira index.html; query vira
    sufixo curto (pagina-1a2b3c4d.html), como a estrutura padrão do HTTrack com %q."""
    u = urllib.parse.urlsplit(url)
    host = (u.hostname or "sem-host") + (("_" + str(u.port)) if u.port else "")
    caminho = urllib.parse.unquote(u.path or "/")
    if caminho.endswith("/"):
        caminho += "index.html"
    pasta, nome = caminho.rsplit("/", 1)
    base, ponto, ext = nome.rpartition(".")
    if not ponto:
        base, ext = nome, ("html" if eh_html is not False else "")
    elif eh_html and ext.lower() not in ("html", "htm", "xhtml"):
        base, ext = nome, "html"               # pagina.php → pagina.php.html (abre offline)
    if u.query:
        base += "-" + hashlib.sha1(u.query.encode("utf-8")).hexdigest()[:8]
    nome = base + ("." + ext if ext else "")
    partes = [host] + [p for p in pasta.split("/") if p not in ("", ".", "..")] + [nome]
    partes = [_INVALIDOS.sub("_", p)[:120] or "_" for p in partes]
    return "/".join(partes)

def relativo(de_arquivo, para_arquivo):
    origem = de_arquivo.split("/")[:-1]
    destino = para_arquivo.split("/")
    i = 0
    while i < len(origem) and i < len(destino) - 1 and origem[i] == destino[i]:
        i += 1
    return "/".join([".."] * (len(origem) - i) + destino[i:]) or destino[-1]

# ---------------------------------------------------------------- achar e trocar links
_RX_ATTR = re.compile(rb'''(\s(?:href|src|data-src|poster|background)\s*=\s*)(["'])([^"']*)\2''', re.I)
_RX_SRCSET = re.compile(rb'''(\s(?:srcset|data-srcset)\s*=\s*)(["'])([^"']*)\2''', re.I)
_RX_URLCSS = re.compile(rb'''url\(\s*(["']?)([^"')]+)\1\s*\)''', re.I)
_RX_IMPORT = re.compile(rb'''@import\s+(["'])([^"']+)\1''', re.I)
_RX_A = re.compile(rb'''<a\b[^>]*?\shref\s*=\s*(["'])([^"']*)\1''', re.I)
_RX_BASE = re.compile(rb'''<base\b[^>]*?href\s*=\s*(["'])([^"']*)\1''', re.I)

def _txt(b):
    return b.decode("utf-8", "replace").strip()

def _abs(base, v):
    v = v.strip()
    if not v or v.startswith(("#", "data:", "javascript:", "mailto:", "tel:", "about:", "blob:")):
        return None
    try:
        u = urllib.parse.urljoin(base, v)
    except ValueError:
        return None
    u = urllib.parse.urldefrag(u)[0]
    return u if u.startswith(("http://", "https://")) else None

def links_html(corpo, base):
    """Devolve (paginas, recursos): <a href> são páginas; o resto (img, script, css, fontes...) são recursos."""
    mb = _RX_BASE.search(corpo)
    if mb:
        base = _abs(base, _txt(mb.group(2))) or base
    paginas = {u for m in _RX_A.finditer(corpo) for u in [_abs(base, _txt(m.group(2)))] if u}
    recursos = set()
    for m in _RX_ATTR.finditer(corpo):
        u = _abs(base, _txt(m.group(3)))
        if u and u not in paginas:
            recursos.add(u)
    for m in _RX_SRCSET.finditer(corpo):
        for item in _txt(m.group(3)).split(","):
            u = _abs(base, item.strip().split(" ")[0]) if item.strip() else None
            if u:
                recursos.add(u)
    recursos |= links_css(corpo, base)
    return paginas, recursos - paginas, base

def links_css(corpo, base):
    out = set()
    for rx in (_RX_URLCSS, _RX_IMPORT):
        for m in rx.finditer(corpo):
            u = _abs(base, _txt(m.group(2)))
            if u:
                out.add(u)
    return out

def reescrever(corpo, base, arquivo_local, decide_local, eh_html):
    """Troca cada endereço por caminho relativo quando decide_local(url) devolve o arquivo do espelho."""
    def troca(valor):
        u = _abs(base, _txt(valor))
        alvo = decide_local(u) if u else None
        if not alvo:
            # não copiado (fora do escopo, barrado ou com erro): aponta para o site, nunca para arquivo inexistente
            return u.encode("utf-8") + (("#" + _txt(valor).split("#", 1)[1]).encode("utf-8") if u and "#" in _txt(valor) else b"") if u else valor
        frag = _txt(valor).split("#", 1)
        rel = relativo(arquivo_local, alvo) + ("#" + frag[1] if len(frag) > 1 else "")
        return rel.encode("utf-8")
    def attr(m):
        return m.group(1) + m.group(2) + troca(m.group(3)) + m.group(2)
    def srcset(m):
        itens = []
        for item in _txt(m.group(3)).split(","):
            p = item.strip().split(" ", 1)
            if p[0]:
                itens.append(troca(p[0].encode("utf-8")).decode("utf-8") + (" " + p[1] if len(p) > 1 else ""))
        return m.group(1) + m.group(2) + ", ".join(itens).encode("utf-8") + m.group(2)
    def urlcss(m):
        return b"url(" + m.group(1) + troca(m.group(2)) + m.group(1) + b")"
    def imp(m):
        return b"@import " + m.group(1) + troca(m.group(2)) + m.group(1)
    if eh_html:
        corpo = _RX_BASE.sub(b"", corpo, count=1)     # <base> apontaria de volta para o site
        corpo = _RX_ATTR.sub(attr, corpo)
        corpo = _RX_SRCSET.sub(srcset, corpo)
    corpo = _RX_URLCSS.sub(urlcss, corpo)
    corpo = _RX_IMPORT.sub(imp, corpo)
    return corpo

# ---------------------------------------------------------------- rede
class _Robots:
    def __init__(self, abrir, ativo):
        self.cache, self.abrir, self.ativo = {}, abrir, ativo
    def _rp(self, url):
        u = urllib.parse.urlsplit(url)
        chave = u.scheme + "://" + u.netloc
        if chave not in self.cache:
            rp = urllib.robotparser.RobotFileParser()
            try:
                st, cab, corpo = self.abrir(chave + "/robots.txt", {}, 500000)
                rp.parse(corpo.decode("utf-8", "replace").splitlines() if st == 200 else [])
            except Exception:
                rp.parse([])
            self.cache[chave] = rp
        return self.cache[chave]
    def permite(self, url):
        if not self.ativo:
            return True
        rp = self._rp(url)
        return rp.can_fetch("CIS", url) and rp.can_fetch("*", url)
    def atraso(self, url):
        if not self.ativo:
            return 0
        rp = self._rp(url)
        return float(rp.crawl_delay("CIS") or rp.crawl_delay("*") or 0)

def abrir_http(url, cabecalhos, limite, tempo=30, agente=None):
    req = urllib.request.Request(url, headers={"User-Agent": agente or AGENTE, "Accept": "*/*", **cabecalhos})
    try:
        with urllib.request.urlopen(req, timeout=tempo) as r:
            corpo = r.read(limite + 1)
            if len(corpo) > limite:
                raise ValueError("arquivo acima do limite")
            return r.status, {k.lower(): v for k, v in r.headers.items()}, corpo
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, b""

# ---------------------------------------------------------------- originais (HTML/CSS antes da troca de links)
def _arq_original(pcache, url):
    return os.path.join(pcache, "originais", hashlib.sha1(url.encode("utf-8")).hexdigest())

def _guardar_original(pcache, url, corpo):
    p = _arq_original(pcache, url)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(corpo)

def _ler_original(pcache, url):
    try:
        with open(_arq_original(pcache, url), "rb") as f:
            return f.read()
    except OSError:
        return None

# ---------------------------------------------------------------- espelho
def espelhar(url, destino, profundidade=3, escopo="endereco", regras="", recursos_externos=True,
             max_arquivos=2000, max_bytes=500 * 1024 * 1024, max_por_arquivo=100 * 1024 * 1024,
             max_segundos=1800, atraso=0.5, tentativas=2, respeitar_robots=True,
             progresso=print, abrir=abrir_http, dormir=time.sleep, agora=time.monotonic,
             agente=None, tempo=30, taxa_kbs=0, continuar=False, urls_extra=(), sem_query=False):
    """Rodada 2 (reverificação HTTrack × CIS pelo RIP): agente (-F), tempo limite (-T), taxa máxima (-A),
    continuar cópia interrompida (-i), vários endereços iniciais (-%L), sem query string (-%q) e registro (hts-log)."""
    if not str(url).startswith(("http://", "https://")):
        raise ValueError("só http/https")
    if escopo not in ("endereco", "dominio", "pasta", "abaixo"):
        raise ValueError("escopo inválido")
    profundidade = max(0, min(int(profundidade), 50))
    R = Regras(regras)
    robots = _Robots(abrir, respeitar_robots)
    if not robots.permite(url):
        raise ValueError("o robots.txt do site não permite cópia por robôs")
    os.makedirs(destino, exist_ok=True)
    pcache = os.path.join(destino, PASTA_CACHE)
    os.makedirs(pcache, exist_ok=True)
    arq_cache = os.path.join(pcache, "cache.json")
    try:
        with open(arq_cache, encoding="utf-8") as f:
            cache = json.load(f)
    except Exception:
        cache = {}

    def aceita(u, eh_pagina):
        d = R.decide(u)
        if d is not None:
            return d
        if eh_pagina:
            return no_escopo(u, url, escopo)
        return recursos_externos or no_escopo(u, url, escopo)

    rel = {"inicio": url, "novos": [], "atualizados": [], "inalterados": [], "erros": [], "bloqueados_robots": [],
           "fora_das_regras": 0, "bytes": 0, "paginas": 0, "recursos": 0, "parou_por": None}
    limpa = (lambda u: u.split("?", 1)[0]) if sem_query else (lambda u: u)
    iniciais = [url] + [u for u in urls_extra if str(u).startswith(("http://", "https://"))]
    fila = [(u, 0, True) for u in iniciais]
    vistos = set(iniciais)
    tipos = {}                       # url → True se html (para o nome local final)
    salvos = {}                      # url → caminho relativo no espelho
    pendentes_reescrita = []         # (arquivo, url_base, eh_html)
    arq_estado = os.path.join(pcache, "estado.json")
    if continuar and os.path.exists(arq_estado):        # -i do HTTrack: retoma de onde parou
        with open(arq_estado, encoding="utf-8") as f:
            est = json.load(f)
        fila = [tuple(x) for x in est["fila"]]; vistos = set(est["vistos"]); salvos = est["salvos"]
        tipos = est["tipos"]; pendentes_reescrita = [tuple(x) for x in est["pendentes"]]
        rel["retomado_de"] = len(salvos)
    log = open(os.path.join(pcache, "espelho.log"), "a", encoding="utf-8")
    log.write("\n== %s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), url))
    def guardar_estado():
        with open(arq_estado, "w", encoding="utf-8") as f:
            json.dump({"fila": fila, "vistos": sorted(vistos), "salvos": salvos, "tipos": tipos, "pendentes": pendentes_reescrita}, f, ensure_ascii=False)
    inicio = agora()
    ultimo = {}

    while fila:
        if len(salvos) >= max_arquivos:
            rel["parou_por"] = "limite de arquivos"; break
        if rel["bytes"] >= max_bytes:
            rel["parou_por"] = "limite de bytes"; break
        if agora() - inicio > max_segundos:
            rel["parou_por"] = "limite de tempo"; break
        alvo, nivel, eh_pagina = fila.pop(0)
        if not robots.permite(alvo):
            rel["bloqueados_robots"].append(alvo); continue
        host = urllib.parse.urlsplit(alvo).netloc
        espera = max(atraso, robots.atraso(alvo)) - (agora() - ultimo.get(host, -1e9))
        if espera > 0:
            dormir(espera)
        c = cache.get(alvo) or {}
        cab = {}
        if c.get("arquivo") and os.path.exists(os.path.join(destino, c["arquivo"])):
            if c.get("etag"):
                cab["If-None-Match"] = c["etag"]
            if c.get("modificado"):
                cab["If-Modified-Since"] = c["modificado"]
        st, hd, corpo = 0, {}, b""
        for t in range(tentativas + 1):
            try:
                st, hd, corpo = abrir(alvo, cab, max_por_arquivo, tempo, agente) if abrir is abrir_http else abrir(alvo, cab, max_por_arquivo)
                if st < 500:
                    break
            except Exception as e:
                st, hd, corpo = -1, {}, str(e).encode("utf-8", "replace")
            if t < tentativas:
                dormir(min(8, 1.5 * (t + 1)))
        ultimo[host] = agora()
        if taxa_kbs and corpo:
            dormir(len(corpo) / (float(taxa_kbs) * 1024))
        if st == 304:
            local = c["arquivo"]
            eh_html = bool(c.get("html"))
            corpo = _ler_original(pcache, alvo)          # o arquivo do espelho já está reescrito: usar o original
            if corpo is None:
                with open(os.path.join(destino, local), "rb") as f:
                    corpo = f.read()
            rel["inalterados"].append(alvo)
        elif st in (200, 203):
            ctipo = hd.get("content-type", "").lower()
            eh_html = "text/html" in ctipo or "xhtml" in ctipo
            local = caminho_local(alvo, eh_html)
            completo = os.path.join(destino, *local.split("/"))
            os.makedirs(os.path.dirname(completo), exist_ok=True)
            with open(completo, "wb") as f:
                f.write(corpo)
            if eh_html or local.lower().endswith(".css") or "text/css" in ctipo:
                _guardar_original(pcache, alvo, corpo)
            (rel["atualizados"] if c else rel["novos"]).append(alvo)
            rel["bytes"] += len(corpo)
            cache[alvo] = {"arquivo": local, "etag": hd.get("etag"), "modificado": hd.get("last-modified"), "html": eh_html}
        else:
            rel["erros"].append({"url": alvo, "status": st}); log.write("ERRO %s %s\n" % (st, alvo)); continue
        salvos[alvo] = local
        tipos[alvo] = eh_html
        eh_css = local.lower().endswith(".css") or "text/css" in hd.get("content-type", "")
        if eh_html:
            rel["paginas"] += 1
            pags, recs, base = links_html(corpo, alvo)
            pendentes_reescrita.append((local, base, True, alvo))
            if nivel < profundidade:
                for p in sorted({limpa(x) for x in pags}):
                    if p in vistos:
                        continue
                    if aceita(p, True):
                        vistos.add(p); fila.append((p, nivel + 1, True))
                    else:
                        rel["fora_das_regras"] += 1
            for r in sorted({limpa(x) for x in recs}):
                if r not in vistos:
                    if aceita(r, False):
                        vistos.add(r); fila.append((r, nivel, False))
                    else:
                        rel["fora_das_regras"] += 1
        else:
            rel["recursos"] += 1
            if eh_css:
                pendentes_reescrita.append((local, alvo, False, alvo))
                for r in sorted(links_css(corpo, alvo)):
                    if r not in vistos and aceita(r, False):
                        vistos.add(r); fila.append((r, nivel, False))
        progresso("[%d] %s %s" % (len(salvos), "↺" if st == 304 else "↓", alvo))
        log.write("%s %s\n" % ("304" if st == 304 else st, alvo))
        if len(salvos) % 50 == 0:
            guardar_estado()

    if rel["parou_por"]:
        guardar_estado()                       # dá para continuar depois com continuar=True (--continuar)
    elif os.path.exists(arq_estado):
        os.remove(arq_estado)
    log.write("fim: %d arquivos%s\n" % (len(salvos), " · parou por " + rel["parou_por"] if rel["parou_por"] else ""))
    log.close()
    # troca dos endereços só no fim: aí sabemos o que de fato foi salvo
    decide = lambda u: salvos.get(u)
    for local, base, eh_html, origem in pendentes_reescrita:
        completo = os.path.join(destino, *local.split("/"))
        corpo = _ler_original(pcache, origem)
        if corpo is None:
            with open(completo, "rb") as f:
                corpo = f.read()
        novo = reescrever(corpo, base, local, decide, eh_html)
        with open(completo, "wb") as f:
            f.write(novo)

    with open(arq_cache, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1)
    inicial = salvos.get(url)
    rel["pagina_inicial"] = inicial
    rel["arquivos"] = len(salvos)
    indice = os.path.join(destino, "INDICE_ESPELHO.html")
    with open(indice, "w", encoding="utf-8") as f:
        linhas = "".join('<li><a href="%s">%s</a></li>' % (p, u) for u, p in sorted(salvos.items()) if tipos.get(u))
        f.write('<!doctype html><meta charset="utf-8"><title>Espelho CIS</title><h1>Espelho de %s</h1>'
                '<p>%d arquivos · %d páginas · %d novos · %d atualizados · %d inalterados · %d erros</p><ul>%s</ul>'
                % (url, len(salvos), rel["paginas"], len(rel["novos"]), len(rel["atualizados"]),
                   len(rel["inalterados"]), len(rel["erros"]), linhas))
    with open(os.path.join(pcache, "relatorio.json"), "w", encoding="utf-8") as f:
        json.dump(rel, f, ensure_ascii=False, indent=1)
    return rel


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="CIS · espelho do site (offline, incremental)")
    ap.add_argument("url"); ap.add_argument("destino")
    ap.add_argument("-r", "--profundidade", type=int, default=3)
    ap.add_argument("--escopo", default="endereco", choices=["endereco", "dominio", "pasta", "abaixo"])
    ap.add_argument("--regras", default="", help='ex.: "-*.zip -*/admin/* +*.png"')
    ap.add_argument("--atraso", type=float, default=0.5)
    ap.add_argument("--max-arquivos", type=int, default=2000)
    ap.add_argument("--max-mb", type=float, default=500, help="limite total (-M)")
    ap.add_argument("--max-mb-arquivo", type=float, default=100, help="limite por arquivo (-m)")
    ap.add_argument("--max-minutos", type=float, default=30, help="tempo máximo (-E)")
    ap.add_argument("--taxa-kbs", type=float, default=0, help="taxa máxima em KB/s (-A)")
    ap.add_argument("--tempo", type=float, default=30, help="tempo limite por pedido em s (-T)")
    ap.add_argument("--tentativas", type=int, default=2, help="novas tentativas (-R)")
    ap.add_argument("--agente", default=None, help="User-Agent (-F)")
    ap.add_argument("--so-do-site", action="store_true", help="não baixa imagens/CSS de outros domínios (sem -n)")
    ap.add_argument("--sem-query", action="store_true", help="ignora ?parâmetros nos links (-%%q)")
    ap.add_argument("--continuar", action="store_true", help="retoma cópia interrompida (-i)")
    ap.add_argument("--lista", default=None, help="arquivo com mais endereços iniciais, um por linha (-%%L)")
    ap.add_argument("--ignorar-robots", action="store_true", help="não respeita robots.txt (-s0) — use só em site seu")
    a = ap.parse_args()
    extras = [l.strip() for l in open(a.lista, encoding="utf-8")] if a.lista else []
    r = espelhar(a.url, a.destino, a.profundidade, a.escopo, a.regras, recursos_externos=not a.so_do_site, atraso=a.atraso,
                 max_arquivos=a.max_arquivos, max_bytes=int(a.max_mb * 1048576), max_por_arquivo=int(a.max_mb_arquivo * 1048576),
                 max_segundos=a.max_minutos * 60, tentativas=a.tentativas, respeitar_robots=not a.ignorar_robots,
                 agente=a.agente, tempo=a.tempo, taxa_kbs=a.taxa_kbs, continuar=a.continuar, urls_extra=extras, sem_query=a.sem_query)
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}, ensure_ascii=False, indent=1))
