# -*- coding: utf-8 -*-
"""(17/11, doug: "as nuvens, os planetas, a galáxia são os mesmos da tela inicial e nenhum efeito de lá foi
reproduzido — erro gravíssimo") HERDAR EFEITOS DE OUTRA TELA.

Quando uma imagem nova tem os MESMOS objetos de uma tela que você já configurou (mesma nuvem, mesmo planeta, mesma
galáxia, mesmas estrelas), o CIS acha cada um deles na imagem nova e copia a configuração que você fez lá (efeito,
movimento, luz do planeta, pulso da estrela, raios da nuvem...). Nada de modelo de fora:
  1) acha as telas parecidas pelos pontos-chave (ORB) — só telas que você configurou (5 ou mais itens marcados);
  2) cada objeto configurado de lá é procurado na imagem nova (comparação de recorte em várias escalas);
  3) só entra o que bate forte (correlação >= 0,78) e não está já marcado; fica anotado "herdado de <tela>:<id>".
Você pode tirar qualquer um no editor (🚫); o que você fixar (🔒) não é mexido.
"""
import glob
import json
import os
import pickle
import time

import cv2
import numpy as np

from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(RAIZ, "aprendizado", "herdar_cache.pkl")
TIPOS = ("nuvem", "planeta", "galaxia", "estrela", "esfera", "vento", "efeito", "particula")
NAO_COPIA = {"id", "caixa", "cx", "cy", "r", "deteccao", "nao_achada", "sig", "marcado", "percurso_id", "percurso_fase", "contorno",
             "tracos", "pontos", "recorte_info", "apagado_com", "oclusao", "revisao", "_copia", "_parada", "editado_area", "v3"}
LARG = 640.0


def _entrada(pasta):
    for f in sorted(os.listdir(pasta)):
        if f.startswith("entrada") and f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            return os.path.join(pasta, f)
    return None


def _reduz(img):
    f = LARG / img.shape[1]
    return cv2.resize(img, (int(LARG), max(8, int(img.shape[0] * f))), interpolation=cv2.INTER_AREA), f


def _configurados(an):
    out = []
    for e in an.get("elementos") or []:
        if e.get("ignorar") or not e.get("caixa"):
            continue
        # (17/11) o que já veio herdado/copiado de outra tela NÃO serve de modelo: só o que você configurou de verdade
        # (senão uma tela herda da outra, que herdou de outra... e espalha nuvem/planeta onde não tem)
        if e.get("herdado_de") or e.get("versao_de") or e.get("sugestao"):
            continue
        tp = e.get("tipo")
        conf = e.get("manual") or e.get("editado") or e.get("fxo") or e.get("pl_fx") or e.get("estrela") or e.get("galaxia") or e.get("nuvem")
        if tp in TIPOS and conf and not (tp == "esfera" and e.get("percurso_id")) and not (tp == "vento" and e.get("movimento") == "percurso"):
            out.append(e)
    return out


def _telas(log=print):
    """telas configuradas (5+ itens), com pontos ORB; cache por data do analise.json."""
    try:
        cache = pickle.load(open(CACHE, "rb"))
    except Exception:
        cache = {}
    orb = cv2.ORB_create(1500)
    novo = {}
    for d in glob.glob(os.path.join(SAIDAS, "2*")):
        a_ = os.path.join(d, "analise.json")
        if not os.path.isfile(a_):
            continue
        mt = os.path.getmtime(a_)
        c = cache.get(d)
        if c and c["mt"] == mt:
            novo[d] = c
            continue
        try:
            an = json.load(open(a_, encoding="utf-8"))
            an = an.get("analise", an)
        except Exception:
            continue
        conf = [e for e in an.get("elementos") or [] if e.get("manual") and not e.get("ignorar") and not e.get("herdado_de") and not e.get("versao_de")]
        ent = _entrada(d)
        if len(conf) < 5 or not ent:
            continue
        im = cv2.imread(ent)
        if im is None:
            continue
        pq, _ = _reduz(im)
        kp, des = orb.detectAndCompute(cv2.cvtColor(pq, cv2.COLOR_BGR2GRAY), None)
        novo[d] = dict(mt=mt, des=des, n=len(conf))
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        pickle.dump(novo, open(CACHE, "wb"))
    except Exception:
        pass
    return novo


def parecidas(img, minimo=60, maximo=2):
    """as telas configuradas mais parecidas com a imagem (pontos ORB que batem)."""
    pq, _ = _reduz(img)
    orb = cv2.ORB_create(1500)
    _, des = orb.detectAndCompute(cv2.cvtColor(pq, cv2.COLOR_BGR2GRAY), None)
    if des is None:
        return []
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    notas = []
    # a mesma imagem em várias versões: fica só a configuração mais nova de cada entrada igual
    for d, c in _telas().items():
        if c.get("des") is None:
            continue
        try:
            m = bf.knnMatch(des, c["des"], k=2)
        except Exception:
            continue
        bons = sum(1 for p in m if len(p) == 2 and p[0].distance < 0.75 * p[1].distance)
        if bons >= minimo:
            notas.append((bons, d))
    notas.sort(reverse=True)
    return [d for _, d in notas[:maximo]]


def _achar(img_g, ref_g, caixa_ref, escalas=(0.7, 0.85, 1.0, 1.15, 1.3, 1.5)):
    Hr, Wr = ref_g.shape
    x, y, w, h = caixa_ref
    x0, y0, x1, y1 = int(max(0, x * Wr)), int(max(0, y * Hr)), int(min(Wr, (x + w) * Wr)), int(min(Hr, (y + h) * Hr))
    tpl = ref_g[y0:y1, x0:x1]
    if tpl.size == 0 or min(tpl.shape) < 10 or float(tpl.std()) < 6:
        return None
    melhor = None
    for s in escalas:
        t = cv2.resize(tpl, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        if t.shape[0] >= img_g.shape[0] or t.shape[1] >= img_g.shape[1] or min(t.shape) < 8:
            continue
        r = cv2.matchTemplate(img_g, t, cv2.TM_CCOEFF_NORMED)
        _, v, _, loc = cv2.minMaxLoc(r)
        if melhor is None or v > melhor[0]:
            melhor = (v, loc, s, t.shape)
    if melhor is None:
        return None
    v, (lx, ly), s, (th, tw) = melhor
    H, W = img_g.shape
    # caixa nova: o pedaço visível achado, e a caixa inteira (pode sair da imagem) na mesma escala
    dx, dy = (x * Wr - x0) * s, (y * Hr - y0) * s
    return float(v), [(lx + dx) / W, (ly + dy) / H, w * Wr * s / W, h * Hr * s / H], s * (Wr / float(W))


def _iou(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / max(1e-9, a[2] * a[3] + b[2] * b[3] - i)


def _grande(e):
    return e["caixa"][2] * e["caixa"][3] >= 0.004


def _versao_mais_nova(dirs):
    """a mesma imagem configurada várias vezes: fica a versão mais nova."""
    import hashlib
    por = {}
    for d in dirs:
        ent = _entrada(d)
        if not ent:
            continue
        h = hashlib.sha1(open(ent, "rb").read()).hexdigest()
        if h not in por or os.path.getmtime(os.path.join(d, "analise.json")) > os.path.getmtime(os.path.join(por[h], "analise.json")):
            por[h] = d
    return list(por.values())


def herdar(img, elementos, avisos=None, minimo_corr=0.78, log=print):
    """acrescenta em `elementos` os objetos configurados das telas parecidas. Devolve quantos entraram.
    Tela parecida = 2 ou mais objetos GRANDES configurados dela (nuvem, planeta, galáxia...) achados na imagem nova
    com correlação >= 0,85 e no mesmo lugar (mesmo deslocamento). Objeto pequeno (estrela, bolinha) só entra se estiver
    onde o deslocamento das telas manda (senão a comparação acha outra estrela qualquer)."""
    avisos = avisos if avisos is not None else []
    if img is None:
        return 0
    pq, _ = _reduz(img)
    g = cv2.cvtColor(pq, cv2.COLOR_BGR2GRAY)
    n, k, usadas = 0, 0, []
    ja = [e for e in elementos if e.get("caixa") and not e.get("ignorar")]
    try:
        telas = _versao_mais_nova(list(_telas().keys()))
    except Exception as ex:
        avisos.append("Herdar efeitos: não consegui ler as telas configuradas (%s)" % ex)
        return 0
    for d in telas:
        try:
            an = json.load(open(os.path.join(d, "analise.json"), encoding="utf-8"))
            an = an.get("analise", an)
            ref = cv2.imread(_entrada(d))
        except Exception:
            continue
        if ref is None:
            continue
        rg = cv2.cvtColor(_reduz(ref)[0], cv2.COLOR_BGR2GRAY)
        conf = _configurados(an)
        achados = [(e, _achar(g, rg, e["caixa"])) for e in conf]
        fortes = [(e, a) for e, a in achados if a and _grande(e) and a[0] >= 0.85]
        # os fortes têm de concordar no deslocamento (um acerto falso não decide o modo)
        if len(fortes) >= 2:
            ds = np.array([[a[1][0] - e["caixa"][0], a[1][1] - e["caixa"][1]] for e, a in fortes])
            med = np.median(ds, axis=0)
            fortes = [f for f, dd in zip(fortes, ds) if abs(dd[0] - med[0]) < 0.03 and abs(dd[1] - med[1]) < 0.04]
        # (17/11, doug: "Como jogar" tem as MESMAS nuvens e planetas da inicial, mas redesenhados em outro lugar):
        # sem 2 objetos idênticos no mesmo lugar, vale "da mesma série" — 3 ou mais nuvens/planetas/galáxias parecidos
        # (>= 0,62) em qualquer lugar; aí cada um herda o efeito do parecido (só objetos grandes de cenário)
        serie = False
        if len(fortes) < 2:
            soltos = [(e, a) for e, a in achados if a and _grande(e) and a[0] >= 0.62 and e.get("tipo") in ("nuvem", "planeta", "galaxia", "efeito", "esfera")
                      and (e.get("tipo") != "esfera" or e.get("planeta") or "planeta" in str(e.get("texto") or "").lower())]
            if len(soltos) < 3:
                continue
            serie = True
            achados = soltos
            desl = np.zeros(2)
        else:
            desl = np.median([[a[1][0] - e["caixa"][0], a[1][1] - e["caixa"][1]] for e, a in fortes], axis=0)
        usadas.append(os.path.basename(d) + (" (mesma série)" if serie else ""))
        for e, a in achados:
            if not a:
                continue
            v, cx_, esc = a
            pequeno = not _grande(e) or e["caixa"][2] * rg.shape[1] < 24 or e["caixa"][3] * rg.shape[0] < 24
            no_lugar = abs(cx_[0] - e["caixa"][0] - desl[0]) < 0.03 and abs(cx_[1] - e["caixa"][1] - desl[1]) < 0.04
            if serie:
                if pequeno:
                    continue
                # cenário não fica dentro de quadro/botão da tela (um "planeta" achado dentro de um painel é engano)
                ccx, ccy = cx_[0] + cx_[2] / 2, cx_[1] + cx_[3] / 2
                if any(q.get("tipo") in ("painel", "cartao", "botao", "campo", "info", "botao_icone", "texto") and q.get("caixa") and not q.get("ignorar")
                       and q["caixa"][2] * q["caixa"][3] < 0.5 and q["caixa"][0] <= ccx <= q["caixa"][0] + q["caixa"][2]
                       and q["caixa"][1] <= ccy <= q["caixa"][1] + q["caixa"][3] for q in ja):
                    continue
            elif v < (0.86 if pequeno else minimo_corr) or (pequeno and not no_lugar) or (not pequeno and not no_lugar and v < 0.9):
                continue
            if any(_iou(cx_, q["caixa"]) > 0.5 and (q.get("tipo") == e.get("tipo") or q.get("manual") or q.get("travado")) for q in ja):
                continue
            k += 1
            novo = {kk: json.loads(json.dumps(vv)) for kk, vv in e.items() if kk not in NAO_COPIA}
            novo.update(id="h%d" % k, caixa=[round(t, 5) for t in cx_], manual=True, editado=True,
                        herdado_de="%s:%s" % (os.path.basename(d), e.get("id")), herdado_corr=round(v, 3),
                        revisao="%s da tela %s (%s, %.0f%% igual): efeito copiado de lá" % ("parecido com o" if serie else "mesmo objeto", os.path.basename(d)[16:] or os.path.basename(d), e.get("id"), 100 * v))
            if e.get("cx") is not None:
                fx = (e["cx"] - e["caixa"][0]) / max(1e-9, e["caixa"][2])
                fy = (e["cy"] - e["caixa"][1]) / max(1e-9, e["caixa"][3])
                novo["cx"] = cx_[0] + fx * cx_[2]
                novo["cy"] = cx_[1] + fy * cx_[3]
                novo["r"] = float(e.get("r") or 0) * cx_[2] / max(1e-9, e["caixa"][2])
            if (novo.get("movimento") or "") == "percurso":
                novo["movimento"] = "auto"
            opr = json.load(open(os.path.join(d, "analise.json"), encoding="utf-8")).get("opcoes") or {} if e.get("tipo") == "nuvem" else {}
            if opr.get("relampagos"):
                novo["raios_da_tela"] = dict(opr.get("raios") or {}, de=os.path.basename(d))     # a tela de lá tinha raio nas nuvens
            elementos.append(novo)
            ja.append(novo)
            n += 1
    if n:
        avisos.append("Herdar efeitos: %d objeto(s) iguais aos de tela(s) já configurada(s) ganharam os mesmos efeitos (%s)." % (n, ", ".join(usadas)))
    return n


if __name__ == "__main__":
    import sys
    t = time.time()
    im = cv2.imread(sys.argv[1])
    els = []
    print(herdar(im, els), "herdados em %.1fs" % (time.time() - t))
    for e in els:
        print(e["id"], e["tipo"], e["herdado_de"], e["herdado_corr"], [round(v, 3) for v in e["caixa"]])
