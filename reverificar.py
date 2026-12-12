# -*- coding: utf-8 -*-
"""(17/11, doug: "sistemas em cadeia de reverificação e reajuste"; "o CIS tem que OLHAR o próprio resultado, como o
OTA") REVERIFICAÇÃO: depois de gerar, o CIS fotografa o próprio site, compara região por região com a imagem e, onde
um item que ELE inventou (não marcado por você) deixa o site muito diferente da imagem, tira esse item e gera de novo.
Só fica o que sobe: se a diferença geral não cair, volta como estava. Até 2 voltas.

Itens que ele pode tirar sozinho: esfera, vento, nuvem, partícula, estrela, trajetória/órbita, galáxia (os efeitos que
apareciam do nada: "botão gigante", raio no pôr do sol, vento que não existe). Botão, texto, campo e o que você marcou
nunca são tirados aqui.
"""
import time

import cv2
import numpy as np

SUSPEITOS = ("esfera", "vento", "nuvem", "particula", "estrela", "trajetoria", "orbita", "galaxia", "nuvem_gerada")


def _foto(pasta, base_url):
    import avaliar as AV
    an, orig, site = AV.fotografar_pasta(pasta, base_url, extra="&rv=%d" % int(time.time() * 1000))
    if orig is None or site is None:
        return None, None
    f = 640.0 / max(orig.shape[:2])
    if f < 1:
        orig = cv2.resize(orig, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        site = cv2.resize(site, (orig.shape[1], orig.shape[0]), interpolation=cv2.INTER_AREA)
    return orig, site


def _dif(orig, site):
    return np.abs(orig.astype(np.int16) - site.astype(np.int16)).mean(axis=2)


def _reg(D, caixa):
    H, W = D.shape
    x, y, w, h = caixa
    x0, y0, x1, y1 = int(max(0, x * W)), int(max(0, y * H)), int(min(W, (x + w) * W)), int(min(H, (y + h) * H))
    return float(D[y0:y1, x0:x1].mean()) if x1 > x0 + 1 and y1 > y0 + 1 else 0.0


def reverificar(pasta, base_url, analise, regerar, voltas=2, log=print):
    """regerar(): gera o site de novo com a análise atual. Devolve o relatório (o que tirou e quanto melhorou)."""
    rel = dict(voltas=[], tirados=[])
    orig, site = _foto(pasta, base_url)
    if orig is None:
        return dict(rel, erro="não consegui fotografar o site")
    D = _dif(orig, site)
    d0 = float(D.mean())
    rel["diferenca_inicial"] = round(d0, 2)
    for v in range(voltas):
        cands = []
        for e in analise.get("elementos") or []:
            if e.get("manual") or e.get("travado") or e.get("fixado") or e.get("ignorar") or e.get("editado") or e.get("tipo") not in SUSPEITOS or not e.get("caixa"):
                continue
            r = _reg(D, e["caixa"])
            if r > max(28.0, 1.8 * d0):
                cands.append((r, e))
        if not cands:
            break
        cands.sort(key=lambda q: -q[0])
        mexe = [e for _, e in cands[:6]]
        for e in mexe:
            e["ignorar"] = True
            e["revisao"] = "reverificação: o site ficou diferente da imagem aqui (%.0f de diferença); tirei" % _reg(D, e["caixa"])
        regerar()
        o2, s2 = _foto(pasta, base_url)
        if o2 is None:
            break
        D2 = _dif(o2, s2)
        d1 = float(D2.mean())
        ok = d1 < d0 - 0.3
        rel["voltas"].append(dict(tirou=[e["id"] for e in mexe], antes=round(d0, 2), depois=round(d1, 2), ficou=ok))
        log("reverificação volta %d: tirei %s, diferença %.1f → %.1f %s" % (v + 1, [e["id"] for e in mexe], d0, d1, "(fica)" if ok else "(volta como estava)"))
        if not ok:
            for e in mexe:
                e.pop("ignorar", None)
                e.pop("revisao", None)
            regerar()
            break
        rel["tirados"] += [e["id"] for e in mexe]
        D, d0 = D2, d1
    rel["diferenca_final"] = round(d0, 2)
    return rel
