# -*- coding: utf-8 -*-
"""
Servidor local do programa "CIS - Clone Imagem Site" (imagem → site).
Abra:  http://127.0.0.1:8765   (só aceita conexões desta máquina)
"""
import os, sys, json, re, base64, time, threading, zipfile, io, traceback, mimetypes, glob, unicodedata
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
import analisador as A
import gerador as G
import calibrar as CAL
import avaliar as AV
import exportar as EXP
import aprendiz_erros as AE
import aprendizado as AP
import diario_aprendizado as DA
import direcoes as DIR
import plataforma as PLAT
import versao_codigo as _VC
import preservar as PRES
import cerebro_cis as CER
import componentes as COMP
from caminhos_cis import SAIDAS, porta_local
VERSAO = _VC.atual()      # (12/11) o cis.py compara com o código no disco
PLAT.ajustar()   # (12/11) Windows / Mac / Linux: Tesseract, navegador e janelas do sistema certo

WEB = os.path.join(RAIZ, "web")
PORTA = porta_local()
PASTAS_EXEMPLO = [
    r"D:\PROGRAMAS\MY_AI\03_JOGOS_SIMULACOES_E_EXPERIMENTOS_VISUAIS\JOGO ESFERAS NERAEL",
    r"D:\PROGRAMAS\MY_AI\03_JOGOS_SIMULACOES_E_EXPERIMENTOS_VISUAIS\JOGO ESFERAS NERAEL\imagens site  JOGO NERAEL",
]
TRAVA = threading.Lock()       # uma análise pesada por vez
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("image/x-icon", ".ico")


def exemplos():
    lst = []
    for p in PASTAS_EXEMPLO:
        for f in sorted(glob.glob(os.path.join(p, "*"))):
            if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and os.path.getsize(f) < 15e6 and "Copia" not in f:
                lst.append(f)
    return lst


def slug(nome):
    nome = unicodedata.normalize("NFKD", os.path.splitext(nome or "imagem")[0]).encode("ascii", "ignore").decode()
    nome = re.sub(r"[^A-Za-z0-9]+", "_", nome).strip("_")[:40] or "imagem"
    import uuid
    return "%s_%s_%s" % (time.strftime("%Y%m%d_%H%M%S"), nome, uuid.uuid4().hex[:8])


def caminho_seguro(base, rel):
    p = os.path.normpath(os.path.join(base, rel))
    return p if p.startswith(os.path.normpath(base) + os.sep) or p == os.path.normpath(base) else None


class Tratador(BaseHTTPRequestHandler):
    server_version = "CIS/1.0"

    def log_message(self, fmt, *args):
        sys.stdout.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def _json(self, obj, cod=200):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(cod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _arquivo(self, p, baixar=None, previa_isolada=False):
        if not p or not os.path.isfile(p):
            return self._json({"erro": "não encontrado"}, 404)
        with open(p, "rb") as fh:
            dados = fh.read()
        tipo = mimetypes.guess_type(p)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo in ("application/json", "text/javascript"):
            tipo += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        if previa_isolada:
            self.send_header("Content-Security-Policy", "sandbox; default-src 'none'; style-src 'self' 'unsafe-inline' data:; img-src 'self' data:; font-src 'self' data:; media-src 'self' data:; script-src 'none'; form-action 'none'; object-src 'none'; base-uri 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
        if baixar:
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % baixar)
        self.end_headers()
        self.wfile.write(dados)

    def _corpo(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}

    # ------------------------------------------------------------ GET
    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        rota = unquote(u.path)
        if rota == "/api/cain-r23/status":
            import cain_cis_r23 as C23
            expected="127.0.0.1:"+str(self.server.server_address[1])
            if self.headers.get("Host")!=expected:return self._json({"erro":"Host inválido"},403)
            return self._json({"token":C23.TOKEN,"scope":"propostas isoladas"})
        if rota.startswith("/api/site-study/"):
            import site_study as SS
            try:
                expected="127.0.0.1:"+str(self.server.server_address[1])
                if self.headers.get("Host")!=expected or self.headers.get("Origin", "http://"+expected)!="http://"+expected:
                    return self._json({"erro":"Origem inválida"},403)
                if rota == "/api/site-study/preview":
                    j=(q.get("id") or [""])[0]
                    return self._arquivo(str(SS.jobpath(j)/"preview.png"))
                return self._json(SS.dispatch_get(rota,q))
            except Exception as ex:
                return self._json({"erro":str(ex)},400)
        if rota in ("/", "/index.html"):
            return self._arquivo(os.path.join(WEB, "index.html"))
        if rota == "/favicon.ico":
            return self._arquivo(os.path.join(WEB, "cis.ico"))
        if rota.startswith("/web/"):
            return self._arquivo(caminho_seguro(WEB, rota[5:]))
        if rota.startswith("/manual/"):
            return self._arquivo(caminho_seguro(RAIZ, rota[8:]))
        if rota.startswith("/saidas/"):
            p = caminho_seguro(SAIDAS, rota[8:])
            partes = os.path.relpath(p, SAIDAS).replace(os.sep, "/").split("/") if p else []
            isolado = len(partes) > 1 and partes[1] in ("site_original", "site_editavel")
            return self._arquivo(p, previa_isolada=isolado)
        if rota == "/api/site_fonte_zip" or rota.startswith("/api/site_fonte_preview/"):
            import site_fonte as SF
            try:
                if rota == "/api/site_fonte_zip":
                    dados = SF.exportar(SAIDAS, q.get("id", [""])[0])
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Disposition", 'attachment; filename="CIS-site-editado.zip"')
                    self.send_header("Content-Length", str(len(dados)))
                    self.end_headers()
                    self.wfile.write(dados)
                    return
                idt, rel = rota[len("/api/site_fonte_preview/"):].split("/", 1)
                return self._arquivo(str(SF.arquivo(SAIDAS, idt, rel)), previa_isolada=True)
            except (ValueError, OSError) as ex:
                return self._json({"erro": str(ex)}, 400)
        if rota == "/api/v3_campos":
            import esfera_v3 as E3
            return self._json(dict(campos=E3.CAMPOS, padrao=E3.PADRAO))
        if rota == "/api/temporarios":
            # (11/11) lista dos salvamentos automáticos (os mais novos primeiro); "pendente" = mais novo que o último salvar manual
            base = os.path.join(SAIDAS, "_temporarios"); itens = []
            if os.path.isdir(base):
                for idt in os.listdir(base):
                    d_ = os.path.join(base, idt)
                    if not os.path.isdir(d_):
                        continue
                    fs = sorted(f for f in os.listdir(d_) if f.endswith(".json"))
                    ult_manual = max([f for f in fs if "_manual" in f] or [""])
                    for f in fs[-12:]:
                        itens.append(dict(id=idt, arquivo=f, quando="%s/%s %s:%s" % (f[6:8], f[4:6], f[9:11], f[11:13]), manual="_manual" in f,
                                          pendente=f > ult_manual and "_manual" not in f, t=f[:15]))
            itens.sort(key=lambda x: x["t"], reverse=True)
            return self._json(dict(itens=itens[:60]))
        if rota == "/api/aprendizado":
            # (12/11) registro da semana + rede de fórmulas/regras/receitas (separada do Nerael)
            if "baixar" in (parse_qs(urlparse(self.path).query) or {}):
                if os.path.isfile(DA.REDE):
                    return self._arquivo(DA.REDE, baixar="rede_cis.json")
                return self._json({"erro": "a rede ainda está vazia"}, 404)
            return self._json(dict(semana=DA.registro_semana(), rede=DA.resumo_rede(), cerebro=CER.relatorio()))
        if rota in ("/api/fontes", "/api/efeitos"):
            import texto_api as TXA
            return self._json(TXA.fontes() if rota == "/api/fontes" else TXA.efeitos())
        if rota == "/api/vivo":
            # (12/11, Douglas) a janela do CIS avisa que está aberta; fechou a janela = o servidor (e a janela preta) fecha
            global _ULTIMO_PING, _SAINDO
            _ULTIMO_PING = time.time(); _SAINDO = bool(q.get("saindo"))
            return self._json(dict(ok=True))
        if rota == "/api/dispositivo":
            import dispositivo as DEV
            return self._json(DEV.info())
        if rota == "/api/status":
            return self._json(dict(app_identity="cis-clone-imagem-site/1", versao=VERSAO, ollama=A.ollama_disponivel(), tesseract=os.path.isfile(A.TESSERACT), aprendizado=AP.total(),
                                   pasta_saidas=SAIDAS, exemplos=[os.path.basename(f) for f in exemplos()]))
        if rota == "/api/exemplo":
            lst = exemplos()
            i = int(q.get("i", ["0"])[0])
            if 0 <= i < len(lst):
                return self._arquivo(lst[i])
            return self._json({"erro": "exemplo inexistente"}, 404)
        if rota in ("/api/zip", "/api/exportar"):
            idt = q.get("id", [""])[0]
            pasta = caminho_seguro(SAIDAS, idt)
            if not pasta or not os.path.isdir(pasta):
                return self._json({"erro": "id inválido"}, 404)
            if not os.path.isfile(os.path.join(pasta, "index.html")):
                return self._json({"erro": "Gere o site antes de exportar."}, 409)
            tipo = q.get("tipo", ["site"])[0]
            if tipo not in ("site", "arquivo", "completo"):
                tipo = "site"
            nome, dados = EXP.exportar(pasta, tipo)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8" if nome.endswith(".html") else "application/zip")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % nome)
            self.end_headers()
            self.wfile.write(dados)
            return
        if rota == "/api/nuvem":
            # (10/11) ferramenta "Fazer nuvem": prévia / PNG para usar em qualquer site
            import nuvens as NV
            try:
                cfg = json.loads(q.get("cfg", ["{}"])[0] or "{}")
            except Exception:
                cfg = {}
            w = max(32, min(2400, int(float(q.get("w", ["640"])[0]))))
            h = max(32, min(2400, int(float(q.get("h", ["420"])[0]))))
            dados = NV.gerar_png(cfg, w, h)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "max-age=3600")
            if q.get("baixar"):
                self.send_header("Content-Disposition", 'attachment; filename="nuvem_%s_%s.png"' % (cfg.get("tom", "claro"), cfg.get("semente", 1)))
            self.end_headers()
            self.wfile.write(dados)
            return
        if rota == "/api/trabalho":
            # (10/11, Douglas) reabrir um trabalho salvo: imagem + marcações (a mais nova: salvas no editor ou do último "Gerar")
            idt = q.get("id", [""])[0]
            pasta = caminho_seguro(SAIDAS, idt)
            if not pasta or not os.path.isfile(os.path.join(pasta, "analise.json")):
                return self._json({"erro": "trabalho não encontrado"}, 404)
            with open(os.path.join(pasta, "analise.json"), encoding="utf-8") as fh:
                salvo = json.load(fh)
            mp = os.path.join(pasta, "marcacoes_editor.json")
            if os.path.isfile(mp) and os.path.getmtime(mp) > os.path.getmtime(os.path.join(pasta, "analise.json")) - 1:
                try:
                    with open(mp, encoding="utf-8") as fh:
                        m = json.load(fh)
                    salvo["analise"]["elementos"] = m.get("elementos", salvo["analise"]["elementos"])
                    salvo["opcoes_editor"] = m.get("opcoes")
                except Exception:
                    traceback.print_exc()
            ent = (glob.glob(os.path.join(pasta, "entrada.*")) or [""])[0]
            return self._json(dict(id=idt, analise=salvo["analise"], opcoes=salvo.get("opcoes_editor") or salvo.get("opcoes") or {},
                                   entrada="/saidas/%s/%s" % (idt, os.path.basename(ent)), url="/saidas/%s/index.html" % idt,
                                   tem_site=os.path.isfile(os.path.join(pasta, "index.html")), pasta=pasta))
        if rota == "/api/projeto":
            # (10/11 22:12) projeto = as páginas do site (cada página é um trabalho: imagem + marcações)
            arq = os.path.join(SAIDAS, "projetos.json")
            try:
                with open(arq, encoding="utf-8") as fh:
                    return self._json(json.load(fh))
            except Exception:
                return self._json({"projetos": {}, "atual": ""})
        if rota == "/api/arquivos":
            pasta = caminho_seguro(SAIDAS, q.get("id", [""])[0])
            if not pasta or not os.path.isdir(pasta):
                return self._json({"erro": "id inválido"}, 404)
            itens = []
            for raiz, dirs, fs in os.walk(pasta):
                dirs.sort()
                for f in sorted(fs):
                    c = os.path.join(raiz, f)
                    itens.append(dict(caminho=os.path.relpath(c, pasta).replace(os.sep, "/"), tamanho=os.path.getsize(c)))
            return self._json(dict(itens=itens[:3000]))
        if rota == "/api/exportar_projeto":
            ids = [i for i in q.get("ids", [""])[0].split(",") if i]
            pastas = [caminho_seguro(SAIDAS, i) for i in ids]
            if not pastas or any(not p_ or not os.path.isdir(p_) for p_ in pastas):
                return self._json({"erro": "páginas inválidas"}, 404)
            if len(set(ids)) != len(ids):
                return self._json({"erro": "Páginas duplicadas no projeto."}, 400)
            if any(not os.path.isfile(os.path.join(p_, "index.html")) for p_ in pastas):
                return self._json({"erro": "Gere todas as páginas antes de exportar."}, 409)
            nome, dados = EXP.exportar_projeto(pastas, q.get("nome", ["site"])[0])
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % nome)
            self.end_headers()
            self.wfile.write(dados)
            return
        if rota == "/api/miniatura":
            # (12/11, Douglas) miniatura da página para a central de projetos (jpg pequeno, guardado na pasta do trabalho)
            pasta = caminho_seguro(SAIDAS, q.get("id", [""])[0])
            if not pasta or not os.path.isdir(pasta):
                return self._json({"erro": "id inválido"}, 404)
            mini = os.path.join(pasta, "_miniatura.jpg")
            ent = (glob.glob(os.path.join(pasta, "entrada.*")) or [""])[0]
            if ent and (not os.path.isfile(mini) or os.path.getmtime(mini) < os.path.getmtime(ent)):
                try:
                    import cv2 as _cv
                    im = _cv.imread(ent)
                    if im is not None:
                        f = 320.0 / max(1, im.shape[1])
                        im = _cv.resize(im, (320, max(1, int(im.shape[0] * f))), interpolation=_cv.INTER_AREA)
                        _cv.imwrite(mini, im[:max(1, min(im.shape[0], 200))], [_cv.IMWRITE_JPEG_QUALITY, 80])
                except Exception:
                    traceback.print_exc()
            if os.path.isfile(mini):
                return self._arquivo(mini)
            return self._json({"erro": "sem imagem"}, 404)
        if rota == "/api/historico":
            itens = []
            for p in sorted(glob.glob(os.path.join(SAIDAS, "*", "analise.json")), key=os.path.getmtime, reverse=True)[:60]:
                pp = os.path.dirname(p); mp = os.path.join(pp, "marcacoes_editor.json")
                itens.append(dict(id=os.path.basename(pp), quando=time.strftime("%d/%m %H:%M", time.localtime(max(os.path.getmtime(p), os.path.getmtime(mp) if os.path.isfile(mp) else 0)))))
            return self._json(dict(itens=itens))
        if rota.startswith("/api/redir/"):   # (12/11) Redirecionador (web/redirecionador.html) – tudo em redirecionador.py
            import redirecionador as RDR
            r = RDR.get(rota, q, SAIDAS)
            if r: return self._json(*r)
        return self._json({"erro": "rota desconhecida"}, 404)

    # ------------------------------------------------------------ POST
    def do_POST(self):
        global _EM_USO
        with _VIVO_TRAVA:
            _EM_USO += 1
        try:
            return self._do_post()
        finally:
            with _VIVO_TRAVA:
                _EM_USO -= 1

    def _do_post(self):
        rota = urlparse(self.path).path
        if rota.startswith("/api/cain-r23/"):
            import cain_cis_r23 as C23
            expected="127.0.0.1:"+str(self.server.server_address[1])
            if self.headers.get("Host")!=expected or self.headers.get("Origin")!="http://"+expected or self.headers.get("X-CIS-CAIN-CSRF")!=C23.TOKEN:
                return self._json({"erro":"Origem/token inválidos"},403)
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":
                return self._json({"erro":"JSON necessário"},415)
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=8192 or self.headers.get("Transfer-Encoding"):
                    self.close_connection=True
                    return self._json({"erro":"Entrada limitada"},413)
                if rota not in ("/api/cain-r23/explorar","/api/cain-r23/feedback","/api/cain-r23/export"):
                    return self._json({"erro":"Rota desconhecida"},404)
                return self._json(C23.dispatch(rota,self._corpo()))
            except Exception as ex:
                return self._json({"erro":str(ex)[:200]},400)
        if rota.startswith("/api/site-study/"):
            import site_study as SS
            try:
                host=self.headers.get("Host","")
                expected="127.0.0.1:"+str(self.server.server_address[1])
                if host!=expected or self.headers.get("Origin")!="http://"+expected or self.headers.get("X-CIS-SITE-CSRF")!=SS.TOKEN:
                    return self._json({"erro":"Origem ou autorização inválida"},403)
                if self.headers.get("Content-Type","").split(";")[0]!="application/json":
                    return self._json({"erro":"JSON necessário"},415)
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=16384:
                    self.close_connection=True
                    return self._json({"erro":"Tamanho inválido"},413)
                return self._json(SS.dispatch_post(rota,self._corpo()))
            except Exception as ex:
                return self._json({"erro":str(ex)},400)
        if rota == "/api/vivo":                       # sendBeacon da janela que está fechando (POST, sem corpo)
            global _ULTIMO_PING, _SAINDO
            _ULTIMO_PING = time.time(); _SAINDO = "saindo" in urlparse(self.path).query
            return self._json(dict(ok=True))
        try:
            if rota.startswith("/api/marca/"):
                # 40 MiB binários em base64 + margem para o envelope JSON.
                limite = 56 * 1024 * 1024
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    self.close_connection = True
                    return self._json({"erro": "tamanho da requisição inválido"}, 400)
                if n < 0 or self.headers.get("Transfer-Encoding"):
                    self.close_connection = True
                    return self._json({"erro": "formato de requisição inválido"}, 400)
                if n > limite:
                    self.close_connection = True
                    return self._json({"erro": "requisição de imagem muito grande"}, 413)
            dados = self._corpo()
            if rota == "/api/site_fonte":
                import site_fonte as SF
                return self._json(SF.tratar(SAIDAS, dados))
            if rota == "/api/analisar":
                return self._json(self.analisar(dados))
            if rota == "/api/rascunho":
                return self._json(self.rascunho(dados))
            if rota == "/api/importar_site":
                return self._json(self.importar_site(dados))
            if rota == "/api/aval":
                # (16/11) aval do doug, réplica por réplica (aval_cis.py; tela em /saidas/_aval/index.html)
                import aval_cis as _AVAL
                dados["_base_url"] = "http://127.0.0.1:%d" % self.server.server_address[1]
                return self._json(_AVAL.tratar(dados))
            if rota == "/api/versao_paleta":
                return self._json(self.versao_paleta(dados))
            if rota == "/api/gerar":
                return self._json(self.gerar(dados))
            if rota == "/api/salvar_marcas":
                # (10/11) salvamento automático das marcações do editor (não perde nada se fechar ou reiniciar)
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                if not pasta or not os.path.isdir(pasta):
                    return self._json({"erro": "id inválido"}, 404)
                tmp = os.path.join(pasta, "marcacoes_editor.json.tmp")
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(dict(elementos=dados.get("elementos") or [], opcoes=dados.get("opcoes") or {}, quando=time.strftime("%Y-%m-%d %H:%M:%S")), fh, ensure_ascii=False)
                os.replace(tmp, os.path.join(pasta, "marcacoes_editor.json"))
                # (11/11 22:42, Douglas) cópia de segurança em "temporários" (queda de luz / esqueceu de salvar):
                # no máximo 1 por minuto por trabalho, guarda as 30 últimas; "Salvar projeto" marca como salvo de verdade
                idt = os.path.basename(pasta)
                tdir = os.path.join(SAIDAS, "_temporarios", idt)
                os.makedirs(tdir, exist_ok=True)
                ex = sorted(f for f in os.listdir(tdir) if f.endswith(".json"))
                agora = time.time()
                if dados.get("manual") or not ex or agora - os.path.getmtime(os.path.join(tdir, ex[-1])) > 60:
                    nome = time.strftime("%Y%m%d_%H%M%S") + ("_manual" if dados.get("manual") else "") + ".json"
                    with open(os.path.join(tdir, nome), "w", encoding="utf-8") as fh:
                        json.dump(dict(elementos=dados.get("elementos") or [], opcoes=dados.get("opcoes") or {}, trabalho=idt,
                                       quando=time.strftime("%Y-%m-%d %H:%M:%S"), manual=bool(dados.get("manual")), arquivo=dados.get("arquivo") or ""), fh, ensure_ascii=False)
                    for f in sorted(f for f in os.listdir(tdir) if f.endswith(".json"))[:-30]:
                        try:
                            os.remove(os.path.join(tdir, f))
                        except OSError:
                            pass
                return self._json(dict(ok=True))
            if rota == "/api/tirar_fundo":
                # (12/11) prévia ao vivo do "tirar fundo": camada (removido apagado, mantido verde) + resultado
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                ent = pasta and (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
                if not ent:
                    return self._json({"erro": "id inválido"}, 404)
                import cv2 as _cv, fundo_tirar as _TF
                im = _cv.imread(ent)
                return self._json(_TF.previa(im, dados.get("el") or {}, dados.get("elementos") or [], pasta))
            if rota in ("/api/separar", "/api/separar_aprender"):
                # (15/11) Separar objetos: retângulo em volta de uma fileira/grade -> um objeto por item, com contorno por nós;
                # a correção do usuário vira aprendizado (separar.py, aprendizado/separar.json)
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                ent = pasta and (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
                if not ent:
                    return self._json({"erro": "id inválido"}, 404)
                import separar as _SEP
                if rota == "/api/separar":
                    return self._json(dict(ok=True, objetos=_SEP.separar(_SEP._ler_img(ent), dados.get("caixa") or [0, 0, 1, 1])))
                return self._json(_SEP.aprender(ent, dados.get("selecao") or [0, 0, 1, 1], dados.get("certos") or [],
                                                proposta=dados.get("proposta"), origem="editor"))
            if rota == "/api/paleta_previa":
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                ent = pasta and (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
                if not ent:
                    return self._json({"erro": "id inválido"}, 404)
                import cv2 as _cv, paleta_area as _PA
                return self._json(_PA.previa(_cv.imread(ent), dados.get("el") or {}, pasta))
            if rota == "/api/treino_focado":
                # (13/11, Douglas) caneta do treino focado: compara site x imagem só ali, corrige e guarda o caso
                import treino_focado as TF_
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                if not pasta or not os.path.isdir(pasta):
                    return self._json({"erro": "trabalho não encontrado"}, 404)
                return self._json(TF_.analisar(pasta, "http://127.0.0.1:%d" % self.server.server_address[1], dados.get("caixa"),
                                               dados.get("tracos"), dados.get("raio"), dados.get("elementos")))
            if rota == "/api/fundo_usuario":
                # (12/11) plano de fundo importado pela pessoa: fica em assets/fundo_usuario.jpg do trabalho
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                if not pasta or not os.path.isdir(pasta):
                    return self._json({"erro": "id inválido"}, 404)
                import numpy as _np, cv2 as _cv, base64 as _b64
                b64 = str(dados.get("imagem") or "").split(",", 1)[-1]
                im = _cv.imdecode(_np.frombuffer(_b64.b64decode(b64), _np.uint8), _cv.IMREAD_COLOR)
                if im is None:
                    return self._json({"erro": "imagem inválida"}, 400)
                os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)
                m_ = max(im.shape[:2])
                if m_ > 3200:
                    im = _cv.resize(im, None, fx=3200 / m_, fy=3200 / m_, interpolation=_cv.INTER_AREA)
                nome_ = dados.get("nome") if dados.get("nome") in ("fundo_usuario", "paleta_ref", "tf_fundo") or re.fullmatch(r"(paleta|janela)_[A-Za-z0-9]{1,24}", str(dados.get("nome") or "")) else "fundo_usuario"
                _cv.imwrite(os.path.join(pasta, "assets", nome_ + ".jpg"), im, [_cv.IMWRITE_JPEG_QUALITY, 90])
                return self._json(dict(ok=True, img="assets/%s.jpg" % nome_, tamanho=[im.shape[1], im.shape[0]]))
            if rota == "/api/resgatar":
                idt = os.path.basename(str(dados.get("id") or "")); f = os.path.basename(str(dados.get("arquivo") or ""))
                arq = caminho_seguro(os.path.join(SAIDAS, "_temporarios"), idt + "/" + f)
                if not arq or not os.path.isfile(arq):
                    return self._json({"erro": "salvamento não encontrado"}, 404)
                return self._json(json.load(open(arq, encoding="utf-8")))
            if rota == "/api/projeto":
                arq = os.path.join(SAIDAS, "projetos.json")
                with open(arq + ".tmp", "w", encoding="utf-8") as fh:
                    json.dump(dict(projetos=dados.get("projetos") or {}, atual=dados.get("atual") or ""), fh, ensure_ascii=False, indent=1)
                os.replace(arq + ".tmp", arq)
                return self._json(dict(ok=True))
            if rota == "/api/salvar_codigo":
                # (10/11 22:12) aba Código: o index.html editado à mão; o que o gerador fez fica em index_gerado.html
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                if not pasta or not os.path.isdir(pasta):
                    return self._json({"erro": "id inválido"}, 404)
                ger = os.path.join(pasta, "index_gerado.html")
                idx = os.path.join(pasta, "index.html")
                if not os.path.exists(ger) or os.path.getmtime(idx) > os.path.getmtime(ger) + 1:
                    import shutil
                    shutil.copyfile(idx, ger)
                with open(idx + ".tmp", "w", encoding="utf-8") as fh:
                    fh.write(dados.get("html") or "")
                os.replace(idx + ".tmp", idx)
                with open(os.path.join(pasta, "index_editado.html"), "w", encoding="utf-8") as fh:
                    fh.write(dados.get("html") or "")
                return self._json(dict(ok=True))
            if rota == "/api/vento_ref":
                # (11/11) réplica de vento: guarda a imagem COM vento (do GPT) ao lado do trabalho e confere se alinha
                import base64, re as _re
                import numpy as _np, cv2 as _cv
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                if not pasta or not os.path.isdir(pasta):
                    return self._json({"erro": "id inválido"}, 404)
                el_id = _re.sub(r"[^A-Za-z0-9_-]", "", str(dados.get("el") or "v"))[:40] or "v"
                b64 = str(dados.get("dados") or "").split(",", 1)[-1]
                im = _cv.imdecode(_np.frombuffer(base64.b64decode(b64), _np.uint8), _cv.IMREAD_COLOR)
                if im is None:
                    return self._json({"erro": "não consegui abrir essa imagem"}, 400)
                nome = "vento_ref_%s.png" % el_id
                _cv.imwrite(os.path.join(pasta, nome), im)
                info = {}
                try:
                    import vento_replica as _VR
                    limpa = _cv.imread(os.path.join(pasta, "entrada.png"), _cv.IMREAD_COLOR)
                    fa = min(1.0, 1672.0 / limpa.shape[1])
                    if fa < 1:
                        limpa = _cv.resize(limpa, None, fx=fa, fy=fa, interpolation=_cv.INTER_AREA)
                    an = json.load(open(os.path.join(pasta, "marcacoes_editor.json"), encoding="utf-8")).get("elementos", []) if os.path.exists(os.path.join(pasta, "marcacoes_editor.json")) else []
                    R = _VR.extrair(limpa, im, an)
                    info = dict(alinhamento=round(R["cc"], 3), area=round(float((R["mascara"] > 0).mean()), 4))
                    # biblioteca de estilos aprendidos (as imagens de vento que ele mandou)
                    lib = os.path.join(RAIZ, "aprendizado", "ventos"); os.makedirs(lib, exist_ok=True)
                    _cv.imwrite(os.path.join(lib, "%s_%s.png" % (os.path.basename(pasta), el_id)), im)
                except Exception as e_:
                    info = dict(aviso=str(e_)[:200])
                return self._json(dict(ok=True, ref=nome, **info))
            if rota == "/api/recorte_ruim":
                # (10/11) botão "ainda não ficou bom" do recorte de esfera: o nível sobe e fica aprendido p/ as próximas
                import gerador as _G
                _G.aprender_nivel_recorte(int(dados.get("nivel") or 1), dict(id=dados.get("id"), **(dados.get("info") or {})))
                return self._json(dict(ok=True))
            if rota == "/api/apontar":
                return self._json(self.apontar(dados))
            if rota == "/api/esquecer":
                AP.esquecer()   # move o arquivo para .apagado_<hora> (não apaga de vez)
                return self._json(dict(ok=True, aprendizado=AP.total()))
            if rota == "/api/dispositivo":
                # (12/11, Douglas) Configurações → processar com: placa de vídeo (CUDA, padrão) ou processador
                import dispositivo as DEV
                import restaurador as RS
                r = DEV.definir(dados.get("preferencia"))
                RS.lama_trocar_dispositivo()
                return self._json(r)
            if rota == "/api/desligar":
                # (12/11) o cis.py pede para a versão antiga sair quando o código mudou (só aceita da própria máquina)
                if self.client_address[0] not in ("127.0.0.1", "::1"):
                    return self._json({"erro": "só da própria máquina"}, 403)
                self._json(dict(ok=True))
                threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0)), daemon=True).start()
                return
            if rota.startswith("/api/texto/") or rota == "/api/efeito/aprender":
                # (12/11, Douglas) ferramenta de texto (fontes aprendidas) e efeitos desconhecidos de botões/listas
                import texto_api as TXA
                pasta = caminho_seguro(SAIDAS, dados.get("id", ""))
                if not pasta or not os.path.isdir(pasta):
                    return self._json({"erro": "id inválido"}, 404)
                return self._json(TXA.tratar(rota, dados, pasta))
            if rota.startswith("/api/marca/"):
                # (12/11) área "Remoção de marca d'água" (marca_api.py → marca_dagua.py + restaurador.py)
                import marca_api as _MAPI
                return self._json(_MAPI.tratar_serializado(rota, dados))
            if rota == "/api/abrir_pasta":
                pasta = caminho_seguro(SAIDAS, dados.get("id", "")) or SAIDAS
                PLAT.abrir_pasta(pasta if os.path.isdir(pasta) else SAIDAS)
                return self._json(dict(ok=True, pasta=pasta))
            if rota.startswith("/api/redir/"):   # (12/11) Redirecionador – salvar
                import redirecionador as RDR
                r = RDR.post(rota, dados, SAIDAS)
                if r: return self._json(*r)
            return self._json({"erro": "rota desconhecida"}, 404)
        except Exception as ex:
            traceback.print_exc()
            return self._json({"erro": str(ex)}, 500)

    def rascunho(self, d):
        """(13/11, Douglas) Imagem importada e ainda NÃO analisada: já vira um trabalho (pasta + imagem + lista vazia),
        para a pessoa marcar à mão antes do Analisar. Depois o Analisar usa a MESMA pasta e só completa (não muda as marcações)."""
        m = re.match(r"data:image/[\w.+-]+;base64,(.*)", d.get("imagem", ""), re.S)
        if not m:
            raise ValueError("Envie uma imagem (PNG, JPG ou WEBP).")
        bruto = base64.b64decode(m.group(1))
        img = A.ler_imagem(dados=bruto)
        idt = slug(d.get("nome"))
        pasta = os.path.join(SAIDAS, idt)
        os.makedirs(pasta, exist_ok=True)
        ext = ".png" if bruto[:4] == b"\x89PNG" else ".jpg"
        with open(os.path.join(pasta, "entrada" + ext), "wb") as fh:
            fh.write(bruto)
        an = dict(elementos=[], contagem={}, tamanho=[int(img.shape[1]), int(img.shape[0])], rascunho=True)
        with open(os.path.join(pasta, "analise.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(analise=an, opcoes={}), fh, ensure_ascii=False)
        with open(os.path.join(pasta, "rascunho.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(nome=d.get("nome") or "", criado=time.strftime("%Y-%m-%d %H:%M:%S")), fh)
        return dict(id=idt, pasta=pasta, analise=an, url="about:blank", rascunho=True)

    def analisar(self, d):
        m = re.match(r"data:image/[\w.+-]+;base64,(.*)", d.get("imagem", ""), re.S)
        if not m:
            raise ValueError("Envie uma imagem (PNG, JPG ou WEBP).")
        bruto = base64.b64decode(m.group(1))
        img = A.ler_imagem(dados=bruto)
        idt = slug(d.get("nome"))
        if d.get("id"):
            # (12/11) analisar de novo a MESMA página: usa a mesma pasta (lá estão o original e o que você apagou)
            # (13/11) ou a página ainda em rascunho (imagem importada e marcada à mão antes do Analisar)
            p_ = caminho_seguro(SAIDAS, str(d["id"]))
            if p_ and ((isinstance(d.get("preservar"), list) and os.path.isfile(os.path.join(p_, "analise_original.json"))) or os.path.isfile(os.path.join(p_, "rascunho.json"))):
                idt = str(d["id"])
        pasta = os.path.join(SAIDAS, idt)
        os.makedirs(pasta, exist_ok=True)
        ext = ".png" if bruto[:4] == b"\x89PNG" else ".jpg"
        with open(os.path.join(pasta, "entrada" + ext), "wb") as fh:
            fh.write(bruto)
        op = dict(d.get("opcoes") or {})
        op.setdefault("titulo", os.path.splitext(d.get("nome") or "Site gerado")[0])
        if d.get("pagina_em_branco") is True:
            # Página em branco é criação, não reconhecimento: não inventar componentes.
            op.update(scanner=False, catalogo=False, sugerir_estrelas=False,
                      sugerir_vento=False, nuvens_auto=False, pagina_em_branco=True)
            an = dict(elementos=[], contagem={}, tamanho=[int(img.shape[1]), int(img.shape[0])],
                      fundo_escuro=float(img.mean()) < 128, pagina_em_branco=True)
            with TRAVA:
                ger = G.gerar_site(img, an, pasta, op)
            return dict(id=idt, url="/saidas/%s/index.html" % idt, pasta=pasta,
                        analise=an, geracao=ger, segundos=0, aprendizado=AP.total())
        with TRAVA:
            t0 = time.time()
            an = A.analisar(img, usar_visao=bool(op.get("usar_visao")), modelo_visao=op.get("modelo_visao") or "qwen2.5vl:7b")
            # manual de direções desta imagem (o que o usuário já marcou antes volta sozinho)
            try:
                an["direcoes_aplicadas"] = DIR.aplicar(img, an["elementos"]) if op.get("usar_manual", True) else 0
            except Exception:
                traceback.print_exc()
            if an.get("visao", {}).get("titulo"):
                op["titulo"] = an["visao"]["titulo"]
            mescla = None
            if isinstance(d.get("preservar"), list):
                # (12/11, Douglas) a imagem já tem as suas marcações: a análise nova NÃO apaga nada seu.
                # Fica tudo o que você tem; da análise nova só entra o que é novo (o que você apagou não volta).
                try:
                    f_ = min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
                    img_a = A.cv2.resize(img, None, fx=f_, fy=f_, interpolation=A.cv2.INTER_AREA) if f_ < 1 else img
                    orig_p = os.path.join(pasta, "analise_original.json")
                    if os.path.isfile(orig_p):
                        orig_ = json.load(open(orig_p, encoding="utf-8")).get("elementos") or []
                        PRES.anotar_apagados(pasta, orig_, d["preservar"])
                        AP.registrar(img_a, orig_, d["preservar"], "entrada" + ext)
                        CER.aprender_edicao(img_a, orig_, d["preservar"])
                    an["elementos"], mescla = PRES.mesclar(an["elementos"], d["preservar"], pasta, img_a)
                    an["mescla"] = mescla
                except Exception:
                    traceback.print_exc()
            # (12/11, Douglas) botão/lista/cartão com efeito que o CIS não sabe desenhar: fica marcado (efeito_desconhecido)
            try:
                import texto_api as TXA
                f_ = min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
                TXA.marcar_desconhecidos(A.cv2.resize(img, None, fx=f_, fy=f_, interpolation=A.cv2.INTER_AREA) if f_ < 1 else img,
                                         [e for e in an["elementos"] if not e.get("efeito_medido")])
            except Exception:
                traceback.print_exc()
            with open(os.path.join(pasta, "analise_original.json"), "w", encoding="utf-8") as fh:
                json.dump(an, fh, ensure_ascii=False)
            ger = G.gerar_site(img, an, pasta, op)
        DA.registrar("analise", dict(trabalho=idt, estilo=DA.estilo_da_imagem(img), contagem=an.get("contagem"), segundos=round(time.time() - t0, 1),
                                     opcoes={k: op.get(k) for k in ("tela", "anim", "modo", "cel", "fundo")}))
        # (17/11, doug) reverificação em cadeia: o CIS olha o próprio site, compara com a imagem e tira o que ele
        # inventou onde ficou diferente (esfera gigante, raio, vento...). Só fica se a diferença cair.
        if op.get("reverificar", True) and not op.get("fixar_opcoes"):
            try:
                import reverificar as RVF

                def _regerar():
                    with TRAVA:
                        ger.update(G.gerar_site(img, an, pasta, op))
                ger["reverificacao"] = RVF.reverificar(pasta, "http://127.0.0.1:%d" % self.server.server_address[1], an, _regerar)
            except Exception:
                traceback.print_exc()
        ger["calibracao"] = self.calibrar(pasta, op)
        ger["rebarba"] = self.rebarba(pasta, op)
        ger["avaliacao"] = self.avaliar(pasta, op)
        ger["variantes"] = self.variantes(pasta, img, an, op, ger)
        return dict(id=idt, url="/saidas/%s/index.html" % idt, pasta=pasta, analise=an, geracao=ger,
                    segundos=round(time.time() - t0, 1), aprendizado=AP.total())

    def importar_site(self, d):
        """(12/11) pasta de site → foto da página inteira + itens medidos (botões com link, campos, títulos) → editor."""
        import importar_site as IS
        link = None
        if d.get("url") and not d.get("arquivos"):
            # (15/11, doug) site pelo LINK: o CIS abre o endereço, copia a página montada com os recursos e segue igual
            import baixar_site as BS
            r_ = BS.arquivos_do_link(str(d["url"]))
            d = dict(d, nome=d.get("nome") or r_["nome"], arquivos=r_["arquivos"])
            link = r_["link"]
        arqs = d.get("arquivos") or []
        if not arqs:
            raise ValueError("Escolha a pasta do site (com o index.html) ou cole o link do site.")
        idt = slug("site_" + str(d.get("nome") or "importado"))
        pasta = os.path.join(SAIDAS, idt)
        orig = os.path.join(pasta, "site_original")
        n = IS.salvar_arquivos(arqs, orig)
        entrada = IS.achar_entrada(orig)
        if not entrada:
            raise ValueError("Não achei nenhum .html na pasta (%d arquivos)." % n)
        med, foto = IS.medir_e_fotografar(entrada, os.path.join(pasta, "entrada.png"))
        if not foto:
            raise ValueError("Não consegui abrir o site no navegador para tirar a foto (precisa do Microsoft Edge).")
        img = A.ler_imagem(caminho=foto)
        if img.ndim == 3 and img.shape[2] == 4:
            img = img[:, :, :3]
        op = dict(d.get("opcoes") or {})
        op.setdefault("titulo", med.get("titulo") or str(d.get("nome") or "Site importado"))
        with TRAVA:
            t0 = time.time()
            an = A.analisar(img, usar_visao=False)
            medidos = IS.elementos_medidos(med)
            an = IS.juntar(an, medidos)
            an.setdefault("avisos", []).append("Site importado: %d itens medidos de verdade (botões com link, campos, títulos, imagens) a partir de %s." % (len(medidos), os.path.relpath(entrada, orig)))
            dz = IS.dinamico(orig)          # (12/11) partes dinâmicas do site original: precisam de servidor/internet
            an["site_dinamico"] = dz
            if dz.get("dinamico"):
                an["avisos"].append("O site original tem partes dinâmicas: %s. No CIS elas viram a foto/visual; para funcionar de verdade precisam do servidor delas (veja COMPATIBILIDADE.md)." %
                                    "; ".join(x["nome"].split(" —")[0] for x in dz["dinamico"][:6]))
            with open(os.path.join(pasta, "analise_original.json"), "w", encoding="utf-8") as fh:
                json.dump(an, fh, ensure_ascii=False)
            ger = G.gerar_site(img, an, pasta, op)
        DA.registrar("importar_site", dict(trabalho=idt, estilo=DA.estilo_da_imagem(img), itens=len(medidos), elementos=DA.enxuto(medidos)))
        return dict(id=idt, url="/saidas/%s/index.html" % idt, pasta=pasta, analise=an, geracao=ger, segundos=round(time.time() - t0, 1), aprendizado=AP.total(),
                    importado=dict(arquivos=n, entrada=os.path.relpath(entrada, orig), itens=len(medidos), link=link))

    def apontar(self, d):
        """Marcações de erro feitas pelo usuário no site gerado: viram exemplos e o modelo de erros é retreinado na hora."""
        idt = d.get("id", "")
        pasta = caminho_seguro(SAIDAS, idt)
        if not pasta or not os.path.isdir(pasta):
            raise ValueError("Site não encontrado.")
        marcas = [dict(caixa=[float(v) for v in m["caixa"]][:4], nota=str(m.get("nota") or "")[:300]) for m in d.get("marcas") or [] if m.get("caixa")]
        if not marcas:
            raise ValueError("Nenhuma marcação.")
        an, orig, site = AV.fotografar_pasta(pasta, "http://127.0.0.1:%d" % self.server.server_address[1])
        if site is None:
            raise ValueError("Não consegui fotografar o site para aprender.")
        X = AE.caracteristicas(orig, site, an)
        AE.guardar(idt, AE.hash_imagem(orig), marcas, X)
        modelo = AE.treinar()
        with open(os.path.join(pasta, "apontamentos.json"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), marcas=marcas), ensure_ascii=False) + "\n")
        return dict(ok=True, marcas=len(marcas), exemplos=(modelo or {}).get("exemplos"), auc=(modelo or {}).get("auc"),
                    pedacos=(modelo or {}).get("pedacos_marcados"))

    def variantes(self, pasta, img, an, op, ger):
        """Técnica do screenshot-to-code (várias versões para comparar), melhorada: as outras versões são geradas,
        calibradas e AVALIADAS com a mesma régua, e o programa já diz qual ficou mais parecida (o usuário só escolhe se quiser).
        Cada variante fica numa pasta irmã: <pasta>__<modo>."""
        if not op.get("variantes"):
            return []
        import copy, shutil
        lista = [dict(modo=op.get("modo") or "misto", nota=(ger.get("avaliacao") or {}).get("nota"),
                      url="/saidas/%s/index.html" % os.path.basename(pasta), atual=True)]
        for modo in [m for m in ("misto", "recriado") if m != (op.get("modo") or "misto")]:
            alt = pasta + "__" + modo
            try:
                os.makedirs(alt, exist_ok=True)
                for f in glob.glob(os.path.join(pasta, "entrada.*")):
                    shutil.copy2(f, alt)
                with TRAVA:
                    G.gerar_site(img, copy.deepcopy(an), alt, dict(op, modo=modo))
                o2 = dict(op, modo=modo)
                self.calibrar(alt, o2)
                av = self.avaliar(alt, o2) or {}
                lista.append(dict(modo=modo, nota=av.get("nota"), url="/saidas/%s/index.html" % os.path.basename(alt), atual=False))
            except Exception:
                traceback.print_exc()
        melhor = max([v for v in lista if v.get("nota") is not None] or lista, key=lambda v: v.get("nota") or 0)
        for v in lista:
            v["melhor"] = v is melhor
        return lista

    def avaliar(self, pasta, op):
        """Nota de semelhança (régua tipo Design2Code: visual, cor, texto, blocos, posição) + mapa de calor do erro."""
        if op.get("avaliar") is False:
            return None
        try:
            return AV.avaliar_pasta(pasta, "http://127.0.0.1:%d" % self.server.server_address[1])
        except Exception:
            traceback.print_exc()
            return None

    def rebarba(self, pasta, op, so=None):
        """(11/11) motor anti-rebarba: fotografa o site, confere a borda de cada esfera parada contra a original e
        costura os pedaços ruins (anel escuro, linha cortada, halo duplicado). Repete até 3 voltas."""
        if op.get("rebarba") is False or op.get("modo") == "fiel":
            return []
        try:
            import rebarba as RB
            h = RB.verificar_e_corrigir(pasta, "http://127.0.0.1:%d" % self.server.server_address[1], voltas=3, so=so)
            return [dict(esfera=x["esfera"], volta=x["volta"], nota=x["nota"]) for x in h]
        except Exception:
            traceback.print_exc()
            return []

    def calibrar(self, pasta, op, so=None):
        """Mimetismo em laço fechado: fotografa o site, compara região por região com a original e corrige
        tom, saturação e força do neon das esferas (fora da trava: o servidor precisa responder às fotos)."""
        if op.get("calibrar") is False or op.get("modo") == "fiel" or op.get("fixar_opcoes"):
            return []
        try:
            return CAL.calibrar(pasta, "http://127.0.0.1:%d" % self.server.server_address[1], voltas=int(op.get("voltas_calibracao") or 5), so=so)
        except Exception:
            traceback.print_exc()
            return []

    def versao_paleta(self, d):
        """(17/11, doug) versão da MESMA página em outra paleta (modo claro / cores de uma imagem): mesmos itens e efeitos,
        imagem recolorida na resolução da original; vira uma página nova ao lado."""
        import cv2
        import paleta_versao as PV
        idt = str(d.get("id") or "")
        pasta = caminho_seguro(SAIDAS, idt)
        if not pasta or not os.path.isdir(pasta):
            raise ValueError("Página não encontrada.")
        entrada = (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
        img = A.ler_imagem(caminho=entrada)
        salvo = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))
        an = salvo["analise"]
        ref = None
        m = re.match(r"data:image/[\w.+-]+;base64,(.*)", str(d.get("ref") or ""), re.S)
        if m:
            ref = A.ler_imagem(dados=base64.b64decode(m.group(1)))
        caixas = [e["caixa"] for e in an.get("elementos") or [] if e.get("caixa") and not e.get("ignorar")
                  and (e.get("tipo") in ("texto", "info", "barra_jogo") or (e.get("tipo") == "botao" and e.get("texto")))]
        modo = str(d.get("modo") or "claro")
        if modo == "paleta" and ref is not None:
            nova = PV.recolorir(img, ref)
        else:
            botoes = [tuple(e["caixa"]) for e in an.get("elementos") or [] if e.get("caixa") and not e.get("ignorar") and e.get("tipo") in ("botao", "botao_icone")]
            nova = PV.modo_claro(img, ref, caixas_texto=[tuple(c) for c in caixas], caixas_botao=botoes)
        novo = slug(idt[16:] + "_" + ("claro" if modo != "paleta" else "paleta"))
        dst = os.path.join(SAIDAS, novo)
        os.makedirs(dst, exist_ok=True)
        cv2.imwrite(os.path.join(dst, "entrada.png"), nova)
        an2 = json.loads(json.dumps(an))
        an2["versao_de"] = dict(pagina=idt, modo=modo)
        op = dict(salvo.get("opcoes") or {})
        json.dump(dict(analise=an2, opcoes=op), open(os.path.join(dst, "analise.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(dict(analise=an2, opcoes=op), open(os.path.join(dst, "analise_original.json"), "w", encoding="utf-8"), ensure_ascii=False)
        r = self.gerar(dict(id=novo, opcoes=dict(op, calibrar=False, reverificar=False)))
        r["id"] = novo
        return r

    def gerar(self, d):
        idt = d.get("id", "")
        pasta = caminho_seguro(SAIDAS, idt)
        if not pasta or not os.path.isdir(pasta):
            raise ValueError("Análise não encontrada; analise a imagem de novo.")
        entrada = (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
        with open(os.path.join(pasta, "analise.json"), encoding="utf-8") as fh:
            salvo = json.load(fh)
        an = salvo["analise"]
        antes = list(an.get("elementos") or [])
        if "elementos" in d:
            if not isinstance(d["elementos"], list):
                raise ValueError("elementos deve ser uma lista")
            an["elementos"] = d["elementos"]
        op = dict(salvo.get("opcoes") or {})
        op.update(d.get("opcoes") or {})
        if an.get("pagina_em_branco"):
            op.update(scanner=False, catalogo=False, sugerir_estrelas=False, sugerir_vento=False, nuvens_auto=False)
        # (12/11, Douglas) "Atualizar": só refaz o que mudou (+ efeito dominó). Nada mudou = resposta na hora.
        mud, ating, guardado = None, None, {}
        env_p = os.path.join(pasta, "ultimo_envio.json")
        if d.get("incremental"):
            # compara com o que VOCÊ mandou da última vez (a geração acrescenta campos próprios aos elementos)
            try:
                antes = json.load(open(env_p, encoding="utf-8"))
            except Exception:
                pass  # mantém a análise salva como base se ainda não houver último envio
            mud, ating = PRES.mudancas(antes, an["elementos"])
            mesmas_opcoes = json.dumps(salvo.get("opcoes") or {}, sort_keys=True) == json.dumps(op, sort_keys=True)
            if os.path.isfile(env_p) and not mud and mesmas_opcoes and os.path.isfile(os.path.join(pasta, "index.html")):
                return dict(id=idt, url="/saidas/%s/index.html?v=%d" % (idt, int(time.time())), pasta=pasta, analise=an,
                            geracao=dict(nada_mudou=True, segundos=0), aprendidos=0, aprendizado=AP.total(), mudou=[], atingidos=[])
            if mesmas_opcoes:
                guardado = PRES.guardar_esferas(pasta, antes, {e.get("id") for e in an["elementos"]} - ating)
        img = A.ler_imagem(entrada)
        aprendidos = 0
        if d.get("elementos"):
            try:
                an["direcoes_gravadas"] = DIR.gravar(img, d["elementos"])
            except Exception:
                traceback.print_exc()
        orig_p = os.path.join(pasta, "analise_original.json")
        if d.get("elementos") and os.path.isfile(orig_p):
            try:
                with open(orig_p, encoding="utf-8") as fh:
                    orig = json.load(fh)
                f = min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
                img_a = A.cv2.resize(img, None, fx=f, fy=f, interpolation=A.cv2.INTER_AREA) if f < 1 else img
                aprendidos = AP.registrar(img_a, orig["elementos"], d["elementos"], os.path.basename(entrada or ""))
                try:
                    PRES.anotar_apagados(pasta, orig["elementos"], d["elementos"])
                    CER.aprender_edicao(img_a, orig["elementos"], d["elementos"])
                except Exception:
                    traceback.print_exc()
                # o que já foi aprendido desta imagem vira a nova base (não conta duas vezes)
                with open(orig_p, "w", encoding="utf-8") as fh:
                    json.dump(dict(orig, elementos=d["elementos"]), fh, ensure_ascii=False)
            except Exception:
                traceback.print_exc()
        try:
            an["elementos"] = COMP.aplicar_globais(SAIDAS, pasta, an["elementos"], PRES.ler_json(env_p, []))
        except Exception:
            traceback.print_exc()
        avisos_marcas = []
        try:
            avisos_marcas = conferir_marcas(img, an["elementos"])
        except Exception:
            traceback.print_exc()
        with TRAVA:
            ger = G.gerar_site(img, an, pasta, op)
        if guardado:
            try:
                ger["esferas_mantidas"] = PRES.repor_esferas(pasta, guardado)
            except Exception:
                traceback.print_exc()
        ger["avisos_marcas"] = avisos_marcas
        DA.registrar("geracao", dict(trabalho=idt, estilo=DA.estilo_da_imagem(img), elementos=DA.enxuto(d.get("elementos")), aprendidos=aprendidos,
                                     opcoes={k: op.get(k) for k in ("tela", "anim", "modo", "cel", "fundo")}))
        try:
            with open(env_p, "w", encoding="utf-8") as fh:
                json.dump(d.get("elementos", an["elementos"]), fh, ensure_ascii=False)
        except OSError:
            pass
        so = (ating if guardado else None) if mud is not None else None
        ger["calibracao"] = self.calibrar(pasta, op, so)
        ger["rebarba"] = self.rebarba(pasta, op, so)
        ger["avaliacao"] = self.avaliar(pasta, op)
        ger["variantes"] = self.variantes(pasta, img, an, op, ger) if mud is None else []
        try:                                   # (18/11, doug) regras, fórmulas e receitas desta geração → grafo do CIS
            import minerar_cis as _MIN
            _MIN.em_fundo(pasta)
        except Exception as ex_m:
            print("minerar_cis:", ex_m)
        return dict(id=idt, url="/saidas/%s/index.html?v=%d" % (idt, int(time.time())), pasta=pasta, analise=an, geracao=ger,
                    aprendidos=aprendidos, aprendizado=AP.total(), mudou=sorted(mud or []), atingidos=sorted(ating or []))


def conferir_marcas(img, els):
    """(10/11, Douglas) Esfera marcada = "aqui DENTRO tem uma esfera, ache-a". Procura a esfera de verdade na área
    (mesmo que a marcação pegue só metade dela, esteja torta ou maior) e encaixa o círculo na esfera inteira.
    Não achou: só cria se a marcação tiver "se não achar, crie" (criar_se_nao_achar); senão ela fica marcada como
    "não achada" (aparece em vermelho no editor) e nada é criado no site."""
    f = min(1.0, A.MAX_ANALISE / max(img.shape[:2]))
    img_a = A.cv2.resize(img, None, fx=f, fy=f, interpolation=A.cv2.INTER_AREA) if f < 1 else img
    H, W = img_a.shape[:2]
    conhecidas = [(e["cx"], e["cy"], e["r"]) for e in els if e.get("tipo") == "esfera" and not e.get("manual") and "cx" in e]
    textos = [list(e["caixa"]) + [len(e.get("texto") or "")] for e in els if e.get("tipo") == "texto" and e.get("caixa")]
    avisos = []
    for e in els:
        if e.get("tipo") != "esfera" or not e.get("manual") or e.get("ignorar") or "cx" not in e:
            continue
        if e.get("travado") or e.get("fixado"):          # (17/11) fixada: fica exatamente onde você deixou
            continue
        geo = [round(float(e["cx"]), 4), round(float(e["cy"]), 4), round(float(e["r"]), 4)]
        d = e.get("deteccao") or {}
        _pl = e.get("planeta") or "planeta" in (e.get("texto") or "").lower()
        # (17/11, doug: "passei o pincel, a esfera sumiu; tirei o pincel e ela continua desaparecida, não volta a caminhar")
        # esfera que VOCÊ marcou e ligou a um percurso/órbita: a intenção é ela andar. Se o detector não acha um disco
        # (esfera pequena/apagada, ou o pincel mágico passou por cima), vale a sua marcação: ela é recortada dali e anda.
        _anda = bool(e.get("percurso_id") or e.get("movimento") in ("percurso", "orbita", "orbitar"))
        if (d.get("sig") != geo or ((_pl or _anda) and not d.get("achou"))) and not e.get("sem_conferir"):
            res = A.conferir_esfera_marcada(img_a, float(e["cx"]), float(e["cy"]), float(e["r"]), conhecidas, textos)
            d = dict(res, marcado=geo)
            # (10/11 21:25, Douglas: "marquei 4 planetas e ele não identificou; não é uma simples esfera, é um planeta,
            # tem textura") planeta = textura e luz de lado: o teste de "esfera lisa" não vale. Fica a marcação
            # (ou o círculo achado, se ele bate com ela) e o planeta é a imagem real dele.
            if not res.get("achou") and (e.get("planeta") or "planeta" in (e.get("texto") or "").lower()):
                d["achou"] = True; d["planeta"] = True
                if res.get("cx") is not None and float(res.get("sobreposicao") or 0) >= 0.9:
                    res = dict(res, achou=True)
                else:
                    res = dict(res, achou=True, cx=e["cx"], cy=e["cy"], r=e["r"])
                d["motivo"] = "planeta (textura): usei a marcação"
                e["planeta"] = True
            elif not res.get("achou") and _anda:
                d["achou"] = True; d["pela_marcacao"] = True
                res = dict(res, achou=True, cx=e["cx"], cy=e["cy"], r=e["r"])
                d["motivo"] = "esfera ligada a um percurso: usei a sua marcação (o detector não achou o disco)"
            if res.get("achou"):
                e["cx"], e["cy"], e["r"] = float(res["cx"]), float(res["cy"]), float(res["r"])
                e["caixa"] = [e["cx"] - e["r"], e["cy"] - e["r"] * W / H, 2 * e["r"], 2 * e["r"] * W / H]
                d["sig"] = [round(e["cx"], 4), round(e["cy"], 4), round(e["r"], 4)]
                avisos.append("%s: achei a esfera e encaixei a marcação nela inteira (borda %d%%)." % (e["id"], round(res.get("acerto", 0) * 100)))
            else:
                d["sig"] = geo
                avisos.append("%s: não achei esfera nessa área (%s). %s" % (e["id"], res.get("motivo", ""),
                              "Criei uma porque está marcado \"se não achar, crie\"." if e.get("criar_se_nao_achar") else
                              "Nada foi criado; marque \"se não achar, crie\" se quer uma esfera aí."))
            e["deteccao"] = d
        e["nao_achada"] = bool(e.get("deteccao") and not e["deteccao"].get("achou") and not e.get("sem_conferir"))
    return avisos


_VIVO_TRAVA = threading.Lock()
_EM_USO = 0
_ULTIMO_PING = None
_SAINDO = False


def _vigia_janela():
    """(12/11, Douglas) Só quando aberto pelo cis.py (CIS_AUTO_FECHAR=1): se nenhuma janela do CIS deu sinal de vida
    (fechou) e nada está sendo processado, o servidor sai — e com ele a janela preta. Recarregar a página não fecha
    (tem alguns segundos de folga); janela minimizada continua avisando (o navegador só deixa mais lento, por isso 120 s)."""
    while True:
        time.sleep(3)
        if _ULTIMO_PING is None:
            continue
        espera = 12 if _SAINDO else 120
        # The new site-study task is asynchronous; closing its window must not kill its work.
        try:
            import site_study as SS
            if SS.ACTIVE is not None:continue
        except ImportError:pass
        if time.time() - _ULTIMO_PING > espera and _EM_USO == 0:
            print("Janela do CIS fechada: encerrando.")
            os._exit(0)


def main():
    os.makedirs(SAIDAS, exist_ok=True)
    # (15/11) fila de conexões maior: com o CIS ocupado (análise, oficina), a página do site pede dezenas de imagens ao
    # mesmo tempo e a fila padrão (5) recusava várias: imagens quebradas e fundo faltando no site gerado
    ThreadingHTTPServer.request_queue_size = 128
    if os.environ.get("CIS_AUTO_FECHAR") == "1":
        threading.Thread(target=_vigia_janela, daemon=True).start()
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORTA), Tratador)
    except OSError:
        print("O programa já está rodando em http://127.0.0.1:%d (abra no navegador)." % PORTA)
        return
    print("CIS - Clone Imagem Site rodando em http://127.0.0.1:%d  (Ctrl+C para parar)" % PORTA)
    print("Sites gerados ficam em:", SAIDAS)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
