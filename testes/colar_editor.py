# -*- coding: utf-8 -*-
"""Liga o editor.js na página: tira o bloco antigo de marcação, expõe globais, adiciona o CSS da barra."""
import re, io
p = r"C:\Users\Douglas\Downloads\NERAEL_CLONE\web\index.html"
s = io.open(p, encoding="utf-8").read()
if "// marcar à mão o que o detector não achou" in s:
    a = s.index("// marcar à mão o que o detector não achou")
    b = s.index("// tabela de elementos editável")
    s = s[:a] + "// (marcação, seleção, apagar, percursos e zoom estão em editor.js)\n\n" + s[b:]
s = re.sub(r'\s*<button id="aj"[^\n]*\n\s*<button id="add-esfera"[^\n]*\n\s*<button id="add-botao"[^\n]*\n\s*<button id="add-nuvem"[^\n]*\n', "\n      ", s)
if '/web/editor.js' not in s:
    s = s.replace("</script>\n</body>", "</script>\n<script src=\"/web/editor.js\"></script>\n</body>")
s = s.replace("const MOVS = {auto:", "const MOVS = window.MOVS = {auto:")
s = s.replace("let imagemDataURL = null, nomeImagem = 'imagem.png', atual = null, realce = null;",
              "let imagemDataURL = null, nomeImagem = 'imagem.png'; window.atual = null; window.realce = null;")
s = s.replace("CORES.nuvem = '#9fd3ff'; NOMES.nuvem = 'nuvem (relâmpagos)';",
              "CORES.nuvem = '#9fd3ff'; NOMES.nuvem = 'nuvem (relâmpagos)'; CORES.area = '#7fe0ff'; NOMES.area = 'área (objeto)'; window.CORES = CORES; window.NOMES = NOMES;")
s = s.replace("\nfunction aviso(t, erro){", "\nwindow.aviso = function aviso(t, erro){")
s = s.replace("\nfunction tabela(){", "\nwindow.tabela = function tabela(){")
s = s.replace("\nfunction desenhar(){", "\nwindow.desenhar = function desenhar(){")
s = s.replace("#sobre{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}",
              "#sobre{position:absolute;inset:0;width:100%;height:100%;touch-action:none}\n#quadro img{pointer-events:none;user-select:none;-webkit-user-drag:none}")
s = s.replace(".area{flex:1;position:relative;overflow:auto;display:grid;place-items:center}",
              ".area{flex:1;position:relative;overflow:auto;display:grid;place-items:center;grid-template-columns:62px 1fr}\n#soltar{grid-column:1/3}#quadro{grid-column:2}")
css = """
#ferramentas{position:sticky;left:0;top:0;align-self:start;display:flex;flex-direction:column;gap:3px;padding:6px 4px;background:var(--painel);border-right:1px solid var(--linha);z-index:5;height:100%;overflow:auto}
#ferramentas button{display:flex;flex-direction:column;align-items:center;gap:1px;padding:5px 2px;border-radius:9px;border:1px solid transparent;background:transparent;color:var(--fraco);width:52px}
#ferramentas button .ic{width:22px;height:22px}#ferramentas button .ic svg{width:100%;height:100%}
#ferramentas button .nm{font-size:10px;line-height:1.1}
#ferramentas button:hover{background:var(--painel2);color:var(--texto);border-color:var(--linha)}
#ferramentas button.on{background:rgb(124 140 255 / .22);color:#fff;border-color:var(--acento)}
#ferramentas button[data-f=lixeira]{margin-top:auto;color:#ff8a9a}#ferramentas button.alvo{background:rgb(255 107 129 / .35);border-color:var(--erro);transform:scale(1.12)}
#dica-ferr{position:absolute;left:66px;bottom:8px;max-width:60%;background:rgb(12 12 28 / .92);border:1px solid var(--linha);border-radius:10px;padding:6px 10px;font-size:12px;color:var(--texto);opacity:0;pointer-events:none;transition:opacity .15s;z-index:6}
#dica-ferr.ver{opacity:1}
#props{position:absolute;z-index:7;display:flex;flex-wrap:wrap;gap:4px;align-items:center;max-width:420px;padding:6px 8px;border-radius:12px;background:rgb(14 16 30 / .95);border:1px solid var(--acento);box-shadow:0 8px 30px rgb(0 0 0 / .5);font-size:12px}
#props input[type=text]{width:120px;padding:3px 6px}#props select{padding:3px 4px;max-width:150px}
#props button{padding:3px 6px;display:inline-flex;align-items:center;gap:3px}#props button svg{width:16px;height:16px}
#props[hidden]{display:none}
"""
if "#ferramentas{" not in s:
    s = s.replace("</style>\n</head>", css + "</style>\n</head>")
io.open(p, "w", encoding="utf-8").write(s)
print("ok", len(s), "editor.js" in s, "#ferramentas{" in s, "window.desenhar" in s)
