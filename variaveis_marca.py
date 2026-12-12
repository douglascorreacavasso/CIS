# -*- coding: utf-8 -*-
"""(15/11, pedido do doug) TUDO VIRA VARIÁVEL na remoção de marca d'água.

"Como os modelos de linguagem trabalham com trilhões de variáveis, o nosso tem que ter muito mais variáveis do que as
que aparecem na tela, para ele mesmo trocar a ordem, experimentar muitas sequências e criar receitas novas."

Aqui fica o CATÁLOGO: cada número que antes estava fixo dentro de um motor (raio do preenchimento, quanto a borda
cresce, quanto de textura volta, limiar do que sobrou, prova do carimbo...) virou uma variável com padrão, mínimo e
máximo. Cada PASSO de uma receita carrega a sua própria cópia das variáveis:

    "C:m"                          tirar a camada na marca inteira, tudo no padrão
    "C:r{hf=0.9;borda_px=2}"       tirar a camada no que sobrou, com mais textura e borda mais larga
    "K:m{prova=0.3}>C:r>T:r{raio=2}"

Nada aqui inventa motor novo: são os mesmos motores do restaurador/carimbo, só que com as variáveis soltas.
Quem mexe nas variáveis é a oficina (oficina_marca.py) e o laboratório (testar_receitas_marca.py): sorteiam,
trocam, cruzam e só fica o que sobe.
"""
import contextlib
import re

import cv2
import numpy as np

import carimbo as CB
import marca_dagua as MD
import restaurador as RS

# (nome, padrão, mínimo, máximo, tipo, onde age, explicação)
# onde: "md" = MD.CONF · "esc" = MD.CONF_ESC · "cb" = CB.CONF · "kw" = argumento do motor · "area" = área do passo
_AREA = [
    ("dil_extra", 0, 0, 3, int, "area", "quanto a área do passo cresce antes do motor (px)"),
    ("resto_lim", 0.06, 0.02, 0.2, float, "area", "quanto de marca um pixel precisa ter para contar como 'sobrou'"),
    ("resto_anel", 90, 60, 99, int, "area", "régua do que sobrou: percentil da textura em volta"),
    ("resto_raio", 1.3, 0.7, 2.5, float, "area", "tamanho do fundo usado para medir o que sobrou (× traço)"),
    ("opaco_lim", 0.75, 0.45, 0.95, float, "area", "a partir de quanto a marca conta como opaca"),
    ("borda_fora", 2, 1, 5, int, "area", "borda: quanto vai para fora da marca (px)"),
    ("borda_dentro", 1, 0, 3, int, "area", "borda: quanto entra na marca (px)"),
    ("mistura", 1.0, 0.3, 1.0, float, "area", "quanto do resultado do passo entra (1 = tudo; menos = mistura com o anterior)"),
]
_CAMADA = [
    ("a_max", 0.86, 0.6, 0.97, float, "kw", "acima disso a foto de baixo está perdida e é preenchida"),
    ("borda_px", 1, 0, 4, int, "md", "borda antisserrilhada: quantos px além do escaneado"),
    ("miolo_px", 1, 0, 3, int, "md", "miolo: quanto a marca encolhe para contar como miolo"),
    ("hf", 0.6, 0.0, 1.2, float, "md", "quanto da textura fina volta no preenchimento"),
    ("anel", 2.5, 1.2, 5.0, float, "md", "2ª camada (contorno): quanto o anel tem que ser mais forte"),
    ("passes", 1, 1, 3, int, "md", "quantas camadas tirar (contorno/sombra)"),
    ("grade", True, 0, 1, bool, "md", "procura a força pela borda (grade) ou usa a conta direta"),
    ("borda_fina", True, 0, 1, bool, "md", "forma da borda tirada da própria foto"),
    ("halo", False, 0, 1, bool, "md", "trata halo duplo da borda como perdido"),
    ("fora_faixa", False, 0, 1, bool, "md", "pixel que estoura a conta conta como perdido"),
    ("geo", 0, 0, 3, int, "md", "forma pelo esqueleto (0 não, 1 só ela, 2 maior, 3 média)"),
]
CATALOGO = {
    "C": _CAMADA,
    "F": _CAMADA + [("sigma", 2.5, 0.8, 6.0, float, "kw", "separação de frequências: tamanho do tom"),
                    ("raio", 5, 2, 12, int, "kw", "raio do preenchimento suave")],
    "P": [("hf", 0.6, 0.0, 1.2, float, "md", "quanto da textura em espelho volta"),
          ("dil", 2, 0, 4, int, "kw", "quanto o buraco cresce")],
    "T": [("raio", 4, 1, 12, int, "kw", "raio do Telea"), ("dil", 2, 0, 4, int, "kw", "quanto o buraco cresce")],
    "N": [("raio", 4, 1, 12, int, "kw", "raio do Navier-Stokes"), ("dil", 2, 0, 4, int, "kw", "quanto o buraco cresce")],
    "X": [],
    "O": _CAMADA + [("k", 0.15, 0.0, 0.5, float, "kw", "quanto a cor acompanha o claro/escuro"),
                    ("w0", 0.15, 0.0, 0.5, float, "kw", "a partir de quanto de marca a cor vem dos vizinhos"),
                    ("w_faixa", 0.45, 0.1, 1.0, float, "kw", "faixa da troca camada → vizinhos"),
                    ("raio", 5, 2, 12, int, "kw", "raio das cores vizinhas")],
    "G": [("patch", 4, 2, 7, int, "kw", "tamanho do grupo de pixels (meia janela)"),
          ("busca", 40, 12, 90, int, "kw", "raio de busca dos grupos parecidos"),
          ("k", 6, 2, 16, int, "kw", "quantos grupos parecidos entram na média")],
    "L": [],
    "K": [("prova", 0.38, 0.2, 0.6, float, "cb", "prova da camada: quanto a cópia tem que bater"),
          ("minimo_rel", 0.45, 0.25, 0.7, float, "cb", "cópia fraca: fração da mais forte"),
          ("passes", 2, 1, 4, int, "cb", "quantas vezes o carimbo passa em cada cópia"),
          ("resto_min", 15.0, 5.0, 40.0, float, "cb", "2ª passada só se sobrou mais que isso"),
          ("opaco", 0.85, 0.6, 0.97, float, "cb", "a partir de quanto a cópia é opaca"),
          ("costura_min", 10.0, 3.0, 30.0, float, "cb", "costura da borda da cópia"),
          ("mediana_min", 3, 2, 8, int, "cb", "cópias mínimas para refazer o carimbo pela mediana"),
          ("voltas", 3, 0, 6, int, "kw", "quantas vezes procura de novo sobre o resultado"),
          ("sobrepor", 0.15, 0.05, 0.5, float, "kw", "quanto uma cópia nova pode encostar numa já tirada")],
}
for _l in CATALOGO:
    CATALOGO[_l] = CATALOGO[_l] + _AREA
GERAL = [
    ("margem", 0.25, 0.0, 1.5, float, "melhorar", "quanto o juiz tem que ver de melhora para o passo ficar"),
    ("max_passos", 5, 2, 8, int, "melhorar", "tamanho máximo da receita"),
    ("tempo_max", 25.0, 8.0, 90.0, float, "melhorar", "tempo máximo por foto (s)"),
    ("n_cand", 4, 2, 10, int, "melhorar", "quantas receitas do livro tentar"),
]


def contar():
    """Quantas variáveis existem: únicas, por passo e numa receita de 5 passos."""
    unicas = set()
    por_letra = {}
    for l, vs in CATALOGO.items():
        por_letra[l] = len(vs)
        for v in vs:
            unicas.add((l if v[5] in ("kw", "area") else v[5], v[0]))
    tot_passo = sum(por_letra.values())
    return dict(unicas=len(unicas) + len(GERAL), por_letra=por_letra, todas_as_letras=tot_passo + len(GERAL),
                receita_5_passos=5 * max(por_letra.values()) + len(GERAL))


def _info(letra, nome):
    for v in CATALOGO.get(letra, []):
        if v[0] == nome:
            return v
    return None


# ------------------------------------------------------------------ texto do passo
_RX = re.compile(r"^([A-Z]):([a-z])(?:\{(.*)\})?$")


def ler_passo(passo):
    """'C:r{hf=0.9;borda_px=2}' -> ('C', 'r', {'hf': 0.9, 'borda_px': 2}). Variável desconhecida é ignorada."""
    m = _RX.match(str(passo).strip())
    if not m:
        l, _, a = str(passo).partition(":")
        return l, a[:1], {}
    l, a, corpo = m.group(1), m.group(2), m.group(3) or ""
    vals = {}
    for par in corpo.split(";"):
        if "=" not in par:
            continue
        k, v = [q.strip() for q in par.split("=", 1)]
        inf = _info(l, k)
        if inf is None:
            continue
        vals[k] = _converter(inf, v)
    return l, a, vals


def _converter(inf, v):
    tipo, mn, mx = inf[4], inf[2], inf[3]
    if tipo is bool:
        return str(v).lower() in ("1", "true", "sim", "s")
    try:
        x = tipo(float(v))
    except (TypeError, ValueError):
        return inf[1]
    return min(max(x, tipo(mn)), tipo(mx))


def escrever_passo(l, a, vals):
    """Só escreve o que mudou do padrão (receita curta e legível)."""
    mud = []
    for k, v in sorted((vals or {}).items()):
        inf = _info(l, k)
        if inf is None or v == inf[1]:
            continue
        mud.append("%s=%s" % (k, ("1" if v else "0") if inf[4] is bool else (("%.3g" % v) if isinstance(v, float) else v)))
    return "%s:%s" % (l, a) + ("{%s}" % ";".join(mud) if mud else "")


def valores(letra, vals):
    """Todas as variáveis do passo: as escolhidas + o padrão no resto."""
    out = {v[0]: v[1] for v in CATALOGO.get(letra, [])}
    out.update(vals or {})
    return out


# ------------------------------------------------------------------ sortear (a oficina e o laboratório usam)
def sortear(letra, rng, vals=None, quantas=None, escala=0.35):
    """Muda de 1 a 3 variáveis do passo (perto do valor atual na maioria das vezes; às vezes salta para longe)."""
    vs = CATALOGO.get(letra, [])
    if not vs:
        return dict(vals or {})
    out = dict(vals or {})
    n = quantas or rng.choice([1, 1, 1, 2, 2, 3])
    for _ in range(n):
        v = vs[rng.randrange(len(vs))]
        nome, pad, mn, mx, tipo = v[0], v[1], v[2], v[3], v[4]
        atual = out.get(nome, pad)
        if tipo is bool:
            out[nome] = not atual
            continue
        if rng.random() < 0.25:
            x = mn + rng.random() * (mx - mn)
        else:
            x = atual + rng.gauss(0, escala * (mx - mn))
        out[nome] = _converter(v, x)
    return out


# ------------------------------------------------------------------ aplicar as variáveis
@contextlib.contextmanager
def configurado(letra, vals):
    """Durante o passo, as variáveis 'md', 'esc' e 'cb' valem nas tabelas dos motores; depois voltam."""
    tabelas = {"md": MD.CONF, "esc": MD.CONF_ESC, "cb": CB.CONF}
    antes = []
    try:
        for v in CATALOGO.get(letra, []):
            if v[5] in tabelas and v[0] in (vals or {}):
                t = tabelas[v[5]]
                antes.append((t, v[0], t.get(v[0])))
                t[v[0]] = vals[v[0]]
        yield
    finally:
        for t, k, x in reversed(antes):
            t[k] = x


def area_com(V, A):
    if V.get("dil_extra", 0) > 0 and A is not None and A.any():
        return cv2.dilate(A, MD._ker(int(V["dil_extra"])))
    return A


def motor(letra, img, A, ctx, vals):
    """Roda o motor da letra com as variáveis do passo. Devolve (J, tipo) ou None."""
    V = valores(letra, vals)
    A = area_com(V, A)
    if A is None or not A.any():
        return None
    with configurado(letra, V):
        if letra == "C":
            return _camada(img, A, ctx, V)
        if letra == "F":
            return _frequencias(img, A, ctx, V)
        if letra == "P":
            b = cv2.dilate(A, MD._ker(V["dil"])) if V["dil"] else A
            return MD.preencher(img, b), np.where(b > 0, RS.INVENT, 0).astype(np.uint8)
        if letra in ("T", "N"):
            b = cv2.dilate(A, MD._ker(V["dil"])) if V["dil"] else A
            J = cv2.inpaint(img, b, int(V["raio"]), cv2.INPAINT_TELEA if letra == "T" else cv2.INPAINT_NS)
            return J, np.where(b > 0, RS.INVENT, 0).astype(np.uint8)
        if letra == "O":
            return _tons(img, A, ctx, V)
        if letra == "G":
            return RS._grupos(img, A, ctx, patch=int(V["patch"]), busca=int(V["busca"]), k=int(V["k"]))
        if letra == "X":
            return RS._clonagem(img, A, ctx)
        if letra == "L":
            return RS._lama(img, A, ctx)
    return None


def _camada(img, M, ctx, V):
    if V["passes"] > 1:
        J, info = MD.tirar_camada(img, M, ctx.get("cor"), a_max=V["a_max"])
        tipo = np.where(cv2.dilate(M, MD._ker(1)) > 0, RS.ESTIM, 0).astype(np.uint8)
        ctx["info_camada"] = info
        return J, tipo
    r = MD._uma_camada(img, M, ctx.get("cor"), a_max=V["a_max"])
    if r is None:
        return None
    J, info = r
    perd = info.pop("_perd")
    ctx["info_camada"] = info
    tipo = np.zeros(M.shape, np.uint8)
    tipo[cv2.dilate(M, MD._ker(MD.CONF["borda_px"])) > 0] = RS.RECUP if info["opacidade"] < 0.6 else RS.ESTIM
    tipo[perd > 0] = RS.INVENT
    return J, tipo


def _frequencias(img, M, ctx, V):
    r = _camada(img, M, ctx, V)
    if r is None:
        return None
    J = r[0].astype(np.float32)
    buraco = cv2.dilate(M, MD._ker(2))
    suave = cv2.inpaint(img, buraco, int(V["raio"]), cv2.INPAINT_TELEA).astype(np.float32)
    sg = float(V["sigma"])
    out = cv2.GaussianBlur(suave, (0, 0), sg) + (J - cv2.GaussianBlur(J, (0, 0), sg))
    sel = buraco > 0
    res = img.copy()
    res[sel] = np.clip(out[sel], 0, 255).astype(np.uint8)
    return res, np.where(sel, RS.ESTIM, 0).astype(np.uint8)


def _tons(img, M, ctx, V):
    r = _camada(img, M, ctx, V)
    if r is None:
        return None
    J, tipo = r
    s = float((ctx.get("info_camada") or {}).get("opacidade", 0.5))
    b = cv2.dilate(M, MD._ker(2))
    m = cv2.GaussianBlur((M > 0).astype(np.float32), (0, 0), 1.0) * s
    w = np.clip((m - V["w0"]) / max(V["w_faixa"], 1e-3), 0, 1)[..., None]
    Lj = cv2.cvtColor(J, cv2.COLOR_BGR2LAB).astype(np.float32)
    viz = cv2.cvtColor(cv2.inpaint(img, b, int(V["raio"]), cv2.INPAINT_TELEA), cv2.COLOR_BGR2LAB).astype(np.float32)
    dL = Lj[..., :1] - cv2.GaussianBlur(Lj[..., :1], (0, 0), 2.0)[..., None]
    ab = (1 - w) * Lj[..., 1:] + w * (viz[..., 1:] + V["k"] * dL)
    out = cv2.cvtColor(np.clip(np.concatenate([Lj[..., :1], ab], 2), 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    res = img.copy()
    res[b > 0] = out[b > 0]
    t2 = tipo.copy()
    t2[(w[..., 0] > 0.5) & (b > 0)] = RS.ESTIM
    return res, t2
