# -*- coding: utf-8 -*-
"""(17/11, doug: "quando duas páginas têm as MESMAS palavras na mesma ordem e todo o resto muda (cores, tamanho,
formato), é uma VERSÃO diferente da mesma página — ele tem que saber disso") VERSÕES DA MESMA PÁGINA.

1) Lê as palavras da imagem nova e procura, nos trabalhos do CIS, uma página com as mesmas palavras (8 ou mais em
   comum e pelo menos 60% do texto da nova).
2) As palavras iguais nas duas dão os pontos de amarração: o CIS calcula como a página antiga "vira" a nova
   (posição, escala, esticada — ex.: a clara é mais quadrada) e leva para a nova tudo o que já estava configurado lá:
   botões com ação, controles, barra de nível, esferas e efeitos, no lugar certo.
3) Avisa: "esta tela é a versão de <página>; copiei N itens de lá" — o que não servir você tira no editor.
"""
import glob
import json
import os
import re
import unicodedata

import cv2
import numpy as np

from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
LEVA = ("botao", "botao_icone", "campo", "cartao", "deslizante", "chave", "barra_jogo", "esfera", "planeta", "estrela", "nuvem", "efeito", "galaxia")


def _norm(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", t)


def palavras(elementos):
    out = []
    for e in elementos:
        if e.get("tipo") in ("texto", "botao", "info", "campo") and e.get("caixa") and not e.get("ignorar"):
            ws = [w for w in _norm(e.get("texto")).split() if len(w) >= 3]
            if not ws:
                continue
            x, y, w, h = e["caixa"]
            for i, wd in enumerate(ws):
                out.append((wd, x + w * (i + 0.5) / len(ws), y + h / 2))
    return out


def _paginas():
    for d in glob.glob(os.path.join(SAIDAS, "2*")):
        a = os.path.join(d, "analise.json")
        if not os.path.isfile(a):
            continue
        try:
            an = json.load(open(a, encoding="utf-8"))
        except Exception:
            continue
        an = an.get("analise", an)
        yield d, an


def achar(elementos, minimo_comum=8, fracao=0.6, excluir=None):
    nov = palavras(elementos)
    if len(nov) < 6:
        return None
    from collections import Counter
    cn = Counter(w for w, _, _ in nov)
    melhor = None
    for d, an in _paginas():
        if excluir and os.path.basename(d) == excluir:
            continue
        pv = palavras(an.get("elementos") or [])
        if len(pv) < 6:
            continue
        cv = Counter(w for w, _, _ in pv)
        comum = sum((cn & cv).values())
        frac = comum / float(max(1, sum(cn.values())))
        if comum >= minimo_comum and frac >= fracao:
            # entre versões da mesma página, vale a que você mais configurou (mais itens marcados) e depois a mais nova
            conf = sum(1 for e in an.get("elementos") or [] if e.get("manual") or e.get("editado"))
            chave = (round(frac, 2), conf, os.path.getmtime(os.path.join(d, "analise.json")))
            if melhor is None or chave > melhor[0]:
                melhor = (chave, d, an, comum, frac, pv)
    if not melhor:
        return None
    _, d, an, comum, frac, pv = melhor
    return dict(pasta=d, analise=an, comum=comum, fracao=round(frac, 3), palavras_base=pv, palavras_nova=nov)


def transformacao(pv, nov):
    """pares de palavras iguais (as que aparecem uma vez só em cada página) → como a antiga vira a nova (afim)."""
    from collections import Counter
    cb, cn = Counter(w for w, _, _ in pv), Counter(w for w, _, _ in nov)
    pb = {w: (x, y) for w, x, y in pv if cb[w] == 1}
    pn = {w: (x, y) for w, x, y in nov if cn[w] == 1}
    comuns = [w for w in pb if w in pn]
    if len(comuns) < 4:
        return None, 0
    A = np.float32([pb[w] for w in comuns])
    B = np.float32([pn[w] for w in comuns])
    M, inl = cv2.estimateAffine2D(A, B, ransacReprojThreshold=0.03, maxIters=4000)
    if M is None:
        return None, 0
    return M, int(inl.sum()) if inl is not None else 0


def _leva(M, c):
    x, y, w, h = c
    pts = np.float32([[x, y], [x + w, y], [x, y + h], [x + w, y + h]]).reshape(-1, 1, 2)
    q = cv2.transform(pts, M).reshape(-1, 2)
    x0, y0 = q[:, 0].min(), q[:, 1].min()
    return [float(x0), float(y0), float(q[:, 0].max() - x0), float(q[:, 1].max() - y0)]


def _iou(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / max(1e-9, a[2] * a[3] + b[2] * b[3] - i)


def aplicar(elementos, avisos=None, excluir=None):
    """acha a página de que esta é uma versão e leva para cá o que está configurado lá. Devolve o relatório."""
    avisos = avisos if avisos is not None else []
    v = achar(elementos, excluir=excluir)
    if not v:
        return None
    M, inl = transformacao(v["palavras_base"], v["palavras_nova"])
    rel = dict(versao_de=os.path.basename(v["pasta"]), palavras_iguais=v["comum"], fracao_texto=v["fracao"], pontos=inl, copiados=0)
    if M is None or inl < 4:
        avisos.append("Versão da mesma página: esta tela tem as mesmas palavras de %s (%d iguais, %.0f%% do texto), mas não deu para amarrar as posições." % (
            rel["versao_de"], v["comum"], 100 * v["fracao"]))
        return rel
    # mesma tela analisada de novo (nada mudou de lugar nem de tamanho): não é "outra versão"
    mesma = bool(np.abs(M - np.float32([[1, 0, 0], [0, 1, 0]])).max() < 0.01)
    rel["mesma_tela"] = mesma
    ja = [e for e in elementos if e.get("caixa") and not e.get("ignorar")]
    k = 0
    for e in v["analise"].get("elementos") or []:
        if e.get("ignorar") or not e.get("caixa") or e.get("tipo") not in LEVA:
            continue
        # só o que VOCÊ configurou lá (marcou, editou, fixou); o que o CIS achou sozinho ele acha de novo aqui
        configurado = (e.get("manual") or e.get("editado") or e.get("travado") or e.get("fixado")) and not e.get("herdado_de") and not e.get("versao_de")
        if not configurado:
            continue
        c = _leva(M, e["caixa"])
        if c[2] <= 0 or c[3] <= 0 or c[0] > 1 or c[1] > 1 or c[0] + c[2] < 0 or c[1] + c[3] < 0:
            continue
        if any(_iou(c, q["caixa"]) > 0.5 and (q.get("tipo") == e.get("tipo") or q.get("manual")) for q in ja):
            continue
        k += 1
        novo = {kk: json.loads(json.dumps(vv)) for kk, vv in e.items() if kk not in ("id", "caixa", "cx", "cy", "r", "deteccao", "nao_achada", "contorno", "tracos",
                                                                                   "pontos", "percurso_id", "recorte_info", "apagado_com")}
        novo.update(id="vp%d" % k, caixa=[round(t, 5) for t in c], editado=True, versao_de="%s:%s" % (rel["versao_de"], e.get("id")),
                    revisao="mesma página de %s (versão com outras cores/tamanho): copiado de lá" % rel["versao_de"])
        if e.get("cx") is not None:
            p = cv2.transform(np.float32([[[e["cx"], e["cy"]]]]), M).reshape(2)
            novo["cx"], novo["cy"] = float(p[0]), float(p[1])
            novo["r"] = float(e.get("r") or 0) * float(np.sqrt(abs(np.linalg.det(M[:, :2]))))
        # o que já foi achado aqui no mesmo lugar dá lugar ao configurado de lá
        for q in ja:
            if not q.get("manual") and _iou(c, q["caixa"]) > 0.4 and q.get("tipo") in ("botao", "botao_icone", "campo", "cartao", "esfera", "info", "painel"):
                q["ignorar"] = True
                q["revisao"] = "trocado pelo item configurado da versão %s" % rel["versao_de"]
        elementos.append(novo)
        ja.append(novo)
    rel["copiados"] = k
    if mesma:
        if k:
            avisos.append("Mesma tela já analisada antes (%s): trouxe de lá %d item(ns) que você tinha configurado." % (rel["versao_de"], k))
        return rel
    avisos.append("Versão da mesma página: esta tela é uma versão de %s (%d palavras iguais, %.0f%% do texto, %d pontos de amarração). "
                  "Copiei de lá %d item(ns) configurado(s), no lugar certo desta versão." % (rel["versao_de"], v["comum"], 100 * v["fracao"], inl, k))
    return rel
