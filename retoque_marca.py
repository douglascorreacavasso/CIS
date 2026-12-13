# -*- coding: utf-8 -*-
"""(13/11, Douglas) RETOQUE depois do carimbo: a pessoa marca com a caneta onde ficou diferente e o programa refaz SÓ ali.
Ferramentas (variantes), cada uma uma forma de reconstruir pelos lados:
  lados       = a direção da cena (degrau, barra, coluna) que liga os dois lados; o padrão de fora continua por dentro
                (cópia transladada: grão e textura, sem borrão). Uma direção por pedaço marcado.
  lados_liso  = a mesma direção, ligando as cores dos dois lados (bom em superfície lisa: parede, céu, barra preta)
  entorno     = preenchimento pelo entorno (Telea) — o antigo, para comparar
  plano       = ajuste de iluminação local em superfície lisa; recusa se o entorno não for compatível
As notas bom / mais ou menos / ruim que a pessoa dá viram a ordem das ferramentas (aprendizado/marca_retoque.json)."""
import json
import os
import time

import cv2
import numpy as np

import cena as CE
import restaurar_cena as RC

RAIZ = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(RAIZ, "aprendizado", "marca_retoque.json")
VARIANTES = ("lados", "lados_liso", "entorno", "plano")
PONTOS = {"bom": 2.0, "mais": 0.5, "ruim": -1.5}


def _ler():
    try:
        return json.load(open(ARQ, encoding="utf-8"))
    except Exception:
        return dict(placar={v: 0.0 for v in VARIANTES}, historico=[])


def ordem():
    d = _ler()
    pl = d.get("placar") or {}
    ordem_base = sorted(VARIANTES, key=lambda v: (-float(pl.get(v, 0.0)), VARIANTES.index(v)))
    if float(pl.get("plano", 0.0)) <= 0:
        ordem_base.remove("plano"); ordem_base.append("plano")
    return ordem_base


def anotar(variante, nota, situacao=""):
    if variante not in VARIANTES or nota not in PONTOS:
        raise ValueError("nota inválida")
    d = _ler()
    pl = d.setdefault("placar", {v: 0.0 for v in VARIANTES})
    pl[variante] = round(float(pl.get(variante, 0.0)) + PONTOS[nota], 2)
    d.setdefault("historico", []).append(dict(variante=variante, nota=nota, situacao=str(situacao)[:200], quando=time.strftime("%Y-%m-%d %H:%M")))
    d["historico"] = d["historico"][-500:]
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    with open(ARQ + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(ARQ + ".tmp", ARQ)
    return pl


def _plano_local(img, B):
    """Retoque conservador de superfícies lisas; rejeita regiões sem apoio local."""
    out = img.copy()
    n, lab, stats, _ = cv2.connectedComponentsWithStats(B.astype(np.uint8), connectivity=8)
    aceitos = recusados = 0
    H, W = B.shape
    for k in range(1, n):
        x, y, w, h, area = map(int, stats[k])
        r = max(4, min(16, max(w, h) // 2))
        x0, x1 = max(0, x-r), min(W, x+w+r)
        y0, y1 = max(0, y-r), min(H, y+h+r)
        if (x1-x0)*(y1-y0) > 1000000:
            recusados += 1
            continue
        comp = lab[y0:y1, x0:x1] == k
        todos = B[y0:y1, x0:x1]
        anel = (cv2.dilate(comp.astype(np.uint8), RC._ker(r)) > 0) & ~todos
        yy, xx = np.nonzero(anel)
        ty, tx = np.nonzero(comp)
        if (len(xx) < 24 or xx.min() >= tx.min() or xx.max() <= tx.max()
                or yy.min() >= ty.min() or yy.max() <= ty.max()):
            recusados += 1
            continue
        # Coordenadas normalizadas; amostra determinística e verificação em
        # TODOS os pixels de referência, inclusive os que não entram no ajuste.
        escala = float(max(x1-x0, y1-y0))
        def matriz(xx, yy):
            return np.column_stack((np.ones(len(xx)), xx/escala, yy/escala))
        X = matriz(xx, yy)
        rec = img[y0:y1, x0:x1][anel].astype(np.float64)
        passo = max(1, (len(xx)+4095)//4096)
        coef, _, rank, _ = np.linalg.lstsq(X[::passo], rec[::passo], rcond=None)
        erro = np.abs(X @ coef - rec)
        if rank != 3 or np.percentile(erro, 95) > 1.5 or erro.max() > 4.0:
            recusados += 1
            continue
        pred = matriz(tx, ty) @ coef
        if not np.isfinite(pred).all() or pred.min() < -0.5 or pred.max() > 255.5:
            recusados += 1
            continue
        out[y0:y1, x0:x1][comp] = np.rint(np.clip(pred, 0, 255)).astype(np.uint8)
        aceitos += 1
    return out, dict(componentes_aceitos=aceitos, componentes_recusados=recusados)


def retocar(img, marcado, variante="lados"):
    """img: foto já sem a logo; marcado: bool (onde a pessoa disse que está diferente)."""
    t = time.time()
    B = cv2.dilate(marcado.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    if variante == "plano":
        out, info = _plano_local(img, B)
        return out, dict(info, variante=variante, segundos=round(time.time() - t, 2))
    if variante == "entorno":
        out = cv2.inpaint(img, B.astype(np.uint8) * 255, 4, cv2.INPAINT_TELEA)
        return out, dict(variante=variante, segundos=round(time.time() - t, 2))
    esb = CE.esboco(img)
    angs = [f["angulo"] for f in esb["familias"][:3] if f["linhas"] >= 2]
    ys, xs = np.nonzero(B)
    L = int(min(160, max(20, 1.5 * max(ys.max() - ys.min(), xs.max() - xs.min()) + 4))) if len(ys) else 20
    out, A = RC.preencher_direcional(img, B, angs, L=L, translada=(variante == "lados"), melhor_reserva=True)
    return out, dict(variante=variante, angulos_cena=[round(a, 1) for a in angs], segundos=round(time.time() - t, 2))
