"""Menus declarados no DOM: somente rótulos e destinos navegáveis validados."""
from urllib.parse import urlsplit


def destino(v):
    if not isinstance(v,str) or len(v)>2048 or any(ord(c)<32 for c in v):
        return None
    v=v.strip()
    if not v or "\\" in v or any(c.isspace() for c in v):
        return None
    try:
        u=urlsplit(v)
        if u.scheme in ("http","https") and u.hostname and not u.username and not u.password:
            return v
    except ValueError:
        pass
    return None


def itens(raw):
    if not isinstance(raw,list):
        return []
    out=[]
    for q in raw[:40]:
        if not isinstance(q,dict):
            continue
        texto=str(q.get("texto") or "").strip()[:120]
        if not texto:
            continue
        out.append({"texto":texto,"href":destino(q.get("href")),
                    "desativado":bool(q.get("desativado"))})
    return out


def configuracao(elementos):
    out={}
    for e in elementos:
        if (not e.get("do_site") or e.get("ignorar") or e.get("tipo")!="botao"
                or e.get("link_pagina") or e.get("acao") or e.get("desativado_site")
                or not e.get("id")):
            continue
        menu=itens(e.get("menu_site"))
        if menu:
            out[str(e["id"])]=menu
    return out
