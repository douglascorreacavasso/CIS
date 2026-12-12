# -*- coding: utf-8 -*-
"""(27/11, Claude) Página em Feedbacks\\01 - CIS (460 sites) com a tabela de acerto por plataforma (e o que foi ou não
testado ao vivo). Os prints ficam no E: (fora do C); a página aponta para eles."""
import html, json, os, sys
from collections import Counter, defaultdict
B = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, B)
import base_plataformas as BP
L = json.load(open(os.path.join(B, "resultado_plataformas.json"), encoding="utf-8"))
OUT = r"C:\Users\Douglas\Downloads\Feedbacks\01 - CIS (460 sites)\PLATAFORMAS_TESTE_27NOV.html"
e = html.escape
por = defaultdict(list)
for l in L:
    por[l["plataforma"]].append(l)
h = ["""<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><title>CIS - padrões de plataformas: teste ao vivo (27/11)</title><style>
body{background:#0b0a1c;color:#ecebff;font:14px/1.5 'Segoe UI',sans-serif;max-width:1400px;margin:0 auto;padding:18px}
table{border-collapse:collapse;margin:8px 0}td,th{border:1px solid #2c2860;padding:4px 7px;vertical-align:top;font-size:12.5px}th{background:#141236}
.ok{color:#3cc87a;font-weight:600}.no{color:#e6505a;font-weight:600}.mei{color:#f0b43c;font-weight:600}a{color:#b48aff}small{color:#a9a5d6}
img{max-width:260px;border-radius:4px}</style></head><body>
<h1>CIS: padrões de plataformas específicas, teste em páginas reais (27/11/2026)</h1>
<p>Base fixa: <code>CIS - Clone Imagem Site\\base_plataformas.py</code> (%d plataformas, %d páginas típicas, cada uma subtipo de um tipo genérico).
Teste: páginas <b>públicas, sem login</b>, abertas no Edge sem janela, com perfil vazio, uma de cada vez com pausa (ritmo moderado), só para
estudo. Prints em <code>E:\\PROJETOS\\CIS\\BANCADA_PLATAFORMAS\\paginas</code> (fora do C). Para cada página: abriu de verdade? o CIS
reconheceu a <b>plataforma</b> e a <b>página</b> certas (com endereço + código + texto + cores)? e <b>só pelo que se vê</b> (texto e cores,
como numa imagem)? achou os <b>clicáveis principais</b> esperados?</p>
<h2>Tabela por plataforma</h2><table><tr><th>plataforma</th><th>tipo genérico</th><th>páginas testadas</th><th>abriram de verdade</th><th>plataforma certa</th><th>página certa</th><th>só pelo visual</th><th>clicáveis principais achados</th></tr>""" % (
    len(BP.PLATAFORMAS), sum(len(p["paginas"]) for p in BP.PLATAFORMAS.values()))]
T = Counter()
def cl(a, b):
    return "ok" if b and a == b else ("mei" if a else "no")
for k, p in BP.PLATAFORMAS.items():
    ls = por.get(k, [])
    n = len(ls); ab = sum(1 for l in ls if l["estado"] == "aberta"); po = sum(l["plataforma_ok"] for l in ls); pg = sum(l["pagina_ok"] for l in ls)
    vo = sum(l["so_visual_ok"] for l in ls); es = sum(len(l["principais"]) for l in ls); ac = sum(1 for l in ls for x in l["principais"] if x["achou"])
    T.update(dict(n=n, ab=ab, po=po, pg=pg, vo=vo, es=es, ac=ac))
    h.append("<tr><td>%s</td><td>%s</td><td>%d</td><td class='%s'>%d</td><td class='%s'>%d/%d</td><td class='%s'>%d/%d</td><td class='%s'>%d/%d</td><td class='%s'>%d/%d</td></tr>" % (
        e(p["nome"]), e(p["generico"]), n, cl(ab, n), ab, cl(po, n), po, n, cl(pg, n), pg, n, cl(vo, n), vo, n, cl(ac, es), ac, es))
h.append("<tr><th>TOTAL</th><th></th><th>%d</th><th>%d</th><th>%d/%d</th><th>%d/%d</th><th>%d/%d</th><th>%d/%d</th></tr></table>" % (
    T["n"], T["ab"], T["po"], T["n"], T["pg"], T["n"], T["vo"], T["n"], T["ac"], T["es"]))
ab_ls = [l for l in L if l["estado"] == "aberta"]
h.append("<p>Só nas páginas que <b>abriram de verdade</b> (%d): plataforma certa %d, página certa %d, só pelo visual: plataforma %d e página %d, clicáveis principais %d de %d.</p>" % (
    len(ab_ls), sum(l["plataforma_ok"] for l in ab_ls), sum(l["pagina_ok"] for l in ab_ls), sum(l["so_visual_ok"] for l in ab_ls), sum(l.get("so_visual_pagina_ok", 0) for l in ab_ls),
    sum(1 for l in ab_ls for x in l["principais"] if x["achou"]), sum(len(l["principais"]) for l in ab_ls)))
h.append("<h2>O que NÃO foi testado ao vivo</h2><p>Páginas que só existem com login ou que bloquearam o visitante: ficam na base pelos padrões conhecidos de design, marcadas <code>ao_vivo=False</code> (ou bloqueadas no teste):</p><ul>")
for k, p in BP.PLATAFORMAS.items():
    nao = [n for n, pg in p["paginas"].items() if pg.get("ao_vivo") is False]
    blo = sorted({l["pagina"] + " (" + l["estado"] + ")" for l in por.get(k, []) if l["estado"] != "aberta"})
    if nao or blo:
        h.append("<li><b>%s</b>: %s%s</li>" % (e(p["nome"]), ("só pelo padrão de design: " + ", ".join(nao)) if nao else "", ("; no teste: " + "; ".join(blo)) if blo else ""))
h.append("</ul><h2>Página por página</h2><table><tr><th>#</th><th>plataforma / página</th><th>estado</th><th>reconheceu</th><th>só visual</th><th>clicáveis lidos (ícones sem texto)</th><th>principais (achou / quantos)</th><th>print</th></tr>")
for l in L:
    pr = "<br>".join("<span class='%s'>%s</span> %s%s" % ("ok" if x["achou"] else "no", "✓" if x["achou"] else "✗", e(x["nome"]), (" (%d)" % x["quantos"]) if x["quantos"] else "") for x in l["principais"])
    img = ("<a href='file:///E:/PROJETOS/CIS/BANCADA_PLATAFORMAS/paginas/%s' target='_blank'><img src='file:///E:/PROJETOS/CIS/BANCADA_PLATAFORMAS/paginas/%s' loading='lazy'></a>" % (l["print"], l["print"])) if l.get("print") else ""
    h.append("<tr><td>%d</td><td>%s / %s<br><small>%s</small></td><td class='%s'>%s</td><td class='%s'>%s / %s</td><td class='%s'>%s</td><td>%d (%d)</td><td>%s</td><td>%s</td></tr>" % (
        l["i"], e(BP.PLATAFORMAS[l["plataforma"]]["nome"]), e(l["pagina"]), e((l.get("final") or l.get("url") or "")[:90]), "ok" if l["estado"] == "aberta" else "mei", e(l["estado"]),
        "ok" if l["pagina_ok"] else ("mei" if l["plataforma_ok"] else "no"), e(str(l["reconheceu"])), e(str(l["pagina_reconhecida"])), "ok" if l["so_visual_ok"] else "no", e(str(l["so_visual"])),
        l["clicaveis_lidos"], l["icones_sem_texto"], pr, img))
h.append("</table></body></html>")
open(OUT, "w", encoding="utf-8").write("\n".join(h))
print("ok", OUT, dict(T))
