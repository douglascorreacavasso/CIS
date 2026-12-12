# -*- coding: utf-8 -*-
"""(15/11) REDE DAS CÓPIAS: marca d'água em mosaico (a mesma logo repetida pela foto toda, em fileiras) é quase
sempre posta numa GRADE regular: cada cópia está em  p0 + i·v1 + j·v2  (i, j inteiros). O carimbo acha as cópias
mais fortes; as mais apagadas (fundo claro, borda cortada, atrás de pessoa) ficavam para trás.

Aqui: com as cópias achadas, mede os dois passos da grade (v1, v2) pelas diferenças entre elas, prevê onde estão
TODAS as outras (inclusive cortadas na borda) e confere cada lugar previsto com a mesma "prova da camada" do carimbo
(marca dentro do desenho, nada no anel). Lugar previsto que não passa na prova não entra.
Medido na foto real da escadaria (sessão 20261113_142507): ver o relatório 15NOV_cis_ajustes.
"""
import numpy as np

import carimbo as CB


def _base(pts, tol=4.0):
    """Dois vetores da grade a partir das diferenças entre as cópias (as mais repetidas e curtas)."""
    d = []
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            v = pts[j] - pts[i]
            if v[1] < 0 or (v[1] == 0 and v[0] < 0):
                v = -v
            d.append(v)
    if not d:
        return None
    d = np.array(d, np.float32)
    # agrupa diferenças iguais (± tol px)
    grupos = []
    usado = np.zeros(len(d), bool)
    for k in np.argsort(np.hypot(d[:, 0], d[:, 1])):
        if usado[k]:
            continue
        perto = (np.abs(d[:, 0] - d[k, 0]) <= tol) & (np.abs(d[:, 1] - d[k, 1]) <= tol) & ~usado
        usado |= perto
        grupos.append((d[perto].mean(0), int(perto.sum())))
    grupos = [g for g in grupos if g[1] >= 2 and np.hypot(*g[0]) > 8]
    if not grupos:
        return None
    # v1: o mais curto entre os que se repetem bastante; v2: o mais curto não paralelo
    cmax = max(g[1] for g in grupos)
    fortes = [g for g in grupos if g[1] >= max(2, 0.3 * cmax)]
    fortes.sort(key=lambda g: np.hypot(*g[0]))
    v1 = fortes[0][0]
    v2 = None
    ids_fortes = {id(g) for g in fortes}
    for g, c in fortes[1:] + [g for g in grupos if id(g) not in ids_fortes]:
        cr = abs(v1[0] * g[1] - v1[1] * g[0])
        if cr > 0.35 * np.hypot(*v1) * np.hypot(*g):
            v2 = g
            break
    if v2 is None:
        return None
    return v1, v2


def ajustar_grade(pts):
    """(p0, v1, v2, índices, resíduo) por mínimos quadrados; None se as cópias não formam grade."""
    pts = np.asarray(pts, np.float32)
    if len(pts) < 4:
        return None
    b = _base(pts)
    if b is None:
        return None
    v1, v2 = b
    p0 = pts[0]
    B = np.stack([v1, v2], 1)
    ij = np.rint(np.linalg.solve(B, (pts - p0).T).T)
    for _ in range(3):
        X = np.concatenate([np.ones((len(pts), 1)), ij], 1)
        sol, *_ = np.linalg.lstsq(X, pts, rcond=None)
        p0, v1, v2 = sol[0], sol[1], sol[2]
        B = np.stack([v1, v2], 1)
        ij = np.rint(np.linalg.solve(B, (pts - p0).T).T)
    res = np.hypot(*(pts - (p0 + ij @ np.stack([v1, v2]))).T)
    bons = res <= 6
    if bons.sum() < max(4, 0.6 * len(pts)):
        return None
    return p0, v1, v2, ij, res


def completar(img, ac, prova_min=None, vis_min=0.3):
    """Acrescenta em ac['ach'] as cópias previstas pela grade que passam na prova. Devolve (ac, info)."""
    ach = ac.get("ach") or []
    info = dict(antes=len(ach), novas=0, grade=None)
    if len(ach) < 4:
        return ac, info
    pts = np.array([[a["x"], a["y"]] for a in ach], np.float32)
    g = ajustar_grade(pts)
    if g is None:
        return ac, info
    p0, v1, v2, ij, res = g
    T, r, clara = ac["T"], ac["r"], ac["clara"]
    th, tw = T.shape
    H, W = img.shape[:2]
    esb = ac.get("esboco") or {}
    direcoes = [(f["angulo"], max(2.5 * 0.05 * min(H, W), 0.12 * max(H, W))) for f in esb.get("familias", [])[:2] if f.get("linhas", 0) >= 2]
    A = CB.mapa(img, r, clara, direcoes)
    lim = CB._limiar(T)
    forma = (T > lim).astype(np.uint8)
    pmin = CB.CONF["prova"] * 0.75 if prova_min is None else prova_min
    # todos os (i, j) cuja caixa encosta na foto
    cantos = np.array([[-tw, -th], [W, -th], [-tw, H], [W, H]], np.float32)
    B = np.stack([v1, v2], 1)
    cij = np.linalg.solve(B, (cantos - p0).T).T
    i0, i1 = int(np.floor(cij[:, 0].min())) - 1, int(np.ceil(cij[:, 0].max())) + 1
    j0, j1 = int(np.floor(cij[:, 1].min())) - 1, int(np.ceil(cij[:, 1].max())) + 1
    ja = {(int(a), int(b)) for a, b in ij}
    novas = []
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            if (i, j) in ja:
                continue
            x, y = p0 + i * v1 + j * v2
            x, y = int(round(x)), int(round(y))
            if x + tw <= 0 or y + th <= 0 or x >= W or y >= H:
                continue
            a = CB._alinhar_fino(A, T, dict(x=x, y=y, nota=0.0, prova=0.0, visivel=0.0), raio=3)
            if abs(a["x"] - x) > 3 or abs(a["y"] - y) > 3:
                a = dict(a, x=x, y=y)
            pr, vis = CB._prova(A, forma, a["x"], a["y"])
            if vis >= vis_min and pr >= pmin:
                novas.append(dict(x=int(a["x"]), y=int(a["y"]), nota=0.0, prova=round(pr, 3), visivel=round(vis, 2), rede=True))
    ac = dict(ac, ach=ach + novas)
    info.update(novas=len(novas), grade=dict(v1=[round(float(q), 1) for q in v1], v2=[round(float(q), 1) for q in v2],
                                             p0=[round(float(q), 1) for q in p0], residuo=round(float(np.median(res)), 2)))
    return ac, info


def de_novo(img, J, ac, M_feito, voltas=3, sobrepor=0.15):
    """(15/11) "Usar o 1 de novo sobre o resultado": depois de tirar as cópias achadas, procura o MESMO carimbo de
    novo na foto já limpa. As cópias fortes sumiram, então as fracas (fundo claro, cortadas) passam a se destacar e
    entram na régua. Para quando não aparece cópia nova. Medido na escadaria real: 25 cópias na 1ª passada,
    +14 na 2ª, 0 na 3ª. Devolve (J, máscara total, cópias novas)."""
    T = ac["T"]
    lim = CB._limiar(T)
    forma = (T > lim).astype(np.uint8)
    th, tw = T.shape
    Mtot = M_feito.copy()
    novas_tot = []
    for _ in range(voltas):
        A = CB.mapa(np.clip(J, 0, 255).astype(np.uint8), ac["r"], ac["clara"])
        ach = CB.procurar(A, T, forma)
        novas = []
        for a in ach:
            x0, y0 = max(0, a["x"]), max(0, a["y"])
            caixa = Mtot[y0:a["y"] + th, x0:a["x"] + tw]
            if caixa.size and (caixa > 0).mean() < sobrepor:
                novas.append(dict(a, de_novo=True))
        if not novas:
            break
        J, inf = CB.tirar(np.clip(J, 0, 255).astype(np.uint8), dict(ac, ach=novas))
        Mtot |= inf["mascara"]
        novas_tot += novas
    return J, Mtot, novas_tot
