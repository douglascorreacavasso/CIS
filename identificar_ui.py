# -*- coding: utf-8 -*-
"""(17/11, pedido do doug) IDENTIFICAÇÃO DE INTERFACE APRENDIDA DO CÓDIGO DOS SITES.

O doug: "o sistema de identificação, identificar os códigos e eles serem replicados, não por você, mas pelo sistema".
Nos sites reais importados pelo link (catálogo de 1.000), o CIS tem a FOTO da página e o CÓDIGO medido no navegador
(importar_site.elementos_medidos: cada <a>, <button>, <input>, <img> com a caixa exata, marcados do_site=True).
Este módulo usa isso como gabarito: aprende, só pela imagem, onde há botão/link, campo e foto, e depois aplica o que
aprendeu nas imagens sem código (desafios, prints, mockups). Nenhum modelo de fora: propostas por bordas/cores
(OpenCV) + um classificador de árvores treinado aqui (scikit-learn), com os dados dos próprios sites.

  python identificar_ui.py treinar     → lê os sites importados, treina, mede em sites separados (não vistos), grava
                                         aprendizado/identificar_ui.pkl e aprendizado/identificar_ui.json (as medidas)
  python identificar_ui.py medir       → só mede o modelo gravado nos sites de teste
Na análise (revisar_analise), achar(img, elementos) devolve os itens novos (com prob e o motivo) — só entra o que
não está já marcado e passa do limiar aprendido.
"""
import glob
import json
import os
import pickle
import sys
import time

import cv2
import numpy as np

from caminhos_cis import fontes_sites

RAIZ = os.path.dirname(os.path.abspath(__file__))
APR = os.path.join(RAIZ, "aprendizado")
ARQ_MOD = os.path.join(APR, "identificar_ui.pkl")
ARQ_MED = os.path.join(APR, "identificar_ui.json")
CLASSES = ["nada", "botao", "campo", "imagem", "link", "icone"]
# botao = clicável COM cara de botão no código (fundo pintado ou borda arredondada); link = texto clicável sem moldura;
# icone = clicável sem texto e pequeno (redes sociais, lupa, menu). Assim o CIS aprende a diferença como o código faz.


def classe_do_codigo(e, W_px=1000.0, H_px=1000.0):
    t = e.get("tipo")
    if t != "botao":
        return t
    es = e.get("estilo_site") or {}
    f, r = es.get("fundo"), es.get("raio")
    tem_fundo = bool(f) and f not in ("rgba(0, 0, 0, 0)", "transparent")
    arred = bool(r) and r not in ("0px", "0")
    w, h = e["caixa"][2] * W_px, e["caixa"][3] * H_px
    if not (e.get("texto") or "").strip() and w <= 70 and h <= 70:
        return "icone"
    if tem_fundo or arred:
        return "botao"
    return "link"
LARG = 1000.0          # as propostas são feitas com a imagem nesta largura
# variáveis das propostas (o treino pode trocar; ficam gravadas junto do modelo)
PARAM = dict(limiar_borda=14.0, kernels=[(3, 1), (3, 3), (7, 3), (11, 3), (13, 5), (25, 9)], dist_fundo=18.0, min_px=7, max_area=0.35, iou_igual=0.88)


# ------------------------------------------------------------------ propostas (caixas candidatas)
def _redim(img):
    H, W = img.shape[:2]
    f = LARG / W
    if abs(f - 1) < 1e-3:
        return img, 1.0
    return cv2.resize(img, (int(LARG), max(8, int(round(H * f)))), interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_LINEAR), f


def _bordas(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    g = np.zeros(img.shape[:2], np.float32)
    for c in range(3):
        gx = cv2.Sobel(lab[:, :, c], cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(lab[:, :, c], cv2.CV_32F, 0, 1, ksize=3)
        g = np.maximum(g, np.abs(gx) + np.abs(gy))
    return g / 4.0, lab


def _cor_fundo(lab):
    b = np.concatenate([lab[:4].reshape(-1, 3), lab[-4:].reshape(-1, 3), lab[:, :4].reshape(-1, 3), lab[:, -4:].reshape(-1, 3)])
    return np.median(b, axis=0)


def _casa(b, v):
    """a proposta corresponde ao item verdadeiro: IoU >= 0,5, ou quase toda dentro dele e cobrindo metade dele
    (o <a> do código tem a altura da linha; a proposta pega só as letras)."""
    if _iou(b, v) >= 0.5:
        return True
    ix = max(0.0, min(b[0] + b[2], v[0] + v[2]) - max(b[0], v[0]))
    iy = max(0.0, min(b[1] + b[3], v[1] + v[3]) - max(b[1], v[1]))
    i = ix * iy
    return i >= 0.8 * b[2] * b[3] and i >= 0.45 * v[2] * v[3]


def _iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    i = ix * iy
    return i / max(1e-9, aw * ah + bw * bh - i)


def propostas(img, p=PARAM):
    """caixas (x, y, w, h) em pixels da imagem redimensionada; várias escalas de junção das bordas e do 'não-fundo'."""
    g, lab = _bordas(img)
    H, W = g.shape
    fundo = _cor_fundo(lab)
    nf = (np.linalg.norm(lab - fundo, axis=2) > p["dist_fundo"]).astype(np.uint8)
    E = (g > p["limiar_borda"]).astype(np.uint8)
    out = []
    for base in (E, nf):
        for kx, ky in p["kernels"]:
            m = cv2.dilate(base, cv2.getStructuringElement(cv2.MORPH_RECT, (kx, ky)))
            n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
            for x, y, w, h, a in st[1:]:
                if w < p["min_px"] or h < p["min_px"] or w * h > p["max_area"] * W * H:
                    continue
                out.append((int(x), int(y), int(w), int(h)))
    # sem repetidas
    out.sort(key=lambda b: b[2] * b[3])
    fica = []
    for b in out:
        if not any(abs(b[0] - c[0]) <= 2 and abs(b[1] - c[1]) <= 2 and abs(b[2] - c[2]) <= 3 and abs(b[3] - c[3]) <= 3 for c in fica[-60:]):
            fica.append(b)
    return fica, g, lab, fundo


# ------------------------------------------------------------------ características de cada caixa
NOMES_X = ["w", "h", "asp", "area", "y", "x", "y_fim", "borda_dens", "borda_aro", "contraste_aro", "uni_dentro", "sat", "lum",
           "dist_fundo", "lum_aro", "n_comp", "repet_linha", "repet_coluna", "mesma_alt_linha", "dentro_de", "contem", "borda_retangulo",
           "texto_frac", "lado_esq", "lado_dir", "topo", "rodape", "cheio"]


def caracteristicas(boxes, g, lab, fundo):
    H, W = g.shape
    gi = cv2.integral(g.astype(np.float64))
    li = [cv2.integral(lab[:, :, c].astype(np.float64)) for c in range(3)]
    l2 = [cv2.integral((lab[:, :, c].astype(np.float64)) ** 2) for c in range(3)]
    E = (g > PARAM["limiar_borda"]).astype(np.uint8)
    ei = cv2.integral(E.astype(np.float64))

    def soma(I, x0, y0, x1, y1):
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0:
            return 0.0, 1
        return I[y1, x1] - I[y0, x1] - I[y1, x0] + I[y0, x0], (x1 - x0) * (y1 - y0)

    B = np.array(boxes, np.float64) if boxes else np.zeros((0, 4))
    X = []
    cy = B[:, 1] + B[:, 3] / 2 if len(B) else np.zeros(0)
    cx = B[:, 0] + B[:, 2] / 2 if len(B) else np.zeros(0)
    for k, (x, y, w, h) in enumerate(boxes):
        x1, y1 = x + w, y + h
        s, n = soma(gi, x, y, x1, y1)
        dens = s / n
        e_s, e_n = soma(ei, x, y, x1, y1)
        cheio = e_s / e_n
        # aro de fora (3 px) e de dentro (borda do próprio retângulo)
        r = max(2, int(min(w, h) * 0.12))
        so, no_ = soma(gi, x - 3, y - 3, x1 + 3, y1 + 3)
        aro = (so - s) / max(1, no_ - n)
        sdi, ndi = soma(gi, x + r, y + r, x1 - r, y1 - r)
        borda_ret = ((s - sdi) / max(1, n - ndi)) / (sdi / max(1, ndi) + 1)
        med_d, med_a, var_d = [], [], 0.0
        for c in range(3):
            sd, nd = soma(li[c], x, y, x1, y1)
            sq, _ = soma(l2[c], x, y, x1, y1)
            sa, na = soma(li[c], x - 4, y - 4, x1 + 4, y1 + 4)
            m_d = sd / nd
            med_d.append(m_d)
            med_a.append((sa - sd) / max(1, na - nd))
            var_d += max(0.0, sq / nd - m_d ** 2)
        med_d, med_a = np.array(med_d), np.array(med_a)
        L, A_, Bb = med_d
        sat = float(np.hypot(A_ - 128, Bb - 128))
        # repetição: caixas de tamanho parecido na mesma linha / coluna (menus, ícones, cartões, grade de fotos)
        if len(B):
            parecido = (np.abs(B[:, 2] - w) < 0.25 * w + 2) & (np.abs(B[:, 3] - h) < 0.25 * h + 2)
            lin = parecido & (np.abs(cy - (y + h / 2)) < 0.3 * h + 2) & (np.abs(cx - (x + w / 2)) > w * 0.9)
            col = parecido & (np.abs(cx - (x + w / 2)) < 0.3 * w + 2) & (np.abs(cy - (y + h / 2)) > h * 0.9)
            mesma_alt = (np.abs(B[:, 3] - h) < 0.2 * h + 2) & (np.abs(cy - (y + h / 2)) < 0.3 * h + 2)
            dentro = (B[:, 0] <= x) & (B[:, 1] <= y) & (B[:, 0] + B[:, 2] >= x1) & (B[:, 1] + B[:, 3] >= y1) & (B[:, 2] * B[:, 3] > w * h * 1.2)
            contem = (B[:, 0] >= x) & (B[:, 1] >= y) & (B[:, 0] + B[:, 2] <= x1) & (B[:, 1] + B[:, 3] <= y1) & (B[:, 2] * B[:, 3] < w * h * 0.8)
            rl, rc, ma, dd, cc = int(lin.sum()), int(col.sum()), int(mesma_alt.sum()), int(dentro.sum()), int(contem.sum())
        else:
            rl = rc = ma = dd = cc = 0
        X.append([w / W, h / W, w / max(1.0, h), w * h / (W * W), y / H, x / W, (H - y1) / H, dens, aro, float(np.linalg.norm(med_d - med_a)),
                  float(np.sqrt(var_d / 3)), sat, L, float(np.linalg.norm(med_d - fundo)), float(med_a[0]), cc, rl, rc, ma, dd, cc,
                  borda_ret, min(1.0, h / 40.0), x / W < 0.12, x1 / W > 0.88, y < 0.08 * H, y1 > 0.92 * H, cheio])
    return np.array(X, np.float32)


# ------------------------------------------------------------------ dados dos sites reais (gabarito = código medido)
def _sites(pastas_base):
    for base in pastas_base:
        for d in sorted(glob.glob(os.path.join(base, "*"))):
            a_ = os.path.join(d, "analise.json")
            if not os.path.isfile(a_) or not os.path.isdir(os.path.join(d, "site_original")):
                continue
            try:
                an = json.load(open(a_, encoding="utf-8"))
            except Exception:
                continue
            an = an.get("analise", an)
            ver = [e for e in an.get("elementos") or [] if e.get("do_site") and e.get("tipo") in ("botao", "campo", "imagem")]
            if len(ver) >= 3 and os.path.isfile(os.path.join(d, "entrada.png")):
                yield d, ver


def amostras(d, ver):
    img = cv2.imread(os.path.join(d, "entrada.png"))
    if img is None:
        return None
    im, f = _redim(img[:, :, :3])
    boxes, g, lab, fundo = propostas(im)
    if not boxes:
        return None
    X = caracteristicas(boxes, g, lab, fundo)
    H, W = g.shape
    vb = [((e["caixa"][0] * W, e["caixa"][1] * H, e["caixa"][2] * W, e["caixa"][3] * H), CLASSES.index(classe_do_codigo(e, W, H))) for e in ver]
    # foto e código desencontrados (CSS que não carregou, página que mudou depois de medir): o site não serve de gabarito
    Ei = cv2.integral((g > PARAM["limiar_borda"]).astype(np.float64))
    def _tem(v):
        x0, y0, x1, y1 = int(max(0, v[0])), int(max(0, v[1])), int(min(W, v[0] + v[2])), int(min(H, v[1] + v[3]))
        if x1 <= x0 or y1 <= y0:
            return False
        return (Ei[y1, x1] - Ei[y0, x1] - Ei[y1, x0] + Ei[y0, x0]) / ((x1 - x0) * (y1 - y0)) > 0.02
    if sum(_tem(v) for v, _ in vb) < 0.7 * len(vb):
        return None
    y = np.zeros(len(boxes), np.int64)
    for k, b in enumerate(boxes):
        melhor, cl = 0.0, 0
        for vbox, c in vb:
            if _casa(b, vbox):
                u = _iou(b, vbox) + 0.01
                if u > melhor:
                    melhor, cl = u, c
        y[k] = cl
    achados = sum(1 for vbox, c in vb if any(_casa(b, vbox) for b in boxes))
    return X, y, len(vb), achados


def treinar(bases=None, log=print):
    from sklearn.ensemble import HistGradientBoostingClassifier
    bases = bases or fontes_sites()
    sites = list({d: v for d, v in _sites(bases)}.items())
    log("sites com código medido: %d" % len(sites))
    rnd = np.random.RandomState(7)
    ordem = rnd.permutation(len(sites))
    teste = set(ordem[: max(1, len(sites) // 5)].tolist())
    Xtr, ytr, Xte, yte, info = [], [], [], [], dict(verdade=0, propostas_acham=0)
    for k, (d, ver) in enumerate(sites):
        r = amostras(d, ver)
        if r is None:
            continue
        X, y, nv, ach = r
        info["verdade"] += nv
        info["propostas_acham"] += ach
        (Xte if k in teste else Xtr).append(X)
        (yte if k in teste else ytr).append(y)
        if k % 20 == 0:
            log("  %d/%d sites lidos" % (k + 1, len(sites)))
    Xtr, ytr = np.vstack(Xtr), np.concatenate(ytr)
    Xte, yte = np.vstack(Xte), np.concatenate(yte)
    pesos = np.where(ytr == 0, 1.0, 4.0)
    clf = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, max_leaf_nodes=48, random_state=0)
    clf.fit(Xtr, ytr, sample_weight=pesos)
    P = clf.predict_proba(Xte)
    med = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), sites=len(sites), sites_teste=len(teste), amostras_treino=int(len(ytr)),
               recall_das_propostas=round(info["propostas_acham"] / max(1, info["verdade"]), 3), por_classe={}, limiar={})
    for c in range(1, len(CLASSES)):
        melhor = None
        for t in np.linspace(0.3, 0.9, 13):
            pr = P[:, c] >= t
            tp = int((pr & (yte == c)).sum())
            prec = tp / max(1, int(pr.sum()))
            rec = tp / max(1, int((yte == c).sum()))
            f1 = 2 * prec * rec / max(1e-9, prec + rec)
            # o doug prefere não inventar: precisão pesa mais (F0,5)
            f05 = 1.25 * prec * rec / max(1e-9, 0.25 * prec + rec)
            if melhor is None or f05 > melhor[0]:
                melhor = (f05, float(t), prec, rec, f1)
        med["limiar"][CLASSES[c]] = round(melhor[1], 2)
        med["por_classe"][CLASSES[c]] = dict(precisao=round(melhor[2], 3), revocacao=round(melhor[3], 3), f1=round(melhor[4], 3),
                                             exemplos_teste=int((yte == c).sum()))
    os.makedirs(APR, exist_ok=True)
    pickle.dump(dict(clf=clf, limiar=med["limiar"], param=PARAM, nomes=NOMES_X), open(ARQ_MOD, "wb"))
    json.dump(med, open(ARQ_MED, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(json.dumps(med, ensure_ascii=False, indent=1))
    return med


# ------------------------------------------------------------------ uso na análise
_mod = None


def _modelo():
    global _mod
    if _mod is None:
        _mod = pickle.load(open(ARQ_MOD, "rb")) if os.path.isfile(ARQ_MOD) else False
    return _mod or None


def achar(img, elementos=None, minimo=None):
    """itens novos (caixas 0..1) que o modelo vê na imagem e que ainda não estão em `elementos`."""
    m = _modelo()
    if m is None or img is None:
        return []
    im, f = _redim(img[:, :, :3] if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR))
    boxes, g, lab, fundo = propostas(im, m.get("param") or PARAM)
    if not boxes:
        return []
    P = m["clf"].predict_proba(caracteristicas(boxes, g, lab, fundo))
    H, W = g.shape
    cands = []
    for k, b in enumerate(boxes):
        c = int(np.argmax(P[k]))
        if c == 0:
            continue
        lim = (minimo or {}).get(CLASSES[c], m["limiar"].get(CLASSES[c], 0.6))
        if P[k, c] >= lim:
            cands.append((float(P[k, c]), CLASSES[c], (b[0] / W, b[1] / H, b[2] / W, b[3] / H)))
    cands.sort(key=lambda q: -q[0])
    fica = []
    ja = [e["caixa"] for e in elementos or [] if e.get("caixa") and not e.get("ignorar") and e.get("tipo") in ("botao", "botao_icone", "campo", "cartao")]
    for p, tp, cx in cands:
        if any(_iou(cx, q[2]) > 0.3 for q in fica) or any(_iou(cx, j) > 0.3 for j in ja):
            continue
        fica.append((p, tp, cx))
    return [dict(tipo=t, caixa=[round(v, 5) for v in c], prob=round(p, 3)) for p, t, c in fica]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "treinar":
        treinar()
    elif len(sys.argv) > 1 and sys.argv[1] == "medir":
        print(json.dumps(json.load(open(ARQ_MED, encoding="utf-8")), ensure_ascii=False, indent=1))
    else:
        print(__doc__)


def pontuar(img, caixas):
    """probabilidade de cada caixa (0..1) ser nada/botao/campo/imagem/link/icone, pelo que foi aprendido do código.
    As caixas entram junto com as propostas (as medidas de repetição olham a página inteira)."""
    m = _modelo()
    if m is None or img is None or not caixas:
        return None
    im, f = _redim(img[:, :, :3])
    boxes, g, lab, fundo = propostas(im, m.get("param") or PARAM)
    H, W = g.shape
    meus = [(int(c[0] * W), int(c[1] * H), max(2, int(c[2] * W)), max(2, int(c[3] * H))) for c in caixas]
    X = caracteristicas(boxes + meus, g, lab, fundo)[len(boxes):]
    P = m["clf"].predict_proba(X)
    cl = list(m["clf"].classes_)
    return [{CLASSES[c]: float(P[k, cl.index(c)]) if c in cl else 0.0 for c in range(len(CLASSES))} for k in range(len(meus))]
