# -*- coding: utf-8 -*-
"""MANUAL DE DIREÇÕES por imagem (10/11, pedido do Douglas): o que ele marca (✨ efeitos, movimento escolhido,
percursos, setas desenhadas, nuvens, objetos parados) fica gravado pela impressão digital da imagem e volta sozinho
quando a mesma imagem for aberta de novo. Arquivo: aprendizado\\direcoes\\<hash>.json"""
import os, json, time
import aprendiz_erros as AE

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado", "direcoes")
CAMPOS = ("movimento", "percursos", "velocidade", "efeito", "curva", "espessura", "cor_seta", "texto", "editado", "forma",
          "percurso_fase", "percurso_sumir", "percurso_reaparecer", "percurso_suavidade", "percurso_grupo", "manter_desenho",
          # (10/11) percurso como item separado + esferas vinculadas + marcação "detecte a esfera aqui"
          "percurso_id", "pontos", "fechado", "tempo_volta", "ocultos", "suavidade",
          "criar_se_nao_achar", "aparencia", "sem_conferir", "marcado", "deteccao",
          "fxo", "raio", "estrela", "nuvem", "camada", "alcas", "contorno", "pl_fx", "galaxia", "precisao_recorte", "vento", "nitido", "planeta", "tracos", "link_pagina", "travado")    # efeitos de objeto (web/fx_objeto.js) e raio detalhado de cada nuvem


def _iou(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    u = a[2] * a[3] + b[2] * b[3] - ix * iy
    return ix * iy / u if u > 0 else 0.0


def _eh_direcao(e):
    return e.get("tipo") in ("efeito", "nuvem", "manter", "intocado", "estrela", "nuvem_gerada", "galaxia", "nitido", "vento") or (e.get("tipo") == "seta" and e.get("curva")) or \
        (e.get("movimento") or "auto") != "auto" or bool(e.get("percursos")) or \
        e.get("tipo") == "percurso" or bool(e.get("percurso_id")) or bool(e.get("fxo")) or bool(e.get("raio")) or (e.get("aparencia") or "auto") != "auto"


def gravar(img, elementos):
    """Guarda só as direções (não a análise inteira). Devolve quantas."""
    dirs = []
    for e in elementos or []:
        if e.get("ignorar") or not _eh_direcao(e):
            continue
        d = dict(id=e.get("id"), tipo=e.get("tipo"), caixa=e.get("caixa"), manual=bool(e.get("manual")))
        for k in CAMPOS:
            if e.get(k) not in (None, "", []):
                d[k] = e[k]
        for k in ("cx", "cy", "r"):
            if e.get(k) is not None and e.get("manual"):
                d[k] = e[k]
        dirs.append(d)
    os.makedirs(PASTA, exist_ok=True)
    arq = os.path.join(PASTA, AE.hash_imagem(img) + ".json")
    if dirs:
        json.dump(dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), direcoes=dirs), open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elif os.path.exists(arq):
        os.replace(arq, arq + ".vazio")      # apagou tudo: guarda o anterior sem usar (não apaga de vez)
    return len(dirs)


def aplicar(img, elementos):
    """Na análise nova da MESMA imagem: as marcações manuais voltam; as direções de objetos achados pelo detector
    vão para o elemento de caixa mais parecida (IoU ≥ 0,5). Devolve quantas foram aplicadas."""
    arq = os.path.join(PASTA, AE.hash_imagem(img) + ".json")
    if not os.path.exists(arq):
        return 0
    try:
        dirs = json.load(open(arq, encoding="utf-8")).get("direcoes") or []
    except Exception:
        return 0
    n = 0
    ids = {e.get("id") for e in elementos}
    for d in dirs:
        if d.get("manual") or d.get("tipo") == "efeito":
            novo = dict(d)
            if novo.get("id") in ids:
                novo["id"] = "m%d" % (len([e for e in elementos if str(e.get("id", "")).startswith("m")]) + 1)
            novo["manual"] = True; novo["do_manual"] = True
            elementos.append(novo); ids.add(novo["id"]); n += 1
            continue
        alvo = max(elementos, key=lambda e: _iou(e.get("caixa") or [0, 0, 0, 0], d.get("caixa") or [0, 0, 0, 0]), default=None)
        if alvo is not None and _iou(alvo.get("caixa") or [0, 0, 0, 0], d.get("caixa") or [0, 0, 0, 0]) >= 0.5:
            for k in ("movimento", "percursos", "velocidade", "percurso_fase", "percurso_sumir", "percurso_reaparecer",
                      "percurso_suavidade", "percurso_grupo", "manter_desenho", "percurso_id", "aparencia", "fxo", "raio"):
                if k in d:
                    alvo[k] = d[k]
            alvo["do_manual"] = True; n += 1
    return n
