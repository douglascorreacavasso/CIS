# -*- coding: utf-8 -*-
"""CIS - Clone Imagem Site: o programa (12/11, Douglas). Abre o servidor e a janela do CIS, no Windows, Mac ou Linux.
Na primeira vez (ou se faltar alguma coisa) roda o verificador, que instala o que precisar.

  python cis.py               abre o CIS
  python cis.py --sem-janela  só o servidor (abra http://127.0.0.1:8765 no navegador)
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
PORTA = 8765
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
        return json.loads(urlopen(URL + "/api/status", timeout=3).read().decode("utf-8")).get("versao")
    except Exception:
        return None


def fechar_antigo():
    from urllib.request import Request, urlopen
    try:
        urlopen(Request(URL + "/api/desligar", data=b"{}", headers={"Content-Type": "application/json"}), timeout=3).read()
    except Exception:
        pass
    for _ in range(25):
        if not no_ar():
            return
        time.sleep(0.2)
    # servidor velho que nem tem /api/desligar: acha o processo dono da porta e encerra
    try:
        if os.name == "nt":
            out = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True, timeout=15).stdout
            # (a palavra muda com o idioma do Windows: LISTENING / ESCUTANDO; por isso olha o endereço remoto 0.0.0.0:0)
            pids = set()
            for ln in out.splitlines():
                c = ln.split()
                if len(c) >= 5 and c[1].endswith(":%d" % PORTA) and c[2] in ("0.0.0.0:0", "[::]:0", "*:*"):
                    pids.add(c[-1])
            for pid in pids:
                if pid.isdigit() and int(pid) != os.getpid():
                    subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True, timeout=15)
        else:
            out = subprocess.run(["lsof", "-ti", "tcp:%d" % PORTA, "-sTCP:LISTEN"], capture_output=True, text=True, timeout=15).stdout
            for pid in out.split():
                if pid.isdigit() and int(pid) != os.getpid():
                    os.kill(int(pid), 15)
    except Exception as ex:
        print("aviso ao fechar o antigo:", ex)
    for _ in range(25):
        if not no_ar():
            return
        time.sleep(0.2)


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
        if versao_aberta() == versao_disco():
            print("O CIS já está aberto; abrindo outra janela.")
            if "--sem-janela" not in sys.argv:
                PLAT.abrir_janela(URL)
            return 0
        # (12/11) o que está aberto é de uma versão antiga do código: fecha e abre o novo (senão as telas novas
        # aparecem, mas as rotas novas não existem no servidor velho)
        print("Um CIS de versão antiga está aberto: fechando e abrindo a versão nova...")
        fechar_antigo()
        if no_ar():
            print("Não consegui fechar o CIS antigo. Feche a janela preta dele e abra de novo."); return 1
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
        PLAT.abrir_janela(URL)
    print("CIS aberto em %s  (feche esta janela ou Ctrl+C para parar)" % URL)
    try:
        return srv.wait()
    except KeyboardInterrupt:
        srv.terminate()
        return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
