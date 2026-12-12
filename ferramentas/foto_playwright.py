# -*- coding: utf-8 -*-
"""(22/11) Foto de uma página pelo Chromium do Playwright (Python do sistema). Usado quando o Edge sem janela não
gera a foto (Edge 158 deixou de gravar --screenshot neste PC). Uso: python foto_playwright.py URL LARGURA ALTURA SAIDA.png [espera_ms]"""
import sys

from playwright.sync_api import sync_playwright

url, w, h, png = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
espera = int(sys.argv[5]) if len(sys.argv) > 5 else 3000
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": w, "height": h})
    pg.goto(url, wait_until="load", timeout=120000)
    pg.wait_for_timeout(espera)
    pg.screenshot(path=png)
    b.close()
