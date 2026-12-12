# -*- coding: utf-8 -*-
"""Monta REVISAO.html (e o PDF via Edge) a partir de dados_revisao.json."""
import json, os, html, subprocess

S = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\09NOV_imagem_para_site\revisao"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
d = json.load(open(os.path.join(S, "dados_revisao.json"), encoding="utf-8"))
e = html.escape
NOMES = {"tela_inicial": "Tela inicial (espaço)", "telas_1A_1D": "Telas 1A a 1D", "como_jogar": "Como Jogar"}
MODOS = {"fiel": "Fiel (recortes exatos)", "misto": "Misto (botões refeitos em CSS)", "recriado": "Recriado (tudo em CSS)"}

lista = "".join("<tr><td><b>%d</b></td><td class=cam>%s</td><td>☐ do site &nbsp; ☐ não é</td></tr>" % (i + 1, e(f))
                for i, f in enumerate(d["imagens"]))
partes = []
for b in d["blocos"]:
    esf = "".join("<tr><td><b>%d</b></td><td>%s</td><td>%.1f%% · %.1f%%</td><td>☐ certa &nbsp; ☐ errada</td></tr>" % (
        x["n"], e(x["texto"]) or "—", x["cx"], x["cy"]) for x in b["esferas"])
    comps = "".join('<h4>%s</h4><p class=cam>Site: %s\\index.html</p><img src="%s">' % (
        MODOS[m["modo"]], e(m["pasta"]), os.path.basename(m["comp"])) for m in b["modos"])
    cont = ", ".join("%d %s" % (v, k.replace("_", " ")) for k, v in b["contagem"].items())
    partes.append(
        '<section><h2>%s</h2><p class=cam>Referência (nº %d da lista): %s</p><p><b>Achados:</b> %s</p>'
        '<p><b>Botões e campos lidos:</b> %s</p>'
        '<h3>Esferas que eu localizei (%d), numeradas</h3><img src="02_esferas_numeradas_%s.jpg">'
        '<table><tr><th>nº</th><th>letra lida</th><th>posição (x · y)</th><th>sua avaliação</th></tr>%s</table>'
        '<h3>Referência × site convertido (HTML/CSS/JS)</h3>%s</section>' % (
            NOMES[b["nome"]], b["numero"], e(b["arquivo"]), e(cont), e(", ".join(b["botoes"])),
            b["n_esferas"], b["nome"], esf, comps))

doc = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Revisão NERAEL Clone</title><style>
body{font:15px/1.5 "Segoe UI",sans-serif;max-width:1300px;margin:24px auto;padding:0 16px;color:#111}
img{max-width:100%%;border:1px solid #bbb;margin:6px 0 14px}
@media print{img{max-height:22cm;width:auto;page-break-inside:avoid}}
table{border-collapse:collapse;margin:8px 0 18px;font-size:13px}td,th{border:1px solid #ccc;padding:3px 8px;text-align:left}th{background:#eee}
.cam{color:#555;font-family:Consolas,monospace;font-size:12px;word-break:break-all}section{page-break-before:always}
</style></head><body>
<h1>Revisão: NERAEL Clone</h1>
<p>Gerado em 09/11/2026. Marque o que está certo e o que está errado e me diga os números.</p>
<h2>1. Imagens das esferas que eu achei no D:, numeradas</h2>
<p>Diga quais números são <b>realmente do site NERAEL</b> e quais eu peguei errado.</p>
<img src="01_imagens_encontradas_numeradas.jpg">
<table><tr><th>nº</th><th>caminho completo</th><th>sua avaliação</th></tr>%s</table>
<h2>2 e 3. Esferas localizadas e site convertido, imagem por imagem</h2>
%s
</body></html>""" % (lista, "".join(partes))

caminho = os.path.join(S, "REVISAO.html")
open(caminho, "w", encoding="utf-8").write(doc)
pdf = os.path.join(S, "REVISAO.pdf")
subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_perfil_revisao_imagem_site"),
                "--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file:///" + caminho.replace("\\", "/")], capture_output=True, timeout=120)
print(caminho, os.path.isfile(pdf) and os.path.getsize(pdf))
