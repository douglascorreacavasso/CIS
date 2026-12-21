# -*- coding: utf-8 -*-
"""Teste do espelho_site.py com servidor HTTP local de verdade (sem internet). Uso: python testes/testar_espelho_site.py"""
import functools, http.server, os, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import espelho_site as E

ok = falhas = 0
def t(nome, cond):
    global ok, falhas
    if cond: ok += 1
    else: falhas += 1; print("FALHA:", nome)

# ---------------- unidades
R = E.Regras("-*.zip +*/b/*.zip -*/admin/*")
t("regra -*.zip barra zip", R.decide("http://x/a.zip") is False)
t("última regra que casa decide", R.decide("http://x/b/ok.zip") is True)
t("sem regra que case = None", R.decide("http://x/a.html") is None)
try: E.Regras("*.png"); t("regra sem sinal rejeitada", False)
except ValueError: t("regra sem sinal rejeitada", True)
t("pasta vira index.html", E.caminho_local("http://h.com/a/") == "h.com/a/index.html")
t("sem extensão e html", E.caminho_local("http://h.com/sobre", True) == "h.com/sobre.html")
t("php vira .php.html", E.caminho_local("http://h.com/p.php", True) == "h.com/p.php.html")
q1, q2 = E.caminho_local("http://h.com/l?p=1", True), E.caminho_local("http://h.com/l?p=2", True)
t("query gera nomes distintos", q1 != q2 and q1.startswith("h.com/l-"))
t("porta no nome do host", E.caminho_local("http://h.com:8080/x.css").startswith("h.com_8080/"))
t("caracteres proibidos no Windows trocados", ":" not in E.caminho_local("http://h.com/a:b.png").split("/", 1)[1])
t("../ não escapa da pasta", ".." not in E.caminho_local("http://h.com/../../etc/x.png"))
t("relativo mesma pasta", E.relativo("h/a/x.html", "h/a/y.png") == "y.png")
t("relativo subir e descer", E.relativo("h/a/b/x.html", "h/c/y.css") == "../../c/y.css")
t("escopo endereço", E.no_escopo("http://h.com/x", "http://h.com/") and not E.no_escopo("http://w.h.com/x", "http://h.com/"))
t("escopo domínio", E.no_escopo("http://w.h.com.br/x", "http://h.com.br/", "dominio"))
t("escopo abaixo", E.no_escopo("http://h.com/doc/a/b", "http://h.com/doc/i.html", "abaixo") and not E.no_escopo("http://h.com/x", "http://h.com/doc/i.html", "abaixo"))

# ---------------- site de verdade num servidor local
site = tempfile.mkdtemp(prefix="site_")
def w(rel, txt):
    p = os.path.join(site, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: f.write(txt)
w("robots.txt", "User-agent: *\nDisallow: /privado/\n")
w("index.html", '<html><head><link rel="stylesheet" href="css/estilo.css"></head><body>'
  '<a href="a.html">A</a> <a href="b/c.html#topo">C</a> <a href="privado/s.html">S</a> <a href="lista?p=2">L</a>'
  '<a href="arquivo.zip">zip</a> <a href="http://fora.invalid/x.html">fora</a>'
  '<img src="img/logo.png" srcset="img/logo.png 1x, img/logo@2x.png 2x"><p>ção</p></body></html>')
w("a.html", '<a href="/">início</a><a href="profundo.html">mais</a>')
w("profundo.html", '<a href="profundissimo.html">x</a>')
w("profundissimo.html", 'fim')
w("b/c.html", '<a id="topo"></a><img src="../img/logo.png"><a href="../a.html">A</a>')
w("css/estilo.css", '@import "base.css"; body{background:url("../img/fundo.png")} @font-face{src:url(fonte.woff2)}')
w("css/base.css", 'h1{color:red}')
w("img/logo.png", "PNG1"); w("img/logo@2x.png", "PNG2"); w("img/fundo.png", "PNG3"); w("css/fonte.woff2", "WOFF")
w("arquivo.zip", "ZIP"); w("privado/s.html", "segredo"); w("lista", "<p>lista</p>")

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def guess_type(self, path):
        return "text/html" if path.endswith("/lista") else super().guess_type(path)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=site))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]
dest = tempfile.mkdtemp(prefix="espelho_")
silencio = lambda *_: None

r1 = E.espelhar(base, dest, profundidade=2, regras="-*.zip", atraso=0, recursos_externos=False, progresso=silencio)
host = "127.0.0.1_%d" % srv.server_address[1]
def existe(rel): return os.path.exists(os.path.join(dest, host, *rel.split("/")))
def ler(rel):
    with open(os.path.join(dest, host, *rel.split("/")), "rb") as f: return f.read().decode("utf-8")
t("páginas até a profundidade 2", existe("index.html") and existe("a.html") and existe("b/c.html") and existe("profundo.html"))
t("profundidade 3 não baixada", not existe("profundissimo.html"))
t("css, @import, fonte e fundo do css", existe("css/estilo.css") and existe("css/base.css") and existe("css/fonte.woff2") and existe("img/fundo.png"))
t("imagem e srcset", existe("img/logo.png") and existe("img/logo@2x.png"))
t("regra -*.zip respeitada", not existe("arquivo.zip") and r1["fora_das_regras"] >= 1)
t("robots.txt respeitado", not existe("privado/s.html") and any("privado" in u for u in r1["bloqueados_robots"]))
t("site de fora não visitado (escopo)", not any("fora.invalid" in x for x in r1["novos"]))
t("página com query salva com nome próprio", any(n.startswith("lista-") for n in os.listdir(os.path.join(dest, host))))
idx = ler("index.html")
t("links trocados por caminhos locais", 'href="a.html"' in idx and 'href="b/c.html#topo"' in idx and 'href="css/estilo.css"' in idx)
t("srcset trocado", 'img/logo@2x.png 2x' in idx)
t("link para fora continua absoluto", 'href="http://fora.invalid/x.html"' in idx)
t("link para zip barrado vira endereço absoluto do site", ('href="%sarquivo.zip"' % base) in idx)
t("acentos preservados", "ção" in idx)
c = ler("b/c.html")
t("link de subpasta para a raiz", 'href="../a.html"' in c and 'src="../img/logo.png"' in c)
t("link para a raiz '/' vira index.html", 'href="index.html"' in ler("a.html"))
t("css reescrito", 'url("../img/fundo.png")' in ler("css/estilo.css") and '@import "base.css"' in ler("css/estilo.css"))
t("índice do espelho gerado", os.path.exists(os.path.join(dest, "INDICE_ESPELHO.html")))
t("primeira vez: os 11 arquivos alcançáveis, todos novos", len(r1["novos"]) == 11 and not r1["inalterados"] and not r1["erros"])

# segunda vez: atualização incremental (If-Modified-Since → 304)
time.sleep(1.1)
w("a.html", '<a href="/">início</a><a href="profundo.html">mais</a><p>NOVO</p>')
r2 = E.espelhar(base, dest, profundidade=2, regras="-*.zip", atraso=0, recursos_externos=False, progresso=silencio)
t("só a página alterada foi baixada de novo", [u for u in r2["atualizados"]] == [base + "a.html"])
t("os outros 10 vieram 304 (inalterados), sem erro", len(r2["inalterados"]) == 10 and not r2["novos"] and not r2["erros"])
t("página com query segue reescrita depois do 304", any(n.startswith("lista-") for n in os.listdir(os.path.join(dest, host))) and "lista-" in ler("index.html"))
t("conteúdo novo gravado e ainda reescrito", "NOVO" in ler("a.html") and 'href="index.html"' in ler("a.html"))
t("páginas 304 continuam reescritas", 'href="a.html"' in ler("index.html"))

r3 = E.espelhar(base, tempfile.mkdtemp(), profundidade=0, atraso=0, recursos_externos=False, progresso=silencio)
t("profundidade 0 = só a página e seus recursos", r3["paginas"] == 1 and r3["recursos"] >= 5)
r4 = E.espelhar(base, tempfile.mkdtemp(), profundidade=5, atraso=0, max_arquivos=3, recursos_externos=False, progresso=silencio)
t("limite de arquivos", r4["arquivos"] == 3 and r4["parou_por"] == "limite de arquivos")
dormiu = []
E.espelhar(base, tempfile.mkdtemp(), profundidade=0, atraso=0.7, recursos_externos=False, progresso=silencio, dormir=dormiu.append)
t("atraso entre pedidos aplicado", len(dormiu) >= 3 and all(0 < d <= 0.7 for d in dormiu))
# ---- rodada 2 (reverificação HTTrack × CIS pelo RIP): -i, -%q, -F, -A, -%L e registro
d5 = tempfile.mkdtemp()
r5 = E.espelhar(base, d5, profundidade=5, atraso=0, max_arquivos=3, recursos_externos=False, progresso=silencio)
t("parou no limite e guardou o estado para continuar", os.path.exists(os.path.join(d5, ".cis_espelho", "estado.json")))
r6 = E.espelhar(base, d5, profundidade=5, atraso=0, max_arquivos=50, recursos_externos=False, progresso=silencio, continuar=True)
t("continuar (-i) retoma de onde parou e termina", r6.get("retomado_de") == 3 and r6["parou_por"] is None and r6["arquivos"] > 3 and not os.path.exists(os.path.join(d5, ".cis_espelho", "estado.json")))
t("registro espelho.log escrito", "fim:" in open(os.path.join(d5, ".cis_espelho", "espelho.log"), encoding="utf-8").read())
vistos_q = []
def abrir_q(url, cab, lim):
    vistos_q.append(url); return E.abrir_http(url, cab, lim)
E.espelhar(base, tempfile.mkdtemp(), profundidade=1, atraso=0, recursos_externos=False, progresso=silencio, abrir=abrir_q, sem_query=True)
t("sem query (-%q): lista?p=2 vira lista", any(u.endswith("/lista") for u in vistos_q) and not any("?p=2" in u for u in vistos_q))
agentes = []
class HA(H):
    def do_GET(self):
        agentes.append(self.headers.get("User-Agent")); return super().do_GET()
srv2 = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(HA, directory=site))
threading.Thread(target=srv2.serve_forever, daemon=True).start()
E.espelhar("http://127.0.0.1:%d/" % srv2.server_address[1], tempfile.mkdtemp(), profundidade=0, atraso=0, recursos_externos=False, progresso=silencio, agente="MeuAgente/9")
srv2.shutdown()
t("agente (-F) enviado ao servidor", "MeuAgente/9" in agentes)
dormiu2 = []
E.espelhar(base, tempfile.mkdtemp(), profundidade=0, atraso=0, recursos_externos=False, progresso=silencio, dormir=dormiu2.append, taxa_kbs=0.001)
t("taxa máxima (-A) faz esperar conforme o tamanho", len(dormiu2) >= 3 and max(dormiu2) > 1)
r7 = E.espelhar(base + "b/c.html", tempfile.mkdtemp(), profundidade=0, atraso=0, recursos_externos=False, progresso=silencio, urls_extra=[base + "a.html"])
t("vários endereços iniciais (-%L)", r7["paginas"] == 2)
w("robots.txt", "User-agent: *\nDisallow: /\n")
try:
    E.espelhar(base, tempfile.mkdtemp(), atraso=0, progresso=silencio); t("site que proíbe robôs é recusado", False)
except ValueError:
    t("site que proíbe robôs é recusado", True)
try:
    E.espelhar("file:///c:/", tempfile.mkdtemp()); t("só http/https", False)
except ValueError:
    t("só http/https", True)
srv.shutdown()
print("%d testes aprovados, %d falhas" % (ok, falhas))
sys.exit(1 if falhas else 0)
