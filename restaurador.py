# -*- coding: utf-8 -*-
"""MOTOR DE RESTAURAÇÃO ADAPTATIVO (12/11, Douglas): vários motores concorrem na mesma marca, um AUDITOR mede cada
resultado sem conhecer a resposta, e um SELETOR que aprende escolhe o melhor.

Ordem de confiança (o que o mapa de confiança mostra):
  verde    RECUPERADO   pixel da foto de verdade, tirado de baixo da camada pela conta  J = (I - a·W) / (1 - a)
  amarelo  ESTIMADO     a cor saiu da conta, mas foi corrigida pelo entorno (separação de frequências / a alto)
  vermelho INVENTADO    não sobrou nada da foto ali: preenchido com vizinhos, clonagem ou rede neural

Motores:
  camada        tira a camada semitransparente (só funciona se a marca não é 100% opaca)
  frequencias   tom/iluminação do entorno + textura fina recuperada da camada (separação de frequências)
  particulas    cor dos vizinhos + textura em espelho copiada de fora da borda
  telea / ns    inpainting clássico do OpenCV (Telea, Navier-Stokes): suave, borra textura
  clonagem      carimbo + pincel de recuperação: copia o trecho mais parecido da própria foto e casa a luz (seamlessClone)
  lama          rede LaMa (opcional: precisa de torch + modelos/big-lama.pt; aparece sozinho se estiver instalado)
  varias_fotos  na galeria: pixels reais de outras fotos com o mesmo cenário (alinhadas)

Aprendizado: o seletor é um vizinho-mais-próximo (kNN) sobre as medidas do auditor + o tipo de problema.
  - Treina sozinho no laboratório sintético (testar_marca_dagua.py --treinar): sabe a nota verdadeira de cada motor.
  - Cada vez que a pessoa escolhe o melhor resultado (👍) ou recusa (👎), a experiência vai para
    aprendizado/marca_experiencias.jsonl e pesa 5× mais que um exemplo sintético. Nada é apagado.
Regras fixas (não dependem do aprendizado): nunca muda pixel fora da área autorizada; área protegida pela pessoa
não é tocada; se a marca passa por cima de um rosto, motor que inventa pixels fica para revisão, não é aplicado sozinho.
"""
import json
import os
import time

import cv2
import numpy as np

import marca_dagua as MD

RAIZ = os.path.dirname(os.path.abspath(__file__))
APR = os.path.join(RAIZ, "aprendizado")
ARQ_SINT = os.path.join(APR, "marca_seletor.npz")
ARQ_EXP = os.path.join(APR, "marca_experiencias.jsonl")
ARQ_REGRAS = os.path.join(APR, "marca_regras.json")
ARQ_REGISTRO = os.path.join(APR, "marca_aprendizado.md")
MOTORES = ["camada", "frequencias", "particulas", "telea", "ns", "clonagem", "lama", "varias_fotos", "tons", "grupos", "consenso"]
RECUP, ESTIM, INVENT = 1, 2, 3
CORES_CONF = {RECUP: (90, 200, 60), ESTIM: (40, 200, 240), INVENT: (60, 60, 230)}


# ------------------------------------------------------------------ motores
def _camada(img, M, ctx):
    r = MD._uma_camada(img, M, ctx.get("cor"))
    if r is None:
        return None
    J, info = r
    perd = info.pop("_perd")
    ctx["info_camada"] = info
    s = info["opacidade"]
    tipo = np.zeros(M.shape, np.uint8)
    area = cv2.dilate(M, MD._ker(MD.CONF["borda_px"])) > 0
    tipo[area] = RECUP if s < 0.6 else ESTIM
    tipo[perd > 0] = INVENT
    return J, tipo


def _frequencias(img, M, ctx):
    r = ctx.get("_cam") or _camada(img, M, ctx)
    if r is None:
        return None
    J = r[0].astype(np.float32)
    buraco = cv2.dilate(M, MD._ker(2))
    suave = cv2.inpaint(img, buraco, 5, cv2.INPAINT_TELEA).astype(np.float32)
    sg = 2.5
    out = cv2.GaussianBlur(suave, (0, 0), sg) + (J - cv2.GaussianBlur(J, (0, 0), sg))
    sel = buraco > 0
    res = img.copy()
    res[sel] = np.clip(out[sel], 0, 255).astype(np.uint8)
    tipo = np.where(sel, ESTIM, 0).astype(np.uint8)
    return res, tipo


def _particulas(img, M, ctx):
    b = cv2.dilate(M, MD._ker(2))
    return MD.preencher(img, b), np.where(b > 0, INVENT, 0).astype(np.uint8)


def _telea(img, M, ctx):
    b = cv2.dilate(M, MD._ker(2))
    return cv2.inpaint(img, b, 4, cv2.INPAINT_TELEA), np.where(b > 0, INVENT, 0).astype(np.uint8)


def _ns(img, M, ctx):
    b = cv2.dilate(M, MD._ker(2))
    return cv2.inpaint(img, b, 4, cv2.INPAINT_NS), np.where(b > 0, INVENT, 0).astype(np.uint8)


def _clonagem(img, M, ctx):
    """Carimbo de clonagem + pincel de recuperação: acha o trecho da foto cujo ENTORNO mais parece o entorno da marca
    e copia o miolo dele, casando a iluminação (seamlessClone = mesma ideia do pincel de recuperação)."""
    H, W = M.shape
    b = cv2.dilate(M, MD._ker(2))
    ys, xs = np.nonzero(b)
    if not len(ys):
        return None
    pad = 6
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + 1 + pad)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + 1 + pad)
    h, w = y1 - y0, x1 - x0
    if h * 2 >= H and w * 2 >= W:
        return None
    alvo = img[y0:y1, x0:x1]
    anel = ((b[y0:y1, x0:x1] == 0) * 255).astype(np.uint8)
    esc = min(1.0, 400.0 / max(H, W))
    pe = lambda a, interp=cv2.INTER_AREA: cv2.resize(a, None, fx=esc, fy=esc, interpolation=interp) if esc < 1 else a
    img_p, alvo_p, anel_p = pe(img), pe(alvo), pe(anel, cv2.INTER_NEAREST)
    if min(alvo_p.shape[:2]) < 4 or anel_p.max() == 0:
        return None
    R = cv2.matchTemplate(img_p.astype(np.float32), alvo_p.astype(np.float32), cv2.TM_SQDIFF,
                          mask=cv2.merge([anel_p] * 3).astype(np.float32) / 255.0)
    # proibido pegar a própria marca (nem encostar nela)
    py0, px0 = int(y0 * esc), int(x0 * esc)
    hh, ww = alvo_p.shape[:2]
    R[max(0, py0 - hh):py0 + hh, max(0, px0 - ww):px0 + ww] = np.inf
    marcado = cv2.dilate(pe(b, cv2.INTER_NEAREST), MD._ker(1))
    if marcado.any():
        ocup = cv2.filter2D((marcado > 0).astype(np.float32), -1, np.ones((hh, ww), np.float32), anchor=(0, 0),
                            borderType=cv2.BORDER_CONSTANT)[:R.shape[0], :R.shape[1]]
        R[ocup > 0] = np.inf
    R = np.nan_to_num(R, nan=np.inf, posinf=np.inf)
    _, _, p, _ = cv2.minMaxLoc(R)
    if not np.isfinite(R[p[1], p[0]]):
        return None
    sy, sx = int(p[1] / esc), int(p[0] / esc)
    sy, sx = min(max(0, sy), H - h), min(max(0, sx), W - w)
    fonte = img[sy:sy + h, sx:sx + w]
    m = b[y0:y1, x0:x1]
    try:
        cen = (x0 + w // 2, y0 + h // 2)
        mm = m.copy(); mm[0, :] = mm[-1, :] = 0; mm[:, 0] = mm[:, -1] = 0
        if not mm.any():
            return None
        out = cv2.seamlessClone(fonte, img, mm, cen, cv2.NORMAL_CLONE)
    except cv2.error:
        out = img.copy()
        out[y0:y1, x0:x1][m > 0] = fonte[m > 0]
    res = img.copy()
    res[b > 0] = out[b > 0]
    return res, np.where(b > 0, INVENT, 0).astype(np.uint8)


_LAMA = None


LAMA_SHA256 = "344c77bbcb158f17dd143070d1e789f38a66c04202311ae3a258ef66667a9ea9"


def _juntar_partes(arq):
    """O modelo LaMa (205 MB) chega em pedaços de 24 MB (big-lama.pt.parte00..08): junta uma vez e confere."""
    import glob
    import hashlib
    partes = sorted(glob.glob(arq + ".parte*"))
    if os.path.isfile(arq) or not partes:
        return
    h = hashlib.sha256()
    with open(arq + ".tmp", "wb") as fh:
        for p in partes:
            b = open(p, "rb").read()
            h.update(b)
            fh.write(b)
    if h.hexdigest() == LAMA_SHA256:
        os.replace(arq + ".tmp", arq)
        for p in partes:            # pedaços já juntos e conferidos (cópia do mesmo arquivo)
            try:
                os.remove(p)
            except OSError:
                pass
    else:
        os.remove(arq + ".tmp")
        print("LaMa: pedaços incompletos, faltando algum big-lama.pt.parteNN")


def lama_presente():
    """Rápido: só diz se o LaMa existe (arquivo ou pedaços) e se o torch está instalado, sem carregar nada."""
    import importlib.util
    arq = os.path.join(RAIZ, "modelos", "big-lama.pt")
    tem = os.path.isfile(arq) or bool(__import__("glob").glob(arq + ".parte*"))
    return tem and importlib.util.find_spec("torch") is not None


def lama_preaquecer():
    """Carrega o LaMa numa linha separada, para a primeira remoção não travar."""
    import threading
    if lama_presente():
        threading.Thread(target=lama_disponivel, daemon=True).start()


import threading as _th
_LAMA_TRAVA = _th.Lock()


def lama_trocar_dispositivo():
    """(12/11) mudou a preferência CUDA/CPU: o LaMa é recarregado no próximo uso."""
    global _LAMA
    with _LAMA_TRAVA:
        _LAMA = None


def lama_disponivel():
    global _LAMA
    with _LAMA_TRAVA:
        return _lama_carregar()


def _lama_carregar():
    global _LAMA
    if _LAMA is None:
        _LAMA = False
        arq = os.path.join(RAIZ, "modelos", "big-lama.pt")
        _juntar_partes(arq)
        if os.path.isfile(arq):
            try:
                import torch
                import dispositivo as DEV
                dev = DEV.torch_device()        # (12/11) placa de vídeo se tiver e você preferir; senão processador
                try:
                    _LAMA = torch.jit.load(arq, map_location=dev).eval()
                except Exception:
                    if dev == "cpu":
                        raise
                    _LAMA = torch.jit.load(arq, map_location="cpu").eval()     # CUDA falhou: cai para o processador
            except Exception:
                _LAMA = False
    return _LAMA or None


def _lama(img, M, ctx):
    net = lama_disponivel()
    if net is None:
        return None
    import torch
    b = cv2.dilate(M, MD._ker(3))
    ys, xs = np.nonzero(b)
    H, W = M.shape
    pad = 48
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + 1 + pad)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + 1 + pad)
    crop = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)
    mc = b[y0:y1, x0:x1]
    h, w = mc.shape
    ph, pw = (8 - h % 8) % 8, (8 - w % 8) % 8
    crop = np.pad(crop, ((0, ph), (0, pw), (0, 0)), mode="reflect")
    mc2 = np.pad(mc, ((0, ph), (0, pw)), mode="reflect")
    dev = next(net.parameters()).device if hasattr(net, "parameters") else "cpu"
    t_im = torch.from_numpy(crop).permute(2, 0, 1)[None].float().div(255).to(dev)
    t_m = torch.from_numpy((mc2 > 0).astype(np.float32))[None, None].to(dev)
    with torch.no_grad():
        o = net(t_im, t_m)[0].permute(1, 2, 0).cpu().numpy()
    o = np.clip(o * (255 if o.max() <= 1.5 else 1), 0, 255).astype(np.uint8)[:h, :w]
    res = img.copy()
    reg = res[y0:y1, x0:x1]
    reg[mc > 0] = cv2.cvtColor(o, cv2.COLOR_RGB2BGR)[mc > 0]
    return res, np.where(b > 0, INVENT, 0).astype(np.uint8)


def _varias_fotos(img, M, ctx):
    """Pixels REAIS de outras fotos do mesmo cenário (mesmo tamanho, entorno da marca quase igual, alinhadas por
    deslocamento): onde a outra foto não tem marca, o pixel dela entra (com a luz corrigida pelo entorno)."""
    outras = ctx.get("outras") or []
    b = cv2.dilate(M, MD._ker(2))
    ys, xs = np.nonzero(b)
    if not outras or not len(ys):
        return None
    H, W = M.shape
    pad = 16
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + 1 + pad)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + 1 + pad)
    anel = ((cv2.dilate(M, MD._ker(8)) > 0) & (b == 0))[y0:y1, x0:x1]
    if anel.sum() < 30:
        return None
    alvo = img[y0:y1, x0:x1].astype(np.float32)
    res = img.astype(np.float32).copy()
    falta = b[y0:y1, x0:x1] > 0
    usou = np.zeros_like(falta)
    for o in outras:
        if o.shape != img.shape:
            continue
        # alinhamento: procura o deslocamento (até 24 px) em que o entorno da marca bate
        oy0, oy1, ox0, ox1 = max(0, y0 - 24), min(H, y1 + 24), max(0, x0 - 24), min(W, x1 + 24)
        jan = o[oy0:oy1, ox0:ox1].astype(np.float32)
        if jan.shape[0] < alvo.shape[0] or jan.shape[1] < alvo.shape[1]:
            continue
        R = cv2.matchTemplate(jan, alvo, cv2.TM_CCORR_NORMED, mask=np.repeat(anel[..., None], 3, 2).astype(np.float32))
        # NaN e infinito não representam alinhamento válido.
        R = np.where(np.isfinite(R), R, -np.inf).astype(np.float32)
        if not np.isfinite(R).any():
            continue
        _, v, _, q = cv2.minMaxLoc(R)
        sy, sx = oy0 + q[1], ox0 + q[0]
        cand = o[sy:sy + (y1 - y0), sx:sx + (x1 - x0)].astype(np.float32)
        if cand.shape != alvo.shape:
            continue
        a1, a2 = alvo[anel], cand[anel]
        c = np.corrcoef(a1.mean(1), a2.mean(1))[0, 1] if a1.std() > 1 and a2.std() > 1 else 0
        if not np.isfinite(c) or c < 0.92:
            continue                      # outro cenário: não serve
        # onde a outra foto também tem marca não pode usar: ela tem a mesma marca no mesmo lugar? confere pelo resíduo
        cor = np.median(a1 - a2, axis=0)
        corrigido = np.clip(cand + cor, 0, 255)
        dif = np.abs(corrigido - alvo).mean(2)
        erro_anel = float(np.percentile(dif[anel], 90))
        # Correlação alta sozinha não prova correspondência: exigir também
        # erro fotométrico baixo no entorno, depois de compensar a iluminação.
        if erro_anel > 12.0:
            continue
        # A mesma imagem contaminada com brilho diferente não é referência limpa.
        limpo = dif > max(2.0, erro_anel * 2.0)
        pega = falta & ~usou & limpo
        if not pega.any():
            continue
        reg = res[y0:y1, x0:x1]
        reg[pega] = corrigido[pega]
        usou |= pega
    if not usou.any():
        return None
    resto = (falta & ~usou)
    out = np.clip(res, 0, 255).astype(np.uint8)
    tipo = np.zeros(M.shape, np.uint8)
    tipo[y0:y1, x0:x1][usou] = RECUP
    if resto.any():
        bur = np.zeros(M.shape, np.uint8); bur[y0:y1, x0:x1][resto] = 255
        out = MD.preencher(out, bur)
        tipo[bur > 0] = INVENT
    return out, tipo



def _tons(img, M, ctx):
    """Tons de cinza → cores do entorno (escala inversa de tons). Onde a marca é forte, a cor que sobra debaixo dela
    é quase só cinza (a marca 'lavou' a cor) e tirar a camada amplifica o ruído. Então: o claro/escuro (L) vem da
    camada tirada; a cor (a, b do Lab) vem da camada onde a marca é fraca e das cores vizinhas onde ela é forte,
    mais a variação fina que a própria foto ainda mostra."""
    r = ctx.get("_cam") or _camada(img, M, ctx)
    if r is None:
        return None
    J, tipo = r
    info = ctx.get("info_camada") or {}
    s = float(info.get("opacidade", 0.5))
    b = cv2.dilate(M, MD._ker(2))
    m = cv2.GaussianBlur((M > 0).astype(np.float32), (0, 0), 1.0) * s
    w = np.clip((m - 0.15) / 0.45, 0, 1)[..., None]         # 0 = confia na camada, 1 = usa o entorno
    Lj = cv2.cvtColor(J, cv2.COLOR_BGR2LAB).astype(np.float32)
    viz = cv2.cvtColor(cv2.inpaint(img, b, 5, cv2.INPAINT_TELEA), cv2.COLOR_BGR2LAB).astype(np.float32)
    # escala inversa: a cor do entorno, com a mesma variação relativa que o claro/escuro mostra (cor acompanha tom)
    dL = Lj[..., :1] - cv2.GaussianBlur(Lj[..., :1], (0, 0), 2.0)[..., None]
    k = 0.15
    ab = (1 - w) * Lj[..., 1:] + w * (viz[..., 1:] + k * dL)
    out = np.concatenate([Lj[..., :1], ab], 2)
    out = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    res = img.copy()
    res[b > 0] = out[b > 0]
    t2 = tipo.copy()
    t2[(w[..., 0] > 0.5) & (b > 0)] = ESTIM
    return res, t2


def _grupos(img, M, ctx, patch=4, busca=40, k=6):
    """Varredura de grupos de pixels: em volta de cada ponto do buraco pega o grupo conhecido (janela 9×9),
    procura na vizinhança os grupos mais parecidos (mesmo padrão, mesma direção) e estima o miolo pela média
    pesada pela semelhança dos k melhores (estatística das massas de pixels próximas). Vai da borda para dentro."""
    H, W = M.shape
    b = cv2.dilate(M, MD._ker(2))
    if (b > 0).sum() > 120000:
        return None
    I = img.astype(np.float32).copy()
    falta = (b > 0).astype(np.uint8)
    conhecido = 1 - falta
    p = patch
    P = cv2.copyMakeBorder(I, p, p, p, p, cv2.BORDER_REFLECT)
    K = cv2.copyMakeBorder(conhecido, p, p, p, p, cv2.BORDER_CONSTANT, value=0)
    tipo = np.where(b > 0, INVENT, 0).astype(np.uint8)
    for _ in range(200):
        if not falta.any():
            break
        borda = (falta > 0) & (cv2.dilate(conhecido, np.ones((3, 3), np.uint8)) > 0)
        ys, xs = np.nonzero(borda)
        if not len(ys):
            break
        # um a cada 2 pixels de borda nesta volta (o vizinho é preenchido pelo bloco 3×3 do vencedor)
        sel = ((ys + xs) % 2 == 0) | (len(ys) < 50)
        for y, x in zip(ys[sel], xs[sel]):
            if K[y + p, x + p]:
                continue
            tpl = P[y:y + 2 * p + 1, x:x + 2 * p + 1]
            msk = K[y:y + 2 * p + 1, x:x + 2 * p + 1].astype(np.float32)
            if msk.sum() < 6:
                continue
            y0, y1 = max(0, y - busca), min(H, y + busca + 1)
            x0, x1 = max(0, x - busca), min(W, x + busca + 1)
            area = P[y0:y1 + 2 * p, x0:x1 + 2 * p]
            ka = K[y0:y1 + 2 * p, x0:x1 + 2 * p].astype(np.float32)
            R = cv2.matchTemplate(area, tpl, cv2.TM_SQDIFF, mask=cv2.merge([msk] * 3))
            # grupo candidato tem que estar inteiro conhecido no centro
            cheio = cv2.matchTemplate(ka, np.ones((3, 3), np.float32), cv2.TM_CCORR)
            cheio = cheio[p - 1:p - 1 + R.shape[0], p - 1:p - 1 + R.shape[1]] if cheio.shape[0] >= R.shape[0] + 2 * p - 2 else None
            Rv = R.copy()
            if cheio is not None and cheio.shape == R.shape:
                Rv[cheio < 8.5] = np.inf
            Rv = np.nan_to_num(Rv, nan=np.inf)
            fl = Rv.ravel()
            if not np.isfinite(fl).any():
                continue
            idx = np.argpartition(fl, min(k, len(fl) - 1))[:k]
            idx = idx[np.isfinite(fl[idx])]
            d = fl[idx] / max(1.0, msk.sum())
            h = max(25.0, float(np.median(d)))
            wt = np.exp(-d / h)
            cy, cx = np.unravel_index(idx, R.shape)
            bloco = np.zeros((3, 3, 3), np.float32)
            for wi, yy, xx in zip(wt, cy, cx):
                bloco += wi * P[y0 + yy + p - 1:y0 + yy + p + 2, x0 + xx + p - 1:x0 + xx + p + 2]
            bloco /= wt.sum()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and falta[yy, xx]:
                        I[yy, xx] = bloco[dy + 1, dx + 1]
                        P[yy + p, xx + p] = bloco[dy + 1, dx + 1]
                        K[yy + p, xx + p] = 1
                        falta[yy, xx] = 0
                        conhecido[yy, xx] = 1
    if falta.any():
        I = cv2.inpaint(np.clip(I, 0, 255).astype(np.uint8), falta * 255, 3, cv2.INPAINT_TELEA).astype(np.float32)
    return np.clip(I, 0, 255).astype(np.uint8), tipo


# Limite dos elementos da pilha por bloco. Não é limite de RAM do processo.
_CONSENSO_ELEMENTOS = 1_000_000


def consenso(cands, notas, pesos_extra=None, elegiveis=None):
    """Mediana pesada por pixel, com a mesma ordenação do motor original.
    Processa blocos de linhas para limitar as alocações temporárias de ordenação.
    """
    # Chamadas antigas mantêm o filtro histórico; no pipeline a elegibilidade
    # é explícita, pois uma nota heurística negativa pode ser perfeitamente válida.
    ks = [k for k in cands if k != "consenso" and k in notas and np.isfinite(notas[k])
          and (k in elegiveis if elegiveis is not None else notas[k] > -1)]
    if len(ks) < 3:
        return None
    # Não iniciar a composição se algum candidato tiver dimensão ou tipo inválido.
    primeiro, mapa = cands[ks[0]]
    if primeiro.ndim != 3 or primeiro.shape[2] != 3 or not primeiro.size:
        return None
    forma = primeiro.shape
    for k in ks:
        imagem, tipos = cands[k]
        if imagem.shape != forma or imagem.dtype != np.uint8 or tipos.shape != forma[:2] or tipos.dtype != np.uint8:
            return None
    v = np.array([notas[k] for k in ks], np.float32)
    w = np.exp((v - v.max()) / 2.0)
    if pesos_extra:
        w *= np.array([pesos_extra.get(k, 0.5) for k in ks], np.float32)
    if not np.isfinite(w).all() or (w < 0).any() or w.sum() <= 0:
        return None
    w /= w.sum()
    h, largura, canais = cands[ks[0]][0].shape
    med = np.empty((h, largura, canais), np.uint8)
    tipo = np.zeros((h, largura), np.uint8)
    linhas = max(1, _CONSENSO_ELEMENTOS // max(1, len(ks)*largura*canais))
    for y in range(0, h, linhas):
        sl = slice(y, min(h, y + linhas))
        S = np.stack([cands[k][0][sl].astype(np.float32) for k in ks])
        o = np.argsort(S, 0)
        Ss = np.take_along_axis(S, o, 0)
        Ws = w[o]
        cum = np.cumsum(Ws, 0)
        i = (cum < 0.5).sum(0, keepdims=True)
        bloco = np.take_along_axis(Ss, np.minimum(i, len(ks)-1), 0)[0]
        med[sl] = np.clip(bloco, 0, 255).astype(np.uint8)
        for k in ks:
            np.maximum(tipo[sl], cands[k][1][sl], out=tipo[sl])
    return med, tipo

FUNCS = dict(varias_fotos=_varias_fotos, camada=_camada, frequencias=_frequencias, particulas=_particulas, telea=_telea, ns=_ns,
             clonagem=_clonagem, lama=_lama, tons=_tons, grupos=_grupos)


# ------------------------------------------------------------------ auditor (não conhece a resposta)
def _hp(L, s=1.5):
    return L - cv2.GaussianBlur(L, (0, 0), s)


def contexto(img, M):
    """Medidas do problema (iguais para todos os motores)."""
    I = img.astype(np.float32)
    L = I.mean(2)
    area = cv2.dilate(M, MD._ker(2)) > 0
    anel = (cv2.dilate(M, MD._ker(7)) > 0) & ~area
    a, W, B = MD._mapa_a(img, (area * 255).astype(np.uint8))
    s_vista = float(np.percentile(a[M > 0], 90)) if (M > 0).any() else 0
    per = cv2.findContours(M, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]
    perim = sum(len(c) for c in per) + 1
    traco = 2.0 * (M > 0).sum() / perim
    tex = float(np.std(_hp(L)[anel])) if anel.any() else 0
    plano = float(np.std(L[anel])) if anel.any() else 0
    n = cv2.connectedComponents(M)[0] - 1
    return np.array([s_vista, float(np.mean(W)) / 255, traco, tex, plano, np.log1p((M > 0).sum()), np.log1p(n)], np.float32)


def auditar(img, cand, M):
    """Medidas do resultado: fantasma da marca que sobrou, degrau na borda, textura e tom comparados ao entorno."""
    L0 = img.astype(np.float32).mean(2)
    L = cand.astype(np.float32).mean(2)
    area = cv2.dilate(M, MD._ker(2)) > 0
    anel = (cv2.dilate(M, MD._ker(7)) > 0) & ~area
    m = cv2.GaussianBlur((M > 0).astype(np.float32), (0, 0), 0.7)
    h = _hp(L, 2.0)
    mz = m[area] - m[area].mean()
    fant = float((h[area] * mz).sum() / (np.sqrt((mz * mz).sum() * (h[area] ** 2).sum()) + 1e-6))
    faixa = (cv2.dilate(M, MD._ker(2)) > 0) & (cv2.erode(M, MD._ker(1)) == 0)
    deg = MD._degrau(cand.astype(np.float32), m, faixa)
    t_in = float(np.std(_hp(L)[area])) + 0.5
    t_out = float(np.std(_hp(L0)[anel])) + 0.5 if anel.any() else t_in
    tom = abs(float(L[area].mean()) - float(L0[anel].mean())) / (float(L0[anel].std()) + 4) if anel.any() else 0
    bd = (cv2.dilate(area.astype(np.uint8), MD._ker(1)) > 0) & ~(cv2.erode(area.astype(np.uint8), MD._ker(1)) > 0)
    g = np.abs(cv2.Laplacian(L, cv2.CV_32F))
    cost = float(g[bd].mean() / (g[anel].mean() + 1)) if anel.any() and bd.any() else 1
    return np.array([fant, abs(deg) / 10, np.log(t_in / t_out), tom, cost], np.float32)


# ------------------------------------------------------------------ seletor que aprende
class Seletor:
    def __init__(self):
        self.X = {k: [] for k in MOTORES}
        self.y = {k: [] for k in MOTORES}
        self.w = {k: [] for k in MOTORES}
        self.amostras_invalidas = 0
        if os.path.isfile(ARQ_SINT):
            try:
                with np.load(ARQ_SINT, allow_pickle=False) as d:
                    for k in MOTORES:
                        if "X_" + k not in d:
                            continue
                        try:
                            X, y = d["X_" + k], d["y_" + k]
                            if X.ndim != 2 or y.ndim != 1 or len(X) != len(y):
                                raise ValueError("amostras e notas incompatíveis")
                            self.X[k].extend(X)
                            self.y[k].extend(y)
                            self.w[k].extend([1.0] * len(y))
                        except (ValueError, KeyError, TypeError, OSError):
                            self.amostras_invalidas += 1
            except (ValueError, OSError, EOFError):
                self.amostras_invalidas += 1
        if os.path.isfile(ARQ_EXP):
            for ln in open(ARQ_EXP, encoding="utf-8"):
                try:
                    e = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(e, dict) or not isinstance(e.get("medidas"), dict):
                    self.amostras_invalidas += 1
                    continue
                recusados = e.get("recusados") or []
                if not isinstance(recusados, (tuple, list)):
                    self.amostras_invalidas += 1
                    continue
                for k, x in e["medidas"].items():
                    if k in self.X:
                        bom = k == e.get("escolhido")
                        ruim = k in recusados
                        # 👍 = bom, 👎 = ruim, sem marcar = médio (pesa menos: a pessoa nem olhou direito)
                        nota = 40.0 if bom else 12.0 if ruim else 24.0
                        self.X[k].append(x); self.y[k].append(nota); self.w[k].append(5.0 if (bom or ruim) else 1.5)
        self._prep()

    def _prep(self):
        self.A = {}
        # Sete medidas de contexto + cinco do auditor. Filtrar somente em
        # memória: o acervo persistido permanece intacto.
        for k in MOTORES:
            X, y, w = [], [], []
            for xi, yi, wi in zip(self.X[k], self.y[k], self.w[k]):
                try:
                    with np.errstate(over="ignore", invalid="ignore"):
                        xi = np.asarray(xi, dtype=np.float32)
                        yi, wi = float(yi), float(wi)
                    if (xi.shape != (12,) or not np.isfinite(xi).all()
                            or not np.isfinite(yi) or not np.isfinite(wi) or wi <= 0
                            or np.max(np.abs(xi)) > 1e12 or abs(yi) > 1e12 or wi > 1e12):
                        raise ValueError("amostra inválida")
                except (TypeError, ValueError, OverflowError):
                    self.amostras_invalidas = getattr(self, "amostras_invalidas", 0) + 1
                    continue
                X.append(xi); y.append(yi); w.append(wi)
            self.X[k], self.y[k], self.w[k] = X, y, w
        tudo = [x for k in MOTORES for x in self.X[k]]
        if not tudo:
            self.mu, self.sd = None, None
            return
        T = np.array(tudo, np.float32)
        self.mu, self.sd = T.mean(0), T.std(0) + 1e-3
        for k in MOTORES:
            if self.X[k]:
                self.A[k] = ((np.array(self.X[k], np.float32) - self.mu) / self.sd, np.array(self.y[k], np.float32),
                             np.array(self.w[k], np.float32))

    def nota(self, k, x, viz=15):
        """Nota prevista (≈ PSNR na área da marca) do motor k para este problema; None se não sabe."""
        if k not in self.A:
            return None
        X, y, w = self.A[k]
        try:
            x = np.asarray(x, dtype=np.float32)
            if x.shape != (12,) or not np.isfinite(x).all() or viz < 1:
                return None
            with np.errstate(over="ignore", invalid="ignore"):
                d = (((x - self.mu) / self.sd - X) ** 2).sum(1)
            i = np.argsort(d)[:viz]
            i = i[np.isfinite(d[i])]
            pe = w[i] / (1.0 + d[i])
            soma = pe.sum()
            if not np.isfinite(soma) or soma <= 0:
                return None
            nota = float((y[i] * pe).sum() / soma)
            return nota if np.isfinite(nota) else None
        except (ValueError, TypeError, OverflowError):
            return None

    @property
    def treinado(self):
        return bool(self.A)


_SEL = None


def seletor(recarregar=False):
    global _SEL
    if _SEL is None or recarregar:
        _SEL = Seletor()
    return _SEL


def _nota_sem_treino(aud, ctx_v, k):
    """Antes de qualquer treino: regra simples (menos fantasma, menos degrau, textura parecida com o entorno)."""
    fant, deg, tex, tom, cost = aud
    base = 30 - 25 * abs(fant) - 6 * deg - 4 * abs(tex) - 3 * tom - 2 * abs(cost - 1)
    if k == "camada" and ctx_v[0] > 0.8:
        base -= 5
    return base


# ------------------------------------------------------------------ regras fixas
_ROSTO = None


def rostos(img):
    """Rostos (só se modelos/face_yunet.onnx existir; sem ele, a pessoa marca a área protegida à mão)."""
    global _ROSTO
    arq = os.path.join(RAIZ, "modelos", "face_yunet.onnx")
    if _ROSTO is None:
        _ROSTO = False
        if os.path.isfile(arq) and os.path.getsize(arq) > 10000 and hasattr(cv2, "FaceDetectorYN"):
            try:
                _ROSTO = cv2.FaceDetectorYN.create(arq, "", (320, 320), 0.7)
            except cv2.error:
                _ROSTO = False
    if not _ROSTO:
        return []
    H, W = img.shape[:2]
    _ROSTO.setInputSize((W, H))
    _, f = _ROSTO.detect(img)
    return [] if f is None else [tuple(int(v) for v in r[:4]) for r in f]


# ------------------------------------------------------------------ fluxo
def restaurar(img, M, cor=None, proteger=None, motores=None, devolver_todos=True, outras=None):
    """Roda todos os motores, audita, escolhe. Devolve (resultado, relatório, candidatos)."""
    t = time.time()
    M = M.copy()
    if proteger is not None and proteger.any():
        M[proteger > 0] = 0
    if not M.any():
        return img.copy(), dict(escolhido=None, motivo="nada marcado"), {}
    autorizado = cv2.dilate(M, MD._ker(4)) > 0
    if proteger is not None:
        autorizado &= proteger == 0
    ctx = dict(cor=cor, outras=outras)
    cv = contexto(img, M)
    sel = seletor()
    receita = receita_para(cv)
    trava = _Com(receita)
    cands, notas, medidas = {}, {}, {}
    elegiveis = set()
    diagnostico = {}
    with trava:
        for k in (motores or MOTORES):
            if k == "consenso":
                continue
            try:
                r = FUNCS[k](img, M, ctx)
            except Exception as ex:          # um motor que falha não derruba os outros
                print("motor", k, "falhou:", ex)
                r = None
            if r is None:
                continue
            if not isinstance(r, (tuple, list)) or len(r) != 2:
                diagnostico[k] = "resultado inválido"
                continue
            J, tipo = r
            if (not isinstance(J, np.ndarray) or J.shape != img.shape or J.dtype != np.uint8
                    or not isinstance(tipo, np.ndarray) or tipo.shape != M.shape or tipo.dtype != np.uint8):
                diagnostico[k] = "dimensões ou tipos incompatíveis"
                continue
            if k == "camada":
                ctx["_cam"] = r
            J = np.where(autorizado[..., None], J, img)       # regra: nada muda fora da área autorizada
            tipo = np.where(autorizado, tipo, 0).astype(np.uint8)
            aud = auditar(img, J, M)
            x = np.concatenate([cv, aud])
            medidas[k] = [float(v) for v in x]
            n = sel.nota(k, x) if sel.treinado else _nota_sem_treino(aud, cv, k)
            if n is not None and np.isfinite(n):
                notas[k] = round(float(n), 2)
                elegiveis.add(k)
            else:
                notas[k] = -1.0
                diagnostico[k] = "sem nota válida"
            cands[k] = (J, tipo)
    if not cands:
        return img.copy(), dict(escolhido=None, motivo="nenhum motor conseguiu", diagnostico_motores=diagnostico), {}
    if "consenso" in (motores or MOTORES):
        try:
            r = consenso(cands, notas, pesos_pessoa(), elegiveis=elegiveis)
        except MemoryError:
            print("consenso: memória insuficiente; candidatos individuais preservados")
            r = None
        diagnostico["consenso"] = "gerado" if r is not None else ("menos de três notas válidas" if len(elegiveis) < 3 else "indisponível")
        if r is not None:
            J, tipo = r
            J = np.where(autorizado[..., None], J, img)
            tipo = np.where(autorizado, tipo, 0).astype(np.uint8)
            aud = auditar(img, J, M)
            x = np.concatenate([cv, aud])
            medidas["consenso"] = [float(v) for v in x]
            n = sel.nota("consenso", x) if sel.treinado else _nota_sem_treino(aud, cv, "consenso")
            if n is not None and np.isfinite(n):
                notas["consenso"] = round(float(n), 2)
                elegiveis.add("consenso")
            else:
                notas["consenso"] = -1.0
            cands["consenso"] = (J, tipo)
    if "varias_fotos" in cands:
        # pixel real de outra foto vale mais que qualquer estimativa, se cobriu quase tudo
        tv = cands["varias_fotos"][1]
        # Mede cobertura da região solicitada, não a fração dos pixels
        # que o próprio motor resolveu declarar. Uma pequena ilha não é
        # evidência de recuperação de toda a área.
        rec = ((tv == RECUP) & (M > 0)).sum() / max(1, (M > 0).sum())
        outros = [v for k, v in notas.items() if k != "varias_fotos" and k in elegiveis]
        if "varias_fotos" in elegiveis:
            notas["varias_fotos"] = round(float(max(outros) + 1) if rec > 0.7 and outros else min(outros or [0]) - 1, 2)
    ordem = sorted(notas, key=lambda k: (k not in elegiveis, -notas[k]))
    if not elegiveis:
        return img.copy(), dict(escolhido=None, motivo="nenhum motor com nota válida",
                                ordem=ordem, notas=notas, diagnostico_motores=diagnostico,
                                revisar=["nenhum candidato pôde ser avaliado"]), (cands if devolver_todos else {})
    escolhido = ordem[0]
    revisar = []
    rs = rostos(img)
    if rs:
        for (x, y, w, h) in rs:
            if M[y:y + h, x:x + w].any():
                revisar.append("a marca passa por cima de um rosto")
                break
        if revisar:
            # rosto: prefere quem recupera ou estima; motor que inventa fica só como opção
            for k in ordem:
                if k in elegiveis and (cands[k][1] == INVENT).sum() <= 0.2 * max(1, (cands[k][1] > 0).sum()):
                    escolhido = k
                    break
    J, tipo = cands[escolhido]
    tot = max(1, (tipo > 0).sum())
    rel = dict(escolhido=escolhido, ordem=ordem, notas=notas, medidas=medidas, revisar=revisar,
               confianca=dict(recuperado=round(float((tipo == RECUP).sum() / tot), 3), estimado=round(float((tipo == ESTIM).sum() / tot), 3),
                              inventado=round(float((tipo == INVENT).sum() / tot), 3)),
               info_camada=ctx.get("info_camada"), aprendeu=sel.treinado, segundos=round(time.time() - t, 2),
               situacao=situacao(cv), receita=receita, diagnostico_motores=diagnostico)
    return J, rel, (cands if devolver_todos else {})


def pesos_pessoa():
    """Quanto a pessoa aprovou cada motor até hoje: 👍 = 1, sem marcar = 0.5 (médio), 👎 = 0.1. Média por motor."""
    soma, n = {}, {}
    if os.path.isfile(ARQ_EXP):
        for ln in open(ARQ_EXP, encoding="utf-8"):
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(e, dict) or not isinstance(e.get("medidas"), dict):
                continue
            if not isinstance(e.get("recusados") or [], (list, tuple)):
                continue
            for k in e["medidas"]:
                v = 1.0 if k == e.get("escolhido") else 0.1 if k in (e.get("recusados") or []) else 0.5
                soma[k] = soma.get(k, 0) + v
                n[k] = n.get(k, 0) + 1
    return {k: soma[k] / n[k] for k in soma}


def mapa_confianca(img, tipo):
    out = (img.astype(np.float32) * 0.45).astype(np.uint8)
    for k, c in CORES_CONF.items():
        out[tipo == k] = c
    return out


def lembrar(medidas, escolhido, recusados=(), nota=""):
    """Correção da pessoa vira experiência (pesa 5× no seletor). Nunca apaga."""
    os.makedirs(APR, exist_ok=True)
    with open(ARQ_EXP, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), escolhido=escolhido, recusados=list(recusados),
                                 medidas=medidas, nota=nota), ensure_ascii=False) + "\n")
    seletor(recarregar=True)
    return dict(ok=True, experiencias=sum(1 for _ in open(ARQ_EXP, encoding="utf-8")))



# ------------------------------------------------------------------ ajustes finos que aprendem (sub-variáveis)
# Cada variante muda poucas variáveis da camada / do escaneamento. Quando a pessoa dá 👎, o CIS roda as variantes;
# a que ela aprovar vira RECEITA para a mesma situação (tipo de marca × fundo), usada sozinha da próxima vez.
VARIANTES = {
    "borda_larga": dict(CONF=dict(borda_px=2)),
    "borda_justa": dict(CONF=dict(borda_px=1, miolo_px=0)),
    "mais_textura": dict(CONF=dict(hf=0.9)),
    "menos_textura": dict(CONF=dict(hf=0.3)),
    "pega_mais": dict(CONF_ESC=dict(otsu=0.55, histerese=0.45)),
    "pega_menos": dict(CONF_ESC=dict(otsu=0.85, histerese=0.65)),
    "duas_camadas": dict(CONF=dict(passes=2)),
}


def situacao(cv):
    """Rótulo da situação a partir das medidas do problema: força da marca · fundo · traço."""
    s, _, traco, tex, plano = cv[:5]
    a = "fraca" if s < 0.3 else "média" if s < 0.6 else "forte"
    b = "liso" if tex < 4 else "textura" if tex < 12 else "muita textura"
    c = "fino" if traco < 3 else "grosso"
    return "%s · %s · %s" % (a, b, c)


class _Com:
    """Aplica uma variante só durante o bloco (as variáveis voltam ao normal depois)."""
    def __init__(self, var):
        self.var = VARIANTES.get(var, {}) if isinstance(var, str) else (var or {})

    def __enter__(self):
        self.antes = {}
        for nome, d in self.var.items():
            alvo = getattr(MD, nome)
            self.antes[nome] = {k: alvo[k] for k in d}
            alvo.update(d)

    def __exit__(self, *a):
        for nome, d in self.antes.items():
            getattr(MD, nome).update(d)


def regras():
    try:
        return json.load(open(ARQ_REGRAS, encoding="utf-8"))
    except Exception:
        return dict(receitas={}, historico=[])


def receita_para(cv):
    """Variante aprendida para esta situação (só com 2+ aprovações e mais vitórias que derrotas)."""
    r = regras().get("receitas", {}).get(situacao(cv))
    if not r:
        return None
    melhor = max(r.items(), key=lambda kv: kv[1].get("bom", 0) - kv[1].get("ruim", 0))
    k, v = melhor
    return k if v.get("bom", 0) >= 2 and v.get("bom", 0) > v.get("ruim", 0) and k in VARIANTES else None


def variantes(img, M, cor=None, proteger=None, pincel=None, desligadas=()):
    """Roda a camada com cada variante (sub-variáveis). Devolve candidatos 'camada~variante'.
    Variante do escaneamento (pega mais / pega menos) re-escaneia a pincelada com as variáveis mudadas."""
    M = M.copy()
    if proteger is not None and proteger.any():
        M[proteger > 0] = 0
    M0 = M.copy()
    autorizado = cv2.dilate(M, MD._ker(4)) > 0
    cv = contexto(img, M)
    out, medidas = {}, {}
    for k in VARIANTES:
        if "CONF_ESC" in VARIANTES[k] and (pincel is None or not pincel.any()):
            continue
        with _Com(k):
            try:
                if "CONF_ESC" in VARIANTES[k]:
                    M = MD.escanear(img, pincel, desligadas)["mascara"] | (M0 & (cv2.dilate(pincel, MD._ker(2)) == 0))
                    if proteger is not None and proteger.any():
                        M[proteger > 0] = 0
                    if not M.any():
                        continue
                else:
                    M = M0
                if "passes" in VARIANTES[k].get("CONF", {}):
                    J, info = MD.tirar_camada(img, M, cor)
                    tipo = np.where(cv2.dilate(M, MD._ker(1)) > 0, ESTIM, 0).astype(np.uint8)
                else:
                    r = _camada(img, M, dict(cor=cor))
                    if r is None:
                        continue
                    J, tipo = r
            except Exception as ex:
                print("variante", k, "falhou:", ex)
                continue
        area = (cv2.dilate(M, MD._ker(4)) > 0 if "CONF_ESC" in VARIANTES[k] else autorizado).copy()
        if proteger is not None:
            area &= proteger == 0
        J = np.where(area[..., None], J, img)
        tipo = np.where(area, tipo, 0).astype(np.uint8)
        medidas["camada~" + k] = [float(v) for v in np.concatenate([cv, auditar(img, J, M)])]
        out["camada~" + k] = (J, tipo)
    return out, medidas, situacao(cv)


def ensinar_variante(sit, variante, bom):
    """👍/👎 numa variante: conta na receita da situação. Nunca apaga."""
    if not variante.startswith("camada~"):
        return
    v = variante.split("~", 1)[1]
    d = regras()
    rec = d.setdefault("receitas", {}).setdefault(sit, {}).setdefault(v, dict(bom=0, ruim=0))
    rec["bom" if bom else "ruim"] += 1
    os.makedirs(APR, exist_ok=True)
    json.dump(d, open(ARQ_REGRAS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _acerto_do_seletor():
    """Acerto do seletor nas correções da pessoa, ao longo do tempo: para cada 👍, o seletor treinado só com as
    experiências ANTERIORES teria escolhido o mesmo motor? (prova honesta: não vê a resposta)"""
    exps = []
    if os.path.isfile(ARQ_EXP):
        for ln in open(ARQ_EXP, encoding="utf-8"):
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            if e.get("escolhido") and e.get("medidas"):
                exps.append(e)
    curva = []
    if not exps:
        return curva
    base = Seletor.__new__(Seletor)
    base.X = {k: [] for k in MOTORES}; base.y = {k: [] for k in MOTORES}; base.w = {k: [] for k in MOTORES}
    if os.path.isfile(ARQ_SINT):
        dd = np.load(ARQ_SINT)
        for k in MOTORES:
            if "X_" + k in dd:
                base.X[k] += list(dd["X_" + k]); base.y[k] += list(dd["y_" + k]); base.w[k] += [1.0] * len(dd["y_" + k])
    acertos = 0
    for i, e in enumerate(exps):
        base._prep()
        notas = {k: base.nota(k, np.array(x, np.float32)) for k, x in e["medidas"].items() if k in base.X}
        notas = {k: v for k, v in notas.items() if v is not None}
        if notas and max(notas, key=notas.get) == e["escolhido"]:
            acertos += 1
        curva.append(round(acertos / (i + 1), 3))
        for k, x in e["medidas"].items():
            if k in base.X:
                bom = k == e["escolhido"]; ruim = k in (e.get("recusados") or [])
                base.X[k].append(np.array(x, np.float32)); base.y[k].append(40.0 if bom else 12.0 if ruim else 24.0)
                base.w[k].append(5.0 if (bom or ruim) else 1.5)
    return curva


FORMULAS = [
    ("Tirar a camada (alfa)", "J = (I − a·W) / (1 − a)", "I = foto com marca, W = cor da marca, a = opacidade × forma (0..1)"),
    ("Quanto de marca no pixel", "a = ⟨I − B, W − B⟩ / |W − B|² − |parte que não aponta para W|",
     "B = fundo estimado em volta; o que não aponta para a cor da marca é textura da foto"),
    ("Opacidade da marca", "s = argmin |degrau na borda de J(s)|, perto de s₀ = mínimos quadrados em escala suave", ""),
    ("Borda antisserrilhada", "forma = 1 no miolo, a/s na borda", "pixel meio coberto vira meia marca"),
    ("Partículas", "J = TELEA(entorno) + 0.6 × detalhe fino espelhado de fora da borda", "onde a > 0.86 a foto de baixo está perdida"),
    ("Tons → cores do entorno", "L da camada; cor = (1−w)·cor da camada + w·(cor vizinha + 0.15·ΔL), w = (a − 0.15)/0.45",
     "onde a marca é forte, a cor que sobra é cinza: a cor vem dos vizinhos, o tom vem da foto"),
    ("Grupos de pixels", "miolo = Σ wᵢ·grupoᵢ / Σ wᵢ, wᵢ = exp(−dᵢ/h), os k=6 grupos 9×9 mais parecidos num raio de 40 px", ""),
    ("Consenso", "mediana pesada pixel a pixel; peso = softmax(nota/2) × aprovação da pessoa (👍 1 · sem marcar 0.5 · 👎 0.1)", ""),
    ("Cópias (mosaico)", "correlação do molde com a foto toda + rede v₁, v₂ que soma mais marca; cada ponto conferido", ""),
]


def registro():
    """Registro do aprendizado: fórmulas, receitas, regras e a evolução do seletor. Também grava em .md."""
    exps = []
    if os.path.isfile(ARQ_EXP):
        for ln in open(ARQ_EXP, encoding="utf-8"):
            try:
                exps.append(json.loads(ln))
            except ValueError:
                pass
    from collections import Counter, defaultdict
    ganhou, perdeu, por_sit = Counter(), Counter(), defaultdict(Counter)
    for e in exps:
        if e.get("escolhido"):
            ganhou[e["escolhido"]] += 1
            med = (e.get("medidas") or {}).get(e["escolhido"])
            if med:
                por_sit[situacao(med[:7])][e["escolhido"]] += 1
        for k in e.get("recusados") or []:
            perdeu[k] += 1
    regs = []
    for sit, c in sorted(por_sit.items()):
        k, n = c.most_common(1)[0]
        tot = sum(c.values())
        regs.append(dict(se=sit, entao=k, vezes=n, de=tot, forca=round(n / tot, 2)))
    rec = regras().get("receitas", {})
    curva = _acerto_do_seletor()
    sel = seletor()
    n_sint = sum(len(sel.X[k]) for k in MOTORES) - sum(1 for _ in exps) * 0
    d = dict(experiencias=len(exps), aprovados=dict(ganhou), recusados=dict(perdeu), regras=regs, receitas=rec,
             curva_acerto=curva, exemplos_sinteticos=n_sint, formulas=[dict(nome=a, formula=b, obs=c) for a, b, c in FORMULAS],
             pesos=pesos_pessoa())
    linhas = ["# Aprendizado da remoção de marca d'água", "", "Gerado pelo CIS em %s. Nada aqui é apagado: cada correção sua soma." % time.strftime("%d/%m/%Y %H:%M"), "",
              "## Fórmulas", ""]
    linhas += ["- **%s:** `%s`%s" % (a, b, (" (%s)" % c) if c else "") for a, b, c in FORMULAS]
    linhas += ["", "## Regras aprendidas (situação → motor que você aprovou)", ""]
    linhas += ["- se %s → %s (%d de %d vezes)" % (r["se"], r["entao"], r["vezes"], r["de"]) for r in regs] or ["- ainda nenhuma (dê 👍 no melhor resultado)"]
    linhas += ["", "## Receitas (ajustes finos por situação)", ""]
    for sit, vv in rec.items():
        for k, v in vv.items():
            linhas.append("- %s: %s → 👍 %d · 👎 %d" % (sit, k, v.get("bom", 0), v.get("ruim", 0)))
    if not rec:
        linhas.append("- ainda nenhuma (dê 👎 e use \"Tentar com ajustes\")")
    linhas += ["", "## Evolução", "", "- experiências suas: %d" % len(exps),
               "- acerto do seletor nas suas escolhas (sem ver a resposta): %s" % ("%.0f%%" % (100 * curva[-1]) if curva else "—")]
    try:
        os.makedirs(APR, exist_ok=True)
        open(ARQ_REGISTRO, "w", encoding="utf-8").write("\n".join(linhas) + "\n")
    except OSError:
        pass
    return d


def mascaras_galeria(fotos, base, M0, limiar=0.42):
    """Acha a marca da foto base em cada foto (mesma posição primeiro, depois a foto toda, escalas 75-133%)."""
    im0 = fotos[base]
    cor = [255, 255, 255] if np.mean(im0[M0 > 0]) > 127 else [0, 0, 0]
    mod = MD.modelo_da_marca(im0, M0, cor)
    saida = []
    for i, im in enumerate(fotos):
        if i == base:
            Mb = M0.copy()
            for a in MD.achar_copias(im, mod, limiar, excluir=mod["caixa"]):
                Mb |= MD.mascara_em(im, mod, a)
            saida.append(Mb)
            continue
        H, W = im.shape[:2]
        cx, cy = mod["rel"][0] * W, mod["rel"][1] * H
        ach = MD.achar_copias(im, mod, limiar, perto=(cx, cy, max(12, 0.04 * W)), prova=0.42)  # mesma posição: aceita prova menor
        ach += MD.achar_copias(im, mod, limiar)                                                 # e as outras cópias na foto toda
        Mi = np.zeros((H, W), np.uint8)
        for a in ach:
            Mi |= MD.mascara_em(im, mod, a)
        saida.append(Mi)
    return saida, dict(fotos=len(fotos), com_marca=sum(1 for m in saida if m.any()))
