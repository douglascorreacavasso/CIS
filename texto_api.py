# -*- coding: utf-8 -*-
"""(12/11, Douglas) Rotas da ferramenta de TEXTO e dos EFEITOS aprendidos (chamadas pelo servidor.py).

  /api/texto/letras    {id, caixa, sel?}            letras do texto + o que a seleção cobre (encaixada em letras inteiras)
  /api/texto/estilo    {id, caixa, texto}           estilo medido + fonte mais parecida
  /api/texto/previa    {id, caixa, antigo, novo}    imagem (recorte) com o texto reescrito no mesmo estilo
  /api/texto/aprender  {id, caixa, texto}           guarda a fórmula + as letras de verdade no banco de fontes
  /api/fontes          (GET)                        banco de fontes aprendidas
  /api/efeito/aprender {id, caixa, tipo, marcado}   simula cenários (e confere no navegador) até achar a receita CSS
  /api/efeitos         (GET)                        regras + exemplos de efeitos aprendidos
"""
import base64
import glob
import os
import threading

import cv2
import numpy as np

import analisador as A
import efeitos_aprender as EF
import fontes_cis as FC

_CACHE = {}
_TRAVA = threading.Lock()


def _img(pasta):
    ent = (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
    if not ent:
        raise ValueError("trabalho sem imagem")
    k = (ent, os.path.getmtime(ent))
    with _TRAVA:
        if k not in _CACHE:
            _CACHE.clear()
            _CACHE[k] = A.ler_imagem(ent)
        return _CACHE[k]


def _png(im):
    ok, b = cv2.imencode(".png", im)
    return "data:image/png;base64," + base64.b64encode(b.tobytes()).decode()


_PIL = {"estado": None}


def _instalar_pillow():
    """(13/11) Falta o Pillow (desenha as letras): instala sozinho, em segundo plano, no mesmo Python do CIS."""
    import subprocess
    import sys
    if _PIL["estado"] in ("instalando", "ok"):
        return

    def rodar():
        _PIL["estado"] = "instalando"
        try:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "Pillow"], capture_output=True, text=True, timeout=1800)
            if r.returncode != 0 and "externally-managed" in (r.stdout + r.stderr):
                subprocess.run([sys.executable, "-m", "pip", "install", "--user", "--break-system-packages", "Pillow"], capture_output=True, timeout=1800)
            import importlib
            importlib.invalidate_caches()
            import PIL  # noqa: F401
            _PIL["estado"] = "ok"
        except Exception:
            _PIL["estado"] = "falhou"
    threading.Thread(target=rodar, daemon=True).start()


def tratar(rota, d, pasta):
    try:
        return _tratar(rota, d, pasta)
    except ImportError as e:
        if "PIL" not in str(e):
            raise
        _instalar_pillow()
        msg = {"instalando": "falta o Pillow (biblioteca que desenha as letras): estou instalando sozinho agora, tente de novo em 1 minuto",
               "falhou": "falta o Pillow e não consegui instalar sozinho: rode o INSTALAR - Windows.bat"}.get(_PIL["estado"], "falta o Pillow: instalando")
        return dict(erro=msg, falta="Pillow")


def _tratar(rota, d, pasta):
    img = _img(pasta)
    H, W = img.shape[:2]
    if rota == "/api/texto/letras":
        esp = len([c for c in (d.get("texto") or "") if not c.isspace()]) or None
        L = FC.letras(img, d["caixa"], esp)
        r = dict(letras=[l["caixa"] for l in L["letras"]], base=L.get("base"))
        if d.get("sel"):
            r["cobertura"] = FC.cobertura(img, d["caixa"], d["sel"], esp)
        return r
    if rota == "/api/texto/estilo":
        e = FC.estilo(img, d["caixa"], d.get("texto") or "")
        if not e:
            return dict(erro="não achei letras nesta caixa")
        e["id"] = FC.assinatura(e)
        e["no_banco"] = e["id"] in FC.banco()["fontes"]
        return dict(estilo=e)
    if rota == "/api/texto/previa":
        est = d.get("estilo") or None
        out, info = FC.reescrever(img, d["caixa"], d.get("antigo") or "", d.get("novo") or "", est)
        x, y, w, h = [float(v) for v in info.get("caixa_final") or d["caixa"]]
        m = 0.02
        x0, y0 = max(0, int((x - m) * W)), max(0, int((y - m) * H))
        x1, y1 = min(W, int((x + w + m) * W) + 1), min(H, int((y + h + m) * H) + 1)
        return dict(png=_png(out[y0:y1, x0:x1]), recorte=[x0 / W, y0 / H, (x1 - x0) / W, (y1 - y0) / H], info=info)
    if rota == "/api/texto/aprender":
        r = FC.aprender(img, d["caixa"], d.get("texto") or "", origem=os.path.basename(pasta))
        return r or dict(erro="não achei letras nesta caixa")
    if rota == "/api/efeito/aprender":
        r = EF.aprender(img, d["caixa"], d.get("tipo") or "botao", origem=os.path.basename(pasta), marcado=bool(d.get("marcado")),
                        cenarios=int(d.get("cenarios") or 300), navegador_rodadas=int(d.get("rodadas") if d.get("rodadas") is not None else 3))
        return r
    raise ValueError("rota desconhecida")


def fontes():
    b = FC.banco()
    return dict(fontes=sorted(b["fontes"].values(), key=lambda f: -f.get("exemplos", 0)), historico=b.get("historico", [])[-30:],
                do_sistema=len(FC.fontes_do_sistema()))


def efeitos():
    import json
    try:
        d = json.load(open(EF.ARQ, encoding="utf-8"))
    except Exception:
        d = dict(itens=[], regras={})
    return dict(regras=d.get("regras", {}), itens=d.get("itens", [])[-40:], desconhecidos=sum(1 for i in d.get("itens", []) if i.get("desconhecido")))


TIPOS_EFEITO = ("botao", "botao_icone", "cartao", "lista", "painel", "campo")


def marcar_desconhecidos(img, elementos, maximo=12, cenarios=120):
    """Análise: confere os botões/listas/cartões com a simulação rápida (sem navegador). Os que nem o melhor cenário
    explica ganham efeito_desconhecido=True (aparecem marcados no editor) e a melhor receita achada."""
    n = 0
    for e in elementos:
        if n >= maximo:
            break
        if e.get("tipo") not in TIPOS_EFEITO or not e.get("caixa") or e.get("ignorar"):
            continue
        x, y, w, h = e["caixa"]
        if w * img.shape[1] < 24 or h * img.shape[0] < 12:
            continue
        try:
            r = EF.ajustar(img, e["caixa"], cenarios=cenarios)
        except Exception:
            continue
        n += 1
        e["efeito_medido"] = dict(nota_db=r["nota_db"], efeitos=r["efeitos"], receita_css=EF.css(r["params"], img.shape[1], r["tamanho"][1]))
        if r["desconhecido"]:
            e["efeito_desconhecido"] = True
    return n
