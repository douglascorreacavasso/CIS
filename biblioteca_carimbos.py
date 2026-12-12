# -*- coding: utf-8 -*-
"""(13/11, Douglas) BIBLIOTECA DE CARIMBOS: toda logo que vira carimbo fica guardada (aprendizado/carimbos/).
Antes de fazer um carimbo novo, o programa procura na foto os carimbos que já conhece (em vários tamanhos) e pergunta
"esta logo é igual a esta? Sim ou não". Sim = usa o carimbo guardado (pula o desenho). Não = faz o carimbo novo."""
import json
import os
import time

import cv2
import numpy as np

import carimbo as CB
import cena as CE

RAIZ = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(RAIZ, "aprendizado", "carimbos")
ESCALAS = (0.6, 0.75, 0.9, 1.0, 1.15, 1.35, 1.6)


def _indice():
    try:
        return json.load(open(os.path.join(PASTA, "indice.json"), encoding="utf-8"))
    except Exception:
        return dict(itens=[])


def _gravar_indice(d):
    os.makedirs(PASTA, exist_ok=True)
    a = os.path.join(PASTA, "indice.json")
    with open(a + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(a + ".tmp", a)


def lista():
    return _indice()["itens"]


def _carregar(i):
    d = np.load(os.path.join(PASTA, i + ".npz"))
    return d["T"].astype(np.float32), int(d["r"]), bool(d["clara"])


def _parecido(T1, T2):
    """Mesma logo? (formas no mesmo tamanho, correlação)."""
    a = cv2.resize(T1, (96, max(8, int(96 * T1.shape[0] / T1.shape[1]))))
    b = cv2.resize(T2, (a.shape[1], a.shape[0]))
    a = a - a.mean(); b = b - b.mean()
    return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))


def guardar(ac, nome=""):
    """Guarda o carimbo. Se já existe um igual, só conta mais um uso (não duplica)."""
    d = _indice()
    T = ac["T"]
    for it in d["itens"]:
        try:
            T2, _, cl2 = _carregar(it["id"])
        except Exception:
            continue
        if cl2 == bool(ac["clara"]) and abs(np.log((T.shape[1] / T.shape[0]) / (T2.shape[1] / T2.shape[0]))) < 0.25 and _parecido(T, T2) > 0.8:
            it["usos"] = int(it.get("usos", 1)) + 1
            it["ultimo"] = time.strftime("%Y-%m-%d %H:%M")
            _gravar_indice(d)
            return dict(id=it["id"], novo=False, usos=it["usos"])
    os.makedirs(PASTA, exist_ok=True)
    i = time.strftime("c%Y%m%d_%H%M%S")
    np.savez_compressed(os.path.join(PASTA, i + ".npz"), T=T, r=int(ac["r"]), clara=bool(ac["clara"]))
    cv2.imwrite(os.path.join(PASTA, i + ".png"), CB.figura_carimbo(T))
    d["itens"].append(dict(id=i, nome=nome or "logo %d" % (len(d["itens"]) + 1), tamanho=[int(T.shape[1]), int(T.shape[0])],
                           clara=bool(ac["clara"]), usos=1, criado=time.strftime("%Y-%m-%d %H:%M")))
    _gravar_indice(d)
    return dict(id=i, novo=True, usos=1)


def _achar_com(im, T, r, clara, esb=None):
    """Procura o carimbo guardado na foto em vários tamanhos. Devolve (escala, cópias, nota)."""
    H, W = im.shape[:2]
    esb = esb or CE.esboco(im)
    direcoes = [(f["angulo"], 0.12 * max(H, W)) for f in esb["familias"][:2] if f["linhas"] >= 2]
    A = CB.mapa(im, r, clara, direcoes)
    melhor = (0.0, None, [], 0.0)
    for e in ESCALAS:
        Te = cv2.resize(T, None, fx=e, fy=e, interpolation=cv2.INTER_AREA if e < 1 else cv2.INTER_LINEAR)
        if Te.shape[0] < 6 or Te.shape[1] < 6 or Te.shape[0] > H * 1.2 or Te.shape[1] > W * 1.2:
            continue
        lim = CB._limiar(Te[Te > 0]) if (Te > 0).any() else 0.1
        forma = (Te > lim).astype(np.uint8)
        ach = CB.procurar(A, Te, forma)
        nota = sum(a["prova"] * min(1.0, a["visivel"]) for a in ach)
        if nota > melhor[3]:
            melhor = (e, Te, ach, nota)
    return melhor, esb


def procurar(im, minimo=0.6):
    """Quais carimbos guardados aparecem nesta foto. [dict(id, nome, copias, escala, nota, figura)]."""
    out = []
    esb = None
    for it in lista():
        try:
            T, r, clara = _carregar(it["id"])
        except Exception:
            continue
        (e, Te, ach, nota), esb = _achar_com(im, T, r, clara, esb)
        if ach and nota >= minimo:
            out.append(dict(id=it["id"], nome=it.get("nome"), copias=len(ach), escala=e, nota=round(nota, 2), usos=it.get("usos", 1),
                            figura=CB.figura_carimbo(T)))
    out.sort(key=lambda a: -a["nota"])
    return out[:4]


def usar(im, i):
    """A pessoa disse "sim, é esta": monta o 'achado' (como o CB.achar) com o carimbo guardado."""
    try:
        T, r, clara = _carregar(i)
    except Exception:
        return dict(erro="carimbo %s não está na biblioteca" % i)
    (e, Te, ach, nota), esb = _achar_com(im, T, r, clara)
    if not ach:
        return dict(erro="não achei essa logo nesta foto")
    re_ = max(3, int(round(r * e)))
    # o carimbo guardado é refinado nesta foto (mediana das cópias daqui), mantendo o desenho
    try:
        A = CB.mapa(im, re_, clara)
        med, n = CB.refazer_pela_mediana(A, ach, Te.shape[0], Te.shape[1])
        if med is not None:
            med = np.nan_to_num(med)
            f = Te > 0
            if f.any() and med[f].mean() > 0.3 * Te[f].mean():
                Te = np.where(f, 0.5 * Te + 0.5 * med, 0).astype(np.float32)
    except Exception:
        pass
    return dict(T=Te.astype(np.float32), ach=ach, r=re_, clara=clara, W_cor=None, esboco=esb, pinceladas=[], mediana_de=0)
