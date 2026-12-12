"""Pincel mágico "sumir objeto" (11/11, douglas).

Funciona como o preenchimento inteligente do Photoshop: o douglas pinta por cima de um objeto e o lugar é refeito
com a textura de VERDADE da vizinhança (nuvem continua nuvem, estrela continua céu). Não é borrar.

Método (preenchimento por exemplos em várias escalas, tipo PatchMatch / Wexler):
  1. recorta a região em volta do buraco;
  2. começa numa escala bem pequena (o buraco vira poucos pixels) e chuta as cores pelo entorno;
  3. em cada escala, cada pedacinho 7×7 do buraco procura o pedacinho mais parecido FORA do buraco
     (propagação + busca aleatória) e depois cada pixel vira a média dos pedacinhos que o cobrem;
  4. sobe de escala levando os "achados" junto, até a resolução cheia; a emenda é suavizada na borda.
"""
import hashlib
import json
import os

import cv2
import numpy as np

PATCH = 7


def mascara_dos_tracos(el, W, H):
    """Máscara (uint8 0/255) dos traços do pincel, em pixels W×H. Raio do pincel é fração da largura."""
    m = np.zeros((H, W), np.uint8)
    r = max(1, int(round(float(el.get("raio") or 0.012) * W)))
    for t in el.get("tracos") or []:
        P = np.array([[p[0] * W, p[1] * H] for p in t], np.int32)
        if len(P) == 1:
            cv2.circle(m, tuple(int(v) for v in P[0]), r, 255, -1)
        else:
            cv2.polylines(m, [P], False, 255, 2 * r, cv2.LINE_AA)
            for p in (P[0], P[-1]):
                cv2.circle(m, tuple(int(v) for v in p), r, 255, -1)
    return (m > 127).astype(np.uint8) * 255


def ids_cobertos(els, W, H):
    """ids das esferas/planetas que o pincel mágico (objeto inteiro) apaga: no site eles não podem voltar."""
    ids = []
    for e in els:
        if e.get("tipo") != "sumir" or not e.get("tracos") or e.get("inteiro") is False:
            continue
        m = mascara_dos_tracos(e, W, H) > 0
        objetos_inteiros(els, m, W, H, ids)
    return ids


def objetos_inteiros(els, m, W, H, ids=None):
    """Esfera/planeta marcado que a pincelada cobriu em boa parte (30% ou o centro): some o disco inteiro (com a borda de luz)."""
    m = m.copy()
    yy, xx = np.mgrid[0:H, 0:W]
    for q in els:
        if q.get("tipo") not in ("esfera", "planeta", "estrela") or q.get("cx") is None or q.get("ignorar"):
            continue
        cx, cy, r = q["cx"] * W, q["cy"] * H, max(2.0, q["r"] * W)
        x0, x1, y0, y1 = int(max(0, cx - r * 1.2)), int(min(W, cx + r * 1.2 + 1)), int(max(0, cy - r * 1.2)), int(min(H, cy + r * 1.2 + 1))
        if x1 <= x0 or y1 <= y0:
            continue
        d = np.hypot(xx[y0:y1, x0:x1] - cx, yy[y0:y1, x0:x1] - cy)
        disco = d <= r
        if not disco.any():
            continue
        cob = (m[y0:y1, x0:x1] & disco).sum() / float(disco.sum())
        centro = m[int(min(H - 1, max(0, cy))), int(min(W - 1, max(0, cx)))]
        if cob >= 0.30 or centro:
            m[y0:y1, x0:x1] |= d <= r * 1.12
            if ids is not None and q.get("id"):
                ids.append(q["id"])
    return m


def completar_objeto(img, m, rpx):
    """(11/11, Douglas: "passar por cima de um objeto e ele sumir completamente") a pincelada passou por cima de um
    objeto: acha o objeto INTEIRO em volta dela (GrabCut só na vizinhança) e junta à máscara. Se o que achou for
    grande demais (vazou para o fundo), fica só a pincelada."""
    m = m.astype(bool)
    ys, xs = np.nonzero(m)
    if not len(xs):
        return m
    H, W = m.shape
    pad = int(rpx * 3) + 6
    x0, x1, y0, y1 = max(0, xs.min() - pad), min(W, xs.max() + pad + 1), max(0, ys.min() - pad), min(H, ys.max() + pad + 1)
    sub, mm = img[y0:y1, x0:x1], m[y0:y1, x0:x1]
    k = int(max(3, rpx * 2)) | 1
    perto = cv2.dilate(mm.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))) > 0
    gc = np.full(mm.shape, cv2.GC_BGD, np.uint8)
    gc[perto] = cv2.GC_PR_BGD
    gc[mm] = cv2.GC_PR_FGD
    try:
        bg, fg_ = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(sub, gc, None, bg, fg_, 4, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return m
    fg = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)) & perto
    n, lab = cv2.connectedComponents(fg.astype(np.uint8), connectivity=8)
    junta = np.zeros_like(fg)
    for i in range(1, n):
        c = lab == i
        if (c & mm).sum() > 0.25 * c.sum() or (c & mm).sum() > 0.5 * mm.sum():
            junta |= c
    extra = junta & ~mm
    if extra.sum() > 3.0 * mm.sum():
        return m
    junta = cv2.morphologyEx(junta.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    junta = cv2.dilate(junta.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0
    out = m.copy()
    out[y0:y1, x0:x1] |= junta & perto
    return out


def _custo(Ip, ty, tx, sy, sx, D):
    """SSD dos pedacinhos (alvo em ty,tx / fonte em sy,sx). Ip tem borda de r pixels."""
    dy, dx = D
    A = Ip[ty[:, None] + dy[None, :], tx[:, None] + dx[None, :]]
    B = Ip[sy[:, None] + dy[None, :], sx[:, None] + dx[None, :]]
    return ((A - B) ** 2).sum(axis=(1, 2))


def _votar(I, buraco, ty, tx, sy, sx, c, D, r, Ip):
    """cada pixel do buraco = média (com peso pela semelhança) dos pedacinhos que o cobrem"""
    h, w = buraco.shape
    dentro = buraco[ty, tx]
    sig = float(np.percentile(c[dentro] if dentro.any() else c, 30)) + 1.0   # escala pelos pedacinhos DO buraco (os de fora têm custo ~0)
    wt = np.maximum(1.0 / (1.0 + (c / sig) ** 2), 1e-4).astype(np.float32)   # sem underflow (exp zerava e deixava quadrados pretos)
    acc = np.zeros((h + 2 * r, w + 2 * r, 3), np.float32); ws = np.zeros((h + 2 * r, w + 2 * r), np.float32)
    for dy, dx in zip(*D):
        Y, X = ty + dy, tx + dx
        np.add.at(acc, (Y, X), Ip[sy + dy, sx + dx] * wt[:, None])
        np.add.at(ws, (Y, X), wt)
    novo = acc[r:-r, r:-r] / np.maximum(ws[r:-r, r:-r, None], 1e-6)
    return np.where(buraco[:, :, None] & (ws[r:-r, r:-r, None] > 0), novo, I).astype(np.float32)


def _nivel(I, buraco, ny, nx, rng, iters, votar_antes=False):
    """EM numa escala: atualiza os achados (ny,nx: fonte de cada alvo) e refaz as cores do buraco."""
    h, w = buraco.shape
    r = PATCH // 2
    g = np.arange(-r, r + 1)
    D = (np.repeat(g, PATCH) + r, np.tile(g, PATCH) + r)    # deslocamentos já com a borda somada
    alvo = cv2.dilate(buraco.astype(np.uint8), np.ones((PATCH, PATCH), np.uint8)) > 0
    ty, tx = np.nonzero(alvo)
    fonte_ok = cv2.erode((~buraco).astype(np.uint8), np.ones((PATCH, PATCH), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
    sy_ok, sx_ok = np.nonzero(fonte_ok)
    if not len(sy_ok) or not len(ty):
        return I, ny, nx
    # achados inválidos (sem fonte boa) recebem uma fonte sorteada
    ruim = ~fonte_ok[np.clip(ny[ty, tx], 0, h - 1), np.clip(nx[ty, tx], 0, w - 1)]
    if ruim.any():
        k = rng.integers(len(sy_ok), size=int(ruim.sum()))
        ny[ty[ruim], tx[ruim]] = sy_ok[k]; nx[ty[ruim], tx[ruim]] = sx_ok[k]
    if votar_antes:   # escala nova: refaz o buraco com os pixels desta escala (não com a imagem menor esticada/borrada)
        Ip = cv2.copyMakeBorder(I, r, r, r, r, cv2.BORDER_REFLECT)
        sy0, sx0 = ny[ty, tx], nx[ty, tx]
        I = _votar(I, buraco, ty, tx, sy0, sx0, _custo(Ip, ty, tx, sy0, sx0, D), D, r, Ip)
    for _ in range(iters):
        Ip = cv2.copyMakeBorder(I, r, r, r, r, cv2.BORDER_REFLECT)
        sy, sx = ny[ty, tx], nx[ty, tx]
        c = _custo(Ip, ty, tx, sy, sx, D)
        for passo in range(2):
            # propagação: o vizinho achou um bom lugar → eu provavelmente estou ao lado dele
            for (oy, ox) in ((0, -1), (-1, 0), (0, 1), (1, 0)) if passo == 0 else ((0, 1), (1, 0), (0, -1), (-1, 0)):
                vy, vx = np.clip(ty + oy, 0, h - 1), np.clip(tx + ox, 0, w - 1)
                cy, cx = ny[vy, vx] - oy, nx[vy, vx] - ox
                ok = (cy >= 0) & (cy < h) & (cx >= 0) & (cx < w)
                ok[ok] = fonte_ok[cy[ok], cx[ok]]
                if not ok.any():
                    continue
                cc = np.full(len(ty), np.inf, np.float32)
                cc[ok] = _custo(Ip, ty[ok], tx[ok], cy[ok], cx[ok], D)
                m = cc < c
                sy[m], sx[m], c[m] = cy[m], cx[m], cc[m]
                ny[ty, tx], nx[ty, tx] = sy, sx
            # busca aleatória em raios cada vez menores
            R = max(h, w)
            while R >= 1:
                cy = np.clip(sy + rng.integers(-R, R + 1, size=len(sy)), 0, h - 1)
                cx = np.clip(sx + rng.integers(-R, R + 1, size=len(sx)), 0, w - 1)
                ok = fonte_ok[cy, cx]
                if ok.any():
                    cc = np.full(len(ty), np.inf, np.float32)
                    cc[ok] = _custo(Ip, ty[ok], tx[ok], cy[ok], cx[ok], D)
                    m = cc < c
                    sy[m], sx[m], c[m] = cy[m], cx[m], cc[m]
                R //= 2
            ny[ty, tx], nx[ty, tx] = sy, sx
        I = _votar(I, buraco, ty, tx, sy, sx, c, D, r, Ip)
    return I, ny, nx


def harmonizar(orig, I, bc, tam):
    """(11/11 22:31, Douglas: "ficou um buraco mais escuro; pegou só de cima para baixo") acerta a luz/cor de BAIXA
    frequência do preenchimento: o brilho dentro do buraco passa a ser a transição suave entre TODOS os lados
    (cima↔baixo, esquerda↔direita), como uma membrana esticada na borda; a textura fina do preenchimento continua."""
    h, w = bc.shape
    f = max(1.0, tam / 64.0)
    ws, hs = max(8, int(w / f)), max(8, int(h / f))
    o_s = cv2.resize(np.clip(orig, 0, 255).astype(np.uint8), (ws, hs), interpolation=cv2.INTER_AREA)
    b_s = cv2.resize(bc.astype(np.uint8), (ws, hs), interpolation=cv2.INTER_AREA) > 0
    b_s = cv2.dilate(b_s.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2)
    memb = cv2.inpaint(o_s, b_s * 255, max(3, int(tam / f / 3)), cv2.INPAINT_TELEA).astype(np.float32)
    sig = max(1.5, tam / f / 6.0)
    memb = cv2.GaussianBlur(memb, (0, 0), sig)
    I_s = cv2.GaussianBlur(cv2.resize(I, (ws, hs), interpolation=cv2.INTER_AREA), (0, 0), sig)
    corr = cv2.resize(memb - I_s, (w, h), interpolation=cv2.INTER_LINEAR)
    peso = cv2.GaussianBlur(bc.astype(np.float32), (0, 0), max(1.0, tam / 25.0))[:, :, None]
    peso = np.clip(peso * 1.6, 0, 1)
    return np.where(bc[:, :, None], np.clip(I + corr * peso, 0, 255), I)


def preencher(img, buraco, semente=7):
    """Refaz os pixels de `buraco` (bool) com a textura do entorno. Devolve uma cópia de img."""
    buraco = buraco.astype(bool)
    if not buraco.any():
        return img.copy()
    rng = np.random.default_rng(semente)
    H, W = buraco.shape
    ys, xs = np.nonzero(buraco)
    tam = max(ys.max() - ys.min(), xs.max() - xs.min()) + 1
    mg = int(max(40, tam * 1.2))
    y0, y1, x0, x1 = max(0, ys.min() - mg), min(H, ys.max() + mg + 1), max(0, xs.min() - mg), min(W, xs.max() + mg + 1)
    crop = img[y0:y1, x0:x1].astype(np.float32)
    bc = buraco[y0:y1, x0:x1]
    # pirâmide: na escala menor o buraco tem ~12 px
    niveis = [(crop, bc)]
    while True:
        c_, b_ = niveis[-1]
        bys, bxs = np.nonzero(b_)
        if not len(bys) or max(np.ptp(bys), np.ptp(bxs)) < 12 or min(c_.shape[:2]) < 40:
            break
        c2 = cv2.pyrDown(c_)
        b2 = cv2.resize(b_.astype(np.uint8), (c2.shape[1], c2.shape[0]), interpolation=cv2.INTER_AREA) > 0
        niveis.append((c2, b2))
    # chute inicial na escala menor: espalha as cores da borda para dentro
    c_, b_ = niveis[-1]
    I = cv2.inpaint(np.clip(c_, 0, 255).astype(np.uint8), b_.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA).astype(np.float32)
    h, w = b_.shape
    ny = np.tile(np.arange(h)[:, None], (1, w)).astype(np.int64); nx = np.tile(np.arange(w)[None, :], (h, 1)).astype(np.int64)
    ny[b_] = -1   # força sorteio dentro do buraco
    for k in range(len(niveis) - 1, -1, -1):
        c_, b_ = niveis[k]
        if k != len(niveis) - 1:
            h, w = b_.shape
            I = cv2.resize(I, (w, h), interpolation=cv2.INTER_LINEAR)
            I = np.where(b_[:, :, None], I, c_)
            yy, xx = np.mgrid[0:h, 0:w]
            py, px = np.clip(yy // 2, 0, ny.shape[0] - 1), np.clip(xx // 2, 0, ny.shape[1] - 1)
            ny = np.clip(ny[py, px] * 2 + (yy % 2), 0, h - 1); nx = np.clip(nx[py, px] * 2 + (xx % 2), 0, w - 1)
        else:
            I = np.where(b_[:, :, None], I, c_)
        I, ny, nx = _nivel(I, b_, ny, nx, rng, iters=6 if k == len(niveis) - 1 else 4, votar_antes=k != len(niveis) - 1)
    # na escala cheia: cada pixel recebe o pixel de verdade do achado dele (textura nítida, sem média borrada);
    # mistura 70/30 com a votação para não ficar "carimbado"
    hy, hx = np.nonzero(bc)
    sy, sx = ny[hy, hx], nx[hy, hx]
    ok = ~bc[sy, sx]
    I[hy[ok], hx[ok]] = crop[sy[ok], sx[ok]] * 0.7 + I[hy[ok], hx[ok]] * 0.3
    I = harmonizar(crop, I, bc, tam)
    out = img.copy()
    # emenda macia: 2 px de transição na borda do buraco
    a = cv2.GaussianBlur(cv2.dilate(bc.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2)[:, :, None]
    a = np.maximum(a, bc[:, :, None].astype(np.float32))
    out[y0:y1, x0:x1] = np.clip(I * a + img[y0:y1, x0:x1].astype(np.float32) * (1 - a), 0, 255).astype(np.uint8)
    return out


def aplicar(els, img, pasta):
    """Aplica todos os pincéis "sumir" na imagem (resolução cheia). Guarda em cache: só refaz se os traços mudarem."""
    sumir = [e for e in els if e.get("tipo") == "sumir" and (e.get("tracos") or [])]
    if not sumir:
        return img
    H, W = img.shape[:2]
    chave = hashlib.md5(json.dumps([[e.get("tracos"), e.get("raio"), e.get("inteiro", True)] for e in sumir], sort_keys=True).encode()
                        + b"linhas-v2" + str(img.shape).encode() + hashlib.md5(img[::7, ::7].tobytes()).digest()).hexdigest()[:16]
    cache = os.path.join(pasta, "assets", "sumir_%s.png" % chave)
    if os.path.exists(cache):
        c = cv2.imread(cache)
        if c is not None and c.shape == img.shape:
            return c
    out = img.copy()
    for e in sumir:
        m = mascara_dos_tracos(e, W, H) > 0
        if e.get("inteiro", True):
            m = objetos_inteiros(els, m, W, H)
            if float(e.get("raio") or 0.012) * W >= 4:      # pincel fininho (detalhe) apaga só o que pintou
                m = completar_objeto(img, m, float(e.get("raio") or 0.012) * W)
        # cada pedaço separado é refeito sozinho (mais rápido e não mistura lugares)
        n, lab = cv2.connectedComponents(m.astype(np.uint8), connectivity=8)
        for i in range(1, n):
            b = lab == i
            novo = preencher(out, b, semente=7 + i)
            out, _ = continuar_linhas(out, novo, b)      # linha que atravessa a área apagada continua do outro lado
    for f in os.listdir(os.path.join(pasta, "assets")):
        if f.startswith("sumir_") and f.endswith(".png"):
            try:
                os.remove(os.path.join(pasta, "assets", f))
            except OSError:
                pass
    cv2.imwrite(cache, out)
    return out


# ---------------------------------------------------------------- (11/11 22:42, Douglas) linha que JÁ existe na imagem
def amostrar_caminho(c, W, H, K=24):
    """Pontos (px) do percurso como o site desenha: Bézier por trecho, nó sem alça = tangente automática."""
    pts = [(float(a) * W, float(b) * H) for a, b in c.get("pontos") or []]
    n = len(pts)
    if n < 2:
        return np.zeros((0, 2), np.float32)
    fech = bool(c.get("fechado")) and n >= 3
    AL = c.get("alcas") or []
    g = lambda k: pts[k % n] if fech else pts[max(0, min(n - 1, k))]
    ix = lambda k: k % n if fech else max(0, min(n - 1, k))

    def alca(k):
        a = AL[ix(k)] if ix(k) < len(AL) else None
        if a and a.get("o") is not None:
            return (a["o"][0] * W, a["o"][1] * H), (a["i"][0] * W, a["i"][1] * H)
        p, q = g(k + 1), g(k - 1)
        d = ((p[0] - q[0]) / 6, (p[1] - q[1]) / 6)
        return d, (-d[0], -d[1])
    out = []
    for i in range(n if fech else n - 1):
        P0, P3 = g(i), g(i + 1)
        o, e = alca(i)[0], alca(i + 1)[1]
        P1, P2 = (P0[0] + o[0], P0[1] + o[1]), (P3[0] + e[0], P3[1] + e[1])
        for j in range(K):
            t = j / K; u = 1 - t
            out.append((u ** 3 * P0[0] + 3 * u * u * t * P1[0] + 3 * u * t * t * P2[0] + t ** 3 * P3[0],
                        u ** 3 * P0[1] + 3 * u * u * t * P1[1] + 3 * u * t * t * P2[1] + t ** 3 * P3[1]))
    out.append(pts[0] if fech else pts[-1])
    return np.array(out, np.float32)


def mascara_linha(c, W, H, larg):
    m = np.zeros((H, W), np.uint8)
    P = amostrar_caminho(c, W, H)
    if len(P) >= 2:
        cv2.polylines(m, [np.round(P).astype(np.int32)], bool(c.get("fechado")), 255, max(1, int(round(larg))), cv2.LINE_AA)
    return m > 100


def apagar_em_pedacos(img, m, lado=72):
    """Buraco comprido e fino (uma linha): refeito em pedaços pequenos, um depois do outro (rápido e sem borrar)."""
    out = img.copy()
    H, W = m.shape
    for y in range(0, H, lado):
        for x in range(0, W, lado):
            b = np.zeros_like(m)
            b[y:y + lado, x:x + lado] = m[y:y + lado, x:x + lado]
            if b.sum() >= 3:
                out = preencher(out, b, semente=7 + x + y)
    return out


def protecao(els, W, H):
    """Onde a linha velha NÃO pode ser apagada: em cima de textos, logo, botões, esferas e outros objetos marcados
    (a linha some só no fundo; o desenho em volta fica intacto)."""
    m = np.zeros((H, W), np.uint8)
    for q in els or []:
        t = q.get("tipo")
        if q.get("ignorar") or t in (None, "percurso", "sumir", "vento", "painel", "area", "info", "trajetoria", "orbita", "nuvem", "nuvem_gerada", "galaxia", "nitido", "efeito"):
            continue
        if q.get("cx") is not None and t in ("esfera", "planeta", "estrela"):
            cv2.circle(m, (int(q["cx"] * W), int(q["cy"] * H)), int(q["r"] * W * 1.08) + 1, 255, -1)
        elif q.get("caixa"):
            x, y, w, h = q["caixa"]
            cv2.rectangle(m, (int(x * W) - 1, int(y * H) - 1), (int((x + w) * W) + 1, int((y + h) * H) + 1), 255, -1)
    return m > 0


def linha_da_imagem(img, pasta, caminhos, els=None):
    """Para cada percurso com linha_img 'usar' ou 'substituir': apaga a linha da imagem (pincel mágico automático)
    e, no 'usar', guarda a linha de verdade numa camada (PNG, só o que é linha: alfa pela diferença) que o site mostra
    só por onde a bolinha passa. Devolve (imagem sem as linhas, {id_percurso: arquivo})."""
    sel = [c for c in caminhos if c.get("linha_img") in ("usar", "substituir")]
    if not sel:
        return img, {}
    H, W = img.shape[:2]
    chave = hashlib.md5(json.dumps([[c.get("pontos"), c.get("alcas"), c.get("fechado"), c.get("linha_img"), c.get("linha_larg")] for c in sel]
                                   + [[q.get("id"), q.get("caixa"), q.get("ignorar")] for q in (els or []) if q.get("tipo") not in ("percurso", "sumir")]
                                   + ["v3"], sort_keys=True, default=str).encode() + hashlib.md5(img[::7, ::7].tobytes()).digest()).hexdigest()[:16]
    os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)
    cache = os.path.join(pasta, "assets", "semlinha_%s.png" % chave)
    arqs = {c["id"]: "assets/linha_%s_%s.png" % (c["id"], chave[:8]) for c in sel if c.get("linha_img") == "usar"}
    if os.path.exists(cache) and all(os.path.exists(os.path.join(pasta, a)) for a in arqs.values()):
        im = cv2.imread(cache)
        if im is not None and im.shape == img.shape:
            return im, arqs
    out = img.copy()
    prot = protecao(els, W, H)
    # dentro de um objeto marcado só fica protegido o que é FORMA de verdade (letra, esfera, ícone: claro e grosso);
    # a linha é fina e some numa "abertura" morfológica, então ela pode ser tirada mesmo ali
    V = img.max(axis=2).astype(np.float32)
    claro = (V > cv2.GaussianBlur(V, (0, 0), 15) + 18).astype(np.uint8)
    k = max(5, int(round(W / 1672.0 * 7))) | 1
    grosso = cv2.morphologyEx(claro, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    grosso = cv2.dilate(grosso, np.ones((5, 5), np.uint8)) > 0
    prot &= grosso
    for c in sel:
        larg = float(c.get("linha_larg") or 8) * W / 1672.0
        m = mascara_linha(c, W, H, larg) & ~prot
        if not m.any():
            continue
        antes = out.copy()
        out = apagar_em_pedacos(out, m)
        if c["id"] in arqs:
            dif = np.abs(antes.astype(np.int16) - out.astype(np.int16)).max(axis=2).astype(np.float32)
            a = np.clip((dif - 6) / 40.0, 0, 1) * cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
            png = np.dstack([antes, (a * 255).astype(np.uint8)])
            cv2.imwrite(os.path.join(pasta, arqs[c["id"]]), png)
    for f in os.listdir(os.path.join(pasta, "assets")):
        if (f.startswith("semlinha_") or f.startswith("linha_")) and f.endswith(".png") and f != os.path.basename(cache) and ("assets/" + f) not in arqs.values():
            try:
                os.remove(os.path.join(pasta, "assets", f))
            except OSError:
                pass
    cv2.imwrite(cache, out)
    return out, arqs


# ------------------------------------------------------------------ (12/11, Douglas) linha que atravessa o buraco continua
def _pontas_de_linha(img, buraco, faixa=16):
    """Linhas finas (claras ou escuras) que chegam na borda do buraco: ponto de entrada, direção (para dentro), cor, largura."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    th = np.maximum(cv2.morphologyEx(g, cv2.MORPH_TOPHAT, k), cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, k)).astype(np.float32)
    b8 = buraco.astype(np.uint8)
    perto = cv2.dilate(b8, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * faixa + 1, 2 * faixa + 1))) > 0
    anel = perto & ~buraco
    if not anel.any():
        return []
    lim = max(18.0, float(np.percentile(th[anel], 90)))
    L = ((th > lim) & anel).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(L, connectivity=8)
    borda = (cv2.dilate(b8, np.ones((3, 3), np.uint8)) > 0) & ~buraco
    dist = cv2.distanceTransform(1 - b8, cv2.DIST_L2, 3)
    out = []
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 6:
            continue
        m = lab == i
        if not (m & borda).any() and dist[m].min() > 2.5:
            continue                                    # não encosta no buraco
        ys, xs = np.nonzero(m)
        P = np.stack([xs, ys], 1).astype(np.float32)
        c = P.mean(0)
        U, S, Vt = np.linalg.svd(P - c, full_matrices=False)
        if len(S) < 2 or S[0] < 1.8 * max(S[1], 1e-3):
            continue                                    # mancha, não linha
        d = Vt[0]
        j = int(np.argmin(dist[ys, xs]))
        if np.dot(P[j] - c, d) < 0:
            d = -d                                      # aponta para dentro do buraco
        proj = (P - c) @ d
        ent = c + d * float(proj.max())                 # ponta no MEIO da linha (não na beirada borrada)
        comp = float(np.ptp(proj)) + 1
        # largura e cor pelo miolo: só os pixels mais fortes (a beirada anti-serrilhada engorda e desbota)
        forte = th[ys, xs] >= np.percentile(th[ys, xs], 50)
        larg = max(1.0, float(forte.sum()) / comp)
        cor = np.median(img[ys[forte], xs[forte]].reshape(int(forte.sum()), -1), 0)
        out.append(dict(p=ent, d=d / (np.linalg.norm(d) + 1e-9), larg=larg, cor=cor, comp=comp))
    return out


def continuar_linhas(antes, depois, buraco, ang_max=35.0):
    """Liga as pontas que se olham através do buraco com uma curva suave (cor e largura da linha) por cima do preenchimento."""
    pontas = _pontas_de_linha(antes, buraco)
    if len(pontas) < 2:
        return depois, 0
    cmin = np.cos(np.radians(ang_max))
    pares = []
    for i in range(len(pontas)):
        for j in range(i + 1, len(pontas)):
            a, b = pontas[i], pontas[j]
            v = b["p"] - a["p"]; Ln = float(np.linalg.norm(v))
            if Ln < 3:
                continue
            u = v / Ln
            s1, s2 = float(np.dot(a["d"], u)), float(np.dot(b["d"], -u))
            if s1 < cmin or s2 < cmin:
                continue
            dc = float(np.abs(a["cor"] - b["cor"]).mean()) / 255.0
            dl = abs(a["larg"] - b["larg"]) / max(a["larg"], b["larg"])
            pares.append((s1 + s2 - 2 * dc - dl, i, j, Ln))
    pares.sort(reverse=True)
    usados, n = set(), 0
    lay = depois.astype(np.float32).copy()
    alfa = np.zeros(buraco.shape, np.float32)
    for sc, i, j, Ln in pares:
        if i in usados or j in usados or sc < 2 * cmin - 0.6:
            continue
        usados |= {i, j}
        a, b = pontas[i], pontas[j]
        p0, p3 = a["p"], b["p"]; p1, p2 = p0 + a["d"] * Ln / 3, p3 + b["d"] * Ln / 3
        t = np.linspace(0, 1, max(8, int(Ln / 2)))[:, None]
        cur = ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + (t ** 3) * p3
        m = np.zeros(buraco.shape, np.uint8)
        lw = max(1, int(round((a["larg"] + b["larg"]) / 2)))
        cv2.polylines(m, [np.round(cur).astype(np.int32)], False, 255, lw, cv2.LINE_AA)
        mf = m.astype(np.float32) / 255.0
        cor = ((a["cor"] + b["cor"]) / 2).astype(np.float32)
        lay = lay * (1 - mf[:, :, None]) + cor[None, None, :] * mf[:, :, None] if lay.ndim == 3 else lay * (1 - mf) + cor[0] * mf
        alfa = np.maximum(alfa, mf)
        n += 1
    if not n:
        return depois, 0
    dentro = cv2.GaussianBlur(cv2.dilate(buraco.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 0.8)
    w = (alfa * dentro)[:, :, None] if depois.ndim == 3 else alfa * dentro
    return np.clip(lay * w + depois.astype(np.float32) * (1 - w), 0, 255).astype(np.uint8), n


def segunda_passada(els, fundo, escala=1.0):
    """(12/11, Douglas) depois de tirar as esferas: o pincel mágico passa de novo no fundo já limpo (a textura que ele
    copia agora não tem mais halo nem esfera), e continua as linhas que atravessam a área apagada."""
    sumir = [e for e in els if e.get("tipo") == "sumir" and (e.get("tracos") or [])]
    if not sumir:
        return fundo, 0
    H, W = fundo.shape[:2]
    out, ligadas = fundo.copy(), 0
    for e in sumir:
        m = mascara_dos_tracos(e, W, H) > 0
        if e.get("inteiro", True):
            m = objetos_inteiros(els, m, W, H)
        n, lab = cv2.connectedComponents(m.astype(np.uint8), connectivity=8)
        for i in range(1, n):
            b = lab == i
            novo = preencher(out, b, semente=17 + i)
            novo, k = continuar_linhas(out, novo, b)
            # (17/11, doug: a 2ª passada do pincel engrossava a linha da órbita) só fica se o lugar ficar mais
            # parecido com o entorno do que estava (só fica o que sobe)
            if _nota_mancha(novo, b) <= _nota_mancha(out, b) + 0.3:
                out, ligadas = novo, ligadas + k
    return out, ligadas


def _nota_mancha(img, b):
    """quanto a área b destoa do entorno (cor média e textura): menor = mais parecida com a vizinhança."""
    if not b.any():
        return 0.0
    k = max(5, int(np.sqrt(b.sum()) * 0.6) | 1)
    anel = (cv2.dilate(b.astype(np.uint8), np.ones((k, k), np.uint8)) > 0) & ~b
    if anel.sum() < 4:
        return 0.0
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    d, r = lab[b], lab[anel]
    return float(np.linalg.norm(d.mean(0) - r.mean(0)) + 0.5 * abs(float(d.std(0).mean()) - float(r.std(0).mean())))
