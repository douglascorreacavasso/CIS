# -*- coding: utf-8 -*-
"""(13/11, Douglas) TREINO FOCADO: a pessoa passa a caneta (ou circula) onde o site não ficou bom.
O CIS fotografa o site, compara com a imagem SÓ nesse ponto, diz o que está diferente (borrão, borda sobrando,
recorte errado, faltando), corrige o que dá na hora (o pedaço da imagem vai por cima, exato) e guarda o caso em
aprendizado/treino_focado.json para aprender (que tipo de item, que erro, em que imagem)."""
import json
import os
import time

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(RAIZ, "aprendizado", "treino_focado.json")


def mascara(tracos, raio, W, H):
    m = np.zeros((H, W), np.uint8)
    esp = max(2, int(round((raio or 0.012) * W * 2)))
    for t in tracos or []:
        pts = np.array([[p[0] * W, p[1] * H] for p in t], np.float32)
        if len(pts) < 2:
            continue
        cv2.polylines(m, [pts.astype(np.int32)], False, 255, esp, cv2.LINE_AA)
        comp = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        # circulou (o fim volta perto do começo): vale o que está DENTRO do círculo
        if comp > 6 * esp and np.linalg.norm(pts[0] - pts[-1]) < max(3 * esp, 0.18 * comp):
            cv2.fillPoly(m, [pts.astype(np.int32)], 255)
    return m > 0


def comparar(orig, site, M):
    """Medidas só dentro da marcação."""
    if not M.any():
        return {}
    a = cv2.cvtColor(orig, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(site, cv2.COLOR_BGR2LAB).astype(np.float32)
    d = np.abs(a - b).sum(2)
    ga = cv2.Laplacian(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), cv2.CV_32F)
    gb = cv2.Laplacian(cv2.cvtColor(site, cv2.COLOR_BGR2GRAY), cv2.CV_32F)
    nit = float(gb[M].var() / (ga[M].var() + 1e-3))
    ea = cv2.Canny(orig, 60, 150) > 0
    eb = cv2.Canny(site, 60, 150) > 0
    sobra = float((eb & ~cv2.dilate(ea.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool))[M].mean())
    falta = float((ea & ~cv2.dilate(eb.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool))[M].mean())
    return dict(diferenca=round(float(d[M].mean()), 2), pixels_errados=round(float((d[M] > 40).mean()), 3),
                nitidez=round(nit, 3), borda_sobrando=round(sobra, 3), borda_faltando=round(falta, 3))


def diagnostico(m):
    erros = []
    if not m:
        return erros
    if m["nitidez"] < 0.55 and m["diferenca"] > 6:
        erros.append("borrado")
    if m["borda_sobrando"] > 0.02:
        erros.append("borda sobrando")
    if m["borda_faltando"] > 0.03:
        erros.append("desenho faltando")
    if m["diferenca"] > 14 and not erros:
        erros.append("cor/forma diferente")
    return erros


NOMES = {"botao": "botão", "botao_icone": "botão (ícone)", "texto": "texto", "esfera": "esfera", "campo": "campo", "cartao": "cartão"}


def analisar(pasta, base_url, caixa, tracos, raio, elementos):
    import avaliar as AV
    an, orig, site = AV.fotografar_pasta(pasta, base_url)
    if site is None:
        raise ValueError("não consegui fotografar o site para comparar")
    H, W = orig.shape[:2]
    if site.shape[:2] != (H, W):
        site = cv2.resize(site, (W, H), interpolation=cv2.INTER_AREA)
    M = mascara(tracos, raio, W, H)
    if not M.any():
        raise ValueError("a marcação ficou vazia")
    med = comparar(orig, site, M)
    erros = diagnostico(med)
    ys, xs = np.nonzero(M)
    cx = [xs.min() / W, ys.min() / H, (xs.max() - xs.min() + 1) / W, (ys.max() - ys.min() + 1) / H]
    def toca(e):
        b = e.get("caixa")
        if not b or e.get("ignorar") or e.get("tipo") in ("treino", "nitido", "sumir", "painel", "area", "info", "trajetoria", "orbita"):
            return False
        x0, y0, x1, y1 = int(b[0] * W), int(b[1] * H), int((b[0] + b[2]) * W) + 1, int((b[1] + b[3]) * H) + 1
        return M[max(0, y0):max(0, y1), max(0, x0):max(0, x1)].any()
    perto = [e for e in elementos or [] if toca(e)]
    correcoes = []
    if erros:
        for e in perto:
            if e.get("tipo") in ("botao", "botao_icone") and not e.get("manter_desenho", True):
                correcoes.append(dict(mudar=dict(id=e["id"], campos=dict(manter_desenho=True)), motivo="botão volta a ser o desenho exato da imagem"))
        # o pedaço marcado vai EXATO da imagem por cima (o que estava errado some); a pessoa pode desfazer (Ctrl+Z)
        m_ = 0.01
        correcoes.append(dict(novo=dict(tipo="manter", caixa=[max(0, cx[0] - m_), max(0, cx[1] - m_), min(1, cx[2] + 2 * m_), min(1, cx[3] + 2 * m_)],
                                        texto="", de_treino=True), motivo="o pedaço da imagem vai exato por cima"))
    caso = dict(quando=time.strftime("%Y-%m-%d %H:%M"), trabalho=os.path.basename(pasta), erros=erros, medidas=med,
                itens=[dict(id=e.get("id"), tipo=e.get("tipo"), manual=bool(e.get("manual"))) for e in perto], caixa=[round(v, 4) for v in cx],
                correcoes=[c["motivo"] for c in correcoes])
    _guardar(caso)
    oque = ", ".join(sorted(set(NOMES.get(e.get("tipo"), e.get("tipo")) for e in perto))) or "fundo"
    if erros:
        resumo = "ali (%s) achei: %s (diferença %.0f, nitidez %.0f%% da imagem). %s." % (
            oque, ", ".join(erros), med["diferenca"], 100 * min(9.99, med["nitidez"]), "; ".join(c["motivo"] for c in correcoes))
    else:
        resumo = "ali (%s) o site está igual à imagem (diferença %.0f). Se ainda não gostou, diga o que esperava: o caso ficou guardado." % (oque, med["diferenca"])
    return dict(erros=erros, medidas=med, itens=caso["itens"], correcoes=correcoes, resumo=resumo)


def _guardar(caso):
    try:
        d = json.load(open(ARQ, encoding="utf-8"))
    except Exception:
        d = dict(casos=[], contagem={})
    d["casos"].append(caso)
    d["casos"] = d["casos"][-2000:]
    for e in caso["erros"]:
        for it in caso["itens"] or [dict(tipo="fundo")]:
            k = "%s|%s" % (it.get("tipo"), e)
            d["contagem"][k] = d["contagem"].get(k, 0) + 1
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    with open(ARQ + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(ARQ + ".tmp", ARQ)
