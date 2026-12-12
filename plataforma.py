# -*- coding: utf-8 -*-
"""Plataforma (12/11, Douglas): o CIS roda igual no Windows (8, 8.1, 10, 11), no Mac e no Linux.
Aqui ficam as diferenças de cada sistema: onde está o Tesseract, qual navegador serve para fotografar sites,
como abrir uma pasta e como abrir o CIS numa janela própria. O servidor chama ajustar() logo no começo.
"""
import os
import platform
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
SO = "windows" if os.name == "nt" else ("mac" if sys.platform == "darwin" else "linux")


def _primeiro(lista):
    for p in lista:
        if p and os.path.isfile(p):
            return p
    return None


def tesseract():
    w = shutil.which("tesseract")
    if w:
        return w
    if SO == "windows":
        pf = [os.environ.get(k, "") for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        return _primeiro([os.path.join(b, "Tesseract-OCR", "tesseract.exe") for b in pf if b] +
                         [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Tesseract-OCR", "tesseract.exe")])
    return _primeiro(["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/usr/bin/tesseract"])


def navegador():
    """Edge, Chrome, Chromium ou Brave: serve para a janela do CIS e para fotografar sites importados."""
    if SO == "windows":
        bases = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
        rel = [r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe",
               r"BraveSoftware\Brave-Browser\Application\brave.exe", r"Chromium\Application\chrome.exe"]
        return _primeiro([os.path.join(b, r) for r in rel for b in bases if b])
    if SO == "mac":
        apps = ["Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "Google Chrome.app/Contents/MacOS/Google Chrome",
                "Chromium.app/Contents/MacOS/Chromium", "Brave Browser.app/Contents/MacOS/Brave Browser"]
        return _primeiro([os.path.join(b, a) for a in apps for b in ("/Applications", os.path.expanduser("~/Applications"))])
    for n in ("microsoft-edge", "microsoft-edge-stable", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "brave-browser"):
        w = shutil.which(n)
        if w:
            return w
    return _primeiro(["/snap/bin/chromium", "/opt/pw-browsers/chromium"])


def tessdata_local():
    """Idiomas do OCR baixados pelo verificador (quando o Tesseract do sistema não tem o português)."""
    d = os.path.join(RAIZ, "tessdata")
    return d if os.path.isfile(os.path.join(d, "por.traineddata")) else None


def abrir_pasta(p):
    try:
        if SO == "windows":
            os.startfile(p)  # noqa
        elif SO == "mac":
            subprocess.Popen(["open", p])
        else:
            subprocess.Popen(["xdg-open", p])
    except Exception:
        pass


def abrir_janela(url):
    """Abre o CIS como aplicativo (janela própria, sem barra do navegador); sem Edge/Chrome, abre no navegador padrão."""
    nav = navegador()
    if nav:
        try:
            # mesmo perfil do navegador de sempre: favoritos, posições e o "salvar no mesmo arquivo" continuam valendo
            subprocess.Popen([nav, "--app=" + url, "--window-size=1500,920"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            pass
    import webbrowser
    webbrowser.open(url)
    return False


def ajustar():
    """Acerta os módulos do CIS para este sistema (chamado pelo servidor antes de tudo)."""
    try:
        import analisador as A
        t = tesseract()
        if t:
            A.TESSERACT = t
        if SO != "windows":
            A.SEM_JANELA = 0          # creationflags só existe no Windows
        td = tessdata_local()
        if td and not os.environ.get("TESSDATA_PREFIX"):
            os.environ["TESSDATA_PREFIX"] = td
    except Exception:
        pass
    try:
        import calibrar as C
        n = navegador()
        if n:
            C.EDGE = n
    except Exception:
        pass


def resumo():
    return dict(sistema=SO, versao=platform.platform(), python=sys.version.split()[0], tesseract=tesseract(), navegador=navegador())


if __name__ == "__main__":
    import json
    print(json.dumps(resumo(), indent=1, ensure_ascii=False))
