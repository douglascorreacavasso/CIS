# -*- coding: utf-8 -*-
"""Rodada final (12/11, Douglas): cenários aleatórios + ciclos de debate com 5 ATACANTES, todos sobre o que acontece
quando as ferramentas se sobrepõem. Cada atacante gera cenários do seu tipo; o "juiz" confere regras que NUNCA podem
quebrar (invariantes). No debate, o atacante pega o cenário que chegou mais perto de quebrar uma regra (menor folga)
e muda um pouco (mutação) para tentar quebrar de verdade.

  A1 Analisar × suas edições × Atualizar       (preservar.py)
  A2 Pincel mágico × linhas × esferas × borda  (sumir.py)
  A3 Texto × fontes × seleção torta            (fontes_cis.py)
  A4 Componente global × páginas × esconder    (componentes.aplicar_globais)
  A5 Efeitos CSS × fundos × cérebro            (efeitos_aprender.py, cerebro_cis.py)

Uso: python testes/rodada_final.py --cenarios 2000 --debate 2000 --rodada 1 [--so A1,A3]
Relatório: testes/relatorio_rodada_<n>.json (+ resumo no fim da saída).
"""
import argparse
import json
import math
import os
import random
import shutil
import sys
import tempfile
import time
import traceback
from multiprocessing import Pool

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import cv2  # noqa: E402
import numpy as np  # noqa: E402

TMP = tempfile.mkdtemp(prefix="cis_rodada_")


def _isolar():
    """Nada da rodada vai para o aprendizado de verdade: banco de fontes, cérebro e efeitos em pasta temporária."""
    import cerebro_cis as CER
    import efeitos_aprender as EF
    import fontes_cis as FC
    d = os.path.join(TMP, "apr_%d" % os.getpid())
    os.makedirs(d, exist_ok=True)
    CER.ARQ = os.path.join(d, "cerebro.json"); CER._G = None
    FC.BANCO = os.path.join(d, "fontes.json"); FC.GLIFOS = os.path.join(d, "glifos")
    EF.ARQ = os.path.join(d, "ef.json"); EF.MD = os.path.join(d, "ef.md")


# ============================================================ A1 preservar
TIPOS = ["esfera", "botao", "texto", "painel", "cartao", "botao_icone", "nuvem", "estrela"]


def _el(rng, i, tipo=None):
    tipo = tipo or rng.choice(TIPOS)
    x, y = rng.random() * 0.9, rng.random() * 0.9
    w, h = 0.02 + rng.random() * 0.2, 0.02 + rng.random() * 0.2
    e = dict(id="e%d" % i, tipo=tipo, caixa=[round(x, 4), round(y, 4), round(w, 4), round(h, 4)])
    if tipo in ("esfera", "estrela"):
        r = min(w, h) / 2
        e.update(cx=round(x + r, 4), cy=round(y + r, 4), r=round(r, 4), caixa=[round(x, 4), round(y, 4), round(2 * r, 4), round(2 * r, 4)])
    if tipo == "texto":
        e["texto"] = rng.choice(["NERAEL", "Entrar", "Ver mais", ""])
    return e


def a1(seed, mut=None):
    import preservar as P
    rng = random.Random(seed)
    pasta = os.path.join(TMP, "a1_%d_%d" % (os.getpid(), seed)); os.makedirs(pasta, exist_ok=True)
    n = mut.get("n") if mut else rng.randint(1, 30)
    orig = [_el(rng, i + 1) for i in range(n)]
    # o usuário: apaga alguns, ajusta alguns, cria alguns (inclusive POR CIMA de um apagado = sobreposição)
    apagar = set(rng.sample(range(n), k=rng.randint(0, n))) if n else set()
    finais = []
    for i, e in enumerate(orig):
        if i in apagar:
            continue
        q = dict(e)
        if rng.random() < 0.3:
            q["caixa"] = [q["caixa"][0] + rng.uniform(-0.01, 0.01)] + q["caixa"][1:]; q["editado"] = True
        if rng.random() < 0.1:
            q["ignorar"] = True
        finais.append(q)
    for k in range(rng.randint(0, 4)):
        base = orig[rng.randrange(n)] if (n and rng.random() < 0.5) else _el(rng, 900 + k)
        finais.append(dict(base, id="m%d" % (k + 1), manual=True))
    P.anotar_apagados(pasta, orig, finais)
    # análise nova: as mesmas detecções com ruído + algumas novas
    ruido = (mut or {}).get("ruido", rng.uniform(0, 0.03))
    novos = []
    for e in orig:
        if rng.random() < 0.9:
            q = json.loads(json.dumps(e))
            q["caixa"] = [v + rng.uniform(-ruido, ruido) for v in q["caixa"]]
            if "cx" in q:
                q["cx"] += rng.uniform(-ruido, ruido); q["cy"] += rng.uniform(-ruido, ruido)
            q["id"] = "e%d" % rng.randint(1, 60)            # a análise nova numera do jeito dela
            novos.append(q)
    for k in range(rng.randint(0, 5)):
        novos.append(_el(rng, 500 + k))
    elems, res = P.mesclar(novos, finais, pasta, None)
    falhas, folga = [], 1.0
    # R1: tudo que você tinha continua idêntico (ajuste fino inclusive)
    fin_by = {e["id"]: e for e in finais}
    for e in elems:
        if e["id"] in fin_by and not e.get("novo_da_analise"):
            if {k: v for k, v in e.items()} != fin_by[e["id"]]:
                falhas.append("edição sua mudou: %s" % e["id"])
    if len([e for e in elems if not e.get("novo_da_analise")]) != len(finais):
        falhas.append("perdeu item seu")
    # R2: ids únicos
    ids = [e["id"] for e in elems]
    if len(ids) != len(set(ids)):
        falhas.append("id repetido")
    # R3: o que você apagou não volta (salvo se você recriou algo ali)
    apagados = [orig[i] for i in apagar]
    for e in elems:
        if not e.get("novo_da_analise"):
            continue
        for a in apagados:
            iou = P.iou(e, a)
            folga = min(folga, 1 - iou) if e.get("tipo") == a.get("tipo") else folga
            if e.get("tipo") == a.get("tipo") and iou > 0.6 and not e.get("ignorar"):
                falhas.append("apagado voltou: %s~%s iou %.2f" % (e["id"], a["id"], iou))
    # R4: mudancas(): mesma lista = nada mudou; muda 1 = ele está em mudados
    m, at = P.mudancas(elems, json.loads(json.dumps(elems)))
    if m:
        falhas.append("nada mudou mas acusou %d" % len(m))
    if elems:
        b = json.loads(json.dumps(elems)); k = rng.randrange(len(b)); b[k]["caixa"][0] += 0.05
        m, at = P.mudancas(elems, b)
        if b[k]["id"] not in m or not m <= at:
            falhas.append("mudança não detectada / dominó sem a própria")
    shutil.rmtree(pasta, ignore_errors=True)
    return falhas, folga, dict(n=n, ruido=round(ruido, 4))


# ============================================================ A2 pincel mágico
def _cena(rng, H=140, W=180):
    base = np.zeros((H, W, 3), np.float32) + np.array([rng.randint(5, 90) for _ in range(3)], np.float32)
    base += np.random.default_rng(rng.randint(0, 10 ** 6)).normal(0, rng.uniform(1, 12), (H, W, 3))
    img = np.clip(cv2.GaussianBlur(base, (0, 0), 1.2), 0, 255).astype(np.uint8)
    linhas = []
    for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
        a = rng.uniform(0, math.pi); cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        d = np.array([math.cos(a), math.sin(a)]); p0 = (np.array([cx, cy]) - d * 400).astype(int); p1 = (np.array([cx, cy]) + d * 400).astype(int)
        lw = rng.randint(1, 3); cor = tuple(rng.randint(140, 255) for _ in range(3))
        cv2.line(img, tuple(int(v) for v in p0), tuple(int(v) for v in p1), cor, lw, cv2.LINE_AA); linhas.append((p0, p1, lw))
    for _ in range(rng.randint(0, 3)):      # esferas / estrelas (sobreposição com linhas)
        cv2.circle(img, (rng.randint(0, W), rng.randint(0, H)), rng.randint(2, 20), tuple(rng.randint(100, 255) for _ in range(3)), -1, cv2.LINE_AA)
    return img, linhas


def a2(seed, mut=None):
    import sumir as SM
    rng = random.Random(seed)
    img, linhas = _cena(rng)
    H, W = img.shape[:2]
    hole = np.zeros((H, W), np.uint8)
    forma = (mut or {}).get("forma", rng.choice(["circ", "ret", "traco", "borda", "minusculo", "enorme"]))
    if forma == "circ":
        cv2.circle(hole, (rng.randint(0, W), rng.randint(0, H)), rng.randint(6, 40), 1, -1)
    elif forma == "ret":
        x, y = rng.randint(0, W - 5), rng.randint(0, H - 5); cv2.rectangle(hole, (x, y), (x + rng.randint(4, 60), y + rng.randint(4, 60)), 1, -1)
    elif forma == "traco":
        pts = np.array([[rng.randint(0, W), rng.randint(0, H)] for _ in range(rng.randint(2, 6))], np.int32); cv2.polylines(hole, [pts], False, 1, rng.randint(3, 15))
    elif forma == "borda":                        # encostado na borda da imagem
        cv2.circle(hole, (rng.choice([0, W - 1]), rng.randint(0, H)), rng.randint(8, 40), 1, -1)
    elif forma == "minusculo":
        hole[rng.randrange(H), rng.randrange(W)] = 1
    else:
        hole[5:H - 5, 5:W - 5] = 1
    hole = hole > 0
    falhas, folga = [], 1.0
    a = SM.preencher(img, hole, semente=seed % 97)
    b, n = SM.continuar_linhas(img, a, hole)
    fora = ~(cv2.dilate(hole.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0)
    dif = np.abs(b.astype(int) - img.astype(int)).max(2)
    if (dif[fora] > 2).any():
        falhas.append("mexeu fora do pincel (%d px)" % int((dif[fora] > 2).sum()))
    if b.shape != img.shape or b.dtype != np.uint8:
        falhas.append("formato da imagem mudou")
    if not linhas and n > 0:
        falhas.append("inventou linha numa cena sem linha")
    if linhas and n == 0:
        folga = 0.5
    return falhas, folga, dict(forma=forma, linhas=len(linhas), ligou=n)


# ============================================================ A3 texto
_FONTES = None


def a3(seed, mut=None):
    import fontes_cis as FC
    from PIL import Image, ImageDraw, ImageFont
    global _FONTES
    if _FONTES is None:
        _FONTES = FC.fontes_do_sistema()[:40]
    rng = random.Random(seed)
    arq = rng.choice(_FONTES)
    txt = (mut or {}).get("txt") or rng.choice(["NERAEL", "Entrar", "Comprar agora", "Galáxia 3D", "SITE", "ação", "Ir para a bancada", "Wi-Fi", "OK", "ilimitado", "Mmm"])
    W, H = 460, 130
    bg = tuple(rng.randint(0, 255) for _ in range(3)); cor = tuple(255 - v if rng.random() < 0.8 else rng.randint(0, 255) for v in bg)
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    tam = rng.randint(14, 60)
    f = ImageFont.truetype(arq, tam)
    sw = rng.choice([0, 0, 0, 1, 2])
    d.text((rng.randint(5, 40), rng.randint(5, 40)), txt, font=f, fill=cor, stroke_width=sw, stroke_fill=tuple(rng.randint(0, 255) for _ in range(3)))
    img = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    bb = d.textbbox((0, 0), "x")  # só para ter a API
    falhas, folga = [], 1.0
    ys, xs = np.nonzero(np.abs(img.astype(int) - np.array(bg[::-1])).sum(2) > 30)
    if not len(ys):
        return [], 1.0, dict(vazio=True)
    m = 3
    cx = [max(0, xs.min() - m) / W, max(0, ys.min() - m) / H, (xs.max() - xs.min() + 2 * m) / W, (ys.max() - ys.min() + 2 * m) / H]
    # seleção torta: pedaço, fora da imagem, vazia, invertida
    sel_tipo = rng.choice(["meio", "fora", "vazia", "tudo", "uma"])
    if sel_tipo == "meio":
        sel = [cx[0] + cx[2] * rng.uniform(0, 0.5), cx[1] + cx[3] * rng.uniform(0, 0.4), cx[2] * rng.uniform(0.05, 0.5), cx[3] * rng.uniform(0.2, 0.9)]
    elif sel_tipo == "fora":
        sel = [1.2, 1.3, 0.2, 0.1]
    elif sel_tipo == "vazia":
        sel = [cx[0], cx[1], 0.0, 0.0]
    elif sel_tipo == "tudo":
        sel = [cx[0] - 0.01, cx[1] - 0.01, cx[2] + 0.02, cx[3] + 0.02]
    else:
        sel = None
    try:
        L = FC.letras(img, cx, len([c for c in txt if not c.isspace()]))["letras"]
        if sel is not None:
            c = FC.cobertura(img, cx, sel, len([c for c in txt if not c.isspace()]))
            if sel_tipo == "tudo" and L and c["tipo"] != "texto_inteiro":
                falhas.append("seleção do texto todo não deu 'texto inteiro'")
            if sel_tipo in ("fora", "vazia") and c["letras"]:
                falhas.append("seleção vazia/fora pegou letras")
            for i in c["letras"]:                        # letra pega = inteira dentro do encaixe
                x, y, w, h = L[i]["caixa"]; e = c["encaixe"]
                if x < e[0] - 1e-6 or y < e[1] - 1e-6 or x + w > e[0] + e[2] + 1e-6 or y + h > e[1] + e[3] + 1e-6:
                    falhas.append("encaixe cortou letra %d" % i); break
        novo = (mut or {}).get("novo") or rng.choice([txt, txt + "!", txt[:-1], "", txt.upper(), txt[::-1], "Ação nº 1", txt + " " + txt])
        out, info = FC.reescrever(img, cx, txt, novo)
        if novo == txt and info.get("mudou"):
            falhas.append("texto igual mas mexeu")
        if novo == txt and np.abs(out.astype(int) - img.astype(int)).max() > 0:
            falhas.append("texto igual mas a imagem mudou")
        if out.shape != img.shape:
            falhas.append("tamanho da imagem mudou")
        # fora da caixa do texto (com folga para o texto que cresce para a direita) nada muda
        x0, y0 = int(cx[0] * W), int(cx[1] * H)
        mascara = np.ones((H, W), bool); mascara[max(0, y0 - 25):min(H, int((cx[1] + cx[3]) * H) + 25), max(0, x0 - 25):] = False
        if (np.abs(out.astype(int) - img.astype(int)).max(2)[mascara] > 3).any():
            falhas.append("mexeu fora da área do texto")
    except Exception as ex:
        falhas.append("erro: %s" % ex)
    return falhas, folga, dict(fonte=os.path.basename(arq), txt=txt, sel=sel_tipo, contorno=sw)


# ============================================================ A4 componentes globais
def a4(seed, mut=None):
    import componentes as C
    rng = random.Random(seed)
    saidas = os.path.join(TMP, "a4_%d_%d" % (os.getpid(), seed)); os.makedirs(saidas, exist_ok=True)
    paginas = ["p%d" % i for i in range(rng.randint(1, 5))]
    for p in paginas:
        os.makedirs(os.path.join(saidas, p), exist_ok=True)
    enviado = {p: [] for p in paginas}
    tela = {p: [] for p in paginas}
    esperado_fora = {p: set() for p in paginas}
    global_ligado = {}
    falhas = []
    passos = (mut or {}).get("passos", rng.randint(3, 25))
    for _ in range(passos):
        p = rng.choice(paginas); acao = rng.choice(["marcar", "apagar", "esconder", "desligar", "gerar", "gerar", "nova"])
        els = [dict(e) for e in tela[p]]
        tp = rng.choice(["carregamento", "topo"])
        if acao == "marcar":
            els = [e for e in els if (e.get("comp") or {}).get("tipo") != tp]
            els.append(dict(id="c%d" % rng.randint(1, 99), tipo="componente", caixa=[0, 0, .1, .1], comp=dict(tipo=tp, todas_paginas=True)))
            global_ligado["g_" + tp] = True; esperado_fora[p].discard("g_" + tp)
        elif acao == "apagar" and els:
            q = rng.choice(els); els.remove(q)
            k_ = q.get("global_de") or (("g_" + q["comp"]["tipo"]) if (q.get("comp") or {}).get("todas_paginas") else None)
            if k_ and global_ligado.get(k_):
                esperado_fora[p].add(k_)
        elif acao == "esconder" and els:
            q = rng.choice(els); q["ignorar"] = True
            if q.get("global_de") and global_ligado.get(q["global_de"]):
                esperado_fora[p].add(q["global_de"])
        elif acao == "desligar" and els:
            q = rng.choice(els)
            if q.get("comp"):
                q["comp"] = dict(q["comp"], todas_paginas=False)
                if q.get("global_de"):
                    global_ligado[q["global_de"]] = False
        elif acao == "nova":
            np_ = "p%d" % (len(paginas) + 1); paginas.append(np_); os.makedirs(os.path.join(saidas, np_), exist_ok=True)
            enviado[np_] = []; tela[np_] = []; esperado_fora[np_] = set(); p = np_; els = []
        res = C.aplicar_globais(saidas, os.path.join(saidas, p), els, enviado[p])
        enviado[p] = [dict(e) for e in els]; tela[p] = res
        # juízes
        # fonte ativa = alguma página ainda tem o original marcado "todas as páginas" (não cópia, não escondido)
        for k_ in list(global_ligado):
            if not global_ligado[k_] and any((e.get("comp") or {}).get("todas_paginas") and e.get("id") != k_ and e.get("global_de") == k_
                                             for pp in paginas for e in tela[pp]):
                global_ligado[k_] = True        # outra página ainda tem um original marcado: volta quando ela for gerada
        for k_, lig in global_ligado.items():               # desligado na origem = cópias somem de todas as páginas
            if not lig and any(e.get("id") == k_ and e.get("global_de") == k_ for e in res):
                falhas.append("cópia de global desligado ficou na página")
        chaves = [e.get("global_de") for e in res if e.get("global_de")]
        if len(chaves) != len(set(chaves)):
            falhas.append("global duplicado na página")
        for k in esperado_fora[p]:
            if any(e.get("global_de") == k and not e.get("ignorar") for e in res if e.get("id") == k):
                falhas.append("global voltou numa página que tirou")
    shutil.rmtree(saidas, ignore_errors=True)
    return falhas, 1.0, dict(passos=passos, paginas=len(paginas))


# ============================================================ A5 efeitos + cérebro
def a5(seed, mut=None):
    import efeitos_aprender as EF
    import cerebro_cis as CER
    rng = random.Random(seed)
    W, H = 220, 120; h, w = rng.randint(18, 44), rng.randint(50, 150)
    pad = int(max(4, 0.35 * min(h, w) + 4))
    fundo = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.float32) + np.array([rng.randint(0, 120) for _ in range(3)])
    fundo += np.random.default_rng(seed).normal(0, rng.uniform(0, 6), fundo.shape)
    fundo = np.clip(fundo, 0, 255)
    p = dict(cor1=[rng.uniform(0, 255) for _ in range(3)], cor2=[rng.uniform(0, 255) for _ in range(3)], angulo=rng.choice([90.0, 180.0, 135.0]),
             raio=rng.uniform(0, h / 2), borda=rng.choice([0.0, 1.0, 2.0]), cor_borda=[rng.uniform(0, 255) for _ in range(3)], glow=rng.uniform(1, pad),
             cor_glow=[rng.uniform(0, 255) for _ in range(3)], forca_glow=rng.choice([0.0, rng.uniform(0.2, 0.9)]), sombra_dx=rng.uniform(-4, 4),
             sombra_dy=rng.uniform(-4, 6), sombra_blur=rng.uniform(1, 6), forca_sombra=rng.choice([0.0, rng.uniform(0.2, 0.8)]), reflexo=rng.choice([0.0, 0.2]),
             glow_in=rng.uniform(1, 8), forca_glow_in=rng.choice([0.0, 0.4]))
    desconhecido = (mut or {}).get("listras", rng.random() < 0.25)
    im = EF.simular(p, h, w, pad, fundo)
    if desconhecido:      # padrão que o CSS do modelo não faz: listras diagonais dentro do botão
        yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
        lis = (((xx + yy) // 5) % 2 == 0)
        dentro = np.zeros(im.shape[:2], bool); dentro[pad:pad + h, pad:pad + w] = True
        contraste = float(np.abs(im[lis & dentro] - (255 - im[lis & dentro])).mean())
        im[lis & dentro] = 255 - im[lis & dentro]
        if contraste < 40:          # botão perto do cinza médio: a listra invertida quase não aparece (não é efeito visível)
            desconhecido = False
    img = np.clip(im, 0, 255).astype(np.uint8)
    Hh, Ww = img.shape[:2]
    caixa = [pad / Ww, pad / Hh, w / Ww, h / Hh]
    falhas = []
    r = EF.ajustar(img, caixa, cenarios=(mut or {}).get("cen", 90), semente=seed)
    if not np.isfinite(r["nota_db"]):
        falhas.append("nota não é número")
    if r["nota_db"] + 1e-6 < r["base_db"] - 0.01:
        falhas.append("ajuste piorou em relação ao começo")
    folga = 1.0
    if desconhecido and not r["desconhecido"]:
        falhas.append("listras (desconhecido) passaram como conhecidas (%.1f dB)" % r["nota_db"])
    if not desconhecido:
        folga = max(0.0, (r["nota_db"] - EF.NOTA_CONHECIDO) / 10)
    css = EF.css(r["params"], Ww, h)
    if "nan" in css.lower() or "inf" in css.lower():
        falhas.append("receita CSS com NaN/inf")
    # cérebro: experiência com valores extremos não estoura
    g = CER.Grafo()
    for _ in range(30):
        g.experiencia(["a:%d" % rng.randint(0, 5), "b:%d" % rng.randint(0, 5)], rng.choice(["acao:x", "acao:y"]), rng.choice([1.0, -1.0, 0.0]))
    s = g.sugerir(["a:1", "b:2"], "acao:")
    if s and not np.isfinite(s["energia"]):
        falhas.append("cérebro com energia infinita")
    if any(abs(p_) > 1.0001 for p_, n_ in g.arestas.values()):
        falhas.append("peso do cérebro passou de ±1")
    return falhas, folga, dict(desconhecido=desconhecido, nota=r["nota_db"], conhecido_falso=bool((not desconhecido) and r["desconhecido"]))


ATAC = dict(A1=a1, A2=a2, A3=a3, A4=a4, A5=a5)


def _rodar(args):
    nome, seed, mut = args
    _isolar()
    t = time.time()
    try:
        f, folga, info = ATAC[nome](seed, mut)
    except Exception as ex:
        f, folga, info = ["exceção: %s" % ex, traceback.format_exc()[-600:]], 0.0, {}
    return dict(a=nome, seed=seed, mut=mut, falhas=f, folga=folga, info=info, s=round(time.time() - t, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cenarios", type=int, default=2000)
    ap.add_argument("--debate", type=int, default=2000)
    ap.add_argument("--rodada", type=int, default=1)
    ap.add_argument("--so", default="A1,A2,A3,A4,A5")
    ap.add_argument("--proc", type=int, default=max(1, (os.cpu_count() or 2)))
    a = ap.parse_args()
    nomes = a.so.split(",")
    t0 = time.time()
    base = a.rodada * 1_000_003
    tarefas = [(nomes[i % len(nomes)], base + i, None) for i in range(a.cenarios)]
    res = []
    with Pool(a.proc) as pool:
        for k, r in enumerate(pool.imap_unordered(_rodar, tarefas, chunksize=4)):
            res.append(r)
            if (k + 1) % max(1, a.cenarios // 10) == 0:
                print("cenários %d%% (%d/%d) %.0fs" % (100 * (k + 1) // a.cenarios, k + 1, a.cenarios, time.time() - t0), flush=True)
        # debate: cada atacante pega os cenários de menor folga (ou que falharam) e muda um pouco para quebrar
        feitos = 0
        while feitos < a.debate:
            lote = []
            for nm in nomes:
                cand = sorted([r for r in res if r["a"] == nm], key=lambda r: (not r["falhas"], r["folga"]))[:20]
                for r in (cand * 10)[:max(1, min(60, (a.debate // len(nomes)) // 10))]:
                    mut = dict(r.get("mut") or {})
                    i = r["info"] or {}
                    if nm == "A1": mut.update(n=max(1, int(i.get("n", 5)) + random.randint(-3, 3)), ruido=max(0.0, float(i.get("ruido", 0.01)) * random.uniform(0.5, 2)))
                    if nm == "A2": mut.update(forma=i.get("forma"))
                    if nm == "A3": mut.update(txt=i.get("txt"))
                    if nm == "A4": mut.update(passos=int(i.get("passos", 10)) + random.randint(0, 10))
                    if nm == "A5": mut.update(listras=i.get("desconhecido"), cen=random.choice([40, 90, 150]))
                    lote.append((nm, r["seed"] * 31 + feitos + len(lote), mut))
            lote = lote[:a.debate - feitos]
            for r in pool.imap_unordered(_rodar, lote, chunksize=4):
                r["debate"] = True
                res.append(r)
            feitos += len(lote)
            print("debate %d%% (%d/%d) %.0fs" % (100 * feitos // a.debate, feitos, a.debate, time.time() - t0), flush=True)
    resumo = {}
    for nm in nomes:
        rr = [r for r in res if r["a"] == nm]
        tipos = {}
        for r in rr:
            for f in r["falhas"]:
                k = f.split(":")[0][:70]
                tipos[k] = tipos.get(k, 0) + 1
        ex = [dict(seed=r["seed"], mut=r["mut"], info=r["info"], falhas=r["falhas"][:2]) for r in rr if r["falhas"]][:6]
        resumo[nm] = dict(total=len(rr), com_falha=sum(1 for r in rr if r["falhas"]), tipos=tipos, exemplos=ex,
                          tempo_medio=round(float(np.mean([r["s"] for r in rr])) if rr else 0, 3))
        if nm == "A5":
            resumo[nm]["conhecido_marcado_desconhecido"] = sum(1 for r in rr if (r["info"] or {}).get("conhecido_falso"))
        if nm == "A2":
            resumo[nm]["ligou_linhas"] = sum(1 for r in rr if (r["info"] or {}).get("ligou"))
    out = os.path.join(RAIZ, "testes", "relatorio_rodada_%d.json" % a.rodada)
    json.dump(dict(rodada=a.rodada, cenarios=a.cenarios, debate=a.debate, segundos=round(time.time() - t0), resumo=resumo), open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "exemplos"} for k, v in resumo.items()}, ensure_ascii=False, indent=1))
    print("relatório:", out, "%.0fs" % (time.time() - t0))
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
