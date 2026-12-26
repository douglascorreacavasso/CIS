# -*- coding: utf-8 -*-
"""Régua da réplica, v2 — técnicas do Design2Code, DCGen, ScreenCoder e do "AI Website Cloner", tudo local e grátis,
cada uma MELHORADA:
  - visual          : SSIM da página (no lugar do CLIP, que exige modelo) e também SEM O TEXTO (o ScreenCoder mascara o texto
                      no CLIP para medir só a aparência; aqui o texto é tampado igual nas duas imagens);
  - pixels iguais   : % de pixels iguais pelo critério do pixelmatch (diferença YIQ < 0,1 do máximo), do clonador de sites;
  - cor             : CIEDE2000 (a fórmula do Design2Code), não o ΔE simples;
  - blocos de texto : pareamento ÓTIMO (Hungarian / Jonker-Volgenant, como Design2Code e DCGen) entre os blocos lidos por OCR
                      na original e no site, com custo = texto + posição; melhoria: um bloco partido em dois no site
                      ("Ir p" + "bancada") também casa, juntando vizinhos na mesma linha;
  - texto           : Sørensen-Dice (Design2Code) sobre pares de letras;
  - posição         : alinhamento dos centros (Design2Code);
  - cor do texto    : CIEDE2000 dentro de cada bloco casado.
Grava avaliacao.json e avaliacao_mapa.jpg (original | site | onde difere). É a régua: cada mudança tem que subir a nota
sem baixar nenhuma página (testes\\avaliar_6.py)."""
import os, json, math
from difflib import SequenceMatcher
import cv2
import numpy as np
try:
    from scipy.optimize import linear_sum_assignment
except Exception:          # sem scipy: pareamento guloso
    linear_sum_assignment = None


def _ssim_mapa(a, b):
    a = a.astype(np.float32); b = b.astype(np.float32)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    g = lambda x: cv2.GaussianBlur(x, (11, 11), 1.5)
    ma, mb = g(a), g(b)
    va, vb, cab = g(a * a) - ma * ma, g(b * b) - mb * mb, g(a * b) - ma * mb
    return ((2 * ma * mb + C1) * (2 * cab + C2)) / ((ma * ma + mb * mb + C1) * (va + vb + C2))


def _lab(img):
    f = img[..., ::-1].astype(np.float32) / 255.0          # BGR -> RGB float
    return cv2.cvtColor(f, cv2.COLOR_RGB2LAB)              # L 0..100, a/b reais


def ciede2000(lab1, lab2):
    """CIEDE2000 vetorizado (Sharma et al. 2005). Entradas (...,3) em Lab real."""
    L1, a1, b1 = lab1[..., 0], lab1[..., 1], lab1[..., 2]
    L2, a2, b2 = lab2[..., 0], lab2[..., 1], lab2[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25.0 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp = L2 - L1
    dCp = C2p - C1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh) / 2)
    Lpm = (L1 + L2) / 2
    Cpm = (C1p + C2p) / 2
    hs = h1p + h2p
    hpm = np.where(np.abs(h1p - h2p) > 180, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2), hs / 2)
    hpm = np.where(C1p * C2p == 0, hs, hpm)
    T = (1 - 0.17 * np.cos(np.radians(hpm - 30)) + 0.24 * np.cos(np.radians(2 * hpm))
         + 0.32 * np.cos(np.radians(3 * hpm + 6)) - 0.20 * np.cos(np.radians(4 * hpm - 63)))
    dtheta = 30 * np.exp(-((hpm - 275) / 25) ** 2)
    Rc = 2 * np.sqrt(Cpm ** 7 / (Cpm ** 7 + 25.0 ** 7))
    Sl = 1 + 0.015 * (Lpm - 50) ** 2 / np.sqrt(20 + (Lpm - 50) ** 2)
    Sc = 1 + 0.045 * Cpm
    Sh = 1 + 0.015 * Cpm * T
    Rt = -np.sin(np.radians(2 * dtheta)) * Rc
    return np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


def pixels_iguais(a, b, limiar=0.1):
    """Critério do pixelmatch: diferença de cor no espaço YIQ (perceptual) abaixo de limiar² × 35215."""
    fa, fb = a.astype(np.float32), b.astype(np.float32)
    def yiq(f):
        B, G, R = f[..., 0], f[..., 1], f[..., 2]
        return (0.29889531 * R + 0.58662247 * G + 0.11448223 * B,
                0.59597799 * R - 0.27417610 * G - 0.32180189 * B,
                0.21147017 * R - 0.52261711 * G + 0.31114694 * B)
    ya, ia, qa = yiq(fa)
    yb, ib, qb = yiq(fb)
    d = 0.5053 * (ya - yb) ** 2 + 0.299 * (ia - ib) ** 2 + 0.1957 * (qa - qb) ** 2
    return float((d <= 35215 * limiar * limiar).mean())


def _dice(s1, s2):
    """Sørensen-Dice sobre pares de letras (sem espaços, minúsculas)."""
    s1, s2 = "".join(s1.lower().split()), "".join(s2.lower().split())
    if not s1 and not s2:
        return 1.0
    if len(s1) < 2 or len(s2) < 2:
        return 1.0 if s1 == s2 else 0.0
    from collections import Counter
    p1, p2 = Counter(s1[i:i + 2] for i in range(len(s1) - 1)), Counter(s2[i:i + 2] for i in range(len(s2) - 1))
    return 2.0 * sum((p1 & p2).values()) / (sum(p1.values()) + sum(p2.values()))


def _linhas_texto(img, ocr_fn):
    try:
        out = []
        for l in ocr_fn(img):
            if not (l.get("texto") or "").strip():
                continue
            x, y, w, h = l["caixa"]
            out.append(dict(texto=l["texto"], x=x, y=y, w=w, h=h, conf=float(l.get("conf") or 0)))
        return out
    except Exception:
        return []


def _juntar_vizinhos(blocos):
    """Candidatos extras: blocos vizinhos na MESMA linha juntados (um texto partido em dois no site ainda casa)."""
    extra = []
    ordem = sorted(range(len(blocos)), key=lambda i: (round(blocos[i]["y"] / max(1.0, blocos[i]["h"])), blocos[i]["x"]))
    for a_, b_ in zip(ordem, ordem[1:]):
        A, B = blocos[a_], blocos[b_]
        mesma = abs((A["y"] + A["h"] / 2) - (B["y"] + B["h"] / 2)) < 0.5 * max(A["h"], B["h"])
        perto = 0 <= B["x"] - (A["x"] + A["w"]) < 4 * max(A["h"], B["h"])
        if mesma and perto:
            x0, y0 = min(A["x"], B["x"]), min(A["y"], B["y"])
            x1, y1 = max(A["x"] + A["w"], B["x"] + B["w"]), max(A["y"] + A["h"], B["y"] + B["h"])
            extra.append(dict(texto=A["texto"] + " " + B["texto"], x=x0, y=y0, w=x1 - x0, h=y1 - y0, junto=(a_, b_)))
    return extra


def _parear(lo, ls, diag):
    """Pareamento ótimo original↔site. Custo = 1 − (texto − distância). Devolve lista (i, j) e a lista de candidatos do site."""
    glob_ = [m for m in ls if m.get("de_linha") is None]
    cand = ls + _juntar_vizinhos(glob_)       # índices de glob_ = mesmos de ls (as leituras locais vêm no fim)
    if not lo or not cand:
        return [], cand
    C = np.ones((len(lo), len(cand)), np.float32) * 2
    for i, l in enumerate(lo):
        for j, m in enumerate(cand):
            if m.get("de_linha") is not None and m["de_linha"] != i:
                continue                       # leitura local só vale para a linha de onde saiu
            t = _dice(m["texto_orig_local"] if m.get("de_linha") == i else l["texto"], m["texto"])
            dist = math.hypot(m["x"] + m["w"] / 2 - l["x"] - l["w"] / 2, m["y"] + m["h"] / 2 - l["y"] - l["h"] / 2) / diag
            C[i, j] = 1 - (t - 2 * dist)
    if linear_sum_assignment is not None:
        r, c = linear_sum_assignment(C)
        pares = list(zip(r.tolist(), c.tolist()))
    else:
        pares, usados = [], set()
        for i in range(len(lo)):
            js = [j for j in np.argsort(C[i]) if j not in usados]
            if js:
                pares.append((i, int(js[0]))); usados.add(int(js[0]))
    # um bloco do site não pode ser usado sozinho E junto ao mesmo tempo; e par ruim não vale
    bons, usados = [], set()
    for i, j in sorted(pares, key=lambda p: C[p[0], p[1]]):
        if C[i, j] > 0.75:
            continue
        partes = set(cand[j].get("junto") or (j,))
        if partes & usados:
            continue
        usados |= partes
        bons.append((i, j))
    # 2ª passada (10/11): o bloco que perdeu o par porque um candidato JUNTADO usou a mesma peça do site
    # procura o melhor candidato que sobrou (antes o título inteiro sumia da conta e blocos caía 0,92 → 0,28)
    feitos = {i for i, _ in bons}
    for i in sorted(set(range(len(lo))) - feitos, key=lambda i: C[i].min()):
        for j in np.argsort(C[i]):
            j = int(j)
            if C[i, j] > 0.75:
                break
            partes = set(cand[j].get("junto") or (j,))
            if not (partes & usados):
                usados |= partes
                bons.append((i, j))
                break
    return bons, cand


def avaliar(orig, site, analise=None, ocr_fn=None, mapa_saida=None, largura=1280, destaques=None):
    H0, W0 = orig.shape[:2]
    f = largura / float(W0)
    o = cv2.resize(orig, (largura, int(round(H0 * f))), interpolation=cv2.INTER_AREA)
    s = cv2.resize(site, (o.shape[1], o.shape[0]), interpolation=cv2.INTER_AREA)
    go, gs = cv2.cvtColor(o, cv2.COLOR_BGR2GRAY), cv2.cvtColor(s, cv2.COLOR_BGR2GRAY)
    sm = _ssim_mapa(go, gs)
    de = ciede2000(_lab(o), _lab(s))
    res = dict(visual=round(float(sm.mean()), 4), cor_delta_e=round(float(de.mean()), 2), pixels_iguais=round(pixels_iguais(o, s), 4))
    erro = np.clip((1 - sm) * 0.5 + de / 40.0, 0, 1)
    gy, gx = 9, 16
    th, tw = o.shape[0] / gy, o.shape[1] / gx
    blocos = []
    for j in range(gy):
        for i in range(gx):
            ys, xs = slice(int(j * th), int((j + 1) * th)), slice(int(i * tw), int((i + 1) * tw))
            blocos.append(dict(x=round(i / gx, 3), y=round(j / gy, 3), w=round(1 / gx, 3), h=round(1 / gy, 3), erro=round(float(erro[ys, xs].mean()), 3)))
    blocos.sort(key=lambda b: -b["erro"])
    res["piores_regioes"] = blocos[:6]
    els = []
    for e in (analise or {}).get("elementos", []):
        if e.get("tipo") not in ("botao", "botao_icone", "esfera", "info", "campo", "cartao", "texto"):
            continue
        x, y, w, h = e["caixa"]
        xa, ya = int(x * o.shape[1]), int(y * o.shape[0])
        xb, yb = int((x + w) * o.shape[1]), int((y + h) * o.shape[0])
        if xb - xa < 6 or yb - ya < 6:
            continue
        els.append(dict(id=e["id"], tipo=e["tipo"], visual=round(float(sm[ya:yb, xa:xb].mean()), 3), cor_delta_e=round(float(de[ya:yb, xa:xb].mean()), 1)))
    els.sort(key=lambda q: q["visual"] - q["cor_delta_e"] / 100.0)
    res["elementos_piores"] = els[:8]
    diag = math.hypot(*o.shape[:2])
    if ocr_fn is not None:
        # só texto que a leitura da ORIGINAL tem certeza (título estilizado lido como "LNERAEIZ h" é ruído do OCR, não do site)
        lo = [l for l in _linhas_texto(o, ocr_fn) if len("".join(l["texto"].split())) >= 2 and l["conf"] >= 70]
        ls = _linhas_texto(s, ocr_fn)
        # leitura LOCAL do site no mesmo lugar de cada linha da original (10/11): o OCR da página inteira muda a
        # divisão em blocos quando qualquer outra parte da tela muda (o título com pixels idênticos sumia da conta)
        # A original é lida no MESMO recorte (mesma normalização): pixels iguais dão leitura igual, e o par compara
        # leitura local × leitura local (o "LNERAEIZ h" da leitura global não se repete fora dela).
        locais = []
        for i_, l in enumerate(lo):
            mx, my = int(0.6 * l["h"]) + 4, int(0.6 * l["h"]) + 4
            xa, ya = max(0, int(l["x"]) - mx), max(0, int(l["y"]) - my)
            xb, yb = min(s.shape[1], int(l["x"] + l["w"]) + mx), min(s.shape[0], int(l["y"] + l["h"]) + my)
            if xb - xa < 8 or yb - ya < 8:
                continue
            ms = sorted(_linhas_texto(s[ya:yb, xa:xb], ocr_fn), key=lambda q: (q["y"], q["x"]))
            mo = sorted(_linhas_texto(o[ya:yb, xa:xb], ocr_fn), key=lambda q: (q["y"], q["x"]))
            if not ms or not mo:
                continue
            x0, y0 = min(q["x"] for q in ms), min(q["y"] for q in ms)
            x1, y1 = max(q["x"] + q["w"] for q in ms), max(q["y"] + q["h"] for q in ms)
            locais.append(dict(texto=" ".join(q["texto"] for q in ms), x=x0 + xa, y=y0 + ya, w=x1 - x0, h=y1 - y0,
                               de_linha=i_, texto_orig_local=" ".join(q["texto"] for q in mo)))
        pares, cand = _parear(lo, ls + locais, diag)
        area_tot = sum(l["w"] * l["h"] for l in lo) or 1.0
        area_ok = sum(lo[i]["w"] * lo[i]["h"] for i, _ in pares)
        sims = [_dice(cand[j]["texto_orig_local"] if cand[j].get("de_linha") == i else lo[i]["texto"], cand[j]["texto"]) for i, j in pares]
        poss = [1 - min(1.0, math.hypot(cand[j]["x"] + cand[j]["w"] / 2 - lo[i]["x"] - lo[i]["w"] / 2,
                                        cand[j]["y"] + cand[j]["h"] / 2 - lo[i]["y"] - lo[i]["h"] / 2) / (0.05 * diag)) for i, j in pares]
        cores = []
        for i, _ in pares:
            l = lo[i]
            bx = (slice(int(l["y"]), int(l["y"] + l["h"])), slice(int(l["x"]), int(l["x"] + l["w"])))
            if de[bx].size:
                cores.append(float(de[bx].mean()))
        res["blocos_texto"] = round(area_ok / area_tot, 3) if lo else None
        res["texto"] = round(float(np.mean(sims)), 3) if sims else None
        res["posicao"] = round(float(np.mean(poss)), 3) if poss else None
        res["cor_texto_delta_e"] = round(float(np.mean(cores)), 1) if cores else None
        res["linhas_texto"] = dict(original=len(lo), site=len(ls), casadas=len(pares))
        res["textos_faltando"] = [lo[i]["texto"] for i in range(len(lo)) if i not in {p[0] for p in pares}][:8]
        res["textos_diferentes"] = [[lo[i]["texto"], cand[j]["texto"]] for (i, j), t in zip(pares, sims) if t < 0.8][:8]
        # aparência sem o texto (o texto é medido à parte): tampa as caixas de texto igual nas duas imagens
        m = np.ones(go.shape, bool)
        for l in lo:          # só as caixas da ORIGINAL (10/11): com as do site, a máscara mudava a cada leitura e a nota oscilava 0,006
            m[int(l["y"]):int(l["y"] + l["h"]) + 1, int(l["x"]):int(l["x"] + l["w"]) + 1] = False
        res["visual_sem_texto"] = round(float(sm[m].mean()), 4) if m.any() else res["visual"]
    # nota (0–100): aparência + pixels + cor + conteúdo + lugar
    partes = [(0.30, max(0.0, res.get("visual_sem_texto", res["visual"]))), (0.10, res["pixels_iguais"]),
              (0.15, max(0.0, 1 - res["cor_delta_e"] / 25.0))]
    for k, peso in (("blocos_texto", 0.15), ("texto", 0.15), ("posicao", 0.15)):
        if res.get(k) is not None:
            partes.append((peso, res[k]))
    res["nota"] = round(100 * sum(p * v for p, v in partes) / sum(p for p, _ in partes), 1)
    res["regua"] = "v2"
    if mapa_saida:
        cal = cv2.applyColorMap((erro * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
        terc = cv2.addWeighted(o, 0.35, cal, 0.65, 0)
        for d_ in destaques or []:          # onde o usuário provavelmente marcaria (modelo aprendido com as marcações dele)
            x, y, w, h = d_["caixa"]
            cv2.rectangle(terc, (int(x * o.shape[1]), int(y * o.shape[0])), (int((x + w) * o.shape[1]), int((y + h) * o.shape[0])), (80, 255, 80), 2)
        lado = np.hstack([o, s, terc])
        lado = cv2.resize(lado, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", lado, [cv2.IMWRITE_JPEG_QUALITY, 86])
        if ok:
            buf.tofile(mapa_saida)
    return res


from caminhos_cis import url_local as _cis_url_local

def fotografar_pasta(pasta, base_url=_cis_url_local(), extra=""):
    import glob
    import calibrar as CAL
    import analisador as A
    pasta = os.path.abspath(pasta)
    with open(os.path.join(pasta, "analise.json"), encoding="utf-8") as fh:
        an = json.load(fh)["analise"]
    entrada = (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
    orig = A.ler_imagem(entrada)
    W, H = int(an.get("largura") or orig.shape[1]), int(an.get("altura") or orig.shape[0])
    orig = cv2.resize(orig, (W, H), interpolation=cv2.INTER_AREA)
    png = os.path.join(pasta, "_avaliar.png")
    # (15/11) imagem estreita (ex.: tela de celular com 218 px): o Edge sem janela não abre janela menor que ~500 px e a
    # foto saía só com o canto de cima ampliado. Fotografa num tamanho maior, na mesma proporção, e reduz.
    k = max(1, int(np.ceil(800.0 / max(1, W))))
    site = CAL.fotografar("%s/saidas/%s/index.html?parado=1&aval=1%s" % (base_url, os.path.basename(pasta), extra), W * k, H * k, png,
                          os.path.join(os.environ.get("TEMP", pasta), "edge_perfil_calibrar"))
    if site is not None and k > 1:
        site = cv2.resize(site, (W, H), interpolation=cv2.INTER_AREA)
    if os.path.exists(png):
        os.remove(png)
    return an, orig, site


def avaliar_pasta(pasta, base_url=_cis_url_local(), log=print):
    """Fotografa o site da pasta, avalia contra a entrada e grava avaliacao.json + avaliacao_mapa.jpg."""
    import analisador as A
    pasta = os.path.abspath(pasta)
    an, orig, site = fotografar_pasta(pasta, base_url)
    if site is None:
        return None
    destaques = []
    try:
        import aprendiz_erros as AE
        p_ = AE.prever(AE.caracteristicas(orig, site, an))
        if p_ is not None:
            ordem = np.argsort(-p_)
            for k in ordem[:8]:
                if p_[k] < 0.5:
                    break
                j, i = divmod(int(k), AE.GX)
                destaques.append(dict(caixa=[round(i / AE.GX, 4), round(j / AE.GY, 4), round(1 / AE.GX, 4), round(1 / AE.GY, 4)], prob=round(float(p_[k]), 3)))
    except Exception:
        destaques = []
    res = avaliar(orig, site, an, ocr_fn=A.ocr, mapa_saida=os.path.join(pasta, "avaliacao_mapa.jpg"), destaques=destaques)
    res["erros_provaveis"] = destaques
    with open(os.path.join(pasta, "avaliacao.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    try:
        log("avaliação: nota %.1f (visual %.3f, sem texto %.3f, pixels %.3f, cor %.1f, texto %s, blocos %s, posição %s)" % (
            res["nota"], res["visual"], res.get("visual_sem_texto", 0), res["pixels_iguais"], res["cor_delta_e"],
            res.get("texto"), res.get("blocos_texto"), res.get("posicao")))
    except Exception:
        pass
    return res
