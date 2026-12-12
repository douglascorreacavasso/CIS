# -*- coding: utf-8 -*-
"""Componentes de site do CIS (12/11, Douglas): carrossel, galeria, lista, abas, acordeão, formulários, botão com senha,
contador, barras, linha do tempo, preços, janela, menu, contagem regressiva, depoimentos, cartões 3D, teclas, efeitos
do mouse, voltar ao topo, barra de leitura, bloco de texto, vídeo. Tudo sem bibliotecas de fora (HTML + CSS + JS puro).
Cada um tem efeito de ENTRADA (ao rolar até ele) e REAÇÃO (passar o mouse / clicar). O catálogo é web/componentes.json.
"""
import html
import json
import re
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
_CAT = None


def catalogo():
    global _CAT
    if _CAT is None:
        with open(os.path.join(AQUI, "web", "componentes.json"), encoding="utf-8") as f:
            _CAT = json.load(f)
    return _CAT


def cfg_de(el):
    """Configuração do componente com os padrões do catálogo."""
    c = dict(el.get("comp") or {})
    t = catalogo()["tipos"].get(c.get("tipo"), {})
    for k, _n, _tp, d, *_ in t.get("campos", []):
        c.setdefault(k, d)
    for k, d in (t.get("inicio") or {}).items():       # (07/12) efeitos 3D e peças de jogo: sem entrada nem reação por padrão
        c.setdefault(k, d)
    c.setdefault("entrada", "subir")
    c.setdefault("reacao", "levantar")
    return c


def _e(t):
    return html.escape(str(t if t is not None else ""), quote=True)


def _linhas(txt):
    return [[p.strip() for p in l.split("|")] for l in str(txt or "").split("\n") if l.strip()]


def _corpo(tp, c, id_):
    L = _linhas(c.get("itens"))
    if tp == "carrossel":
        sl = []
        for i, it in enumerate(L):
            txt, img = (it + ["", ""])[:2]
            bg = ' style="background-image:url(\'%s\')"' % _e(img) if img else ""
            sl.append('<div class="cc-slide%s"%s><span>%s</span></div>' % (" on" if i == 0 else "", bg, _e(txt)))
        return ('<div class="cc-trilho">%s</div>' % "".join(sl)
                + ('<button class="cc-seta cc-ant" aria-label="anterior">‹</button><button class="cc-seta cc-prox" aria-label="próximo">›</button>' if c.get("setas") else "")
                + ('<div class="cc-bolas">%s</div>' % "".join('<i data-i="%d"></i>' % i for i in range(len(L))) if c.get("bolinhas") else ""))
    if tp == "galeria":
        return '<div class="cc-grade" style="--col:%d">%s</div>' % (max(1, int(c.get("colunas") or 3)), "".join(
            '<figure data-i="%d"><img src="%s" alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>' % (i, _e(it[0]), _e((it + [""])[1]), _e((it + [""])[1]))
            for i, it in enumerate(L)) or '<p class="cc-vazio">Ponha as imagens (uma por linha) no painel.</p>')
    if tp == "lista":
        m = c.get("marcador") or "check"
        return '<ul class="cc-ul cc-m-%s%s" style="--col:%d">%s</ul>' % (m, " cc-cart" if c.get("cartoes") else "", max(1, int(c.get("colunas") or 1)),
                                                                         "".join('<li style="--k:%d">%s</li>' % (i, _e(it[0])) for i, it in enumerate(L)))
    if tp == "abas":
        return ('<div class="cc-abas-t cc-e-%s">%s</div>' % (_e(c.get("estilo")), "".join('<button class="%s" data-i="%d">%s</button>' % ("on" if i == 0 else "", i, _e(it[0])) for i, it in enumerate(L)))
                + "".join('<div class="cc-aba%s">%s</div>' % (" on" if i == 0 else "", _e((it + [""])[1])) for i, it in enumerate(L)))
    if tp == "acordeao":
        return "".join('<details class="cc-ac"%s><summary>%s</summary><div>%s</div></details>' % (" open" if i == 0 else "", _e(it[0]), _e((it + [""])[1])) for i, it in enumerate(L))
    if tp == "formulario":
        return _formulario(c, id_)
    if tp == "senha":
        return ('<button class="cc-btn">🔒 %s</button><div class="cc-senha" hidden><input type="password" placeholder="senha" aria-label="senha"><button class="cc-btn cc-ok">entrar</button><small></small></div>'
                '<div class="cc-escondido" hidden>%s</div>' % (_e(c.get("texto")), _e(c.get("conteudo"))))
    if tp == "contador":
        return '<div class="cc-nums">%s</div>' % "".join('<div><b data-n="%s">0</b><span>%s</span></div>' % (_e(it[0]), _e((it + [""])[1])) for it in L)
    if tp == "progresso":
        if c.get("estilo") == "circulo":
            return '<div class="cc-circs">%s</div>' % "".join('<div class="cc-circ" style="--p:%s"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.9"/><circle class="v" cx="18" cy="18" r="15.9"/></svg><b>%s%%</b><span>%s</span></div>' % (_e((it + ["0"])[1]), _e((it + ["0"])[1]), _e(it[0])) for it in L)
        return "".join('<div class="cc-barra"><span>%s</span><div><i style="--p:%s%%"></i></div><b>%s%%</b></div>' % (_e(it[0]), _e((it + ["0"])[1]), _e((it + ["0"])[1])) for it in L)
    if tp == "linha_tempo":
        return '<div class="cc-lt cc-lt-%s">%s</div>' % (_e(c.get("lado")), "".join('<div class="cc-lt-i" style="--k:%d"><b>%s</b><h4>%s</h4><p>%s</p></div>' % (i, _e(it[0]), _e((it + ["", ""])[1]), _e((it + ["", "", ""])[2])) for i, it in enumerate(L)))
    if tp == "precos":
        return '<div class="cc-planos">%s</div>' % "".join(
            '<div class="cc-plano%s"><h4>%s</h4><b>%s</b><ul>%s</ul><button class="cc-btn">%s</button></div>' % (
                " dest" if (it + ["", "", "", ""])[3] else "", _e(it[0]), _e((it + [""])[1]),
                "".join("<li>%s</li>" % _e(x.strip()) for x in (it + ["", "", ""])[2].split(";") if x.strip()), _e(c.get("botao"))) for it in L)
    if tp == "modal":
        return ('<button class="cc-btn">%s</button><dialog class="cc-dlg"><form method="dialog"><button class="cc-x" aria-label="fechar">×</button></form><h3>%s</h3><p>%s</p></dialog>'
                % (_e(c.get("texto")), _e(c.get("titulo")), _e(c.get("conteudo"))))
    if tp == "menu":
        return ('<nav class="cc-nav cc-e-%s"><button class="cc-ham" aria-label="menu">☰</button><div class="cc-links">%s</div></nav>'
                % (_e(c.get("estilo")), "".join('<a href="%s">%s</a>' % (_e((it + ["#"])[1]), _e(it[0])) for it in L)))
    if tp == "regressiva":
        return '<div class="cc-reg cc-e-%s">%s</div>' % (_e(c.get("estilo")), "".join('<div><b data-u="%s">00</b><span>%s</span></div>' % (u, n) for u, n in (("d", "dias"), ("h", "horas"), ("m", "min"), ("s", "seg"))))
    if tp == "depoimentos":
        return "".join('<blockquote class="cc-dep%s">“%s”<cite>%s</cite></blockquote>' % (" on" if i == 0 else "", _e(it[0]), _e((it + [""])[1])) for i, it in enumerate(L))
    if tp == "cartoes":
        return '<div class="cc-cards">%s</div>' % "".join('<div class="cc-card"><div class="f">%s</div><div class="v">%s</div></div>' % (_e(it[0]), _e((it + [""])[1])) for it in L)
    if tp == "teclas":
        return '<div class="cc-teclas">%s</div>' % "".join('<span><kbd>%s</kbd> %s</span>' % (_e(it[0]), _e((it + ["", ""])[2] if (it + [""])[1] == "mensagem" else (it + [""])[1])) for it in L) if c.get("dica") else ""
    if tp == "mouse":
        return "<canvas class=\"cc-cv\"></canvas>"
    if tp == "carregamento":
        return carregamento_html(c)
    if tp == "topo":
        return '<button class="cc-btn cc-topo-b" aria-label="voltar ao topo">%s</button>' % _e(c.get("texto"))
    if tp == "leitura":
        return '<i class="cc-ler"></i>'
    if tp == "texto_rico":
        return '<h3>%s</h3><p>%s</p>' % (_e(c.get("titulo")), _e(c.get("texto")).replace("\n", "<br>"))
    if tp == "janelas":
        return '<div class="cc-orb">%s</div>' % "".join(
            '<a class="cc-jan" href="%s" data-k="%d"><span class="cc-jan-in"%s></span>%s</a>' % (
                _e(it[1] if len(it) > 1 and it[1] else "#"), i, (' style="background-image:url(\'%s\')"' % _e(it[2])) if len(it) > 2 and it[2] else "",
                ('<b>%s</b>' % _e(it[0])) if c.get("rotulo") else "") for i, it in enumerate(L))
    if tp == "efeito_video":
        # (15/11) efeito reproduzido de um vídeo marcado para o CIS (web/efeitos_videos/<nome>/index.html), numa área
        # do site; variações: cor (matiz), saturação, brilho, forma do recorte e se passa clique para o site de baixo
        nome = re.sub(r"[^a-z0-9_]", "", str(c.get("efeito") or ""))
        forma = {"retangulo": "none", "arredondado": "inset(0 round 1.2em)", "circulo": "circle(49% at 50% 50%)",
                 "triangulo": "polygon(50% 3%,97% 95%,3% 95%)", "hexagono": "polygon(25% 4%,75% 4%,99% 50%,75% 96%,25% 96%,1% 50%)"}.get(c.get("recorte") or "retangulo", "none")
        filtro = "hue-rotate(%ddeg) saturate(%d%%) brightness(%d%%)" % (int(float(c.get("matiz") or 0)), int(float(c.get("saturacao") or 100)), int(float(c.get("brilho") or 100)))
        return ('<iframe class="cc-ev" src="efeitos/%s/index.html" title="%s" loading="lazy" style="filter:%s;clip-path:%s;%s"></iframe>'
                % (_e(nome), _e(nome), filtro, forma, "" if c.get("clicavel", True) else "pointer-events:none"))
    if tp == "minijogo":
        # (15/11, lista do doug: "ferramentas para dar um mini joguinho no site") placar + área de jogo + botão
        return ('<div class="cc-mj"><div class="cc-mj-topo"><b class="cc-mj-tit">%s</b><span>pontos <b data-p>0</b></span>'
                '<span>tempo <b data-t>-</b></span><span>recorde <b data-r>0</b></span></div><div class="cc-mj-area"></div>'
                '<div class="cc-mj-fim"><p></p><button class="cc-btn">%s</button></div></div>') % (_e(c.get("titulo")), _e(c.get("botao") or "Jogar"))
    if tp == "video":
        return '<video src="%s" %s%s playsinline controls preload="metadata"></video>' % (_e(c.get("src")), "autoplay muted " if c.get("auto") else "", "loop" if c.get("repetir") else "")
    return ""


MODELOS = {
    "contato": "Nome::*\nE-mail:email:*\nTelefone:tel\nMensagem:area:*",
    "newsletter": "E-mail:email:*",
    "curriculo": "Nome completo::*\nE-mail:email:*\nTelefone:tel:*\nCPF:cpf\nData de nascimento:data\nCEP:cep\nCargo desejado::*\nFormação:escolha(Ensino médio/Técnico/Superior/Pós-graduação)\nExperiência:area\nLinkedIn ou portfólio:url\nCurrículo (PDF):arquivo",
    "login": "E-mail:email:*\nSenha:senha:*",
    "orcamento": "Nome::*\nE-mail:email:*\nTelefone:tel\nEmpresa\nCNPJ:cnpj\nServiço:escolha(Site/Loja virtual/Aplicativo/Outro):*\nVerba aproximada:numero\nDetalhes:area",
    "inscricao": "Nome::*\nE-mail:email:*\nTelefone:tel:*\nCPF:cpf:*\nData:data\nComo soube:escolha(Instagram/Amigo/Google/Outro)",
    "pesquisa": "Nota geral:nota:*\nO que mais gostou:area\nIndicaria para um amigo:escolha(Sim/Talvez/Não):*\nE-mail (opcional):email",
}
TIPOS_INPUT = {"email": "email", "tel": "tel", "cpf": "text", "cnpj": "text", "cep": "text", "data": "date", "numero": "number", "url": "url", "senha": "password", "texto": "text", "": "text"}


def _formulario(c, id_):
    src = c.get("campos") if c.get("modelo") == "personalizado" else MODELOS.get(c.get("modelo"), MODELOS["contato"])
    out = ['<form class="cc-form" novalidate>']
    if c.get("titulo"):
        out.append("<h3>%s</h3>" % _e(c["titulo"]))
    for i, ln in enumerate([l for l in str(src or "").split("\n") if l.strip()]):
        p = [x.strip() for x in ln.split(":")]
        nome, tp, obr = p[0], (p[1] if len(p) > 1 else "").lower(), (len(p) > 2 and p[2].startswith("*")) or ln.strip().endswith("*")
        nome = nome.rstrip("*").strip()
        fid = "%s_c%d" % (id_, i)
        r = " required" if obr else ""
        lab = '<label for="%s">%s%s</label>' % (fid, _e(nome), " *" if obr else "")
        if tp == "area":
            ctl = '<textarea id="%s" name="%s" rows="3"%s></textarea>' % (fid, _e(nome), r)
        elif tp.startswith("escolha"):
            ops = tp[tp.find("(") + 1:tp.rfind(")")].split("/") if "(" in tp else []
            ops = [o for o in (p[1][p[1].find("(") + 1:p[1].rfind(")")].split("/") if "(" in p[1] else ops)]
            ctl = '<select id="%s" name="%s"%s><option value="">escolha…</option>%s</select>' % (fid, _e(nome), r, "".join("<option>%s</option>" % _e(o) for o in ops))
        elif tp == "nota":
            ctl = '<div class="cc-nota" data-nome="%s">%s<input type="hidden" name="%s"%s></div>' % (_e(nome), "".join('<button type="button" data-v="%d">★</button>' % k for k in range(1, 6)), _e(nome), r)
        elif tp == "arquivo":
            ctl = '<input id="%s" name="%s" type="file"%s>' % (fid, _e(nome), r)
        else:
            ctl = '<input id="%s" name="%s" type="%s" data-mask="%s"%s>' % (fid, _e(nome), TIPOS_INPUT.get(tp, "text"), _e(tp), r)
        out.append('<div class="cc-campo">%s%s<small class="cc-erro"></small></div>' % (lab, ctl))
    out.append('<button class="cc-btn" type="submit">%s</button><p class="cc-msg" hidden></p></form>' % _e(c.get("botao") or "Enviar"))
    return "".join(out)


FORMAS_SVG = {
    "circulo": '<circle cx="50" cy="50" r="40" pathLength="100"/>',
    "quadrado": '<rect x="12" y="12" width="76" height="76" rx="8" pathLength="100"/>',
    "triangulo": '<polygon points="50,8 93,88 7,88" pathLength="100"/>',
    "hexagono": '<polygon points="27,10 73,10 96,50 73,90 27,90 4,50" pathLength="100"/>',
    "estrela": '<polygon points="50,4 61,37 96,37 68,58 79,92 50,71 21,92 32,58 4,37 39,37" pathLength="100"/>',
}


def carregamento_html(c):
    """(12/11, Douglas) tela de carregamento: forma editável (círculo, quadrado, triângulo, hexágono, estrela, barras,
    pontos ou o contorno da tela) e estilo (girar, pulsar, traçar, encher pelo % real das imagens carregadas)."""
    forma = c.get("forma") or "circulo"
    if forma == "barras":
        dentro = '<div class="cc-cg-barras">%s</div>' % "".join('<i style="--k:%d"></i>' % k for k in range(5))
    elif forma == "pontos":
        dentro = '<div class="cc-cg-pontos">%s</div>' % "".join('<i style="--k:%d"></i>' % k for k in range(3))
    elif forma == "contorno":
        dentro = ""
    else:
        f = FORMAS_SVG.get(forma, FORMAS_SVG["circulo"])
        dentro = '<svg class="cc-cg-svg" viewBox="0 0 100 100"><g class="fundo">%s</g><g class="frente">%s</g></svg>' % (f, f)
    borda = '<svg class="cc-cg-borda" preserveAspectRatio="none" viewBox="0 0 100 100"><rect x="0.5" y="0.5" width="99" height="99" pathLength="100"/></svg>' if forma == "contorno" else ""
    return ('<div class="cc-cg cc-cg-%s cc-cg-e-%s cc-cg-s-%s" style="--cgc:%s;--cgf:%s;--cgo:%s;--cgt:%spx">%s<div class="cc-cg-meio">%s'
            '<div class="cc-cg-txt">%s <b class="cc-cg-pc"%s>0%%</b></div></div></div>') % (
        _e(forma), _e(c.get("estilo") or "girar"), _e(c.get("saida") or "sumir"), _e(c.get("cor") or "#b48aff"), _e(c.get("fundo") or "#0b0a1c"),
        max(0.0, min(1.0, float(c.get("opacidade") if c.get("opacidade") is not None else 100) / 100.0)), int(float(c.get("tamanho") or 72)),
        borda, dentro, _e(c.get("texto") or ""), "" if c.get("porcento", True) else ' hidden')


def html_de(el):
    c = cfg_de(el)
    tp = c.get("tipo")
    x, y, w, h = [float(v) for v in (el.get("caixa") or [0, 0, .2, .1])]
    if tp in TIPOS_3D or tp in TIPOS_JOGO:
        # (07/12, Claude) EFEITOS 3D e PEÇAS DE MINI JOGO: o desenho é montado no site por assets/fx_3d.js e assets/jogo_site.js
        # (código próprio, sem biblioteca); aqui vai só a caixa, a configuração e o recorte da imagem (quando usa)
        cfg3 = {k: c.get(k) for k, *_ in catalogo()["tipos"][tp].get("campos", [])}
        cfg3["tipo"] = tp
        if el.get("_recorte"):
            cfg3["img"] = el["_recorte"]
        est3 = "left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%" % (x * 100, y * 100, w * 100, h * 100)
        if c.get("cor1"):
            est3 += ";--cc1:%s" % c["cor1"]
        if c.get("cor2"):
            est3 += ";--cc2:%s" % c["cor2"]
        if c.get("escala"):
            est3 += ";--ccf:%s" % float(c["escala"])
        return '<div class="cc cc-%s cc-in-%s cc-hv-nenhuma" id="%s" %s="%s" data-cfg="%s" style="%s"></div>' % (
            tp, c.get("entrada") or "nenhum", _e(el.get("id")), "data-x3" if tp in TIPOS_3D else "data-jg", tp, _e(json.dumps(cfg3, ensure_ascii=False)), est3)
    cfg = {k: c.get(k) for k in ("minimo", "maximo", "tipo", "efeito", "tempo", "arrastar", "um_so", "acao", "email", "obrigado", "destino", "tentativas", "prefixo", "sufixo", "data", "fim", "abrir", "fixo", "itens", "todo", "cor", "altura", "virar", "auto", "forma", "inclinacao", "tamanho", "horario", "pausar", "brilho", "girar_forma", "arranjo", "alternar", "modo", "dificuldade", "botao")}
    if tp == "senha":
        import hashlib
        cfg["h"] = hashlib.sha256(str(c.get("senha") or "").encode()).hexdigest()
    estilo = "left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%" % (x * 100, y * 100, w * 100, h * 100)
    if c.get("cor1"):
        estilo += ";--cc1:%s" % c["cor1"]
    if c.get("cor2"):
        estilo += ";--cc2:%s" % c["cor2"]
    if c.get("escala"):
        estilo += ";--ccf:%s" % float(c["escala"])
    cls = "cc cc-%s cc-in-%s cc-hv-%s cc-ef-%s" % (tp, c.get("entrada") or "nenhum", c.get("reacao") or "nenhuma", c.get("efeito") or "x")
    return '<div class="%s" id="%s" data-cfg="%s" style="%s">%s</div>' % (cls, _e(el.get("id")), _e(json.dumps(cfg, ensure_ascii=False)), estilo, _corpo(tp, c, _e(el.get("id"))))


def compat(els):
    vistos = []
    for e in els:
        t = catalogo()["tipos"].get((e.get("comp") or {}).get("tipo"), {})
        for x in t.get("compat", []):
            if x not in vistos:
                vistos.append(x)
    vistos += ["unidades cqw (Chrome/Edge 105+, Firefox 110+, Safari 16+; nos mais antigos usa tamanho fixo)", "backdrop-filter (Firefox 103+; Safari com -webkit-)"]
    return vistos


def _resolver_paginas(el, pasta):
    """Janelas: 'página' pode ser o id de outro trabalho do projeto. Vira link ../<id>/index.html e a imagem dela (pequena)
    é copiada para assets/ deste site (funciona também no site exportado)."""
    c = el.get("comp") or {}
    if c.get("tipo") != "janelas" or not pasta:
        return el
    import glob, cv2
    saidas = os.path.dirname(os.path.abspath(pasta))
    out = []
    for it in _linhas(c.get("itens")):
        it = (it + ["", "", ""])[:3]
        pid = os.path.basename(it[1])
        dd = os.path.join(saidas, pid)
        if pid and os.path.isdir(dd) and not it[1].startswith(("http", "#", "/")):
            if not it[2]:
                fonte = (glob.glob(os.path.join(dd, "entrada.*")) or [None])[0]
                im = cv2.imread(fonte) if fonte else None
                if im is not None:
                    f = 520.0 / max(im.shape[:2])
                    im = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else im
                    import hashlib
                    nome = "janela_%s.jpg" % hashlib.md5(pid.encode()).hexdigest()[:12]
                    cv2.imwrite(os.path.join(pasta, "assets", nome), im, [cv2.IMWRITE_JPEG_QUALITY, 84])
                    it[2] = "assets/" + nome
            it[1] = "../%s/index.html" % pid
        out.append(" | ".join(it))
    e2 = dict(el); e2["comp"] = dict(c, itens="\n".join(out))
    return e2


def _copiar_efeitos(cs, pasta):
    """(15/11) Efeitos dos vídeos usados na página vão junto com o site (pasta efeitos/), para funcionar exportado."""
    if not pasta:
        return
    import shutil
    for e in cs:
        c = e.get("comp") or {}
        if c.get("tipo") != "efeito_video":
            continue
        nome = re.sub(r"[^a-z0-9_]", "", str(c.get("efeito") or ""))
        src = os.path.join(AQUI, "web", "efeitos_videos", nome)
        if nome and os.path.isdir(src):
            dst = os.path.join(pasta, "efeitos", nome)
            os.makedirs(dst, exist_ok=True)
            shutil.copy2(os.path.join(src, "index.html"), os.path.join(dst, "index.html"))


TIPOS_3D = ("tilt3d", "virar3d", "camada3d", "cubo3d", "anel3d", "rolagem3d")
TIPOS_JOGO = ("jogo_botao", "placar", "vidas", "cronometro", "alvo", "peca_arrastar", "zona_soltar", "colisao", "quiz", "roleta", "barra_jogo_prog")
_COM_RECORTE = ("tilt3d", "virar3d", "camada3d", "cubo3d", "anel3d", "rolagem3d", "alvo", "peca_arrastar")


def _recortes(cs, pasta, img):
    """(07/12) o pedaço da imagem marcado vira o desenho da peça (assets/pc_<id>.png|jpg). Sem imagem, ou pedaço liso (página
    do zero), a peça usa o desenho próprio (cor e texto)."""
    out = []
    if not pasta:
        return cs
    for e in cs:
        c = e.get("comp") or {}
        if c.get("tipo") not in _COM_RECORTE or c.get("usar_imagem") is False:
            out.append(e)
            continue
        try:
            import cv2
            import numpy as np
            if img is None:
                import glob
                fonte = (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
                img = cv2.imdecode(np.fromfile(fonte, np.uint8), cv2.IMREAD_COLOR) if fonte else None
            if img is None:
                out.append(e)
                continue
            H, W = img.shape[:2]
            x, y, w, h = [float(v) for v in e.get("caixa")]
            x0, y0 = int(max(0, round(x * W))), int(max(0, round(y * H)))
            x1, y1 = int(min(W, round((x + w) * W))), int(min(H, round((y + h) * H)))
            rec = img[y0:y1, x0:x1, :3]
            if rec.size == 0 or min(rec.shape[:2]) < 4 or float(rec.reshape(-1, 3).std(axis=0).max()) < 4.0:
                out.append(e)
                continue
            f = 1600.0 / max(rec.shape[:2])
            if f < 1:
                rec = cv2.resize(rec, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            ext = ".jpg" if rec.shape[0] * rec.shape[1] > 160000 else ".png"
            nome = "pc_%s%s" % (re.sub(r"[^A-Za-z0-9_]", "", str(e.get("id"))), ext)
            os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)
            ok, buf = cv2.imencode(ext, rec, [cv2.IMWRITE_JPEG_QUALITY, 92] if ext == ".jpg" else [])
            if ok:
                buf.tofile(os.path.join(pasta, "assets", nome))
                e = dict(e, _recorte="assets/" + nome)
        except Exception:
            import traceback; traceback.print_exc()
        out.append(e)
    return out


def _scripts_novos(pagina, cs, pasta):
    """copia para o site (assets/) só o motor que a página usa: efeitos 3D e/ou peças de jogo"""
    import shutil
    tipos = {(e.get("comp") or {}).get("tipo") for e in cs}
    for nomes, arq in ((TIPOS_3D, "fx_3d.js"), (TIPOS_JOGO, "jogo_site.js")):
        if not tipos & set(nomes):
            continue
        if pasta:
            try:
                os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)
                shutil.copyfile(os.path.join(AQUI, "web", arq), os.path.join(pasta, "assets", arq))
            except Exception:
                import traceback; traceback.print_exc()
        pagina = pagina.replace("</body>", '<script src="assets/%s"></script>\n</body>' % arq, 1)
    return pagina


def aplicar(pagina, els, pasta=None, img=None):
    cs = [_resolver_paginas(e, pasta) for e in els if e.get("tipo") == "componente" and not e.get("ignorar")]
    if not cs:
        return pagina
    _copiar_efeitos(cs, pasta)
    cs = _recortes(cs, pasta, img)
    bloco = '<div class="cc-camada">%s</div>\n' % "\n".join(html_de(e) for e in cs)
    pagina = pagina.replace("</main>", bloco + "</main>", 1)
    nota = "<!-- CIS: componentes sem bibliotecas de fora. Compatibilidade (o site continua funcionando, só o efeito muda):\n  - " + "\n  - ".join(compat(cs)) + "\n-->\n"
    pagina = pagina.replace("<head>", "<head>\n" + nota, 1) if "<head>" in pagina else nota + pagina
    pagina = pagina.replace("</style>", CSS + "\n</style>", 1)
    pagina = pagina.replace("</body>", "<script>" + JS + "</script>\n</body>", 1)
    pagina = _scripts_novos(pagina, cs, pasta)
    return pagina


CSS = r"""
/* ===== (12/11) componentes do CIS ===== */
.palco{container-type:inline-size}
.cc-camada{position:absolute;inset:0;pointer-events:none;z-index:9000}
.cc{--cc1:#b48aff;--cc2:#5ee0ff;--cct:#f4f1ff;--ccb:rgba(22,18,54,.58);--ccf:1;position:absolute;pointer-events:auto;box-sizing:border-box;color:var(--cct);
  font:500 14px/1.4 'Segoe UI',system-ui,sans-serif;font-size:calc(1.05cqw * var(--ccf));overflow:hidden;border-radius:1.1em}
.cc *{box-sizing:border-box}.cc h3{margin:.2em 0 .4em;font-size:1.35em}.cc h4{margin:.2em 0;font-size:1.1em}.cc p{margin:.3em 0}
.cc-btn{font:inherit;color:#fff;border:1px solid color-mix(in srgb,var(--cc1) 70%,#fff 0%);background:linear-gradient(135deg,var(--cc1),var(--cc2));padding:.55em 1.2em;border-radius:999px;cursor:pointer;position:relative;overflow:hidden;transition:transform .25s,box-shadow .25s,filter .25s}
.cc-vidro,.cc-form,.cc-plano,.cc-ac,.cc-nav,.cc-reg>div,.cc-nums>div,.cc-card .f,.cc-card .v,.cc-dlg,.cc-lt-i,.cc-cart li{background:var(--ccb);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);border:1px solid rgba(255,255,255,.14);border-radius:.9em}
/* entrada (ao rolar até ele) */
.cc[class*="cc-in-"]:not(.cc-in-nenhum){transition:opacity .9s cubic-bezier(.2,.7,.2,1),transform .9s cubic-bezier(.2,.7,.2,1),filter .9s,clip-path .9s}
.cc-in-surgir:not(.cc-vis){opacity:0}.cc-in-subir:not(.cc-vis){opacity:0;transform:translateY(12%)}.cc-in-descer:not(.cc-vis){opacity:0;transform:translateY(-12%)}
.cc-in-esquerda:not(.cc-vis){opacity:0;transform:translateX(-14%)}.cc-in-direita:not(.cc-vis){opacity:0;transform:translateX(14%)}
.cc-in-zoom:not(.cc-vis){opacity:0;transform:scale(.8)}.cc-in-zoom_fora:not(.cc-vis){opacity:0;transform:scale(1.25)}.cc-in-girar:not(.cc-vis){opacity:0;transform:rotate(-12deg) scale(.9)}
.cc-in-virar3d:not(.cc-vis){opacity:0;transform:perspective(800px) rotateX(70deg)}.cc-in-desfocar:not(.cc-vis){opacity:0;filter:blur(14px)}
.cc-in-cortina:not(.cc-vis){clip-path:inset(0 100% 0 0)}.cc-in-cortina{clip-path:inset(0 0 0 0)}
.cc-in-elastico.cc-vis{animation:ccElast .9s both}.cc-in-elastico:not(.cc-vis){opacity:0}.cc-in-quique.cc-vis{animation:ccQuique .9s both}.cc-in-quique:not(.cc-vis){opacity:0}
.cc-in-luz.cc-vis{animation:ccLuz 1.4s both}.cc-in-luz:not(.cc-vis){opacity:0}
.cc-in-onda li,.cc-in-onda .cc-lt-i,.cc-in-onda .cc-plano,.cc-in-onda .cc-card,.cc-in-onda .cc-nums>div{opacity:0;transform:translateY(20px);transition:.6s calc(var(--k,0) * .12s)}
.cc-in-onda.cc-vis li,.cc-in-onda.cc-vis .cc-lt-i,.cc-in-onda.cc-vis .cc-plano,.cc-in-onda.cc-vis .cc-card,.cc-in-onda.cc-vis .cc-nums>div{opacity:1;transform:none}
@keyframes ccElast{0%{opacity:0;transform:scale(.5)}60%{opacity:1;transform:scale(1.08)}80%{transform:scale(.97)}100%{transform:none}}
@keyframes ccQuique{0%{opacity:0;transform:translateY(-40%)}50%{opacity:1;transform:translateY(0)}70%{transform:translateY(-8%)}100%{transform:none}}
@keyframes ccLuz{0%{opacity:0;filter:brightness(3) blur(6px)}100%{opacity:1;filter:none}}
/* reações (passar o mouse / clicar) nos botões e cartões do componente */
.cc-hv-levantar :is(.cc-btn,.cc-card,.cc-plano,figure):hover{transform:translateY(-4px);box-shadow:0 10px 24px rgba(0,0,0,.35)}
.cc-hv-brilho :is(.cc-btn,.cc-plano,figure):hover{box-shadow:0 0 18px var(--cc1),0 0 36px var(--cc2)}
.cc-hv-neon :is(.cc-btn):hover{background:transparent;color:var(--cc2);text-shadow:0 0 6px var(--cc2),0 0 16px var(--cc2);box-shadow:inset 0 0 10px var(--cc2),0 0 14px var(--cc2)}
.cc-hv-pulsar :is(.cc-btn):hover{animation:ccPuls 1s infinite}.cc-hv-tremer :is(.cc-btn):hover{animation:ccTreme .35s 2}.cc-hv-balancar :is(.cc-btn):hover{animation:ccBal .8s infinite}
.cc-hv-gradiente .cc-btn{background-size:250% 100%;background-image:linear-gradient(90deg,var(--cc1),var(--cc2),var(--cc1))}.cc-hv-gradiente .cc-btn:hover{animation:ccGrad 1.6s linear infinite}
.cc-hv-borda .cc-btn{background:transparent}.cc-hv-borda .cc-btn::after{content:"";position:absolute;inset:0;border-radius:inherit;border:2px solid var(--cc2);clip-path:inset(0 100% 100% 0);transition:clip-path .6s}.cc-hv-borda .cc-btn:hover::after{clip-path:inset(0 0 0 0)}
.cc-hv-vidro .cc-btn::before{content:"";position:absolute;top:0;left:-60%;width:40%;height:100%;background:linear-gradient(100deg,transparent,rgba(255,255,255,.5),transparent);transform:skewX(-20deg);transition:left .7s}.cc-hv-vidro .cc-btn:hover::before{left:130%}
.cc-hv-afundar .cc-btn:active{transform:translateY(2px) scale(.96);box-shadow:inset 0 3px 8px rgba(0,0,0,.4)}
.cc-hv-cor .cc-btn:hover{filter:hue-rotate(60deg) saturate(1.3)}.cc-hv-sombra .cc-btn:hover{box-shadow:6px 6px 0 var(--cc2),12px 12px 0 color-mix(in srgb,var(--cc1) 50%,transparent)}
.cc-hv-contorno .cc-btn{animation:ccCont 2s infinite}.cc-hv-girar .cc-btn:hover{transform:rotate(-4deg) scale(1.04)}
@keyframes ccPuls{50%{transform:scale(1.07)}}@keyframes ccTreme{25%{transform:translateX(-3px)}75%{transform:translateX(3px)}}@keyframes ccBal{25%{transform:rotate(3deg)}75%{transform:rotate(-3deg)}}
@keyframes ccGrad{to{background-position:-250% 0}}@keyframes ccCont{0%,100%{box-shadow:0 0 0 0 color-mix(in srgb,var(--cc2) 70%,transparent)}50%{box-shadow:0 0 0 .5em transparent}}
.cc-onda-clk{position:absolute;border-radius:50%;background:rgba(255,255,255,.55);transform:scale(0);animation:ccRip .6s ease-out forwards;pointer-events:none}@keyframes ccRip{to{transform:scale(4);opacity:0}}
.cc-conf{position:fixed;width:8px;height:8px;pointer-events:none;z-index:99999;border-radius:2px}
/* carrossel */
.cc-carrossel{background:var(--ccb)}.cc-trilho{position:absolute;inset:0;perspective:1200px}
.cc-slide{position:absolute;inset:0;display:flex;align-items:flex-end;padding:1.4em;background:center/cover no-repeat;transition:transform .8s cubic-bezier(.5,.1,.2,1),opacity .8s;opacity:0}
.cc-slide span{font-size:1.4em;font-weight:600;text-shadow:0 2px 10px #000}.cc-slide.on{opacity:1;z-index:2}
.cc-ef-deslizar .cc-slide{opacity:1;transform:translateX(100%)}.cc-ef-deslizar .cc-slide.on{transform:none}.cc-ef-deslizar .cc-slide.ant{transform:translateX(-100%)}
.cc-ef-zoom .cc-slide{transform:scale(1.3)}.cc-ef-zoom .cc-slide.on{transform:none}
.cc-ef-cubo .cc-trilho{transform-style:preserve-3d}.cc-ef-cubo .cc-slide{opacity:1;backface-visibility:hidden;transform:rotateY(90deg) translateZ(30cqw);transform-origin:50% 50% -10cqw}.cc-ef-cubo .cc-slide.on{transform:none}.cc-ef-cubo .cc-slide.ant{transform:rotateY(-90deg)}
.cc-ef-coverflow .cc-slide{opacity:.5;transform:translateX(60%) rotateY(-55deg) scale(.7)}.cc-ef-coverflow .cc-slide.on{opacity:1;transform:none}.cc-ef-coverflow .cc-slide.ant{transform:translateX(-60%) rotateY(55deg) scale(.7)}
.cc-seta{position:absolute;top:50%;transform:translateY(-50%);z-index:5;font:700 1.8em/1 sans-serif;color:#fff;background:rgba(0,0,0,.35);border:0;border-radius:50%;width:1.6em;height:1.6em;cursor:pointer}.cc-ant{left:.4em}.cc-prox{right:.4em}
.cc-bolas{position:absolute;bottom:.6em;left:0;right:0;display:flex;justify-content:center;gap:.4em;z-index:5}.cc-bolas i{width:.6em;height:.6em;border-radius:50%;background:rgba(255,255,255,.4);cursor:pointer}.cc-bolas i.on{background:var(--cc2);box-shadow:0 0 8px var(--cc2)}
/* galeria */
.cc-galeria{overflow:auto}.cc-grade{display:grid;grid-template-columns:repeat(var(--col),1fr);gap:.5em}.cc-grade figure{margin:0;position:relative;overflow:hidden;border-radius:.7em;cursor:zoom-in;transition:.3s}
.cc-grade img{width:100%;height:100%;aspect-ratio:1;object-fit:cover;display:block;transition:transform .5s,filter .5s}.cc-grade figcaption{position:absolute;inset:auto 0 0;padding:.4em;background:linear-gradient(transparent,#000a);opacity:0;transition:.3s}
.cc-ef-zoom figure:hover img{transform:scale(1.12)}.cc-ef-escurecer figure:hover img{filter:brightness(.5)}.cc-ef-escurecer figure:hover figcaption{opacity:1}.cc-ef-cinza img{filter:grayscale(1)}.cc-ef-cinza figure:hover img{filter:none}
.cc-ef-inclinar figure:hover{transform:perspective(500px) rotateX(6deg) rotateY(-6deg)}
.cc-luz{position:fixed;inset:0;z-index:99990;background:rgba(0,0,0,.88);display:flex;align-items:center;justify-content:center}.cc-luz img{max-width:90vw;max-height:86vh;border-radius:10px;box-shadow:0 0 40px #000}
.cc-luz button{position:absolute;color:#fff;background:none;border:0;font-size:42px;cursor:pointer}.cc-luz .x{top:10px;right:20px}.cc-luz .a{left:20px}.cc-luz .p{right:20px}
/* lista */
.cc-ul{list-style:none;margin:0;padding:.3em;display:grid;grid-template-columns:repeat(var(--col),1fr);gap:.45em}.cc-ul li{padding:.35em .6em .35em 1.9em;position:relative}
.cc-ul li::before{position:absolute;left:.5em;color:var(--cc2);font-weight:700}.cc-m-check li::before{content:"✓"}.cc-m-ponto li::before{content:"•"}.cc-m-estrela li::before{content:"★"}.cc-m-seta li::before{content:"→"}
.cc-m-numero{counter-reset:n}.cc-m-numero li::before{counter-increment:n;content:counter(n) "."}.cc-m-nenhum li{padding-left:.6em}
/* abas, acordeão */
.cc-abas{background:var(--ccb);padding:.6em}.cc-abas-t{display:flex;gap:.3em;margin-bottom:.6em}.cc-abas-t button{font:inherit;color:inherit;background:transparent;border:1px solid transparent;padding:.35em .9em;border-radius:999px;cursor:pointer}
.cc-abas-t button.on{background:linear-gradient(135deg,var(--cc1),var(--cc2))}.cc-e-linha button{border-radius:0}.cc-e-linha button.on{background:none;border-bottom:2px solid var(--cc2)}.cc-e-caixa button.on{border-radius:.4em}
.cc-aba{display:none;animation:ccLuz .5s}.cc-aba.on{display:block}.cc-acordeao{overflow:auto;display:flex;flex-direction:column;gap:.4em}
.cc-ac summary{cursor:pointer;padding:.55em .8em;font-weight:600;list-style:none}.cc-ac summary::after{content:"+";float:right;color:var(--cc2)}.cc-ac[open] summary::after{content:"–"}.cc-ac div{padding:0 .8em .6em}
/* formulário */
.cc-formulario{overflow:auto}.cc-form{padding:.9em;display:grid;gap:.5em}.cc-campo{display:grid;gap:.15em}.cc-campo label{font-size:.85em;opacity:.85}
.cc-form :is(input,select,textarea){font:inherit;color:#fff;background:rgba(0,0,0,.3);border:1px solid rgba(255,255,255,.22);border-radius:.5em;padding:.45em .6em;outline:none;transition:.2s}
.cc-form :is(input,select,textarea):focus{border-color:var(--cc2);box-shadow:0 0 0 3px color-mix(in srgb,var(--cc2) 30%,transparent)}.cc-form .ruim{border-color:#ff6a7a}.cc-erro{color:#ff9aa6;font-size:.8em;min-height:0}
.cc-form :is(input,select,textarea){width:100%;min-width:0}.cc-form input[type=file]{font-size:.85em}.cc-form option{color:#000}.cc-nota button{font-size:1.4em;background:none;border:0;color:#666;cursor:pointer}.cc-nota button.on{color:#ffd84d}.cc-msg{color:#7dffb0}
/* senha, contador, barras */
.cc-senha{display:flex;gap:.4em;margin-top:.5em;flex-wrap:wrap}.cc-senha input{font:inherit;padding:.4em .6em;border-radius:.5em;border:1px solid #fff4;background:#0006;color:#fff}.cc-senha small{color:#ff9aa6;width:100%}
.cc-escondido{margin-top:.6em;padding:.6em;border-radius:.6em;background:var(--ccb);animation:ccLuz .6s}
.cc-nums{display:flex;gap:.6em;height:100%;align-items:stretch}.cc-nums>div{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:.4em}.cc-nums b{font-size:2.2em;background:linear-gradient(135deg,var(--cc1),var(--cc2));-webkit-background-clip:text;background-clip:text;color:transparent}
.cc-barra{display:grid;grid-template-columns:7em 1fr 3em;align-items:center;gap:.5em;margin:.4em 0}.cc-barra div{height:.7em;border-radius:99px;background:#ffffff1c;overflow:hidden}
.cc-barra i{display:block;height:100%;width:0;border-radius:inherit;background:linear-gradient(90deg,var(--cc1),var(--cc2));transition:width 1.6s cubic-bezier(.2,.7,.2,1)}.cc-vis .cc-barra i{width:var(--p)}
.cc-ef-listrado .cc-barra i{background-image:repeating-linear-gradient(45deg,#fff3 0 8px,transparent 8px 16px),linear-gradient(90deg,var(--cc1),var(--cc2));background-size:22px 22px,100%;animation:ccListra 1s linear infinite}
.cc-ef-neon .cc-barra i{box-shadow:0 0 10px var(--cc2)}@keyframes ccListra{to{background-position:22px 0,0 0}}
.cc-circs{display:flex;gap:1em;justify-content:center;height:100%;align-items:center}.cc-circ{position:relative;width:6em;text-align:center}.cc-circ svg{width:6em;transform:rotate(-90deg)}.cc-circ circle{fill:none;stroke:#ffffff22;stroke-width:3}
.cc-circ .v{stroke:var(--cc2);stroke-dasharray:0 100;stroke-linecap:round;transition:stroke-dasharray 1.6s}.cc-vis .cc-circ .v{stroke-dasharray:var(--p) 100}.cc-circ b{position:absolute;top:2.1em;left:0;right:0}.cc-circ span{display:block;font-size:.85em}
/* linha do tempo, preços */
.cc-linha_tempo{overflow:auto}.cc-lt{position:relative;display:grid;gap:.7em;padding:.4em}.cc-lt::before{content:"";position:absolute;left:50%;top:0;bottom:0;width:2px;background:linear-gradient(var(--cc1),var(--cc2))}
.cc-lt-i{padding:.6em .8em;width:46%}.cc-lt-alternado .cc-lt-i:nth-child(even){margin-left:54%}.cc-lt-vertical::before{left:.6em}.cc-lt-vertical .cc-lt-i{width:auto;margin-left:1.6em}
.cc-lt-horizontal{grid-auto-flow:column;grid-auto-columns:1fr}.cc-lt-horizontal::before{left:0;right:0;top:50%;bottom:auto;width:auto;height:2px}.cc-lt-horizontal .cc-lt-i{width:auto}.cc-lt-i b{color:var(--cc2)}
.cc-planos{display:flex;gap:.7em;height:100%;align-items:stretch}.cc-plano{flex:1;padding:.9em;display:flex;flex-direction:column;align-items:center;text-align:center;transition:.3s}
.cc-plano b{font-size:1.8em;margin:.2em 0}.cc-plano ul{list-style:none;padding:0;margin:.4em 0 auto;font-size:.9em;opacity:.9}.cc-plano li{margin:.2em 0}.cc-plano.dest{border-color:var(--cc2);box-shadow:0 0 22px color-mix(in srgb,var(--cc2) 50%,transparent);transform:scale(1.04)}
/* janela, menu */
.cc-modal{display:flex;align-items:center;justify-content:center}.cc-dlg{color:#fff;max-width:min(560px,90vw);padding:1.4em 1.6em;font:15px/1.5 'Segoe UI',system-ui}.cc-dlg::backdrop{background:rgba(0,0,0,.6);-webkit-backdrop-filter:blur(3px);backdrop-filter:blur(3px)}
.cc-dlg[open]{animation:ccElast .5s}.cc-x{position:absolute;right:.5em;top:.3em;background:none;border:0;color:#fff;font-size:1.6em;cursor:pointer}
.cc-menu{overflow:visible}.cc-nav{display:flex;align-items:center;height:100%;padding:0 1em}.cc-links{display:flex;gap:1.2em;margin-left:auto}.cc-links a{color:inherit;text-decoration:none;position:relative}
.cc-links a::after{content:"";position:absolute;left:0;right:0;bottom:-.2em;height:2px;background:var(--cc2);transform:scaleX(0);transition:.3s}.cc-links a:hover::after{transform:none}
.cc-ham{display:none;margin-left:auto;font-size:1.4em;background:none;border:0;color:inherit;cursor:pointer}.cc-e-transparente{background:none;border:0}.cc-e-escuro{background:#0b0a1cdd}.cc-e-claro{background:#ffffffdd;color:#111}
@media (max-width:640px){.cc-ham{display:block}.cc-links{display:none;position:absolute;top:100%;right:0;flex-direction:column;background:#141230f2;padding:.8em;border-radius:.6em}.cc-nav.aberto .cc-links{display:flex}}
.cc-menu.cc-fixo-on{position:fixed!important;top:0!important;left:0!important;width:100%!important;height:auto!important;min-height:3em;border-radius:0}
/* regressiva, depoimentos, cartões */
.cc-reg{display:flex;gap:.6em;height:100%;align-items:center;justify-content:center}.cc-reg>div{padding:.5em .8em;text-align:center;min-width:4em}.cc-reg b{display:block;font-size:2em}.cc-reg span{font-size:.8em;opacity:.8}
.cc-e-virar b.vira{animation:ccVira .5s}@keyframes ccVira{0%{transform:rotateX(0)}50%{transform:rotateX(90deg)}100%{transform:rotateX(0)}}.cc-e-simples>div{background:none;border:0}
.cc-depoimentos{display:flex;align-items:center;justify-content:center;text-align:center;background:var(--ccb)}.cc-dep{position:absolute;margin:0;padding:1em 2em;font-size:1.2em;font-style:italic;opacity:0;transform:translateY(10px);transition:.8s}
.cc-dep.on{opacity:1;transform:none}.cc-dep cite{display:block;margin-top:.5em;font-size:.8em;font-style:normal;color:var(--cc2)}
.cc-cards{display:flex;gap:.7em;height:100%;perspective:900px}.cc-card{flex:1;position:relative;transform-style:preserve-3d;transition:transform .6s;cursor:pointer}
.cc-card .f,.cc-card .v{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:.6em;text-align:center;backface-visibility:hidden;-webkit-backface-visibility:hidden}.cc-card .f{font-size:1.3em;font-weight:600}
.cc-card .v{transform:rotateY(180deg)}.cc-card.virado{transform:rotateY(180deg)}
/* teclas, mouse, topo, leitura, texto, vídeo */
.cc-teclas{display:flex;flex-wrap:wrap;gap:.6em;align-items:center;height:100%;padding:.4em}.cc-teclas kbd{display:inline-block;padding:.1em .5em;border-radius:.3em;border:1px solid #fff6;border-bottom-width:3px;background:#0005;font:600 .9em monospace}
.cc-mouse{pointer-events:none}.cc-cv{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.cc-cv.todo{position:fixed;z-index:99980}
.cc-carregamento{overflow:visible;opacity:.001;pointer-events:none}
.cc-cg{position:fixed;inset:0;z-index:2147483000;display:grid;place-items:center;background:color-mix(in srgb,var(--cgf) calc(var(--cgo) * 100%),transparent);pointer-events:auto;transition:opacity .5s,transform .6s,clip-path .7s}
.cc-cg.fim{opacity:0;pointer-events:none}.cc-cg-s-subir.fim{transform:translateY(-100%);opacity:1}.cc-cg-s-zoom.fim{transform:scale(1.4)}.cc-cg-s-cortina.fim{clip-path:inset(0 0 100% 0);opacity:1}
.cc-cg-meio{display:flex;flex-direction:column;align-items:center;gap:12px;color:var(--cgc);font:500 15px 'Segoe UI',system-ui,sans-serif}
.cc-cg-svg{width:var(--cgt);height:var(--cgt);overflow:visible}.cc-cg-svg *{fill:none;stroke-width:6;stroke-linejoin:round;stroke-linecap:round}
.cc-cg-svg .fundo *{stroke:color-mix(in srgb,var(--cgc) 22%,transparent)}.cc-cg-svg .frente *{stroke:var(--cgc);stroke-dasharray:28 72;filter:drop-shadow(0 0 6px var(--cgc))}
.cc-cg-e-girar .cc-cg-svg .frente{transform-origin:50% 50%;animation:ccCgGira 1.1s linear infinite}.cc-cg-e-girar .cc-cg-svg .frente *{animation:ccCgTraco 1.6s ease-in-out infinite}
.cc-cg-e-pulsar .cc-cg-svg{animation:ccCgPulsa 1.1s ease-in-out infinite}.cc-cg-e-pulsar .cc-cg-svg .frente *{stroke-dasharray:none}
.cc-cg-e-tracar .cc-cg-svg .frente *{stroke-dasharray:100;animation:ccCgDesenha 1.8s ease-in-out infinite}
.cc-cg-e-preencher .cc-cg-svg .frente *{stroke-dasharray:var(--cgp,0) 100;transition:stroke-dasharray .3s}
.cc-cg-borda{position:fixed;inset:6px;width:calc(100% - 12px);height:calc(100% - 12px)}.cc-cg-borda rect{fill:none;stroke:var(--cgc);stroke-width:.6;vector-effect:non-scaling-stroke;stroke-dasharray:var(--cgp,25) 100;filter:drop-shadow(0 0 6px var(--cgc))}
.cc-cg-e-girar .cc-cg-borda rect,.cc-cg-e-tracar .cc-cg-borda rect,.cc-cg-e-pulsar .cc-cg-borda rect{animation:ccCgDesenha 2.4s linear infinite;stroke-dasharray:30 70}
.cc-cg-barras{display:flex;gap:6px;height:calc(var(--cgt) * .6);align-items:center}.cc-cg-barras i{width:calc(var(--cgt) / 9);height:100%;background:var(--cgc);border-radius:4px;animation:ccCgBarra 1s calc(var(--k) * .12s) ease-in-out infinite}
.cc-cg-pontos{display:flex;gap:10px}.cc-cg-pontos i{width:calc(var(--cgt) / 5);height:calc(var(--cgt) / 5);border-radius:50%;background:var(--cgc);animation:ccCgPonto 1s calc(var(--k) * .16s) ease-in-out infinite}
@keyframes ccCgGira{to{transform:rotate(360deg)}}@keyframes ccCgTraco{50%{stroke-dasharray:60 40}}@keyframes ccCgPulsa{50%{transform:scale(.82);opacity:.6}}
@keyframes ccCgDesenha{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}@keyframes ccCgBarra{50%{transform:scaleY(.3)}}@keyframes ccCgPonto{50%{transform:translateY(-40%);opacity:.5}}
@media (prefers-reduced-motion:reduce){.cc-cg *{animation-duration:3s!important}}
.cc-topo{overflow:visible}.cc-topo-b{position:fixed;right:20px;bottom:20px;z-index:9999;width:3em;height:3em;padding:0;font-size:16px;opacity:0;pointer-events:none;transform:translateY(20px);transition:.3s}.cc-topo-b.ver{opacity:1;pointer-events:auto;transform:none}
.cc-leitura{overflow:visible;pointer-events:none}.cc-ler{position:fixed;left:0;top:0;height:var(--h,4px);width:0;background:var(--c,#b48aff);z-index:99999;box-shadow:0 0 8px var(--c,#b48aff)}
.cc-texto_rico{padding:.4em}.cc-video video{width:100%;height:100%;object-fit:cover;border-radius:inherit}.cc-vazio{opacity:.7}
.cc-sacode{animation:ccTreme .12s 4}
/* janelas em órbita */
.cc-janelas{overflow:visible;pointer-events:none}.cc-orb{position:absolute;inset:0}
.cc-jan{position:absolute;left:50%;top:50%;width:calc(var(--tam,24) * 1%);aspect-ratio:1;margin:0;pointer-events:auto;text-decoration:none;color:#fff;will-change:transform;cursor:pointer}
.cc-jan-in{position:absolute;inset:0;background:radial-gradient(circle at 40% 35%,var(--cc2),var(--cc1) 60%,#120a30) center/cover no-repeat;background-size:260%;clip-path:var(--forma);transition:filter .3s;background-size:170%!important}
.cc-jan::before{content:"";position:absolute;inset:-4%;clip-path:var(--forma);background:linear-gradient(135deg,var(--cc2),var(--cc1));opacity:var(--borda,1);filter:blur(1px)}
.cc-jan:hover .cc-jan-in{filter:brightness(1.25) saturate(1.2)}.cc-jan:hover::before{filter:blur(2px) brightness(1.6)}
.cc-jan b{position:absolute;left:50%;bottom:-1.5em;transform:translateX(-50%);white-space:nowrap;font-size:.95em;text-shadow:0 0 8px #000,0 0 14px var(--cc1)}
.cc-brilho-on .cc-jan{filter:drop-shadow(0 0 .5em var(--cc2))}
.cc-efeito_video{overflow:hidden;border-radius:0}.cc-ev{position:absolute;inset:0;width:100%;height:100%;border:0;background:transparent}
.cc-minijogo{background:var(--ccb);border:1px solid rgba(255,255,255,.14);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px)}
.cc-mj{position:absolute;inset:0;display:flex;flex-direction:column}.cc-mj-topo{display:flex;gap:1.2em;align-items:center;padding:.45em .9em;font-size:.95em;border-bottom:1px solid rgba(255,255,255,.12)}
.cc-mj-topo .cc-mj-tit{flex:1}.cc-mj-area{position:relative;flex:1;overflow:hidden;touch-action:manipulation}
.cc-mj-alvo{position:absolute;width:var(--t,3.2em);aspect-ratio:1;border-radius:50%;border:0;padding:0;cursor:pointer;background:radial-gradient(circle at 35% 30%,#fff,var(--cc2) 35%,var(--cc1) 75%);box-shadow:0 0 1em var(--cc2);transform:translate(-50%,-50%) scale(0);transition:transform .18s}
.cc-mj-alvo.on{transform:translate(-50%,-50%) scale(1)}.cc-mj-alvo.ruim{background:radial-gradient(circle at 35% 30%,#fff,#ff7a7a 35%,#a01030 75%);box-shadow:0 0 1em #ff5a5a}
.cc-mj-pts{position:absolute;pointer-events:none;font-weight:700;color:#fff;text-shadow:0 0 .5em var(--cc2);animation:ccmj .8s forwards}@keyframes ccmj{to{transform:translateY(-1.6em);opacity:0}}
.cc-mj-mem{position:absolute;inset:.6em;display:grid;gap:.5em}.cc-mj-carta{border:0;border-radius:.6em;font-size:2.6em;cursor:pointer;color:#fff;background:linear-gradient(135deg,var(--cc1),var(--cc2));transition:background .3s,box-shadow .3s}
.cc-mj-carta span{opacity:0;transition:opacity .2s}.cc-mj-carta.aberta span,.cc-mj-carta.par span{opacity:1}.cc-mj-carta.aberta,.cc-mj-carta.par{background:#1d1848}.cc-mj-carta.par{box-shadow:0 0 .8em var(--cc2)}
.cc-mj-fim{position:absolute;inset:2.4em 0 0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.6em;background:rgba(10,8,30,.55);text-align:center;padding:0 1em}.cc-mj-fim.esc{display:none}
.cc-jan-camadas .cc-jan{transition:filter .25s;pointer-events:none}.cc-jan-camadas .cc-jan-in{pointer-events:auto}.cc-jan-camadas .cc-jan b{bottom:4%;font-size:.85em}
.cc-jan-camadas .cc-jan-sob .cc-jan-in{filter:brightness(1.3) saturate(1.25)}.cc-jan-camadas .cc-jan-sob::before{filter:blur(3px) brightness(1.8)}

"""

JS = r"""
(function(){ const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const cfg = el => { try { return JSON.parse(el.dataset.cfg || '{}'); } catch (e) { return {}; } };
// entrada ao aparecer na tela
const vis = el => el.classList.add('cc-vis');
if ('IntersectionObserver' in window) { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { vis(e.target); io.unobserve(e.target); } }), {threshold: .15});
  $$('.cc').forEach(el => io.observe(el)); } else $$('.cc').forEach(vis);
// reações de clique (onda, confete, estrelas) e de mouse (magnético, inclinar 3D)
document.addEventListener('click', e => { const b = e.target.closest('.cc .cc-btn, .cc .cc-card, .cc figure'); if (!b) return; const c = b.closest('.cc');
  if (c.classList.contains('cc-hv-ripple')) { const r = b.getBoundingClientRect(), s = document.createElement('span'), d = Math.max(r.width, r.height);
    s.className = 'cc-onda-clk'; s.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`; b.appendChild(s); setTimeout(() => s.remove(), 700); }
  if (c.classList.contains('cc-hv-confete') || c.classList.contains('cc-hv-estrelas')) { const est = c.classList.contains('cc-hv-estrelas'), cs = getComputedStyle(c);
    for (let i = 0; i < 26; i++) { const p = document.createElement('i'); p.className = 'cc-conf'; const a = Math.random() * 6.28, v = 3 + Math.random() * 6;
      p.style.cssText = `left:${e.clientX}px;top:${e.clientY}px;background:${est ? 'none' : ['#ff5ad1', '#ffd84d', '#5ee0ff', '#7dffb0', '#b48aff'][i % 5]};color:#ffd84d;font-size:12px`; if (est) p.textContent = '✦';
      document.body.appendChild(p); let x = 0, y = 0, vx = Math.cos(a) * v, vy = Math.sin(a) * v - 3, t = 0;
      const f = () => { t++; vy += .25; x += vx; y += vy; p.style.transform = `translate(${x}px,${y}px) rotate(${t * 9}deg)`; p.style.opacity = 1 - t / 60; if (t < 60) requestAnimationFrame(f); else p.remove(); }; f(); } } });
document.addEventListener('pointermove', e => { const b = e.target.closest && e.target.closest('.cc-hv-magnetico .cc-btn, .cc-hv-inclinar3d :is(.cc-btn,.cc-card,.cc-plano,figure), .cc-cartoes .cc-card'); if (!b) return;
  const r = b.getBoundingClientRect(), dx = (e.clientX - r.left) / r.width - .5, dy = (e.clientY - r.top) / r.height - .5;
  if (b.closest('.cc-hv-magnetico')) b.style.transform = `translate(${dx * 12}px,${dy * 10}px)`; else if (!b.classList.contains('virado')) b.style.transform = `perspective(600px) rotateY(${dx * 18}deg) rotateX(${-dy * 18}deg)`;
  b.onpointerleave = () => { if (!b.classList.contains('virado')) b.style.transform = ''; }; });
const ini = {
 carrossel(el, c){ const S = $$('.cc-slide', el), B = $$('.cc-bolas i', el); if (!S.length) return; let i = 0, tm;
   const ir = n => { const a = i; i = (n + S.length) % S.length; S.forEach((s, k) => { s.classList.toggle('on', k === i); s.classList.toggle('ant', k === a && a !== i); }); B.forEach((b, k) => b.classList.toggle('on', k === i)); };
   const auto = () => { clearInterval(tm); tm = setInterval(() => ir(i + 1), Math.max(1, +c.tempo || 4) * 1000); };
   const q = s => el.querySelector(s); if (q('.cc-ant')) q('.cc-ant').onclick = () => { ir(i - 1); auto(); }; if (q('.cc-prox')) q('.cc-prox').onclick = () => { ir(i + 1); auto(); };
   B.forEach((b, k) => b.onclick = () => { ir(k); auto(); }); ir(0); auto();
   if (c.arrastar) { let x0 = null; el.addEventListener('pointerdown', e => x0 = e.clientX); el.addEventListener('pointerup', e => { if (x0 === null) return; const d = e.clientX - x0; x0 = null; if (Math.abs(d) > 30) { ir(i + (d < 0 ? 1 : -1)); auto(); } }); }
   el.addEventListener('mouseenter', () => clearInterval(tm)); el.addEventListener('mouseleave', auto); },
 galeria(el){ const F = $$('figure', el); F.forEach((f, k) => f.onclick = () => { let i = k; const L = document.createElement('div'); L.className = 'cc-luz';
   L.innerHTML = '<img><button class="x" aria-label="fechar">×</button><button class="a" aria-label="anterior">‹</button><button class="p" aria-label="próxima">›</button>';
   const mostra = () => L.querySelector('img').src = F[i].querySelector('img').src; mostra(); document.body.appendChild(L);
   const fim = () => { L.remove(); removeEventListener('keydown', tk); }, tk = e => { if (e.key === 'Escape') fim(); if (e.key === 'ArrowRight') { i = (i + 1) % F.length; mostra(); } if (e.key === 'ArrowLeft') { i = (i - 1 + F.length) % F.length; mostra(); } };
   L.querySelector('.x').onclick = fim; L.querySelector('.a').onclick = () => { i = (i - 1 + F.length) % F.length; mostra(); }; L.querySelector('.p').onclick = () => { i = (i + 1) % F.length; mostra(); };
   L.onclick = e => { if (e.target === L) fim(); }; addEventListener('keydown', tk); }); },
 abas(el){ const T = $$('.cc-abas-t button', el), A = $$('.cc-aba', el); T.forEach((t, k) => t.onclick = () => { T.forEach((x, j) => x.classList.toggle('on', j === k)); A.forEach((x, j) => x.classList.toggle('on', j === k)); }); },
 acordeao(el, c){ if (!c.um_so) return; const D = $$('details', el); D.forEach(d => d.addEventListener('toggle', () => { if (d.open) D.forEach(o => { if (o !== d) o.open = false; }); })); },
 formulario(el, c){ const f = el.querySelector('form'); if (!f) return;
   const so = v => v.replace(/\D/g, ''), M = {cpf: v => so(v).slice(0, 11).replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d{1,2})$/, '$1-$2'),
     cnpj: v => so(v).slice(0, 14).replace(/^(\d{2})(\d)/, '$1.$2').replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3').replace(/\.(\d{3})(\d)/, '.$1/$2').replace(/(\d{4})(\d)/, '$1-$2'),
     tel: v => { const d = so(v).slice(0, 11); return d.length > 10 ? d.replace(/(\d{2})(\d{5})(\d{0,4})/, '($1) $2-$3') : d.replace(/(\d{2})(\d{0,4})(\d{0,4})/, (m, a, b, c_) => `(${a}) ${b}${c_ ? '-' + c_ : ''}`); },
     cep: v => so(v).slice(0, 8).replace(/(\d{5})(\d)/, '$1-$2')};
   const cpfOk = v => { const d = so(v); if (d.length !== 11 || /^(\d)\1+$/.test(d)) return false; for (const n of [9, 10]) { let s = 0; for (let i = 0; i < n; i++) s += +d[i] * (n + 1 - i); if (((s * 10) % 11) % 10 !== +d[n]) return false; } return true; };
   const R = {email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v), cpf: cpfOk, cnpj: v => so(v).length === 14, tel: v => so(v).length >= 10, cep: v => so(v).length === 8, url: v => /^https?:\/\/.+\..+/.test(v)};
   const MSG = {email: 'e-mail inválido', cpf: 'CPF inválido', cnpj: 'CNPJ incompleto', tel: 'telefone incompleto', cep: 'CEP incompleto', url: 'comece com https://'};
   $$('input[data-mask]', f).forEach(i => { const m = M[i.dataset.mask]; if (m) i.addEventListener('input', () => { i.value = m(i.value); }); i.addEventListener('blur', () => chk(i)); });
   $$('.cc-nota', f).forEach(n => $$('button', n).forEach(b => b.onclick = () => { n.querySelector('input').value = b.dataset.v; $$('button', n).forEach(x => x.classList.toggle('on', +x.dataset.v <= +b.dataset.v)); }));
   const chk = i => { const e = i.closest('.cc-campo').querySelector('.cc-erro'), v = (i.value || '').trim(), m = i.dataset.mask; let er = '';
     if (i.required && !v) er = 'obrigatório'; else if (v && R[m] && !R[m](v)) er = MSG[m]; e.textContent = er; i.classList.toggle('ruim', !!er); return !er; };
   f.addEventListener('submit', ev => { ev.preventDefault(); const ok = $$('input,select,textarea', f).filter(i => i.type !== 'file' || i.required).map(chk).every(Boolean); if (!ok) return;
     const dados = [...new FormData(f)].map(([k, v]) => `${k}: ${v && v.name !== undefined ? v.name : v}`).join('\n'), msg = f.querySelector('.cc-msg');
     if (c.acao === 'email' && c.email) location.href = `mailto:${c.email}?subject=${encodeURIComponent('Formulário do site')}&body=${encodeURIComponent(dados)}`;
     else if (c.acao === 'baixar') { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([dados], {type: 'text/plain'})); a.download = 'respostas.txt'; a.click(); }
     else if (c.acao === 'guardar') { try { const k = 'cis_form_' + el.id, L = JSON.parse(localStorage.getItem(k) || '[]'); L.push({quando: new Date().toISOString(), dados}); localStorage.setItem(k, JSON.stringify(L)); } catch (e) {} }
     msg.textContent = c.obrigado || 'Recebido!'; msg.hidden = false; f.reset(); $$('.cc-nota button', f).forEach(x => x.classList.remove('on')); }); },
 senha(el, c){ const b = el.querySelector('.cc-btn'), box = el.querySelector('.cc-senha'), inp = box.querySelector('input'), msg = box.querySelector('small'); let erros = 0, ate = 0;
   b.onclick = () => { box.hidden = !box.hidden; if (!box.hidden) inp.focus(); };
   const h = async t => { if (window.crypto && crypto.subtle) { const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)); return [...new Uint8Array(d)].map(x => x.toString(16).padStart(2, '0')).join(''); } return null; };
   const tentar = async () => { if (Date.now() < ate) { msg.textContent = 'espere ' + Math.ceil((ate - Date.now()) / 1000) + ' s'; return; }
     const r = await h(inp.value); if (r === null) { msg.textContent = 'abra o site por https para usar a senha'; return; }
     if (r === c.h) { msg.textContent = ''; box.hidden = true; b.textContent = '🔓 ' + b.textContent.replace(/^🔒\s*/, ''); if (c.destino) location.href = c.destino; else el.querySelector('.cc-escondido').hidden = false; }
     else { erros++; inp.value = ''; el.classList.add('cc-sacode'); setTimeout(() => el.classList.remove('cc-sacode'), 500); msg.textContent = 'senha errada';
       if (erros >= (+c.tentativas || 5)) { ate = Date.now() + 30000; erros = 0; msg.textContent = 'muitas tentativas: espere 30 s'; } } };
   box.querySelector('.cc-ok').onclick = tentar; inp.onkeydown = e => { if (e.key === 'Enter') tentar(); }; },
 contador(el, c){ const go = () => $$('b[data-n]', el).forEach(b => { const N = parseFloat(b.dataset.n) || 0, T = (+c.tempo || 2) * 1000, t0 = performance.now();
     const f = t => { const k = Math.min(1, (t - t0) / T), e = 1 - Math.pow(1 - k, 3); b.textContent = (c.prefixo || '') + Math.round(N * e).toLocaleString('pt-BR') + (k >= 1 ? (c.sufixo || '') : ''); if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); });
   const ob = new MutationObserver(() => { if (el.classList.contains('cc-vis')) { ob.disconnect(); go(); } }); ob.observe(el, {attributes: true}); if (el.classList.contains('cc-vis')) { ob.disconnect(); go(); } },
 modal(el, c){ const d = el.querySelector('dialog'), b = el.querySelector('.cc-btn'); if (!d) return; document.body.appendChild(d);
   const abre = () => { if (d.showModal) { if (!d.open) d.showModal(); } else d.setAttribute('open', ''); }; b.onclick = abre;
   d.addEventListener('click', e => { if (e.target === d) d.close ? d.close() : d.removeAttribute('open'); });
   if (c.abrir === 'entrada') setTimeout(abre, 600); if (c.abrir === 'tempo') setTimeout(abre, 5000);
   if (c.abrir === 'saida') { let foi = false; document.addEventListener('mouseout', e => { if (!foi && !e.relatedTarget && e.clientY < 10) { foi = true; abre(); } }); } },
 menu(el, c){ const n = el.querySelector('.cc-nav'); el.querySelector('.cc-ham').onclick = () => n.classList.toggle('aberto');
   if (c.fixo) { const y0 = el.getBoundingClientRect().top + scrollY; addEventListener('scroll', () => el.classList.toggle('cc-fixo-on', scrollY > y0), {passive: true}); } },
 regressiva(el, c){ const alvo = new Date(String(c.data || '').replace(' ', 'T')).getTime(), U = {}; $$('b[data-u]', el).forEach(b => U[b.dataset.u] = b);
   const f = () => { let s = Math.max(0, Math.floor((alvo - Date.now()) / 1000)); if (!s) { el.querySelector('.cc-reg').textContent = c.fim || ''; return; }
     const v = {d: Math.floor(s / 86400), h: Math.floor(s / 3600) % 24, m: Math.floor(s / 60) % 60, s: s % 60};
     Object.entries(v).forEach(([k, x]) => { const t = String(x).padStart(2, '0'); if (U[k] && U[k].textContent !== t) { U[k].textContent = t; U[k].classList.remove('vira'); void U[k].offsetWidth; U[k].classList.add('vira'); } }); setTimeout(f, 1000); }; f(); },
 depoimentos(el, c){ const D = $$('.cc-dep', el); let i = 0; if (D.length > 1) setInterval(() => { D[i].classList.remove('on'); i = (i + 1) % D.length; D[i].classList.add('on'); }, (+c.tempo || 5) * 1000); },
 cartoes(el, c){ if (c.virar) $$('.cc-card', el).forEach(k => k.onclick = () => { k.classList.toggle('virado'); k.style.transform = ''; }); },
 teclas(el, c){ const L = String(c.itens || '').split('\n').map(l => l.split('|').map(x => x.trim())).filter(l => l[0]);
   addEventListener('keydown', e => { if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return; const r = L.find(l => l[0].toLowerCase() === e.key.toLowerCase()); if (!r) return;
     const [, a, v] = r; if (a === 'link') location.href = v || '#'; else if (a === 'clicar') { const t = document.getElementById(v); if (t) t.click(); }
     else if (a === 'sacudir') { document.body.classList.add('cc-sacode'); setTimeout(() => document.body.classList.remove('cc-sacode'), 500); }
     else { const t = document.createElement('div'); t.textContent = v; t.style.cssText = 'position:fixed;left:50%;bottom:30px;transform:translateX(-50%);background:#141230ee;color:#fff;padding:10px 18px;border-radius:12px;z-index:99999;font:15px Segoe UI;box-shadow:0 6px 20px #0008'; document.body.appendChild(t); setTimeout(() => t.remove(), 2600); } }); },
 mouse(el, c){ const cv = el.querySelector('canvas'), x = cv.getContext('2d'), P = []; if (c.todo) { cv.classList.add('todo'); document.body.appendChild(cv); }
   const tam = () => { const r = cv.getBoundingClientRect(); cv.width = r.width * devicePixelRatio; cv.height = r.height * devicePixelRatio; }; tam(); addEventListener('resize', tam);
   let mx = -99, my = -99; const alvo = c.todo ? window : el.closest('.palco') || window;
   alvo.addEventListener('pointermove', e => { const r = cv.getBoundingClientRect(); mx = (e.clientX - r.left) * devicePixelRatio; my = (e.clientY - r.top) * devicePixelRatio;
     const n = c.efeito === 'particulas' ? 3 : c.efeito === 'estrelas' ? 1 : 2; for (let i = 0; i < n; i++) P.push({x: mx, y: my, vx: (Math.random() - .5) * 2, vy: (Math.random() - .5) * 2 - (c.efeito === 'particulas' ? 1 : 0), t: 0}); });
   alvo.addEventListener('click', e => { if (c.efeito !== 'ondas') return; P.push({x: mx, y: my, onda: 1, t: 0}); });
   const cor = c.cor || '#9fd3ff'; const f = () => { x.clearRect(0, 0, cv.width, cv.height); const d = devicePixelRatio;
     if (c.efeito === 'luz' && mx > 0) { const g = x.createRadialGradient(mx, my, 0, mx, my, 160 * d); g.addColorStop(0, cor + '55'); g.addColorStop(1, 'transparent'); x.fillStyle = g; x.fillRect(0, 0, cv.width, cv.height); }
     for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; p.t++; const vida = c.efeito === 'cometa' ? 24 : 40; if (p.t > vida) { P.splice(i, 1); continue; } const a = 1 - p.t / vida;
       x.globalAlpha = a; x.fillStyle = cor; x.strokeStyle = cor;
       if (p.onda) { x.beginPath(); x.arc(p.x, p.y, p.t * 3 * d, 0, 7); x.lineWidth = 2 * d; x.stroke(); }
       else if (c.efeito === 'estrelas') { p.x += p.vx; p.y += p.vy; x.font = `${10 * d}px sans-serif`; x.fillText('✦', p.x, p.y); }
       else { p.x += p.vx * (c.efeito === 'rastro' ? .2 : 1); p.y += p.vy * (c.efeito === 'rastro' ? .2 : 1); x.beginPath(); x.arc(p.x, p.y, (c.efeito === 'cometa' ? 5 : 2.4) * a * d, 0, 7); x.shadowColor = cor; x.shadowBlur = 8 * d; x.fill(); x.shadowBlur = 0; } }
     x.globalAlpha = 1; requestAnimationFrame(f); }; f(); },
 carregamento(el, c){ const o = el.querySelector('.cc-cg'); if (!o) return; document.body.appendChild(o); const t0 = performance.now();
   const pc = o.querySelector('.cc-cg-pc'), mostrar = p => { o.style.setProperty('--cgp', Math.round(p)); if (pc) pc.textContent = Math.round(p) + '%'; };
   const imgs = () => [...document.images].filter(i => !o.contains(i)), prog = () => { const L = imgs(); return L.length ? 100 * L.filter(i => i.complete).length / L.length : 100; };
   let feito = false; const sair = () => { if (feito) return; feito = true; mostrar(100); setTimeout(() => { o.classList.add('fim'); setTimeout(() => o.remove(), 900); }, Math.max(0, (+c.minimo || 0) * 1000 - (performance.now() - t0))); };
   const tic = () => { if (feito) return; mostrar(prog()); requestAnimationFrame(tic); }; tic();
   const ok = () => Promise.all(imgs().map(i => i.complete ? (i.decode ? i.decode().catch(() => {}) : 0) : new Promise(r => { i.addEventListener('load', r, {once: true}); i.addEventListener('error', r, {once: true}); })));
   const pronto = () => ok().then(() => (document.fonts && document.fonts.ready) || 0).then(sair);
   if (document.readyState === 'complete') pronto(); else addEventListener('load', pronto, {once: true});
   setTimeout(sair, Math.max(2, +c.maximo || 20) * 1000); },
 topo(el){ const b = el.querySelector('.cc-topo-b'); document.body.appendChild(b); addEventListener('scroll', () => b.classList.toggle('ver', scrollY > 300), {passive: true}); b.onclick = () => scrollTo({top: 0, behavior: 'smooth'}); },
 leitura(el, c){ const i = el.querySelector('.cc-ler'); document.body.appendChild(i); i.style.setProperty('--c', c.cor || '#b48aff'); i.style.setProperty('--h', (+c.altura || 4) + 'px');
   const f = () => { const H = document.documentElement.scrollHeight - innerHeight; i.style.width = (H > 0 ? scrollY / H * 100 : 0) + '%'; }; addEventListener('scroll', f, {passive: true}); f(); },
 janelas(el, c){ const J = [...el.querySelectorAll('.cc-jan')], n = J.length; if (!n) return;
   const F = {triangulo: 'polygon(50% 4%,96% 92%,4% 92%)', hexagono: 'polygon(25% 5%,75% 5%,100% 50%,75% 95%,25% 95%,0 50%)', losango: 'polygon(50% 0,100% 50%,50% 100%,0 50%)',
     circulo: 'circle(48% at 50% 50%)', estrela: 'polygon(50% 2%,61% 36%,98% 36%,68% 58%,79% 93%,50% 72%,21% 93%,32% 58%,2% 36%,39% 36%)', quadrado: 'inset(4% round 12%)', portal: 'inset(2% 8% 2% 8% round 50% 50% 6% 6%)'};
   el.style.setProperty('--forma', F[c.forma] || F.triangulo); el.style.setProperty('--tam', +c.tamanho || 24); el.style.setProperty('--borda', c.brilho === false ? 0 : 1); if (c.brilho !== false) el.classList.add('cc-brilho-on');
   if (c.arranjo === 'camadas') {
     /* (15/11, lista do doug: "múltiplas janelas em formato de triângulo com recorte em camadas") as janelas ficam umas
        dentro das outras, da maior (fundo) para a menor (frente); cada camada é um recorte na forma escolhida, alternando
        a ponta para cima e para baixo; o mouse desloca as camadas em profundidades diferentes (paralaxe) e a camada
        sob o mouse acende e chega para a frente. Clique leva para a página da camada. */
     el.classList.add('cc-jan-camadas'); const base = Math.min(96, (+c.tamanho || 24) * 3.2), Tc = Math.max(2, +c.tempo || 16) * 1000;
     let mx = 0, my = 0, sob = -1;
     addEventListener('mousemove', e => { const R = el.getBoundingClientRect(); mx = ((e.clientX - R.left) / Math.max(1, R.width) - .5) * 2; my = ((e.clientY - R.top) / Math.max(1, R.height) - .5) * 2; }, {passive: true});
     J.forEach((j, k) => { const w = base * (1 - k / (n + .6)); j.style.width = w + '%'; j.style.zIndex = 100 + k;
       j.addEventListener('mouseenter', () => sob = k); j.addEventListener('mouseleave', () => { if (sob === k) sob = -1; }); });
     const g = now => { const R = el.getBoundingClientRect();
       J.forEach((j, k) => { const prof = (k + 1) / n, vira = c.alternar !== false && k % 2 ? 180 : 0, resp = Math.sin(now / Tc * 6.2832 + k * 1.1) * (c.girar_forma !== false ? 3 : 0);
         const x = mx * prof * R.width * .03, y = my * prof * R.height * .03, s = sob === k ? 1.05 : 1;
         j.style.transform = `translate(-50%,-50%) translate(${x.toFixed(1)}px,${y.toFixed(1)}px) rotate(${(vira + resp).toFixed(2)}deg) scale(${s})`;
         j.classList.toggle('cc-jan-sob', sob === k); const b = j.querySelector('b'); if (b) b.style.transform = `translateX(-50%) rotate(${-vira}deg)`;
         const im = j.firstElementChild; im.style.backgroundPosition = `${(50 - mx * 8 * prof).toFixed(1)}% ${(50 - my * 8 * prof).toFixed(1)}%`; });
       requestAnimationFrame(g); };
     requestAnimationFrame(g); return; }
   const T = Math.max(2, +c.tempo || 16) * 1000, inc = Math.cos((+c.inclinacao || 68) * Math.PI / 180), dir = c.horario ? 1 : -1; let pausa = false, t0 = performance.now(), tp = 0;
   if (c.pausar !== false) J.forEach(j => { j.addEventListener('mouseenter', () => { pausa = true; tp = performance.now(); }); j.addEventListener('mouseleave', () => { pausa = false; t0 += performance.now() - tp; }); });
   const f = now => { if (!pausa) { const R = el.getBoundingClientRect(), rx = R.width * .42, ry = R.height * .42 * Math.max(.12, inc) / Math.max(.12, inc) ;
       J.forEach((j, k) => { const a = dir * (now - t0) / T * 6.2832 + k * 6.2832 / n, d = Math.sin(a), s = .55 + .45 * (d + 1) / 2;
         const x = Math.cos(a) * rx, y = d * R.height * .42 * inc;
         j.style.transform = `translate(-50%,-50%) translate(${x}px,${y}px) scale(${s.toFixed(3)})${c.girar_forma !== false ? ` rotate(${(a * 57.3 * .25).toFixed(1)}deg)` : ''}`;
         j.style.zIndex = Math.round(100 + d * 50); j.style.opacity = (.5 + .5 * (d + 1) / 2).toFixed(2);
         const im = j.firstElementChild; im.style.backgroundPosition = `${(50 + Math.cos(a) * 30).toFixed(1)}% ${(50 + d * 15).toFixed(1)}%`; }); }
     requestAnimationFrame(f); }; requestAnimationFrame(f); },
 minijogo(el, c){ /* (15/11) mini jogo do site: "alvos" (clique nos que aparecem; vermelho tira ponto) ou "memória" (pares) */
   const area = el.querySelector('.cc-mj-area'), fim = el.querySelector('.cc-mj-fim'), msg = fim.querySelector('p'), bt = fim.querySelector('.cc-btn');
   const P = el.querySelector('[data-p]'), Tt = el.querySelector('[data-t]'), Rr = el.querySelector('[data-r]'), chave = 'cis_mj_' + (el.id || 'x') + '_' + (c.modo || 'alvos');
   let rec = 0; try { rec = +localStorage.getItem(chave) || 0; } catch (e) {} Rr.textContent = rec;
   const dif = {facil: [1100, 1.25], normal: [800, 1], dificil: [560, .8]}[c.dificuldade || 'normal'] || [800, 1];
   let pts = 0, vivo = false, tm = [];
   const parar = txt => { vivo = false; tm.forEach(clearTimeout); tm = []; if (pts > rec) { rec = pts; Rr.textContent = rec; try { localStorage.setItem(chave, rec); } catch (e) {} txt += ' Novo recorde!'; }
     msg.textContent = txt; bt.textContent = 'Jogar de novo'; fim.classList.remove('esc'); };
   const flut = (x, y, t) => { const s = document.createElement('i'); s.className = 'cc-mj-pts'; s.textContent = t; s.style.left = x + 'px'; s.style.top = y + 'px'; area.appendChild(s); setTimeout(() => s.remove(), 800); };
   const alvos = () => { const dur = Math.max(5, +c.tempo || 30); let falta = dur; Tt.textContent = falta;
     const relogio = () => { if (!vivo) return; falta--; Tt.textContent = falta; if (falta <= 0) return parar('Fim! Você fez ' + pts + ' pontos.'); tm.push(setTimeout(relogio, 1000)); };
     const novo = () => { if (!vivo) return; const b = document.createElement('button'), ruim = Math.random() < .18; b.className = 'cc-mj-alvo' + (ruim ? ' ruim' : '');
       b.style.left = (8 + Math.random() * 84) + '%'; b.style.top = (12 + Math.random() * 76) + '%'; b.style.setProperty('--t', (2.4 + Math.random() * 1.6) * dif[1] + 'em'); area.appendChild(b);
       requestAnimationFrame(() => b.classList.add('on')); const some = setTimeout(() => b.remove(), dif[0] * 1.6); tm.push(some);
       b.onpointerdown = e => { e.preventDefault(); clearTimeout(some); const r = area.getBoundingClientRect(), v = ruim ? -2 : 1; pts = Math.max(0, pts + v); P.textContent = pts; flut(e.clientX - r.left, e.clientY - r.top, v > 0 ? '+1' : '-2'); b.remove(); };
       tm.push(setTimeout(novo, dif[0] * (.55 + Math.random() * .6))); };
     tm.push(setTimeout(relogio, 1000)); novo(); };
   const memoria = () => { const L = String(c.itens || '🍎 🚀 ⭐ 🎲 🐱 🎧').split(/[\s,|]+/).filter(Boolean).slice(0, 10), C = L.concat(L).sort(() => Math.random() - .5);
     const g = document.createElement('div'); g.className = 'cc-mj-mem'; g.style.gridTemplateColumns = 'repeat(' + Math.ceil(Math.sqrt(C.length)) + ',1fr)'; area.appendChild(g);
     let ab = [], achou = 0, jog = 0; const t0 = Date.now(); Tt.textContent = '0';
     const rel = () => { if (!vivo) return; Tt.textContent = Math.round((Date.now() - t0) / 1000); tm.push(setTimeout(rel, 1000)); }; rel();
     C.forEach(v => { const b = document.createElement('button'), sp = document.createElement('span'); b.className = 'cc-mj-carta'; sp.textContent = v; b.appendChild(sp); g.appendChild(b);
       b.onclick = () => { if (!vivo || ab.length > 1 || b.classList.contains('aberta') || b.classList.contains('par')) return; b.classList.add('aberta'); ab.push(b);
         if (ab.length === 2) { jog++; const a1 = ab[0], a2 = ab[1]; if (a1.textContent === a2.textContent) { a1.classList.add('par'); a2.classList.add('par'); ab = []; achou++;
             pts = Math.max(1, 100 - (jog - achou) * 5); P.textContent = pts; if (achou === L.length) parar('Achou os ' + L.length + ' pares em ' + jog + ' jogadas! ' + pts + ' pontos.'); }
           else tm.push(setTimeout(() => { a1.classList.remove('aberta'); a2.classList.remove('aberta'); ab = []; }, 700)); } }; }); };
   bt.onclick = () => { area.innerHTML = ''; pts = 0; P.textContent = 0; vivo = true; fim.classList.add('esc'); (c.modo === 'memoria' ? memoria : alvos)(); };
   msg.textContent = c.modo === 'memoria' ? 'Ache os pares.' : 'Clique nas bolinhas antes que sumam. A vermelha tira 2 pontos.'; },
 texto_rico(el){ if (!el.classList.contains('cc-in-maquina')) return; const p = el.querySelector('p'), T = p.textContent; p.textContent = '';
   const ob = new MutationObserver(() => { if (!el.classList.contains('cc-vis')) return; ob.disconnect(); let k = 0; const f = () => { p.textContent = T.slice(0, ++k); if (k < T.length) setTimeout(f, 28); }; f(); }); ob.observe(el, {attributes: true}); },
};
$$('.cc').forEach(el => { const c = cfg(el); try { (ini[c.tipo] || (() => {}))(el, c); } catch (e) { console.warn('CIS componente', el.id, e); } });
})();
"""


# ------------------------------------------------------------------ (12/11, Douglas) componente em TODAS as páginas
# Um componente com "todas_paginas" ligado (ex.: tela de carregamento) vira GLOBAL: entra sozinho em toda página gerada.
# Em cada página dá para tirar: apagar ou esconder (👁) o global ali só tira DESTA página (fica anotado em sem_globais.json).
def _arq_globais(saidas):
    return os.path.join(saidas, "_globais.json")


def _ler(p, padrao):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return padrao


def _gravar(p, v):
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(v, fh, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def aplicar_globais(saidas, pasta, elementos, enviados_antes):
    """Atualiza a lista de globais com o que esta página marcou e injeta os globais que faltam. Devolve a lista nova."""
    glob_ = _ler(_arq_globais(saidas), {})
    fora = set(_ler(os.path.join(pasta, "sem_globais.json"), []))
    els = [dict(e) for e in elementos or []]
    # desligou "todas as páginas" lá na origem: as cópias postas nas outras páginas saem também
    els = [e for e in els if not (e.get("global_de") and e.get("id") == e.get("global_de") and e["global_de"] not in glob_)]
    mudou_g = False
    for e in els:
        c = e.get("comp") or {}
        if not c.get("tipo"):
            continue
        copia = e.get("global_de") and e.get("id") == e.get("global_de")
        if copia and c.get("todas_paginas", True):
            # cópia posta pelo servidor: não "marca de novo" (senão um global desligado voltava pela cópia de outra página);
            # se você mudou a cópia (cor, forma...), a mudança vale para todas as páginas
            if e.get("editado") and not e.get("ignorar"):
                novo = dict(e, global_de=e["global_de"]); novo.pop("editado", None)
                if glob_.get(e["global_de"]) != novo:
                    glob_[e["global_de"]] = novo; mudou_g = True
            continue
        chave = e.get("global_de") or ("g_" + str(c["tipo"]))
        if c.get("todas_paginas") and not e.get("ignorar"):
            novo = dict(e, global_de=chave)
            novo.pop("editado", None)
            if glob_.get(chave) != novo:
                glob_[chave] = novo; mudou_g = True
            e["global_de"] = chave
            fora.discard(chave)
        elif e.get("global_de") and not c.get("todas_paginas") and chave in glob_:
            glob_.pop(chave, None); mudou_g = True        # desligou "todas as páginas": deixa de ser global
            e.pop("global_de", None)
    # apagou/escondeu um global nesta página → só esta página fica sem ele
    agora = {e.get("global_de"): e for e in els if e.get("global_de")}
    for a in enviados_antes or []:
        ca = a.get("comp") or {}
        # (rodada final A4) o original marcado nesta página ainda não tinha global_de quando foi enviado
        k = a.get("global_de") or (("g_" + str(ca["tipo"])) if ca.get("todas_paginas") and ca.get("tipo") else None)
        if k and (k not in agora or agora[k].get("ignorar")):
            fora.add(k)
    # (rodada final A4) o global que o servidor PÔS nesta página na última vez (a tela recebeu) e agora não veio = você tirou
    for k in _ler(os.path.join(pasta, "globais_mostrados.json"), []):
        if k not in agora or agora[k].get("ignorar"):
            fora.add(k)
    for k, g in glob_.items():
        if k not in agora and k not in fora:
            els.append(dict(g, id=k, global_de=k))
    if mudou_g:
        _gravar(_arq_globais(saidas), glob_)
    _gravar(os.path.join(pasta, "sem_globais.json"), sorted(fora))
    _gravar(os.path.join(pasta, "globais_mostrados.json"), sorted({e["global_de"] for e in els if e.get("global_de") and not e.get("ignorar")}))
    return els
