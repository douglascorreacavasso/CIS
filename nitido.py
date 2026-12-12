# -*- coding: utf-8 -*-
"""ANTI-BORRÃO (10/11 21:25, pedido do Douglas): "uma marcação pintada, levemente sutil, como marca-texto. Quando eu
mandar girar de novo, ele sabe que ali exagerou na borrada: identifica as linhas do contorno da imagem, arruma o
contorno dela e joga essa imagem para frente, como camada extra; recorta só aquela imagem e coloca como camada
superior isolada, com o máximo de fundo que conseguir tirar de transparência."

Como faz, para cada elemento tipo "nitido" (traços pintados + grossura do pincel):
  1. pinta a máscara dos traços na resolução ORIGINAL (nada de imagem reduzida: é ela que fica nítida);
  2. separa o desenho do fundo com GrabCut: dentro da pintura = "provável desenho", longe dela = fundo; e ainda
     tira o que tem a mesma cor do fundo em volta da pintura (a força do "recorte justo" controla o quanto);
  3. borda do recorte macia (1 px) e só dentro da área pintada (um pouco folgada);
  4. realce leve de borda (unsharp) opcional;
  5. PNG com transparência numa camada por cima de tudo (o fundo borrado fica embaixo, escondido)."""
import os, math
import numpy as np, cv2


def _escrever(caminho, img):
    ok, buf = cv2.imencode(".png", img)
    if ok:
        with open(caminho, "wb") as f:
            f.write(buf.tobytes())


def recortar(img, tracos, raio, forca=5, realce=3):
    """img = original (BGR). tracos = [[[x,y],...]] normalizados. raio = fração da largura.
    Devolve (BGRA do recorte, [x0, y0, w, h] em px da original, info)."""
    H, W = img.shape[:2]
    rp = max(2, int(round(raio * W)))
    pint = np.zeros((H, W), np.uint8)
    for t in tracos:
        pts = np.array([[int(round(p[0] * W)), int(round(p[1] * H))] for p in t], np.int32)
        if len(pts) == 1:
            cv2.circle(pint, tuple(pts[0]), rp, 255, -1)
        else:
            cv2.polylines(pint, [pts], False, 255, 2 * rp, cv2.LINE_AA)
            for p in (pts[0], pts[-1]):
                cv2.circle(pint, tuple(p), rp, 255, -1)
    ys, xs = np.nonzero(pint)
    if not len(xs):
        return None, None, {}
    folga = int(rp * 1.5) + 4
    x0, y0 = max(0, xs.min() - folga), max(0, ys.min() - folga)
    x1, y1 = min(W, xs.max() + folga + 1), min(H, ys.max() + folga + 1)
    rec = img[y0:y1, x0:x1].copy()
    pm = pint[y0:y1, x0:x1] > 127
    # GrabCut: pintado = provável desenho; anel logo fora = provável fundo; resto = fundo
    gc = np.full(pm.shape, cv2.GC_BGD, np.uint8)
    perto = cv2.dilate(pm.astype(np.uint8), np.ones((max(3, rp // 2) | 1,) * 2, np.uint8)) > 0
    gc[perto] = cv2.GC_PR_BGD
    gc[pm] = cv2.GC_PR_FGD
    # o miolo dos traços (bem dentro da pintura) e com cor longe do fundo = desenho com certeza
    borda_ext = perto & ~pm
    if borda_ext.sum() > 10:
        lab = cv2.cvtColor(rec, cv2.COLOR_BGR2LAB).astype(np.float32)
        ref = np.median(lab[borda_ext], axis=0)
        dist = np.linalg.norm(lab - ref, axis=2)
        lim = float(np.percentile(dist[borda_ext], 90)) + 4
        certo = pm & (dist > lim * (1.0 + 0.12 * forca)) & (cv2.erode(pm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        gc[certo] = cv2.GC_FGD
    else:
        dist, lim = None, 0
    try:
        bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(rec, gc, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
        fg = (gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)
    except Exception:
        fg = pm.copy()
    # "recorte justo": tira do desenho o que tem cor de fundo (força 1 = quase nada, 10 = bem justo)
    if dist is not None:
        fg &= dist > lim * (0.15 + 0.07 * forca)
    fg &= cv2.dilate(pm.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    # limpa pontinhos soltos; fecha buraquinhos
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab_, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    keep = np.zeros_like(fg)
    mn = max(6, int(0.002 * fg.size))
    # o desenho é mais claro OU mais escuro que o fundo em volta: pedaços do "lado contrário" não são o desenho
    Lr = cv2.cvtColor(rec, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    refL = float(np.median(Lr[borda_ext])) if borda_ext.sum() > 10 else float(np.median(Lr))
    comps = [i for i in range(1, n) if st[i, 4] >= mn]
    if comps:
        maior = max(comps, key=lambda i: st[i, 4])
        sinal = np.sign(float(Lr[lab_ == maior].mean()) - refL) or 1
        for i in comps:
            if i == maior or np.sign(float(Lr[lab_ == i].mean()) - refL) == sinal:
                keep[lab_ == i] = 1
    a = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.8)
    a = np.clip(a * 1.15, 0, 1)
    cor = rec.astype(np.float32)
    if realce:
        bl = cv2.GaussianBlur(cor, (0, 0), 1.2)
        cor = np.clip(cor + (cor - bl) * (0.08 * float(realce)), 0, 255)
    out = np.dstack([cor.astype(np.uint8), (a * 255).astype(np.uint8)])
    info = dict(cobertura=round(float(keep.sum()) / max(1, pm.sum()), 2), px=[int(x0), int(y0), int(x1 - x0), int(y1 - y0)])
    return out, [x0, y0, x1 - x0, y1 - y0], info


def aplicar(els, img_original, pasta, W, H):
    nodos = []
    Ho, Wo = img_original.shape[:2]
    for el in els:
        if el.get("tipo") != "nitido" or el.get("ignorar") or not el.get("tracos"):
            continue
        try:
            cfg = el.get("nitido") or {}
            rgba, bb, info = recortar(img_original, el["tracos"], float(el.get("raio") or 0.012), int(cfg.get("forca", 5)), int(cfg.get("realce", 3)))
            if rgba is None:
                continue
            arq = "assets/nitido_%s.png" % el["id"]
            _escrever(os.path.join(pasta, arq), rgba)
            el["nitido_info"] = info
            nodos.append((41, '<div class="el nitido-cima" id="%s" data-tipo="nitido" aria-hidden="true" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;z-index:41;pointer-events:none">'
                              '<img src="%s" alt="" draggable="false" style="width:100%%;height:100%%;display:block"></div>' % (
                                  el["id"], bb[0] / Wo * 100, bb[1] / Ho * 100, bb[2] / Wo * 100, bb[3] / Ho * 100, arq)))
        except Exception:
            import traceback; traceback.print_exc()
    return nodos
