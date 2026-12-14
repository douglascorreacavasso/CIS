"""Estrutura visual provável; não altera a geometria ou inventa eventos do original."""
import math
from interface_modern import tipo_input

CONTAINERS = {"painel", "cartao", "info", "area"}
CONTROLES = {"botao", "botao_icone", "campo", "chave", "deslizante", "checkbox", "radio"}


def _box(el):
    try:
        x, y, w, h = map(float, el["caixa"])
        if not all(math.isfinite(v) for v in (x, y, w, h)) or w <= 0 or h <= 0:
            return None
        x1, y1 = min(1., x+w), min(1., y+h)
        x, y = max(0., x), max(0., y)
        return (x, y, x1, y1) if x1 > x and y1 > y else None
    except (KeyError, TypeError, ValueError):
        return None


def _area(b):
    return (b[2]-b[0])*(b[3]-b[1])


def _cobre(p, b):
    return (max(0., min(p[2], b[2])-max(p[0], b[0])) *
            max(0., min(p[3], b[3])-max(p[1], b[1]))) / _area(b)


def _papel(e):
    t = e.get("tipo")
    if t == "campo":
        return "campo:" + tipo_input(e)
    if t == "botao":
        return "navegacao" if e.get("link_menu") or e.get("link") or e.get("link_pagina") else "acao"
    if t in CONTAINERS:
        return "container"
    if t in CONTROLES:
        return "controle"
    return t or "outro"


def _sugestao(e):
    t = e.get("tipo")
    if t == "campo":
        return "foco_visivel"
    if t == "botao":
        return "sublinhado" if e.get("link_menu") else "realce_suave"
    if t in ("chave", "deslizante", "checkbox", "radio"):
        return "estado_visual"
    if t == "botao_icone":
        return "realce_icone"
    if t == "cartao" and e.get("acao") == "ampliar":
        return "zoom_interno"
    return None


def _formularios_sem_borda(nodes, grupos):
    """Agrupa controles alinhados, com intervalos coerentes e ação próxima.
    Não inventa uma caixa visual, não muda pais e não gera um <form>."""
    usados = {id_ for g in grupos for id_ in g["campos"]}
    campos = [n for n in nodes if n["tipo"] == "campo" and n["id"] not in usados
              and n["caixa"][2] >= .12 and .01 <= n["caixa"][3] <= .15]
    campos.sort(key=lambda n:(n["caixa"][1],n["caixa"][0],n["id"]))
    botoes = [n for n in nodes if n["tipo"]=="botao" and n["papel"]=="acao"]
    achados = []
    for a in campos:
        if a["id"] in usados:
            continue
        seq = [a]
        x,y,w,h = a["caixa"]
        for b in campos:
            if b["id"] in usados or b["id"]==a["id"] or b["pai"] != a["pai"]:
                continue
            bx,by,bw,bh = b["caixa"]
            _,py,_,ph = seq[-1]["caixa"]
            gap = by-py-ph
            if not (-.0001 <= gap <= max(.04,1.5*ph) and abs(bx-x)<=.025
                    and .8<=bw/w<=1.25 and .65<=bh/h<=1.5):
                continue
            seq.append(b)
        if len(seq)<2:
            continue
        _,ly,_,lh = seq[-1]["caixa"]
        acoes = []
        for c in botoes:
            if c["pai"]!=a["pai"]:
                continue
            cx,cy,cw,ch = c["caixa"]
            if -.0001<=cy-ly-lh<=max(.04,1.5*lh) and cx>=x-.025 and cx+cw<=x+w+.025:
                acoes.append(c)
        # Sem botão próximo, não separar campos de tabelas ou filtros como formulário.
        if not acoes:
            continue
        acao=min(acoes,key=lambda c:(c["caixa"][1],c["caixa"][0],c["id"]))
        ids=[n["id"] for n in seq]
        usados.update(ids)
        achados.append({"container":None,"campos":ids,"acoes":[acao["id"]],
                       "origem":"alinhamento_sem_borda","pai_comum":a["pai"]})
    return achados


def estrutura(elementos):
    """Árvore acíclica: pai é o menor container estritamente maior e quase
    inteiramente envolvente. Sobreposição simples nunca significa parentesco.
    As sugestões não substituem efeitos configurados nem inferem código."""
    rows, ids = [], set()
    for e in elementos:
        if e.get("ignorar") or not e.get("id") or str(e["id"]) in ids:
            continue
        b = _box(e)
        if not b:
            continue
        ids.add(str(e["id"]))
        rows.append((e, b))
    # Limite explícito para páginas muito grandes, sem afetar a geração do site.
    total = len(rows)
    rows = rows[:2000]
    pais = [(e, b) for e,b in rows if e.get("tipo") in CONTAINERS]
    nodes = []
    for e,b in rows:
        candidatos = [(p,pb) for p,pb in pais
                      if _area(pb) >= 1.25*_area(b) and _cobre(pb,b) >= .95
                      and pb[0] <= (b[0]+b[2])/2 <= pb[2]
                      and pb[1] <= (b[1]+b[3])/2 <= pb[3]]
        pai = min(candidatos, key=lambda q: (_area(q[1]), str(q[0]["id"])), default=None)
        n = {"id": str(e["id"]), "pai": str(pai[0]["id"]) if pai else None,
             "tipo": e.get("tipo"), "papel": _papel(e), "texto": str(e.get("texto") or "")[:100],
             "origem": "dom" if e.get("do_site") else "manual" if e.get("manual") else "imagem",
             "caixa": [round(v,5) for v in (b[0],b[1],b[2]-b[0],b[3]-b[1])]}
        sug = _sugestao(e)
        if sug and not any(e.get(k) for k in ("manual", "fixado", "travado", "efeito", "efeitos", "efeito_aprendido")):
            n["efeito_sugerido"] = sug
        nodes.append(n)
    # Grupos de formulário: apenas containers ou faixas com 2+ campos.
    grupos = []
    for p,pb in pais:
        filhos = [n for n in nodes if n["pai"] == str(p["id"])]
        campos = [n["id"] for n in filhos if n["tipo"] == "campo"]
        if len(campos) >= 2 or (campos and p.get("do_site") and p.get("texto") == "formulário"):
            grupos.append({"container": str(p["id"]), "campos": campos,
                           "acoes": [n["id"] for n in filhos if n["tipo"] == "botao"],
                           "origem": "dom" if p.get("do_site") and p.get("texto") == "formulário" else "geometria"})
    grupos.extend(_formularios_sem_borda(nodes, grupos))
    nodes.sort(key=lambda n: (n["caixa"][1], n["caixa"][0], n["id"]))
    return {"versao": 1, "nos": nodes, "formularios": grupos, "total": total,
            "truncado": total > len(nodes), "natureza": "hipotese_espacial"}
