# -*- coding: utf-8 -*-
"""Estrutura da página (técnicas do DCGen e do ScreenCoder, melhoradas) e versão para CELULAR.

DCGen divide a CAPTURA em blocos por "linhas de separação" (faixas de pixels uniformes), recursivamente (horizontal e
depois vertical, profundidade 2). Em arte (fundo de galáxia, nuvens) não existe faixa uniforme, então aqui a divisão é feita
na CAMADA DE ELEMENTOS já detectados (botões, textos, esferas…): vãos sem nenhum elemento viram as linhas de separação.
Funciona em qualquer fundo. As faixas de pixels do DCGen continuam como reforço quando a página é chapada.

ScreenCoder rotula as regiões (cabeçalho, navegação, barra lateral, conteúdo) com um modelo de visão e, sem modelo,
com regras espaciais. Aqui as regras usam o que já sabemos de cada elemento: título grande no alto = cabeçalho;
linha com 2+ botões = ações/navegação; última linha de texto miúdo = rodapé; coluna estreita ao lado = barra lateral;
o resto = conteúdo.

Melhoria principal: o ScreenCoder posiciona as regiões em % só para a tela grande. Aqui, no celular (tela estreita),
cada região vira uma faixa da largura da tela, uma embaixo da outra, ampliada para caber, com a sua fatia do fundo
da imagem. No computador nada muda (a réplica continua idêntica)."""
import re, json

TAG = re.compile(r'<div class="el[^"]*"[^>]*>')
POS = re.compile(r'style="left:(-?[\d.]+)%;top:(-?[\d.]+)%;width:([\d.]+)%;height:([\d.]+)%')


def _intervalos(itens, eixo, vao_min):
    """Junta intervalos ocupados num eixo; devolve grupos de itens separados por vãos >= vao_min."""
    ordem = sorted(itens, key=lambda q: q[eixo][0])
    grupos, atual, fim = [], [], None
    for q in ordem:
        a, b = q[eixo]
        if atual and a - fim >= vao_min:
            grupos.append(atual)
            atual, fim = [], None
        atual.append(q)
        fim = b if fim is None else max(fim, b)
    if atual:
        grupos.append(atual)
    return grupos


def dividir(itens, A, prof=2, vao_y=0.012, vao_x=0.05, larg_min=0.3):
    """Divisão recursiva estilo DCGen sobre caixas (x0,x1) e (y0,y1) em unidades da LARGURA (A = altura/largura).
    Devolve lista de regiões dict(x0,y0,x1,y1, itens) na ordem de leitura."""
    linhas = _intervalos(itens, "y", vao_y * A)
    regioes = []
    for g in linhas:
        cols = _intervalos(g, "x", vao_x) if prof > 1 else [g]
        larguras = [max(q["x"][1] for q in c) - min(q["x"][0] for q in c) for c in cols]
        if len(cols) > 1 and min(larguras) >= larg_min:
            for c in cols:
                regioes.append(c)
        else:
            regioes.append(g)
    out = []
    for g in regioes:
        out.append(dict(x0=min(q["x"][0] for q in g), x1=max(q["x"][1] for q in g),
                        y0=min(q["y"][0] for q in g), y1=max(q["y"][1] for q in g), itens=g))
    return out


def rotular(regioes, A):
    """Rótulos à moda do ScreenCoder, por regras espaciais e pelo tipo dos elementos."""
    for k, r in enumerate(regioes):
        tipos = [q["tipo"] for q in r["itens"]]
        larg, alt = r["x1"] - r["x0"], r["y1"] - r["y0"]
        if k == 0 and r["y0"] < 0.25 * A and ("texto" in tipos or "esfera" not in tipos):
            r["rotulo"] = "cabecalho"
        elif tipos.count("botao") + tipos.count("botao_icone") >= 2:
            r["rotulo"] = "acoes"
        elif k == len(regioes) - 1 and alt < 0.12 * A and set(tipos) <= {"texto", "botao_icone", "particula", "seta", "trajetoria"}:
            r["rotulo"] = "rodape"
        elif larg < 0.3 and alt > 0.5 * A:
            r["rotulo"] = "barra_lateral"
        else:
            r["rotulo"] = "conteudo"
    return regioes


PE_JA_CELULAR = 1.25     # altura/largura a partir da qual a imagem já é de celular (de pé)


def plano_celular(corpo, W, H, escala_max=1.6, margem=0.045, vao=0.004, obstaculos=None):
    """Lê o corpo do site (divs .el com left/top/width/height em %), divide em regiões, e devolve:
    (corpo com as variáveis do celular em cada elemento, html das fatias do fundo, css do celular, regiões p/ JSON)."""
    A = H / float(W)
    escala_max = max(1.0, float(escala_max))
    # (30/11, doug: "as fotos estão cortadas demais: corta em cima e pega a parte de baixo") imagem que já é de pé
    # (desenho de celular, recorte estreito de uma imagem maior) NÃO é dividida em regiões ampliadas: a divisão
    # cortava as fotos pela metade (rosto sumia, ficava só a parte de baixo) e repetia faixas. Ela só encolhe inteira.
    if A >= PE_JA_CELULAR:
        return corpo, "", "", []
    tags = list(TAG.finditer(corpo))
    itens = []
    for m in tags:
        p = POS.search(m.group(0))
        if not p:
            continue
        l, t, w, h = [float(v) / 100.0 for v in p.groups()]
        tipo = re.search(r'class="el ([a-z_]+)', m.group(0))
        tp = tipo.group(1) if tipo else "el"
        # a caixa da esfera inclui o espaço das órbitas (3 raios); para DIVIDIR vale o miolo (2 raios)
        cl, ct, cw, ch = (l + w / 6, t + h / 6, w * 2 / 3, h * 2 / 3) if tp == "esfera" else (l, t, w, h)
        itens.append(dict(m=m, x=(max(0.0, cl), min(1.0, cl + cw)), y=(max(0.0, ct * A), min(A, (ct + ch) * A)), box=(l, t * A, w, h * A), tipo=tp))
    if not itens:
        return corpo, "", "", []
    # textos que ficam no fundo (título, frases) também ocupam lugar: a divisão não pode cortar no meio deles
    for c in obstaculos or []:
        x, y, w, h = c["caixa"]
        itens.append(dict(m=None, x=(x, x + w), y=(y * A, (y + h) * A), box=(x, y * A, w, h * A), tipo=c.get("tipo", "texto")))
    regioes = rotular(dividir(itens, A), A)
    # cada região: margem, largura mínima (escala máxima) e fronteiras sem buraco no fundo
    oy = 0.0
    novos = {}
    for r in regioes:
        x0, x1 = max(0.0, r["x0"] - margem), min(1.0, r["x1"] + margem)
        if x1 - x0 < 1.0 / escala_max:
            # Deslocar a janela inteira nas bordas, não truncá-la.
            largura = 1.0 / escala_max
            cx = (x0 + x1) / 2
            x0 = min(1.0 - largura, max(0.0, cx - largura / 2))
            x1 = x0 + largura
        y0, y1 = max(0.0, r["y0"] - margem * A * 0.5), min(A, r["y1"] + margem * A * 0.5)
        # (30/11) a margem não pode repetir o pedaço que a região de cima já mostrou (era o texto "fantasma" duplicado)
        for q in regioes:
            if q is r:
                break
            if "ry" in q and q["rx"] < x1 and q["rx"] + q["rw"] > x0 and q["ry"] < y0 + 1e-9 < q["ry"] + q["rh"] <= r["y1"]:
                # Nunca cortar a área ocupada para eliminar uma repetição.
                y0 = min(r["y0"], max(y0, q["ry"] + q["rh"]))
        s = 1.0 / (x1 - x0)
        r.update(rx=x0, ry=y0, rw=x1 - x0, rh=y1 - y0, s=s, oy=oy)
        oy += (y1 - y0) * s + vao
    Hm = oy - vao
    for r in regioes:
        for q in r["itens"]:
            if q["m"] is None:
                continue
            X, Y, Wd, Hd = q["box"]
            ml = (X - r["rx"]) * r["s"] * 100
            mt = (r["oy"] + (Y - r["ry"]) * r["s"]) / Hm * 100
            mh = Hd / Hm * 100
            novos[q["m"].start()] = (q["m"], ";--ml:%.3f%%;--mt:%.3f%%;--mh:%.3f%%;--ms:%.4f" % (ml, mt, mh, r["s"]))
    partes, pos = [], 0
    for ini in sorted(novos):
        m, extra = novos[ini]
        tag = m.group(0)
        tag2 = re.sub(r'(style="[^"]*)"', lambda mm: mm.group(1) + extra + '"', tag, count=1)
        partes.append(corpo[pos:m.start()]); partes.append(tag2); pos = m.end()
    partes.append(corpo[pos:])
    corpo2 = "".join(partes)
    fatias = []
    for k, r in enumerate(regioes):
        fatias.append('<div class="fatia" data-regiao="%s" aria-hidden="true" style="top:%.3f%%;height:%.3f%%;'
                      'background-size:%.3f%% auto;background-position:%.4fcqw %.4fcqw"></div>' % (
                          r["rotulo"], r["oy"] / Hm * 100, r["rh"] * r["s"] / Hm * 100, r["s"] * 100,
                          -r["rx"] * r["s"] * 100, -r["ry"] * r["s"] * 100))
    regras = lambda pre: (
        "%sbody{display:block;min-height:0}\n"
        "%s.palco{width:100vw!important;aspect-ratio:1 / %.5f!important;background:none!important}\n"
        "%s.fatia{display:block;position:absolute;left:0;width:100%%;background-image:url(assets/fundo.jpg);background-repeat:no-repeat;z-index:0}\n"
        "%s.palco .el{left:var(--ml)!important;top:var(--mt)!important;height:var(--mh)!important;scale:var(--ms);transform-origin:0 0}\n"
        "%s.camada-svg,%s.camada-texto,%s#raios,%s#fundo3d{display:none}\n") % (pre, pre, Hm, pre, pre, pre, pre, pre, pre)
    css = ("\n/* ===== celular: regiões (divisão DCGen + rótulos ScreenCoder) empilhadas e ampliadas; no computador nada muda.\n"
           "   Para ver no computador: index.html?celular=1 ===== */\n.fatia{display:none}\n"
           "@media (max-width: 600px) {\n" + regras("") + "}\n" + regras("html.celular "))
    info = [dict(rotulo=r["rotulo"], caixa=[round(r["rx"], 4), round(r["ry"] / A, 4), round(r["rw"], 4), round(r["rh"] / A, 4)],
                 escala_celular=round(r["s"], 3), elementos=len(r["itens"])) for r in regioes]
    return corpo2, "".join(fatias), css, info


def _agrupar(vals, tol):
    """Agrupa números parecidos (tolerância relativa) e devolve a escala ordenada (média de cada grupo)."""
    out = []
    for v in sorted(v for v in vals if v and v > 0):
        if out and v <= out[-1][-1] * (1 + tol):
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(g) / len(g) for g in out]


def tokens_de_design(analise, regioes=None):
    """Tokens de design MEDIDOS (técnica das skills de recriar tela: paleta, escala de texto, raios, espaços),
    melhorados: cores sem repetição (ΔE CIEDE2000 < 8), tamanhos agrupados numa escala, tudo em cqw (escala com a tela).
    Devolve (css :root, dict para tokens.json)."""
    import numpy as np
    from avaliar import ciede2000, _lab
    cores = []
    def add(c, papel):
        if not c or len(c) < 3:
            return
        lab = _lab(np.array([[c[::-1]]], np.uint8))[0, 0]          # c é RGB
        for q in cores:
            if float(ciede2000(lab[None], q["lab"][None])[0]) < 8:
                return
        cores.append(dict(rgb=[int(v) for v in c[:3]], papel=papel, lab=lab))
    for c in analise.get("paleta") or []:
        add(c, "fundo")
    for c in analise.get("cores_vivas") or []:
        add(c, "destaque")
    els = analise.get("elementos", [])
    for e in els:
        if e.get("tipo") in ("botao", "campo"):
            add(e.get("cor"), "botao")
            add(e.get("cor_texto"), "texto")
    tam = _agrupar([e.get("texto_h") for e in els if e.get("tipo") in ("texto", "botao") and e.get("texto_h")], 0.18)
    raios = _agrupar([e.get("raio_borda") for e in els if e.get("tipo") in ("botao", "campo", "info", "painel") and e.get("raio_borda")], 0.25)
    espacos = []
    if regioes:
        rs = sorted(regioes, key=lambda r: r["caixa"][1])
        espacos = _agrupar([max(0.0, b["caixa"][1] - (a["caixa"][1] + a["caixa"][3])) for a, b in zip(rs, rs[1:])], 0.3)
    linhas = []
    por_papel = {}
    for c in cores:
        por_papel.setdefault(c["papel"], []).append(c)
    for papel, lst in por_papel.items():
        for i, c in enumerate(lst, 1):
            linhas.append("--cor-%s-%d:#%02x%02x%02x" % (papel, i, *c["rgb"]))
    for i, t in enumerate(tam, 1):
        linhas.append("--texto-%d:%.3fcqw" % (i, t * 100 / 0.75))
    for i, r in enumerate(raios, 1):
        linhas.append("--raio-%d:%.3fcqw" % (i, r * 100))
    for i, e in enumerate(espacos, 1):
        linhas.append("--espaco-%d:%.3fcqw" % (i, e * 100))
    css = "\n/* tokens de design medidos da imagem (cores sem repetição, escalas de texto/raio/espaço) — use var(--…) ao editar */\n:root{%s}\n" % ";".join(linhas)
    dados = dict(cores=[dict(rgb=c["rgb"], hex="#%02x%02x%02x" % tuple(c["rgb"]), papel=c["papel"]) for c in cores],
                 texto_cqw=[round(t * 100 / 0.75, 3) for t in tam], raio_cqw=[round(r * 100, 3) for r in raios],
                 espaco_cqw=[round(e * 100, 3) for e in espacos])
    return css, dados
