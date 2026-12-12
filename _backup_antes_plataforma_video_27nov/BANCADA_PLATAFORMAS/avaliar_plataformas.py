# -*- coding: utf-8 -*-
"""(27/11, Claude) Teste da base de plataformas nas páginas reais estudadas (paginas/NN.json + NN.jpg + NN.html.txt).
Para cada página: abriu de verdade ou foi bloqueada? o CIS reconheceu a plataforma e a página? (1) com endereço+código+
texto+cores e (2) só com o que se VÊ (texto e cores, como numa imagem); quantos clicáveis principais esperados achou."""
import glob, json, os, re, sys
from collections import Counter, defaultdict
from PIL import Image
B = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, B)
import base_plataformas as BP
LISTA = json.load(open(os.path.join(B, "paginas_teste.json"), encoding="utf-8"))


def cores(jpg):
    try:
        im = Image.open(jpg).convert("RGB")
    except Exception:
        return []
    out = []
    for caixa in ((0, 0, im.width, 110), (0, 0, im.width, im.height)):
        q = im.crop(caixa).resize((160, 60)).quantize(8)
        pal = q.getpalette()[:24]
        cont = sorted(q.getcolors(), reverse=True)
        out += [tuple(pal[3 * i:3 * i + 3]) for n, i in cont[:5] if n > 60]
    return out


def estado(r):
    h, t = (r.get("href") or "").lower(), (r.get("texto") or "").lower()
    if r.get("erro"):
        return "não abriu (%s)" % r["erro"]
    if re.search(r"/verify/|traffic/error|account-verification|captcha|challenge|/sorry/|punish", h) or \
            re.search(r"captcha|unusual traffic|tr[aá]fego incomum|n[aã]o sou um rob[oô]|i'?m not a robot|verify you are (a )?human|confirme que voc[eê] [eé] humano|"
                      r"security check|access denied|acesso negado|deslize para verificar|slide to verify", t[:3000]):
        return "bloqueada (verificação anti-robô)"
    if len(r.get("clicaveis") or []) < 4 and len(t) < 300:
        return "quase vazia (não carregou para visitante)"
    if re.search(r"/login|signin|accounts\.|/auth", h) and not re.search(r"login|accounts|signin", (r.get("url_pedida") or "").lower()):
        return "pediu login (mostrou a tela de entrar)"
    return "aberta"


linhas = []
for i, p in enumerate(LISTA):
    arq = os.path.join(B, "paginas", "%02d.json" % i)
    if not os.path.isfile(arq):
        continue
    r = json.load(open(arq, encoding="utf-8"))
    html = ""
    if os.path.isfile(os.path.join(B, "paginas", "%02d.html.txt" % i)):
        html = open(os.path.join(B, "paginas", "%02d.html.txt" % i), encoding="utf-8", errors="ignore").read()
    cs = cores(os.path.join(B, "paginas", "%02d.jpg" % i))
    est = estado(r)
    tx = (r.get("titulo") or "") + "\n" + (r.get("texto") or "")
    full = BP.reconhecer(r.get("href") or r.get("url_pedida") or "", html, tx, cs)
    vis = BP.reconhecer("", "", tx, cs, com_endereco=False, com_codigo=False)
    # a página certa só vale se a plataforma estiver certa
    pg_full = full["plataforma"] == p["plataforma"] and full["pagina"] == p["pagina"]
    cl = BP.achar_clicaveis(p["plataforma"], p["pagina"], r.get("clicaveis") or [], html)
    linhas.append(dict(i=i, plataforma=p["plataforma"], pagina=p["pagina"], url=r.get("url_pedida"), final=r.get("href"), estado=est,
                       print=r.get("print"), clicaveis_lidos=len(r.get("clicaveis") or []), icones_sem_texto=sum(1 for c in r.get("clicaveis") or [] if c.get("icone")),
                       reconheceu=full["plataforma"], pagina_reconhecida=full["pagina"], plataforma_ok=full["plataforma"] == p["plataforma"], pagina_ok=pg_full,
                       so_visual=vis["plataforma"], so_visual_ok=vis["plataforma"] == p["plataforma"],
                       so_visual_pagina_ok=vis["plataforma"] == p["plataforma"] and vis["pagina"] == p["pagina"],
                       principais=[dict(nome=n, achou=a, quantos=q, icone=ic) for n, a, q, ic in cl]))
json.dump(linhas, open(os.path.join(B, "resultado_plataformas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
por = defaultdict(lambda: Counter())
for l in linhas:
    c = por[l["plataforma"]]
    c["paginas"] += 1; c["abertas"] += int(l["estado"] == "aberta")
    c["plat_ok"] += int(l["plataforma_ok"]); c["pag_ok"] += int(l["pagina_ok"]); c["vis_ok"] += int(l["so_visual_ok"])
    c["esperados"] += len(l["principais"]); c["achados"] += sum(1 for x in l["principais"] if x["achou"])
for k, c in por.items():
    print("%-15s páginas %d (abertas %d) | plataforma %d/%d | página %d/%d | só visual %d/%d | clicáveis principais %d/%d" % (
        k, c["paginas"], c["abertas"], c["plat_ok"], c["paginas"], c["pag_ok"], c["paginas"], c["vis_ok"], c["paginas"], c["achados"], c["esperados"]))
tot = Counter()
for c in por.values():
    tot.update(c)
print("TOTAL", dict(tot))
print("estados:", Counter(l["estado"] for l in linhas).most_common())
