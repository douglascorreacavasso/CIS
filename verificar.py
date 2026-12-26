# -*- coding: utf-8 -*-
"""VERIFICAR E INSTALAR (12/11, Douglas): confere tudo que o CIS precisa e instala o que faltar, no Windows (8, 8.1,
10, 11), no Mac e no Linux. Pode rodar quantas vezes quiser: o que já está certo ele só confirma.

  python verificar.py          confere e pergunta antes de instalar
  python verificar.py --auto   confere e instala tudo sozinho (é o que os instaladores usam)
  python verificar.py --so-ver só mostra o relatório

O relatório fica em verificacao.json (e aparece na tela).
"""
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
import plataforma as PLAT  # noqa: E402
from caminhos_cis import SAIDAS  # noqa: E402

try:
    sys.stdout.reconfigure(errors="replace")   # console antigo do Windows sem acentos
except Exception:
    pass
AUTO = "--auto" in sys.argv
SO_VER = "--so-ver" in sys.argv
SO = PLAT.SO
TESSDATA_URL = "https://github.com/tesseract-ocr/tessdata_fast/raw/main/%s.traineddata"
TESS_WIN = "https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe"
REL = []


def diga(ok, item, txt):
    marca = {True: "[ OK ]", False: "[FALTA]", None: "[aviso]"}[ok]
    print("%s %-22s %s" % (marca, item, txt))
    REL.append(dict(item=item, ok=ok, detalhe=txt))


def perguntar(txt):
    if AUTO:
        return True
    if SO_VER:
        return False
    try:
        return input(txt + " [S/n] ").strip().lower() in ("", "s", "sim", "y", "yes")
    except EOFError:
        return False


def rodar(cmd, tempo=1800, **kw):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=tempo, **kw)
        return r.returncode == 0, (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
    except Exception as ex:
        return False, str(ex)


def sudo():
    if SO == "windows" or (hasattr(os, "geteuid") and os.geteuid() == 0):
        return []
    return ["sudo"] if shutil.which("sudo") else []


def gerenciador():
    if SO == "windows":
        if shutil.which("winget"):
            return "winget"
        if shutil.which("choco"):
            return "choco"
        return None
    if SO == "mac":
        for b in ("brew", "/opt/homebrew/bin/brew", "/usr/local/bin/brew"):
            if shutil.which(b) or os.path.isfile(b):
                return shutil.which(b) or b
        return None
    for g in ("apt-get", "dnf", "yum", "pacman", "zypper"):
        if shutil.which(g):
            return g
    return None


def instalar_sistema(pacotes):
    """pacotes: {gerenciador: [nomes]}. Instala pelo gerenciador do sistema."""
    g = gerenciador()
    if not g:
        return False, "sem gerenciador de pacotes"
    nome = os.path.basename(g)
    lista = pacotes.get(nome) or pacotes.get("brew" if SO == "mac" else nome)
    if not lista:
        return False, "sem pacote para " + nome
    if nome == "apt-get":
        rodar(sudo() + ["apt-get", "update", "-y"], 900)
        return rodar(sudo() + ["apt-get", "install", "-y"] + lista)
    if nome in ("dnf", "yum"):
        return rodar(sudo() + [nome, "install", "-y"] + lista)
    if nome == "pacman":
        return rodar(sudo() + ["pacman", "-S", "--noconfirm", "--needed"] + lista)
    if nome == "zypper":
        return rodar(sudo() + ["zypper", "--non-interactive", "install"] + lista)
    if SO == "mac":
        return rodar([g, "install"] + lista)
    if nome == "winget":
        ok = True; saida = ""
        for p in lista:
            o, s = rodar(["winget", "install", "-e", "--id", p, "--silent", "--accept-package-agreements", "--accept-source-agreements"])
            ok = ok and o; saida += s
        return ok, saida
    if nome == "choco":
        return rodar(["choco", "install", "-y"] + lista)
    return False, "?"


# ---------------------------------------------------------------- 1. Python
def ver_python():
    v = sys.version_info
    if v < (3, 8):
        diga(False, "Python", "%d.%d é velho demais: o CIS precisa do 3.8 ou mais novo (use o instalador do seu sistema)." % v[:2])
        return False
    diga(True, "Python", "%s (%s)" % (platform.python_version(), sys.executable))
    return True


# ---------------------------------------------------------------- 2. bibliotecas
PIP = {"numpy": "numpy", "cv2": "opencv-python", "PIL": "Pillow", "scipy": "scipy"}
OPCIONAIS = {"scipy"}


def _importa(mod):
    ok, s = rodar([sys.executable, "-c", "import %s;print(getattr(%s,'__version__','?'))" % (mod, mod)], 120)
    return ok, s.strip().splitlines()[-1] if s.strip() else ""


def ver_bibliotecas():
    tudo = True
    ok_pip, _ = rodar([sys.executable, "-m", "pip", "--version"], 120)
    if not ok_pip and not SO_VER:
        rodar([sys.executable, "-m", "ensurepip", "--upgrade"], 600)
    for mod, pac in PIP.items():
        ok, v = _importa(mod)
        if ok:
            diga(True, pac, v); continue
        opc = mod in OPCIONAIS
        if "libGL" in v or "libgthread" in v or "libglib" in v:
            # Linux sem as bibliotecas de vídeo que o OpenCV usa
            if perguntar("O OpenCV precisa de bibliotecas do sistema (libGL). Instalar?"):
                instalar_sistema({"apt-get": ["libgl1", "libglib2.0-0"], "dnf": ["mesa-libGL", "glib2"], "yum": ["mesa-libGL", "glib2"],
                                  "pacman": ["mesa", "glib2"], "zypper": ["Mesa-libGL1", "glib2"]})
                ok, v = _importa(mod)
                if ok:
                    diga(True, pac, v + " (bibliotecas do sistema instaladas)"); continue
        if SO_VER or not perguntar("Falta %s. Instalar agora?" % pac):
            diga(None if opc else False, pac, "não instalado" + (" (opcional)" if opc else ""))
            tudo = tudo and opc; continue
        print("   instalando %s..." % pac)
        o, s = rodar([sys.executable, "-m", "pip", "install", "--upgrade", pac], 2400)
        if not o and "externally-managed" in s:
            o, s = rodar([sys.executable, "-m", "pip", "install", "--user", "--break-system-packages", pac], 2400)
        ok, v = _importa(mod)
        diga(True if ok else (None if opc else False), pac, (v + " (instalado agora)") if ok else ("não consegui instalar: " + s.strip()[-200:]))
        tudo = tudo and (ok or opc)
    return tudo


# ---------------------------------------------------------------- 3. Tesseract (ler texto das imagens)
def _baixar(url, destino):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "CIS-instalador"})
        with urllib.request.urlopen(req, timeout=300) as r, open(destino + ".part", "wb") as fh:
            shutil.copyfileobj(r, fh)
        os.replace(destino + ".part", destino)
        return True
    except Exception as ex:
        print("   não baixou %s: %s" % (url, ex))
        return False


def _idiomas(t):
    ok, s = rodar([t, "--list-langs"], 60)
    return set(x.strip() for x in s.splitlines()[1:] if x.strip()) if ok else set()


def ver_tesseract():
    t = PLAT.tesseract()
    if not t and not SO_VER and perguntar("Falta o Tesseract (lê os textos das imagens). Instalar agora?"):
        print("   instalando o Tesseract...")
        if SO == "windows":
            ok, _ = instalar_sistema({"winget": ["UB-Mannheim.TesseractOCR"], "choco": ["tesseract"]})
            if not PLAT.tesseract() and platform.machine().endswith("64"):
                exe = os.path.join(os.environ.get("TEMP", RAIZ), "tesseract_setup.exe")
                if _baixar(TESS_WIN, exe):
                    rodar([exe, "/S"], 1800)
        else:
            instalar_sistema({"brew": ["tesseract", "tesseract-lang"], "apt-get": ["tesseract-ocr", "tesseract-ocr-por", "tesseract-ocr-eng"],
                              "dnf": ["tesseract", "tesseract-langpack-por"], "yum": ["tesseract", "tesseract-langpack-por"],
                              "pacman": ["tesseract", "tesseract-data-por", "tesseract-data-eng"], "zypper": ["tesseract-ocr", "tesseract-ocr-traineddata-portuguese"]})
        t = PLAT.tesseract()
    if not t:
        diga(False, "Tesseract (OCR)", "não achei. O CIS funciona, mas não lê os textos da imagem. Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        return False
    ok, s = rodar([t, "--version"], 60)
    ver = (s.splitlines() or ["?"])[0]
    langs = _idiomas(t)
    td = PLAT.tessdata_local()
    if td:
        langs |= {"por", "eng"}
    if not {"por", "eng"} <= langs and not SO_VER and perguntar("O Tesseract não tem o português/inglês. Baixar os idiomas?"):
        d = os.path.join(RAIZ, "tessdata"); os.makedirs(d, exist_ok=True)
        for l in ("por", "eng", "osd"):
            if not os.path.isfile(os.path.join(d, l + ".traineddata")):
                _baixar(TESSDATA_URL % l, os.path.join(d, l + ".traineddata"))
        if PLAT.tessdata_local():
            langs |= {"por", "eng"}
    diga(True if {"por", "eng"} <= langs else None, "Tesseract (OCR)", "%s · idiomas: %s" % (ver, ", ".join(sorted(langs & {"por", "eng"})) or "faltam por/eng"))
    return True


# ---------------------------------------------------------------- 4. navegador (janela do CIS e importar site)
def ver_navegador():
    n = PLAT.navegador()
    if not n and not SO_VER and perguntar("Não achei Edge/Chrome (servem para a janela do CIS e para importar sites). Instalar o Chromium/Edge?"):
        if SO == "windows":
            instalar_sistema({"winget": ["Microsoft.Edge"], "choco": ["microsoft-edge"]})
        else:
            instalar_sistema({"brew": ["--cask", "chromium"], "apt-get": ["chromium"], "dnf": ["chromium"], "yum": ["chromium"], "pacman": ["chromium"], "zypper": ["chromium"]})
            if not PLAT.navegador() and gerenciador() == "apt-get":
                instalar_sistema({"apt-get": ["chromium-browser"]})
        n = PLAT.navegador()
    if n:
        diga(True, "Navegador", n)
    else:
        diga(None, "Navegador", "nenhum Edge/Chrome: o CIS abre no navegador padrão e 'Importar site' fica sem foto.")
    return True


# ---------------------------------------------------------------- 5. pastas, porta e um teste de verdade
def ver_pastas_e_teste():
    ok = True
    for nome, p in (("saidas", SAIDAS), ("aprendizado", os.path.join(RAIZ, "aprendizado"))):
        try:
            os.makedirs(p, exist_ok=True)
            t = os.path.join(p, ".teste_escrita"); open(t, "w").write("ok"); os.remove(t)
        except Exception as ex:
            diga(False, "Pasta " + nome, "sem permissão para gravar: %s" % ex); ok = False
    if ok:
        diga(True, "Pastas", "saídas externas e aprendizado/ graváveis")
    from caminhos_cis import porta_local
    porta=porta_local(); s = socket.socket()
    try:
        s.bind(("127.0.0.1", porta)); diga(True, "Porta CIS %d" % porta, "livre")
    except OSError:
        diga(None, "Porta CIS %d" % porta, "em uso; confirme identidade, não encerre outro programa")
    finally:
        s.close()
    o, r = rodar([sys.executable, "-c", "import sys;sys.path.insert(0,%r);import plataforma as P;P.ajustar();import numpy,cv2;"
                  "import analisador,gerador;im=numpy.zeros((60,90,3),numpy.uint8);cv2.rectangle(im,(10,10),(80,50),(255,120,40),-1);"
                  "print('ok', im.mean())" % RAIZ], 300, cwd=RAIZ)
    diga(True if o and "ok" in r else False, "Teste do CIS", "módulos carregam e a imagem de teste foi lida" if o else r.strip()[-300:])
    return o and ok


def main():
    print("=" * 66)
    print(" CIS - Clone Imagem Site · verificação  (%s · %s)" % (platform.platform(), time.strftime("%d/%m/%Y %H:%M")))
    print("=" * 66)
    essencial = ver_python()
    if essencial:
        essencial = ver_bibliotecas() and essencial
        ver_tesseract()
        ver_navegador()
        essencial = ver_pastas_e_teste() and essencial
    print("-" * 66)
    print("TUDO PRONTO: abra o CIS." if essencial else "Falta algo essencial (veja as linhas [FALTA]).")
    try:
        with open(os.path.join(RAIZ, "verificacao.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), sistema=PLAT.resumo(), pronto=essencial, itens=REL), fh, ensure_ascii=False, indent=1)
    except Exception:
        pass
    return 0 if essencial else 1


if __name__ == "__main__":
    sys.exit(main())
