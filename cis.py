# -*- coding: utf-8 -*-
"""CIS - Clone Imagem Site: o programa (12/11, Douglas). Abre o servidor e a janela do CIS, no Windows, Mac ou Linux.
Na primeira vez (ou se faltar alguma coisa) roda o verificador, que instala o que precisar.

  python cis.py               abre o CIS
  python cis.py --sem-janela  só o servidor (porta local configurada)
"""
import os
import socket
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.abspath(__file__))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass
# Independent local port: never terminate another application to acquire a port.
from caminhos_cis import porta_local
PORTA=porta_local()
os.environ["PORTA_IMAGEM_SITE"]=str(PORTA)
URL = "http://127.0.0.1:%d" % PORTA


def no_ar():
    s = socket.socket(); s.settimeout(0.4)
    try:
        s.connect(("127.0.0.1", PORTA)); return True
    except OSError:
        return False
    finally:
        s.close()


def versao_disco():
    try:
        import versao_codigo
        return versao_codigo.atual()
    except Exception:
        return None


def versao_aberta():
    import json
    from urllib.request import urlopen
    try:
        d=json.loads(urlopen(URL + "/api/status", timeout=3).read().decode("utf-8"))
        return d.get("versao") if d.get("app_identity")=="cis-clone-imagem-site/1" else None
    except Exception:
        return None


def fechar_antigo():
    """Deprecated; never send shutdown or taskkill to a port of uncertain ownership."""
    raise RuntimeError("Feche somente a instância CIS identificada; porta ocupada não será encerrada.")

def falta_algo(com_pil=False):
    try:
        import numpy, cv2  # noqa: F401
        if com_pil:
            import PIL  # noqa: F401  (13/11: a ferramenta de texto precisa; sem ele o CIS abre do mesmo jeito)
        return False
    except Exception:
        return True


def main():
    import plataforma as PLAT
    if "--sem-janela" not in sys.argv and not PLAT.janela_nativa_disponivel():return 3
    if falta_algo(com_pil=True) or not os.path.isfile(os.path.join(RAIZ, "verificacao.json")):
        print("Primeira vez (ou faltando algo): verificando e instalando o que o CIS precisa...")
        subprocess.call([sys.executable, os.path.join(RAIZ, "verificar.py"), "--auto"])
        if falta_algo():
            print("Ainda falta o OpenCV/numpy. Rode o instalador do seu sistema (INSTALAR - ...).")
            try:
                input("Enter para sair...")
            except Exception:
                pass
            return 1
    if no_ar():
        if versao_aberta() is not None and versao_aberta() == versao_disco():
            print("O CIS já está aberto; abrindo outra janela.")
            if "--sem-janela" not in sys.argv:
                if not PLAT.abrir_janela(URL) and PLAT.janela_nativa_obrigatoria():return 3
            return 0
        # (12/11) o que está aberto é de uma versão antiga do código: fecha e abre o novo (senão as telas novas
        # aparecem, mas as rotas novas não existem no servidor velho)
        print("Porta ocupada por versão diferente ou outro programa. Nenhum processo será encerrado.")
        return 2
    # (12/11, Douglas) fechou a janela do CIS = o servidor fecha sozinho (e a janela preta, se houver, junto).
    # Aberto pelo atalho (pythonw, sem janela preta): o que o servidor escreveria vai para logs/servidor.log
    amb = dict(os.environ, CIS_AUTO_FECHAR="1", PYTHONIOENCODING="utf-8")
    saida = None
    if sys.stdout is None or os.path.basename(sys.executable).lower().startswith("pythonw"):
        os.makedirs(os.path.join(RAIZ, "logs"), exist_ok=True)
        saida = open(os.path.join(RAIZ, "logs", "servidor.log"), "a", encoding="utf-8")
    srv = subprocess.Popen([sys.executable, os.path.join(RAIZ, "servidor.py")], cwd=RAIZ, env=amb, stdout=saida, stderr=saida)
    for _ in range(150):
        if no_ar() or srv.poll() is not None:
            break
        time.sleep(0.2)
    if srv.poll() is not None:
        print("O servidor não abriu (veja a mensagem acima)."); return srv.returncode or 1
    if "--sem-janela" not in sys.argv:
        if not PLAT.abrir_janela(URL) and PLAT.janela_nativa_obrigatoria():
            # Only the server child just started by this launcher; never an occupied port/process.
            if srv.poll() is None:srv.terminate();srv.wait(timeout=8)
            return 3
    print("CIS aberto em %s  (feche esta janela ou Ctrl+C para parar)" % URL)
    try:
        return srv.wait()
    except KeyboardInterrupt:
        srv.terminate()
        return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
