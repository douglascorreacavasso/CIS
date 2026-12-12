# -*- coding: utf-8 -*-
"""Separar vários objetos dentro de uma seleção retangular (15/11, pedido do doug na conversa
"Animar objetos no site com nós").

Problema que ele mostrou: a seleção retangular em volta de uma FILEIRA de botões (ex.: Carrossel /
Miniaturas / Nomes do Super Trunfo) juntava tudo num objeto só ou cortava no lugar errado.

Como funciona (sem modelo externo, só imagem):
  1. fundo da seleção = cor da borda do retângulo (nível 1) ou a cor que mais aparece lá dentro
     (nível 2, para quando os botões dividem a mesma "pílula", sem vão entre eles);
  2. máscara do que NÃO é fundo (diferença de cor);
  3. corte recursivo em X e Y (XY-cut): corta nos vãos vazios, em fileira, coluna ou grade;
  4. letras e ícones de traço que ficam perto se juntam (palavra, ícone + texto, rótulo de 2 linhas);
  5. cada pedaço vira um objeto com CONTORNO POR NÓS (polígono simplificado), que o editor já sabe
     editar (arrastar nó, duplo clique cria/apaga nó).

Aprendizado com a correção do doug: quando ele corrige o resultado no editor (move, junta, apaga,
cria) e manda "ensinar", a versão corrigida vai para aprendizado/separar_exemplos.jsonl e os
parâmetros que melhor reproduzem TODAS as correções guardadas vão para aprendizado/separar.json.
A próxima separação, em qualquer imagem, já usa esses parâmetros.
"""
import json
import os
import time
import itertools

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
# CIS_SEPARAR_AP: pasta de aprendizado só para testes (não mexe no aprendizado de verdade)
PASTA_AP = os.environ.get("CIS_SEPARAR_AP") or os.path.join(AQUI, "aprendizado")
ARQ_PARAM = os.path.join(PASTA_AP, "separar.json")
ARQ_EXEMPLOS = os.path.join(PASTA_AP, "separar_exemplos.jsonl")
# casos que já saem certos e NÃO podem piorar quando ele aprende (conferidos olhando; origem anotada em cada linha)
ARQ_MEMORIA = os.path.join(PASTA_AP, "separar_memoria.json")
LIMIAR_PARECIDO = 0.6   # distância de assinatura até onde uma correção antiga vale para uma área nova
ARQ_CONFERENCIA = os.path.join(AQUI, "aprendizado", "separar_conferencia.jsonl")

PADRAO = dict(
    t_cor=18.0,        # distância de cor (Lab) acima da qual o pixel não é fundo
    vao_rel=0.007,     # vão mínimo para cortar, em fração da LARGURA DA IMAGEM (escala da tela, não da seleção)
    ocup_vao=0.05,     # fração máxima de pixels cheios numa coluna/linha para ela contar como vazia
    nivel=0,           # 0 = automático; 1 = fundo pela borda; 2 = fundo pela cor dominante
    min_rel=0.04,      # objeto menor que isto (fração do lado curto da seleção) é descartado
    cheio=0.72,        # pedaço com menos que isto de pixels cheios na caixa é "leve" (letra, ícone de traço)
    juntar_rel=0.8,    # pedaços leves vizinhos se juntam se o vão < isto × a altura do menor
    pilula=3.5,        # pedaço com largura/altura >= isto é uma barra/pílula: procura botões dentro dela
    bordas=2,          # 0 = só cor; 1 = cor + bordas; 3 = só bordas (blocos de cor parecida com o fundo);
                       # 2 = testa 0, 1 e 3 e fica com o resultado mais regular (objetos de tamanho parecido)
    folga=0.0,         # margem em volta de cada objeto, em fração da largura da imagem (o jeito de marcar de quem corrige)
    eps_rel=0.012,     # simplificação do contorno (fração do perímetro) -> menos ou mais nós
)
GRADE = dict(
    t_cor=[10.0, 18.0, 28.0],
    vao_rel=[0.003, 0.007, 0.015, 0.03],
    ocup_vao=[0.02, 0.05, 0.1],
    juntar_rel=[0.4, 0.8, 1.6],
    min_rel=[0.02, 0.04, 0.1, 0.25],
    folga=[0.0, 0.005, 0.01, 0.02],
)


# ---------------------------------------------------------------- parâmetros aprendidos
def parametros():
    p = dict(PADRAO)
    try:
        with open(ARQ_PARAM, encoding="utf-8") as f:
            p.update(json.load(f).get("parametros", {}))
    except Exception:
        pass
    return p


# ---------------------------------------------------------------- máscara do conteúdo
def _lab(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)


def _cor_borda(lab):
    h, w = lab.shape[:2]
    m = max(1, min(h, w) // 40)
    anel = np.concatenate([lab[:m].reshape(-1, 3), lab[-m:].reshape(-1, 3),
                           lab[:, :m].reshape(-1, 3), lab[:, -m:].reshape(-1, 3)])
    return np.median(anel, axis=0)


def _cor_dominante(lab):
    q = (lab // 8).astype(np.int32)
    chave = q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]
    v, c = np.unique(chave.ravel(), return_counts=True)
    sel = chave == v[np.argmax(c)]
    return lab[sel].mean(axis=0)


def mascara(roi, t_cor, nivel, bordas=0):
    lab = _lab(roi)
    if nivel == 1:
        fundo = _cor_borda(lab)
    else:
        # fundo de cada LINHA = média dos pixels da linha parecidos com a cor dominante
        # (aguenta degradê de cima para baixo dentro da pílula, sem ser enganado por linha cheia de texto)
        dom = _cor_dominante(lab)
        perto = (np.linalg.norm(lab - dom, axis=2) < 2.0 * t_cor)[..., None]
        soma = (lab * perto).sum(axis=1)
        qtd = perto.sum(axis=1)
        fundo = np.where(qtd > 3, soma / np.maximum(qtd, 1), dom)[:, None, :]
    d = np.linalg.norm(lab - fundo, axis=2)
    m = (d > t_cor).astype(np.uint8)
    # sujeira pequena (compressão da imagem, pontinhos de brilho) não é objeto
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if bordas:
        cinza = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        e = cv2.Canny(cv2.GaussianBlur(cinza, (3, 3), 0), 30, 90)
        e = cv2.dilate(e, np.ones((2, 2), np.uint8)) > 0
        # borda encostada na moldura da seleção não conta (é o corte do retângulo, não um objeto)
        e[:2, :] = e[-2:, :] = False
        e[:, :2] = e[:, -2:] = False
        m = e.astype(np.uint8) if bordas == 3 else np.maximum(m, e.astype(np.uint8))
    # contorno fechado PEQUENO (botão só com borda, linha de lista) vira bloco cheio;
    # contorno do tamanho da seleção (grade de sombras, moldura) não, senão tudo vira um bloco só
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area = m.shape[0] * m.shape[1]
    peq = [c for c in cs if cv2.boundingRect(c)[2] * cv2.boundingRect(c)[3] < 0.35 * area]
    if peq:
        cheia = np.zeros_like(m)
        cv2.drawContours(cheia, peq, -1, 1, thickness=-1)
        m = np.maximum(m, cheia)
    return m


# ---------------------------------------------------------------- corte XY recursivo
def _vaos(perfil, limite, minimo):
    """Trechos (ini, fim) onde o perfil fica abaixo do limite por pelo menos `minimo` px, sem as pontas."""
    vazio = perfil <= limite
    vaos, i, n = [], 0, len(perfil)
    while i < n:
        if vazio[i]:
            j = i
            while j < n and vazio[j]:
                j += 1
            if i > 0 and j < n and (j - i) >= minimo:
                vaos.append((i, j))
            i = j
        else:
            i += 1
    return vaos


def _divisorias(perfil, viz=6, cheia=0.85, vazia=0.5, grossa=4):
    """Linhas divisórias finas (lista com risco entre os itens): perfil quase cheio por até `grossa` px,
    com vizinhança dos dois lados bem mais vazia. Devolve trechos (ini, fim) como se fossem vãos."""
    n, out, i = len(perfil), [], 0
    while i < n:
        if perfil[i] >= cheia:
            j = i
            while j < n and perfil[j] >= cheia:
                j += 1
            if j - i <= grossa and i - viz >= 0 and j + viz <= n:
                if perfil[i - viz:i - 1].mean() < vazia and perfil[j + 1:j + viz].mean() < vazia:
                    out.append((i, j))
            i = j
        else:
            i += 1
    return out


def _apertar(m, x0, y0, x1, y1):
    ys, xs = np.nonzero(m[y0:y1, x0:x1])
    if len(xs) == 0:
        return None
    return (x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1)


def _xycut(m, caixa, p, minimo, prof=0, saida=None):
    if saida is None:
        saida = []
    c = _apertar(m, *caixa)
    if c is None:
        return saida
    x0, y0, x1, y1 = c
    sub = m[y0:y1, x0:x1]
    cortes = []
    if prof < 12:
        px_, py_ = sub.mean(axis=0), sub.mean(axis=1)
        vx = _vaos(px_, p["ocup_vao"], minimo)
        vy = _vaos(py_, p["ocup_vao"], minimo)
        if not vx and not vy:
            # sem vão vazio: tenta cortar nas linhas divisórias (itens de lista colados)
            dx_, dy_ = _divisorias(px_), _divisorias(py_)
            vx = [(a, b + minimo) for a, b in dx_]
            vy = [(a, b + minimo) for a, b in dy_]
        mx = max([b - a for a, b in vx], default=0)
        my = max([b - a for a, b in vy], default=0)
        if mx or my:   # corta primeiro no eixo do maior vão
            if mx >= my:
                ed = [x0] + [x0 + (a + b) // 2 for a, b in vx] + [x1]
                cortes = [(ed[i], y0, ed[i + 1], y1) for i in range(len(ed) - 1)]
            else:
                ed = [y0] + [y0 + (a + b) // 2 for a, b in vy] + [y1]
                cortes = [(x0, ed[i], x1, ed[i + 1]) for i in range(len(ed) - 1)]
    if not cortes:
        saida.append(c)
        return saida
    for cx in cortes:
        _xycut(m, cx, p, minimo, prof + 1, saida)
    return saida


def _cheio(m, c):
    x0, y0, x1, y1 = c
    return float(m[y0:y1, x0:x1].mean()) if x1 > x0 and y1 > y0 else 0.0


def _juntar_leves(m, ped, p, largura_img=None):
    """Letras e ícones de traço (pouco cheios) que estão perto viram um objeto só (palavra, ícone+texto, linhas)."""
    ped = [tuple(c) for c in ped]
    mudou = True
    while mudou:
        mudou = False
        leves_set = {i for i, c in enumerate(ped) if _cheio(m, c) < p["cheio"]}
        for i in range(len(ped)):
            for j in range(i + 1, len(ped)):
                A, B = ped[i], ped[j]
                gx = max(0, max(A[0], B[0]) - min(A[2], B[2]))
                gy = max(0, max(A[1], B[1]) - min(A[3], B[3]))
                ha, hb = A[3] - A[1], B[3] - B[1]
                hmin, hmax = min(ha, hb), max(ha, hb)
                # ícone (quase quadrado) junta com o texto do lado; duas peças cheias grandes não se juntam
                ic = lambda C: (C[2] - C[0]) <= 2.0 * (C[3] - C[1])
                U = (min(A[0], B[0]), min(A[1], B[1]), max(A[2], B[2]), max(A[3], B[3]))
                # juntar nunca pode engolir metade da seleção (rótulo + moldura inteira da fileira)
                tipo_ok = (i in leves_set or ic(A)) and (j in leves_set or ic(B)) and (i in leves_set or j in leves_set)                     and (U[2] - U[0]) * (U[3] - U[1]) <= 0.5 * m.shape[0] * m.shape[1]
                # o vão aceito nunca passa de ~uma linha de texto da tela (não pula de um cartão para o vizinho)
                lim = p["juntar_rel"] * min(hmin, 0.035 * (largura_img or m.shape[1]))
                if tipo_ok and hmax <= 2.2 * hmin and max(gx, gy) < lim:
                    U = (min(A[0], B[0]), min(A[1], B[1]), max(A[2], B[2]), max(A[3], B[3]))
                    ped = [c for k, c in enumerate(ped) if k not in (i, j)] + [U]
                    mudou = True
                    break
            if mudou:
                break
    return ped


# ---------------------------------------------------------------- contorno por nós
def contorno_nos(m, caixa, eps_rel, max_nos=24):
    x0, y0, x1, y1 = caixa
    sub = m[y0:y1, x0:x1].copy()
    k = max(3, int(0.08 * min(sub.shape)) | 1)
    sub = cv2.morphologyEx(sub, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    cs, _ = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
    casca = cv2.convexHull(np.concatenate(cs))   # casca convexa: nós limpos, sem dentes de sobra
    eps = max(1.0, eps_rel * cv2.arcLength(casca, True))
    ap = cv2.approxPolyDP(casca, eps, True)
    while len(ap) > max_nos:
        eps *= 1.4
        ap = cv2.approxPolyDP(casca, eps, True)
    if len(ap) < 3:
        return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
    return [[int(x0 + q[0][0]), int(y0 + q[0][1])] for q in ap]


# ---------------------------------------------------------------- separar
def _uma_vez(roi, p, nivel, largura_img):
    h, w = roi.shape[:2]
    curto = min(w, h)
    minimo = max(2, int(round(p["vao_rel"] * largura_img)))
    ox = oy = 0
    if nivel == 2:
        # botões que dividem a mesma "pílula": olha só por DENTRO da moldura maior, com o fundo = cor dominante
        m1 = mascara(roi, p["t_cor"], 1, int(p.get("bordas", 0)))
        c1 = _apertar(m1, 0, 0, w, h)
        if c1 is not None:
            bx, by, bw, bh = c1[0], c1[1], c1[2] - c1[0], c1[3] - c1[1]
            if bw * bh > 0.4 * w * h:
                my, mx = int(0.15 * bh) + 1, int(0.25 * bh) + 1
                if bw - 2 * mx > 8 and bh - 2 * my > 8:
                    ox, oy = bx + mx, by + my
                    roi = roi[oy:by + bh - my, ox:bx + bw - mx]
    m = mascara(roi, p["t_cor"], nivel, int(p.get("bordas", 0)))
    ped = _xycut(m, (0, 0, m.shape[1], m.shape[0]), p, minimo)
    ped = _juntar_leves(m, ped, p, largura_img)
    ok = [c for c in ped if max(c[2] - c[0], c[3] - c[1]) >= p["min_rel"] * curto]
    if ox or oy:
        mg = np.zeros((h, w), np.uint8)
        mg[oy:oy + m.shape[0], ox:ox + m.shape[1]] = m
        m = mg
        ok = [(a + ox, b + oy, c + ox, d + oy) for a, b, c, d in ok]
    return m, ok


def regularidade(ped):
    """Nota sem gabarito: objetos de uma fileira/grade costumam ter tamanho parecido.
    Conta os pedaços com área perto da mediana e desconta os que destoam (sobras, pedaço gigante)."""
    if not ped:
        return 0.0
    if len(ped) == 1:
        return 0.5
    ar = np.array([(c[2] - c[0]) * (c[3] - c[1]) for c in ped], float)
    med = np.median(ar)
    bons = int(((ar >= 0.45 * med) & (ar <= 2.2 * med)).sum())
    return bons - 0.6 * (len(ped) - bons)


def separar_roi(roi, p=None, largura_img=None):
    """roi = imagem BGR já recortada. Devolve lista de dict(caixa=(x0,y0,x1,y1) em px do roi, contorno, nivel)."""
    p = dict(parametros(), **(p or {}))
    if int(p.get("bordas", 0)) == 2:
        cands = [separar_roi(roi, dict(p, bordas=b), largura_img) for b in (0, 1, 3)]
        notas = [regularidade([o["caixa"] for o in c]) for c in cands]
        return cands[int(np.argmax(notas))]
    L = largura_img or roi.shape[1]
    if int(p["nivel"]) in (1, 2):
        nivel = int(p["nivel"])
        m, ped = _uma_vez(roi, p, nivel, L)
    else:
        # automático: borda primeiro; cada barra/pílula comprida que sair é aberta por dentro
        # (botões que dividem a mesma pílula, sem vão entre eles: Carrossel | Miniaturas | Nomes)
        nivel = 1
        m, ped = _uma_vez(roi, p, 1, L)
        novos = []
        for c in ped:
            cw, ch = c[2] - c[0], c[3] - c[1]
            if max(cw, ch) >= p["pilula"] * max(1, min(cw, ch)) and min(cw, ch) >= 12:
                sub = roi[c[1]:c[3], c[0]:c[2]]
                ms, ps = _uma_vez(sub, p, 2, L)
                if len(ps) > 1:
                    m[c[1]:c[3], c[0]:c[2]] = ms
                    novos += [(a + c[0], b + c[1], e + c[0], f + c[1]) for a, b, e, f in ps]
                    nivel = 2
                    continue
            novos.append(c)
        ped = novos
    faixa = max(1, roi.shape[0] * 0.15)
    ped.sort(key=lambda c: (round(c[1] / faixa), c[0]))
    return [dict(caixa=tuple(int(v) for v in c), contorno=contorno_nos(m, c, p["eps_rel"]), nivel=nivel) for c in ped]


# ---------------------------------------------------------------- memória por semelhança
def assinatura(roi, largura_img):
    """Como a área "parece" (forma e contraste, não a cor): serve para achar a correção antiga mais parecida."""
    h, w = roi.shape[:2]
    lab = _lab(roi)
    borda = _cor_borda(lab)
    dom = _cor_dominante(lab)
    cinza = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    e = cv2.Canny(cv2.GaussianBlur(cinza, (3, 3), 0), 30, 90) > 0
    dif = (np.linalg.norm(lab - borda, axis=2) > 18).mean()
    return [float(np.log(max(w, 1) / max(h, 1)) / 2), float(w / max(1, largura_img)), float(e.mean() * 5),
            float(np.linalg.norm(borda - dom) / 50), float(lab[..., 0].std() / 50), float(dif)]


def memoria():
    try:
        with open(ARQ_MEMORIA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def lembrar(roi, largura_img):
    """Parâmetros da correção guardada mais parecida com esta área (ou None se nenhuma é parecida)."""
    mem = memoria()
    if not mem:
        return None, None
    a = np.array(assinatura(roi, largura_img))
    d = [float(np.linalg.norm(a - np.array(m["assinatura"]))) for m in mem]
    k = int(np.argmin(d))
    return (mem[k], d[k]) if d[k] <= LIMIAR_PARECIDO else (None, d[k])


def _px(objs, W, H):
    return [(o["caixa"][0] * W, o["caixa"][1] * H, (o["caixa"][0] + o["caixa"][2]) * W, (o["caixa"][1] + o["caixa"][3]) * H) for o in objs]


def separar(img, caixa_norm, p=None, info=None):
    """img = imagem BGR inteira; caixa_norm = [x, y, w, h] em 0..1. Devolve objetos em 0..1 (caixa x,y,w,h e contorno).
    Sem p: usa a correção guardada mais parecida com esta área (memória), senão os parâmetros gerais."""
    H, W = img.shape[:2]
    x, y, w, h = caixa_norm
    x0, y0 = max(0, int(round(x * W))), max(0, int(round(y * H)))
    x1, y1 = min(W, int(round((x + w) * W))), min(H, int(round((y + h) * H)))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return []
    roi = img[y0:y1, x0:x1]
    if p is None:
        m_, dist = lembrar(roi, W)
        if info is not None:
            info.update(memoria=(m_ or {}).get("caso"), distancia=None if dist is None else round(dist, 3))
        if m_:
            # a correção parecida só vale se o resultado com ela for pelo menos tão regular quanto o de sempre
            com = separar(img, caixa_norm, m_["parametros"])
            sem = separar(img, caixa_norm, dict(parametros()))
            rc, rs = regularidade(_px(com, W, H)), regularidade(_px(sem, W, H))
            usa = dist <= 0.05 or rc >= rs     # mesma área já corrigida: vale sempre
            if info is not None:
                info.update(usou_memoria=usa, regularidade_com=round(rc, 2), regularidade_sem=round(rs, 2))
            return com if usa else sem
    pp = dict(parametros(), **(p or {}))
    out = []
    for o in separar_roi(roi, p, W):
        a, b, c, d = o["caixa"]
        f = float(pp.get("folga", 0) or 0)
        if f > 0:   # folga aprendida: caixa e nós crescem juntos em volta do centro, sem sair da seleção
            m_ = f * W
            a2, b2 = max(0, a - m_), max(0, b - m_)
            c2, d2 = min(x1 - x0, c + m_), min(y1 - y0, d + m_)
            cx, cy = (a + c) / 2, (b + d) / 2
            sx, sy = (c2 - a2) / max(1, c - a), (d2 - b2) / max(1, d - b)
            o["contorno"] = [[min(max(cx + (q[0] - cx) * sx, 0), x1 - x0), min(max(cy + (q[1] - cy) * sy, 0), y1 - y0)] for q in o["contorno"]]
            a, b, c, d = a2, b2, c2, d2
        out.append(dict(caixa=[(x0 + a) / W, (y0 + b) / H, (c - a) / W, (d - b) / H],
                        contorno=[[(x0 + q[0]) / W, (y0 + q[1]) / H] for q in o["contorno"]],
                        nivel=o["nivel"]))
    return out


# ---------------------------------------------------------------- nota (para aprender e para medir)
def _iou(a, b):
    ax0, ay0, aw, ah = a
    bx0, by0, bw, bh = b
    ix = max(0.0, min(ax0 + aw, bx0 + bw) - max(ax0, bx0))
    iy = max(0.0, min(ay0 + ah, by0 + bh) - max(ay0, by0))
    i = ix * iy
    u = aw * ah + bw * bh - i
    return i / u if u > 0 else 0.0


def _centro_dentro(a, b):
    cx, cy = a[0] + a[2] / 2, a[1] + a[3] / 2
    return b[0] <= cx <= b[0] + b[2] and b[1] <= cy <= b[1] + b[3]


def nota_separacao(previstos, certos):
    """F1 da SEPARAÇÃO (juntou/cortou errado): um achado casa com um certo quando o centro de cada um
    cai dentro do outro. Não depende de a caixa ter o mesmo tamanho da marcação feita à mão."""
    if not certos and not previstos:
        return 1.0
    usados, acertos = set(), 0
    for c in certos:
        for i, q in enumerate(previstos):
            if i not in usados and _centro_dentro(q, c) and _centro_dentro(c, q):
                usados.add(i)
                acertos += 1
                break
    prec = acertos / len(previstos) if previstos else 0.0
    rev = acertos / len(certos) if certos else 0.0
    return 0.0 if prec + rev == 0 else 2 * prec * rev / (prec + rev)


def nota(previstos, certos, limiar=0.5):
    """F1 de objetos: casa cada objeto certo com o previsto de maior sobreposição (IoU >= limiar)."""
    if not certos and not previstos:
        return 1.0
    usados, acertos = set(), 0
    for c in certos:
        melhor, k = 0.0, -1
        for i, q in enumerate(previstos):
            if i not in usados:
                v = _iou(q, c)
                if v > melhor:
                    melhor, k = v, i
        if k >= 0 and melhor >= limiar:
            usados.add(k)
            acertos += 1
    prec = acertos / len(previstos) if previstos else 0.0
    rev = acertos / len(certos) if certos else 0.0
    return 0.0 if prec + rev == 0 else 2 * prec * rev / (prec + rev)


def nota_total(previstos, certos):
    """O que o aprendizado persegue: separar certo (peso 1) e a caixa no tamanho que a pessoa marca (peso 0,25)."""
    return (nota_separacao(previstos, certos) + 0.25 * nota(previstos, certos)) / 1.25


# ---------------------------------------------------------------- aprender com a correção
def _ler_img(caminho):
    return cv2.imdecode(np.fromfile(caminho, np.uint8), cv2.IMREAD_COLOR)


def exemplos(arq=None):
    arq = arq or ARQ_EXEMPLOS
    if not os.path.exists(arq):
        return []
    out = []
    with open(arq, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except Exception:
                    pass
    return out


def ajustar(lista, base=None, voltas=2, protegidos=None):
    """Acha os parâmetros com a maior nota média em TODAS as correções da lista.
    Busca um parâmetro de cada vez (rápido o bastante para o botão "ensinar"); empate = fica o que já estava."""
    cache = {}
    protegidos = [ex for ex in (exemplos(ARQ_CONFERENCIA) if protegidos is None else protegidos) if os.path.exists(ex["imagem"])]
    for ex in lista + protegidos:
        if ex["imagem"] not in cache:
            cache[ex["imagem"]] = _ler_img(ex["imagem"])

    def notas(p, L=lista):
        return [nota_total([o["caixa"] for o in separar(cache[ex["imagem"]], ex["selecao"], p)], ex["certos"]) for ex in L]

    p = dict(base or parametros())
    atual = notas(p)
    prot = notas(p, protegidos)
    melhor = sum(atual) / max(1, len(atual))
    for _ in range(voltas):
        mudou = False
        for k, vals in GRADE.items():
            for v in vals:
                if v == p[k]:
                    continue
                q = dict(p, **{k: v})
                ns = notas(q)
                s = sum(ns) / max(1, len(ns))
                # REGRA "só fica o que sobe": a média tem de subir e nenhuma correção guardada pode piorar
                if s > melhor + 1e-9 and all(n >= a - 1e-9 for n, a in zip(ns, atual)):
                    np_ = notas(q, protegidos)
                    if all(n >= a - 1e-9 for n, a in zip(np_, prot)):   # nem os casos de conferência pioram
                        melhor, p, atual, prot, mudou = s, q, ns, np_, True
        if not mudou:
            break
    return melhor, p


def aprender(imagem, selecao, certos, proposta=None, origem="doug"):
    """Guarda a correção (objetos certos dentro da seleção) e reajusta os parâmetros com todas as correções.
    imagem = caminho da imagem; selecao e certos em 0..1 [x,y,w,h]."""
    os.makedirs(PASTA_AP, exist_ok=True)
    ex = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), origem=origem, imagem=os.path.abspath(imagem),
              selecao=list(selecao), certos=[list(c) for c in certos], proposta=proposta)
    with open(ARQ_EXEMPLOS, "a", encoding="utf-8") as f:
        f.write(json.dumps(ex, ensure_ascii=False) + "\n")
    lista = exemplos()
    antes = parametros()
    img = _ler_img(imagem)
    nota_antes = nota_total([o["caixa"] for o in separar(img, selecao, antes)], certos)
    s, p = ajustar(lista, antes)
    with open(ARQ_PARAM, "w", encoding="utf-8") as f:
        json.dump(dict(atualizado=ex["quando"], exemplos=len(lista), nota_media=round(s, 4),
                       parametros={k: p[k] for k in PADRAO}), f, ensure_ascii=False, indent=1)
    # memória: os parâmetros que acertam ESTA correção ficam guardados com a "cara" da área;
    # numa área nova parecida (outra imagem), a separação usa esses parâmetros
    s1, p1 = ajustar([ex], p, protegidos=[])
    H_, W_ = img.shape[:2]
    x, y, w, h = selecao
    roi = img[int(y * H_):int((y + h) * H_), int(x * W_):int((x + w) * W_)]
    mem = memoria()
    mem.append(dict(caso="%s %s" % (ex["quando"], origem), imagem=ex["imagem"], selecao=ex["selecao"],
                    assinatura=assinatura(roi, W_), parametros={k: p1[k] for k in PADRAO}, nota=round(s1, 3)))
    with open(ARQ_MEMORIA, "w", encoding="utf-8") as f:
        json.dump(mem, f, ensure_ascii=False, indent=1)
    nota_depois = nota_total([o["caixa"] for o in separar(img, selecao)], certos)
    return dict(ok=True, exemplos=len(lista), nota_antes=round(nota_antes, 3), nota_depois=round(nota_depois, 3),
                nota_media_todas=round(s, 3), parametros={k: p[k] for k in PADRAO}, memoria=len(mem))
