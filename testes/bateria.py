# -*- coding: utf-8 -*-
"""BATERIA PERMANENTE (rodar depois de QUALQUER mudança). Regra: só fica o que sobe; nada pode cair.

  1) unidades   : peças isoladas com resposta conhecida (CIEDE2000 contra os pares de Sharma, Dice, pixels iguais,
                  divisão DCGen, tokens, ícone central, escala das órbitas, exportar, modelo de erros, idempotência);
  2) sintéticas : N páginas desenhadas com GABARITO (botões, esferas, textos em fundo de galáxia/gradiente/ruído) →
                  o detector é medido por precisão e revocação por tipo (o que ele deixou passar e o que inventou);
  3) regressão  : as 6 páginas do Douglas geradas de novo (com calibração) e comparadas com a linha de base gravada.
Uso: bateria.py [unidades,sinteticas,regressao] [N_sinteticas]
Relatório: RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\\09NOV_imagem_para_site\\bateria\\bateria_<data>.json"""
import os, sys, json, time, math, glob, random, zipfile, io, tempfile, shutil
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import numpy as np, cv2
from caminhos_cis import SAIDAS
SAIDA = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\09NOV_imagem_para_site\bateria"
os.makedirs(SAIDA, exist_ok=True)
PARTES = (sys.argv[1] if len(sys.argv) > 1 else "unidades,sinteticas,regressao").split(",")
N_SINT = int(sys.argv[2]) if len(sys.argv) > 2 else 40
REL = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), unidades=[], sinteticas=None, regressao=None)


def caso(nome, ok, detalhe=""):
    REL["unidades"].append(dict(nome=nome, ok=bool(ok), detalhe=str(detalhe)[:300]))
    print(("  OK  " if ok else "  FALHOU ") + nome + ("  — " + str(detalhe) if detalhe else ""), flush=True)


# ---------------------------------------------------------------- 1) unidades
def unidades():
    import avaliar as AV, layout as L, vetorizador as VZ, exportar as EXP, aprendiz_erros as AE
    print("1) UNIDADES")
    # CIEDE2000: pares de referência de Sharma, Wu & Dalal (2005)
    pares = [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 0, 0), (50, -1, 2), 2.3669),
             ((50, 2.5, 0), (73, 25, -18), 27.1492), ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644)]
    erros = [abs(float(AV.ciede2000(np.array(a, np.float32), np.array(b, np.float32))) - ref) for a, b, ref in pares]
    caso("CIEDE2000 = pares de Sharma (erro < 0,001)", max(erros) < 1e-3, "maior erro %.5f" % max(erros))
    caso("Dice: igual=1, nada em comum=0", AV._dice("Iniciar Jornada", "iniciar jornada") == 1 and AV._dice("abc", "xyz") == 0)
    img = np.random.RandomState(1).randint(0, 255, (90, 160, 3), np.uint8)
    caso("pixels iguais: imagem com ela mesma = 100%", AV.pixels_iguais(img, img) == 1.0)
    caso("pixels iguais: imagem invertida < 10%", AV.pixels_iguais(img, 255 - img) < 0.1)
    # pareamento ótimo junta texto partido em dois
    lo = [dict(texto="Ir para a bancada", x=100, y=50, w=200, h=20)]
    ls = [dict(texto="Ir para a", x=100, y=50, w=90, h=20), dict(texto="bancada", x=200, y=50, w=100, h=20)]
    pares_, cand = AV._parear(lo, ls, 1000)
    caso("pareamento: texto partido no site ainda casa (junta vizinhos)", pares_ and cand[pares_[0][1]].get("junto"))
    # divisão DCGen sobre elementos
    caixa = lambda x, y, w, h, t="botao": dict(m=None, x=(x, x + w), y=(y, y + h), box=(x, y, w, h), tipo=t)
    itens = [caixa(0.1, 0.02, 0.8, 0.08, "texto"), caixa(0.1, 0.2, 0.35, 0.2), caixa(0.55, 0.2, 0.35, 0.2), caixa(0.2, 0.48, 0.6, 0.05)]
    reg = L.dividir(itens, 0.5625)
    caso("divisão DCGen: 3 faixas e a do meio partida em 2 colunas", len(reg) == 4, [round(r["y0"], 2) for r in reg])
    an = dict(paleta=[[10, 10, 40], [11, 10, 41]], cores_vivas=[[230, 30, 90]], elementos=[dict(tipo="botao", cor=[230, 31, 91], texto_h=0.015, raio_borda=0.02)])
    css, tok = L.tokens_de_design(an, [])
    caso("tokens: cores repetidas viram uma só (CIEDE2000 < 8)", len(tok["cores"]) == 2, [c["hex"] for c in tok["cores"]])
    # ícone central numa esfera sintética
    s = np.zeros((300, 300, 3), np.uint8)
    cv2.circle(s, (150, 150), 120, (60, 20, 120), -1)
    cv2.line(s, (110, 150), (190, 150), (255, 255, 255), 5); cv2.line(s, (150, 110), (150, 190), (255, 255, 255), 5)
    m = VZ.mascara_icone_central(s, 150, 150, 125, 0.96)
    ys, xs = np.nonzero(m)
    caso("ícone central: acha a cruz no meio da esfera", len(xs) > 100 and abs(xs.mean() - 150) < 10 and abs(ys.mean() - 150) < 10, "%d px" % len(xs))
    # satélite: corpo pela borda, não a mancha com aura e pedaço de órbita (10/11: azul da página 12 saía 1,5× maior)
    s = np.full((200, 200, 3), (40, 10, 10), np.uint8)
    cv2.circle(s, (100, 100), 30, (255, 120, 40), -1); s = cv2.GaussianBlur(s, (0, 0), 6)
    cv2.circle(s, (100, 100), 15, (240, 60, 20), -1); cv2.circle(s, (100, 100), 15, (255, 255, 255), 2)
    cv2.line(s, (100, 100), (195, 104), (255, 200, 120), 4)
    bx, by, br = VZ.refinar_bolinha(s, 108.0, 101.0, 24.0)
    caso("satélite: corpo pela borda (raio 15, centro certo) e não pela aura", abs(br - 15) < 2.5 and math.hypot(bx - 100, by - 100) < 3,
         "%.1f, %.1f, r %.1f" % (bx, by, br))
    js = open(os.path.join(RAIZ, "web", "esfera3d.js"), encoding="utf-8").read()
    e3 = open(os.path.join(RAIZ, "esfera_v3.py"), encoding="utf-8").read()
    caso("escala das órbitas = 9 raios (canvas 300% de 3 raios) no motor e no gerador", "escalaOrbita || 9" in js and "escalaOrbita=9" in e3)
    # exportar e modelo de erros sobre a última página 12 gerada
    ps = [p for p in sorted(glob.glob(os.path.join(SAIDAS, "*pagina_12"))) if "__" not in p]
    if ps:
        nome, dados = EXP.exportar(ps[-1], "site")
        z = zipfile.ZipFile(io.BytesIO(dados)); lst = z.namelist(); idx = z.read("index.html").decode("utf-8")
        caso("exportar site: tem index + LEIA-ME e nenhum arquivo de trabalho",
             "index.html" in lst and "LEIA-ME.txt" in lst and not any(f.startswith(("_", "analise", "calibracao", "avaliacao", "entrada")) for f in lst), "%d arquivos" % len(lst))
        caso("exportar: mapas de cor/névoa embutidos (funciona aberto do disco)", "_cores.png" not in idx and "_nevoa.png" not in idx)
        nome, dados = EXP.exportar(ps[-1], "arquivo")
        h = dados.decode("utf-8")
        import re as _re
        refs = _re.findall(r"""(?:src=|url\(|["'])assets/[A-Za-z0-9_.\-/]+""", h)     # referência de verdade (não texto de ajuda)
        caso("exportar arquivo único: nenhuma referência a arquivo de fora", not refs, "%d KB %s" % (len(dados) // 1024, refs[:3]))
        # régua estável: a página com ela mesma tem que casar TODO o texto (o título sumia da conta conforme a leitura global)
        import analisador as A
        orig = A.ler_imagem(glob.glob(os.path.join(ps[-1], "entrada.*"))[0])
        rr = AV.avaliar(orig, orig.copy(), None, ocr_fn=A.ocr)
        caso("régua: imagem com ela mesma = todo o texto casado e nota ≥ 99", rr.get("blocos_texto") == 1.0 and rr["nota"] >= 99,
             "blocos %s, nota %s" % (rr.get("blocos_texto"), rr["nota"]))
    # modelo de erros: aprende um padrão sintético
    rs = np.random.RandomState(3)
    X = rs.rand(400, len(AE.NOMES)).astype(np.float32); y = (X[:, 9] > 0.7).astype(np.float32)     # "erro" = em esfera
    mu, sd = X.mean(0), X.std(0) + 1e-6; Z = (X - mu) / sd; beta = np.zeros(Z.shape[1]); b0 = 0.0
    for _ in range(400):
        p = 1 / (1 + np.exp(-(Z @ beta + b0))); beta -= 0.1 * (Z.T @ (p - y) / len(y)); b0 -= 0.1 * float((p - y).mean())
    auc = float((p[y > 0][:, None] > p[y == 0][None, :]).mean())
    caso("modelo de erros (logística) aprende padrão conhecido (AUC > 0,95)", auc > 0.95, "AUC %.3f" % auc)
    mod = AE.carregar()
    caso("modelo de erros do usuário existe e separa o que ele marca (AUC treino > 0,8)", bool(mod) and (mod.get("auc") or 0) > 0.8,
         mod and "exemplos %s, AUC %s" % (mod.get("exemplos"), mod.get("auc")))
    # idempotência: gerar 2 vezes a mesma análise = mesmo index.html
    if ps:
        import gerador as G, analisador as A
        an0 = json.load(open(os.path.join(ps[-1], "analise.json"), encoding="utf-8"))
        img = A.ler_imagem(glob.glob(os.path.join(ps[-1], "entrada.*"))[0])
        tmp = tempfile.mkdtemp(prefix="idem_")
        htmls = []
        for k in range(2):
            d = os.path.join(tmp, str(k)); os.makedirs(d)
            G.gerar_site(img, json.loads(json.dumps(an0["analise"])), d, dict(an0["opcoes"]))
            htmls.append(open(os.path.join(d, "index.html"), encoding="utf-8").read())
        shutil.rmtree(tmp, ignore_errors=True)
        caso("idempotência: gerar 2 vezes dá o mesmo site", htmls[0] == htmls[1], "%d × %d bytes" % (len(htmls[0]), len(htmls[1])))


# ---------------------------------------------------------------- 2) páginas sintéticas com gabarito
TEXTOS = ["Iniciar", "Jogar agora", "Explorar Catálogo", "Configurações", "Ver mais", "Continuar", "Entrar", "Começar", "Voltar", "Salvar"]


def pagina_sintetica(seed, W=1600, H=900):
    rs = random.Random(seed); npr = np.random.RandomState(seed)
    tipo = rs.choice(["galaxia", "gradiente", "ruido"])
    if tipo == "gradiente":
        c1, c2 = npr.randint(0, 80, 3), npr.randint(20, 140, 3)
        t = np.linspace(0, 1, H)[:, None, None]
        img = (c1 * (1 - t) + c2 * t).astype(np.uint8).repeat(W, 1)
    else:
        img = (npr.rand(H, W, 3) * (18 if tipo == "galaxia" else 60)).astype(np.uint8) + np.array([30, 10, 20], np.uint8)
        img = cv2.GaussianBlur(img, (0, 0), 3 if tipo == "galaxia" else 1)
        if tipo == "galaxia":
            for _ in range(500):
                cv2.circle(img, (rs.randrange(W), rs.randrange(H)), rs.choice([1, 1, 2]), (255, 255, 255), -1)
            neb = np.zeros_like(img); cv2.circle(neb, (rs.randrange(W), rs.randrange(H)), rs.randint(150, 400), (rs.randint(80, 200), 30, rs.randint(80, 200)), -1)
            img = cv2.add(img, cv2.GaussianBlur(neb, (0, 0), 90))
    gt = []
    ocup = []
    def livre(b):
        return all(b[0] + b[2] < o[0] - 8 or o[0] + o[2] < b[0] - 8 or b[1] + b[3] < o[1] - 8 or o[1] + o[3] < b[1] - 8 for o in ocup)
    # esferas neon
    for _ in range(rs.randint(1, 3)):
        r = rs.randint(60, 130)
        for _t in range(30):
            cx, cy = rs.randint(r + 20, W - r - 20), rs.randint(r + 20, int(H * 0.6))
            b = [cx - r * 1.3, cy - r * 1.3, r * 2.6, r * 2.6]
            if livre(b):
                break
        else:
            continue
        cor = [rs.randint(40, 255), rs.randint(40, 255), rs.randint(40, 255)]
        glow = np.zeros_like(img); cv2.circle(glow, (cx, cy), int(r * 1.15), cor, -1)
        img = cv2.add(img, cv2.GaussianBlur(glow, (0, 0), r * 0.25))
        cv2.circle(img, (cx, cy), r, [int(c * 0.25) for c in cor], -1)
        cv2.circle(img, (cx, cy), r, [min(255, c + 120) for c in cor], max(2, r // 18), cv2.LINE_AA)
        ocup.append(b); gt.append(dict(tipo="esfera", caixa=[cx - r, cy - r, 2 * r, 2 * r]))
    # botões (pílulas com texto)
    nb = rs.randint(2, 4)
    y0 = rs.randint(int(H * 0.68), int(H * 0.8))
    x = rs.randint(80, 300)
    for k in range(nb):
        txt = rs.choice(TEXTOS); fs = rs.uniform(0.8, 1.1)
        (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_DUPLEX, fs, 2)
        bw, bh = tw + 80, th + 34
        b = [x, y0, bw, bh]
        if x + bw > W - 40 or not livre(b):
            break
        cor = (rs.randint(60, 255), rs.randint(30, 200), rs.randint(60, 255))
        def pilula(alvo, x_, y_, w_, h_, c_):
            r_ = h_ // 2
            cv2.rectangle(alvo, (x_ + r_, y_), (x_ + w_ - r_, y_ + h_), c_, -1)
            cv2.circle(alvo, (x_ + r_, y_ + r_), r_, c_, -1, cv2.LINE_AA)
            cv2.circle(alvo, (x_ + w_ - r_, y_ + r_), r_, c_, -1, cv2.LINE_AA)
        borda = np.zeros_like(img)
        pilula(borda, x, y0, bw, bh, cor)                                     # contorno neon = pílula cheia menos o miolo
        miolo = np.zeros(img.shape[:2], np.uint8); pilula(miolo, x + 3, y0 + 3, bw - 6, bh - 6, 255)
        borda[miolo > 0] = 0
        pilula(img, x + 3, y0 + 3, bw - 6, bh - 6, [int(c * 0.3) for c in cor])    # fundo do botão
        img = cv2.add(img, cv2.add(borda, cv2.GaussianBlur(borda, (0, 0), 6)))
        cv2.putText(img, txt, (x + 40, y0 + bh // 2 + th // 2), cv2.FONT_HERSHEY_DUPLEX, fs, (255, 255, 255), 2, cv2.LINE_AA)
        ocup.append(b); gt.append(dict(tipo="botao", caixa=b, texto=txt))
        x += bw + rs.randint(30, 70)
    # título
    tit = rs.choice(["NERAEL", "CATALOGO", "COMO JOGAR", "RESULTADO", "BEM-VINDO"])
    fs = rs.uniform(2.2, 3.2)
    (tw, th), _ = cv2.getTextSize(tit, cv2.FONT_HERSHEY_DUPLEX, fs, 4)
    tx, ty = (W - tw) // 2, rs.randint(th + 20, th + 60)
    b = [tx, ty - th, tw, th + 8]
    if livre(b):
        cv2.putText(img, tit, (tx, ty), cv2.FONT_HERSHEY_DUPLEX, fs, (255, 240, 255), 4, cv2.LINE_AA)
        gt.append(dict(tipo="texto", caixa=b, texto=tit)); ocup.append(b)
    return img, gt, tipo


def _iou(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1]); x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / max(1e-6, a[2] * a[3] + b[2] * b[3] - inter)


def sinteticas(n):
    import analisador as A
    print("2) PÁGINAS SINTÉTICAS COM GABARITO (%d)" % n)
    tot = {t: dict(gt=0, achou=0, det=0, certo=0) for t in ("esfera", "botao", "texto")}
    faltas = []
    pasta_ex = os.path.join(SAIDA, "sinteticas"); os.makedirs(pasta_ex, exist_ok=True)
    for k in range(n):
        img, gt, tipo = pagina_sintetica(1000 + k)
        H, W = img.shape[:2]
        an = A.analisar(img)
        Ha = an.get("altura_analise") or H; Wa = an.get("largura_analise") or W
        det = [dict(tipo=("botao" if e["tipo"] in ("botao", "botao_icone") else e["tipo"]), caixa=[e["caixa"][0] * W, e["caixa"][1] * H, e["caixa"][2] * W, e["caixa"][3] * H])
               for e in an["elementos"] if e["tipo"] in ("esfera", "botao", "botao_icone", "texto")]
        usados = set()
        for g in gt:
            t = g["tipo"]; tot[t]["gt"] += 1
            melhor, mj = 0, None
            for j, d in enumerate(det):
                if j in usados or d["tipo"] != t:
                    continue
                v = _iou(g["caixa"], d["caixa"])
                if v > melhor:
                    melhor, mj = v, j
            if mj is not None and melhor >= 0.4:
                usados.add(mj); tot[t]["achou"] += 1
            else:
                faltas.append(dict(pagina=k, tipo=t, fundo=tipo, texto=g.get("texto"), iou=round(melhor, 2)))
        for j, d in enumerate(det):
            if d["tipo"] in tot:
                tot[d["tipo"]]["det"] += 1
                if j in usados:
                    tot[d["tipo"]]["certo"] += 1
        if k < 6:
            vis = img.copy()
            for g in gt:
                x, y, w, h = map(int, g["caixa"]); cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 255, 0), 2)
            for d in det:
                x, y, w, h = map(int, d["caixa"]); cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 0, 255), 1)
            A.escrever_imagem(os.path.join(pasta_ex, "sintetica_%02d.jpg" % k), cv2.resize(vis, (800, 450)), 85)
        print("  página %d (%s): gabarito %d, detectados %d" % (k, tipo, len(gt), len(det)), flush=True)
    res = {}
    for t, v in tot.items():
        res[t] = dict(revocacao=round(v["achou"] / max(1, v["gt"]), 3), precisao=round(v["certo"] / max(1, v["det"]), 3), gabarito=v["gt"], detectados=v["det"])
        print("  %-7s revocação %.0f%%  precisão %.0f%%  (gabarito %d, detectados %d)" % (t, 100 * res[t]["revocacao"], 100 * res[t]["precisao"], v["gt"], v["det"]))
    REL["sinteticas"] = dict(por_tipo=res, faltas=faltas[:60], n=n)


# ---------------------------------------------------------------- 3) regressão nas 6 páginas
def regressao():
    import subprocess
    print("3) REGRESSÃO NAS 6 PÁGINAS")
    py = sys.executable
    saida = os.path.join(SAIDA, "regressao_6.jpg")
    subprocess.run([py, os.path.join(RAIZ, "testes", "avaliar_6.py"), saida], cwd=RAIZ, timeout=3600)
    tab = json.load(open(os.path.splitext(saida)[0] + ".json", encoding="utf-8"))
    base_p = os.path.join(RAIZ, "testes", "linha_base.json")
    base = json.load(open(base_p, encoding="utf-8")) if os.path.exists(base_p) else None
    linhas, caiu = [], []
    for t in tab:
        b = (base or {}).get(str(t["pagina"]))
        d = None if not b else round(t["nota"] - b["nota"], 1)
        dv = None if not b else round((t["visual"] or 0) - (b["visual"] or 0), 4)
        if b and (d < -1.5 or dv < -0.005):
            caiu.append(t["pagina"])
        linhas.append(dict(pagina=t["pagina"], nota=t["nota"], visual=t["visual"], base=b and b["nota"], diferenca=d, diferenca_visual=dv))
        print("  página %d: nota %.1f%s" % (t["pagina"], t["nota"], "" if not b else "  (base %.1f, %+.1f; visual %+.4f)" % (b["nota"], d, dv)))
    REL["regressao"] = dict(paginas=linhas, caiu=caiu, tinha_base=bool(base))
    if not base or (not caiu and "--atualizar-base" in sys.argv):
        json.dump({str(t["pagina"]): dict(nota=t["nota"], visual=t["visual"]) for t in tab}, open(base_p, "w", encoding="utf-8"), indent=1)
        print("  linha de base gravada:", base_p)


if __name__ == "__main__":
    t0 = time.time()
    if "unidades" in PARTES:
        unidades()
    if "sinteticas" in PARTES:
        sinteticas(N_SINT)
    if "regressao" in PARTES:
        regressao()
    REL["segundos"] = round(time.time() - t0)
    falhas = [u["nome"] for u in REL["unidades"] if not u["ok"]]
    REL["resumo"] = dict(unidades_ok=len(REL["unidades"]) - len(falhas), unidades_total=len(REL["unidades"]), falhas=falhas,
                         regressao_caiu=(REL["regressao"] or {}).get("caiu"))
    arq = os.path.join(SAIDA, "bateria_%s.json" % time.strftime("%Y%m%d_%H%M"))
    json.dump(REL, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("RESUMO:", json.dumps(REL["resumo"], ensure_ascii=False))
    print("relatório:", arq)
