"""Capturas reais da interface CIS com Chromium, sem simular respostas HTTP."""
import base64
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# Execução direta (python testes/evidencias_fluxos.py) precisa da raiz.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comparar_capturas import salvar, geometria, avaliar_candidato
from calibrar_geometria import ensaiar
from calibrar_cores import ensaiar as ensaiar_cores, medir as medir_cores
from calibrar_conjunto import ensaiar as ensaiar_conjunto
from correspondencia_ui import coletar, parear
from correspondencia_visual import parear_imagem

from playwright.sync_api import sync_playwright
from test_fluxos_site import FluxosSite


def main():
    out = Path(os.environ.get("CIS_EVIDENCIAS", "evidencias-fluxos")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    FluxosSite.setUpClass()
    try:
        with TemporaryDirectory() as tmp, sync_playwright() as p:
            root = Path(tmp)
            fixture = root / "layout.png"
            fixture.write_bytes(base64.b64decode(FluxosSite().imagem().split(",", 1)[1]))
            site = root / "site-exemplo"
            site.mkdir()
            (site / "index.html").write_text(
                '<!doctype html><html><head><title>Exemplo CIS</title><link rel="stylesheet" href="estilo.css"></head>'
                '<body><h1>Site existente</h1><button>Editar</button></body></html>', encoding="utf-8")
            (site / "estilo.css").write_text("body{background:#12243a;color:white;font:24px system-ui;padding:40px}", encoding="utf-8")
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 950}, accept_downloads=True)
            page.add_init_script("localStorage.setItem('cis_tour_inicio_v1','1')")
            page.goto(FluxosSite.base, wait_until="domcontentloaded")
            page.locator('#central button[data-c="imagem"]').wait_for(timeout=30000)
            page.screenshot(path=str(out / "00-central.png"))
            with page.expect_file_chooser(timeout=15000) as fc:
                page.locator('#central button[data-c="imagem"]').click()
            fc.value.set_files(str(fixture))
            page.wait_for_function("window.atual && window.atual.rascunho", timeout=30000)
            page.evaluate("window.opcoes = ((original) => () => ({...original(), usar_visao:false, variantes:false, reverificar:false}))(window.opcoes)")
            page.get_by_role("button", name="Analisar", exact=True).click()
            page.wait_for_function("window.atual && !window.atual.rascunho && window.atual.url !== 'about:blank'", timeout=300000)
            page.locator("#site").wait_for(state="visible")
            page.screenshot(path=str(out / "01-imagem-site.png"))
            # Testa a página gerada diretamente no Chromium, incluindo teclado.
            url = page.evaluate("window.atual.url")
            preview = browser.new_page(viewport={"width":390,"height":844}, reduced_motion="reduce")
            preview.goto(FluxosSite.base + url, wait_until="domcontentloaded")
            preview.evaluate("""() => {
                const el = document.querySelector('[data-clicavel] button');
                if (!el) return;
                const pai = el.closest('[data-clicavel]');
                window.__cisTeclas = 0;
                window.CIS_ACAO = window.CIS_ACAO || {};
                window.CIS_ACAO[pai.id] = {acao:'teste'};
                window.cisAcao = () => { window.__cisTeclas++; return true; };
            }""")
            if preview.locator('[data-clicavel] button').count():
                btn = preview.locator('[data-clicavel] button').first
                btn.focus()
                btn.press("Enter")
                assert preview.evaluate("window.__cisTeclas") == 1
                btn.press("Space")
                assert preview.evaluate("window.__cisTeclas") == 2
            preview.screenshot(path=str(out / "01b-site-celular.png"))
            preview.close()
            # Fluxo de imagem: referência sem DOM, caixas da análise existente.
            auditoria_img=browser.new_page(viewport={"width":640,"height":480},reduced_motion="reduce")
            auditoria_img.goto(FluxosSite.base+url+("&" if "?" in url else "?")+"cis_auditoria=1",wait_until="domcontentloaded")
            auditoria_img.locator("body.cis-auditoria .palco").wait_for(state="visible")
            auditoria_img.evaluate("document.fonts.ready")
            captura_img=out / "12-imagem-reconstruida-alinhada.png"
            auditoria_img.screenshot(path=str(captura_img),animations="disabled")
            elementos=page.evaluate("window.atual.analise.elementos")
            rimg=parear_imagem(fixture,captura_img,elementos,coletar(auditoria_img,reconstruido=True))
            (out / "correspondencias-imagem.json").write_text(json.dumps(rimg,ensure_ascii=False,indent=2),encoding="utf-8")
            assert rimg["estado"]=="analisado",rimg
            if rimg["controles"]:
                ensaio_img=ensaiar_conjunto(auditoria_img,rimg["controles"],fixture,out / "imagem-calibracao")
                (out / "imagem-calibracao.json").write_text(json.dumps(ensaio_img,indent=2),encoding="utf-8")
            auditoria_img.close()
            page.evaluate("document.querySelector('#barra-proj button').click()")
            page.locator('#central button[data-c="site"]').click()
            with page.expect_file_chooser(timeout=15000) as fc:
                page.locator("#cis-link-pasta").click()
            fc.value.set_files(str(site))
            page.wait_for_function("window.atual && window.atual.importado && window.atual.url !== 'about:blank'", timeout=300000)
            page.screenshot(path=str(out / "02-site-importado.png"))
            page.locator("#bp-fonte").click()
            page.wait_for_function("document.querySelector('#cis-fonte textarea').value.includes('Site existente')", timeout=30000)
            editor = page.locator("#cis-fonte textarea")
            editor.fill(editor.input_value().replace("Site existente", "Site editado"))
            page.locator('#cis-fonte [data-a="salvar"]').click()
            page.wait_for_function("document.querySelector('#cis-fonte .estado').textContent.includes('Arquivo salvo')", timeout=30000)
            page.screenshot(path=str(out / "03-editor-fonte.png"))
            with page.expect_download(timeout=30000) as download:
                page.locator('#cis-fonte [data-a="zip"]').click()
            download.value.save_as(str(out / "site-editado.zip"))
            page.locator('#cis-fonte [data-a="fechar"]').click()
            page.evaluate("document.querySelector('#barra-proj button').click()")
            page.locator('#central button[data-c="zero"]').click()
            page.locator('#vazio-modo [data-x="criar"]').click()
            page.wait_for_function("window.atual && window.atual.analise.pagina_em_branco && !window.atual.rascunho", timeout=300000)
            page.screenshot(path=str(out / "04-do-zero.png"))
            # Exercita o motor novo em uma página real, não só em strings CSS.
            from test_fluxos_site import data_uri
            html = """<!doctype html><html><head><style>
            body{margin:0;background:#203046;color:white;font:20px sans-serif}
            button{position:absolute;left:120px;top:120px;width:260px;height:64px;
              color:white;font:400 18px/24px Arial,sans-serif;letter-spacing:1px;padding:4px 20px 8px 12px;text-align:left;white-space:normal;background:linear-gradient(120deg,#204a80,#9864bc);
              opacity:.85;border:2px solid #8ea9cc;border-radius:12px;
              box-shadow:0 4px 10px rgba(0,0,0,.4);backdrop-filter:blur(8px)}
            </style></head><body><button aria-haspopup="menu" aria-controls="opcoes">Salvar alterações</button><div id="opcoes" hidden><a href="https://example.com/">Ajuda</a><button>Opção local</button><button aria-haspopup="menu" aria-controls="sub">Produtos</button><div id="sub" hidden><a href="https://example.com/produtos">Catálogo</a></div></div></body></html>"""
            j = FluxosSite.post("/api/importar_site", {"nome":"estilos_dom_fixture",
                "arquivos":[{"caminho":"index.html","dados":data_uri(html.encode(),"text/html")}],
                "opcoes":{"modo":"recriado","animacao":"nenhuma","entrada3d":False,"variantes":False}})
            medido = next(e for e in j["analise"]["elementos"] if e.get("do_site") and e.get("tipo")=="botao")
            assert "linear-gradient" in medido["estilo_site"]["imagem_fundo"]
            original = browser.new_page(viewport={"width":1440,"height":600},reduced_motion="reduce")
            original.goto(FluxosSite.base + "/saidas/" + j["id"] + "/site_original/index.html")
            original.locator("body > button").wait_for(state="visible")
            original.evaluate("document.fonts.ready")
            caixa_original = original.locator("body > button").bounding_box()
            cores_original = medir_cores(original.locator("body > button"))
            controles_originais=coletar(original)
            tipografia_original = original.locator("body > button").evaluate("(e)=>{const s=getComputedStyle(e);return {fonte:s.fontFamily,tam:s.fontSize,peso:s.fontWeight,espaco:s.letterSpacing,linha:s.lineHeight}}")
            original.screenshot(path=str(out / "05-estilos-original.png"))
            original.close()
            reconstruido = browser.new_page(viewport={"width":1440,"height":600},reduced_motion="reduce")
            reconstruido.goto(FluxosSite.base + j["url"],wait_until="domcontentloaded")
            btn = reconstruido.locator('[id="'+medido["id"]+'"] button')
            btn.wait_for(state="visible")
            css = btn.evaluate("(e) => { const s=getComputedStyle(e); return {fundo:s.backgroundImage,opacidade:s.opacity,vidro:s.backdropFilter,raio:s.borderRadius}; }")
            assert "linear-gradient" in css["fundo"], css
            assert abs(float(css["opacidade"])-.85)<.01, css
            assert "blur(" in css["vidro"], css
            assert css["raio"] != "0px", css
            tipografia = btn.evaluate("(e)=>{const s=getComputedStyle(e);return {fonte:s.fontFamily,tam:s.fontSize,peso:getComputedStyle(e.querySelector('.rotulo')).fontWeight,espaco:s.letterSpacing,linha:s.lineHeight,largura:e.closest('.palco').clientWidth}}")
            assert tipografia["peso"] == tipografia_original["peso"] == "400", tipografia
            assert "arial" in tipografia["fonte"].lower(), tipografia
            assert abs(float(tipografia["tam"].removesuffix("px"))-18*tipografia["largura"]/1440)<.5, tipografia
            layout_controle = btn.evaluate("(e)=>{const s=getComputedStyle(e);return {padding:[s.paddingTop,s.paddingRight,s.paddingBottom,s.paddingLeft].map(parseFloat),alinhamento:s.justifyContent,quebra:getComputedStyle(e.querySelector('.rotulo')).whiteSpace,largura:e.closest('.palco').clientWidth}}")
            # Chromium pode serializar flex-start como flow-start. Confere
            # também a posição física, não só o nome da propriedade CSS.
            assert layout_controle["alinhamento"] in ("flex-start","flow-start","start"), layout_controle
            margem = btn.evaluate("""(e)=>{const s=getComputedStyle(e),r=e.getBoundingClientRect(),
                t=e.querySelector('.rotulo').getBoundingClientRect();
                return t.left-r.left-parseFloat(s.borderLeftWidth)-parseFloat(s.paddingLeft)}""")
            assert abs(margem)<1.5, margem
            assert layout_controle["quebra"] == "normal", layout_controle
            assert all(abs(a-b*layout_controle["largura"]/1440)<.3 for a,b in zip(layout_controle["padding"],[4,20,8,12])), layout_controle
            reconstruido.evaluate("window.dispatchEvent(new Event('resize'))")
            assert btn.evaluate("(e)=>e.style.getPropertyValue('font-size')") != ""
            (out / "espacamento-botao.json").write_text(json.dumps(layout_controle,indent=2),encoding="utf-8")
            (out / "tipografia-botao.json").write_text(json.dumps({"original":tipografia_original,"reconstruido":tipografia},indent=2),encoding="utf-8")
            reconstruido.screenshot(path=str(out / "06-estilos-reconstruido.png"))
            salvar(out / "05-estilos-original.png", out / "06-estilos-reconstruido.png",
                   out / "comparacao-estilos.json", mapa_saida=out / "09-mapa-divergencias.png")
            diag = geometria(caixa_original, btn.bounding_box())
            assert diag["estado"] == "medido", diag
            (out / "geometria-botao.json").write_text(json.dumps(diag,indent=2),encoding="utf-8")
            # Controle negativo: a mesma reconstrução não é melhoria.
            controle = avaliar_candidato(out / "05-estilos-original.png",
                out / "06-estilos-reconstruido.png", out / "06-estilos-reconstruido.png")
            assert not controle["candidato_visual"] and controle["ganho_mae"] == 0
            # Compara também a referência sem o encaixe padrão na altura.
            # Não substitui o layout do usuário nem pressupõe ganho visual.
            audit = browser.new_page(viewport={"width":1440,"height":600},reduced_motion="reduce")
            sep = "&" if "?" in j["url"] else "?"
            audit.goto(FluxosSite.base+j["url"]+sep+"cis_auditoria=1",wait_until="domcontentloaded")
            audit.locator("body.cis-auditoria .palco").wait_for(state="visible")
            area = audit.locator(".palco").bounding_box()
            assert abs(area["width"]-1440)<1 and abs(area["x"])<1 and abs(area["y"])<1, area
            audit.evaluate("document.fonts.ready")
            audit.screenshot(path=str(out / "10-reconstrucao-alinhada.png"))
            salva = salvar(out / "05-estilos-original.png",out / "10-reconstrucao-alinhada.png",
                out / "comparacao-alinhada.json",mapa_saida=out / "11-mapa-alinhado.png")
            assert salva["largura"] == 1440 and salva["altura"] == 600
            diag_alinhado=geometria(caixa_original,audit.locator('[id="'+medido["id"]+'"] button').bounding_box())
            (out / "geometria-alinhada.json").write_text(json.dumps(diag_alinhado,indent=2),encoding="utf-8")
            seletor = '[id="'+medido["id"]+'"] button'
            relatorio = ensaiar(audit,seletor,caixa_original,out / "05-estilos-original.png",out / "calibracao-real")
            (out / "calibracao-real.json").write_text(json.dumps(relatorio,indent=2),encoding="utf-8")
            assert not relatorio["aplicado"]
            rel_cores=ensaiar_cores(audit,seletor,cores_original,out / "05-estilos-original.png",out / "cores-real")
            (out / "cores-real.json").write_text(json.dumps(rel_cores,indent=2),encoding="utf-8")
            assert not rel_cores["aplicado"]
            pares=parear(controles_originais,coletar(audit,reconstruido=True))
            (out / "correspondencias-dom.json").write_text(json.dumps(pares,ensure_ascii=False,indent=2),encoding="utf-8")
            assert any(c["id"]==medido["id"] for c in pares["controles"]),pares
            rel_conjunto=ensaiar_conjunto(audit,pares["controles"],
                out / "05-estilos-original.png",out / "conjunto-real")
            (out / "conjunto-real.json").write_text(json.dumps(rel_conjunto,indent=2),encoding="utf-8")
            assert not rel_conjunto["aplicado"]
            # Controle positivo: reproduz um deslocamento conhecido de 12 px
            # em uma página de teste e exige recuperação real no Chromium.
            pagina_teste = browser.new_page(viewport={"width":400,"height":240})
            pagina_teste.set_content("""<body class="cis-auditoria" style="margin:0;background:#fff">
            <div class="el" style="position:absolute;left:80px;top:70px;width:120px;height:50px">
            <button id="cal" style="display:block;width:100%;height:100%;border:0;background:#176b87;color:white">Teste</button></div></body>""")
            controle_alvo=pagina_teste.locator("#cal")
            caixa_ref=controle_alvo.bounding_box()
            referencia_cal=out / "calibracao-referencia.png"
            pagina_teste.screenshot(path=str(referencia_cal))
            controle_alvo.evaluate("e=>e.parentElement.style.left='92px'")
            estilo_antes=controle_alvo.evaluate("e=>e.parentElement.getAttribute('style')")
            r=ensaiar(pagina_teste,"#cal",caixa_ref,referencia_cal,out / "calibracao-controle")
            assert r["melhor"]=="posicao",r
            assert r["tentativas"][0]["geometria"]["iou"]==1,r
            assert controle_alvo.evaluate("e=>e.parentElement.getAttribute('style')")==estilo_antes
            assert controle_alvo.bounding_box()["x"]==92
            (out / "calibracao-controle.json").write_text(json.dumps(r,indent=2),encoding="utf-8")
            # Controle de cor independente: referência correta, depois
            # altera somente o fundo e exige melhora sem mudar geometria.
            controle_alvo.evaluate("e=>{e.parentElement.style.left='80px';}")
            cores_ref=medir_cores(controle_alvo)
            controle_alvo.evaluate("e=>e.style.backgroundColor='rgb(200, 50, 40)'")
            estilo_cor_antes=controle_alvo.get_attribute("style")
            rcor=ensaiar_cores(pagina_teste,"#cal",cores_ref,referencia_cal,out / "cores-controle")
            assert rcor["melhor"]=="fundo",rcor
            assert rcor["tentativas"][0]["geometria_preservada"],rcor
            assert controle_alvo.get_attribute("style")==estilo_cor_antes
            (out / "cores-controle.json").write_text(json.dumps(rcor,indent=2),encoding="utf-8")
            # Dois controles independentes com erros diferentes.
            pagina_teste.set_content("""<body class="cis-auditoria" style="margin:0;background:white">
            <div class="el" style="position:absolute;left:40px;top:50px;width:100px;height:40px"><button id="a" style="width:100%;height:100%;border:0;background:#176b87;color:white">A</button></div>
            <div class="el" style="position:absolute;left:220px;top:140px;width:100px;height:40px"><button id="b" style="width:100%;height:100%;border:0;background:#26783a;color:white">B</button></div>
            </body>""")
            alvos=[pagina_teste.locator("#a"),pagina_teste.locator("#b")]
            controles=[{"seletor":"#"+nome,"caixa_original":a.bounding_box(),"css_original":medir_cores(a)}
                       for nome,a in zip(("a","b"),alvos)]
            ref=out / "conjunto-referencia.png"
            pagina_teste.screenshot(path=str(ref),animations="disabled")
            alvos[0].evaluate("e=>e.parentElement.style.left='52px'")
            alvos[1].evaluate("e=>e.style.backgroundColor='rgb(200,50,40)'")
            estilos=[a.evaluate("e=>[e.getAttribute('style'),e.parentElement.getAttribute('style')]") for a in alvos]
            rc=ensaiar_conjunto(pagina_teste,controles,ref,out / "conjunto-controle")
            assert rc["melhor"]=="todos-combinados",rc
            assert not rc["aplicado"]
            assert estilos==[a.evaluate("e=>[e.getAttribute('style'),e.parentElement.getAttribute('style')]") for a in alvos]
            (out / "conjunto-controle.json").write_text(json.dumps(rc,indent=2),encoding="utf-8")
            pagina_teste.close()
            audit.close()
            btn.click()
            popup = reconstruido.locator("#cis-menu-popup")
            popup.wait_for(state="visible")
            assert popup.locator("a").get_attribute("href") == "https://example.com/"
            assert popup.get_by_role("button",name="Opção local").is_disabled()
            assert btn.get_attribute("aria-expanded") == "true"
            reconstruido.screenshot(path=str(out / "07-menu-aberto.png"))
            popup.get_by_role("button",name="Produtos, submenu").click()
            assert popup.is_visible(), "Submenu foi fechado durante o clique"
            assert popup.get_by_role("link",name="Catálogo").get_attribute("href") == "https://example.com/produtos"
            reconstruido.screenshot(path=str(out / "08-submenu.png"))
            reconstruido.keyboard.press("ArrowLeft")
            assert popup.get_by_role("button",name="Produtos, submenu").evaluate("(e) => e === document.activeElement")
            reconstruido.keyboard.press("Escape")
            assert popup.is_hidden()
            assert btn.get_attribute("aria-expanded") == "false"
            assert btn.evaluate("(e) => e === document.activeElement")
            # Também verifica ativação por teclado e fechamento externo.
            btn.press("Enter")
            assert popup.is_visible()
            popup.get_by_role("button",name="Produtos, submenu").press("Enter")
            assert popup.get_by_role("link",name="Catálogo").is_visible()
            reconstruido.mouse.click(4,4)
            assert popup.is_hidden()
            reconstruido.close()
            browser.close()
    finally:
        FluxosSite.doClassCleanups()


if __name__ == "__main__":
    main()
