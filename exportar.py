# -*- coding: utf-8 -*-
"""Exportação do site gerado, bem configurada.

Três formas:
  - "site"     : ZIP limpo para publicar — index.html + só os arquivos que ele usa + LEIA-ME.txt (nada de arquivo de trabalho);
  - "arquivo"  : UM arquivo .html só, com tudo dentro (imagens, motor 3D) — abre com dois cliques, sem servidor, manda por e-mail;
  - "completo" : o site + os relatórios (nota, mapa do erro, regiões, tokens, calibração, análise).

Detalhe que faz diferença: os mapas de cor/névoa das esferas são lidos pelo motor com getImageData; aberto direto do disco
(file://) o navegador bloqueia essa leitura e a esfera perde as cores calibradas. Por isso esses mapas vão SEMPRE embutidos
(data:) no index.html exportado."""
import os, re, io, json, base64, zipfile, mimetypes, time, unicodedata

REF = re.compile(r'assets/[A-Za-z0-9_.\-/]+')
RELATORIOS = ("avaliacao.json", "avaliacao_mapa.jpg", "layout.json", "tokens.json", "calibracao.json", "analise.json")


def _data_uri(caminho):
    tipo = mimetypes.guess_type(caminho)[0] or "application/octet-stream"
    with open(caminho, "rb") as fh:
        return "data:%s;base64,%s" % (tipo, base64.b64encode(fh.read()).decode())


def _limpar_versao(html):
    return re.sub(r'(assets/[A-Za-z0-9_.\-/]+)\?v=\d+', r'\1', html)


def _embutir_mapas(html, pasta):
    """Mapas lidos por getImageData (cores/névoa) viram data: para funcionar também em file://."""
    def troca(m):
        rel = m.group(0)
        p = os.path.join(pasta, rel.replace("/", os.sep))
        return _data_uri(p) if os.path.isfile(p) else rel
    html = re.sub(r'assets/[A-Za-z0-9_\-]+_(?:cores|nevoa)\.png', troca, html)
    # (11/11) texturas do vento (estilo, réplica): o WebGL não aceita imagem de arquivo local (file://) — é "outra origem"
    # e o vento simplesmente não aparecia no site salvo. Indo embutidas (data:), funcionam em qualquer lugar.
    # imagens que o script lê pixel a pixel (raios das nuvens): file:// bloqueia a leitura e os raios não apareciam
    for js_ in ("mascara.src = 'assets/nuvens.png'", "lumImg.src = 'assets/fundo.jpg'"):
        rel = js_.split("'")[1]
        p_ = os.path.join(pasta, rel.replace("/", os.sep))
        if js_ in html and os.path.isfile(p_):
            html = html.replace(js_, js_.split("'")[0] + "'" + _data_uri(p_) + "'")
    # máscara CSS (mask-image) também é bloqueada em file://: vai embutida, uma vez só, numa variável
    p_ = os.path.join(pasta, "assets", "nuvens.png")
    if "url(assets/nuvens.png)" in html and os.path.isfile(p_):
        html = html.replace("url(assets/nuvens.png)", "var(--mask-nuvens)")
        html = html.replace("</style>", ':root{--mask-nuvens:url("%s")}\n</style>' % _data_uri(p_), 1)
    return re.sub(r'assets/(?:vp_[A-Za-z0-9_\-]+|vento_(?:rep|aux)_[A-Za-z0-9_\-]+)\.png', troca, html)


def _referencias(html, pasta):
    out = []
    for rel in sorted(set(REF.findall(html))):
        p = os.path.join(pasta, rel.replace("/", os.sep))
        if os.path.isfile(p):
            out.append(rel)
    return out


def _nome_cis(sufixo=""):
    """(11/11, douglas) o arquivo salvo SEMPRE se chama CIS + data e hora (nunca o nome da imagem)."""
    return "CIS_" + time.strftime("%Y-%m-%d_%Hh%M") + sufixo


def _nome(pasta):
    try:
        with open(os.path.join(pasta, "analise.json"), encoding="utf-8") as fh:
            t = (json.load(fh).get("opcoes") or {}).get("titulo") or ""
    except Exception:
        t = ""
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")[:40]
    return t or os.path.basename(pasta)


LEIA = """SITE GERADO PELO CIS - Clone Imagem Site
==========================================

Como abrir
- Dê dois cliques em index.html (funciona sem internet; só a fonte Exo 2 vem do Google e, sem internet, usa a do sistema).
- Para publicar: suba a pasta inteira (index.html + assets) para qualquer hospedagem de site estático.

O que dá para mudar
- O que cada botão faz: no index.html, procure "O QUE CADA CLIQUE FAZ" e escreva a ação (ex.: abrir outra página).
- Cores, tamanhos de texto, raios e espaços medidos da imagem estão como variáveis CSS no começo (--cor-..., --texto-..., --raio-..., --espaco-...).
- Celular: a página se reorganiza sozinha em telas estreitas (regiões empilhadas). Para ver no computador: index.html?celular=1
- Para comparar com a imagem (animações paradas): index.html?parado=1

Arquivos
- index.html ........ a página
- assets/ ........... imagens, camadas de luz das esferas e o motor 3D (esfera3d.js)
%s
Gerado em %s.
"""


def exportar(pasta, tipo="site"):
    """Devolve (nome_do_arquivo, bytes)."""
    pasta = os.path.abspath(pasta)
    with open(os.path.join(pasta, "index.html"), encoding="utf-8") as fh:
        html = _limpar_versao(fh.read())
    html = _embutir_mapas(html, pasta)
    nome = _nome(pasta)
    quando = time.strftime("%d/%m/%Y %H:%M")
    if tipo == "arquivo":
        def troca(m):
            rel = m.group(0)
            p = os.path.join(pasta, rel.replace("/", os.sep))
            if not os.path.isfile(p):
                return "data:,"          # referência a arquivo que não existe (ex.: nuvens com relâmpagos desligados)
            return _data_uri(p) if not rel.endswith(".js") else rel
        # motor 3D vai como <script> embutido; o resto como data:
        js = os.path.join(pasta, "assets", "esfera3d.js")
        if os.path.isfile(js):
            with open(js, encoding="utf-8") as fh:
                codigo = fh.read().replace("</script", "<\\/script")
            html = html.replace('<script src="assets/esfera3d.js"></script>', "<script>\n%s\n</script>" % codigo)
        # imagem usada várias vezes no CSS (o fundo aparece no palco e em cada fatia do celular) vai UMA vez, numa variável
        repetidas = [r for r in set(re.findall(r'url\((assets/[^)]+)\)', html)) if html.count("url(%s)" % r) > 1]
        defs = []
        for k, rel in enumerate(sorted(repetidas)):
            p = os.path.join(pasta, rel.replace("/", os.sep))
            if os.path.isfile(p):
                html = html.replace("url(%s)" % rel, "var(--img-%d)" % k)
                defs.append('--img-%d:url("%s")' % (k, _data_uri(p)))
        if defs:
            html = html.replace("</style>", ":root{%s}\n</style>" % ";".join(defs), 1)
        html = REF.sub(troca, html)
        # referência a imagem que não existe (ex.: máscara das nuvens com os relâmpagos desligados) não pode sobrar
        html = re.sub(r'(-webkit-)?mask-image:url\(assets/[^)]+\);?', '', html)
        html = re.sub(r'url\(assets/[^)]+\)', 'none', html)
        return _nome_cis() + ".html", html.encode("utf-8")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("index.html", html)
        for rel in _referencias(html, pasta):
            z.write(os.path.join(pasta, rel.replace("/", os.sep)), rel)
        extra = ""
        if tipo == "completo":
            extra = "- relatorios/ ....... nota de semelhança, mapa do erro, regiões, tokens, calibração e análise\n"
            for f in RELATORIOS:
                p = os.path.join(pasta, f)
                if os.path.isfile(p):
                    z.write(p, "relatorios/" + f)
            ent = [f for f in os.listdir(pasta) if f.startswith("entrada.")]
            if ent:
                z.write(os.path.join(pasta, ent[0]), "relatorios/imagem_original" + os.path.splitext(ent[0])[1])
        z.writestr("LEIA-ME.txt", LEIA % (extra, quando))
        cp = os.path.join(pasta, "COMPATIBILIDADE.md")
        if os.path.isfile(cp):
            z.write(cp, "COMPATIBILIDADE.md")      # (12/11) quais navegadores rodam cada parte e o que precisa de servidor
    return _nome_cis("_completo" if tipo == "completo" else "") + ".zip", buf.getvalue()


LEIA_PROJ = """SITE GERADO PELO CIS - Clone Imagem Site
==========================================

Páginas:
%s
Como abrir: dê dois cliques em index.html (página 1). Os botões ligados a outras páginas já levam até elas.
Para publicar: suba a pasta inteira (todos os .html e as pastas assets*) para qualquer hospedagem de site estático.
Gerado em %s.
"""


def exportar_projeto(pastas, nome="site"):
    """(10/11 22:12) Várias páginas (uma pasta de trabalho cada) num ZIP só: a 1ª vira index.html (assets/),
    a k-ésima vira pagina-k.html (assets_pk/). Os links entre páginas ("../<id>/index.html") viram o arquivo certo."""
    arquivos = {}
    ids = [os.path.basename(os.path.abspath(p)) for p in pastas]
    for k, pasta in enumerate(pastas, 1):
        arquivos[ids[k - 1]] = "index.html" if k == 1 else "pagina-%d.html" % k
    buf = io.BytesIO()
    lista = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k, pasta in enumerate(pastas, 1):
            pasta = os.path.abspath(pasta)
            with open(os.path.join(pasta, "index.html"), encoding="utf-8") as fh:
                html = _limpar_versao(fh.read())
            html = _embutir_mapas(html, pasta)
            refs = _referencias(html, pasta)
            pref = "assets/" if k == 1 else "assets_p%d/" % k
            if k > 1:
                html = REF.sub(lambda m: pref + m.group(0)[len("assets/"):], html)
            for idt, alvo in arquivos.items():
                html = html.replace("../%s/index.html" % idt, alvo)
            z.writestr(arquivos[ids[k - 1]], html)
            for rel in refs:
                z.write(os.path.join(pasta, rel.replace("/", os.sep)), pref + rel[len("assets/"):])
            lista.append("  %s  ←  %s" % (arquivos[ids[k - 1]], _nome(pasta)))
        z.writestr("LEIA-ME.txt", LEIA_PROJ % ("\n".join(lista), time.strftime("%d/%m/%Y %H:%M")))
    n = re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFKD", nome or "site").encode("ascii", "ignore").decode()).strip("_") or "site"
    return _nome_cis("_%dpaginas" % len(pastas)) + ".zip", buf.getvalue()
