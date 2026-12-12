# -*- coding: utf-8 -*-
"""(13/11, Douglas) RETOQUE depois do carimbo: a pessoa marca com a caneta onde ficou diferente e o programa refaz SÓ ali.
Ferramentas (variantes), cada uma uma forma de reconstruir pelos lados:
  lados       = a direção da cena (degrau, barra, coluna) que liga os dois lados; o padrão de fora continua por dentro
                (cópia transladada: grão e textura, sem borrão). Uma direção por pedaço marcado.
  lados_liso  = a mesma direção, ligando as cores dos dois lados (bom em superfície lisa: parede, céu, barra preta)
  entorno     = preenchimento pelo entorno (Telea) — o antigo, para comparar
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
VARIANTES = ("lados", "lados_liso", "entorno")
PONTOS = {"bom": 2.0, "mais": 0.5, "ruim": -1.5}


def _ler():
    try:
        return json.load(open(ARQ, encoding="utf-8"))
    except Exception:
        return dict(placar={v: 0.0 for v in VARIANTES}, historico=[])


def ordem():
    d = _ler()
    pl = d.get("placar") or {}
    return sorted(VARIANTES, key=lambda v: (-float(pl.get(v, 0.0)), VARIANTES.index(v)))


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


def retocar(img, marcado, variante="lados"):
    """img: foto já sem a logo; marcado: bool (onde a pessoa disse que está diferente)."""
    t = time.time()
    B = cv2.dilate(marcado.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    if variante == "entorno":
        out = cv2.inpaint(img, B.astype(np.uint8) * 255, 4, cv2.INPAINT_TELEA)
        return out, dict(variante=variante, segundos=round(time.time() - t, 2))
    esb = CE.esboco(img)
    angs = [f["angulo"] for f in esb["familias"][:3] if f["linhas"] >= 2]
    ys, xs = np.nonzero(B)
    L = int(min(160, max(20, 1.5 * max(ys.max() - ys.min(), xs.max() - xs.min()) + 4))) if len(ys) else 20
    RC.CONF_RC["translada"] = variante == "lados"
    try:
        out, A = RC.preencher_direcional(img, B, angs, L=L)
    finally:
        RC.CONF_RC["translada"] = True
    return out, dict(variante=variante, angulos_cena=[round(a, 1) for a in angs], segundos=round(time.time() - t, 2))
