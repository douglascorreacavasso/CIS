# -*- coding: utf-8 -*-
"""(15/11, pedido do doug) SITE PELO LINK: o CIS abre o endereço, guarda uma cópia completa da página como ela aparece
(depois do JavaScript rodar) e entra no mesmo caminho do "Importar site" (foto da página inteira + itens medidos →
editor). E aprende com o site: fontes, cores, tamanhos, tipos de bloco e efeitos vão para o grafo do CIS (GEP).

Como copia:
  1. Edge sem janela abre o link e entrega a página já montada (--dump-dom, com tempo para o JavaScript e o carregamento);
  2. cada recurso que a página usa (folhas de estilo, imagens, fontes, ícones, imagens dentro do CSS) é baixado para
     recursos/<site>/... e os endereços dentro do HTML e do CSS passam a apontar para a cópia;
  3. os scripts saem da cópia (a página já veio montada; rodar de novo duplicaria menus e animações). Ficam guardados
     em scripts_originais/ e a lista vai para pagina.json.
Limites: até 400 arquivos e 60 MB; só http/https. Página que exige login, captcha ou bloqueia robôs pode vir incompleta.
"""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
from collections import Counter

MAX_ARQ = 400
MAX_BYTES = 60 * 1024 * 1024
AGENTE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36 CIS"


def _edge():
    try:
        import calibrar as CAL
        return CAL.EDGE if os.path.exists(CAL.EDGE) else None
    except Exception:
        return None


def pagina_montada(url, espera_ms=15000):
    """HTML da página depois do JavaScript (Edge sem janela). Sem Edge: o HTML como o servidor manda."""
    edge = _edge()
    if edge:
        perfil = tempfile.mkdtemp(prefix="cis_link_")
        try:
            r = subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
                                "--user-data-dir=" + perfil, "--window-size=1440,900", "--user-agent=" + AGENTE,
                                "--virtual-time-budget=%d" % espera_ms, "--dump-dom", url], capture_output=True, timeout=150)
            dom = r.stdout.decode("utf-8", "replace")
            if len(dom) > 500:
                return dom
        except Exception:
            pass
        finally:
            shutil.rmtree(perfil, ignore_errors=True)
    return _baixar(url)[0].decode("utf-8", "replace")


def _baixar(url, limite=15 * 1024 * 1024):
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        dados = r.read(limite + 1)
        return dados[:limite], r.headers.get("Content-Type", "")


def _local(u, raiz_rec):
    """Caminho local para o recurso (recursos/<host>/<caminho>), com o pedaço ?... virando um sufixo curto."""
    p = urllib.parse.urlsplit(u)
    caminho = urllib.parse.unquote(p.path or "/")
    if caminho.endswith("/"):
        caminho += "index"
    partes = [re.sub(r"[^\w.\-]+", "_", x)[:80] for x in caminho.split("/") if x not in ("", ".", "..")]
    nome = partes[-1] if partes else "index"
    base, ext = os.path.splitext(nome)
    if p.query:
        base += "_" + hashlib.sha1(p.query.encode()).hexdigest()[:8]
    partes = partes[:-1] + [base + ext]
    return "/".join([raiz_rec, re.sub(r"[^\w.\-]+", "_", p.netloc)] + partes)


_RX_ATR = re.compile(r'''(?P<a>\s(?:src|href|poster|data-src|data-bg|data-background|content))\s*=\s*(?P<q>["'])(?P<v>[^"']+)(?P=q)''', re.I)
_RX_SRCSET = re.compile(r'''\s(?:srcset|data-srcset)\s*=\s*(["'])([^"']+)\1''', re.I)
_RX_URL = re.compile(r'''url\(\s*(["']?)([^"')]+)\1\s*\)''', re.I)
_RX_IMPORT = re.compile(r'''@import\s+(["'])([^"']+)\1''', re.I)


def _absoluto(base, v):
    v = v.strip()
    if not v or v.startswith(("data:", "javascript:", "mailto:", "tel:", "#", "about:", "blob:")):
        return None
    u = urllib.parse.urljoin(base, v)
    return u if u.startswith(("http://", "https://")) else None


def robots_permite(url):
    """(16/11) Respeita o robots.txt do site (pedido do catálogo de 1.000 sites: não contornar bloqueio de robôs).
    Sem robots.txt ou sem resposta: permitido."""
    try:
        import urllib.robotparser
        p = urllib.parse.urlsplit(url)
        rp = urllib.robotparser.RobotFileParser()
        dados, _ = _baixar("%s://%s/robots.txt" % (p.scheme, p.netloc), limite=500000)
        rp.parse(dados.decode("utf-8", "replace").splitlines())
        return rp.can_fetch("CIS", url) and rp.can_fetch("*", url)
    except Exception:
        return True


def capturar(url, destino, manter_scripts=False, progresso=print, respeitar_robots=True):
    """Cópia completa do site do link em destino/ (index.html + recursos/). Devolve o relatório."""
    t0 = time.time()
    if not re.match(r"^https?://", url or ""):
        url = "https://" + str(url or "").strip()
    if respeitar_robots and not robots_permite(url):
        raise ValueError("o site não permite cópia por robôs (robots.txt): abra no navegador e use uma foto da página")
    os.makedirs(destino, exist_ok=True)
    dom = pagina_montada(url)
    m = re.search(r'<base[^>]+href\s*=\s*["\']([^"\']+)', dom, re.I)
    base = urllib.parse.urljoin(url, m.group(1)) if m else url
    baixados, falhas, total = {}, [], [0]
    fila_css = []

    def pegar(u, tipo=None):
        if u in baixados:
            return baixados[u]
        if len(baixados) >= MAX_ARQ or total[0] >= MAX_BYTES:
            return None
        try:
            dados, ct = _baixar(u)
        except Exception as ex:
            falhas.append(dict(url=u, erro=str(ex)[:120]))
            baixados[u] = None
            return None
        rel = _local(u, "recursos")
        if not os.path.splitext(rel)[1]:
            ext = {"text/css": ".css", "image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/svg+xml": ".svg",
                   "font/woff2": ".woff2", "font/woff": ".woff", "image/gif": ".gif", "image/avif": ".avif"}.get(ct.split(";")[0].strip(), "")
            rel += ext
        alvo = os.path.join(destino, *rel.split("/"))
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        with open(alvo, "wb") as fh:
            fh.write(dados)
        total[0] += len(dados)
        baixados[u] = rel
        if rel.endswith(".css") or "text/css" in ct:
            fila_css.append((u, alvo, rel))
        return rel

    def rel_de(de_rel, para_rel):
        return os.path.relpath(para_rel, os.path.dirname(de_rel) or ".").replace("\\", "/")

    # scripts guardados à parte (a cópia mostra a página já montada)
    scripts = re.findall(r'<script\b[^>]*\bsrc\s*=\s*["\']([^"\']+)', dom, re.I)
    if not manter_scripts:
        dom = re.sub(r"<script\b[^>]*>.*?</script\s*>", "", dom, flags=re.I | re.S)
        dom = re.sub(r"<link\b[^>]*rel\s*=\s*[\"']?(?:preload|modulepreload|prefetch)[^>]*>", "", dom, flags=re.I)

    def troca_atr(mo):
        a, q, v = mo.group("a"), mo.group("q"), mo.group("v")
        nome_a = a.strip().lower()
        if nome_a == "content" and not re.search(r"\.(png|jpe?g|webp|svg|gif|avif|ico)(\?|$)", v, re.I):
            return mo.group(0)
        if nome_a == "href" and not re.search(r"\.(css|png|jpe?g|webp|svg|gif|avif|ico|woff2?|ttf|otf)(\?|$)", v, re.I):
            u = _absoluto(base, v)                      # link de navegação: continua apontando para o site de verdade
            return "%s=%s%s%s" % (a, q, u or v, q)
        u = _absoluto(base, v)
        r = pegar(u) if u else None
        return "%s=%s%s%s" % (a, q, r or v, q) if r else mo.group(0)

    def troca_srcset(mo):
        q, v = mo.group(1), mo.group(2)
        out = []
        for item in v.split(","):
            pp = item.strip().split()
            if not pp:
                continue
            u = _absoluto(base, pp[0])
            r = pegar(u) if u else None
            out.append(" ".join([r or pp[0]] + pp[1:]))
        return ' srcset=%s%s%s' % (q, ", ".join(out), q)

    def troca_url_css(texto, base_css, rel_css):
        def f(mo):
            u = _absoluto(base_css, mo.group(2))
            r = pegar(u) if u else None
            return "url(%s)" % rel_de(rel_css, r) if r else mo.group(0)

        def g(mo):
            u = _absoluto(base_css, mo.group(2))
            r = pegar(u) if u else None
            return '@import "%s"' % rel_de(rel_css, r) if r else mo.group(0)
        return _RX_URL.sub(f, _RX_IMPORT.sub(g, texto))

    dom = _RX_ATR.sub(troca_atr, dom)
    dom = _RX_SRCSET.sub(troca_srcset, dom)
    dom = re.sub(r"(<style\b[^>]*>)(.*?)(</style>)", lambda mo: mo.group(1) + troca_url_css(mo.group(2), base, "index.html") + mo.group(3), dom, flags=re.I | re.S)
    dom = re.sub(r'(\sstyle\s*=\s*")([^"]*)(")', lambda mo: mo.group(1) + troca_url_css(mo.group(2), base, "index.html") + mo.group(3), dom, flags=re.I)
    dom = re.sub(r"<base\b[^>]*>", "", dom, flags=re.I)
    vistos = set()
    while fila_css:                                    # CSS dentro de CSS (fontes, imagens de fundo, @import)
        u, alvo, rel = fila_css.pop()
        if alvo in vistos:
            continue
        vistos.add(alvo)
        try:
            txt = open(alvo, encoding="utf-8", errors="replace").read()
            open(alvo, "w", encoding="utf-8").write(troca_url_css(txt, u, rel))
        except Exception:
            pass
    nota = "<!-- CIS: cópia de %s feita em %s (scripts tirados: a página veio montada) -->\n" % (url, time.strftime("%d/%m/%Y %H:%M"))
    with open(os.path.join(destino, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(nota + dom)
    if scripts:
        os.makedirs(os.path.join(destino, "scripts_originais"), exist_ok=True)
        with open(os.path.join(destino, "scripts_originais", "lista.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(urllib.parse.urljoin(base, s) for s in scripts))
    titulo = re.search(r"<title[^>]*>(.*?)</title>", dom, re.I | re.S)
    rel = dict(url=url, titulo=(titulo.group(1).strip() if titulo else "")[:200], arquivos=sum(1 for v in baixados.values() if v),
               falhas=len(falhas), mb=round(total[0] / 1e6, 2), scripts=len(scripts), segundos=round(time.time() - t0, 1),
               lista_falhas=falhas[:30])
    json.dump(rel, open(os.path.join(destino, "pagina.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    progresso("link: %s → %d arquivos, %d falhas, %.1f MB" % (url, rel["arquivos"], rel["falhas"], rel["mb"]))
    return rel


def arquivos_do_link(url):
    """Para o "Importar site": baixa o link e devolve {nome, arquivos: [{caminho, dados}], link}."""
    tmp = tempfile.mkdtemp(prefix="cis_site_link_")
    try:
        rel = capturar(url, tmp)
        arqs = []
        for d, _s, fs in os.walk(tmp):
            for f in fs:
                p = os.path.join(d, f)
                arqs.append(dict(caminho=os.path.relpath(p, tmp).replace("\\", "/"), dados=base64.b64encode(open(p, "rb").read()).decode()))
        host = urllib.parse.urlsplit(rel["url"]).netloc.replace("www.", "")
        aprender(rel["url"], tmp)
        return dict(nome=host or "site_da_internet", arquivos=arqs, link=rel)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ aprender com o site (grafo do CIS)
def estilo_do_site(pasta):
    """Fontes, cores, tamanhos de letra, cantos e efeitos que o site usa (lidos do HTML e do CSS copiados)."""
    txt = []
    for d, _s, fs in os.walk(pasta):
        for f in fs:
            if f.lower().endswith((".css", ".html", ".htm")):
                try:
                    txt.append(open(os.path.join(d, f), encoding="utf-8", errors="replace").read(3000000))
                except Exception:
                    pass
    t = "\n".join(txt)
    fontes = Counter(x.strip().strip("'\"").split(",")[0].strip().strip("'\"") for x in re.findall(r"font-family\s*:\s*([^;}{]+)", t, re.I))
    cores = Counter(c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)", t))
    tamanhos = Counter(re.findall(r"font-size\s*:\s*([\d.]+(?:px|rem|em|vw|%))", t, re.I))
    raios = Counter(re.findall(r"border-radius\s*:\s*([^;}{]+)", t, re.I))
    efeitos = {k: len(re.findall(p, t, re.I)) for k, p in dict(
        vidro=r"backdrop-filter", gradiente=r"(?:linear|radial|conic)-gradient", sombra=r"box-shadow", animacao=r"@keyframes",
        transicao=r"transition\s*:", transformacao_3d=r"perspective|rotate[XY]|translate3d", grade=r"display\s*:\s*grid",
        flex=r"display\s*:\s*flex", fixo=r"position\s*:\s*(?:fixed|sticky)", rolagem_suave=r"scroll-behavior|scroll-snap").items()}
    tags = Counter(x.lower() for x in re.findall(r"<(nav|header|footer|section|article|form|button|input|img|video|svg|canvas|table|ul|h1|h2|h3)\b", t, re.I))
    return dict(fontes=fontes.most_common(8), cores=cores.most_common(12), tamanhos=tamanhos.most_common(8),
                cantos=raios.most_common(5), efeitos={k: v for k, v in efeitos.items() if v}, blocos=dict(tags.most_common(16)))


def aprender(url, pasta):
    """O site vira experiência do CIS no formato do cérebro (contrato GEP): nó do site, padrões de estilo, episódio."""
    try:
        est = estilo_do_site(pasta)
        json.dump(est, open(os.path.join(pasta, "estilo_aprendido.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        import gep_cis
        with gep_cis._trava:
            g = gep_cis._abrir()
            try:
                host = urllib.parse.urlsplit(url).netloc.replace("www.", "")
                sid = g.no("site_" + gep_cis._slug(host), "site %s" % host[:200], tipo="entidade", camada="sites",
                           fatos=dict(url=url[:300]), origem="uso_programa")
                nos = [sid]
                for nome, n in est["fontes"][:4]:
                    nid = g.no("fonte_" + gep_cis._slug(nome), "fonte %s" % nome[:100], tipo="padrao", camada="estilo", origem="uso_programa")
                    g.aresta(sid, nid, "usa", min(1.0, 0.2 + n / 20.0), origem="uso_programa")
                    nos.append(nid)
                for cor, n in est["cores"][:6]:
                    nid = g.no("cor_" + gep_cis._slug(cor), "cor %s" % cor, tipo="padrao", camada="estilo", origem="uso_programa")
                    g.aresta(sid, nid, "usa", min(1.0, 0.2 + n / 30.0), origem="uso_programa")
                    nos.append(nid)
                for ef, n in est["efeitos"].items():
                    nid = g.no("efeito_" + ef, "efeito de site: %s" % ef, tipo="padrao", camada="estilo", origem="uso_programa")
                    g.aresta(sid, nid, "usa", min(1.0, 0.2 + n / 10.0), origem="uso_programa")
                    nos.append(nid)
                for b, n in list(est["blocos"].items())[:8]:
                    nid = g.no("bloco_" + b, "bloco de site: %s" % b, tipo="conceito", camada="estrutura", origem="uso_programa")
                    g.aresta(sid, nid, "usa", min(1.0, 0.2 + n / 20.0), origem="uso_programa")
                    nos.append(nid)
                g.episodio(entrada="replicar site pelo link %s" % url[:400], nos=nos[:40], origem="uso_programa")
            finally:
                g.fechar()
        return est
    except Exception as ex:
        print("baixar_site: aprender falhou:", ex)
        return None
