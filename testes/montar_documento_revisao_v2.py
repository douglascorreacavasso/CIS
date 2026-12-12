# -*- coding: utf-8 -*-
"""REVISAO_V2.html + .pdf a partir de dados_revisao_v2.json."""
import json, os, html, subprocess

S = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\09NOV_imagem_para_site\revisao_v2"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
dados = json.load(open(os.path.join(S, "dados_revisao_v2.json"), encoding="utf-8"))
e = html.escape
NOMES = {"botao": "botão", "esfera": "esfera", "info": "área de informação", "particula": "partícula", "campo": "campo",
         "botao_icone": "botão ícone", "cartao": "cartão", "seta": "seta"}
MODOS = {"fiel": "Fiel (recortes exatos da imagem)", "misto": "Misto (esferas vetoriais multicamadas + botões em CSS medido)",
         "recriado": "Recriado (tudo em código: esferas vetoriais, botões e textos em CSS)"}

resumo = []
partes = []
for b in dados:
    notas = {m["modo"]: m.get("nota_geral") for m in b["modos"]}
    resumo.append("<tr><td><b>%d</b></td><td>%s</td>%s</tr>" % (
        b["numero"], e(", ".join("%d %s" % (v, NOMES.get(k, k)) for k, v in b["contagem"].items() if k in NOMES)),
        "".join("<td>%s</td>" % ("%.0f" % notas[m] if notas.get(m) is not None else "—") for m in ("fiel", "misto", "recriado"))))
    itens = "".join("<tr><td><b>%d</b></td><td>%s</td><td>%s</td><td>☐ certo &nbsp; ☐ errado</td></tr>" % (
        i["n"], NOMES.get(i["tipo"], i["tipo"]), e(i["texto"]) or "—") for i in b.get("itens", []))
    comps = ""
    for m in b["modos"]:
        el = "".join("<li>%s %s: <b>%.0f</b></li>" % (NOMES.get(n["tipo"], n["tipo"]), e(n["texto"]), n["nota"]) for n in m.get("notas", []))
        comps += ('<h4>%s — nota geral %s</h4><p class=cam>Site: %s\\index.html</p><img src="comparacao_%02d_%s.jpg">'
                  '<p>Nota de cada esfera/botão (0–100):</p><ul class=notas>%s</ul>') % (
            MODOS[m["modo"]], "%.0f" % m["nota_geral"] if m.get("nota_geral") is not None else "—", e(m["pasta"]), b["numero"], m["modo"], el or "<li>—</li>")
    partes.append('<section><h2>Imagem %d</h2><p class=cam>%s</p><h3>O que ele achou (numerado)</h3>'
                  '<p>Verde = botão · vermelho = esfera · rosa = área de informação · cinza = partícula · ciano = campo · laranja = cartão</p>'
                  '<img src="deteccoes_%02d.jpg"><table><tr><th>nº</th><th>tipo</th><th>texto lido</th><th>sua avaliação</th></tr>%s</table>'
                  '<h3>Referência × site convertido</h3>%s</section>' % (b["numero"], e(b["arquivo"]), b["numero"], itens, comps))

doc = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Revisão 2 NERAEL Clone</title><style>
body{font:15px/1.5 "Segoe UI",sans-serif;max-width:1300px;margin:24px auto;padding:0 16px;color:#111}
img{max-width:100%%;border:1px solid #bbb;margin:6px 0 10px}
@media print{img{max-height:20cm;width:auto;page-break-inside:avoid}}
table{border-collapse:collapse;margin:8px 0 18px;font-size:13px}td,th{border:1px solid #ccc;padding:3px 8px;text-align:left}th{background:#eee}
.cam{color:#555;font-family:Consolas,monospace;font-size:12px;word-break:break-all}section{page-break-before:always}
.notas{columns:3;font-size:13px}
</style></head><body>
<h1>Revisão 2: NERAEL Clone</h1>
<p>Só as imagens que você escolheu: 12, 14, 15, 17, 20 e 23. A nota (0–100) compara o print do site gerado com a imagem original:
metade é a cor (diferença média dos pixels) e metade é a estrutura (os mesmos traços nos mesmos lugares).</p>
<h2>O que foi corrigido</h2>
<ul>
<li><b>Esfera</b>: não é mais uma bola de uma cor só. Agora cada esfera é vetorizada em 30 camadas de cor medidas da própria esfera (do escuro ao claro), as camadas claras ganham brilho neon, e o halo de fora é medido anel por anel. Rede de luz, ícone (átomo, cérebro, estrela), letra e reflexo do vidro saem da própria imagem. É código (SVG), não imagem colada.</li>
<li><b>Botão</b>: é o retângulo de borda curva inteiro (com o ícone dentro), não um pedaço do lado. A caixa é apertada até a linha neon, o raio do canto é medido, a borda/brilho de fora/brilho de dentro/vidro são medidos, o ícone é vetorizado e a seta → é reconhecida.</li>
<li><b>Área de informação</b> (as caixas de baixo da imagem 12): borda apagada e sem seta = não é botão, fica como informação, não clicável.</li>
<li><b>Esfera de verdade</b>: só as luminosas (neon/vidro). Planetas, galáxias, nuvens e a letra “O” não contam mais. As bolinhas das órbitas viram “partícula” (só cintilam, não são esferas).</li>
<li><b>Marcar à mão</b>: na tela do programa, os botões “＋ esfera” e “＋ botão” deixam marcar o que ele não achou; depois “Gerar de novo”.</li>
</ul>
<h2>Novo: corrigir, ensinar, movimento e relâmpagos</h2>
<ul>
<li><b>✥ ajustar</b>: mover a área, mudar o tamanho pelo canto, mudar o raio da esfera pela borda.</li>
<li><b>Aprende com as correções</b>: ao clicar em “Gerar de novo”, cada correção (tipo, área, o que faltou, movimento) é guardada e usada nas próximas análises de objetos parecidos (na lista aparece “aprendido”). Testei: corrigi 2 coisas, ele guardou as 2. Depois do teste, zerei o aprendizado para você começar limpo.</li>
<li><b>Movimento por objeto</b>: automático, parado, flutuar, <b>esfera 3D girando devagar</b> (agora é o padrão das esferas grandes, no lugar de sobe/desce), girar no plano, pulsar, seguir percurso.</li>
<li><b>✎ percurso</b>: desenhe o caminho clicando pontos (a ponta mostra o sentido); pode pôr vários percursos no mesmo objeto, um depois do outro.</li>
<li><b>⚡ Relâmpagos nas nuvens</b>: acha as nuvens do fundo e solta clarões e raios finos só dentro delas; “＋ nuvem” inclui outras.</li>
</ul>
<h2>Resumo</h2>
<table><tr><th>imagem</th><th>achados</th><th>nota Fiel</th><th>nota Misto</th><th>nota Recriado</th></tr>%s</table>
%s
</body></html>""" % ("".join(resumo), "".join(partes))
caminho = os.path.join(S, "REVISAO_V2.html")
open(caminho, "w", encoding="utf-8").write(doc)
pdf = os.path.join(S, "REVISAO_V2.pdf")
subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_perfil_revisao_imagem_site"),
                "--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file:///" + caminho.replace("\\", "/")], capture_output=True, timeout=180)
print(caminho, os.path.isfile(pdf) and os.path.getsize(pdf))
