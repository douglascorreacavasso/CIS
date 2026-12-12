# -*- coding: utf-8 -*-
"""Revisão v2: as 6 imagens escolhidas pelo Douglas (12, 14, 15, 17, 20, 23).
Para cada uma: detecções numeradas, print do site em cada modo, lado a lado e nota de semelhança
(geral e por esfera/botão), medida comparando o print com a original."""
import os, sys, json, base64, subprocess, urllib.request, time
import numpy as np, cv2
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import analisador as A
from servidor import exemplos

SAIDA = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\09NOV_imagem_para_site\revisao_v2"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PERFIL = os.path.join(os.environ["TEMP"], "edge_perfil_revisao_imagem_site")
os.makedirs(SAIDA, exist_ok=True)
FONTE = cv2.FONT_HERSHEY_SIMPLEX
ESCOLHIDAS = [12, 14, 15, 17, 20, 23]
MODOS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["fiel", "misto", "recriado"]
SO = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else ESCOLHIDAS
COR = dict(botao=(0, 255, 0), esfera=(0, 0, 255), info=(255, 120, 180), particula=(150, 150, 150), campo=(255, 255, 0),
           botao_icone=(0, 200, 120), cartao=(0, 160, 255), seta=(255, 255, 255))


def rotulo(img, txt, x, y, esc=0.6, cor=(255, 255, 255), fundo=(0, 0, 0)):
    (w, h), b = cv2.getTextSize(txt, FONTE, esc, 2)
    x = int(max(0, min(img.shape[1] - w - 4, x))); y = int(max(h + 4, min(img.shape[0] - 2, y)))
    cv2.rectangle(img, (x - 2, y - h - 4), (x + w + 2, y + b), fundo, -1)
    cv2.putText(img, txt, (x, y - 2), FONTE, esc, cor, 2, cv2.LINE_AA)


def analisar(f, nome, modo):
    d = "data:image/png;base64," + base64.b64encode(open(f, "rb").read()).decode()
    corpo = json.dumps(dict(nome=nome + ".png", imagem=d, opcoes=dict(modo=modo, animacao="css", entrada3d=True))).encode()
    r = json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8765/api/analisar", data=corpo,
                                                                 headers={"Content-Type": "application/json"}), timeout=600).read())
    if r.get("erro"):
        raise RuntimeError(r["erro"])
    return r


def print_site(url, W, H, destino):
    w = W; h = H
    if os.path.exists(destino):
        os.remove(destino)
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + PERFIL,
                    "--window-size=%d,%d" % (w, h), "--virtual-time-budget=10000", "--screenshot=" + destino,
                    "http://127.0.0.1:8765" + url + "?parado=1"], capture_output=True, timeout=180)
    return os.path.isfile(destino)


def nota(a, b):
    """0-100: 50% cor (diferença média) + 50% estrutura (correlação dos detalhes)."""
    a = cv2.resize(a, (256, int(256 * a.shape[0] / a.shape[1])), interpolation=cv2.INTER_AREA).astype(np.float32)
    b = cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32)
    cor = 100 - np.abs(a - b).mean() / 2.55
    ga = cv2.GaussianBlur(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2)
    gb = cv2.GaussianBlur(cv2.cvtColor(b.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2)
    est = max(0.0, float(np.corrcoef(ga.ravel(), gb.ravel())[0, 1])) * 100
    return round(float(0.5 * cor + 0.5 * est), 1)


def numeradas(img, an, destino):
    o = img.copy()
    H, W = o.shape[:2]
    esp = max(2, int(W / 700))
    n = 0
    itens = []
    for el in an["elementos"]:
        if el["tipo"] not in COR:
            continue
        n += 1
        el["_num"] = n
        c = COR[el["tipo"]]
        x, y, w, h = el["caixa"]
        if el["tipo"] in ("esfera", "particula"):
            cv2.circle(o, (int(el["cx"] * W), int(el["cy"] * H)), int(el["r"] * W), c, esp)
        else:
            cv2.rectangle(o, (int(x * W), int(y * H)), (int((x + w) * W), int((y + h) * H)), c, esp)
        rotulo(o, str(n), (x + w) * W - 10, y * H + 4, 0.5 * W / 1000 + 0.25, (255, 255, 0))
        itens.append(dict(n=n, tipo=el["tipo"], texto=el.get("texto") or "", caixa=el["caixa"]))
    A.escrever_imagem(destino, o, 88)
    return itens


def lado_a_lado(img, site, destino, titulo):
    h = 820
    a = cv2.resize(img, (int(img.shape[1] * h / img.shape[0]), h), interpolation=cv2.INTER_AREA)
    b = cv2.resize(site, (a.shape[1], h), interpolation=cv2.INTER_AREA)
    t = np.hstack([a, np.full((h, 14, 3), 60, np.uint8), b])
    topo = np.full((44, t.shape[1], 3), 20, np.uint8)
    rotulo(topo, "ORIGINAL (referencia)", 10, 34, 0.9, (255, 255, 255), (20, 20, 20))
    rotulo(topo, titulo, a.shape[1] + 24, 34, 0.9, (120, 255, 160), (20, 20, 20))
    A.escrever_imagem(destino, np.vstack([topo, t]), 88)


if __name__ == "__main__":
    lst = exemplos()
    dados = []
    for num in SO:
        f = lst[num - 1]
        img = A.ler_imagem(f)
        H, W = img.shape[:2]
        bloco = dict(numero=num, arquivo=f, modos=[])
        for modo in MODOS:
            r = analisar(f, "rev2_%02d_%s" % (num, modo), modo)
            png = os.path.join(SAIDA, "site_%02d_%s.png" % (num, modo))
            ok = print_site(r["url"], W, H, png)
            reg = dict(modo=modo, pasta=r["pasta"], ok=ok)
            if ok:
                site = A.ler_imagem(png)
                site = cv2.resize(site, (W, H), interpolation=cv2.INTER_AREA)
                reg["nota_geral"] = nota(img, site)
                notas = []
                for el in r["analise"]["elementos"]:
                    if el["tipo"] in ("esfera", "botao"):
                        x, y, w, h = el["caixa"]
                        x0, y0, x1, y1 = int(x * W), int(y * H), int((x + w) * W), int((y + h) * H)
                        if x1 - x0 > 8 and y1 - y0 > 8:
                            notas.append(dict(tipo=el["tipo"], texto=el.get("texto") or "", nota=nota(img[y0:y1, x0:x1], site[y0:y1, x0:x1])))
                reg["notas"] = notas
                lado_a_lado(img, site, os.path.join(SAIDA, "comparacao_%02d_%s.jpg" % (num, modo)), "SITE GERADO - modo %s - nota %.0f" % (modo, reg["nota_geral"]))
            if modo == MODOS[0]:
                bloco["itens"] = numeradas(img, r["analise"], os.path.join(SAIDA, "deteccoes_%02d.jpg" % num))
                bloco["contagem"] = r["analise"]["contagem"]
            bloco["modos"].append(reg)
            print(num, modo, reg.get("nota_geral"), [(n["tipo"][0], n["texto"][:12], n["nota"]) for n in reg.get("notas", [])])
        dados.append(bloco)
    with open(os.path.join(SAIDA, "dados_revisao_v2.json"), "w", encoding="utf-8") as fh:
        json.dump(dados, fh, ensure_ascii=False, indent=1)

