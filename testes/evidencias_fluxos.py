"""Capturas reais da interface CIS com Chromium, sem simular respostas HTTP."""
import base64
import os
from pathlib import Path
from tempfile import TemporaryDirectory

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
            browser.close()
    finally:
        FluxosSite.doClassCleanups()


if __name__ == "__main__":
    main()
