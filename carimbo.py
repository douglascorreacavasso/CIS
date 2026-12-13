# -*- coding: utf-8 -*-
"""(13/11, Douglas) MARCA D'ÁGUA PELO CARIMBO: tirar SÓ a logo, mais nada.

Passos (como o Douglas descreveu):
  0. ESBOÇO DA CENA (cena.py): linhas retas, perspectiva e planos (degraus). Linha longa da cena não é marca.
  1. MAPA DE MARCA: em cada pixel, quanto ele está "mais claro que o fundo" num traço fino (chapéu morfológico em
     tons de cinza, com raio maior que o traço da letra e menor que o degrau). Faixas largas (degrau, parede) e
     bordas de objeto não entram; letra e símbolo finos entram.
  2. CARIMBO: cada pincelada é um pedaço da logo. Os pedaços são alinhados entre si (mesma logo, posições
     diferentes) e somados num desenho só: a união cobre a logo inteira mesmo se cada pincelada pegou uma parte.
     Depois de achar as cópias na foto, o carimbo é refeito pela MEDIANA de todas as cópias alinhadas: o que muda de
     cópia para cópia é a foto de baixo (sai); o que se repete igual é a logo (fica). A tela mostra o carimbo.
  3. PROCURAR: o carimbo é procurado na foto toda (inclusive cortado na borda, um pouco girado ou em outra escala).
     Cada lugar achado é conferido pela "prova da camada": dentro do desenho tem marca, fora dele não.
  4. TIRAR SÓ O CARIMBO: a marca é uma camada clara semitransparente  I = (1 - a)·J + a·W.  Com o carimbo dando a
     FORMA (a = s·T) e a cópia dando a força s e a cor W, a foto de baixo volta pela conta J = (I - a·W) / (1 - a).
     Nada é pintado nem inventado: o degrau por baixo da letra volta. Fora do carimbo nenhum pixel muda.
     O encaixe fino (meio pixel, força) é escolhido pelo que SOBRA de marca depois da conta (sobra mínima = encaixe certo).
  5. Só onde a marca era quase opaca (a > 0,85) a foto se perdeu; ali preenche continuando as linhas do esboço.

(24/11, Opus; medido na prova de 300 cenários com a régua do olho e na foto real da escadaria)
  4b. GUARDA DA EVIDÊNCIA (_guarda): cada pixel só perde o que ele mesmo mostra de marca sobre o fundo dos vizinhos
      de fora; cópia sem evidência de camada não é mexida (evid_min). Contra mancha escura, contorno e "mexeu fora".
  4c. MIOLO APLAINADO (aplainar): a camada tem força igual no miolo da letra; só a borda é gradual.
  2b. CARIMBO DE UMA LOGO SÓ (carimbo_unidade): em mosaico, o carimbo montado é um pedaço da grade com logos
      vizinhas cortadas; vira uma logo inteira, procurada de novo e completada pela vizinhança (completar_vizinhos).

(24/11 madrugada, Opus; trabalho do juiz pela régua do olho)
  4d. ENCAIXE FINO PELA EVIDÊNCIA (_encaixe_lk, CONF lk/lk_raio/lk_borda): o fantasma no contorno da letra é a cópia
      fora do lugar por fração de pixel e a borda da letra com força diferente do miolo. Por mínimos quadrados sobre a
      evidência de cada pixel (sem gabarito) saem o deslocamento (até 1,5 px), a força do miolo e a da borda.
      Prova de 300 (só o motor): 40,6% -> 41,9%; foto real: sobra média na letra 6,5 -> 5,3 tons, diferença entre
      cópias pela metade. Medidos e não ligados: anel_ev (força do anel pela evidência: não subiu), lk_largura
      (largura da letra: igual), W_clara=255 (igual).

(24/11 manhã, Opus; fantasma da foto real)
  4e. ALFA MEDIDO PELAS CÓPIAS (alfa_copias, CONF alfa_copias/ac_*): marca repetida (>= ac_min cópias) não usa mais o
      carimbo médio com força por cópia: o alfa de cada pixel da logo é a mediana ponderada da evidência das N cópias
      alinhadas, refinada em grade de meio pixel (retroprojeção); força ~igual em todas; a camada pode cobrir só um
      retângulo (logos da beira cortadas); cópias que faltam vêm pelos passos da grade. Uma conta só para a foto toda.

(30/11, Opus, rodada 7; pesquisa pedida pelo doug: Dekel et al. CVPR 2017 e removedores por inversão da mistura)
  2c. CÓPIAS QUE NÃO COBREM O PINCEL (cobre_min): se as cópias achadas cobrem menos de 30% de onde a pessoa pincelou, o
      carimbo das pinceladas pegou outra coisa (logo cheia/colorida: o chapéu só vê traço fino); vira marca de UMA cópia
      pela borda (_trocar_por_borda).
  4f. CAMADA COLORIDA PELA BORDA (camada_cor, forma_cor/tirar_cor/_camada_cor): pares dos dois lados de cada borda,
      dentro = k·fora + b por canal (k = 1 - a, b = a·W), RANSAC com as DUAS orientações de cada par (marca colorida não
      é nem clara nem escura). Entra só quando o motor de sempre quase não mexeu no pincel (ou mexeu pouco e a camada é
      colorida), a cor não é escura (camada escura translúcida = desenho do site) e a borda da forma some depois da conta.
      Prova de 300 (só o motor): 43,9% -> 47,8% (logo 28,6 -> 46,0; mosaico 44,8 -> 52,9); foto real sem mudança.

(30/11 noite, Opus, rodada 8; régua do doug calibrada nas 289 marcações dele + prova comum de 512 px)
  4g. CAMADA DE UMA CÓPIA PELA CONTA DIRETA COM A BORDA REFEITA (camada8, _camada8/_c8_refinar): marca clara de UMA cópia
      (forma pela borda) não passa mais pelo tirar_copia (força refeita, guarda, costura, sombra, jpeg): a conta é feita
      direto com o alfa da forma pela borda (força s no miolo) e cor branca 255, e só a faixa de 1 px em volta da borda
      da forma tem o alfa refeito, pixel a pixel, como num recorte com a cor da marca conhecida:
      alfa = ((I - B)·(W - B)) / |W - B|^2, com o fundo B tirado dos vizinhos de FORA (foto crua) e de DENTRO (foto já
      desfeita a camada). Medido: os passos do tirar_copia deixavam contorno fantasma; a conta direta já subia a régua
      do doug, e a borda refeita sobe mais. Só para marca clara sem cor própria e força <= 0,85 (marca escura e força
      quase opaca continuam no caminho de sempre: lá o caminho de sempre era melhor).

(01/12, Opus, rodada 9; prova comum + régua do doug; pesquisa: Dekel et al. CVPR 2017 e a periodicidade da grade)
  2d. MOSAICO PELA GRADE (grade9, marca_grade.py): a pessoa pincela UMA cópia de uma marca repetida em grade (foto de
      banco de imagem). Moldes (gradiente da pincelada, traço pelo 'lift', forma pela borda) correlacionados com a foto
      toda -> picos -> dois vetores da grade -> TODAS as cópias, inclusive as cortadas na beira. Conferências contra
      falso mosaico (cópias parecidas entre si, grade não torta, cópias sem sobreposição, maioria das posições com marca).
      Alfa CONJUNTO pela mediana ponderada da evidência de todas as cópias (meio pixel, cúbica), meio pixel por cópia
      (Lucas-Kanade), força do miolo pela reta com o fundo de fora, conta direta em todas as cópias. O carimbo guarda a
      forma ('borda'/'grade') e as posições da grade em meio pixel no .npz (antes a forma não ia no .npz, e a camada8 da
      rodada 8 não entrava quando o Remover carregava o carimbo salvo).
"""
import time

import cv2
import numpy as np

import cena as CE

CONF = dict(costura=True, costura_min=10.0, borda_variantes=True, sem_contorno=True, passes=2, resto_min=15.0, restaurar=False, gamas=(1.0,), fs=(0.8, 0.9, 1.0, 1.1, 1.25), regua="sobra", borda_pixel=True, cor=None, estimar_cor=False,
            prova=0.38, minimo_rel=0.45, max_copias=400, opaco=0.85, escalas=(1.0,), angulos=(0.0,),
            busca_fina=True, mediana_min=3, guarda=True, evid_min=0.35, aplainar=0.8, completar=False, unidade=True, forma_borda=True, viz_nota=0.35, viz_prova=0.5,
            guarda_conf=dict(sup=0.05, m0=0.0, kv=0.0, res=15.0), anel_ev=0.0, anel_fora=1, anel_lim=0.6, lk=3, lk_raio=1.5, lk_ganho=0.97, lk_borda=True, lk_largura=False,
            alfa_copias=True, ac_min=10, ac_q=0.6, ac_u=2, ac_ibp=12, ac_livre=0.03, ac_retangulo=True, ac_novas=True, lk_rampa=True, lk_rampa_ganho=0.9, fb_cor=True, fb_cor_dif=40.0, ac_guarda=True, ac_tol=8.0, ac_sup_max=3.0, fb_cor_croma=40.0, fb_cor_vence=0.0, fb_cor_smax=0.8,
            # (Opus 30/11, rodada 5) logo cortada na beira de cima/baixo, cópia falsa (q alto), borda da camada só com evidência confiável, sombra/contorno escuro
            ac_corte_linhas=True, ac_qmax=1.6, ac_ret_conf=True, sombra=True, sombra_min=0.38, fb_duas=True, fb_duas_vence=1.5,
            # (Opus 30/11, rodada 6)
            ac_ev_dir=1, ac_ev_dir_max=0.6, cont_junto=True, cont_ganho=0.1, cont_kmin=0.08, cont_esc=0.17, jpeg_nlm=True, jpeg_blocos=1.18,
            # (Opus 30/11, rodada 7)
            cobre_min=0.3, camada_cor=True, camada_cor_mud=0.12, camada_cor_van=1.3, camada_cor_wmin=60.0, camada_cor_nmin=50, camada_cor_mud_cor=0.35, camada_cor_croma=40.0, camada_cor_van_cor=1.1,
            # (Opus 30/11, rodada 8: régua do doug + prova comum)
            camada8=True, camada8_smax=0.85, camada8_voltas=2, camada8_banda=1, camada8_sg=2.0, camada8_W=255.0, camada8_smin=0.1, camada8_croma=38.0,
            # (Opus 01/12, rodada 9: mosaico pela grade)
            grade9=True,
            # (Opus 06/12, rodada 10: acabamento do RISQUINHO da borda em foto JPEG, risquinho_marca.py)
            risquinho10=True)


def _ker(r):
    r = max(1, int(round(r)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def _lum(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)


# ------------------------------------------------------------------ 1. mapa de marca
def _abrir_na_direcao(L, ang, comp, clara):
    """Abertura (ou fechamento) com uma régua comprida na direção 'ang': guarda o que é comprido nessa direção
    (o degrau inteiro) e apaga o que é curto (letra)."""
    H, W = L.shape
    c = (W / 2.0, H / 2.0)
    M = cv2.getRotationMatrix2D(c, ang, 1.0)
    diag = int(np.ceil(np.hypot(H, W)))
    M[0, 2] += (diag - W) / 2.0
    M[1, 2] += (diag - H) / 2.0
    fora = cv2.warpAffine(np.zeros_like(L), M, (diag, diag), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT,
                          borderValue=1) > 0
    Lr = cv2.warpAffine(L, M, (diag, diag), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    k = np.ones((1, max(3, int(comp) | 1)), np.uint8)
    # fora da foto não conta: na erosão vale "infinito", na dilatação vale "zero" (borda não quebra o degrau)
    if clara:
        Lr[fora] = 1e4
        E = cv2.erode(Lr, k, borderType=cv2.BORDER_CONSTANT, borderValue=1e4)
        E[fora] = -1e4
        Br = cv2.dilate(E, k, borderType=cv2.BORDER_CONSTANT, borderValue=-1e4)
    else:
        Lr[fora] = -1e4
        E = cv2.dilate(Lr, k, borderType=cv2.BORDER_CONSTANT, borderValue=-1e4)
        E[fora] = 1e4
        Br = cv2.erode(E, k, borderType=cv2.BORDER_CONSTANT, borderValue=1e4)
    Mi = cv2.invertAffineTransform(M)
    return cv2.warpAffine(Br, Mi, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def mapa(img, r, clara=True, direcoes=(), bruto=False, rapido=False):
    """Quanto de marca (0..1, aproximado) em traços finos de largura < 2r.
    direcoes = [(ângulo, comprimento)] das famílias de linhas do esboço: o que é comprido nessas direções é cena
    (degrau, rodapé) e fica no fundo, mesmo sendo fino."""
    L = _lum(img)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (2 * int(r) + 1, 2 * int(r) + 1)) if rapido else _ker(r)
    if clara:
        B = cv2.morphologyEx(L, cv2.MORPH_OPEN, k)
        for ang, comp in direcoes:
            B = np.maximum(B, _abrir_na_direcao(L, ang, comp, True))
        B = cv2.morphologyEx(B, cv2.MORPH_CLOSE, _ker(1))
        B = np.minimum(B, L)
        if bruto:
            return L - B
        a = (L - B) / np.maximum(250.0 - B, 25.0)
    else:
        B = cv2.morphologyEx(L, cv2.MORPH_CLOSE, k)
        for ang, comp in direcoes:
            B = np.minimum(B, _abrir_na_direcao(L, ang, comp, False))
        B = cv2.morphologyEx(B, cv2.MORPH_OPEN, _ker(1))
        B = np.maximum(B, L)
        if bruto:
            return B - L
        a = (B - L) / np.maximum(B, 25.0)
    return np.clip(a, 0, 1).astype(np.float32)


def _traco(m):
    """Espessura média do traço de uma máscara (2·área/perímetro)."""
    if not m.any():
        return 3.0
    per = sum(len(c) for c in cv2.findContours(m.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]) + 1
    return float(np.clip(2.0 * (m > 0).sum() / per, 1.0, 20.0))


def _clara(img, pincel):
    """A marca é mais clara ou mais escura que a foto? (compara chapéu claro x escuro dentro da pincelada)"""
    L = _lum(img)
    k = _ker(6)
    th = (L - cv2.morphologyEx(L, cv2.MORPH_OPEN, k))[pincel > 0]
    bh = (cv2.morphologyEx(L, cv2.MORPH_CLOSE, k) - L)[pincel > 0]
    return float(np.percentile(th, 85)) >= float(np.percentile(bh, 85))


def _limiar(v):
    v = v[v > 0.01]
    if len(v) < 20:
        return 0.05
    t, _ = cv2.threshold((np.clip(v, 0, 1) * 255).astype(np.uint8).reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return max(0.03, 0.75 * t / 255.0)


# ------------------------------------------------------------------ 2. carimbo a partir das pinceladas
def _pedacos(pincel):
    """Cada pincelada solta é um pedaço (pinceladas muito perto viram uma só)."""
    m = cv2.morphologyEx((pincel > 0).astype(np.uint8) * 255, cv2.MORPH_CLOSE, _ker(3))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, ar = st[i]
        if ar >= 30:
            out.append((lab == i, (int(x), int(y), int(w), int(h))))
    return out


def _ncc_desloc(G, P, Mp):
    """Melhor deslocamento de P (com máscara Mp) dentro de G (maior). Devolve (nota, x, y)."""
    if P.shape[0] > G.shape[0] or P.shape[1] > G.shape[1] or P.std() < 1e-4:
        return -1.0, 0, 0
    R = cv2.matchTemplate(G, (P * Mp).astype(np.float32), cv2.TM_CCORR_NORMED)
    R = np.where(np.isfinite(R) & (R <= 1.0001), R, -1).astype(np.float32)
    _, v, _, p = cv2.minMaxLoc(R)
    return float(v), p[0], p[1]


def carimbo_das_pinceladas(A, pincel):
    """Junta as pinceladas numa logo só (soma alinhada). Devolve (T soma/contagem, cobertura, lista de origens)."""
    peds = _pedacos(pincel)
    if not peds:
        return None
    # pedaço com mais marca é a referência
    peds.sort(key=lambda q: -float((A * q[0]).sum()))
    H, W = A.shape
    maxw = max(c[2] for _, c in peds)
    maxh = max(c[3] for _, c in peds)
    pad_x, pad_y = maxw, maxh
    CW, CH = maxw + 2 * pad_x, maxh + 2 * pad_y
    soma = np.zeros((CH, CW), np.float32)
    cont = np.zeros((CH, CW), np.float32)
    origens = []
    for i, (m, (x, y, w, h)) in enumerate(peds):
        P = (A[y:y + h, x:x + w] * m[y:y + h, x:x + w]).astype(np.float32)
        Mp = m[y:y + h, x:x + w].astype(np.float32)
        if i == 0:
            ox, oy = pad_x + (maxw - w) // 2, pad_y + (maxh - h) // 2
            nota = 1.0
        else:
            G = np.where(cont > 0, soma / np.maximum(cont, 1e-6), 0).astype(np.float32)
            nota, ox, oy = _ncc_desloc(G, P, Mp)
            if nota < 0.35:              # pedaço que não casa com nada do que já tem: fica de fora (não é a logo)
                origens.append(dict(caixa=[x, y, w, h], usado=False, nota=round(nota, 2)))
                continue
        soma[oy:oy + h, ox:ox + w] += P
        cont[oy:oy + h, ox:ox + w] += Mp
        origens.append(dict(caixa=[x, y, w, h], usado=True, nota=round(nota, 2), desloc=[int(ox - x), int(oy - y)]))
    T = np.where(cont > 0, soma / np.maximum(cont, 1e-6), 0).astype(np.float32)
    ys, xs = np.nonzero(T > _limiar(T[cont > 0]))
    if len(ys) < 10:
        return None
    m = 3
    y0, y1, x0, x1 = max(0, ys.min() - m), min(CH, ys.max() + 1 + m), max(0, xs.min() - m), min(CW, xs.max() + 1 + m)
    return T[y0:y1, x0:x1].copy(), cont[y0:y1, x0:x1].copy(), origens


# ------------------------------------------------------------------ 3. procurar o carimbo
def _picos(R, tw, th, limiar, n):
    R = R.copy()
    out = []
    for _ in range(n):
        _, v, _, p = cv2.minMaxLoc(R)
        if v < limiar:
            break
        out.append((p[0], p[1], float(v)))
        cv2.rectangle(R, (p[0] - tw // 2, p[1] - th // 2), (p[0] + tw // 2, p[1] + th // 2), -1, -1)
    return out


def _prova(A, F, x, y):
    """Prova da camada: marca dentro do desenho, quase nada no anel em volta. 0..1."""
    H, W = A.shape
    th, tw = F.shape
    X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + tw), min(H, y + th)
    if X1 - X0 < 4 or Y1 - Y0 < 4:
        return 0.0, 0.0
    f = F[Y0 - y:Y1 - y, X0 - x:X1 - x]
    a = A[Y0:Y1, X0:X1]
    dentro = f > 0
    anel = (cv2.dilate(f.astype(np.uint8), _ker(3)) > 0) & ~(cv2.dilate(f.astype(np.uint8), _ker(1)) > 0)
    if dentro.sum() < 8 or anel.sum() < 8:
        return 0.0, float(dentro.sum()) / max(1, F.sum())
    di, fo = float(np.median(a[dentro])), float(np.mean(a[anel]))
    vis = float(dentro.sum()) / max(1.0, float(F.sum()))
    return float(np.clip((di - fo) / max(di, 1e-3), 0, 1)) if di > 0.02 else 0.0, vis


def procurar(A, T, forma, excluir_linhas=None):
    """Acha todas as cópias (inteiras ou cortadas na borda). Devolve [dict(x, y, nota, prova, visivel)]."""
    th, tw = T.shape
    As = A if excluir_linhas is None else A * (excluir_linhas == 0)
    Pad = cv2.copyMakeBorder(As, th, th, tw, tw, cv2.BORDER_CONSTANT, value=0)
    Ts = cv2.GaussianBlur(T, (0, 0), 0.8)
    R = np.nan_to_num(cv2.matchTemplate(Pad, Ts, cv2.TM_CCOEFF_NORMED))
    pk = _picos(R, tw, th, 0.12, CONF["max_copias"])
    if not pk:
        return []
    topo = max(p[2] for p in pk)
    achados = []
    for px, py, v in pk:
        x, y = px - tw, py - th
        pr, vis = _prova(A, forma, x, y)
        if vis < 0.25:
            continue
        # cópia cortada na borda tem nota menor: a régua é proporcional ao pedaço visível
        regua = CONF["minimo_rel"] * topo * (0.55 + 0.45 * min(1.0, vis))
        if v >= regua and pr >= CONF["prova"]:
            achados.append(dict(x=int(x), y=int(y), nota=round(v, 3), prova=round(pr, 3), visivel=round(vis, 2)))
    return achados


def _mediana_nan(P):
    """Mediana ao longo do eixo 0 ignorando NaN (rápida: ordena uma vez; NaN vai para o fim)."""
    S = np.sort(P, axis=0)
    n = np.isfinite(P).sum(0)
    lo = np.clip((n - 1) // 2, 0, P.shape[0] - 1)
    hi = np.clip(n // 2, 0, P.shape[0] - 1)
    a = np.take_along_axis(S, lo[None], 0)[0]
    b = np.take_along_axis(S, hi[None], 0)[0]
    return np.where(n > 0, 0.5 * (a + b), np.nan).astype(np.float32)


def refazer_pela_mediana(A, achados, th, tw):
    """Carimbo limpo: mediana das cópias alinhadas (a foto de baixo some, a logo fica). Cópia cortada na borda
    entra com a parte que aparece; cada pixel precisa de pelo menos 2 cópias."""
    H, W = A.shape
    pilha = []
    for a in achados:
        c = np.full((th, tw), np.nan, np.float32)
        x, y = a["x"], a["y"]
        X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + tw), min(H, y + th)
        if X1 - X0 > 0.3 * tw and Y1 - Y0 > 0.3 * th:
            c[Y0 - y:Y1 - y, X0 - x:X1 - x] = A[Y0:Y1, X0:X1]
            pilha.append(c)
    if len(pilha) < CONF["mediana_min"]:
        return None, len(pilha)
    P = np.stack(pilha)
    n = np.isfinite(P).sum(0)
    med = _mediana_nan(P)
    med = np.where(n >= 2, np.nan_to_num(med), np.nan)
    return med.astype(np.float32), len(pilha)


def _alinhar_fino(A, T, a, raio=2):
    """Ajuste de ±2 px de cada cópia pelo mapa de marca."""
    H, W = A.shape
    th, tw = T.shape
    x, y = a["x"], a["y"]
    X0, Y0 = max(0, x - raio), max(0, y - raio)
    X1, Y1 = min(W, x + tw + raio), min(H, y + th + raio)
    if X1 - X0 < tw or Y1 - Y0 < th:
        return a
    R = np.nan_to_num(cv2.matchTemplate(A[Y0:Y1, X0:X1], T, cv2.TM_CCORR_NORMED))
    _, v, _, p = cv2.minMaxLoc(R)
    return dict(a, x=int(X0 + p[0]), y=int(Y0 + p[1]))


def _recorte(A, x, y, w, h):
    H, W = A.shape
    out = np.zeros((h, w), np.float32)
    X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if X1 > X0 and Y1 > Y0:
        out[Y0 - y:Y1 - y, X0 - x:X1 - x] = A[Y0:Y1, X0:X1]
    return out, (X0 - x == 0 and Y0 - y == 0 and X1 - X0 == w and Y1 - Y0 == h)


def _aparar(T, lim, m=3):
    ys, xs = np.nonzero(T > lim)
    if len(ys) < 10:
        return None, (0, 0)
    y0, x0 = max(0, ys.min() - m), max(0, xs.min() - m)
    return T[y0:ys.max() + 1 + m, x0:xs.max() + 1 + m].copy(), (int(x0), int(y0))


def montar_carimbo(A, pincel, r):
    """As pinceladas viram UM carimbo da logo:
    1) a pincelada com mais marca é a referência; ela é procurada na foto (acha as outras cópias);
    2) cada outra pincelada é encaixada na cópia mais perto dela → vira um pedaço no MESMO desenho (união das marcações);
    3) o desenho é refeito pela mediana de todas as cópias (a foto de baixo some, a logo fica), só dentro da união;
    4) com o carimbo inteiro, procura de novo na foto toda e refaz a mediana."""
    peds = _pedacos(pincel)
    if not peds:
        return None
    peds.sort(key=lambda q: -float((A * q[0]).sum()))
    m0, (x, y, w, h) = peds[0]
    P0 = (A[y:y + h, x:x + w] * m0[y:y + h, x:x + w]).astype(np.float32)
    lim0 = _limiar(P0[m0[y:y + h, x:x + w]])
    F0 = (P0 > lim0).astype(np.uint8)
    if F0.sum() < 10:
        return None
    ach0 = procurar(A, P0, F0)
    if not any(abs(a["x"] - x) <= 3 and abs(a["y"] - y) <= 3 for a in ach0):
        ach0.append(dict(x=x, y=y, nota=1.0, prova=1.0, visivel=1.0))
    origens = [dict(caixa=[x, y, w, h], usado=True, referencia=True)]
    lugares = [(m0[y:y + h, x:x + w], 0, 0)]
    for mi, (xi, yi, wi, hi) in peds[1:]:
        ci = np.array([xi + wi / 2.0, yi + hi / 2.0])
        melhor = None
        for a in ach0:
            # posição da pincelada no desenho da referência, se ela pertence a esta cópia
            ox, oy = xi - a["x"], yi - a["y"]
            d = np.hypot(*(ci - np.array([a["x"] + w / 2.0, a["y"] + h / 2.0])))
            if melhor is None or d < melhor[0]:
                melhor = (d, ox, oy)
        if melhor is None or melhor[0] > 1.2 * max(w, h, wi, hi):
            origens.append(dict(caixa=[xi, yi, wi, hi], usado=False))
            continue
        lugares.append((mi[yi:yi + hi, xi:xi + wi], melhor[1], melhor[2]))
        origens.append(dict(caixa=[xi, yi, wi, hi], usado=True, desloc=[int(melhor[1]), int(melhor[2])]))
    ex0 = min(o[1] for o in lugares)
    ey0 = min(o[2] for o in lugares)
    ex1 = max(o[1] + o[0].shape[1] for o in lugares)
    ey1 = max(o[2] + o[0].shape[0] for o in lugares)
    EW, EH = ex1 - ex0, ey1 - ey0
    U = np.zeros((EH, EW), np.uint8)
    soma = np.zeros((EH, EW), np.float32)
    cont = np.zeros((EH, EW), np.float32)
    for (m, ox, oy), (_, (bx, by, bw, bh)) in zip(lugares, [peds[0]] + [p for p, o in zip(peds[1:], origens[1:]) if o["usado"]]):
        U[oy - ey0:oy - ey0 + m.shape[0], ox - ex0:ox - ex0 + m.shape[1]] |= m.astype(np.uint8)
        soma[oy - ey0:oy - ey0 + bh, ox - ex0:ox - ex0 + bw] += A[by:by + bh, bx:bx + bw] * m
        cont[oy - ey0:oy - ey0 + bh, ox - ex0:ox - ex0 + bw] += m
    Ud = cv2.dilate(U, _ker(max(2, r // 2))).astype(np.float32)
    pilha = []
    for a in ach0:
        c, inteira = _recorte(A, a["x"] + ex0, a["y"] + ey0, EW, EH)
        if inteira:
            pilha.append(c)
    if len(pilha) >= CONF["mediana_min"]:
        T = np.median(np.stack(pilha), 0) * Ud
    else:
        T = np.where(cont > 0, soma / np.maximum(cont, 1e-6), 0) * Ud
    T, _ = _aparar(T.astype(np.float32), _limiar(T[Ud > 0]))
    if T is None:
        return None
    # 4) procura com o carimbo inteiro e refaz a mediana (duas voltas)
    n_med = len(pilha)
    for _ in range(2):
        forma = (T > _limiar(T)).astype(np.uint8)
        ach = procurar(A, T, forma)
        T2, n = refazer_pela_mediana(A, ach, *T.shape)
        if T2 is None:
            break
        n_med = n
        T = np.where(np.isfinite(T2), T2, T) * (cv2.dilate(forma, _ker(2)) > 0)
    forma = (T > _limiar(T)).astype(np.uint8)
    ach = procurar(A, T, forma)
    T, desl = crescer(A, T, forma, ach, r)
    ach = [dict(a, x=a["x"] - desl[0], y=a["y"] - desl[1]) for a in ach]
    forma = (T > _limiar(T)).astype(np.uint8)
    return T.astype(np.float32), forma, ach, origens, n_med


def crescer(A, T, forma, ach, r, voltas=3):
    """A pincelada pode ter pego só parte da logo. Em volta do carimbo, o que aparece IGUAL na maioria das cópias
    (voto de 2/3, pelo menos 2 cópias) e encosta no desenho é logo também: o carimbo cresce até a logo inteira.
    Devolve (carimbo novo, deslocamento da origem)."""
    if len(ach) < 2:
        return T, (0, 0)
    th, tw = T.shape
    mx, my = int(0.35 * tw) + r, int(0.6 * th) + r
    EW, EH = tw + 2 * mx, th + 2 * my
    H, W = A.shape
    pilha, val = [], []
    for a in ach:
        c = np.full((EH, EW), np.nan, np.float32)
        x, y = a["x"] - mx, a["y"] - my
        X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + EW), min(H, y + EH)
        if X1 > X0 and Y1 > Y0:
            c[Y0 - y:Y1 - y, X0 - x:X1 - x] = A[Y0:Y1, X0:X1]
        pilha.append(c)
    P = np.stack(pilha)
    nval = np.isfinite(P).sum(0)
    lim = _limiar(T[forma > 0]) if forma.any() else 0.05
    with np.errstate(invalid="ignore"):
        voto = np.where(nval > 0, np.nansum(P > lim, 0) / np.maximum(nval, 1), 0)
        med = np.where(nval > 0, _mediana_nan(P), 0)
    med = np.nan_to_num(med)
    cand = (voto >= 0.66) & (nval >= 2) & (med > lim)
    F = np.zeros((EH, EW), np.uint8)
    F[my:my + th, mx:mx + tw] = forma
    for _ in range(voltas):
        n, lab = cv2.connectedComponents(cand.astype(np.uint8), connectivity=8)
        toca = np.unique(lab[(cv2.dilate(F, _ker(max(2, int(1.5 * r)))) > 0) & (lab > 0)])
        novo = np.isin(lab, toca[toca > 0]) | (F > 0)
        if novo.sum() == F.sum():
            break
        F = novo.astype(np.uint8)
    T2 = np.zeros((EH, EW), np.float32)
    T2[my:my + th, mx:mx + tw] = T
    T2 = np.where(F > 0, np.maximum(T2, med * (F > 0)), T2 * (cv2.dilate(F, _ker(2)) > 0))
    T3, (ox, oy) = _aparar(T2.astype(np.float32), lim)
    if T3 is None:
        return T, (0, 0)
    return T3, (mx - ox, my - oy)


# ------------------------------------------------------------------ 4. tirar só o carimbo
def _desloca(T, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(T, M, (T.shape[1], T.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)


def _sobra(J, Tm, r, clara, direcoes=()):
    """Quanto ainda sobra de marca dentro do desenho depois da conta (0 = sumiu)."""
    a = mapa(np.clip(J, 0, 255).astype(np.uint8), r, clara, direcoes, rapido=True)
    return float((a * Tm).sum() / max(Tm.sum(), 1e-6))


def _fundo_fora(I, fora, sigmas=(1.5, 3.0, 6.0, 12.0)):
    """(Opus 24/11) Foto de baixo estimada SÓ pelos pixels de fora da marca (convolução normalizada; em cada pixel vale a
    menor escala que alcança pixels de fora). Devolve (fundo, desvio local dos pixels de fora)."""
    f = fora.astype(np.float32)
    B = np.zeros_like(I)
    V = np.zeros(I.shape[:2], np.float32)
    feito = np.zeros(f.shape, bool)
    L = I.mean(2)
    for s in sigmas:
        w = cv2.GaussianBlur(f, (0, 0), s)
        Bs = np.stack([cv2.GaussianBlur(I[..., c] * f, (0, 0), s) for c in range(I.shape[2])], -1) / np.maximum(w, 1e-6)[..., None]
        m1 = cv2.GaussianBlur(L * f, (0, 0), s) / np.maximum(w, 1e-6)
        m2 = cv2.GaussianBlur(L * L * f, (0, 0), s) / np.maximum(w, 1e-6)
        ok = (w > 0.2) & ~feito
        B[ok] = Bs[ok]
        V[ok] = np.sqrt(np.maximum(m2 - m1 * m1, 0))[ok]
        feito |= ok
    B[~feito] = Bs[~feito]
    V[~feito] = 60.0
    return B, V


def _guarda(I, J, Tm, Wc, clara, extra=False):
    """(Opus 24/11) GUARDA DA EVIDÊNCIA. A conta do carimbo só pode tirar de cada pixel o que o próprio pixel mostra de
    marca: quanto ele está acima (marca clara) do fundo estimado pelos vizinhos de FORA da marca (+ folga m0; a folga
    pela textura, kv, ficou 0 na prova). Pixel cuja diferença para o fundo não tem a cor da camada (linha colorida da
    foto que entrou no carimbo) quase não perde nada. Pixel sem marca (degrau, linha, borda larga demais do carimbo)
    fica como estava: nem mancha escura, nem contorno, nem "mexeu fora".
    Devolve (recorte, evidência): a evidência é a correlação entre o que os pixels mostram e o desenho do carimbo;
    cópia achada em lugar errado (textura parecida) tem evidência baixa e o tirar() não mexe nela (CONF evid_min).
    (Medido e descartado na bancada: piso contra o fantasma, fusão suave forma x evidência, só a evidência.)"""
    g = CONF["guarda_conf"]
    sup = (Tm > g["sup"]).astype(np.uint8)
    fora = cv2.dilate(sup, _ker(1)) == 0
    B, V = _fundo_fora(I, fora)
    D = Wc[None, None] - B
    den = np.maximum((D * D).sum(2), 300.0)
    a_pix = ((I - B) * D).sum(2) / den
    res = np.abs(I - B - a_pix[..., None] * D).max(2)            # cor que não é da camada (linha colorida da foto)
    escala = np.sqrt(den / 3.0)
    folga = g["m0"] + g["kv"] * V / np.maximum(escala, 20.0)
    a_cor = np.where(res > g["res"] + 0.5 * V, np.minimum(a_pix, g["m0"]), a_pix)
    a_up = np.clip(a_cor + folga, 0, 0.97)
    Jf = (I - a_up[..., None] * Wc) / (1 - a_up[..., None])
    out = np.maximum(J, Jf) if clara else np.minimum(J, Jf)
    m = sup > 0
    ev = float(np.corrcoef(a_pix[m], Tm[m])[0, 1]) if m.sum() > 20 and a_pix[m].std() > 1e-6 and Tm[m].std() > 1e-6 else 0.0
    if extra:
        return out, ev, dict(a_cor=a_cor, B=B, V=V, sup=sup)
    return out, ev


def _anel_evidencia(I, J, Tm, Wc, clara, s, gx):
    """(Opus 24/11, juiz) FANTASMA CLARO NO CONTORNO: no anel fino da letra (a borda do carimbo + anel_fora px para
    fora, onde a letra real pode ser mais larga que o carimbo médio) a força da camada sai da EVIDÊNCIA do próprio
    pixel (quanto ele está acima do fundo dos vizinhos de fora, na cor da camada), limitada a anel_ev x força da
    cópia. Só tira MAIS onde o modelo tirou menos que a evidência (o contrário a guarda já faz)."""
    tmx = max(float(Tm.max()), 1e-3)
    sup = (Tm > 0.02).astype(np.uint8)
    nf = int(CONF.get("anel_fora", 1))
    larg = cv2.dilate(sup, _ker(nf)) > 0 if nf > 0 else sup > 0
    anel = larg & (Tm < CONF.get("anel_lim", 0.6) * tmx)
    a = np.clip(gx["a_cor"], 0, CONF["anel_ev"] * s)
    if nf > 0:                                         # fora do carimbo: só se a borda da letra continua (vizinho forte)
        viz = cv2.dilate((Tm > 0.25 * tmx).astype(np.uint8), _ker(nf + 1)) > 0
        anel &= (sup > 0) | viz
    a = np.where(anel, a, 0.0)
    Jf = (I - a[..., None] * Wc) / (1 - a[..., None])
    out = np.minimum(J, Jf) if clara else np.maximum(J, Jf)
    out = np.where(anel[..., None], out, J)
    return out, anel & (a > 0.005)


def _encaixe_lk(I, Tm, s, Wc, voltas=3, raio=0.75):
    """(Opus 24/11, juiz) ENCAIXE FINO PELA EVIDÊNCIA (Lucas-Kanade): o fantasma que sobra no contorno da letra (claro
    de um lado, escuro do outro) é a cópia fora do lugar por fração de pixel. Em cada pixel a evidência de marca é
    a = ((I-B)·(W-B))/|W-B|² com B = fundo dos vizinhos de fora; o modelo é a = s·T(p+d) ≈ s·T + (s·d)·∇T. Mínimos
    quadrados dão a força s e o deslocamento d (até 'raio' px) de cada cópia, sem gabarito. Só fica se a conta casar
    melhor com a evidência (erro menor) que o encaixe da busca."""
    sup = (Tm > 0.05).astype(np.uint8)
    if sup.sum() < 30:
        return None
    fora = cv2.dilate(sup, _ker(1)) == 0
    B, V = _fundo_fora(I, fora)
    D = Wc[None, None] - B
    den = np.maximum((D * D).sum(2), 300.0)
    a_pix = ((I - B) * D).sum(2) / den
    res = np.abs(I - B - a_pix[..., None] * D).max(2)
    usa = (cv2.dilate(sup, _ker(2)) > 0) & (res < 15.0 + 0.5 * V) & (np.sqrt(den / 3.0) > 40) & (V < 12)
    if usa.sum() < 30:
        return None
    w = usa.astype(np.float32)

    def erro(T_, s_):
        e = (a_pix - np.clip(s_ * T_, 0, 0.97)) * w
        return float((e * e).sum())
    e0 = erro(Tm, s)
    dx = dy = 0.0
    sc = s
    for _ in range(voltas):
        Tc = _desloca(Tm, -dx, -dy)
        gx = cv2.Sobel(Tc, cv2.CV_32F, 1, 0, ksize=3) / 8.0
        gy = cv2.Sobel(Tc, cv2.CV_32F, 0, 1, ksize=3) / 8.0
        Aq = np.stack([Tc[usa], gx[usa], gy[usa]], 1)
        b = a_pix[usa]
        try:
            sol = np.linalg.lstsq(Aq, b, rcond=None)[0]
        except Exception:
            return None
        sc = float(sol[0])
        if not (0.02 < sc < 0.95):
            return None
        dx = float(np.clip(dx + sol[1] / sc, -raio, raio))
        dy = float(np.clip(dy + sol[2] / sc, -raio, raio))
    T1 = _desloca(Tm, -dx, -dy)
    # força de novo com o encaixe novo (só a força)
    m = usa & (T1 > 0.05)
    if m.sum() < 30:
        return None
    s1 = float(np.clip((a_pix[m] * T1[m]).sum() / max((T1[m] ** 2).sum(), 1e-6), 0.02, 0.95))
    melhor = (erro(T1, s1), T1, s1)
    if CONF.get("lk_largura") or CONF.get("lk_borda"):
        # LARGURA da letra e FORÇA DA BORDA separada da do miolo, pela mesma evidência (mínimos quadrados):
        # a letra real pode ser um pouco mais gorda/magra que o carimbo médio e a borda dela mais forte/fraca
        tmx = max(float(T1.max()), 1e-3)
        k3 = np.ones((3, 3), np.uint8)
        dil, ero = cv2.dilate(T1, k3), cv2.erode(T1, k3)
        ws = (-0.5, -0.25, 0.0, 0.25, 0.5) if CONF.get("lk_largura") else (0.0,)
        for wl in ws:
            Tw = T1 + wl * (dil - T1) if wl > 0 else T1 + wl * (T1 - ero)
            if CONF.get("lk_borda"):
                miolo = Tw > 0.6 * tmx
                Tmi, Tbo = np.where(miolo, Tw, 0), np.where(miolo, 0, Tw)
                mm = usa & (Tw > 0.02)
                Aq = np.stack([Tmi[mm], Tbo[mm]], 1)
                try:
                    sm, sb = np.linalg.lstsq(Aq, a_pix[mm], rcond=None)[0]
                except Exception:
                    continue
                if not (0.02 < sm < 0.95):
                    continue
                rb = float(np.clip(sb / sm, 0.6, 1.6))
                Tw = Tmi + rb * Tbo
                sw = float(sm)
            else:
                mm = usa & (Tw > 0.05)
                sw = float(np.clip((a_pix[mm] * Tw[mm]).sum() / max((Tw[mm] ** 2).sum(), 1e-6), 0.02, 0.95))
            e = erro(Tw, sw)
            if e < melhor[0]:
                melhor = (e, Tw, sw)
    if CONF.get("lk_rampa"):
        # (Opus 24/11) FORÇA QUE MUDA AO LONGO DA MARCA (marca em degradê, "sujo"): força = s0 + sx·x + sy·y,
        # pela mesma evidência (mínimos quadrados). Só fica se casar melhor.
        _, Tw, sw = melhor
        hh_, ww_ = Tw.shape
        yy, xx = np.mgrid[0:hh_, 0:ww_].astype(np.float32)
        xn, yn = (xx - ww_ / 2.0) / max(ww_, 1), (yy - hh_ / 2.0) / max(hh_, 1)
        mm = usa & (Tw > 0.02)
        if mm.sum() > 60:
            Aq = np.stack([Tw[mm], (Tw * xn)[mm], (Tw * yn)[mm]], 1)
            try:
                c0, c1, c2 = np.linalg.lstsq(Aq, a_pix[mm], rcond=None)[0]
            except Exception:
                c0 = 0.0
            if 0.02 < c0 < 0.95:
                R = np.clip(1 + (c1 * xn + c2 * yn) / c0, 0.25, 4.0).astype(np.float32)
                Tr = Tw * R
                er = erro(Tr, float(c0))
                if er < CONF.get("lk_rampa_ganho", 0.9) * melhor[0]:
                    melhor = (er, Tr, float(c0))
    if melhor[0] < CONF.get("lk_ganho", 0.97) * e0:
        return melhor[1], melhor[2]
    return None


def tirar_copia(img, x, y, T, r, clara, W_cor=None):
    """Desfaz a camada da cópia em (x, y). Só os pixels do carimbo mudam. Devolve (recorte novo, caixa, info)."""
    H, W = img.shape[:2]
    th, tw = T.shape
    m = 2 + int(r)
    X0, Y0, X1, Y1 = max(0, x - m), max(0, y - m), min(W, x + tw + m), min(H, y + th + m)
    if X1 - X0 < 4 or Y1 - Y0 < 4:
        return None
    I = img[Y0:Y1, X0:X1].astype(np.float32)
    Tc = np.zeros((Y1 - Y0, X1 - X0), np.float32)
    tx0, ty0 = X0 - x, Y0 - y                     # recorte do carimbo que cai dentro da foto
    sx0, sy0 = max(0, tx0), max(0, ty0)
    sx1, sy1 = min(tw, X1 - x), min(th, Y1 - y)
    if sx1 - sx0 < 2 or sy1 - sy0 < 2:              # (Opus 24/11) cópia quase toda fora da foto
        return None
    Tc[sy0 - ty0:sy1 - ty0, sx0 - tx0:sx1 - tx0] = T[sy0:sy1, sx0:sx1]
    tmax = float(np.percentile(T[T > 0], 99)) if (T > 0).any() else 1.0
    Tn = np.clip(Tc / max(tmax, 1e-3), 0, 1)                    # forma 0..1
    if CONF.get("aplainar"):
        # (Opus 24/11) a marca é uma camada de força IGUAL no miolo (a letra não é mais fraca no meio); o mapa do
        # carimbo afunda no miolo de traço grosso e oscila com a textura. Miolo = patamar; só a borda fica gradual.
        Tn = np.clip(Tn / CONF["aplainar"], 0, 1)
    if Tn.max() <= 0:
        return None
    sel = Tn > 0.05
    # fundo só para medir a força: canal a canal, sem os traços finos
    k = _ker(r)
    if clara:
        B = cv2.morphologyEx(I, cv2.MORPH_OPEN, k)
    else:
        B = cv2.morphologyEx(I, cv2.MORPH_CLOSE, k)
    Wc = np.full(3, CONF.get("W_clara", 250.0) if clara else 5.0, np.float32) if W_cor is None else np.asarray(W_cor, np.float32)
    D = (Wc[None, None] - B)
    num = ((I - B) * D * Tn[..., None])[sel].sum()
    den = ((D * Tn[..., None]) ** 2)[sel].sum()
    s0 = float(np.clip(num / max(den, 1e-6), 0.02, 0.95))

    def conta(Tm, s):
        Aa = np.clip(s * Tm, 0, 0.97)[..., None]
        return (I - Aa * Wc) / (1 - Aa)
    sel_u8 = cv2.dilate(sel.astype(np.uint8), _ker(1)).astype(np.float32)
    # fundo de comparação: média local só dos pixels FORA do desenho (convolução normalizada)
    fora = (cv2.dilate(sel.astype(np.uint8), _ker(2)) == 0).astype(np.float32)
    sg = max(2.0, 1.2 * r)
    den_f = cv2.GaussianBlur(fora, (0, 0), sg) + 1e-4
    miolo = Tn > 0.6
    borda = (Tn > 0.08) & ~miolo

    def nota(Tm, s):
        J = conta(Tm, s)
        if CONF.get("regua") == "correlacao":
            # o que sobra na foto não pode ter a FORMA da logo: correlação (detalhe fino da foto x detalhe fino do
            # carimbo) = 0. Sobrou marca → positiva; tirou demais → negativa. Textura e degrau não têm a forma da logo.
            LJ = J.mean(2)
            hp = LJ - cv2.GaussianBlur(LJ, (0, 0), sg)
            ht = Tm - cv2.GaussianBlur(Tm, (0, 0), sg)
            return abs(float((hp * ht).sum()) / max(float((ht * ht).sum()), 1e-6)) / 255.0, J
        if CONF.get("regua") == "sobra":
            return _sobra(J, sel_u8, r, clara) + _sobra(J, sel_u8, r, not clara), J
        LJ = J.mean(2)
        Bg = cv2.GaussianBlur(LJ * fora, (0, 0), sg) / den_f
        R = LJ - Bg
        # o miolo e a borda da letra têm que ficar no tom do fundo em volta: nem mais claro (sobrou marca)
        # nem mais escuro (tirou demais / contorno escuro)
        a1 = abs(float(R[miolo].mean())) if miolo.any() else 0.0
        a2 = abs(float(R[borda].mean())) if borda.any() else 0.0
        return a1 + a2, J
    # 1) força x quanto a borda do desenho pesa (gama: borda borrada do mapa costuma ser mais gorda que a letra)
    melhor = None
    for g in CONF["gamas"]:
        Tg = Tn ** g
        for f in CONF["fs"]:
            sc = min(0.95, s0 * f)
            n_, J = nota(Tg, sc)
            if melhor is None or n_ < melhor[0]:
                melhor = (n_, sc, Tg, J, g)
    # 2) encaixe: primeiro de pixel inteiro (até 2 px: a cópia pode estar fora do lugar médio), depois meio pixel
    if CONF["busca_fina"]:
        _, s_b, _, _, g_b = melhor
        centro = (0.0, 0.0)
        for passo, raio_b, fs_b in ((1.0, 2, (1.0,)), (0.5, 1, (0.92, 1.0, 1.08))):
            cx, cy = centro
            for kx in range(-raio_b, raio_b + 1):
                for ky in range(-raio_b, raio_b + 1):
                    dx, dy = cx + kx * passo, cy + ky * passo
                    if not (dx or dy):
                        continue
                    Tm = _desloca(Tn, dx, dy) ** g_b
                    for f in fs_b:
                        sc = min(0.95, s_b * f)
                        n_, J = nota(Tm, sc)
                        if n_ < melhor[0]:
                            melhor = (n_, sc, Tm, J, g_b)
                            centro = (dx, dy)
    melhor = melhor[:4]
    sob, s, Tm, J = melhor
    if CONF.get("lk"):
        r_lk = _encaixe_lk(I, Tm, s, Wc, int(CONF["lk"]), float(CONF.get("lk_raio", 0.75)))
        if r_lk is not None:
            Tm, s = r_lk
            J = conta(Tm, s)
    ajuste = sob
    if CONF["borda_variantes"]:
        # a borda da letra na foto pode ser mais dura ou mais macia que o carimbo médio (compressão, ampliação):
        # testa versões da borda e fica com a que deixa o anel da letra no tom do fundo (nem claro, nem escuro)
        anel_b = (cv2.dilate((Tm > 0.05).astype(np.uint8), _ker(1)) > 0) & (Tm < 0.5 * max(float(Tm.max()), 1e-3))

        def nota_borda(Jv):
            LJ = Jv.mean(2)
            Bg = cv2.GaussianBlur(LJ * fora, (0, 0), sg) / den_f
            R = (LJ - Bg)[anel_b]
            return float(np.abs(R).mean()) if R.size else 0.0
        base_n = nota_borda(J)
        for Tv in (np.clip(cv2.GaussianBlur(Tm, (0, 0), 0.7), 0, 1), np.clip(Tm, 0, 1) ** 1.6,
                   np.clip(cv2.erode(Tm, np.ones((2, 2), np.uint8)) * 0.5 + Tm * 0.5, 0, 1)):
            Jv = conta(Tv, s)
            nv = nota_borda(Jv)
            if nv < 0.85 * base_n:
                base_n, Tm, J = nv, Tv, Jv
    if CONF["borda_pixel"]:
        # 3) acabamento da borda, pixel a pixel: na borda da letra o desenho médio nunca casa 100% (meio pixel,
        # compressão, foto ampliada). Ali a força de cada pixel sai do próprio tom: quanto ele está acima do fundo
        # LOGO em volta (vizinhos de fora a 2-3 px), limitada perto do que o carimbo diz.
        LI = I.mean(2)
        sup = (Tm > 0.02).astype(np.uint8)
        fora2 = (cv2.dilate(sup, _ker(1)) == 0).astype(np.float32)
        d2 = cv2.GaussianBlur(fora2, (0, 0), 2.5) + 1e-4
        Bg = cv2.GaussianBlur(I.mean(2) * fora2, (0, 0), 2.5) / d2
        Wl = float(np.mean(Wc))
        a_pix = (LI - Bg) / np.maximum(Wl - Bg, 1.0) if clara else (Bg - LI) / np.maximum(Bg - Wl, 1.0)
        a_mod = np.clip(s * Tm, 0, 0.97)
        anel = (cv2.dilate(sup, _ker(1)) > 0) & (Tm < 0.6 * float(Tm.max())) & (d2 > 0.08)
        a_nova = np.where(anel, np.clip(a_pix, 0.3 * a_mod, np.maximum(1.7 * a_mod, 0.25 * s)), a_mod)
        Aa = np.clip(a_nova, 0, 0.97)[..., None]
        J = (I - Aa * Wc) / (1 - Aa)
        Tm = np.maximum(Tm, (a_nova > 0.005) * 0.03)
    if CONF["sem_contorno"]:
        # nunca criar contorno: a conta não pode deixar um pixel da logo mais escuro (marca clara) / mais claro
        # (marca escura) que o fundo em volta além da variação natural da textura ali. Onde passaria, a força
        # daquele pixel é reduzida até o tom do fundo.
        LI = I.mean(2)
        LJ0 = J.mean(2)
        Bg = cv2.GaussianBlur(LJ0 * fora, (0, 0), sg) / den_f
        var = cv2.GaussianBlur((LJ0 - Bg) ** 2 * fora, (0, 0), sg) / den_f
        tol = 1.5 * np.sqrt(np.maximum(var, 4.0))
        Wl = float(np.mean(Wc))
        a_mod = np.clip(s * Tm, 0, 0.97)
        if clara:
            alvo = Bg - tol
            a_lim = np.clip((LI - alvo) / np.maximum(Wl - alvo, 1.0), 0, 0.97)
            ruim = (LJ0 < alvo) & (Tm > 0.02) & (den_f > 0.05)
        else:
            alvo = Bg + tol
            a_lim = np.clip((alvo - LI) / np.maximum(alvo - Wl, 1.0), 0, 0.97)
            ruim = (LJ0 > alvo) & (Tm > 0.02) & (den_f > 0.05)
        if ruim.any():
            a_n = np.where(ruim, np.minimum(a_mod, a_lim), a_mod)[..., None]
            J = (I - a_n * Wc) / (1 - a_n)
    if CONF["costura"]:
        # costura da borda: pixel da borda da letra que ainda destoa do fundo em volta (contorno claro ou escuro que
        # sobrou por meio pixel de diferença entre a cópia e o carimbo) é refeito com os vizinhos de fora. Só a
        # faixa fina da borda (1-2 px); o miolo continua vindo da conta (pixel real da foto).
        LJ0 = J.mean(2)
        sup = (Tm > 0.02).astype(np.uint8)
        faixa = (cv2.dilate(sup, _ker(1)) > 0) & ~(cv2.erode((Tm > 0.5 * float(Tm.max())).astype(np.uint8), _ker(1)) > 0)
        fora2 = (cv2.dilate(sup, _ker(1)) == 0).astype(np.float32)
        d2 = cv2.GaussianBlur(fora2, (0, 0), 2.5) + 1e-4
        Bg2 = cv2.GaussianBlur(LJ0 * fora2, (0, 0), 2.5) / d2
        var2 = cv2.GaussianBlur((LJ0 - Bg2) ** 2 * fora2, (0, 0), 2.5) / d2
        tol2 = np.maximum(CONF["costura_min"], 2.2 * np.sqrt(np.maximum(var2, 1.0)))
        ruim = faixa & (np.abs(LJ0 - Bg2) > tol2) & (d2 > 0.08)
        if ruim.any() and ruim.sum() < 0.35 * faixa.sum():
            J8 = np.clip(J, 0, 255).astype(np.uint8)
            J = cv2.inpaint(J8, ruim.astype(np.uint8) * 255, 2, cv2.INPAINT_TELEA).astype(np.float32)
    evid = None
    anel_x = None
    if CONF.get("guarda"):
        if CONF.get("anel_ev"):
            J, evid, gx = _guarda(I, J, Tm, Wc, clara, extra=True)
            J, anel_x = _anel_evidencia(I, J, Tm, Wc, clara, s, gx)
        else:
            J, evid = _guarda(I, J, Tm, Wc, clara)
    sob = _sobra(J, sel_u8, r, clara)
    # quanto da FORMA da logo ainda aparece (em tons de cinza; + = sobrou marca, - = tirou demais)
    LJ = J.mean(2)
    hp = LJ - cv2.GaussianBlur(LJ, (0, 0), sg)
    ht = Tm - cv2.GaussianBlur(Tm, (0, 0), sg)
    resto = float((hp * ht).sum()) / max(float((ht * ht).sum()), 1e-6) * (1 if clara else -1)
    perdido = (s * Tm) > CONF["opaco"]
    mexe = Tm > 0.02
    if anel_x is not None:
        mexe = mexe | anel_x
    J = np.where(mexe[..., None], J, I)                  # fora do carimbo (e do anel fino da letra): nada muda
    return np.clip(J, 0, 255), (X0, Y0, X1, Y1), dict(forca=round(s, 3), sobra=round(sob, 4), ajuste=round(ajuste, 3), resto=round(resto, 2), perdido=perdido, evid=evid)


def estimar_cor(img, ach, T, r):
    """Cor da marca (W) pela reta  I - B = a·W - a·B  no miolo de todas as cópias. None se a conta não fecha."""
    H, W = img.shape[:2]
    th, tw = T.shape
    Tn = T / max(float(np.percentile(T[T > 0], 99)) if (T > 0).any() else 1.0, 1e-3)
    miolo_t = Tn > 0.7
    if miolo_t.sum() < 20:
        return None
    Bs, Is = [], []
    sg = max(2.0, 1.2 * r)
    for a in ach:
        x, y = a["x"], a["y"]
        m = 2 + int(r) * 2
        X0, Y0, X1, Y1 = max(0, x - m), max(0, y - m), min(W, x + tw + m), min(H, y + th + m)
        if X1 - X0 < tw // 2 or Y1 - Y0 < th // 2:
            continue
        I = img[Y0:Y1, X0:X1].astype(np.float32)
        S = np.zeros((Y1 - Y0, X1 - X0), np.float32)
        M = np.zeros_like(S, bool)
        sx0, sy0 = max(0, X0 - x), max(0, Y0 - y)
        sx1, sy1 = min(tw, X1 - x), min(th, Y1 - y)
        S[sy0 + y - Y0:sy1 + y - Y0, sx0 + x - X0:sx1 + x - X0] = Tn[sy0:sy1, sx0:sx1]
        M[sy0 + y - Y0:sy1 + y - Y0, sx0 + x - X0:sx1 + x - X0] = miolo_t[sy0:sy1, sx0:sx1]
        fora = (cv2.dilate((S > 0.05).astype(np.uint8), _ker(2)) == 0).astype(np.float32)
        den = cv2.GaussianBlur(fora, (0, 0), sg) + 1e-4
        B = np.stack([cv2.GaussianBlur(I[..., c] * fora, (0, 0), sg) / den for c in range(3)], -1)
        ok = M & (den > 0.15)
        Bs.append(B[ok])
        Is.append(I[ok])
    if not Bs:
        return None
    B = np.concatenate(Bs).mean(1)
    I = np.concatenate(Is).mean(1)
    if len(B) < 50 or np.ptp(B) < 30:
        return None
    y = I - B
    keep = np.ones(len(B), bool)
    for _ in range(3):
        k, c = np.polyfit(B[keep], y[keep], 1)
        res = np.abs(y - (k * B + c))
        keep = res < max(3.0, 2.5 * float(np.median(res[keep])))
    a = -k
    if not (0.03 < a < 0.95):
        return None
    Wv = c / a
    if not (-10 < Wv < 275):
        return None
    Wv = float(np.clip(Wv, 0, 255))
    return (Wv, Wv, Wv)


def _preencher_perdido(img, perdido, esb):
    """Pixels opacos (foto perdida): Telea guiado — as linhas do esboço são redesenhadas por cima do preenchimento."""
    if not perdido.any():
        return img
    out = cv2.inpaint(img, perdido.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
    return out


# ------------------------------------------------------------------ forma pela borda (marca de uma cópia só)
# (Fable 23/11, bancada E:\PROJETOS\CIS\BANCADA_MARCA\fable\forma3.py; trazido para cá pelo Opus 24/11 sem mudar a conta)
# Marca que aparece UMA vez (texto, logo solto) não tem outras cópias para a mediana limpar o carimbo: o mapa da
# pincelada carrega junto linha, brilho e textura da foto. A marca é uma camada: em toda borda dela o lado de dentro =
# (1-s)·lado de fora + s·W, com a MESMA força s, seja qual for a foto por baixo; borda da foto não obedece essa conta.
#   1. pares (fora, dentro) ao longo das bordas dentro da pincelada -> força de cada par e resíduo de cor;
#   2. a força que mais se repete = força da marca; pares que concordam viram sementes (dentro = marca, fora = foto);
#   3. as sementes enchem a pincelada até as bordas (watershed): forma inteira, inclusive miolo de logo cheio;
#   4. alpha = força no miolo e proporcional na faixa da borda.
FB_CONF = dict(res=9.0, banda=2, sg=2.0, tol_s=0.3, peso_s=1, grad=12.0)


def _fb_amostra(I, xs, ys):
    return cv2.remap(I, xs.astype(np.float32), ys.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _fb_amostra1(I, x, y, larg=4096):
    """Amostra em pontos soltos (o remap do OpenCV não aceita linha com mais de 32 mil pontos)."""
    n = len(x)
    k = (n + larg - 1) // larg
    xx = np.zeros(k * larg, np.float32); yy = np.zeros(k * larg, np.float32)
    xx[:n] = x; yy[:n] = y
    out = _fb_amostra(I, xx.reshape(k, larg), yy.reshape(k, larg))
    return out.reshape(k * larg, -1)[:n]


def _fb_pares(img, pincel, clara, Wc):
    I = img.astype(np.float32)
    L = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 0.7).astype(np.float32)
    gx, gy = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)
    g = cv2.magnitude(gx, gy)
    nx, ny = gx / np.maximum(g, 1e-3), gy / np.maximum(g, 1e-3)
    H, W = L.shape
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    g1 = _fb_amostra(g, X + nx, Y + ny); g2 = _fb_amostra(g, X - nx, Y - ny)
    borda = (g >= g1) & (g > g2) & (g > FB_CONF["grad"]) & (pincel > 0)
    ys, xs = np.nonzero(borda)
    if len(ys) < 12:
        return None
    n_x, n_y = nx[ys, xs], ny[ys, xs]
    sinal = 1.0 if clara else -1.0
    melhor = None
    for d in (1.6, 2.6):
        xi, yi = xs + sinal * d * n_x, ys + sinal * d * n_y
        xo, yo = xs - sinal * d * n_x, ys - sinal * d * n_y
        den = _fb_amostra1(I, xi, yi)
        fo = _fb_amostra1(I, xo, yo)
        D = Wc[None] - fo
        s = ((den - fo) * D).sum(1) / np.maximum((D * D).sum(1), 200.0)
        res = np.abs(den - fo - s[:, None] * D).max(1)
        if melhor is None:
            melhor = [s, res, xi, yi, xo, yo]
        else:
            tr = s > melhor[0]               # borda borrada: a distância maior chega no patamar
            for k, v in enumerate((s, res, xi, yi, xo, yo)):
                melhor[k] = np.where(tr, v, melhor[k])
    s, res, xi, yi, xo, yo = melhor
    return dict(s=s, res=res, xi=xi, yi=yi, xo=xo, yo=yo)


def _fb_forca(P):
    ok = (P["res"] < FB_CONF["res"]) & (P["s"] > 0.04) & (P["s"] < 0.96)
    if ok.sum() < 12:
        return None
    h, _ = np.histogram(P["s"][ok], bins=46, range=(0.04, 0.96), weights=P["s"][ok] if FB_CONF["peso_s"] else None)
    hs = np.convolve(h.astype(np.float32), [0.25, 0.5, 1, 0.5, 0.25], "same")
    s0 = 0.04 + (int(np.argmax(hs)) + 0.5) * 0.02
    perto = ok & (np.abs(P["s"] - s0) < 0.2 * s0 + 0.03)
    if perto.sum() < 10:
        return None
    return float(np.median(P["s"][perto]))


def _fb_cor(img, P, clara, it=300, tol=8.0):
    """(Opus 24/11) COR DA MARCA pelos pares da borda: dentro = (1-s)·fora + s·W com s e W iguais em todas as bordas da
    marca. RANSAC numa reta por canal com a mesma inclinação k = 1 - s; W = b / s. None se não fecha."""
    I = img.astype(np.float32)
    den = _fb_amostra1(I, P["xi"], P["yi"]); fo = _fb_amostra1(I, P["xo"], P["yo"])
    n = len(den)
    if n < 30:
        return None
    rng = np.random.default_rng(12345)
    melhor = None
    for _ in range(it):
        i, j = rng.integers(0, n, 2)
        dfo = fo[i] - fo[j]
        if float((dfo * dfo).sum()) < 3 * 15.0 ** 2:
            continue
        k = float(((den[i] - den[j]) * dfo).sum() / (dfo * dfo).sum())
        if not (0.04 < k < 0.96):
            continue
        b = 0.5 * (den[i] - k * fo[i] + den[j] - k * fo[j])
        inl = np.abs(den - k * fo - b[None]).max(1) < tol
        c = int(inl.sum())
        if melhor is None or c > melhor[0]:
            melhor = (c, inl)
    if melhor is None or melhor[0] < max(30, 0.2 * n):
        return None
    inl = melhor[1]
    # refino: k comum, b por canal (mínimos quadrados nos pares que casam)
    F, D_ = fo[inl], den[inl]
    Fm, Dm = F.mean(0), D_.mean(0)
    k = float(((F - Fm) * (D_ - Dm)).sum() / max(((F - Fm) ** 2).sum(), 1e-6))
    if not (0.04 < k < 0.96):
        return None
    b = Dm - k * Fm
    s = 1 - k
    W = b / s
    if (W < -15).any() or (W > 270).any():
        return None
    # a cor tem de combinar com o lado da marca: marca clara = cor mais clara que a foto em volta (e vice-versa)
    if (float(W.mean()) - float(F.mean())) * (1 if clara else -1) < 10:
        return None
    return np.clip(W, 0, 255).astype(np.float32), float(s), int(melhor[0])


def forma_borda(img, pincel, clara=None):
    """Alpha da marca de UMA cópia (imagem inteira) pela borda da camada. None se a conta não fecha."""
    H, W = img.shape[:2]
    pin = (pincel > 0).astype(np.uint8)
    if clara is None:
        clara = _clara(img, pin)
    Wc = np.full(3, 250.0 if clara else 5.0, np.float32)
    P = _fb_pares(img, pin, clara, Wc)
    if P is None:
        return None
    W_cor = None
    if CONF.get("fb_cor"):
        cor = _fb_cor(img, P, clara)
        # só troca a cor quando ela é outra de verdade (logo colorida): branco/preto continuam como antes
        if cor is not None and np.abs(cor[0] - Wc).max() > CONF.get("fb_cor_dif", 40.0) and float(np.ptp(cor[0])) > CONF.get("fb_cor_croma", 40.0)                 and cor[1] <= CONF.get("fb_cor_smax", 0.8):          # força quase opaca = borda de objeto da foto, não camada
            def n_bons(P_):
                s_ = _fb_forca(P_)
                if s_ is None:
                    return 0
                return int(((P_["res"] < FB_CONF["res"]) & (np.abs(P_["s"] - s_) < FB_CONF["tol_s"] * s_ + 0.04)).sum())
            Pc = _fb_pares(img, pin, clara, cor[0])
            # a cor nova só fica se explica bem mais bordas que o branco/preto de sempre
            if Pc is not None and n_bons(Pc) > CONF.get("fb_cor_vence", 1.5) * max(1, n_bons(P)):
                Wc = cor[0]
                W_cor = tuple(float(v) for v in Wc)
                P = Pc
    s0 = _fb_forca(P)
    if s0 is None:
        return None
    bom = (P["res"] < FB_CONF["res"]) & (np.abs(P["s"] - s0) < FB_CONF["tol_s"] * s0 + 0.04)
    mk = np.zeros((H, W), np.int32)
    ri = lambda v, top: np.clip(np.rint(v).astype(int), 0, top - 1)
    mk[ri(P["yo"][bom], H), ri(P["xo"][bom], W)] = 1
    mk[ri(P["yi"][bom], H), ri(P["xi"][bom], W)] = 2
    mk[pin == 0] = 1
    lab = cv2.watershed(cv2.GaussianBlur(img, (0, 0), 0.6), mk.copy())
    marca = (lab == 2).astype(np.uint8)
    marca = cv2.morphologyEx(marca, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8)) & pin
    if marca.sum() < 8:
        return None
    I = img.astype(np.float32)
    fora = (cv2.dilate(marca, _ker(FB_CONF["banda"])) == 0).astype(np.float32)
    d2 = cv2.GaussianBlur(fora, (0, 0), FB_CONF["sg"]) + 1e-4
    Bg = np.stack([cv2.GaussianBlur(I[..., c] * fora, (0, 0), FB_CONF["sg"]) / d2 for c in range(3)], -1)
    D = Wc[None, None] - Bg
    a_pix = np.clip(((I - Bg) * D).sum(2) / np.maximum((D * D).sum(2), 200.0), 0, 1)
    miolo = cv2.erode(marca, np.ones((3, 3), np.uint8)) > 0
    faixa = (cv2.dilate(marca, _ker(FB_CONF["banda"])) > 0) & ~miolo & (d2 > 0.05)
    a = np.where(miolo, s0, 0.0).astype(np.float32)
    a = np.where(faixa, np.minimum(a_pix, s0), a)
    a[(marca > 0) & ~miolo & ~faixa] = s0
    r = int(np.clip(round(_traco(marca > 0) * 1.3 + 2), 3, 14))
    return dict(T=a.astype(np.float32), r=r, clara=bool(clara), s=s0, W_cor=W_cor, nb=int(bom.sum()))


# ------------------------------------------------------------------ fluxo completo
def _carimbo_borda(img, pincel):
    """(Opus 24/11) Carimbo de UMA cópia pela forma da borda (forma_borda), recortado na caixa da marca."""
    try:
        fb = forma_borda(img, pincel)
        if CONF.get("fb_duas"):
            # (Opus 30/11) marca com contorno/sombra: o lado (clara/escura) pelo chapéu às vezes erra; a borda decide
            # entre as duas: fica o lado com bem mais pares de borda que fecham a conta
            cl = _clara(img, (pincel > 0).astype(np.uint8))
            fb2 = forma_borda(img, pincel, clara=not cl)
            if fb2 is not None and (fb is None or fb2["nb"] > CONF.get("fb_duas_vence", 1.5) * max(1, fb["nb"])):
                fb = fb2
    except Exception as ex:
        print("carimbo: forma pela borda falhou:", ex)
        return None
    if fb is None:
        return None
    ys, xs = np.nonzero(fb["T"] > 0)
    if len(ys) < 10:
        return None
    H, W = img.shape[:2]
    m = 3
    y0, y1, x0, x1 = max(0, ys.min() - m), min(H, ys.max() + 1 + m), max(0, xs.min() - m), min(W, xs.max() + 1 + m)
    return dict(T=fb["T"][y0:y1, x0:x1].copy(), ach=[dict(x=int(x0), y=int(y0), nota=1.0, prova=1.0, visivel=1.0)],
                r=fb["r"], clara=fb["clara"], W_cor=fb.get("W_cor"), mediana_de=1, forma="borda")


def _cobre_pincel(T, ach, pincel):
    """Fração do pincel coberta pelas cópias achadas (carimbo nas posições das cópias)."""
    H, W = pincel.shape[:2]
    p = pincel > 0
    if not p.any():
        return 1.0
    U = _mascara_total(T, ach, H, W) > 0
    return float(U[p].mean())


def _trocar_por_borda(img, pincel, ac):
    """(Opus 30/11, rodada 7) Se as cópias de um carimbo de várias cópias cobrem menos de cobre_min do pincel, troca
    pelo carimbo de uma cópia pela borda (None = fica como está)."""
    lim = CONF.get("cobre_min", 0.0)
    if not lim or len(ac["ach"]) <= 1:
        return None
    if _cobre_pincel(ac["T"], ac["ach"], pincel) >= lim:
        return None
    return _carimbo_borda(img, pincel)


def achar(img, pincel):
    """Passos 0 a 3: esboço da cena, mapa de marca, carimbo das pinceladas e todas as cópias. Não muda a foto.
    Devolve dict (ou dict com 'erro')."""
    t = time.time()
    H, W = img.shape[:2]
    if not (pincel > 0).any():
        return dict(erro="nada pincelado")
    # 0. esboço da cena primeiro: as direções das linhas compridas (degraus) entram no mapa de marca como "cena"
    peds = _pedacos(pincel)
    alt = float(np.median([min(c[2], c[3]) for _, c in peds])) if peds else 0.05 * min(H, W)
    esb = CE.esboco(img, alt_marca=alt)
    direcoes = [(f["angulo"], max(2.5 * alt, 0.12 * max(H, W))) for f in esb["familias"][:2] if f["linhas"] >= 2]
    if CONF.get("grade9"):
        # (Opus 01/12, rodada 9) uma cópia pincelada de uma marca em MOSAICO: todas as cópias pela grade
        ac_g = _achar_grade9(img, pincel, esb, t)
        if ac_g is not None:
            return ac_g
    # clara ou escura: monta o carimbo dos dois jeitos e fica com o que mais se destaca da textura da foto
    melhor = None
    for clara_ in (True, False):
        r_ = 6
        for _ in range(2):
            A0 = mapa(img, r_, clara_, direcoes)
            v = A0[pincel > 0]
            m = (A0 > _limiar(v)) & (pincel > 0)
            r_ = int(np.clip(round(_traco(m) * 1.3 + 2), 3, 14))
        A_ = mapa(img, r_, clara_, direcoes)
        mont_ = montar_carimbo(A_, pincel, r_)
        if mont_ is None:
            continue
        # nota: quanto o desenho do carimbo se destaca da textura geral da foto (marca de verdade: muito; textura de
        # madeira que "parece" repetir: pouco) x quantas cópias com prova da camada
        Tq, fq = mont_[0], mont_[1] > 0
        # textura geral = o mapa FORA das cópias achadas (marca em mosaico cobre boa parte da foto e não conta)
        fora = cv2.dilate(_mascara_total(Tq * fq, mont_[2], H, W), _ker(r_)) == 0
        base = float(np.percentile(A_[fora], 90)) if fora.sum() > 100 else float(np.percentile(A_, 90))
        snr = float(Tq[fq].mean()) / (base + 1e-3) if fq.any() else 0.0
        nota = snr * (1.0 + 0.25 * np.log1p(sum(q["prova"] * min(1.0, q["visivel"]) for q in mont_[2])))
        if melhor is None or nota > melhor[0]:
            melhor = (nota, clara_, r_, A_, mont_)
    if melhor is None:
        return dict(erro="não achei marca dentro das pinceladas", esboco=esb)
    _, clara, r, A, mont = melhor
    T, forma, ach, origens, n_med = mont
    if CONF.get("forma_borda") and n_med <= 1:
        # (Opus 24/11) marca de uma cópia só: o carimbo da pincelada carrega a foto junto; a forma vem da borda da camada
        ac_b = _carimbo_borda(img, pincel)
        if ac_b is not None:
            return dict(ac_b, esboco=esb, pinceladas=origens, segundos=round(time.time() - t, 2), pincel=(pincel > 0).astype(np.uint8))
    ach = [_alinhar_fino(A, T, a) for a in ach]
    # forma final do carimbo: o que é marca de verdade (fora disso o carimbo é zero: nada fora da logo muda)
    lim = _limiar(T)
    Tf = np.where(T > 0.45 * lim, T, 0).astype(np.float32)
    Tf = cv2.GaussianBlur(Tf, (0, 0), 0.5)
    Tf[cv2.dilate((T > lim).astype(np.uint8), _ker(1)) == 0] = 0
    # cor da marca (opcional, ainda erra muito nos testes): I - B = a·W - a·B no miolo de todas as cópias
    if CONF.get("cobre_min") and n_med > 1:
        # (Opus 30/11, rodada 7) as cópias achadas têm de cobrir onde a pessoa pincelou; se quase não cobrem, o carimbo
        # das pinceladas pegou outra coisa (logo cheia, colorida: o chapéu só vê traço fino) e a marca é UMA cópia
        ac_b = _trocar_por_borda(img, pincel, dict(T=Tf, ach=ach))
        if ac_b is not None:
            return dict(ac_b, esboco=esb, pinceladas=origens, segundos=round(time.time() - t, 2), pincel=(pincel > 0).astype(np.uint8))
    W_cor = tuple(CONF["cor"]) if CONF.get("cor") else (estimar_cor(img, ach, Tf, r) if ach and CONF["estimar_cor"] else None)
    return dict(T=Tf, ach=ach, r=int(r), clara=bool(clara), W_cor=W_cor, esboco=esb, pinceladas=origens,
                mediana_de=int(n_med), segundos=round(time.time() - t, 2), pincel=(pincel > 0).astype(np.uint8))


def _achar_grade9(img, pincel, esb, t0):
    """(Opus 01/12, rodada 9) Mosaico pela grade (marca_grade.py). None = não é mosaico (segue o caminho de sempre)."""
    try:
        import marca_grade as MG
        g, _motivo = MG.achar(img, pincel, _carimbo_borda)
        if g is None:
            return None
        quadro = (g["x0"], g["y0"], g["hh"], g["ww"])
        T, clara = MG.molde_figura(img, g["pos"], quadro, pincel)
    except Exception as ex:
        print("carimbo: mosaico pela grade falhou:", ex)
        return None
    H, W = img.shape[:2]
    hh, ww = g["hh"], g["ww"]
    ach = []
    for (x, y), v in zip(g["pos"], g["notas"]):
        vis = (min(W, x + ww) - max(0.0, x)) * (min(H, y + hh) - max(0.0, y)) / float(hh * ww)
        ach.append(dict(x=int(round(x)), y=int(round(y)), nota=round(float(v), 3), prova=1.0, visivel=round(float(vis), 2), fx=float(x), fy=float(y)))
    return dict(T=T, ach=ach, r=6, clara=bool(clara), W_cor=None, esboco=esb, pinceladas=[], mediana_de=len(ach),
                segundos=round(time.time() - t0, 2), pincel=(pincel > 0).astype(np.uint8), forma="grade",
                grade=dict(x0=int(g["x0"]), y0=int(g["y0"]), hh=int(hh), ww=int(ww), pos=[(float(x), float(y)) for x, y in g["pos"]],
                           molde=g["molde"], conf=round(float(g["conf"]), 3)))


def _tirar_grade9(img, ac, proteger, t0):
    """(Opus 01/12, rodada 9) Tira o mosaico: alfa conjunto de TODAS as cópias da grade; a conta é feita nas cópias de
    ac['ach'] (a tela pode isolar só algumas). None = não deu (segue o caminho de sempre)."""
    ach = ac["ach"]
    H, W = img.shape[:2]
    gr = ac["grade"]
    base = dict(restauracao=None, carimbo=figura_carimbo(ac["T"]), logo_tam=[int(gr["ww"]), int(gr["hh"])], raio=int(ac["r"]),
                pinceladas=ac.get("pinceladas", []), mediana_de=ac.get("mediana_de", 0), esboco=ac.get("esboco"), metodo="grade9", camada_cor=None)
    if any(q.get("de_novo") for q in ach):          # 2ª volta da rede_copias: a grade já tirou todas as cópias
        return img.copy(), dict(base, cor_marca=None, copias=[], clara=bool(ac["clara"]), opacos=0, mascara=np.zeros((H, W), np.uint8), segundos=0.0)
    import marca_grade as MG
    pos = [tuple(p) for p in gr["pos"]]
    so = []
    for q in ach:
        fx, fy = q.get("fx", q["x"]), q.get("fy", q["y"])
        d = [abs(px - fx) + abs(py - fy) for px, py in pos]
        if d and min(d) < 1.5:
            so.append(int(np.argmin(d)))
    if not so:
        return None
    so = sorted(set(so))
    r = MG.tirar(img, pos, (gr["x0"], gr["y0"], gr["hh"], gr["ww"]), ac["pincel"], so=None if len(so) == len(pos) else so)
    if r is None:
        return None
    out, A, inf = r
    if proteger is not None:
        out = np.where((proteger > 0)[..., None], img, out)
    out = _preencher_perdido(out, A > CONF["opaco"], None)
    hh, ww = int(gr["hh"]), int(gr["ww"])
    feitos = [dict(caixa=[int(max(0, q["x"])), int(max(0, q["y"])), ww, hh], pct=100, prova=1.0, parcial=q.get("visivel", 1.0) < 0.95,
                   forca=inf["s"], sobra=0.0) for q in ach]
    return out, dict(base, cor_marca=None if inf["clara"] else tuple(inf["W"]), copias=feitos, clara=bool(inf["clara"]),
                     opacos=int((A > CONF["opaco"]).sum()), mascara=(A > 0.01).astype(np.uint8) * 255, segundos=round(time.time() - t0, 2),
                     grade=dict(residuo=inf["residuo"], forca=inf["s"], cor=inf["W"], copias=inf["copias"]))


def guardar(ac, arq):
    """Guarda o que foi achado (para o Remover não precisar achar de novo). (Opus 01/12) também a forma ('borda'/'grade')
    e, no mosaico, a grade em meio pixel."""
    extra = {}
    if ac.get("forma"):
        extra["forma"] = np.array(str(ac["forma"]))
    if ac.get("grade") is not None:
        gr = ac["grade"]
        extra["grade_pos"] = np.array(gr["pos"], np.float64).reshape(-1, 2)
        extra["grade_quadro"] = np.array([gr["x0"], gr["y0"], gr["hh"], gr["ww"]], np.int32)
        extra["ach_f"] = np.array([[a.get("fx", a["x"]), a.get("fy", a["y"])] for a in ac["ach"]], np.float64).reshape(-1, 2)
    np.savez_compressed(arq, T=ac["T"], ach=np.array([[a["x"], a["y"], a["nota"], a["prova"], a["visivel"]] for a in ac["ach"]], np.float32).reshape(-1, 5),
                        r=ac["r"], clara=ac["clara"], W_cor=np.array(ac["W_cor"] or [], np.float32), mediana_de=ac["mediana_de"],
                        **({} if ac.get("pincel") is None else dict(pincel=np.packbits(ac["pincel"] > 0), pincel_hw=np.array(ac["pincel"].shape[:2]))),
                        **extra)


def carregar(arq):
    d = np.load(arq)
    ach = [dict(x=int(q[0]), y=int(q[1]), nota=float(q[2]), prova=float(q[3]), visivel=float(q[4])) for q in d["ach"]]
    W_cor = tuple(float(v) for v in d["W_cor"]) or None
    pin = None
    if "pincel" in d.files:
        h_, w_ = [int(v) for v in d["pincel_hw"]]
        pin = np.unpackbits(d["pincel"])[:h_ * w_].reshape(h_, w_).astype(np.uint8)
    ac = dict(T=d["T"].astype(np.float32), ach=ach, r=int(d["r"]), clara=bool(d["clara"]), W_cor=W_cor,
              mediana_de=int(d["mediana_de"]), pinceladas=[], esboco=None, pincel=pin)
    if "forma" in d.files and str(d["forma"]):
        ac["forma"] = str(d["forma"])
    if "grade_pos" in d.files:
        q = [int(v) for v in d["grade_quadro"]]
        ac["grade"] = dict(x0=q[0], y0=q[1], hh=q[2], ww=q[3], pos=[(float(x), float(y)) for x, y in d["grade_pos"]])
        if "ach_f" in d.files and len(d["ach_f"]) == len(ach):
            for a, (fx, fy) in zip(ach, d["ach_f"]):
                a["fx"], a["fy"] = float(fx), float(fy)
    return ac


def previa(img, ac):
    """Imagem para a tela: foto apagada + o carimbo pintado em vermelho EXATAMENTE onde vai sair (fino, só a logo)."""
    H, W = img.shape[:2]
    out = (img.astype(np.float32) * 0.55).astype(np.uint8)
    M = _mascara_total(ac["T"], ac["ach"], H, W) > 0
    out[M] = (0.45 * out[M] + 0.55 * np.array([60, 60, 255])).astype(np.uint8)
    th, tw = ac["T"].shape
    for a in ac["ach"]:
        cv2.rectangle(out, (a["x"], a["y"]), (a["x"] + tw, a["y"] + th), (90, 220, 120), 1)
    return out


def figura_carimbo(T, lado=360):
    """O carimbo (a logo achada) em branco sobre fundo escuro, para a 'área da logo' na tela."""
    v = (np.clip(T / max(float(T.max()), 1e-3), 0, 1) * 255).astype(np.uint8)
    f = min(4.0, lado / float(max(v.shape)))
    v = cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_LINEAR)
    return cv2.copyMakeBorder(v, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=24)


def _base_grade(ach, tol=10.0):
    """(Opus 24/11) Os dois passos da grade das cópias achadas (marca em mosaico): o deslocamento que mais se repete
    entre pares de cópias (a) e o segundo passo (b) que, com a, põe o maior número de cópias na grade (folga de
    'tol' px: a marca real tem emendas de alguns pixels). None se as cópias não formam grade."""
    P = np.array([[q["x"], q["y"]] for q in ach], np.float32)
    if len(P) < 4:
        return None
    D = (P[None] - P[:, None]).reshape(-1, 2)
    D = D[np.hypot(D[:, 0], D[:, 1]) > 6]
    D = D[(D[:, 1] > 0) | ((D[:, 1] == 0) & (D[:, 0] > 0))]
    if len(D) < 3:
        return None
    curtos = D[np.argsort(np.hypot(D[:, 0], D[:, 1]))][:60]
    vot = np.array([(np.hypot(*(curtos - v).T) < 4).sum() for v in curtos])
    k0 = min(range(len(curtos)), key=lambda k: (-min(vot[k], 4), np.hypot(*curtos[k])))
    if vot[k0] < 2:
        return None
    a = np.median(curtos[np.hypot(*(curtos - curtos[k0]).T) < 4], 0)
    rel = P - P[0]
    melhor = None
    for v in D:
        for n in (1, 2, 3):
            b = v / n
            b = b - round(float(np.dot(b, a) / np.dot(a, a))) * a
            nb = np.linalg.norm(b)
            if nb < 0.5 * np.linalg.norm(a) or abs(a[0] * b[1] - a[1] * b[0]) / (np.linalg.norm(a) * nb + 1e-9) < 0.3:
                continue
            M = np.array([a, b]).T
            c = rel @ np.linalg.inv(M).T
            fit = float((np.hypot(*(rel - np.rint(c) @ M.T).T) < tol).mean())
            area = abs(a[0] * b[1] - a[1] * b[0])
            chave = (round(fit, 2), -area)
            if melhor is None or chave > melhor[0]:
                melhor = (chave, b)
    if melhor is None or melhor[0][0] < 0.6:
        return None
    return a, melhor[1]


def _passos_vizinhos(ach, min_votos=2):
    """Deslocamentos curtos que se repetem entre cópias (os 'passos' da grade, com as emendas de cada parte da foto)."""
    P = np.array([[q["x"], q["y"]] for q in ach], np.float32)
    if len(P) < 3:
        return []
    D = (P[None] - P[:, None]).reshape(-1, 2)
    D = D[np.hypot(D[:, 0], D[:, 1]) > 6]
    D = D[(D[:, 1] > 0) | ((D[:, 1] == 0) & (D[:, 0] > 0))]
    D = D[np.argsort(np.hypot(D[:, 0], D[:, 1]))][:80]
    out = []
    usado = np.zeros(len(D), bool)
    for k in range(len(D)):
        if usado[k]:
            continue
        perto = np.hypot(*(D - D[k]).T) < 4
        usado |= perto
        if perto.sum() >= min_votos:
            out.append(np.median(D[perto], 0))
    return out[:8]


def completar_vizinhos(img, ac, A=None, raio=10, max_novas=300, passos_extra=()):
    """(Opus 24/11) Completa as cópias pela VIZINHANÇA: de cada cópia achada, os passos que se repetem na grade dizem
    onde deve estar a vizinha; o carimbo é procurado só ali (raio pequeno) e conferido pela prova da camada. Cópia
    nova também procura as vizinhas dela. Pega as cópias fracas, as cortadas na borda e as de partes da foto onde a
    grade da marca tem emenda (encaixe alguns pixels diferente)."""
    ach = list(ac["ach"])
    passos = _passos_vizinhos(ach) + [np.asarray(v, np.float32) for v in passos_extra]
    if not passos:
        return ach
    passos = passos + [-v for v in passos]
    T, r, clara = ac["T"], ac["r"], ac["clara"]
    th, tw = T.shape
    H, W = img.shape[:2]
    if A is None:
        A = mapa(img, r, clara)
    forma = (T > _limiar(T)).astype(np.uint8)
    Pad = cv2.copyMakeBorder(A, th + raio, th + raio, tw + raio, tw + raio, cv2.BORDER_CONSTANT, value=0)
    Ts = cv2.GaussianBlur(T, (0, 0), 0.8)
    # onde a grade MANDA ter cópia, a parecença pode ser menor (logo sobre degrau branco, textura forte), mas a
    # prova da camada tem de ser mais firme
    nota_min = CONF["viz_nota"] * float(np.median([q["nota"] for q in ach]))
    prova_min = max(CONF["prova"], CONF["viz_prova"])
    lado = 0.5 * min(th, tw)
    fila = list(range(len(ach)))
    novas = 0
    while fila and novas < max_novas:
        q = ach[fila.pop(0)]
        for v in passos:
            px, py = int(round(q["x"] + v[0])), int(round(q["y"] + v[1]))
            if px + tw <= 0 or py + th <= 0 or px >= W or py >= H:
                continue
            P = np.array([[c["x"], c["y"]] for c in ach], np.float32)
            if np.hypot(P[:, 0] - px, P[:, 1] - py).min() < lado:
                continue
            X0, Y0 = px + tw, py + th
            jan = Pad[Y0:Y0 + th + 2 * raio, X0:X0 + tw + 2 * raio]
            if jan.shape[0] < th or jan.shape[1] < tw or jan.std() < 1e-4:
                continue
            R = np.nan_to_num(cv2.matchTemplate(jan, Ts, cv2.TM_CCOEFF_NORMED))
            _, val, _, pk = cv2.minMaxLoc(R)
            qx, qy = px - raio + pk[0], py - raio + pk[1]
            if np.hypot(P[:, 0] - qx, P[:, 1] - qy).min() < lado:
                continue
            pr, vis = _prova(A, forma, qx, qy)
            if vis < 0.15 or pr < prova_min or val < nota_min * (0.55 + 0.45 * min(1.0, vis)):
                continue
            ach.append(dict(x=int(qx), y=int(qy), nota=round(float(val), 3), prova=round(pr, 3), visivel=round(vis, 2), grade=True))
            fila.append(len(ach) - 1)
            novas += 1
    return ach


def carimbo_unidade(img, ac, A=None):
    """(Opus 24/11) CARIMBO LIMPO SEM OS VIZINHOS DA GRADE. Em marca em mosaico o carimbo montado costuma ser um
    pedaço da grade: uma logo inteira + pedaços das vizinhas (na escadaria: a logo de baixo inteira, a do meio sem o
    ícone, restos do ícone em cima). Cada pedaço cortado deixa a parte que falta SEM tirar na foto (os ícones que
    sobravam). Aqui o carimbo vira UMA logo (o grupo de traços com mais marca que não encosta na borda do carimbo),
    procurada de novo na foto toda e completada pela grade. Só quando as cópias formam grade. Devolve ac novo ou None."""
    T, r, clara = ac["T"], ac["r"], ac["clara"]
    th, tw = T.shape
    if _base_grade(ac["ach"]) is None:
        return None
    lim = _limiar(T)
    forma = (T > lim).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(forma, _ker(max(3, int(r)))), 8)
    if n <= 2:
        return None
    massa = np.array([float(T[(lab == k) & (forma > 0)].sum()) for k in range(n)])
    massa[0] = 0
    borda = np.array([st[k, 0] <= 1 or st[k, 1] <= 1 or st[k, 0] + st[k, 2] >= tw - 1 or st[k, 1] + st[k, 3] >= th - 1 for k in range(n)])
    cand = [k for k in range(1, n) if not borda[k]] or list(range(1, n))
    k = max(cand, key=lambda q: massa[q])
    if massa[k] > 0.85 * massa.sum() or massa[k] < 0.2 * massa.sum():
        return None
    x, y, w, h = st[k, :4]
    m = 3
    x0, y0, x1, y1 = max(0, x - m), max(0, y - m), min(tw, x + w + m), min(th, y + h + m)
    Tu = (T * (cv2.dilate((lab == k).astype(np.uint8), _ker(2)) > 0))[y0:y1, x0:x1].astype(np.float32)
    if A is None:
        A = mapa(img, r, clara)
    fu = (Tu > _limiar(Tu)).astype(np.uint8)
    velhas = [dict(q, x=q["x"] + x0, y=q["y"] + y0) for q in ac["ach"]]
    velhas = [_alinhar_fino(A, Tu, q) for q in velhas]
    novas = procurar(A, Tu, fu)
    lado = 0.5 * min(Tu.shape)
    for q in novas:
        if all(np.hypot(q["x"] - v["x"], q["y"] - v["y"]) > lado for v in velhas):
            velhas.append(q)
    # o carimbo antigo (pedaço da grade) já diz onde ficam as logos vizinhas: cada outro grupo encaixado na logo única
    extra = []
    for q in range(1, n):
        if q == k or massa[q] < 0.1 * massa[k]:
            continue
        qx, qy, qw, qh = st[q, :4]
        P = (T * (lab == q))[qy:qy + qh, qx:qx + qw].astype(np.float32)
        if P.shape[0] > Tu.shape[0] or P.shape[1] > Tu.shape[1] or P.std() < 1e-4:
            continue
        R = np.nan_to_num(cv2.matchTemplate(Tu, P, cv2.TM_CCOEFF_NORMED))
        _, v, _, pk = cv2.minMaxLoc(R)
        if v > 0.5:              # o grupo q é a parte (pk) de uma logo: a logo dele começa em (qx - pk, qy - pk)
            extra.append(((qx - pk[0]) - (x0), (qy - pk[1]) - (y0)))
    ac2 = dict(ac, T=Tu, ach=velhas)
    ac2["ach"] = completar_vizinhos(img, ac2, A=A, passos_extra=extra)
    return ac2


# ------------------------------------------------------------------ 4e. ALFA MEDIDO PELAS CÓPIAS (Opus 24/11, fantasma)
# Marca repetida muitas vezes (mosaico, foto real da escadaria): em vez de um carimbo médio com força por cópia, o
# ALFA de cada pixel da logo é medido pelas N cópias alinhadas. Em cada cópia, a evidência de marca de um pixel é
#   e = ((I - B)·(W - B)) / |W - B|²   (B = fundo pelos vizinhos de FORA de todas as logos)
# e o alfa da logo = mediana ponderada das evidências das N cópias no mesmo ponto da logo (a foto de baixo muda de
# cópia para cópia e sai; a logo se repete e fica). Depois:
#   - cada cópia tem encaixe inteiro (emendas da grade) e sub-pixel (mínimos quadrados robustos), força presa perto
#     de 1 (na escadaria a força medida é a mesma em todas as cópias, ±3%);
#   - a camada da marca pode cobrir só um RETÂNGULO da foto (escadaria: x 135..944): as logos da beira são cortadas
#     por ele. Achado pelo perfil evidência/modelo por coluna e por linha (só aceita queda nítida);
#   - cópias que faltam (cortadas na beira, fracas) são procuradas pelos passos da grade;
#   - o alfa é refinado numa grade de meio pixel (retroprojeção robusta): levado a cada cópia (desloca + média 2x2)
#     ele tem de casar com a evidência dela. Isso tira o contorno claro/escuro que a mediana borrada deixava.
#   - a conta final é uma só para a foto toda: J = (I - A·W) / (1 - A), A = máximo dos alfas das cópias.
# Liga com CONF["alfa_copias"]; só entra com >= CONF["ac_min"] cópias boas; senão fica o caminho de antes.
def _ac_desloca(A, dx, dy, interp=cv2.INTER_CUBIC):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(A, M, (A.shape[1], A.shape[0]), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def _ac_wmediana(X, Wt):
    Wt = np.where(np.isfinite(X), Wt, 0)
    X = np.where(np.isfinite(X), X, 0)
    o = np.argsort(X, 0)
    Xs, Ws = np.take_along_axis(X, o, 0), np.take_along_axis(Wt, o, 0)
    c = np.cumsum(Ws, 0)
    tot = c[-1]
    k = np.minimum((c < 0.5 * tot[None]).sum(0), X.shape[0] - 1)
    return np.where(tot > 0, np.take_along_axis(Xs, k[None], 0)[0], 0)


def _ac_recorte(A, x0, y0, hh, ww):
    H, W = A.shape[:2]
    out = np.full((hh, ww) + A.shape[2:], np.nan, np.float32)
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + ww), min(H, y0 + hh)
    if X1 > X0 and Y1 > Y0:
        out[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] = A[Y0:Y1, X0:X1]
    return out


def _ac_kadane(g):
    best, a_b, b_b, cur, a0 = 0.0, 0, -1, 0.0, 0
    for k, v in enumerate(g):
        if cur <= 0:
            cur, a0 = v, k
        else:
            cur += v
        if cur > best:
            best, a_b, b_b = cur, a0, k
    return best, a_b, b_b


def _ac_caixa(c, ix, iy, hh, ww):
    xs, ys = ix + np.arange(ww), iy + np.arange(hh)
    return (((ys >= c["r0"]) & (ys < c["r1"]))[:, None] & ((xs >= c["c0"]) & (xs < c["c1"]))[None]).astype(np.float32)


def _ac_mapa(H, W, alfa, copias, valor=True, dil=0, cortar=True, u=1):
    """Alfa de todas as cópias na foto (máximo). u=2: alfa na grade de meio pixel (cada pixel = média 2x2)."""
    hh, ww = alfa.shape[0] // u, alfa.shape[1] // u
    A = np.zeros((H + 2 * hh, W + 2 * ww), np.float32)
    for c in copias:
        ix, iy = int(np.floor(c["P"][0])), int(np.floor(c["P"][1]))
        if ix <= -ww or iy <= -hh or ix >= W or iy >= H:
            continue
        a = _ac_desloca(alfa, (c["P"][0] - ix) * u, (c["P"][1] - iy) * u)
        if u > 1:
            a = cv2.resize(a, (ww, hh), interpolation=cv2.INTER_AREA)
        a = a * (c["s"] if valor else 1.0)
        if cortar:
            a = a * _ac_caixa(c, ix, iy, hh, ww)
        if dil:
            a = cv2.dilate((a > 0.02).astype(np.uint8), _ker(dil)).astype(np.float32)
        A[iy + hh:iy + 2 * hh, ix + ww:ix + 2 * ww] = np.maximum(A[iy + hh:iy + 2 * hh, ix + ww:ix + 2 * ww], a)
    return A[hh:hh + H, ww:ww + W]


def _ac_evidencia(img, M_logo, Wc):
    B, V = _fundo_fora(img, M_logo == 0)
    D = Wc[None, None] - B
    den = np.maximum((D * D).sum(2), 300.0)
    e = ((img - B) * D).sum(2) / den
    res = np.abs(img - B - e[..., None] * D).max(2)
    w = den / 1e4 * (res < 20 + 0.5 * V) * (V < 15)
    return e, w


def _ac_evidencia_dir(img, M_logo, Wc, larg=41):
    """(Opus 30/11) Igual a _ac_evidencia, mas o fundo de cada pixel é o melhor entre: vizinhos em volta, só na mesma
    linha ou só na mesma coluna (o que varia menos). Em faixa fina (degrau, corrimão) o fundo em volta mistura a faixa
    de cima e a de baixo e a evidência some; pela linha ela aparece."""
    fora = (M_logo == 0).astype(np.float32)
    B, V = _fundo_fora(img, M_logo == 0)
    L = img.mean(2)
    for k in (np.ones((1, larg), np.float32), np.ones((larg, 1), np.float32)):
        den = cv2.filter2D(fora, -1, k, borderType=cv2.BORDER_CONSTANT)
        Bd = np.stack([cv2.filter2D(img[..., c] * fora, -1, k, borderType=cv2.BORDER_CONSTANT) for c in range(3)], 2) / np.maximum(den, 1e-3)[..., None]
        Ld = Bd.mean(2)
        Vd = np.sqrt(np.maximum(cv2.filter2D(L * L * fora, -1, k, borderType=cv2.BORDER_CONSTANT) / np.maximum(den, 1e-3) - Ld ** 2, 0))
        Vd = np.where(den > 6, Vd, 1e9)
        melhor = Vd < V
        B = np.where(melhor[..., None], Bd, B)
        V = np.where(melhor, Vd, V)
    D = Wc[None, None] - B
    den = np.maximum((D * D).sum(2), 300.0)
    e = ((img - B) * D).sum(2) / den
    res = np.abs(img - B - e[..., None] * D).max(2)
    w = den / 1e4 * (res < 20 + 0.5 * V) * (V < 15)
    return e, w


def _ac_fina(img, clara, r=4, lim=10.0):
    L = img.mean(2)
    th = (L - cv2.morphologyEx(L, cv2.MORPH_OPEN, _ker(r))) if clara else (cv2.morphologyEx(L, cv2.MORPH_CLOSE, _ker(r)) - L)
    return cv2.dilate((th > lim).astype(np.uint8), _ker(1)).astype(np.float32)


def _ac_encaixe(e, w, alfa, P, ret, busca=2, kad=False):
    """Encaixe de uma cópia; a camada só existe dentro de ret = (c0, c1, r0, r1). kad=True: escolhe também a faixa de
    colunas onde a logo aparece (só para achar o retângulo). Devolve dict(P, s, c0, c1, r0, r1, q, vis) ou None.
    q = (2·Σe·a - Σa²)/Σa²: 1 = a evidência casa com a logo; 0 ou menos = não tem logo ali."""
    hh, ww = alfa.shape
    c0, c1, r0, r1 = ret
    sup = alfa > 0.02
    den_tot = float((alfa ** 2).sum()) + 1e-6
    ix, iy = int(round(P[0])), int(round(P[1]))
    fx = fy = 0.0
    if busca > 0:
        eb = _ac_recorte(e, ix - busca, iy - busca, hh + 2 * busca, ww + 2 * busca)
        wb = _ac_recorte(w, ix - busca, iy - busca, hh + 2 * busca, ww + 2 * busca)
        wb = np.where(np.isfinite(eb) & np.isfinite(wb), wb, 0)
        eb = np.nan_to_num(eb)
        melhor = None
        for ky in range(-busca, busca + 1):
            for kx in range(-busca, busca + 1):
                cm = _ac_caixa(dict(c0=c0, c1=c1, r0=r0, r1=r1), ix + kx, iy + ky, hh, ww)
                ec = eb[busca + ky:busca + ky + hh, busca + kx:busca + kx + ww]
                wc = wb[busca + ky:busca + ky + hh, busca + kx:busca + kx + ww] * sup * cm
                ax_ = 1 if kad == "linhas" else 0
                num, den = (ec * alfa * wc).sum(ax_), (alfa * alfa * wc).sum(ax_)
                g = _ac_kadane(2 * num - den)[0] if kad else float((2 * num - den).sum())
                if melhor is None or g > melhor[0]:
                    melhor = (g, kx, ky)
        ix, iy = ix + melhor[1], iy + melhor[2]
    else:
        ix, iy = int(np.floor(P[0])), int(np.floor(P[1]))
        fx, fy = float(P[0] - ix), float(P[1] - iy)
    ec = _ac_recorte(e, ix, iy, hh, ww)
    wc = _ac_recorte(w, ix, iy, hh, ww)
    wc = np.where(np.isfinite(ec) & np.isfinite(wc), wc, 0)
    ec = np.nan_to_num(ec)
    if kad:
        Aq = _ac_desloca(alfa, fx, fy)
        ww_ = wc * (Aq > 0.02) * _ac_caixa(dict(c0=c0, c1=c1, r0=r0, r1=r1), ix, iy, hh, ww)
        ax_ = 1 if kad == "linhas" else 0
        g, a, b = _ac_kadane(2 * (ec * Aq * ww_).sum(ax_) - (Aq * Aq * ww_).sum(ax_))
        if b < a:
            return None
        if kad == "linhas":
            # logo cortada pela beira: a faixa visível tem de encostar numa ponta da logo (a outra ponta some na beira)
            lin = np.where((Aq > 0.05).any(1))[0]
            if len(lin) == 0 or not (a <= lin[0] + 2 or b >= lin[-1] - 2) or (a <= lin[0] + 2 and b >= lin[-1] - 2):
                return None
            r0, r1 = max(r0, iy + a), min(r1, iy + b + 1)
        else:
            c0, c1 = max(c0, ix + a), min(c1, ix + b + 1)
    cm = _ac_caixa(dict(c0=c0, c1=c1, r0=r0, r1=r1), ix, iy, hh, ww) > 0
    u0 = (cv2.dilate(sup.astype(np.uint8), _ker(2)) > 0) & (wc > 0) & cm
    if u0.sum() < 30:
        return None
    s = 1.0
    livre = CONF.get("ac_livre", 0.03)
    rob = np.ones(int(u0.sum()), np.float32)
    for _ in range(4):
        Aq = _ac_desloca(alfa, fx, fy)
        gx = cv2.Sobel(Aq, cv2.CV_32F, 1, 0, ksize=3) / 8
        gy = cv2.Sobel(Aq, cv2.CV_32F, 0, 1, ksize=3) / 8
        sw = np.sqrt(wc[u0] * rob)
        X = np.stack([Aq[u0], -gx[u0], -gy[u0]], 1)
        try:
            c = np.linalg.lstsq(X * sw[:, None], ec[u0] * sw, rcond=None)[0]
        except Exception:
            break
        if not (0.3 < c[0] < 2.5):
            break
        s = float(np.clip(c[0], 1 - livre, 1 + livre))
        fx = float(np.clip(fx + c[1] / c[0], -1.5, 1.5))
        fy = float(np.clip(fy + c[2] / c[0], -1.5, 1.5))
        r_ = ec[u0] - X @ c
        sc = 1.4826 * np.median(np.abs(r_)) + 1e-3
        rob = np.clip(1 - (r_ / (4.685 * sc)) ** 2, 0, 1) ** 2
    Aq = _ac_desloca(alfa, fx, fy)
    ww_ = wc * (Aq > 0.02) * cm
    num, den = float((ec * Aq * ww_).sum()), float((Aq * Aq * ww_).sum())
    q = (2 * num - s * den) / max(s * den, 1e-6)
    vis = float((Aq ** 2 * cm).sum()) / den_tot
    return dict(P=(ix + fx, iy + fy), s=s, c0=int(c0), c1=int(c1), r0=int(r0), r1=int(r1), q=q, vis=vis)


def _ac_estimar(e, w, copias, hh, ww, perto_T):
    E, Wt = [], []
    for c in copias:
        ix, iy = int(np.floor(c["P"][0])), int(np.floor(c["P"][1]))
        fx, fy = c["P"][0] - ix, c["P"][1] - iy
        ec, wc = _ac_recorte(e, ix, iy, hh, ww), _ac_recorte(w, ix, iy, hh, ww)
        wc = np.where(np.isfinite(ec) & np.isfinite(wc), wc, 0)
        ec = np.nan_to_num(ec)
        wc = wc * _ac_caixa(c, ix, iy, hh, ww)
        E.append(_ac_desloca(ec, -fx, -fy) / c["s"])
        Wt.append(_ac_desloca(wc, -fx, -fy, cv2.INTER_LINEAR) * c["s"] ** 2)
    if not E:
        return None
    a = np.clip(_ac_wmediana(np.array(E), np.array(Wt)), 0, 0.97)
    a[:2] = 0; a[-2:] = 0; a[:, :2] = 0; a[:, -2:] = 0
    fz = (a > 0.03).astype(np.uint8)
    nl, lab = cv2.connectedComponents(cv2.dilate(fz, _ker(1)), connectivity=8)
    bom = np.zeros(nl, bool)
    bom[np.unique(lab[perto_T & (fz > 0)])] = True
    bom[0] = False
    keep = cv2.dilate((bom[lab] & (fz > 0)).astype(np.uint8), _ker(1)) > 0
    return np.where(keep, a, 0).astype(np.float32)


def _ac_retangulo(e, w, alfa, copias, H, W):
    """A camada cobre só um retângulo? Razão evidência/modelo por coluna e por linha: ~1 dentro, ~0 fora."""
    A = _ac_mapa(H, W, alfa, copias, valor=False, cortar=False)
    wn = np.nan_to_num(w)
    num, den = np.nan_to_num(e) * A * wn, A * A * wn
    out = []
    for eixo, N in ((0, W), (1, H)):
        n_, d_ = num.sum(eixo), den.sum(eixo)
        k = np.ones(5, np.float32)
        n_, d_ = np.convolve(n_, k, "same"), np.convolve(d_, k, "same")
        rr = np.where(d_ > 0.02 * max(d_.max(), 1e-9), n_ / np.maximum(d_, 1e-9), np.nan)
        ok = np.isfinite(rr)
        lo, hi = 0, N
        if CONF.get("ac_ret_conf", True):
            # (Opus 30/11) linha/coluna com pouco peso (fundo incerto) não conta como "sem marca"
            dmed = float(np.median(d_[d_ > 0.02 * max(d_.max(), 1e-9)])) if (d_ > 0).any() else 0.0
            ok = ok & (d_ > CONF.get("ac_ret_peso", 0.25) * dmed)
            rr = np.where(ok, rr, np.nan)
        idx = np.where(ok & (rr > 0.6))[0]
        if len(idx):
            p0, p1 = int(idx[0]), int(idx[-1])
            antes = rr[max(0, p0 - 40):max(0, p0 - 3)]
            antes = antes[np.isfinite(antes)]
            if len(antes) >= 5 and np.median(antes) < 0.25:
                j = p0
                while j > 0 and ((CONF.get("ac_ret_conf", True) and not np.isfinite(rr[j - 1]) and j - 1 > p0 - 12) or (np.isfinite(rr[j - 1]) and rr[j - 1] > CONF.get("ac_ret_ande", 0.5))):
                    j -= 1
                lo = j
            depois = rr[min(N, p1 + 3):min(N, p1 + 40)]
            depois = depois[np.isfinite(depois)]
            if len(depois) >= 5 and np.median(depois) < 0.25:
                j = p1
                while j < N - 1 and ((CONF.get("ac_ret_conf", True) and not np.isfinite(rr[j + 1]) and j + 1 < p1 + 12) or (np.isfinite(rr[j + 1]) and rr[j + 1] > CONF.get("ac_ret_ande", 0.5))):
                    j += 1
                hi = j + 1
        out.append((lo, hi))
    return out[0][0], out[0][1], out[1][0], out[1][1]


def _ac_passos(P, min_votos=3):
    P = np.asarray(P, np.float64)
    if len(P) < 3:
        return []
    D = (P[None] - P[:, None]).reshape(-1, 2)
    D = D[np.hypot(D[:, 0], D[:, 1]) > 15]
    D = D[(D[:, 1] > 0) | ((D[:, 1] == 0) & (D[:, 0] > 0))]
    usado, out = np.zeros(len(D), bool), []
    for k in np.argsort(np.hypot(D[:, 0], D[:, 1])):
        if usado[k]:
            continue
        perto = np.hypot(*(D - D[k]).T) < 4
        usado |= perto
        if perto.sum() >= min_votos:
            out.append(np.median(D[perto], 0))
        if len(out) >= 6:
            break
    return out + [-v for v in out]


def _ac_ibp(e, w, alfa, copias, u=2, voltas=12, passo=1.0):
    """Retroprojeção robusta: alfa na grade fina que, levado a cada cópia, casa com a evidência dela."""
    hh, ww = alfa.shape
    regiao = cv2.dilate((alfa > 0.01).astype(np.uint8), _ker(3)) > 0
    au = cv2.resize(alfa, (ww * u, hh * u), interpolation=cv2.INTER_CUBIC) if u > 1 else alfa.copy()
    reg_u = cv2.resize(regiao.astype(np.uint8), (ww * u, hh * u), interpolation=cv2.INTER_NEAREST) > 0

    def frente(c, ix, iy):
        a = _ac_desloca(au, (c["P"][0] - ix) * u, (c["P"][1] - iy) * u)
        return cv2.resize(a, (ww, hh), interpolation=cv2.INTER_AREA) if u > 1 else a
    dados = []
    for c in copias:
        ix, iy = int(np.floor(c["P"][0])), int(np.floor(c["P"][1]))
        ec, wc = _ac_recorte(e, ix, iy, hh, ww), _ac_recorte(w, ix, iy, hh, ww)
        wc = np.where(np.isfinite(ec) & np.isfinite(wc), wc, 0)
        ec = np.nan_to_num(ec)
        wc = wc * _ac_caixa(c, ix, iy, hh, ww) * regiao
        if (wc > 0).sum() > 10:
            dados.append((c, ix, iy, ec, wc))
    if not dados:
        return au
    for it in range(voltas):
        res = [(ec - c["s"] * frente(c, ix, iy))[wc > 0] for c, ix, iy, ec, wc in dados]
        sc = 1.4826 * np.median(np.abs(np.concatenate(res))) + 1e-3
        num, den = np.zeros_like(au), np.zeros_like(au)
        for c, ix, iy, ec, wc in dados:
            rr = ec - c["s"] * frente(c, ix, iy)
            rob = np.clip(1 - (rr / (4.685 * sc)) ** 2, 0, 1) ** 2
            g, h = wc * rob * rr, wc * rob * c["s"] * c["s"]
            if u > 1:
                g = cv2.resize(g, (ww * u, hh * u), interpolation=cv2.INTER_NEAREST)
                h = cv2.resize(h, (ww * u, hh * u), interpolation=cv2.INTER_NEAREST)
            fx, fy = (c["P"][0] - ix) * u, (c["P"][1] - iy) * u
            num += _ac_desloca(g, -fx, -fy, cv2.INTER_LINEAR)
            den += _ac_desloca(h, -fx, -fy, cv2.INTER_LINEAR)
        au = np.clip(au + passo * num / np.maximum(den, 1e-3 * max(float(den.max()), 1e-9)), 0, 0.97) * reg_u
    return au


def alfa_copias(img, T, ach, clara, W_cor=None, m=8, dil=2):
    """(Opus 24/11) Alfa da logo medido pelas cópias. Devolve dict(A, copias, ret, Wc, alfa) ou None (não serve)."""
    img = img.astype(np.float32)
    H, W = img.shape[:2]
    Wc = np.asarray(W_cor, np.float32) if W_cor is not None else np.full(3, 255.0 if clara else 0.0, np.float32)
    if CONF.get("ac_W") is not None:
        Wc = np.asarray(CONF["ac_W"], np.float32) * np.ones(3, np.float32)
    if not (T > 0).any():
        return None
    Tn = np.clip(T / max(float(np.percentile(T[T > 0], 99)), 1e-3), 0, 1)
    Tp = np.pad(Tn, m).astype(np.float32)
    hh, ww = Tp.shape
    perto_T = cv2.dilate((Tp > 0.03).astype(np.uint8), _ker(8)) > 0
    G = 10 ** 6
    tudo = (-G, G, -G, G)
    copias = [dict(P=(float(a["x"] - m), float(a["y"] - m)), s=1.0, c0=-G, c1=G, r0=-G, r1=G, q=1.0, vis=1.0) for a in ach]
    alfa = (Tp > 0.03).astype(np.float32) * 0.5
    M = _ac_mapa(H, W, alfa, copias, valor=False, dil=dil)
    e, w = _ac_evidencia(img, M, Wc)
    alfa = _ac_estimar(e, w, copias, hh, ww, perto_T)
    if alfa is None or (alfa > 0.02).sum() < 20:
        return None
    for volta in range(2):
        nov = []
        for c in copias:
            r = _ac_encaixe(e, w, alfa, c["P"], tudo, busca=8 if volta == 0 else 1, kad=True)
            if r is not None and r["q"] > 0.3 and r["vis"] > 0.06:
                nov.append(r)
        if len(nov) < CONF.get("ac_min", 6):
            return None
        copias = nov
        M = _ac_mapa(H, W, alfa, copias, valor=False, dil=dil)
        e, w = _ac_evidencia(img, M, Wc)
        alfa = _ac_estimar(e, w, copias, hh, ww, perto_T)
        if alfa is None or (alfa > 0.02).sum() < 20:
            return None
    ret = _ac_retangulo(e, w, alfa, copias, H, W) if CONF.get("ac_retangulo", True) else (0, W, 0, H)
    nov = []
    for c in copias:
        r = _ac_encaixe(e, w, alfa, c["P"], ret, busca=1)
        if r is not None and r["q"] > 0.4:
            nov.append(r)
    copias = nov
    if CONF.get("ac_novas", True) and copias:
        M = _ac_mapa(H, W, alfa, copias, valor=False, dil=dil)
        e2, w2 = _ac_evidencia(img, np.maximum(M, _ac_fina(img, clara)), Wc)
        passos = _ac_passos([c["P"] for c in copias])

        def longe(P, lista, d=0.5 * min(hh, ww)):
            return all(np.hypot(P[0] - q["P"][0], P[1] - q["P"][1]) >= d for q in lista)
        fila = list(range(len(copias)))
        tentou = []
        y_min = min(c["P"][1] for c in copias)
        y_max = max(c["P"][1] for c in copias)
        while fila and len(copias) < CONF.get("max_copias", 400):
            c = copias[fila.pop(0)]
            for v in passos:
                Pn = (c["P"][0] + v[0], c["P"][1] + v[1])
                if Pn[0] + ww <= max(0, ret[0]) or Pn[1] + hh <= max(0, ret[2]) or Pn[0] >= min(W, ret[1]) or Pn[1] >= min(H, ret[3]):
                    continue
                if not longe(Pn, copias) or not longe(Pn, tentou, 3):
                    continue
                tentou.append(dict(P=Pn))
                r = _ac_encaixe(e2, w2, alfa, Pn, ret, busca=8)
                if (r is None or r["q"] < 0.5) and CONF.get("ac_corte_linhas") and (Pn[1] < y_min - CONF.get("ac_corte_margem", 0.05) * hh or Pn[1] > y_max + CONF.get("ac_corte_margem", 0.05) * hh):
                    # (Opus 30/11) logo cortada em cima/embaixo pela beira da camada: acha a faixa de linhas
                    r = _ac_encaixe(e2, w2, alfa, Pn, ret, busca=int(CONF.get("ac_corte_busca", 4)), kad="linhas")
                    if r is not None and (r["q"] < CONF.get("ac_corte_q", 0.6) or r["vis"] < CONF.get("ac_corte_vis", 0.08)):
                        r = None
                    if r is not None:
                        r["corte"] = True
                if r is None or r["q"] < 0.5 or r["vis"] < 0.04 or not longe(r["P"], copias):
                    continue
                copias.append(r)
                fila.append(len(copias) - 1)
        # (Opus 30/11) a beira de cima/baixo achada por uma logo cortada vale para a fileira toda: as outras logos da
        # mesma beira são encaixadas na posição da grade só nas linhas de dentro da camada
        cortes = [c for c in copias if c.get("corte")]
        if CONF.get("ac_corte_linhas") and cortes:
            ret_l = list(ret)
            topo = [c["r0"] for c in cortes if c["P"][1] < y_min and c["r0"] > c["P"][1] + 1]
            base = [c["r1"] for c in cortes if c["P"][1] > y_max and c["r1"] < c["P"][1] + hh - 1]
            if topo and ret[2] <= 0:
                ret_l[2] = int(np.median(topo))
            if base and ret[3] >= H:
                ret_l[3] = int(np.median(base))
            if tuple(ret_l) != tuple(ret):
                for c in list(copias):
                    for v in passos:
                        Pn = (c["P"][0] + v[0], c["P"][1] + v[1])
                        fora_l = (ret_l[2] != ret[2] and Pn[1] < y_min and Pn[1] + hh > ret_l[2] + 4) or                                  (ret_l[3] != ret[3] and Pn[1] > y_max and Pn[1] < ret_l[3] - 4)
                        if not fora_l or not longe(Pn, copias):
                            continue
                        if Pn[0] + ww <= max(0, ret[0]) or Pn[0] >= min(W, ret[1]):
                            continue
                        r = _ac_encaixe(e2, w2, alfa, Pn, tuple(ret_l), busca=1)
                        if r is None or r["q"] < 0.5 or r["vis"] < 0.03 or not longe(r["P"], copias):
                            continue
                        r["corte"] = True
                        copias.append(r)
    for volta in range(2):
        M = _ac_mapa(H, W, alfa, copias, valor=False, dil=dil)
        e, w = _ac_evidencia(img, M, Wc)
        a2 = _ac_estimar(e, w, copias, hh, ww, perto_T)
        if a2 is None:
            break
        alfa = a2
        nov = []
        for c in copias:
            rc = (max(ret[0], c["c0"]), min(ret[1], c["c1"]), max(ret[2], c["r0"]), min(ret[3], c["r1"])) if CONF.get("ac_corte_linhas") else ret
            r = _ac_encaixe(e, w, alfa, c["P"], rc, busca=0)
            if r is not None and r["q"] > 0.3 and r["q"] < CONF.get("ac_qmax", 99.0):
                nov.append(r)
        copias = nov
    if CONF.get("ac_ev_dir") and copias:
        # (Opus 30/11, rodada 6) RELEVO NOS DEGRAUS: o encaixe fino (meio pixel e força) de cada cópia, por último, com a
        # evidência de fundo pela linha/coluna. Em degrau/corrimão o fundo "em volta" mistura a faixa de cima e a de
        # baixo e puxa a logo 0,3-0,4 px para cima ou para baixo: sobra borda clara de um lado e escura do outro.
        # Quem fica e quem sai já foi decidido acima (a evidência pela linha aceitaria logo falsa em faixa branca).
        M = _ac_mapa(H, W, alfa, copias, valor=False, dil=dil)
        e_d, w_d = _ac_evidencia_dir(img, M, Wc)
        lim = CONF.get("ac_ev_dir_max", 0.6)
        for i, c in enumerate(copias):
            rc = (max(ret[0], c["c0"]), min(ret[1], c["c1"]), max(ret[2], c["r0"]), min(ret[3], c["r1"])) if CONF.get("ac_corte_linhas") else ret
            rd = _ac_encaixe(e_d, w_d, alfa, c["P"], rc, busca=0)
            if rd is not None and rd["q"] > 0.5 and abs(rd["P"][0] - c["P"][0]) < lim and abs(rd["P"][1] - c["P"][1]) < lim:
                c2 = dict(c)
                c2["P"], c2["s"] = rd["P"], rd["s"]
                copias[i] = c2
        if CONF.get("ac_ev_dir") >= 2:
            e, w = e_d, w_d
    bons = [c for c in copias if c["q"] > 0.5]
    if len(bons) < CONF.get("ac_min", 6) or np.median([c["q"] for c in copias]) < CONF.get("ac_q", 0.6):
        return None
    # alfa muito maior que o desenho do carimbo = juntou pedaços de logos vizinhas/foto: não serve
    if (alfa > 0.05).sum() > CONF.get("ac_sup_max", 3.0) * max(1, int((Tp > 0.05).sum())):
        return None
    # cópias cujas logos se sobrepõem = o alfa tem mais de uma logo (ou encaixe errado): não serve
    cont = np.zeros((H, W), np.float32)
    for c in copias:
        cont += (_ac_mapa(H, W, alfa, [c], valor=False) > 0.05)
    sobre = float((cont >= 2).sum()) / max(1.0, float((cont >= 1).sum()))
    if sobre > CONF.get("ac_sobre_max", 0.05):
        return None
    u = int(CONF.get("ac_u", 2))
    au = _ac_ibp(e, w, alfa, copias, u=u, voltas=int(CONF.get("ac_ibp", 12))) if CONF.get("ac_ibp", 12) else alfa
    if not CONF.get("ac_ibp", 12):
        u = 1
    A = np.clip(_ac_mapa(H, W, au, copias, u=u), 0, 0.97)
    return dict(A=A, copias=copias, ret=ret, Wc=Wc, alfa=alfa, alfa_u=au, u=u, m=m)


# ---------------------------------------------------------------------------------------------------------------------
# (Opus 30/11, rodada 5) SOMBRA / CONTORNO ESCURO de uma marca clara (ou brilho claro de uma marca escura).
# Depois de tirar o recheio, o que sobra em volta da letra é uma segunda camada de cor oposta (sombra deslocada ou
# contorno borrado). Forma prevista pela própria letra tirada: anel borrado (dilata + borra − letra) ou cópia
# deslocada (letra deslocada − letra). A força vem da evidência no anel: escuro = 1 − J/B (B = fundo de fora).
# Só fica se a forma explicar boa parte do escurecimento do anel (CONF sombra_min) e a força for de verdade.
def _sombra(img, J, clara):
    I = img.astype(np.float32)
    Jf = J.astype(np.float32)
    LI, LJ = I.mean(2), Jf.mean(2)
    D = (LI - LJ) if clara else (LJ - LI)
    S = D > CONF.get("sombra_d", 4.0)
    S = cv2.morphologyEx(S.astype(np.uint8), cv2.MORPH_OPEN, _ker(1)) > 0
    if S.sum() < 40:
        return J, None
    Wl = 255.0 if clara else 0.0
    af = np.clip(D / np.maximum(np.abs(Wl - LJ), 1.0), 0, 1) * S
    p = float(np.percentile(af[S], 90))
    if p < 0.05:
        return J, None
    Tn = np.clip(af / p, 0, 1).astype(np.float32)
    perto = cv2.dilate(S.astype(np.uint8), _ker(5)) > 0
    B, V = _fundo_fora(Jf, ~perto)
    # evidência da camada oposta (marca clara → sombra preta: J = (1−s)·B; marca escura → brilho branco)
    if clara:
        num = (B * (B - Jf)).sum(2); den = (B * B).sum(2)
    else:
        Bw = 255.0 - B; Jw = 255.0 - Jf
        num = (Bw * (Bw - Jw)).sum(2); den = (Bw * Bw).sum(2)
    sev = num / np.maximum(den, 300.0)
    w = den / 1e4 * (V < CONF.get("sombra_v", 12.0))
    zona = perto & (Tn < 0.5)
    if (zona & (w > 0)).sum() < 30:
        return J, None
    cands = []
    for bn, Tx in (("", Tn), ("b", np.clip(Tn / 0.5, 0, 1).astype(np.float32))):
        for rr in (1, 2):
            for sg in (0.7, 1.0, 1.5):
                G = np.clip(cv2.GaussianBlur(cv2.dilate(Tx, _ker(rr)), (0, 0), sg) - Tx, 0, 1)
                cands.append(("anel%s%d_%.1f" % (bn, rr, sg), G))
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if dx == 0 and dy == 0:
                    continue
                G = np.clip(np.roll(np.roll(Tx, dy, 0), dx, 1) - Tx, 0, 1)
                cands.append(("desl%s%+d%+d" % (bn, dx, dy), G))
    ez = sev[zona]; wz = w[zona]
    tot = float((wz * ez * ez).sum()) + 1e-6
    melhor = None
    for nome, G in cands:
        g = G[zona]
        a_ = float((wz * ez * g).sum()); b_ = float((wz * g * g).sum())
        if b_ <= 1e-6:
            continue
        k = a_ / b_
        if k <= 0:
            continue
        frac = a_ * a_ / b_ / tot
        if melhor is None or frac > melhor[0]:
            melhor = (frac, k, nome, G)
    if melhor is None:
        return J, None
    frac, k, nome, G = melhor
    inf = dict(frac=round(frac, 3), k=round(k, 3), forma=nome)
    if frac < CONF.get("sombra_min", 0.45) or not (CONF.get("sombra_kmin", 0.08) < k < 1.2):
        return J, inf
    s = np.clip(k * G, 0, CONF.get("sombra_smax", 0.7))
    s = np.where(perto, s, 0)
    # guarda: nunca passar do fundo em volta (marca clara: sombra tirada não pode ficar mais clara que o fundo)
    LB = B.mean(2)
    tol = CONF.get("sombra_tol", 6.0) + 1.0 * V
    if clara:
        alvo = LB + tol
        s_lim = np.clip(1 - LJ / np.maximum(alvo, 1.0), 0, 1)
    else:
        alvo = LB - tol
        s_lim = np.clip(1 - (255.0 - LJ) / np.maximum(255.0 - alvo, 1.0), 0, 1)
    s = np.minimum(s, np.maximum(s_lim, 0))[..., None]
    if clara:
        Jn = Jf / (1 - s)
    else:
        Jn = 255.0 - (255.0 - Jf) / (1 - s)
    inf["aplicou"] = True
    return np.clip(Jn, 0, 255).astype(J.dtype), inf


# ---------------------------------------------------------------------------------------------------------------------
# (Opus 30/11, rodada 6) RECHEIO E CONTORNO JUNTOS (marca de UMA cópia com contorno escuro ou sombra deslocada).
# Antes o recheio era medido primeiro (com o contorno escuro entrando como "fundo" e inflando a força: letra escura no
# lugar da marca) e a sombra depois. Agora as duas camadas saem de UMA conta de mínimos quadrados robusta:
#     I - B = af·F·(W - B) - k·G·B
# F = forma do recheio (forma pela borda), G = forma da sombra prevista pelo próprio recheio (anel borrado ou recheio
# deslocado até 3 px), B = fundo só pelos pixels de fora. Só entra se o anel da sombra está escuro DE VERDADE na foto
# (cont_esc), a sombra é forte (cont_kmin) e a conta com sombra explica bem mais que sem (cont_ganho). Marca escura
# com brilho claro em volta: mesma conta com a foto invertida.
def _cont_formas(F):
    out = []
    for rr in (1, 2):
        for sg in (0.7, 1.0, 1.5):
            out.append(("anel%d_%.1f" % (rr, sg), np.clip(cv2.GaussianBlur(cv2.dilate(F, _ker(rr)), (0, 0), sg) - F, 0, 1)))
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            if dx or dy:
                out.append(("desl%+d%+d" % (dx, dy), np.clip(np.roll(np.roll(F, dy, 0), dx, 1) - F, 0, 1)))
    return out


def _cont_robusto(X, y, voltas=3):
    rob = np.ones(len(y))
    for _ in range(voltas):
        cf = np.linalg.lstsq(X * rob[:, None], y * rob, rcond=None)[0]
        r_ = y - X @ cf
        sc = 1.4826 * np.median(np.abs(r_)) + 1e-3
        rob = np.clip(1 - (r_ / (4.685 * sc)) ** 2, 0, 1)
    return cf, float(np.sum(rob * r_ ** 2) / max(rob.sum(), 1))


def contorno_junto(img, ac):
    """Devolve (foto, info) quando a marca tem contorno/sombra; (None, info) ou None quando não se aplica."""
    if len(ac["ach"]) != 1:
        return None
    H, W = img.shape[:2]
    clara = ac["clara"]
    I = img.astype(np.float32)
    if not clara:
        I = 255.0 - I
    if ac.get("W_cor") is None:
        Wc = np.full(3, 255.0, np.float32)
    else:
        Wc = np.asarray(ac["W_cor"], np.float32)
        Wc = Wc if clara else 255.0 - Wc
    T = ac["T"]
    a = ac["ach"][0]
    F = np.zeros((H, W), np.float32)
    x, y = int(a["x"]), int(a["y"])
    th, tw = T.shape
    X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + tw), min(H, y + th)
    if X1 <= X0 or Y1 <= Y0:
        return None
    F[Y0:Y1, X0:X1] = T[Y0 - y:Y1 - y, X0 - x:X1 - x]
    if not (F > 0).any():
        return None
    mx = float(np.percentile(F[F > 0], 95))
    if mx <= 0:
        return None
    F = np.clip(F / mx, 0, 1)
    sup = (F > 0.02).astype(np.uint8)
    fora = cv2.dilate(sup, _ker(4)) == 0
    B, V = _fundo_fora(I, fora)
    zona = (cv2.dilate(sup, _ker(5)) > 0) & (V < 15.0)
    if zona.sum() < 50:
        return None
    yv = (I - B)[zona].reshape(-1)
    Bz = B[zona]
    Dz = Wc[None] - Bz
    col_F = (F[zona][:, None] * Dz).reshape(-1)
    _, res0 = _cont_robusto(col_F[:, None], yv)
    melhor = None
    for nome, G in _cont_formas(F):
        X = np.stack([col_F, (-G[zona][:, None] * Bz).reshape(-1)], 1)
        cf, res = _cont_robusto(X, yv)
        if cf[1] <= 0 or not (0.02 < cf[0] < 0.97):
            continue
        if melhor is None or res < melhor[0]:
            melhor = (res, cf, nome, G)
    if melhor is None:
        return None
    res, cf, nome, G = melhor
    af, k = float(cf[0]), float(cf[1])
    an = (G > 0.5 * float(G.max())) & (F < 0.02) & (V < 15.0)
    esc = float(np.median((1 - (I * B).sum(2) / np.maximum((B * B).sum(2), 300.0))[an])) if an.sum() > 20 else 0.0
    inf = dict(af=round(af, 3), k=round(k, 3), forma=nome, ganho=round(1 - res / max(res0, 1e-6), 3), escuro=round(esc, 3))
    if k < CONF.get("cont_kmin", 0.08) or k > 0.95 or inf["ganho"] < CONF.get("cont_ganho", 0.1) or esc < CONF.get("cont_esc", 0.17):
        return None, inf
    A = np.clip(af * F, 0, 0.97)[..., None]
    S = np.clip(k * G, 0, 0.9)[..., None]
    J = (I - A * Wc[None, None]) / (1 - A) / (1 - S)
    J = np.where((A > 0.003) | (S > 0.003), J, I)
    if not clara:
        J = 255.0 - J
    inf["aplicou"] = True
    return np.clip(J, 0, 255).astype(np.uint8), inf


# (Opus 30/11, rodada 6) FOTO COMPRIMIDA (JPEG): a conta da marca divide por (1 - a) e AMPLIA o serrilhado/anel de
# blocos que a compressão deixou dentro da letra. Só quando a foto tem a grade 8x8 do JPEG (jpeg_blocos) e só dentro da
# marca, na medida da ampliação: denoise por patches (NLM, não é borrão de média) misturado pelo quanto a marca cobria.
def _blocos_jpeg(img):
    L = img.astype(np.float32).mean(2)
    v = []
    for ax in (1, 0):
        d = np.abs(np.diff(L, axis=ax))
        m = np.arange(d.shape[ax]) % 8 == 7
        v.append((d[:, m].mean() / max(d[:, ~m].mean(), 1e-3)) if ax == 1 else (d[m].mean() / max(d[~m].mean(), 1e-3)))
    return float(np.mean(v))


def _jpeg_dentro(img, out, clara):
    if min(img.shape[:2]) < 32 or _blocos_jpeg(img) < CONF.get("jpeg_blocos", 1.18):
        return out
    I, J = img.astype(np.float32), out.astype(np.float32)
    if clara:
        a = np.clip(((I - J) / np.maximum(255.0 - J, 20.0)).mean(2), 0, 0.95)
    else:
        a = np.clip(((J - I) / np.maximum(J, 20.0)).mean(2), 0, 0.95)
    w = np.clip((a - 0.15) / 0.35, 0, 1)[..., None]
    if not (w > 0).any():
        return out
    Fd = cv2.fastNlMeansDenoisingColored(out, None, 6, 6, 5, 11).astype(np.float32)
    return np.clip(J + w * (Fd - J), 0, 255).astype(out.dtype)


# ------------------------------------------------------------------ (Opus 30/11, rodada 7) CAMADA COLORIDA PELA BORDA
# Pesquisa (Dekel et al., CVPR 2017, "On the Effectiveness of Visible Watermarks", e o suplemento): a marca é uma camada
# I = a·W + (1-a)·J com a e W iguais em toda a marca; nos pares de cada borda, dentro = k·fora + b por canal (k = 1-a,
# b = a·W). O forma_borda de antes escolhe dentro/fora pelo sinal do BRILHO (marca clara/escura); logo COLORIDA (verde
# sobre foto colorida) não é nem clara nem escura. Aqui o RANSAC testa as DUAS orientações de cada par, e a que fecha a
# conta diz o lado de dentro (sementes -> watershed -> forma inteira). Foto = (I - a·W)/(1 - a). Só numpy/OpenCV.
# Entra só quando o motor de sempre quase não mexeu onde a pessoa pincelou (camada_cor_mud), a força achada não é de
# objeto opaco (camada_cor_smax) e a borda da forma some depois da conta (camada_cor_van: a borda não pode ficar MAIS
# forte, que é sinal de forma errada).
CC_COR = dict(grad=10.0, tol=9.0, it=600, min_in=20, frac_in=0.1, dists=(1.6, 2.6), smin=0.12, smax=0.8, sem=12345, barreira=0, apoio=0.0)


def _cc_bordas(img, pin):
    I = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 0.7)
    gx = np.stack([cv2.Sobel(I[..., c], cv2.CV_32F, 1, 0, ksize=3) for c in range(3)], -1) / 4
    gy = np.stack([cv2.Sobel(I[..., c], cv2.CV_32F, 0, 1, ksize=3) for c in range(3)], -1) / 4
    Jxx, Jyy, Jxy = (gx * gx).sum(2), (gy * gy).sum(2), (gx * gy).sum(2)
    tr = Jxx + Jyy
    det = np.sqrt(np.maximum((Jxx - Jyy) ** 2 + 4 * Jxy ** 2, 0))
    lam = 0.5 * (tr + det)
    g = np.sqrt(np.maximum(lam, 0))
    ang = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy)
    nx, ny = np.cos(ang).astype(np.float32), np.sin(ang).astype(np.float32)
    H, W = g.shape
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    g1 = _fb_amostra(g, X + nx, Y + ny); g2 = _fb_amostra(g, X - nx, Y - ny)
    borda = (g >= g1) & (g > g2) & (g > CC_COR["grad"]) & (pin > 0)
    ys, xs = np.nonzero(borda)
    return xs, ys, nx[ys, xs], ny[ys, xs]


def _cc_ransac(A, B, rng):
    """A, B: (n,3) os dois lados. Procura k (comum), b (por canal) com dentro = k·fora + b; cada par escolhe a orientação."""
    n = len(A)
    melhor = None
    tol = CC_COR["tol"]
    for _ in range(CC_COR["it"]):
        i, j = rng.integers(0, n, 2)
        if i == j:
            continue
        oi, oj = rng.integers(0, 2, 2)
        Di, Fi = (A[i], B[i]) if oi == 0 else (B[i], A[i])
        Dj, Fj = (A[j], B[j]) if oj == 0 else (B[j], A[j])
        dF = Fi - Fj
        nn = float((dF * dF).sum())
        if nn < 3 * 15.0 ** 2:
            continue
        k = float(((Di - Dj) * dF).sum() / nn)
        if not (1 - CC_COR["smax"] < k < 1 - CC_COR["smin"]):
            continue
        b = 0.5 * (Di - k * Fi + Dj - k * Fj)
        s = 1 - k
        Wc = b / s
        if (Wc < -20).any() or (Wc > 275).any():
            continue
        r1 = np.abs(A - k * B - b).max(1)   # A dentro
        r2 = np.abs(B - k * A - b).max(1)   # B dentro
        r = np.minimum(r1, r2)
        inl = r < tol
        c = int(inl.sum())
        if melhor is None or c > melhor[0]:
            melhor = (c, k, b, inl, r1 < r2)
    return melhor


def forma_cor(img, pincel):
    pin = (pincel > 0).astype(np.uint8)
    pin_d = cv2.dilate(pin, np.ones((5, 5), np.uint8))
    xs, ys, nx, ny = _cc_bordas(img, pin_d)
    if len(xs) < CC_COR["min_in"]:
        return None
    I = img.astype(np.float32)
    rng = np.random.default_rng(CC_COR["sem"])
    best = None
    for d in CC_COR["dists"]:
        A = _fb_amostra1(I, xs + d * nx, ys + d * ny); B = _fb_amostra1(I, xs - d * nx, ys - d * ny)
        m = _cc_ransac(A, B, rng)
        if m is not None and (best is None or m[0] > best[0][0]):
            best = (m, d, A, B)
    if best is None:
        return None
    (c, k, b, inl, a_dentro), d, A, B = best
    if c < CC_COR["min_in"] or c < CC_COR["frac_in"] * len(xs):
        return None
    # refino por mínimos quadrados nos pares que casam (k comum, b por canal)
    D = np.where(a_dentro[:, None], A, B)[inl]; F = np.where(a_dentro[:, None], B, A)[inl]
    Fm, Dm = F.mean(0), D.mean(0)
    k = float(((F - Fm) * (D - Dm)).sum() / max(((F - Fm) ** 2).sum(), 1e-6))
    if not (1 - CC_COR["smax"] < k < 1 - CC_COR["smin"]):
        return None
    b = Dm - k * Fm
    s = 1 - k
    Wc = np.clip(b / s, 0, 255).astype(np.float32)
    # sementes: lado de dentro = marca, lado de fora = foto
    H, W = pin.shape
    xi = np.where(a_dentro, xs + d * nx, xs - d * nx)[inl]; yi = np.where(a_dentro, ys + d * ny, ys - d * ny)[inl]
    xo = np.where(a_dentro, xs - d * nx, xs + d * nx)[inl]; yo = np.where(a_dentro, ys - d * ny, ys + d * ny)[inl]
    mk = np.zeros((H, W), np.int32)
    ri = lambda v, top: np.clip(np.rint(v).astype(int), 0, top - 1)
    mk[ri(yo, H), ri(xo, W)] = 1
    mk[ri(yi, H), ri(xi, W)] = 2
    mk[pin_d == 0] = 1
    base_ws = cv2.GaussianBlur(img, (0, 0), 0.6)
    if CC_COR.get("barreira", 1):
        # as bordas que fecham a conta viram muro: a inundação não vaza por elas
        bx, by = ri(xs[inl], W), ri(ys[inl], H)
        base_ws = base_ws.copy()
        base_ws[by, bx] = (255, 0, 255)
    lab = cv2.watershed(base_ws, mk.copy())
    marca = (lab == 2).astype(np.uint8)
    marca = cv2.morphologyEx(marca, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8)) & pin_d
    if marca.sum() < 8:
        return None
    # contorno da forma achada tem de estar sobre bordas que fecham a conta (senão vazou para a foto)
    cont = (cv2.dilate(marca, np.ones((3, 3), np.uint8)) - cv2.erode(marca, np.ones((3, 3), np.uint8))) > 0
    perto = np.zeros((H, W), np.uint8)
    perto[ri(ys[inl], H), ri(xs[inl], W)] = 1
    perto = cv2.dilate(perto, np.ones((5, 5), np.uint8)) > 0
    apoio = float(perto[cont].mean()) if cont.any() else 0.0
    if apoio < CC_COR.get("apoio", 0.0):
        return None
    # alfa: miolo = s; faixa da borda = projeção de (I - fundo) na direção (W - fundo), até s
    banda = FB_CONF["banda"]
    fora = (cv2.dilate(marca, _ker(banda)) == 0).astype(np.float32)
    sg = FB_CONF["sg"]
    d2 = cv2.GaussianBlur(fora, (0, 0), sg) + 1e-4
    Bg = np.stack([cv2.GaussianBlur(I[..., c] * fora, (0, 0), sg) / d2 for c in range(3)], -1)
    Dd = Wc[None, None] - Bg
    a_pix = np.clip(((I - Bg) * Dd).sum(2) / np.maximum((Dd * Dd).sum(2), 200.0), 0, 1)
    miolo = cv2.erode(marca, np.ones((3, 3), np.uint8)) > 0
    faixa = (cv2.dilate(marca, _ker(banda)) > 0) & ~miolo & (d2 > 0.05)
    a = np.where(miolo, s, 0.0).astype(np.float32)
    a = np.where(faixa, np.minimum(a_pix, s), a)
    a[(marca > 0) & ~miolo & ~faixa] = s
    return dict(A=a, s=float(s), W=Wc, n_in=int(c), n=len(xs), marca=marca, apoio=apoio)


def tirar_cor(img, fc):
    a = fc["A"][..., None]
    Jf = (img.astype(np.float32) - a * fc["W"][None, None]) / np.maximum(1 - a, 0.05)
    Jf = np.where(a > 0.003, Jf, img.astype(np.float32))
    out = np.clip(Jf, 0, 255).astype(np.uint8)
    return _preencher_perdido(out, fc["A"] > CONF["opaco"], None)



def _cc_grad(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))


def _camada_cor(img, out, pincel, prot=None):
    """Troca a saída pela camada colorida quando o motor quase não mexeu no pincel e a camada fecha. None = fica."""
    p = pincel > 0
    if not p.any():
        return None
    mud = float((np.abs(out.astype(np.int16) - img.astype(np.int16)).max(2) > 3)[p].mean())
    # motor mexeu pouco: vale qualquer camada; mexeu um pouco mais: só camada COLORIDA (que o motor de sempre não modela)
    if mud > max(CONF.get("camada_cor_mud", 0.12), CONF.get("camada_cor_mud_cor", 0.0)):
        return None
    fc = forma_cor(img, pincel)
    if fc is None:
        return None
    # camada ESCURA translúcida é o próprio desenho do site (cartão, faixa, sombra): fica com o motor de sempre
    if float(np.mean(fc["W"])) < CONF.get("camada_cor_wmin", 60.0) or fc["n_in"] < CONF.get("camada_cor_nmin", 50):
        return None
    if mud > CONF.get("camada_cor_mud", 0.12) and float(np.ptp(fc["W"])) < CONF.get("camada_cor_croma", 40.0):
        return None
    J = tirar_cor(img, fc)
    m = fc["marca"]
    cont = (cv2.dilate(m, np.ones((3, 3), np.uint8)) - cv2.erode(m, np.ones((3, 3), np.uint8))) > 0
    if not cont.any():
        return None
    van = float(_cc_grad(J)[cont].mean() / max(float(_cc_grad(img)[cont].mean()), 1e-3))
    if van > (CONF.get("camada_cor_van", 1.3) if mud <= CONF.get("camada_cor_mud", 0.12) else CONF.get("camada_cor_van_cor", 1.1)):
        return None
    if prot is not None:
        J = np.where(prot[..., None], out, J)
    return J, dict(s=round(fc["s"], 3), W=[round(float(v), 1) for v in fc["W"]], van=round(van, 3), mud=round(mud, 3), n=fc["n_in"], marca=m)


def _c8_nconv(X, M, sg):
    Mf = M.astype(np.float32)
    d = cv2.GaussianBlur(Mf, (0, 0), sg) + 1e-6
    return np.stack([cv2.GaussianBlur(X[..., c] * Mf, (0, 0), sg) / d for c in range(X.shape[2])], -1), d


def _c8_refinar(img, A0, s, W, voltas=2, banda=1, sg=2.0, conf_min=0.08):
    """(Opus 30/11, rodada 8) Alfa refeito na faixa de +-banda px da borda da forma, com a cor W e a força s conhecidas:
    alfa = ((I - B)·(W - B))/|W - B|^2, fundo B pelos vizinhos de fora (foto crua) e de dentro (foto desfeita a camada)."""
    I = img.astype(np.float32)
    Wv = np.asarray(W, np.float32)
    A = A0.astype(np.float32).copy()
    k = np.ones((3, 3), np.uint8)
    kb = np.ones((2 * banda + 1, 2 * banda + 1), np.uint8)
    for _ in range(voltas):
        nucleo_d = cv2.erode((A > 0.85 * s).astype(np.uint8), k) > 0
        nucleo_f = cv2.erode((A < 0.15 * s).astype(np.uint8), k) > 0
        meio = (A > 0.5 * s).astype(np.uint8)
        faixa = (cv2.dilate(meio, kb) > 0) & ~(cv2.erode(meio, kb) > 0)
        J1 = (I - s * Wv) / (1 - s)
        Bf, df = _c8_nconv(I, nucleo_f, sg)
        Bd, dd = _c8_nconv(J1, nucleo_d, sg)
        B = (Bf * df[..., None] + Bd * dd[..., None]) / (df + dd + 1e-6)[..., None]
        D = Wv[None, None] - B
        a = np.clip(((I - B) * D).sum(2) / np.maximum((D * D).sum(2), 300.0), 0, s)
        sel = faixa & ((df + dd) > conf_min)
        A = np.where(sel, a, A)
    return A


def _camada8(img, ac, prot=None):
    """(Opus 30/11, rodada 8) Marca clara de UMA cópia pela forma da borda: conta direta + borda refeita. None = não serve."""
    if not CONF.get("camada8") or ac.get("forma") != "borda" or len(ac["ach"]) != 1 or not ac.get("clara") or ac.get("W_cor") is not None:
        return None
    T = ac["T"]
    if not (T > 0).any():
        return None
    s = float(np.percentile(T[T > 0], 99))
    if not (CONF.get("camada8_smin", 0.1) <= s <= CONF.get("camada8_smax", 0.85)):
        return None
    H, W = img.shape[:2]
    A0 = np.zeros((H, W), np.float32)
    th, tw = T.shape
    q = ac["ach"][0]
    x, y = int(q["x"]), int(q["y"])
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + tw), min(H, y + th)
    if x1 <= x0 or y1 <= y0:
        return None
    A0[y0:y1, x0:x1] = T[y0 - y:y1 - y, x0 - x:x1 - x]
    # a cor da marca tem de ser clara e sem cor própria (branco/cinza): W = (I - (1 - s)·fundo de fora) / s no miolo
    I = img.astype(np.float32)
    k3 = np.ones((3, 3), np.uint8)
    nucleo = cv2.erode((A0 > 0.85 * s).astype(np.uint8), k3) > 0
    fora = cv2.erode((A0 < 0.05 * s).astype(np.uint8), k3) > 0
    Bf, df = _c8_nconv(I, fora, 4.0)
    ok = nucleo & (df > 0.02)
    if ok.sum() < 20:
        return None
    W_est = np.median((I[ok] - (1 - s) * Bf[ok]) / s, 0)
    if float(np.ptp(W_est)) > CONF.get("camada8_croma", 38.0):
        return None
    Wc = np.full(3, float(CONF.get("camada8_W", 255.0)), np.float32)
    A = _c8_refinar(img, A0, s, Wc, int(CONF.get("camada8_voltas", 2)), int(CONF.get("camada8_banda", 1)), float(CONF.get("camada8_sg", 2.0)))
    A = np.clip(A, 0, 0.97)
    Jf = (img.astype(np.float32) - A[..., None] * Wc) / (1 - A[..., None])
    out = np.clip(Jf, 0, 255).astype(np.uint8)
    out = np.where((A > 0.002)[..., None], out, img)
    if prot is not None:
        out = np.where(prot[..., None], img, out)
    out = _preencher_perdido(out, A > CONF["opaco"], None)
    return out, A, s


def tirar(img, ac, proteger=None, progresso=None):
    """Passos 4 e 5: tira SÓ o carimbo em cada cópia achada. Devolve (foto limpa, info).
    (Opus 06/12, rodada 10) Depois, o ACABAMENTO DO RISQUINHO (risquinho_marca.acabar): na foto JPEG, o contorno fino que
    o JPEG deixa na borda da marca (cor 4:2:0 e anel de quantização, amplificados por 1/(1 - a)) é refeito pela conta do
    JPEG. info['risquinho'] = dict(px, jpeg, mapa) diz onde mexeu. Foto que não é JPEG fica igual."""
    # Todos os caminhos (inclusive preenchimento de opacos e acabamento)
    # passam pela mesma proteção final. Não muda o algoritmo sem proteção.
    def finalizar(out, info):
        if proteger is not None:
            prot = proteger > 0
            out = np.where(prot[..., None], img, out)
            if "mascara" in info:
                info["mascara"] = np.where(prot, 0, info["mascara"]).astype(np.uint8)
        return out, info

    out, info = _tirar_base(img, ac, proteger, progresso)
    if not CONF.get("risquinho10") or any(q.get("de_novo") for q in ac.get("ach", [])):
        return finalizar(out, info)                    # (de_novo: 2ª volta da rede_copias, a foto de entrada já não é o JPEG)
    try:
        import risquinho_marca as RQ
        out2, rq = RQ.acabar(img, out)
        if rq.get("px"):
            if proteger is not None:
                out2 = np.where((proteger > 0)[..., None], out, out2)
            rq["antes"] = out
            info["risquinho"] = rq
            return finalizar(out2, info)
        info["risquinho"] = rq
    except Exception as ex:
        print("carimbo: acabamento do risquinho falhou:", ex)
    return finalizar(out, info)


def _tirar_base(img, ac, proteger=None, progresso=None):
    """Passos 4 e 5 (o de sempre, até a rodada 9): tira SÓ o carimbo em cada cópia achada. Devolve (foto limpa, info)."""
    t = time.time()
    H, W = img.shape[:2]
    Tf, ach, r, clara, W_cor = ac["T"], ac["ach"], ac["r"], ac["clara"], ac["W_cor"]
    if CONF.get("grade9") and ac.get("forma") == "grade" and ac.get("grade") is not None and ac.get("pincel") is not None:
        try:
            rg = _tirar_grade9(img, ac, proteger, t)
        except Exception as ex:
            print("carimbo: mosaico pela grade falhou:", ex)
            rg = None
        if rg is not None:
            return rg
    if CONF.get("camada8"):
        try:
            r8 = _camada8(img, ac, None if proteger is None else (proteger > 0))
        except Exception as ex:
            print("carimbo: camada da rodada 8 falhou:", ex)
            r8 = None
        if r8 is not None:
            out, A8, s8 = r8
            th, tw = Tf.shape
            a0 = ach[0]
            feitos = [dict(caixa=[int(max(0, a0["x"])), int(max(0, a0["y"])), int(tw), int(th)], pct=100, prova=1.0, parcial=False,
                           forca=round(s8, 3), sobra=0.0)]
            return out, dict(restauracao=None, cor_marca=None, copias=feitos, carimbo=figura_carimbo(Tf), logo_tam=[int(tw), int(th)],
                             clara=True, raio=int(r), pinceladas=ac.get("pinceladas", []), mediana_de=ac.get("mediana_de", 0),
                             esboco=ac.get("esboco"), opacos=int((A8 > CONF["opaco"]).sum()), mascara=(A8 > 0.01).astype(np.uint8) * 255,
                             segundos=round(time.time() - t, 2), metodo="camada8", camada_cor=None)
    if CONF.get("unidade") and len(ach) >= 4 and not any(q.get("de_novo") for q in ach):   # (de_novo: 2ª volta da rede_copias)
        try:
            ac_u = carimbo_unidade(img, ac)
            if ac_u is not None:
                ac = ac_u
                Tf, ach = ac["T"], ac["ach"]
        except Exception as ex:
            print("carimbo: carimbo de uma logo só falhou:", ex)
    elif CONF.get("completar") and len(ach) >= 4:
        try:
            ach = completar_vizinhos(img, ac)
        except Exception as ex:
            print("carimbo: completar a grade falhou:", ex)
    th, tw = Tf.shape
    prot = None if proteger is None else (proteger > 0)
    if CONF.get("alfa_copias") and len(ach) >= CONF.get("ac_min", 6):
        # (Opus 24/11, fantasma) marca repetida: alfa de cada pixel da logo medido pelas cópias
        try:
            rac = alfa_copias(img, Tf, ach, clara, W_cor)
        except Exception as ex:
            print("carimbo: alfa pelas cópias falhou:", ex)
            rac = None
        if rac is not None:
            A, Wc = rac["A"], rac["Wc"]
            Jf = (img.astype(np.float32) - A[..., None] * Wc) / (1 - A[..., None])
            Jf = np.where((A > 0.003)[..., None], Jf, img.astype(np.float32))
            if CONF.get("ac_guarda"):
                # nunca criar mancha: pixel que a conta deixaria bem mais escuro (marca clara) / claro (escura) que o
                # fundo dos vizinhos de fora (além da variação da textura ali) tem a força reduzida até esse limite
                I_ = img.astype(np.float32)
                sup_ = cv2.dilate((A > 0.01).astype(np.uint8), _ker(1))
                B_, V_ = _fundo_fora(I_, sup_ == 0)
                LB, LI, LJ = B_.mean(2), I_.mean(2), Jf.mean(2)
                tol = CONF.get("ac_tol", 8.0) + 1.5 * V_
                Wl = float(np.mean(Wc))
                if clara:
                    alvo = LB - tol
                    ruim = (LJ < alvo) & (A > 0.003)
                    a_lim = np.clip((LI - alvo) / np.maximum(Wl - alvo, 1.0), 0, 0.97)
                else:
                    alvo = LB + tol
                    ruim = (LJ > alvo) & (A > 0.003)
                    a_lim = np.clip((alvo - LI) / np.maximum(alvo - Wl, 1.0), 0, 0.97)
                if ruim.any():
                    A2 = np.where(ruim, np.minimum(A, a_lim), A)
                    Jf = np.where(ruim[..., None], (I_ - A2[..., None] * Wc) / (1 - A2[..., None]), Jf)
            if prot is not None:
                Jf = np.where(prot[..., None], img.astype(np.float32), Jf)
            out = _preencher_perdido(np.clip(Jf, 0, 255).astype(np.uint8), A > CONF["opaco"], None)
            if CONF.get("sombra"):
                try:
                    out, _ = _sombra(img, out, clara)
                except Exception as ex:
                    print("carimbo: sombra falhou:", ex)
            if CONF.get("jpeg_nlm"):
                try:
                    o2 = _jpeg_dentro(img, out, clara)
                    out = np.where(prot[..., None], out, o2) if prot is not None else o2
                except Exception as ex:
                    print("carimbo: jpeg falhou:", ex)
            cor_inf = None
            if CONF.get("camada_cor") and ac.get("pincel") is not None and not any(q.get("de_novo") for q in ach):
                try:
                    rc = _camada_cor(img, out, ac["pincel"], prot)
                    if rc is not None:
                        out, cor_inf = rc
                except Exception as ex:
                    print("carimbo: camada colorida falhou:", ex)
            m_ = rac["m"]
            feitos = [dict(caixa=[int(max(0, c["P"][0] + m_)), int(max(0, c["P"][1] + m_)), int(tw), int(th)], pct=int(round(100 * min(1.0, max(0.0, c["q"])))),
                           prova=round(float(c["q"]), 3), parcial=c["vis"] < 0.95, forca=round(float(c["s"]) * float(rac["alfa"].max()), 3), sobra=0.0)
                      for c in rac["copias"]]
            M_ = (A > 0.01).astype(np.uint8) * 255
            if cor_inf is not None:
                M_[cv2.dilate(cor_inf.pop("marca"), _ker(2)) > 0] = 255
            info = dict(restauracao=None, cor_marca=W_cor, copias=feitos, carimbo=figura_carimbo(Tf), logo_tam=[int(tw), int(th)], clara=bool(clara),
                        raio=int(r), pinceladas=ac.get("pinceladas", []), mediana_de=ac.get("mediana_de", 0), esboco=ac.get("esboco"),
                        opacos=int((A > CONF["opaco"]).sum()), mascara=M_, segundos=round(time.time() - t, 2), metodo="alfa_copias" if cor_inf is None else "camada_cor", camada_cor=cor_inf,
                        retangulo=[int(v) for v in rac["ret"]])
            return out, info
    J = img.astype(np.float32).copy()
    perdido = np.zeros((H, W), bool)
    feitos = []
    forcas, restos = {}, {}
    for passe in range(CONF["passes"]):
        # 2ª passada: o que sobrou da marca (a conta da 1ª passada é conservadora) sai com o mesmo carimbo
        base = np.clip(J, 0, 255).astype(np.uint8)
        for i, a in enumerate(ach):
            r_ = tirar_copia(base, a["x"], a["y"], Tf, r, clara, W_cor)
            if r_ is None:
                continue
            Jc, (X0, Y0, X1, Y1), inf = r_
            if CONF.get("evid_min") and inf.get("evid") is not None and inf["evid"] < CONF["evid_min"]:
                continue                     # (Opus 24/11) cópia sem evidência de camada (lugar falso): não mexe
            if passe and (inf["forca"] < 0.03 or restos.get(i, 99) < CONF["resto_min"]):
                continue
            if prot is not None:
                Jc = np.where(prot[Y0:Y1, X0:X1, None], img[Y0:Y1, X0:X1].astype(np.float32), Jc)
            mud = np.abs(Jc - base[Y0:Y1, X0:X1].astype(np.float32)).max(2) > 0.5
            J[Y0:Y1, X0:X1] = np.where(mud[..., None], Jc, J[Y0:Y1, X0:X1])
            perdido[Y0:Y1, X0:X1] |= inf["perdido"]
            if passe == 0:
                restos[i] = inf["resto"]
            f0 = forcas.get(i, 0.0)
            forcas[i] = 1 - (1 - f0) * (1 - inf["forca"])
            if passe == 0:
                feitos.append(dict(caixa=[int(max(0, a["x"])), int(max(0, a["y"])), int(min(W, a["x"] + tw) - max(0, a["x"])),
                                          int(min(H, a["y"] + th) - max(0, a["y"]))],
                                   pct=int(round(100 * min(1.0, a["nota"] / max(1e-3, max(q["nota"] for q in ach))))),
                                   prova=a["prova"], parcial=a["visivel"] < 0.95, forca=inf["forca"], sobra=inf["sobra"]))
            if progresso:
                progresso(passe * len(ach) + i + 1, CONF["passes"] * len(ach))
    for i, f in enumerate(feitos):
        f["forca"] = round(forcas.get(i, f["forca"]), 3)
    out = np.clip(J, 0, 255).astype(np.uint8)
    out = _preencher_perdido(out, perdido, None)
    rest = None
    if CONF.get("restaurar"):
        # (13/11, Douglas) camada de restauração depois do carimbo: o fantasma (contorno, pedacinhos) é refeito pela cena
        try:
            import restaurar_cena as RC
            M_ = _mascara_total(Tf, ach, H, W)
            out2, rest = RC.restaurar(out, M_, ac.get("esboco"), r, clara)
            if prot is not None:
                out2 = np.where(prot[..., None], out, out2)
            out = out2
            rest = dict(pixels=rest["pixels"], angulos=rest["angulos"])
        except Exception:
            import traceback; traceback.print_exc()
    sombra_inf = None
    if CONF.get("sombra"):
        try:
            out2, sombra_inf = _sombra(img, out, clara)
            if prot is not None:
                out2 = np.where(prot[..., None], out, out2)
            out = out2
        except Exception as ex:
            print("carimbo: sombra falhou:", ex)
    cont_inf = None
    if CONF.get("cont_junto") and len(ach) == 1:
        try:
            rj = contorno_junto(img, dict(ac, T=Tf, ach=ach))
            if rj is not None:
                cont_inf = rj[1]
                if rj[0] is not None:
                    out = np.where(prot[..., None], out, rj[0]) if prot is not None else rj[0]
        except Exception as ex:
            print("carimbo: recheio+contorno falhou:", ex)
    if CONF.get("jpeg_nlm"):
        try:
            o2 = _jpeg_dentro(img, out, clara)
            out = np.where(prot[..., None], out, o2) if prot is not None else o2
        except Exception as ex:
            print("carimbo: jpeg falhou:", ex)
    cor_inf = None
    if CONF.get("camada_cor") and ac.get("pincel") is not None and not any(q.get("de_novo") for q in ach):
        try:
            rc = _camada_cor(img, out, ac["pincel"], prot)
            if rc is not None:
                out, cor_inf = rc
        except Exception as ex:
            print("carimbo: camada colorida falhou:", ex)
    info = dict(camada_cor=cor_inf, contorno=cont_inf, sombra=sombra_inf, restauracao=rest, cor_marca=W_cor, copias=feitos, carimbo=figura_carimbo(Tf), logo_tam=[int(tw), int(th)], clara=bool(clara),
                raio=int(r), pinceladas=ac.get("pinceladas", []), mediana_de=ac.get("mediana_de", 0), esboco=ac.get("esboco"),
                opacos=int(perdido.sum()), mascara=_mascara_total(Tf, ach, H, W), segundos=round(time.time() - t, 2))
    if cor_inf is not None:
        info["mascara"][cv2.dilate(cor_inf.pop("marca"), _ker(2)) > 0] = 255
        info["metodo"] = "camada_cor"
    return out, info


def limpar(img, pincel, proteger=None, progresso=None):
    """Foto + pinceladas da pessoa → (foto limpa, info com carimbo, cópias, esboço)."""
    ac = achar(img, pincel)
    if ac.get("erro"):
        return img.copy(), dict(copias=[], erro=ac["erro"])
    out, info = tirar(img, ac, proteger, progresso)
    info["segundos"] = round(info["segundos"] + ac["segundos"], 2)
    return out, info


def _mascara_total(Tf, ach, H, W):
    """Máscara de todos os pixels do carimbo nas cópias achadas (inclusive cópia cortada na borda)."""
    th, tw = Tf.shape
    M = np.zeros((H + 2 * th, W + 2 * tw), np.uint8)
    f = (Tf > 0).astype(np.uint8) * 255
    for a in ach:
        x, y = a["x"] + tw, a["y"] + th
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(M.shape[1], x + tw), min(M.shape[0], y + th)
        if x1 > x0 and y1 > y0:
            M[y0:y1, x0:x1] |= f[y0 - y:y1 - y, x0 - x:x1 - x]
    return M[th:th + H, tw:tw + W]
