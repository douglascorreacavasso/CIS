# -*- coding: utf-8 -*-
"""
Aprendizado com as correções do usuário (local, sem modelo externo).

Cada correção vira um exemplo: as medidas do objeto na imagem (tamanho, forma, cor, brilho da borda,
brilho que vaza, miolo) + o que o usuário disse que ele é (tipo, ignorar, movimento).
Na próxima análise, cada objeto achado (e cada esfera candidata que foi descartada) é comparado com os
exemplos guardados: se for muito parecido com um exemplo corrigido, recebe o tipo/movimento corrigido.
Arquivo: aprendizado\\exemplos.jsonl (uma linha por exemplo).
"""
import os, json, math, time
import numpy as np
import cv2

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado")
ARQ = os.path.join(PASTA, "exemplos.jsonl")
LIMIAR = 0.55          # distância máxima para valer o exemplo
_cache = {"mtime": None, "ex": []}


def caracteristicas(img, el):
    """Vetor de medidas de um elemento (coordenadas normalizadas 0..1)."""
    H, W = img.shape[:2]
    x, y, w, h = el["caixa"]
    x0, y0 = int(max(0, x * W)), int(max(0, y * H))
    x1, y1 = int(min(W, (x + w) * W)), int(min(H, (y + h) * H))
    if x1 - x0 < 3 or y1 - y0 < 3:
        return None
    rec = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float32)
    hh = hsv[:, 0] * (2 * math.pi / 180)
    s, v = hsv[:, 1] / 255, hsv[:, 2] / 255
    peso = s * v + 1e-3
    hx, hy = float((np.cos(hh) * peso).sum() / peso.sum()), float((np.sin(hh) * peso).sum() / peso.sum())
    # borda x miolo
    t = max(1, int(0.12 * min(rec.shape[:2])))
    V = rec.max(axis=2).astype(np.float32) / 255
    borda = np.concatenate([V[:t].ravel(), V[-t:].ravel(), V[:, :t].ravel(), V[:, -t:].ravel()])
    miolo = V[t:-t, t:-t] if V.shape[0] > 2 * t and V.shape[1] > 2 * t else V
    # brilho que vaza
    p = max(2, int(0.3 * (y1 - y0)))
    fora = img[max(0, y0 - p):min(H, y1 + p), max(0, x0 - p):min(W, x1 + p)].max(axis=2).astype(np.float32) / 255
    return [
        math.log(max(1e-4, w)) / 3, math.log(max(1e-4, h)) / 3, math.log(max(0.05, w * W / max(1e-6, h * H))) / 1.5,
        hx, hy, float(s.mean()), float(v.mean()), float(np.percentile(borda, 85)), float(np.median(miolo)),
        float(fora.mean() - V.mean()), float(np.std(V)),
    ]


def _carregar():
    if not os.path.isfile(ARQ):
        return []
    mt = os.path.getmtime(ARQ)
    if _cache["mtime"] != mt:
        ex = []
        with open(ARQ, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    ex.append(json.loads(ln))
                except Exception:
                    pass
        _cache.update(mtime=mt, ex=ex)
    return _cache["ex"]


def total():
    ex = _carregar()
    return dict(exemplos=len(ex), corrigidos=sum(1 for e in ex if e.get("corrigido")))


def esquecer():
    if os.path.isfile(ARQ):
        os.replace(ARQ, ARQ + ".apagado_%d" % int(time.time()))
    _cache.update(mtime=None, ex=[])


def registrar(img, originais, finais, imagem_nome=""):
    """Compara o que o detector achou (originais) com a versão corrigida pelo usuário (finais)."""
    os.makedirs(PASTA, exist_ok=True)
    orig = {e["id"]: e for e in originais}
    novos = []
    houve_correcao = False
    for e in finais:
        if e.get("tipo") in ("efeito", "percurso", "estrela", "nuvem_gerada", "galaxia", "nitido", "vento") or e.get("ignorado_em_massa") or e.get("nao_achada"):
            continue          # ✨ direção e "ignorar tudo" (escolha do usuário para esta imagem) não ensinam o detector          # direção (✨ efeito) não é um tipo de objeto da imagem: vai para o manual (direcoes.py), não para o detector
        o = orig.get(e["id"])
        rotulo = "ignorar" if e.get("ignorar") else e["tipo"]
        mudou_tipo = o is None or o["tipo"] != e["tipo"] or bool(e.get("ignorar")) != bool(o.get("ignorar"))
        mudou_area = o is not None and any(abs(a - b) > 0.01 for a, b in zip(o["caixa"], e["caixa"]))
        mov = e.get("movimento") if e.get("movimento") not in (None, "", "auto") else None
        corrigido = mudou_tipo or mudou_area or bool(mov) or bool(e.get("percursos"))
        houve_correcao |= corrigido
        f = caracteristicas(img, e)
        if f is None:
            continue
        novos.append(dict(f=f, rotulo=rotulo, detectado=(o or {}).get("tipo", "nada"), movimento=mov,
                          corrigido=corrigido, manual=bool(e.get("manual")), imagem=imagem_nome, quando=time.strftime("%Y-%m-%d %H:%M")))
    # (12/11) o que a pessoa APAGOU (sumiu da lista) também ensina: parecido com isso = ignorar
    ids_f = {e.get("id") for e in finais}
    for o in originais:
        if o.get("id") in ids_f or o.get("tipo") in ("efeito", "percurso", "estrela", "nuvem_gerada", "galaxia", "nitido", "vento"):
            continue
        f = caracteristicas(img, o)
        if f is None:
            continue
        houve_correcao = True
        novos.append(dict(f=f, rotulo="ignorar", detectado=o.get("tipo", "nada"), movimento=None, corrigido=True, apagado=True,
                          manual=False, imagem=imagem_nome, quando=time.strftime("%Y-%m-%d %H:%M")))
    if not houve_correcao:
        return 0
    # guarda as correções e também o que foi confirmado (o usuário olhou e deixou como estava)
    with open(ARQ, "a", encoding="utf-8") as fh:
        for n in novos:
            fh.write(json.dumps(n, ensure_ascii=False) + "\n")
    return sum(1 for n in novos if n["corrigido"])


def _vizinho(f, ex):
    if not ex:
        return None, 9
    F = np.array([e["f"] for e in ex], np.float32)
    d = np.sqrt(((F - np.array(f, np.float32)) ** 2).sum(1))
    i = int(np.argmin(d))
    return ex[i], float(d[i])


def aplicar(img, elementos, rejeitados=None):
    """Usa os exemplos guardados para corrigir tipos/movimentos e recuperar esferas que faltaram."""
    ex = _carregar()
    if not ex:
        return 0
    mudancas = 0
    for el in elementos:
        if el.get("travado") or el.get("fixado"):        # (17/11, doug) fixado: o aprendizado não mexe
            continue
        f = caracteristicas(img, el)
        if f is None:
            continue
        viz, d = _vizinho(f, ex)
        if viz is None or d > LIMIAR:
            continue
        # só troca o TIPO quando a correção guardada foi de tipo (10/11: um exemplo corrigido só no movimento
        # transformava cartões da página 14 em "esfera" sem centro e o gerador quebrava)
        troca_tipo = viz.get("detectado", viz["rotulo"]) != viz["rotulo"]
        if viz["corrigido"] and troca_tipo and viz["rotulo"] != el["tipo"]:
            el["tipo_detectado"] = el["tipo"]
            if viz["rotulo"] == "ignorar":
                el["ignorar"] = True
            else:
                el["tipo"] = viz["rotulo"]
                if el["tipo"] in ("esfera", "particula", "planeta") and "cx" not in el:
                    x, y, w, h = el["caixa"]
                    el["cx"], el["cy"], el["r"] = x + w / 2, y + h / 2, w / 2
            el["aprendido"] = round(d, 2)
            mudancas += 1
        if viz.get("movimento") and viz["movimento"] != "percurso" and not el.get("movimento"):
            el["movimento"] = viz["movimento"]
            el["aprendido"] = round(d, 2)
            mudancas += 1
    for c in rejeitados or []:
        f = caracteristicas(img, c)
        if f is None:
            continue
        viz, d = _vizinho(f, [e for e in ex if e["rotulo"] == "esfera" and e["corrigido"]])
        if viz is not None and d <= LIMIAR * 0.8:
            if any(abs(c["cx"] - e.get("cx", -9)) < 0.5 * c["r"] and abs(c["cy"] - e.get("cy", -9)) < 0.5 * c["r"] * img.shape[1] / img.shape[0]
                   for e in elementos if e["tipo"] in ("esfera", "particula")):
                continue
            novo = dict(c, tipo="esfera", aprendido=round(d, 2))
            if viz.get("movimento"):
                novo["movimento"] = viz["movimento"]
            elementos.append(novo)
            mudancas += 1
    return mudancas
