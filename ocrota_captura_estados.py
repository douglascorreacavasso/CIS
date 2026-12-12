# -*- coding: utf-8 -*-
"""(01/12/2026) Captura por ESTADOS para a ponte Ocrota ↔ CIS (roda no Python que tem o Playwright).
Um quadro parado em cada estado (body.ligado e a variável --on) e 2 s puxando a 1ª corda na diagonal
(1 s puxando, 1 s de volta de mola), em fps quadros por segundo.
Uso: python ocrota_captura_estados.py <url> <pasta_saida> <W> <H> '<["desligado","ligado"]>' <fps>"""
import json
import sys

from playwright.sync_api import sync_playwright

url, out, W, H, est, fps = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), json.loads(sys.argv[5]), float(sys.argv[6])
JS_ESTADO = """on => { document.body.classList.toggle('ligado', on); document.documentElement.style.setProperty('--on', on ? '1' : '0'); }"""
n = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.goto(url)
    pg.wait_for_function("window.CIS_RELOGIO && window.CIS_RELOGIO.pronto")
    pg.wait_for_timeout(300)
    for e in est:
        pg.evaluate(JS_ESTADO, e == "ligado")
        pg.wait_for_timeout(150)
        pg.screenshot(path="%s/estado_%s.png" % (out, e))
        n += 1
    pg.evaluate(JS_ESTADO, False)
    c = pg.locator("circle").first
    if c.count():
        bb = c.bounding_box()
        x, y = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
        pg.mouse.move(x, y)
        pg.mouse.down()
        k, q = 0, int(fps)
        for i in range(q):
            f = (i + 1) / q
            pg.mouse.move(x + 0.18 * W * f, y + 0.16 * H * f)
            pg.wait_for_timeout(1000 / fps)
            pg.screenshot(path="%s/corda_%04d.png" % (out, k))
            k += 1
        pg.mouse.up()
        for i in range(q):
            pg.wait_for_timeout(1000 / fps)
            pg.screenshot(path="%s/corda_%04d.png" % (out, k))
            k += 1
        n += k
    b.close()
print(n)
