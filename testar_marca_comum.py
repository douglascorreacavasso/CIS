# -*- coding: utf-8 -*-
"""PROVA COMUM da marca d'água (Claude/Opus, rodada 8, 30/11/2026; trabalho do Claude, não aprendizado autônomo do CIS).
Pedido do doug ao julgar a rodada 7: "testes com marcas de água muito sutis são praticamente desnecessários; foquemos em
marcas de água comuns" e "quando tem marcas longas sempre são em tons de branco no personagem".

Marcas COMUNS e VISÍVEIS, em fotos de verdade que o programa já usa (as mesmas do testar_marca_dagua: DESAFIO IMAGENS +
entradas das sessões), em 512 px. A lista de fotos fica CONGELADA em testes\\prova_comum\\fotos.json (a prova antiga
mudava quando entrava foto nova nas sessões). Seis tipos:
  banco       texto grande de banco de imagens (SAMPLE, PREVIEW...), branco semitransparente, girado
  logo_texto  logo (anel, círculo, câmera, estrela) + nome ao lado, branco ou cinza claro
  mosaico     texto repetido em diagonal pela foto toda (a pessoa pincela uma cópia)
  assinatura  @perfil / © nome / site num canto, forte, às vezes com sombra
  longa       faixa longa de texto atravessando a foto inteira (passa por fundo claro e escuro: "tons de branco")
  cinza       texto de banco em cinza claro ou escuro
Visibilidade mínima garantida: a marca é reforçada até a diferença média ficar >= VIS_MIN tons.

(Rodada 10, Claude/Opus, 06/12/2026) PROVA MAIS DENSA: 420 cenários. Os 180 de antes (950000-950179) ficam IGUAIS (mesmos
6 tipos, mesma ordem); de 950180 a 950419 entram 240 novos, 30 de cada um de 8 tipos: os 6 de antes e dois novos, onde o
risquinho mais aparece:
  grade_logo  logo + nome repetidos em GRADE regular pela foto (como os bancos de fotos), às vezes com letra fina
  logo_fino   logo de traço fino + nome em letra FINA (light), pequeno, num canto ou no meio

  python testar_marca_comum.py validar [n=180] [--proc 2] [--json saida.json]
A nota principal é a RÉGUA DO DOUG (regua_doug_marca.julgar, calibrada nas marcações dele); também sai a régua do olho."""
import glob
import json
import os
import sys
import time

import cv2
import numpy as np

from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
import marca_dagua as MD  # noqa: E402

INI, N = 950000, 420
N_ANTES = 180                                     # (rodada 10) os 180 primeiros cenários são os de antes, iguais
LADO = 512
VIS_MIN = 28.0
TIPOS = ["banco", "logo_texto", "mosaico", "assinatura", "longa", "cinza"]
TIPOS2 = TIPOS + ["grade_logo", "logo_fino"]      # (rodada 10) cenários 950180 em diante
FINAS = ["segoeuil.ttf", "calibril.ttf", "Candaral.ttf", "corbell.ttf", "segoeuisl.ttf", "arial.ttf", "verdana.ttf", "tahoma.ttf"]
PASTA = os.path.join(RAIZ, "testes", "prova_comum")
ARQ_FOTOS = os.path.join(PASTA, "fotos.json")
FONTES = ["arialbd.ttf", "arial.ttf", "impact.ttf", "segoeuib.ttf", "calibrib.ttf", "georgiab.ttf", "verdanab.ttf",
          "trebucbd.ttf", "tahomabd.ttf", "segoeui.ttf"]
BANCO = ["SAMPLE", "PREVIEW", "STOCKFOTO", "© ImagemPro", "PHOTOSTOCK", "DEMO", "fotobanco", "WATERMARK", "© BancoFoto",
         "amostra", "PicStock", "imagem protegida"]
NOMES = ["FotoPro", "studio luz", "@marca", "PixelArte", "CAMERA+", "foto&cia", "LENTE", "Revista Foto"]
ASSIN = ["@perfil", "© Douglas Foto", "www.meusite.com.br", "foto: Ana Lima", "@studio.luz", "© 2026 FotoPro",
         "instagram.com/foto", "Marcos R. Fotografia"]
LONGA = ["www.fotosite.com.br", "PREVIEW", "SAMPLE", "© FotoPro", "amostra sem licença", "@perfil.oficial"]
FOTOS, _NOMES_FOTOS = [], []


# ------------------------------------------------------------------ fotos (congeladas)
def carregar():
    if FOTOS:
        return
    lista = None
    try:
        lista = [a for a in json.load(open(ARQ_FOTOS, encoding="utf-8")) if os.path.isfile(a)]
    except Exception:
        pass
    if not lista:
        import testar_marca_dagua as TM
        os.environ.setdefault("CIS_FOTOS_LIMPAS", r"C:\Users\Douglas\Downloads\DESAFIO IMAGENS")
        arqs = glob.glob(os.path.join(SAIDAS, "*", "entrada.*"))
        for extra in [x for x in os.environ.get("CIS_FOTOS_LIMPAS", "").split(";") if x and os.path.isdir(x)]:
            arqs = glob.glob(os.path.join(extra, "*.*")) + arqs
        lista = []
        for a in sorted(set(arqs)):
            im = cv2.imread(a) if a.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")) else None
            if im is not None and min(im.shape[:2]) >= LADO + 8:
                lista.append(a)
        os.makedirs(PASTA, exist_ok=True)
        json.dump(lista, open(ARQ_FOTOS, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        del TM
    for a in lista:
        im = cv2.imread(a)
        if im is not None and min(im.shape[:2]) >= LADO + 8:
            FOTOS.append(im)
            _NOMES_FOTOS.append(a)


def foto(rng, s=LADO):
    carregar()
    im = FOTOS[int(rng.integers(len(FOTOS)))]
    H, W = im.shape[:2]
    e = rng.uniform(s / float(min(H, W)), min(1.0, 1.8 * s / float(min(H, W))))
    im2 = cv2.resize(im, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 0.999 else im
    H, W = im2.shape[:2]
    y, x = int(rng.integers(0, max(1, H - s))), int(rng.integers(0, max(1, W - s)))
    return np.ascontiguousarray(im2[y:y + s, x:x + s])


# ------------------------------------------------------------------ desenho das marcas
def _fonte(rng, px, lista=None):
    from PIL import ImageFont
    lista = lista or FONTES
    base = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    ordem = list(rng.permutation(len(lista)))
    for i in ordem:
        a = os.path.join(base, lista[i])
        if os.path.isfile(a):
            return ImageFont.truetype(a, max(6, int(px)))
    return ImageFont.load_default()


def _texto(txt, fonte, borda=0):
    """Máscara 0..1 do texto (suavizada pela fonte), recortada justa."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = fonte.getbbox(txt)
    w, h = x1 - x0 + 8 + 2 * borda, y1 - y0 + 8 + 2 * borda
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((4 + borda - x0, 4 + borda - y0), txt, font=fonte, fill=255)
    return np.asarray(im, np.float32) / 255.0


def _girar(m, ang):
    h, w = m.shape
    R = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), ang, 1.0)
    c, s_ = abs(R[0, 0]), abs(R[0, 1])
    nw, nh = int(h * s_ + w * c) + 2, int(h * c + w * s_) + 2
    R[0, 2] += nw / 2.0 - w / 2.0
    R[1, 2] += nh / 2.0 - h / 2.0
    return cv2.warpAffine(m, R, (nw, nh), flags=cv2.INTER_LINEAR)


def _colar(m, t, cx, cy):
    """Cola t com centro em (cx, cy) (pode cortar na beira); máximo com o que já tem."""
    h, w = t.shape
    x, y = int(round(cx - w / 2.0)), int(round(cy - h / 2.0))
    H, W = m.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0:
        m[y0:y1, x0:x1] = np.maximum(m[y0:y1, x0:x1], t[y0 - y:y1 - y, x0 - x:x1 - x])
    return m


def _forma_logo(rng, r, fino=False):
    s = 2 * r + 8
    m = np.zeros((s, s), np.uint8)
    c = (s // 2, s // 2)
    t = int(rng.integers(4))
    if fino:                                       # (rodada 10) logo de traço fino: anel, dois anéis, quadrado vazado, estrela vazada
        e = int(rng.integers(1, 3))
        if t == 0:
            cv2.circle(m, c, r, 255, e, cv2.LINE_AA)
        elif t == 1:
            cv2.circle(m, c, r, 255, e, cv2.LINE_AA)
            cv2.circle(m, c, int(0.6 * r), 255, e, cv2.LINE_AA)
        elif t == 2:
            cv2.rectangle(m, (c[0] - r, c[1] - r), (c[0] + r, c[1] + r), 255, e, cv2.LINE_AA)
            cv2.line(m, (c[0] - r, c[1] + r), (c[0] + r, c[1] - r), 255, e, cv2.LINE_AA)
        else:
            pts = [(c[0] + r * np.cos(a) * (1 if i % 2 == 0 else 0.45), c[1] + r * np.sin(a) * (1 if i % 2 == 0 else 0.45))
                   for i, a in enumerate(np.linspace(-np.pi / 2, 1.5 * np.pi, 11)[:-1])]
            cv2.polylines(m, [np.int32(pts)], True, 255, e, cv2.LINE_AA)
        return m.astype(np.float32) / 255.0
    if t == 0:                                     # anel
        cv2.circle(m, c, r, 255, max(3, r // 4), cv2.LINE_AA)
    elif t == 1:                                   # círculo cheio com furo (letra vazada)
        cv2.circle(m, c, r, 255, -1, cv2.LINE_AA)
        cv2.circle(m, c, r // 2, 0, -1, cv2.LINE_AA)
    elif t == 2:                                   # câmera
        cv2.rectangle(m, (c[0] - r, c[1] - int(0.6 * r)), (c[0] + r, c[1] + int(0.7 * r)), 255, -1, cv2.LINE_AA)
        cv2.rectangle(m, (c[0] - r // 3, c[1] - int(0.9 * r)), (c[0] + r // 3, c[1] - int(0.5 * r)), 255, -1, cv2.LINE_AA)
        cv2.circle(m, (c[0], c[1] + r // 10), int(0.45 * r), 0, -1, cv2.LINE_AA)
        cv2.circle(m, (c[0], c[1] + r // 10), int(0.3 * r), 255, -1, cv2.LINE_AA)
    else:                                          # estrela
        pts = [(c[0] + r * np.cos(a) * (1 if i % 2 == 0 else 0.45), c[1] + r * np.sin(a) * (1 if i % 2 == 0 else 0.45))
               for i, a in enumerate(np.linspace(-np.pi / 2, 1.5 * np.pi, 11)[:-1])]
        cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_AA)
    return m.astype(np.float32) / 255.0


def _marca(tipo, rng, s=LADO):
    """Devolve (a forma 0..1, alfa, cor W(3), alvo do pincel (None = a marca toda), sombra 0..1 ou None)."""
    m = np.zeros((s, s), np.float32)
    sombra = None
    alvo = None
    W = np.full(3, 255.0)
    if tipo in ("banco", "cinza"):
        t = _girar(_texto(BANCO[int(rng.integers(len(BANCO)))], _fonte(rng, rng.uniform(48, 110))), rng.uniform(-32, 32))
        e = min(1.0, 0.92 * s / max(t.shape))
        if e < 1:
            t = cv2.resize(t, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
        _colar(m, t, s / 2 + rng.uniform(-0.18, 0.18) * s, s / 2 + rng.uniform(-0.2, 0.2) * s)
        al = rng.uniform(0.3, 0.6)
        if tipo == "cinza":
            W = np.full(3, float(rng.integers(150, 215))) if rng.random() < 0.5 else np.full(3, float(rng.integers(20, 70)))
            al = rng.uniform(0.35, 0.6)
    elif tipo == "logo_texto":
        r = int(rng.integers(18, 42))
        f = _forma_logo(rng, r)
        t = _texto(NOMES[int(rng.integers(len(NOMES)))], _fonte(rng, rng.uniform(26, 52)))
        h = max(f.shape[0], t.shape[0])
        bloco = np.zeros((h, f.shape[1] + 6 + t.shape[1]), np.float32)
        bloco[(h - f.shape[0]) // 2:(h - f.shape[0]) // 2 + f.shape[0], :f.shape[1]] = f
        bloco[(h - t.shape[0]) // 2:(h - t.shape[0]) // 2 + t.shape[0], f.shape[1] + 6:] = t
        if bloco.shape[1] > 0.9 * s:
            bloco = cv2.resize(bloco, None, fx=0.9 * s / bloco.shape[1], fy=0.9 * s / bloco.shape[1], interpolation=cv2.INTER_AREA)
        bh, bw = bloco.shape
        canto = int(rng.integers(5))
        cx = [bw / 2 + 14, s - bw / 2 - 14, bw / 2 + 14, s - bw / 2 - 14, s / 2][canto]
        cy = [bh / 2 + 14, bh / 2 + 14, s - bh / 2 - 14, s - bh / 2 - 14, s / 2][canto]
        _colar(m, bloco, cx, cy)
        al = rng.uniform(0.35, 0.7)
        if rng.random() < 0.3:
            W = np.full(3, float(rng.integers(190, 235)))
    elif tipo == "mosaico":
        t = _texto(BANCO[int(rng.integers(len(BANCO)))], _fonte(rng, rng.uniform(22, 44)))
        ang = rng.uniform(-35, 35)
        pad = np.zeros((2 * s, 2 * s), np.float32)
        th, tw = t.shape
        px, py = tw + int(rng.integers(24, 70)), th * 2 + int(rng.integers(16, 50))
        for k, yy in enumerate(range(0, 2 * s - th, py)):
            for xx in range((k % 2) * px // 2, 2 * s - tw, px):
                pad[yy:yy + th, xx:xx + tw] = np.maximum(pad[yy:yy + th, xx:xx + tw], t)
        R = cv2.getRotationMatrix2D((s, s), ang, 1)
        m = cv2.warpAffine(pad, R, (2 * s, 2 * s))[s // 2:s // 2 + s, s // 2:s // 2 + s].copy()
        al = rng.uniform(0.25, 0.45)
    elif tipo == "assinatura":
        t = _texto(ASSIN[int(rng.integers(len(ASSIN)))], _fonte(rng, rng.uniform(20, 40)))
        th, tw = t.shape
        canto = int(rng.integers(4))
        cx = [tw / 2 + 10, s - tw / 2 - 10][canto % 2]
        cy = [th / 2 + 10, s - th / 2 - 10][canto // 2]
        _colar(m, t, cx, cy)
        al = rng.uniform(0.55, 0.85)
        if rng.random() < 0.4:
            sombra = np.clip(cv2.GaussianBlur(np.roll(np.roll(m, 2, 0), 2, 1), (0, 0), 1.5) - m, 0, 1) * rng.uniform(0.3, 0.5)
    elif tipo == "grade_logo":                     # (rodada 10) logo + nome em grade regular (banco de fotos)
        fino = rng.random() < 0.5
        r = int(rng.integers(9, 18))
        f = _forma_logo(rng, r, fino=fino)
        t = _texto(NOMES[int(rng.integers(len(NOMES)))], _fonte(rng, rng.uniform(16, 30), FINAS if fino else None))
        h = max(f.shape[0], t.shape[0])
        bloco = np.zeros((h, f.shape[1] + 4 + t.shape[1]), np.float32)
        bloco[(h - f.shape[0]) // 2:(h - f.shape[0]) // 2 + f.shape[0], :f.shape[1]] = f
        bloco[(h - t.shape[0]) // 2:(h - t.shape[0]) // 2 + t.shape[0], f.shape[1] + 4:] = t
        ang = rng.uniform(-20, 20) if rng.random() < 0.5 else 0.0
        pad = np.zeros((2 * s, 2 * s), np.float32)
        bh, bw = bloco.shape
        px, py = bw + int(rng.integers(30, 90)), bh + int(rng.integers(30, 80))
        desl = rng.random() < 0.5                  # linhas alternadas deslocadas (tijolo) ou grade reta
        for k, yy in enumerate(range(0, 2 * s - bh, py)):
            for xx in range(((k % 2) * px // 2) if desl else 0, 2 * s - bw, px):
                pad[yy:yy + bh, xx:xx + bw] = np.maximum(pad[yy:yy + bh, xx:xx + bw], bloco)
        R_ = cv2.getRotationMatrix2D((s, s), ang, 1)
        m = cv2.warpAffine(pad, R_, (2 * s, 2 * s))[s // 2:s // 2 + s, s // 2:s // 2 + s].copy()
        al = rng.uniform(0.3, 0.55)
        if rng.random() < 0.3:
            W = np.full(3, float(rng.integers(200, 240)))
    elif tipo == "logo_fino":                      # (rodada 10) logo de traço fino + nome em letra fina
        r = int(rng.integers(12, 30))
        f = _forma_logo(rng, r, fino=True)
        t = _texto(NOMES[int(rng.integers(len(NOMES)))] if rng.random() < 0.6 else ASSIN[int(rng.integers(len(ASSIN)))],
                   _fonte(rng, rng.uniform(18, 40), FINAS))
        h = max(f.shape[0], t.shape[0])
        bloco = np.zeros((h, f.shape[1] + 6 + t.shape[1]), np.float32)
        bloco[(h - f.shape[0]) // 2:(h - f.shape[0]) // 2 + f.shape[0], :f.shape[1]] = f
        bloco[(h - t.shape[0]) // 2:(h - t.shape[0]) // 2 + t.shape[0], f.shape[1] + 6:] = t
        if bloco.shape[1] > 0.9 * s:
            bloco = cv2.resize(bloco, None, fx=0.9 * s / bloco.shape[1], fy=0.9 * s / bloco.shape[1], interpolation=cv2.INTER_AREA)
        bh, bw = bloco.shape
        canto = int(rng.integers(5))
        cx = [bw / 2 + 14, s - bw / 2 - 14, bw / 2 + 14, s - bw / 2 - 14, s / 2][canto]
        cy = [bh / 2 + 14, bh / 2 + 14, s - bh / 2 - 14, s - bh / 2 - 14, s / 2][canto]
        _colar(m, bloco, cx, cy)
        al = rng.uniform(0.45, 0.8)
        if rng.random() < 0.3:
            W = np.full(3, float(rng.integers(190, 235)))
    elif tipo == "longa":
        frase = LONGA[int(rng.integers(len(LONGA)))]
        f = _fonte(rng, rng.uniform(26, 50))
        t = _texto(("   ·   ".join([frase] * 8)), f)
        t = _girar(t, rng.uniform(-25, 25) if rng.random() < 0.6 else rng.uniform(-3, 3))
        _colar(m, t, s / 2 + rng.uniform(-0.05, 0.05) * s, s / 2 + rng.uniform(-0.3, 0.3) * s)
        if rng.random() < 0.3:                     # 2ª faixa paralela
            _colar(m, t, s / 2, s / 2 + rng.choice([-1, 1]) * rng.uniform(0.25, 0.4) * s)
        al = rng.uniform(0.3, 0.55)
    return np.clip(m, 0, 1), al, W, alvo, sombra


def cenario(sem):
    rng = np.random.default_rng(sem)
    k = sem - INI
    tipo = TIPOS[k % len(TIPOS)] if k < N_ANTES else TIPOS2[(k - N_ANTES) % len(TIPOS2)]
    J = foto(rng)
    s = J.shape[0]
    forma, al, W, _, sombra = _marca(tipo, rng, s)
    if tipo == "longa" and rng.random() < 0.3:     # força variando de leve ao longo da faixa
        forma = forma * np.linspace(rng.uniform(0.75, 1.0), rng.uniform(0.75, 1.0), s, dtype=np.float32)[None, :]
    Jf = J.astype(np.float32)
    for _ in range(6):                             # visibilidade mínima: reforça até a marca aparecer
        a = forma * al
        I = Jf.copy()
        if sombra is not None:
            I = (1 - sombra[..., None]) * I
        I = a[..., None] * W + (1 - a[..., None]) * I
        forte = a > 0.5 * al
        vis = float(np.abs(I - Jf).max(2)[forte].mean()) if forte.any() else 0.0
        if vis >= VIS_MIN or al >= 0.85:
            break
        al = min(0.85, al * 1.25)
    I = np.clip(I, 0, 255).astype(np.uint8)
    if rng.random() < 0.3:
        I = cv2.imdecode(cv2.imencode(".jpg", I, [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(82, 95))])[1], cv2.IMREAD_COLOR)
    aa = np.maximum(forma * al, sombra if sombra is not None else 0)
    verdade = (aa > 0.03).astype(np.uint8) * 255
    return tipo, J, I, verdade, rng, dict(alfa=float(al), W=[float(v) for v in W], vis=round(vis, 1))


def montar(sem):
    """Igual ao _montar da prova antiga: pincel folgado por cima (mosaico: uma cópia só), escanear e achar o carimbo."""
    tipo, J, I, verdade, rng, extra = cenario(sem)
    if not verdade.any():
        return None
    alvo = verdade
    if tipo in ("mosaico", "grade_logo"):
        n, lab, st, cen = cv2.connectedComponentsWithStats(cv2.dilate(verdade, MD._ker(8)))
        if n > 2:
            # a cópia inteira mais perto do centro (a pessoa pincela uma que dá para ver toda)
            dist = [np.hypot(cen[k][0] - LADO / 2, cen[k][1] - LADO / 2) - 0.002 * st[k, cv2.CC_STAT_AREA] for k in range(1, n)]
            k = 1 + int(np.argmin(dist))
            alvo = ((lab == k) * 255).astype(np.uint8) & verdade
    pincel = cv2.dilate(alvo, MD._ker(int(rng.integers(4, 12))))
    esc = MD.escanear(I, pincel)
    M = esc["mascara"]
    if not M.any():
        M = pincel.copy()
    import carimbo as CB
    try:
        ac = CB.achar(I, pincel)
        if ac.get("erro"):
            ac = None
    except Exception:
        ac = None
    area = cv2.dilate(alvo if tipo not in ("mosaico", "grade_logo") else verdade, MD._ker(2))
    return dict(tipo=tipo, J=J, I=I, M=M, ac=ac, area=area, verdade=verdade, pincel=pincel, extra=extra)


def sem_modelo():
    """A prova não usa modelo de IA baixado: o restaurador tem o LaMa opcional (torch + big-lama.pt); aqui ele fica
    desligado, para a nota medir só o código próprio do CIS (numpy/OpenCV)."""
    import restaurador as RS
    RS.lama_disponivel = lambda: None
    RS._lama_carregar = lambda: None
    if "lama" in RS.MOTORES:
        RS.MOTORES = [m for m in RS.MOTORES if m != "lama"]


def tirar(c):
    """O jeito do app: carimbo achado -> tira pelo carimbo; senão os motores do restaurador; depois o livro de receitas."""
    import carimbo as CB
    import receitas_marca as RM
    import restaurador as RS
    sem_modelo()
    if c["ac"] is not None:
        Ja, inf = CB.tirar(c["I"], c["ac"])
        ta = np.where(inf.pop("mascara") > 0, RS.RECUP, 0).astype(np.uint8)
        atual = "carimbo" if not inf.get("camada_cor") else "carimbo+cor"
    else:
        Ja, rel, cands = RS.restaurar(c["I"], c["M"])
        ta = cands[rel["escolhido"]][1] if rel.get("escolhido") in cands else np.zeros(c["M"].shape, np.uint8)
        atual = rel.get("escolhido") or "nada"
    m = RM.melhorar(c["I"], c["M"], carimbo=c["ac"], base=(Ja, ta, atual))
    if m is not None and m.get("ganhou"):
        return m["J"], m["receita"]
    return Ja, atual


def _ini():
    try:
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    except Exception:
        pass
    carregar()


def um(sem):
    import regua_doug_marca as RD
    import testar_receitas_marca as TRM
    c = montar(sem)
    if c is None:
        return None
    t = time.time()
    R, via = tirar(c)
    v, nota, mot, f = RD.julgar(c["I"], R, c["J"])
    os.environ["CIS_REGUA_OLHO"] = "1"
    return dict(sem=sem, tipo=c["tipo"], via=via, veredito=v, nota=nota, olho=TRM._boa_olho(R, c["J"], c["area"]),
                seg=round(time.time() - t, 2), vis=c["extra"]["vis"], f=f)


def resumo(rows, titulo=""):
    from collections import Counter
    print("== %s · %d cenários" % (titulo, len(rows)))
    print("%-11s %4s %8s %5s %5s %5s | %7s" % ("tipo", "n", "R.DOUG", "apr", "rev", "rep", "olho"))
    tab = {}
    for tp in TIPOS2 + ["TODOS"]:
        rr = [r for r in rows if tp == "TODOS" or r["tipo"] == tp]
        if not rr:
            continue
        c = Counter(r["veredito"] for r in rr)
        tab[tp] = dict(n=len(rr), nota=float(np.mean([r["nota"] for r in rr])), aprovado=c["aprovado"], revisar=c["revisar"],
                       reprovado=c["reprovado"], olho=float(np.mean([r["olho"] for r in rr])))
        print("%-11s %4d %7.1f%% %5d %5d %5d | %6.1f%%" % (tp, len(rr), 100 * tab[tp]["nota"], c["aprovado"], c["revisar"], c["reprovado"],
                                                       100 * tab[tp]["olho"]), flush=True)
    return tab


def validar(n=N, nproc=2, inicio=INI):
    from multiprocessing import Pool
    with Pool(max(1, nproc), initializer=_ini) as p:
        rows = [r for r in p.imap_unordered(um, range(inicio, inicio + n), chunksize=1) if r]
    rows.sort(key=lambda r: r["sem"])
    return resumo(rows, "prova comum %d-%d" % (inicio, inicio + n - 1)), rows


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "validar":
        n = int(a[1]) if len(a) > 1 and a[1].isdigit() else N
        nproc = int(a[a.index("--proc") + 1]) if "--proc" in a else 2
        tab, rows = validar(n, nproc)
        if "--json" in a:
            json.dump(dict(tabela=tab, casos=rows), open(a[a.index("--json") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    else:
        print(__doc__)
