# -*- coding: utf-8 -*-
"""(30/11, pedido do doug) CATÁLOGO DE ELEMENTOS — a varredura completa da página.

"Ele detecta cada um dos elementos no site inteiro, escaneia a imagem parte a parte, cataloga tudo; a partir do catálogo
identifica o padrão do site e decide o que vai transformar no quê. Tem que detectar imagens, separar tudo, inclusive as
imagens, até o plano de fundo." (doug, 30/11)

O que faz (só OpenCV + numpy; o detector aprendido usa sklearn; nenhum modelo de IA de fora):
  1. traz o que a análise do CIS já achou (texto, botão, campo, cartão, painel, esfera...) com a classe do catálogo;
  2. varre a imagem inteira e acrescenta o que faltava: plano de fundo, faixas/seções de fundo, janela, imagens/fotos
     (inclusive a imagem de FUNDO de uma seção, com texto por cima), ícones, logo, blocos de texto, listas (itens
     repetidos), separadores;
  3. o DETECTOR APRENDIDO (catalogo_aprender.py, treinado com as caixas que o doug marcou no aval e o CIS não tinha
     achado) propõe o que a varredura ainda não viu;
  4. resume o PADRÃO do site e diz o que cada item VIRA no site.

Não apaga nem muda nada da análise: devolve uma lista à parte (analise["catalogo"]). Classe nova só passa a influenciar
o site quando for medida e ligada em INFLUI.
(01/12, rodada 2) ligar_no_site(): o gerador chama antes de montar o site; os itens das classes em INFLUI que a análise
não tinha viram elementos (origem "catalogo"), com as regras gerais tiradas das marcações do doug (cada palavra da fileira
de menu/categorias é um botão; cada foto da grade é link; fileira de desenhos e setas do carrossel são botões). Medido em
sites gerados de verdade (bancada BANCADA_CATALOGO/rodada2 do E:, relatório RELATORIO_RODADA2.md). Opção do gerador "catalogo".
Autoria: infraestrutura escrita pelo Claude (30/11 e 01/12), não aprendizado autônomo do Nerael.
"""
import os
import pickle

import cv2
import numpy as np

VERSAO = "catalogo_v2_01dez"
AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ_MODELO = os.path.join(AQUI, "aprendizado", "catalogo_modelo.pkl")
LIM_ICONE = 0.5           # (30/11) validação cruzada
LIM_ICONE_IRMAO = 0.15    # (01/12, rodada 2) ícone com irmão do mesmo tamanho na mesma fileira
INFLUI = {"botao", "icone", "lista"}            # (01/12, rodada 2) classes do catálogo que mudam o site: medidas na bancada (só fica o que sobe)

NOMES = dict(fundo="plano de fundo", faixa="faixa de fundo", imagem="imagem/foto", imagem_fundo="imagem de fundo",
             icone="ícone", logo="logo", texto="texto", bloco="bloco de texto", botao="botão", campo="campo",
             cartao="cartão", lista="lista", separador="separador", decoracao="decoração", janela="janela do site")
VIRA = dict(fundo="cor/imagem de fundo da página", faixa="seção (div) com o fundo recortado", janela="moldura da página",
            imagem="imagem recortada (<img>)", imagem_fundo="imagem de fundo da seção (CSS background)",
            icone="ícone recortado", logo="logo (link para o início)", texto="texto editável", bloco="parágrafo editável",
            botao="botão", campo="campo de formulário", cartao="cartão", lista="lista de itens repetidos",
            separador="linha divisória", decoracao="enfeite (efeito)")
DECOR = {"esfera", "nuvem", "planeta", "estrela", "particula", "seta", "trajetoria", "efeito", "plasma", "galaxia",
         "aneis", "orbita", "vento", "pulso_raio"}


# ------------------------------------------------------------------ utilidades de caixa (fração da imagem)
def _area(b):
    return max(0.0, b[2]) * max(0.0, b[3])


def _inter(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return ix * iy


def iou(a, b):
    i = _inter(a, b)
    return i / max(1e-9, _area(a) + _area(b) - i)


def _dentro(a, b):
    """fração de a que está dentro de b"""
    return _inter(a, b) / max(1e-9, _area(a))


def _uniao(bs):
    x0 = min(b[0] for b in bs); y0 = min(b[1] for b in bs)
    x1 = max(b[0] + b[2] for b in bs); y1 = max(b[1] + b[3] for b in bs)
    return [x0, y0, x1 - x0, y1 - y0]


def _n(b, W, H):
    return [round(float(b[0]) / W, 4), round(float(b[1]) / H, 4), round(float(b[2]) / W, 4), round(float(b[3]) / H, 4)]


# ------------------------------------------------------------------ 1. o que a análise do CIS já achou
def classe_do_cis(e):
    t = e.get("tipo")
    if e.get("acao") == "topo":
        return "logo"
    if t == "texto":
        return "texto"
    if t == "botao":
        return "botao"
    if t == "botao_icone":
        return "icone"
    if t == "campo":
        return "campo"
    if t == "cartao":
        return "imagem" if e.get("acao") == "ampliar" else "cartao"
    if t in ("painel", "info"):
        cx = e.get("caixa") or [0, 0, 0, 0]
        return "faixa" if cx[2] >= 0.85 else "cartao"
    if t == "imagem":
        return "imagem"
    if t == "area":
        return "lista"
    if t in DECOR:
        return "decoracao"
    if t in ("deslizante", "chave", "barra_jogo", "vaga"):
        return "botao"
    return None


def do_cis(elementos):
    out = []
    for e in elementos or []:
        if not e.get("caixa") or e.get("origem") == "aval_doug":
            continue
        ign = e.get("ignorar") and "trocado pela marcação do doug" not in str(e.get("revisao") or "")
        if ign and e.get("tipo") != "texto":
            continue                    # (texto que a análise ignorou continua sendo texto da página: o doug marcou títulos assim)
        c = classe_do_cis(e)
        if not c:
            continue
        out.append(dict(classe=c, caixa=[round(float(v), 4) for v in e["caixa"][:4]], origem="cis:%s" % e.get("tipo"),
                        ref=e.get("id"), texto=str(e.get("texto") or "")[:40], conf=1.0,
                        clicavel=e.get("tipo") in ("botao", "botao_icone", "campo", "cartao") or bool(e.get("acao"))))
        if ign:
            out[-1]["obs"] = "a análise tinha ignorado este texto"
    return out


def tipo_errado(itens):
    """(30/11 13:31, regra do doug) esfera/enfeite PEQUENO do CIS no mesmo lugar de um ícone da varredura = botão de ícone
    (item 4: o botão redondo com seta perto de "Join the Crew!" era esfera). O item do CIS muda de classe no catálogo e o
    ícone repetido sai."""
    tira = set()
    for d in itens:
        if d["classe"] != "decoracao" or d["caixa"][2] * d["caixa"][3] > 0.01:
            continue
        for k, ic in enumerate(itens):
            if ic["classe"] == "icone" and not ic["origem"].startswith("cis") and iou(d["caixa"], ic["caixa"]) >= 0.5:
                d["classe"] = "icone"; d["clicavel"] = True
                d["obs"] = "o CIS achou %s; pela forma é ícone/botão" % d["origem"].split(":")[-1]
                tira.add(k)
                break
    return [it for k, it in enumerate(itens) if k not in tira]


# ------------------------------------------------------------------ preparo
def _preparar(img, lado=800):
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    H, W = img.shape[:2]
    f = min(1.0, float(lado) / max(H, W))
    im = cv2.resize(img, (max(8, int(W * f)), max(8, int(H * f))), interpolation=cv2.INTER_AREA) if f < 1 else img.copy()
    return im, f


def _lab(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)


# ------------------------------------------------------------------ 2a. faixas (seções) e janela
def _corridas(v):
    """maior corrida de True num vetor: (início, fim)"""
    if not v.any():
        return 0, 0
    d = np.diff(np.concatenate([[0], v.astype(np.int8), [0]]))
    ini = np.where(d == 1)[0]; fim = np.where(d == -1)[0]
    k = int(np.argmax(fim - ini))
    return int(ini[k]), int(fim[k])


def faixas(im, lab=None):
    H, W = im.shape[:2]
    lab = _lab(im) if lab is None else lab
    g = 3
    d = np.linalg.norm(lab[2 * g:] - lab[:-2 * g], axis=2)          # linha y+g: diferença entre y e y+2g
    forte = d > 14
    frac = np.zeros(H, np.float32)
    runs = [(0, 0)] * H
    for y in range(forte.shape[0]):
        a, b = _corridas(forte[y])
        frac[y + g] = (b - a) / float(W)
        runs[y + g] = (a, b)
    cand = []
    for y in range(g + 1, H - g - 1):
        if frac[y] < 0.88 or frac[y] < frac[y - 1] or frac[y] < frac[y + 1]:      # seção atravessa a página inteira
            continue
        viz = np.concatenate([frac[max(0, y - 14):max(0, y - 6)], frac[y + 6:y + 14]])
        if viz.size and np.median(viz) > 0.30:        # área cheia de textura (foto): não é borda de seção
            continue
        cand.append(y)
    lin = []
    for y in cand:
        if lin and y - lin[-1] < max(4, 0.012 * H):
            if frac[y] > frac[lin[-1]]:
                lin[-1] = y
            continue
        lin.append(y)
    out = []
    cortes = [0] + lin + [H]
    for i in range(len(cortes) - 1):
        y0, y1 = cortes[i], cortes[i + 1]
        if y1 - y0 < 0.03 * H or (y0 == 0 and y1 == H):
            continue
        rs = [runs[y] for y in (y0, y1) if 0 < y < H]
        x0 = min(r[0] for r in rs); x1 = max(r[1] for r in rs)
        if x1 - x0 < 0.5 * W:
            continue
        out.append(dict(classe="faixa", caixa=_n([x0, y0, x1 - x0, y1 - y0], W, H), conf=0.6, origem="varredura:faixa"))
    return out, lin


def retangulos(im, amin=0.004, amax=0.97, ret=0.86):
    """contornos quase retangulares (janela, cartões, molduras de foto) em px da imagem pequena"""
    H, W = im.shape[:2]
    v = cv2.GaussianBlur(im.max(axis=2), (3, 3), 0)
    out = []
    for t0, t1 in ((25, 70), (50, 140)):
        e = cv2.Canny(v, t0, t1)
        e = cv2.dilate(e, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for c in cs:
            x, y, w, h = cv2.boundingRect(c)
            a = w * h
            if a < amin * W * H or a > amax * W * H or w < 8 or h < 8:
                continue
            if cv2.contourArea(c) < ret * a:
                continue
            if any(iou([x, y, w, h], o) > 0.9 for o in out):
                continue
            out.append([x, y, w, h])
    return out


# ------------------------------------------------------------------ 2b. imagens / fotos
def mapa_foto(im, lab=None):
    """1 onde a imagem tem textura de foto/ilustração (variação contínua de cor), 0 no liso de interface"""
    H, W = im.shape[:2]
    lab = _lab(im) if lab is None else lab
    gx = cv2.Sobel(lab[..., 0], cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(lab[..., 0], cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    k = max(7, (min(H, W) // 30) | 1)
    meio = ((mag > 10) & (mag < 160)).astype(np.float32)
    dens = cv2.blur(meio, (k, k))
    m1 = cv2.blur(lab, (k, k)); m2 = cv2.blur(lab * lab, (k, k))
    std = np.sqrt(np.maximum(0, m2 - m1 * m1)).sum(axis=2)
    return ((dens > 0.30) & (std > 14)).astype(np.uint8), dens, std


def imagens(im, textos_px, lab=None, P=None):
    H, W = im.shape[:2]
    if P is None:
        P, dens, std = mapa_foto(im, lab)
    P = P.copy()
    # texto por cima: vira "desconhecido" e é preenchido pelo anel em volta (texto sobre foto continua foto)
    for (x, y, w, h) in textos_px:
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            continue
        p = max(3, int(0.5 * h))
        a0, b0, a1, b1 = max(0, x0 - p), max(0, y0 - p), min(W, x1 + p), min(H, y1 + p)
        anel = P[b0:b1, a0:a1].astype(np.float32).sum() - P[y0:y1, x0:x1].sum()
        na = max(1, (b1 - b0) * (a1 - a0) - (y1 - y0) * (x1 - x0))
        P[y0:y1, x0:x1] = 1 if anel / na > 0.55 else 0
    k = max(3, int(0.012 * min(H, W)))
    P = cv2.morphologyEx(P, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    P = cv2.morphologyEx(P, cv2.MORPH_CLOSE, np.ones((2 * k + 1, 2 * k + 1), np.uint8))
    cs, _ = cv2.findContours(P, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        a = cv2.contourArea(c)
        if w * h < 0.006 * W * H or min(w, h) < 0.04 * min(W, H):
            continue
        if a < 0.45 * w * h:
            continue
        out.append(dict(px=[x, y, w, h], cheio=a / float(w * h)))
    return out, P


# ------------------------------------------------------------------ 2c. ícones (e texto que o leitor não leu)
def manchas(im, lab=None):
    H, W = im.shape[:2]
    lab = _lab(im) if lab is None else lab
    k = max(15, (int(0.09 * min(H, W)) | 1))
    k = min(k, 51)
    bg = cv2.medianBlur(im, k)
    d = np.linalg.norm(lab - _lab(bg), axis=2)
    fg = (d > 30).astype(np.uint8)
    fg = cv2.dilate(fg, np.ones((3, 3), np.uint8))
    n, lb, st, cen = cv2.connectedComponentsWithStats(fg, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        out.append([int(x), int(y), int(w), int(h), int(a)])
    return out, fg


def icones(im, f, ocupados_px, fotos_px, lab=None):
    """manchas pequenas e compactas, fora de texto lido; em fila com a mesma altura e pouco espaço = texto não lido"""
    H, W = im.shape[:2]
    ms, fg = manchas(im, lab)
    s = min(H, W)
    smin = max(6, 0.03 * s); smax = 0.14 * s
    cand = []
    for x, y, w, h, a in ms:
        L = max(w, h)
        if L < smin or L > smax or min(w, h) < 0.35 * L:
            continue
        if a < 0.15 * w * h:
            continue
        if x <= 1 or y <= 1 or x + w >= W - 1 or y + h >= H - 1:
            continue
        b = [x, y, w, h]
        if any(_dentro(b, o) > 0.35 for o in ocupados_px):
            continue
        cand.append(b)
    # fila de manchas da mesma altura coladas = palavra que o leitor não leu
    texto, icon = [], []
    for b in cand:
        viz = [c for c in cand if c is not b and abs((c[1] + c[3] / 2) - (b[1] + b[3] / 2)) < 0.3 * b[3]
               and abs(c[3] - b[3]) < 0.35 * b[3] and min(abs(c[0] - (b[0] + b[2])), abs(b[0] - (c[0] + c[2]))) < 0.8 * b[3]]
        (texto if len(viz) >= 2 else icon).append(b)
    out = []
    for b in icon:
        # dentro de foto grande: é pedaço da foto, não ícone
        if any(_dentro(b, p) > 0.6 and p[2] * p[3] > 9 * b[2] * b[3] for p in fotos_px):
            continue
        out.append(b)
    return out, texto


# ------------------------------------------------------------------ 2d. separadores
def separadores(im, lab=None):
    H, W = im.shape[:2]
    lab = _lab(im) if lab is None else lab
    out = []
    L = lab[..., 0]
    for y in range(3, H - 3):
        viz = 0.5 * (L[y - 3] + L[y + 3])
        lin = np.abs(L[y] - viz) > 10
        lin &= np.abs(L[y - 3] - L[y + 3]) < 6
        a, b = _corridas(lin)
        if b - a >= 0.3 * W:
            if out and y - (out[-1][1] + out[-1][3]) <= 2 and abs(out[-1][0] - a) < 4:
                out[-1][3] = y + 1 - out[-1][1]
                continue
            out.append([a, y, b - a, 1])
    return [o for o in out if o[3] <= 4]


# ------------------------------------------------------------------ 2e. listas (itens repetidos)
def listas(itens):
    """3 ou mais itens parecidos alinhados (linha ou coluna) com espaço regular = lista"""
    out = []
    base = [it for it in itens if it["classe"] in ("botao", "cartao", "imagem", "icone", "campo") and it["caixa"][2] * it["caixa"][3] < 0.25]
    usados = set()
    for eixo in (0, 1):                 # 0 = linha (mesma altura), 1 = coluna (mesmo x)
        for i, a in enumerate(base):
            if (eixo, i) in usados:
                continue
            ca = a["caixa"]
            grupo = [i]
            for j, b in enumerate(base):
                if j == i:
                    continue
                cb = b["caixa"]
                if b["classe"] != a["classe"] and {a["classe"], b["classe"]} != {"botao", "icone"}:
                    continue
                if eixo == 0:
                    ok = abs((ca[1] + ca[3] / 2) - (cb[1] + cb[3] / 2)) < 0.35 * max(ca[3], cb[3]) and 0.6 < cb[3] / max(1e-6, ca[3]) < 1.65
                else:
                    ok = abs(ca[0] - cb[0]) < 0.25 * max(ca[2], cb[2]) and 0.6 < cb[2] / max(1e-6, ca[2]) < 1.65
                if ok:
                    grupo.append(j)
            # (01/12, rodada 2) item com o centro DENTRO de outro do grupo (ícone dentro do botão) não é outro item da lista
            grupo = [k for k in grupo if not any(k2 != k and _area(base[k2]["caixa"]) > _area(base[k]["caixa"]) and
                                                 _ponto_em(_centro(base[k]["caixa"]), base[k2]["caixa"]) for k2 in grupo)]
            if len(grupo) < 3:
                continue
            cx = sorted([base[k]["caixa"] for k in grupo], key=lambda c: c[eixo])
            gaps = [cx[k + 1][eixo] - (cx[k][eixo] + cx[k][eixo + 2]) for k in range(len(cx) - 1)]
            tam = np.mean([c[eixo + 2] for c in cx])
            if max(gaps) > 3.0 * tam + 0.02 or min(gaps) < -0.3 * tam:
                continue
            if np.std(gaps) > 0.6 * max(1e-6, np.mean(np.abs(gaps))) + 0.01:
                continue
            for k in grupo:
                usados.add((eixo, k))
            u = _uniao(cx)
            if any(iou(u, o["caixa"]) > 0.6 for o in out):
                continue
            out.append(dict(classe="lista", caixa=[round(v, 4) for v in u], conf=0.6, origem="varredura:lista",
                            subtipo="linha" if eixo == 0 else "coluna", n_itens=len(grupo)))
    return out


# ------------------------------------------------------------------ 2f. blocos de texto e logo
def blocos(textos):
    ts = sorted([t for t in textos], key=lambda t: t["caixa"][1])
    out, usado = [], set()
    for i, a in enumerate(ts):
        if i in usado:
            continue
        g = [a]; usado.add(i)
        for j in range(i + 1, len(ts)):
            if j in usado:
                continue
            b = ts[j]; u = g[-1]["caixa"]; cb = b["caixa"]
            h = u[3]
            if cb[1] - (u[1] + u[3]) > 1.0 * h or abs(cb[3] - h) > 0.45 * h:
                continue
            if abs(cb[0] - u[0]) > 0.04 and abs((cb[0] + cb[2] / 2) - (u[0] + u[2] / 2)) > 0.04:
                continue
            g.append(b); usado.add(j)
        if len(g) >= 2:
            out.append(dict(classe="bloco", caixa=[round(v, 4) for v in _uniao([t["caixa"] for t in g])], conf=0.7,
                            origem="varredura:bloco", n_linhas=len(g)))
    return out


def logo(itens, icones_n):
    """ícone colado à esquerda de um nome curto no alto da página = logo (só um)"""
    if any(it["classe"] == "logo" for it in itens):
        return []
    textos = [it for it in itens if it["classe"] in ("texto", "botao") and it.get("texto") and len(str(it["texto"]).split()) <= 3]
    for ic in sorted(icones_n, key=lambda b: b[0]):
        if ic[1] + ic[3] / 2 > 0.25 or ic[0] > 0.4:
            continue
        for t in textos:
            c = t["caixa"]
            sob = min(ic[1] + ic[3], c[1] + c[3]) - max(ic[1], c[1])
            if sob < 0.5 * min(ic[3], c[3]):
                continue
            gap = c[0] - (ic[0] + ic[2])
            if -0.2 * ic[2] <= gap <= 1.5 * ic[2] + 0.01 and c[0] + c[2] < 0.55:
                return [dict(classe="logo", caixa=[round(v, 4) for v in _uniao([ic, c])], conf=0.6, origem="varredura:logo",
                             texto=t.get("texto"))]
    return []


# ------------------------------------------------------------------ 2g. cartões repetidos e objetos (produto/ilustração)
def cartoes(im, conteudo_n):
    """retângulos parecidos, lado a lado (ou um embaixo do outro), cada um com conteúdo dentro = cartões"""
    H, W = im.shape[:2]
    rs = [r for r in retangulos(im, amin=0.004, amax=0.30, ret=0.85) if min(r[2], r[3]) >= 0.04 * min(H, W)]
    out = []
    for i, a in enumerate(rs):
        irm = [b for j, b in enumerate(rs) if j != i and iou(a, b) < 0.2 and 0.8 < b[2] / float(a[2]) < 1.25 and 0.8 < b[3] / float(a[3]) < 1.25
               and (abs(b[1] - a[1]) < 0.15 * a[3] or abs(b[0] - a[0]) < 0.15 * a[2])]
        if not irm:
            continue
        an = _n(a, W, H)
        if not any(_dentro(c, an) > 0.8 for c in conteudo_n):
            continue
        if any(iou(an, o["caixa"]) > 0.7 for o in out):
            continue
        out.append(dict(classe="cartao", caixa=an, conf=0.55, origem="varredura:cartao", irmaos=len(irm)))
    return out


def objetos(im, lab, tmask_n):
    """produto/ilustração em fundo liso (a foto do batom, o fone, o celular): mancha média, sombreada e colorida"""
    H, W = im.shape[:2]
    s = min(H, W)
    k = min(99, (int(0.35 * s) | 1))
    bg = cv2.medianBlur(im, k if k >= 3 else 3) if k <= 255 else im
    d = np.linalg.norm(lab - _lab(bg), axis=2)
    fg = (d > 22).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lb, st, cen = cv2.connectedComponentsWithStats(fg, 8)
    out = []
    L = lab[..., 0]
    for i in range(1, n):
        x, y, w, h, a = st[i]
        M = max(w, h)
        if M < 0.12 * s or M > 0.9 * s or min(w, h) < 0.3 * M or a < 0.25 * w * h:
            continue
        b = [x, y, w, h]; bn = _n(b, W, H)
        if sum(_dentro(t, bn) > 0.6 for t in tmask_n) >= 2 or any(_dentro(bn, t) > 0.5 for t in tmask_n):
            continue
        m = lb[y:y + h, x:x + w] == i
        q = (im[y:y + h, x:x + w][m] // 32).astype(np.int32)
        ncor = len(np.unique(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]))
        if L[y:y + h, x:x + w][m].std() < 16 or ncor < 10:
            continue
        out.append(dict(classe="imagem", subtipo="objeto", caixa=bn, conf=0.5, origem="varredura:objeto"))
    return out


def cartoes_foto_legenda(itens):
    """(01/12, rodada 2) FOTO COM LEGENDA LOGO EMBAIXO, repetida na mesma fileira = CARTÃO (item 20: os cartões dos jogos
    que o doug marcou; item 8: produto + nome + preço). Só quando há 2 ou mais iguais lado a lado (cartão se repete)."""
    fotos = [it for it in itens if it["classe"] == "imagem" and it.get("subtipo") != "fundo" and 0.004 <= _area(it["caixa"]) < 0.2]
    leg = [it for it in itens if it["classe"] in ("texto", "botao") and it.get("texto")]
    cand = []
    for f in fotos:
        c = f["caixa"]
        abaixo = [t for t in leg if c[0] - 0.1 * c[2] <= t["caixa"][0] + t["caixa"][2] / 2 <= c[0] + 1.1 * c[2]
                  and c[1] + 0.75 * c[3] <= t["caixa"][1] <= c[1] + c[3] + 0.6 * c[3] and t["caixa"][2] <= 1.2 * c[2]]
        if not abaixo:
            continue
        u = _uniao([c] + [t["caixa"] for t in abaixo])
        if u[3] > 2.2 * c[3]:
            continue
        cand.append(u)
    out = []
    for a in cand:
        irm = [b for b in cand if b is not a and iou(a, b) < 0.2 and abs((a[1] + a[3] / 2) - (b[1] + b[3] / 2)) < 0.3 * a[3]
               and 0.7 < b[2] / max(1e-6, a[2]) < 1.4 and 0.7 < b[3] / max(1e-6, a[3]) < 1.4]
        if not irm:
            continue
        if any(iou(a, it["caixa"]) > 0.5 for it in itens if it["classe"] == "cartao") or any(iou(a, o["caixa"]) > 0.5 for o in out):
            continue
        out.append(dict(classe="cartao", caixa=[round(v, 4) for v in a], conf=0.6, origem="varredura:cartao_foto",
                        obs="foto com legenda embaixo, repetida na fileira"))
    return out


def campos_pela_forma(im, lab, itens):
    """(01/12, regra do doug tirada das marcações dos sites 9, 18, 22, 24: "text box", "check box", "campo de nome", "campo
    para email") CAMPO pela forma: retângulo largo e baixo, de borda fina e miolo liso, com o texto (o que se digita ou o
    rótulo de dentro) encostado à ESQUERDA ou vazio — botão tem o texto no meio; e CAIXINHA de marcar: quadradinho do tamanho
    da letra, logo à esquerda de um texto curto, repetido em coluna."""
    H, W = im.shape[:2]
    L = lab[..., 0]
    tx = [it for it in itens if it["classe"] == "texto"]
    hs = sorted(t["caixa"][3] * H for t in tx) or [0.02 * H]
    hmed = hs[len(hs) // 2]
    ocup = [it["caixa"] for it in itens if it["classe"] in ("botao", "campo", "icone", "imagem", "cartao") and it["origem"].startswith("cis")]
    out = []
    for r in retangulos(im, amin=0.0004, amax=0.2, ret=0.85):
        x, y, w, h = r
        bn = _n(r, W, H)
        if any(iou(bn, o) > 0.4 for o in ocup) or any(iou(bn, o["caixa"]) > 0.5 for o in out):
            continue
        d = max(2, int(0.15 * min(w, h)))
        miolo = L[y + d:y + h - d, x + d:x + w - d]
        if miolo.size == 0:
            continue
        dentro = [t for t in tx if _dentro(t["caixa"], bn) > 0.7]
        if w >= 4 * h and 1.3 * hmed <= h <= 4.5 * hmed and w >= 0.2 * W:
            # text box: texto à esquerda (placeholder) ou nenhum; miolo liso fora do texto
            if dentro and not all((t["caixa"][0] - bn[0]) < 0.12 * bn[2] and (t["caixa"][0] + t["caixa"][2] / 2) < bn[0] + 0.45 * bn[2] for t in dentro):
                continue
            m = np.ones(miolo.shape, bool)
            for t in dentro:
                c = t["caixa"]
                a0, b0 = int(c[0] * W) - x - d, int(c[1] * H) - y - d
                m[max(0, b0):max(0, b0 + int(c[3] * H) + 1), max(0, a0):max(0, a0 + int(c[2] * W) + 1)] = False
            if m.sum() < 0.3 * m.size or L[y + d:y + h - d, x + d:x + w - d][m].std() > 10:
                continue
            out.append(dict(classe="campo", subtipo="texto", caixa=bn, conf=0.7, origem="varredura:campo",
                            obs="caixa de texto pela forma (texto à esquerda ou vazia)"))
        elif 0.6 * hmed <= min(w, h) and max(w, h) <= 1.8 * hmed and 0.75 <= w / float(h) <= 1.33 and not dentro:
            # check box: quadradinho logo à esquerda de um texto curto
            viz = [t for t in tx if abs((t["caixa"][1] + t["caixa"][3] / 2) - (bn[1] + bn[3] / 2)) < 0.5 * bn[3]
                   and 0 <= (t["caixa"][0] - (bn[0] + bn[2])) * W <= 1.5 * hmed]
            if not viz or miolo.std() > 25:
                continue
            out.append(dict(classe="campo", subtipo="marcar", caixa=bn, conf=0.6, origem="varredura:campo",
                            obs="caixinha de marcar pela forma (quadradinho antes do texto)", _rot=viz[0]["caixa"]))
    # caixinha de marcar só vale em coluna (2 ou mais alinhadas) — uma solta costuma ser ícone
    marc = [o for o in out if o.get("subtipo") == "marcar"]
    fica = [o for o in out if o.get("subtipo") != "marcar"]
    for o in marc:
        if any(q is not o and abs(q["caixa"][0] - o["caixa"][0]) < o["caixa"][2] for q in marc):
            fica.append(o)
    for o in fica:
        o.pop("_rot", None)
    return fica


def listas_de_palavras(itens, W, H):
    """(01/12, regra do doug tirada das marcações dos sites 25, 26, 28: "cada palavra ou conjunto é um botão neste padrão",
    "4 botões aqui", "cada um é clicável") FILEIRA de 3 ou mais textos curtos (até 3 palavras) do mesmo tamanho, separados
    como itens (não como palavras de uma frase) e com espaço regular = menu/categorias: cada texto é um botão. COLUNA só
    com 5 ou mais (lista lateral de links); coluna de 4 ou menos costuma ser rótulo (o item 17 tem 4 rótulos de vantagens)."""
    tx = [it for it in itens if it["classe"] == "texto" and it.get("texto") and len(str(it["texto"]).split()) <= 3
          and len(str(it["texto"]).strip()) <= 28 and it["caixa"][2] * it["caixa"][3] < 0.02]
    out = []
    usados = set()
    for eixo in (0, 1):
        for i, a in enumerate(tx):
            if (eixo, i) in usados:
                continue
            ca = a["caixa"]; hp = ca[3] * H
            g = [i]
            for j, b in enumerate(tx):
                if j == i:
                    continue
                cb = b["caixa"]
                if not 0.7 < cb[3] / max(1e-6, ca[3]) < 1.43:
                    continue
                if eixo == 0 and abs((ca[1] + ca[3] / 2) - (cb[1] + cb[3] / 2)) * H < 0.35 * hp:
                    g.append(j)
                elif eixo == 1 and (abs(ca[0] - cb[0]) * W < 1.0 * hp or abs((ca[0] + ca[2] / 2) - (cb[0] + cb[2] / 2)) * W < 1.0 * hp):
                    g.append(j)
            cx = sorted([tx[k] for k in g], key=lambda t: t["caixa"][eixo])
            esc = W if eixo == 0 else H
            cad = [cx[0]]
            grupos = []
            for t in cx[1:]:
                p_ = cad[-1]["caixa"]
                gap = (t["caixa"][eixo] - (p_[eixo] + p_[eixo + 2])) * esc
                if (0.8 * hp <= gap <= 6 * hp) if eixo == 0 else (0.3 * hp <= gap <= 3.5 * hp):
                    cad.append(t)
                else:
                    grupos.append(cad); cad = [t]
            grupos.append(cad)
            for gr in grupos:
                if len(gr) < (3 if eixo == 0 else 5):
                    continue
                gaps = [(gr[k + 1]["caixa"][eixo] - (gr[k]["caixa"][eixo] + gr[k]["caixa"][eixo + 2])) * esc for k in range(len(gr) - 1)]
                if len(gaps) >= 2 and np.std(gaps) > 0.5 * np.mean(gaps):
                    continue
                for t in gr:
                    usados.add((eixo, tx.index(t)))
                u = _uniao([t["caixa"] for t in gr])
                if any(iou(u, o["caixa"]) > 0.5 for o in out):
                    continue
                out.append(dict(classe="lista", subtipo="palavras", caixa=[round(v, 4) for v in u], conf=0.7, origem="varredura:palavras",
                                n_itens=len(gr), membros=[dict(caixa=t["caixa"], texto=t.get("texto"), ref=t.get("ref")) for t in gr],
                                obs="cada palavra/conjunto é um botão neste padrão (regra do doug)"))
    return out


def cartao_pela_forma(itens):
    """(01/12, rodada 2) botão GRANDE do CIS que é, pela forma, um CARTÃO: tem foto/ícone e texto dentro, ou é irmão (mesmo
    tamanho, mesma fileira/coluna) de um cartão do CIS (itens 12 e 17: metade da fileira saiu botão, metade cartão). Continua
    clicável; só muda a classe no catálogo."""
    cis = [it for it in itens if it["origem"] in ("cis:botao", "cis:cartao")]
    conteudo = [it for it in itens if it["classe"] in ("imagem", "icone") and not it["origem"].startswith("cis")] +                [it for it in itens if it["origem"] in ("cis:botao_icone",)]
    textos = [it for it in itens if it["classe"] == "texto"]

    def irmaos(a):
        ca = a["caixa"]
        out = []
        for b in cis:
            if b is a:
                continue
            cb = b["caixa"]
            if not (0.75 < cb[2] / max(1e-6, ca[2]) < 1.33 and 0.75 < cb[3] / max(1e-6, ca[3]) < 1.33) or iou(ca, cb) > 0.2:
                continue
            if abs((ca[1] + ca[3] / 2) - (cb[1] + cb[3] / 2)) < 0.3 * ca[3] or abs((ca[0] + ca[2] / 2) - (cb[0] + cb[2] / 2)) < 0.3 * ca[2]:
                out.append(b)
        return out

    def com_foto(a):
        ca = a["caixa"]; A = _area(ca)
        tem_img = any(_dentro(c["caixa"], ca) > 0.7 and _area(c["caixa"]) >= 0.06 * A for c in conteudo)
        tem_txt = bool(str(a.get("texto") or "").strip()) or any(_dentro(t["caixa"], ca) > 0.7 for t in textos)
        return tem_img and tem_txt

    muda = []
    for a in cis:
        if a["classe"] != "botao":
            continue
        ca = a["caixa"]
        if _area(ca) < 0.008 or ca[3] < 0.05 or ca[2] < 0.08:
            continue
        ir = irmaos(a)
        if any(b["classe"] == "cartao" for b in ir) or (com_foto(a) and (not ir or sum(com_foto(b) for b in ir) >= len(ir) / 2.0)):
            muda.append(a)
    for a in muda:
        a["classe"] = "cartao"
        a["obs"] = "o CIS achou botão; pela forma (foto/ícone e texto, igual aos irmãos) é cartão"


# ------------------------------------------------------------------ 3. detector aprendido
_MOD = {}


def _modelo():
    if "m" not in _MOD:
        try:
            _MOD["m"] = pickle.load(open(ARQ_MODELO, "rb"))
        except Exception:
            _MOD["m"] = None
    return _MOD["m"]


def _aprendiz():
    try:
        import catalogo_aprender as CA
        return CA
    except Exception:
        return None


# ------------------------------------------------------------------ catálogo inteiro
def catalogar(img, elementos=None, usar_aprendido=True, modelo=None, so_cis=False):
    im, f = _preparar(img)
    H, W = im.shape[:2]
    lab = _lab(im)
    itens = do_cis(elementos)
    m = (modelo if modelo is not None else _modelo()) if usar_aprendido else None
    CA = _aprendiz() if m else None
    MP = pf = None
    if CA is not None:
        try:
            MP = CA.Mapas(im, elementos)
            pf = CA.mapa_foto(m["foto"], MP) if m.get("foto") is not None else None
        except Exception:
            CA = None
    if so_cis:
        return dict(versao=VERSAO, itens=_numerar(itens), padrao=padrao(itens))
    borda = np.concatenate([im[:4].reshape(-1, 3), im[-4:].reshape(-1, 3), im[:, :4].reshape(-1, 3), im[:, -4:].reshape(-1, 3)])
    itens.append(dict(classe="fundo", caixa=[0.0, 0.0, 1.0, 1.0], conf=1.0, origem="varredura:fundo",
                      cor=[int(v) for v in np.median(borda, axis=0)[::-1]]))
    # faixas e janela
    fx, _lin = faixas(im, lab)
    for r in retangulos(im, amin=0.30, amax=0.985):
        if r[2] >= 0.6 * W and r[3] >= 0.35 * H:
            fx.append(dict(classe="faixa", subtipo="janela", caixa=_n(r, W, H), conf=0.6, origem="varredura:janela"))
    corf = np.median(borda, axis=0)
    for a in fx:
        if any(iou(a["caixa"], b["caixa"]) > 0.6 for b in itens if b["classe"] == "faixa"):
            continue
        c = a["caixa"]
        if c[1] <= 0.01 or c[1] + c[3] >= 0.99:
            x, y, w, h = int(c[0] * W), int(c[1] * H), max(1, int(c[2] * W)), max(1, int(c[3] * H))
            reg = im[y:y + h, x:x + w].reshape(-1, 3).astype(np.float32)
            if np.abs(np.median(reg, axis=0) - corf).sum() < 30:
                continue                     # é a margem do plano de fundo, não uma seção
        itens.append(a)
    # textos (px) para as imagens e os ícones
    tx = [it for it in itens if it["classe"] in ("texto", "botao", "campo") and it.get("texto")]
    tx_px = [[int(c[0] * W), int(c[1] * H), int(c[2] * W), int(c[3] * H)] for c in (t["caixa"] for t in tx)]
    fotos = CA.prever_imagens(m, MP, pf, itens) if CA is not None else None
    aprendeu_img = fotos is not None
    if fotos is None:
        fotos, _P = imagens(im, [b for b in tx_px], lab, P=(pf > 0.5).astype(np.uint8) if pf is not None else None)
    fotos_px = []
    for ft in fotos:
        b = ft["px"]; bn = _n(b, W, H)
        fotos_px.append(b)
        dentro_txt = sum(_dentro(t["caixa"], bn) > 0.7 for t in tx)
        larga = bn[2] >= 0.8 and bn[3] >= 0.15
        sub = "fundo" if (dentro_txt >= 2 and (larga or _area(bn) > 0.2)) else None
        if any(iou(bn, it["caixa"]) > 0.5 for it in itens if it["classe"] == "imagem"):
            continue
        d = dict(classe="imagem", caixa=bn, conf=ft["conf"] if aprendeu_img else round(min(1.0, 0.4 + ft["cheio"] / 2), 2),
                 origem="aprendido:imagem" if aprendeu_img else "varredura:foto")
        if sub:
            d["subtipo"] = sub
        itens.append(d)
    tx_n = [t["caixa"] for t in tx]
    for o in ([] if aprendeu_img else objetos(im, lab, tx_n)):
        if any(iou(o["caixa"], it["caixa"]) > 0.4 or _dentro(o["caixa"], it["caixa"]) > 0.8 for it in itens if it["classe"] == "imagem"):
            continue
        itens.append(o)
    conteudo = tx_n + [it["caixa"] for it in itens if it["classe"] in ("imagem", "botao", "icone")]
    for c in cartoes(im, conteudo):
        if any(iou(c["caixa"], it["caixa"]) > 0.6 for it in itens if it["classe"] in ("cartao", "botao", "campo", "imagem")):
            continue
        itens.append(c)
    # ícones
    ocup = [[int(c[0] * W), int(c[1] * H), int(c[2] * W), int(c[3] * H)] for c in (it["caixa"] for it in itens if it["classe"] in ("texto", "botao", "campo", "icone", "logo"))]
    if CA is not None and m.get("icone") is not None:
        ci = CA.cand_icones(MP)
        pr = m["icone"].predict_proba(CA.feats_icones(MP, ci, pf))[:, 1] if ci else []
        ics = [c[:4] for c, p in zip(ci, pr) if p >= LIM_ICONE]
        conf_ic = {tuple(c[:4]): round(float(p), 2) for c, p in zip(ci, pr)}
        # (01/12, rodada 2) ÍCONES IRMÃOS: na fileira de ícones iguais (item 12: os 4 ícones dos cartões; 2 eram dados como
        # "não" por estarem dentro de um botão), o candidato do mesmo tamanho, na mesma linha e espaçado como os outros vale
        # com certeza menor
        for c, p in zip(ci, pr):
            if not (LIM_ICONE_IRMAO <= p < LIM_ICONE):
                continue
            x, y, w, h = c[:4]
            for q in ics:
                if 0.75 < q[2] / float(w) < 1.33 and 0.75 < q[3] / float(h) < 1.33 and abs((q[1] + q[3] / 2) - (y + h / 2)) < 0.25 * h                         and max(q[0] - (x + w), x - (q[0] + q[2])) > 1.5 * max(w, q[2]):
                    ics.append(c[:4])
                    break
    else:
        ics, txt_sem = icones(im, f, ocup, fotos_px, lab)
        conf_ic = {}
    ic_n = []
    for b in ics:
        bn = _n(b, W, H)
        ic_n.append(bn)
        if any(iou(bn, it["caixa"]) > 0.4 for it in itens if it["classe"] in ("icone", "botao", "logo")):
            continue
        itens.append(dict(classe="icone", caixa=bn, conf=conf_ic.get(tuple(b[:4]), 0.5), origem="aprendido:icone" if conf_ic else "varredura:icone"))
    ic_n += [it["caixa"] for it in itens if it["classe"] == "icone" and it["origem"].startswith("cis")]
    itens = tipo_errado(itens)
    itens += logo(itens, ic_n)
    itens += blocos([it for it in itens if it["classe"] == "texto"])
    for s in separadores(im, lab):
        bn = _n(s, W, H)
        if not any(_dentro(bn, it["caixa"]) > 0.5 for it in itens if it["classe"] in ("imagem", "botao", "campo", "texto")):
            itens.append(dict(classe="separador", caixa=bn, conf=0.5, origem="varredura:separador"))
    itens += cartoes_foto_legenda(itens)
    cartao_pela_forma(itens)
    itens += listas(itens)
    itens += listas_de_palavras(itens, W, H)
    itens += campos_pela_forma(im, lab, itens)
    if CA is not None:
        try:
            novos = CA.prever(m, im, elementos, itens, MP, pf)
        except Exception:
            novos = []
        for a in novos:
            if any(iou(a["caixa"], b["caixa"]) > 0.5 and (b["classe"] == a["classe"] or {a["classe"], b["classe"]} <= {"botao", "icone"})
                   and b.get("subtipo") != "palavras" for b in itens):
                continue
            itens.append(a)
    return dict(versao=VERSAO, itens=_numerar(itens), padrao=padrao(itens))


def _numerar(itens):
    for k, it in enumerate(itens):
        it["id"] = "k%d" % (k + 1)
        c = it["classe"]
        nome = NOMES.get(c, c)
        if c == "imagem" and it.get("subtipo") == "fundo":
            nome = NOMES["imagem_fundo"]; it["vira"] = VIRA["imagem_fundo"]
        elif c == "faixa" and it.get("subtipo") == "janela":
            nome = NOMES["janela"]; it["vira"] = VIRA["janela"]
        else:
            it["vira"] = VIRA.get(c, "")
        it["nome"] = nome
        it["catalogo"] = VERSAO
        it["influi"] = c in INFLUI
    return itens


def padrao(itens):
    """o PADRÃO do site a partir do catálogo: o que há e onde (para decidir o que vira o quê)"""
    cont = {}
    for it in itens:
        cont[it["classe"]] = cont.get(it["classe"], 0) + 1
    topo = [it for it in itens if it["caixa"][1] + it["caixa"][3] / 2 < 0.2 and it["classe"] in ("botao", "texto", "icone", "logo")]
    p = dict(contagem=cont,
             menu_no_topo=sum(it["classe"] in ("botao", "logo") for it in topo) >= 3,
             heroi_com_imagem_de_fundo=any(it["classe"] == "imagem" and it.get("subtipo") == "fundo" for it in itens),
             grade_de_imagens=sum(it["classe"] == "imagem" and it["caixa"][2] * it["caixa"][3] < 0.2 for it in itens) >= 2,
             formulario=cont.get("campo", 0) >= 2,
             listas=cont.get("lista", 0),
             faixas=cont.get("faixa", 0))
    p["resumo"] = ", ".join(k.replace("_", " ") for k in ("menu_no_topo", "heroi_com_imagem_de_fundo", "grade_de_imagens", "formulario") if p[k]) or "página simples"
    return p


# ------------------------------------------------------------------ 5. LIGAR NO SITE (01/12, rodada 2)
# Só as classes em INFLUI mudam o site, e só depois de medidas em sites gerados de verdade (bancada BANCADA_CATALOGO\rodada2):
# o item do catálogo que a análise não tinha vira um elemento do CIS (origem "catalogo"), com o desenho da imagem e a área
# de clique por cima (o gerador decide como em qualquer botão achado). O que ele não faz: refazer em cima do que o doug
# apagou (x) ou marcou, tapar um clicável que já existe, pôr clique na imagem de fundo.
TIPO_NO_SITE = dict(botao="botao", icone="botao_icone", cartao="cartao", imagem="cartao", campo="campo", lista="botao")
LIM_SITE = dict(botao=0.6, icone=0.5, cartao=0.6, imagem=0.8, campo=0.6)
_CLIC = ("botao", "botao_icone", "campo", "cartao", "esfera", "deslizante", "chave", "barra_jogo", "vaga")


def _centro(b):
    return b[0] + b[2] / 2, b[1] + b[3] / 2


def _ponto_em(p, b):
    return b[0] <= p[0] <= b[0] + b[2] and b[1] <= p[1] <= b[1] + b[3]


def _bate(a, b):
    """a e b são o mesmo lugar? (sobreposição ou um centro dentro do outro com tamanho parecido)"""
    if iou(a, b) >= 0.3:
        return True
    r = _area(a) / max(1e-9, _area(b))
    return _ponto_em(_centro(a), b) and _ponto_em(_centro(b), a) and 0.25 <= r <= 4


def _texto_a_direita(b, textos):
    """tem texto logo à direita de b, na mesma altura? (marcador de lista: ✓ Plano e organização)"""
    cy = b[1] + b[3] / 2
    return any(abs((t["caixa"][1] + t["caixa"][3] / 2) - cy) < 0.6 * max(b[3], t["caixa"][3]) and
               0 <= t["caixa"][0] - (b[0] + b[2]) <= 1.5 * b[2] + 0.01 for t in textos)


def _em_fileira(b, outros, n_min, asp, eixos=(0, 1)):
    """b faz parte de uma fileira (ou coluna) de n_min ou mais caixas do mesmo tamanho, separadas e com espaço regular?"""
    for eixo in eixos:
        g = [o for o in outros if 0.75 < o[2] / max(1e-6, b[2]) < 1.33 and 0.75 < o[3] / max(1e-6, b[3]) < 1.33
             and (abs((o[1] + o[3] / 2) - (b[1] + b[3] / 2)) < 0.3 * b[3] if eixo == 0 else abs((o[0] + o[2] / 2) - (b[0] + b[2] / 2)) < 0.3 * b[2])]
        g = sorted({tuple(o) for o in g} | {tuple(b)}, key=lambda o: o[eixo])
        if len(g) < n_min:
            continue
        gaps = [g[k + 1][eixo] - (g[k][eixo] + g[k][eixo + 2]) for k in range(len(g) - 1)]
        if min(gaps) < 0 or max(gaps) > 4 * (b[2] if eixo == 0 else b[3]) + 0.01:
            continue
        if len(gaps) >= 2 and np.std(gaps) > 0.6 * np.mean(gaps) + 0.005:
            continue
        return True
    return False


def _seta_carrossel(b, icones, asp):
    """seta de carrossel (regra do doug, sites 4, 17, 19): ícone colado na borda esquerda ou direita, com o par do outro lado
    na mesma altura"""
    cx, cy = _centro(b)
    if 0.12 < cx < 0.88:
        return False
    for o in icones:
        ox, oy = _centro(o)
        if (ox < 0.12) != (cx < 0.12) and (ox > 0.88 or ox < 0.12) and abs(oy - cy) < 0.6 * b[3] and 0.6 < o[3] / max(1e-6, b[3]) < 1.66:
            return True
    return False


def negativas_doug(trabalho):
    """caixas em que o doug clicou no x (qualquer marcação) na última avaliação deste trabalho: ali o catálogo não põe nada"""
    out = []
    if not trabalho:
        return out
    arq = os.path.join(AQUI, "aprendizado", "aval_doug.jsonl")
    if not os.path.isfile(arq):
        return out
    ult = None
    try:
        for ln in open(arq, encoding="utf-8"):
            if trabalho not in ln:
                continue
            try:
                r = __import__("json").loads(ln)
            except ValueError:
                continue
            if r.get("trabalho") == trabalho:
                ult = r
    except OSError:
        return out
    for c in (ult or {}).get("negativas") or []:
        cx = c.get("caixa") or []
        if len(cx) == 4:
            out.append([float(v) for v in cx])
    return out


def ligar_no_site(img, analise, trabalho=None, modelo=None, influi=None):
    """Põe no site (analise["elementos"]) os itens do catálogo das classes em INFLUI. Chamado pelo gerador antes de montar o
    site. Devolve os elementos postos. Idempotente: o que o catálogo pôs numa geração anterior sai antes (menos o que o doug
    mexeu)."""
    influi = INFLUI if influi is None else set(influi)
    els = analise.get("elementos")
    if not isinstance(els, list) or img is None:
        return []
    mexido = lambda e: e.get("manual") or e.get("editado") or e.get("editado_area")
    els[:] = [e for e in els if not (e.get("origem") == "catalogo" and not mexido(e))]
    if not influi:
        if isinstance(analise.get("catalogo"), dict) and analise["catalogo"].get("ligado_no_site"):
            analise.pop("catalogo", None)              # o catálogo guardado dizia o que foi para o site; desligado, não vale mais
        return []
    base = [e for e in els if e.get("origem") != "catalogo"]
    cat = catalogar(img, base, modelo=modelo)
    negs = negativas_doug(trabalho)
    vivos = [e for e in els if e.get("caixa") and not e.get("ignorar")]
    clic_vivos = [e["caixa"] for e in vivos if e.get("tipo") in _CLIC or e.get("acao")]
    clic_todos = [e["caixa"] for e in els if e.get("caixa") and (e.get("tipo") in _CLIC or e.get("acao"))]
    tapaveis = clic_vivos + [e["caixa"] for e in vivos if e.get("tipo") in ("painel", "info")]   # painel também pega clique no site
    tapaveis_cartao = [e["caixa"] for e in vivos if e.get("tipo") in ("cartao", "campo", "painel", "info", "esfera", "deslizante", "chave")]
    textos = [e for e in vivos if e.get("tipo") == "texto" and str(e.get("texto") or "").strip()]
    H, W = img.shape[:2]
    usados = {str(e.get("id")) for e in els}
    novos = []
    todos_ic = [it["caixa"] for it in cat["itens"] if it["classe"] == "icone"]
    todas_img = [it["caixa"] for it in cat["itens"] if it["classe"] == "imagem" and it.get("subtipo") != "fundo"]
    asp = H / float(W)
    # (regra do doug, sites 25/26/28) cada palavra da fileira de menu/categorias é um botão
    if "lista" in influi:
        for it in cat["itens"]:
            if it["classe"] != "lista" or it.get("subtipo") != "palavras":
                continue
            for m in it.get("membros") or []:
                b = [float(v) for v in m["caixa"]]
                if any(_ponto_em(_centro(b), g) for g in clic_vivos) or any(_bate(b, g) for g in clic_todos + negs):
                    continue
                pd = 0.25 * b[3]
                bb = [b[0] - pd * asp, b[1] - pd, b[2] + 2 * pd * asp, b[3] + 2 * pd]
                novos.append(dict(_bb=bb, _txt=str(m.get("texto") or ""), _conf=it.get("conf")))
    for it in sorted(cat["itens"], key=lambda d: -float(d.get("conf") or 0)):
        c = it["classe"]
        if c not in influi or c not in TIPO_NO_SITE or c == "lista" or str(it.get("origem", "")).startswith("cis"):
            continue
        b = [float(v) for v in it["caixa"]]
        if c == "imagem" and (it.get("subtipo") == "fundo" or _area(b) > 0.12):
            continue                                   # imagem de fundo não vira clique
        if float(it.get("conf") or 0) < LIM_SITE.get(c, 1.0):
            continue
        if c == "icone" and not (_em_fileira(b, todos_ic, 3, asp, eixos=(0,)) or _seta_carrossel(b, todos_ic, asp)
                                 or (_em_fileira(b, todos_ic, 3, asp, eixos=(1,)) and not _texto_a_direita(b, textos))):
            continue                                   # ícone solto é enfeite; na fileira (cada desenho) ou seta de carrossel é botão;
                                                       # coluna de ícones com texto ao lado é marcador de lista (item 1: os "visto")
        if c == "imagem" and not _em_fileira(b, todas_img, 2, asp):
            continue                                   # só a foto da GRADE (cada imagem é link para o produto)
        if any(_bate(b, g) for g in negs):
            continue                                   # o doug disse "não" aqui
        if any(_bate(b, g) for g in clic_todos):
            continue                                   # já tem clicável (ou um que foi apagado de propósito) no mesmo lugar
        if any(_ponto_em(_centro(b), g) for g in clic_vivos):
            continue                                   # dentro de um clicável: o clique já chega
        if any(_ponto_em(_centro(g), b) for g in (tapaveis_cartao if TIPO_NO_SITE[c] == "cartao" else tapaveis)):
            continue                                   # tamparia um clicável que já existe (o cartão novo pode ter botões
                                                       # dentro: eles ficam por cima, medido no item 20)
        if any(_bate(b, n["caixa"]) or _ponto_em(_centro(b), n["caixa"]) for n in novos if "caixa" in n):
            continue
        x0, y0 = int(max(0, b[0] * W)), int(max(0, b[1] * H))
        x1, y1 = int(min(W, (b[0] + b[2]) * W)), int(min(H, (b[1] + b[3]) * H))
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        reg = img[y0:y1, x0:x1].reshape(-1, img.shape[2])[:, :3]
        cor = [int(v) for v in np.median(reg, axis=0)[::-1]]
        tx = " ".join(str(t.get("texto")).strip() for t in sorted(textos, key=lambda t: (t["caixa"][1], t["caixa"][0]))
                      if _ponto_em(_centro(t["caixa"]), b))[:80]
        k = "cat_%03d%03d" % (int(round(1000 * (b[0] + b[2] / 2))), int(round(1000 * (b[1] + b[3] / 2))))
        while k in usados:
            k += "b"
        usados.add(k)
        e = dict(id=k, tipo=TIPO_NO_SITE[c], caixa=[round(v, 5) for v in b], cor=cor, cor_fundo=cor, raio_borda=0.01,
                 texto=tx, origem="catalogo", catalogo_classe=c, conf=it.get("conf"),
                 revisao="(catálogo %s) %s que a análise não tinha: %s" % (VERSAO, NOMES.get(c, c), it.get("origem")))
        novos.append(e)
        it["origem_catalogo"] = it.get("origem")
        it["origem"] = "cis:" + e["tipo"]              # agora é um elemento do CIS (a tela de aval não mostra duas vezes)
        it["virou"] = k
    fim = []
    for e in novos:
        if "_bb" not in e:
            fim.append(e)
            continue
        b = e["_bb"]
        if any(_bate(b, n["caixa"]) for n in novos if "caixa" in n):
            continue
        k = "cat_%03d%03d" % (int(round(1000 * (b[0] + b[2] / 2))), int(round(1000 * (b[1] + b[3] / 2))))
        while k in usados:
            k += "b"
        usados.add(k)
        x0, y0 = int(max(0, b[0] * W)), int(max(0, b[1] * H))
        x1, y1 = int(min(W, (b[0] + b[2]) * W)), int(min(H, (b[1] + b[3]) * H))
        reg = img[y0:max(y0 + 1, y1), x0:max(x0 + 1, x1)].reshape(-1, img.shape[2])[:, :3]
        cor = [int(v) for v in np.median(reg, axis=0)[::-1]]
        fim.append(dict(id=k, tipo="botao", caixa=[round(max(0.0, v), 5) for v in b], cor=cor, cor_fundo=cor, raio_borda=0.01,
                        texto=e["_txt"][:80], origem="catalogo", catalogo_classe="lista", conf=e["_conf"],
                        revisao="(catálogo %s) palavra de uma fileira de menu/categorias: cada palavra é um botão neste padrão (regra do doug)" % VERSAO))
    novos = fim
    els.extend(novos)
    cat["ligado_no_site"] = dict(classes=sorted(influi), postos=len(novos))
    analise["catalogo"] = cat
    return novos
