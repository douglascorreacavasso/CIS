# -*- coding: utf-8 -*-
"""MELHORAR RESOLUÇÃO (12/11, Douglas): aumenta a imagem 2× (ou 4× = 2× duas vezes) com uma rede neural pequena
(FSRCNN, treinada para super-resolução), rodando em numpy puro: não precisa de TensorFlow nem do OpenCV "contrib",
e funciona igual em qualquer versão do OpenCV. Os pesos ficam em modelos/FSRCNN_x2.pb (~40 KB).

A rede trabalha só no brilho (canal Y); as cores (Cr/Cb) sobem com interpolação, como no artigo original.
Sem o arquivo do modelo, cai num aumento clássico (Lanczos + reforço de detalhe leve).
"""
import os
import struct

import cv2
import numpy as np

from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
MODELO = os.path.join(RAIZ, "modelos", "FSRCNN_x2.pb")
_REDE = None


# ------------------------------------------------------------------ leitor mínimo de protobuf (GraphDef do TF)
def _varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7F) << s; s += 7
        if c < 0x80:
            return r, i


def _campos(b):
    i, n = 0, len(b)
    while i < n:
        k, i = _varint(b, i)
        f, t = k >> 3, k & 7
        if t == 0:
            v, i = _varint(b, i)
        elif t == 1:
            v = b[i:i + 8]; i += 8
        elif t == 2:
            ln, i = _varint(b, i); v = b[i:i + ln]; i += ln
        elif t == 5:
            v = b[i:i + 4]; i += 4
        else:
            raise ValueError("protobuf: tipo %d" % t)
        yield f, t, v


def _tensor(b):
    shape, dados, floats = [], None, []
    for f, t, v in _campos(b):
        if f == 2:      # tensor_shape
            for f2, _, v2 in _campos(v):
                if f2 == 2:
                    for f3, _, v3 in _campos(v2):
                        if f3 == 1:
                            shape.append(v3)
        elif f == 4:    # tensor_content
            dados = v
        elif f == 5:    # float_val (packed ou não)
            floats += list(struct.unpack("<%df" % (len(v) // 4), v)) if t == 2 else [struct.unpack("<f", v)[0]]
    a = np.frombuffer(dados, np.float32).copy() if dados is not None else np.array(floats, np.float32)
    if shape and a.size == int(np.prod(shape)):
        a = a.reshape(shape)
    elif shape and a.size == 1:
        a = np.full(shape, a[0], np.float32)
    return a


def ler_grafo(caminho):
    nos = []
    b = open(caminho, "rb").read()
    for f, _, v in _campos(b):
        if f != 1:
            continue
        no = dict(nome="", op="", ent=[], attr={})
        for f2, _, v2 in _campos(v):
            if f2 == 1:
                no["nome"] = v2.decode()
            elif f2 == 2:
                no["op"] = v2.decode()
            elif f2 == 3:
                no["ent"].append(v2.decode())
            elif f2 == 5:
                chave, val = None, None
                for f3, _, v3 in _campos(v2):
                    if f3 == 1:
                        chave = v3.decode()
                    elif f3 == 2:
                        val = v3
                if chave and val is not None:
                    no["attr"][chave] = val
        nos.append(no)
    return nos


class Rede:
    """Executa o grafo (Conv2D, BiasAdd, PReLU/Relu/Maximum, Add, Mul, DepthToSpace, Identity) em NHWC com numpy."""

    def __init__(self, caminho):
        self.nos = ler_grafo(caminho)
        self.const = {}
        for n in self.nos:
            if n["op"] == "Const" and "value" in n["attr"]:
                for f, _, v in _campos(n["attr"]["value"]):
                    if f == 8:      # AttrValue.tensor
                        self.const[n["nome"]] = _tensor(v)
        self.por_nome = {n["nome"]: n for n in self.nos}

    @staticmethod
    def _conv(x, w, passo=1):
        kh, kw, ci, co = w.shape
        H, W = x.shape[:2]
        ph, pw = kh // 2, kw // 2
        if kh == 1 and kw == 1:
            return x.reshape(-1, ci) @ w.reshape(ci, co).astype(np.float32)
        xp = np.pad(x, ((ph, ph), (pw, pw), (0, 0)), mode="edge")
        out = np.zeros((H * W, co), np.float32)
        for i in range(kh):
            for j in range(kw):
                out += xp[i:i + H, j:j + W, :].reshape(-1, ci) @ w[i, j]
        return out

    def rodar(self, y):
        """y: brilho HxW em 0..1 → HxW·2 (float32)."""
        val = {}
        def pega(nome):
            nome = nome.split(":")[0].lstrip("^")
            if nome in val:
                return val[nome]
            if nome in self.const:
                return self.const[nome]
            n = self.por_nome[nome]; op = n["op"]
            if op == "Placeholder":
                r = y[:, :, None].astype(np.float32)
            elif op in ("Identity", "StopGradient"):
                r = pega(n["ent"][0])
            elif op == "Conv2D":
                x, w = pega(n["ent"][0]), pega(n["ent"][1])
                H, W_ = x.shape[:2]
                r = self._conv(x, w).reshape(H, W_, w.shape[3])
            elif op in ("BiasAdd", "Add", "AddV2"):
                r = pega(n["ent"][0]) + pega(n["ent"][1])
            elif op == "Sub":
                r = pega(n["ent"][0]) - pega(n["ent"][1])
            elif op == "Mul":
                r = pega(n["ent"][0]) * pega(n["ent"][1])
            elif op == "Relu":
                r = np.maximum(pega(n["ent"][0]), 0)
            elif op == "Maximum":
                r = np.maximum(pega(n["ent"][0]), pega(n["ent"][1]))
            elif op == "Minimum":
                r = np.minimum(pega(n["ent"][0]), pega(n["ent"][1]))
            elif op == "Neg":
                r = -pega(n["ent"][0])
            elif op == "Abs":
                r = np.abs(pega(n["ent"][0]))
            elif op == "DepthToSpace":
                x = pega(n["ent"][0]); H, W_, C = x.shape
                bs = 2
                if "block_size" in n["attr"]:
                    for f, _, v in _campos(n["attr"]["block_size"]):
                        if f == 3:
                            bs = v
                c2 = C // (bs * bs)
                r = x.reshape(H, W_, bs, bs, c2).transpose(0, 2, 1, 3, 4).reshape(H * bs, W_ * bs, c2)
            else:
                raise NotImplementedError("op %s (%s)" % (op, nome))
            val[nome] = r
            return r
        # saída NHWC: último nó antes dos Transpose para NCHW (o executor já trabalha em NHWC)
        saida = [n["nome"] for n in self.nos if n["op"] not in ("Const", "Transpose")][-1]
        return pega(saida)[:, :, 0]


def rede():
    global _REDE
    if _REDE is None and os.path.isfile(MODELO):
        try:
            _REDE = Rede(MODELO)
        except Exception:
            import traceback; traceback.print_exc()
            _REDE = False
    return _REDE or None


def _classico(img, f):
    up = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_LANCZOS4)
    bl = cv2.GaussianBlur(up, (0, 0), 1.0)
    return cv2.addWeighted(up, 1.35, bl, -0.35, 0)


def aumentar2x(img, bloco=256):
    """BGR uint8 → BGR uint8 com o dobro do tamanho."""
    R = rede()
    if R is None:
        return _classico(img, 2)
    ycc = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb).astype(np.float32) / 255.0
    H, W = img.shape[:2]
    Y = np.zeros((H * 2, W * 2), np.float32)
    m = 8                                        # borda extra em cada bloco (sem emenda visível)
    for y0 in range(0, H, bloco):
        for x0 in range(0, W, bloco):
            a0, b0 = max(0, y0 - m), max(0, x0 - m)
            a1, b1 = min(H, y0 + bloco + m), min(W, x0 + bloco + m)
            o = R.rodar(ycc[a0:a1, b0:b1, 0])
            yy, xx = (y0 - a0) * 2, (x0 - b0) * 2
            hh, ww = (min(H, y0 + bloco) - y0) * 2, (min(W, x0 + bloco) - x0) * 2
            Y[y0 * 2:y0 * 2 + hh, x0 * 2:x0 * 2 + ww] = o[yy:yy + hh, xx:xx + ww]
    up = cv2.resize(ycc, (W * 2, H * 2), interpolation=cv2.INTER_CUBIC)
    up[..., 0] = Y
    return cv2.cvtColor(np.clip(up * 255, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)



# ------------------------------------------------------------------ "4 em 1": cada pixel vira 4 seguindo as bordas
def _cub(a, b, c, d):
    return (-a + 9 * b + 9 * c - d) / 16.0


def _dir2(G, ys, xs, d1, d2, pot=5.0, lim=1.15):
    """Mistura duas direções: a de menor variação ganha (borda), parecidas = média pesada."""
    w1, w2 = 1.0 / (1.0 + d1 ** pot), 1.0 / (1.0 + d2 ** pot)
    return w1, w2


def bordas2x(Y):
    """Interpolação por direção de borda (DCCI): o pixel novo é estimado AO LONGO da borda, não atravessando ela.
    Uma escada de pixels vira linha reta; o meio entre dois pixels escuros fica escuro, com a sombra em volta."""
    H, W = Y.shape
    P = np.pad(Y.astype(np.float32), 3, mode="reflect")
    O = np.zeros((2 * (H + 6), 2 * (W + 6)), np.float32)
    O[0::2, 0::2] = P
    Hh, Wh = O.shape
    # 1) pixels nas diagonais (ímpar, ímpar): vizinhos conhecidos em X
    o = O
    g = lambda dy, dx: o[3 + dy:Hh - 5 + dy:2, 3 + dx:Wh - 5 + dx:2] if False else None
    K = P
    # gradientes diagonais medidos na grade original
    d45 = np.abs(K[1:, :-1] - K[:-1, 1:])     # ↗
    d135 = np.abs(K[1:, 1:] - K[:-1, :-1])    # ↘
    s45 = cv2.boxFilter(d45, -1, (3, 3), normalize=False)
    s135 = cv2.boxFilter(d135, -1, (3, 3), normalize=False)
    hk, wk = K.shape
    i, j = np.mgrid[1:hk - 2, 1:wk - 2]
    # centro (i+.5, j+.5): ao longo de ↘ (135°): K[i-1,j-1], K[i,j], K[i+1,j+1], K[i+2,j+2]
    v135 = _cub(K[i - 1, j - 1], K[i, j], K[i + 1, j + 1], K[np.minimum(i + 2, hk - 1), np.minimum(j + 2, wk - 1)])
    v45 = _cub(K[np.minimum(i + 2, hk - 1), j - 1], K[i + 1, j], K[i, j + 1], K[i - 1, np.minimum(j + 2, wk - 1)])
    a, b = s45[i, j], s135[i, j]
    w1, w2 = 1.0 / (1.0 + a ** 2), 1.0 / (1.0 + b ** 2)     # pouca variação ↗ = borda ↗: interpola ↗
    mix = (w1 * v45 + w2 * v135) / (w1 + w2)
    forte45, forte135 = (1 + b) / (1 + a) > 1.15, (1 + a) / (1 + b) > 1.15
    D = np.where(forte45, v45, np.where(forte135, v135, mix))
    O[3:2 * (hk - 2) + 1:2, 3:2 * (wk - 2) + 1:2] = D
    # 2) os que faltam (par, ímpar) e (ímpar, par): vizinhos em + (já conhecidos nas duas grades)
    Z = O
    for (oy, ox) in ((0, 1), (1, 0)):
        ii, jj = np.mgrid[4 + oy:Hh - 4:2, 4 + ox:Wh - 4:2]
        h_ = np.abs(Z[ii, jj - 1] - Z[ii, jj + 1]) + np.abs(Z[ii - 1, jj - 2] - Z[ii - 1, jj]) + np.abs(Z[ii + 1, jj - 2] - Z[ii + 1, jj]) \
            + np.abs(Z[ii - 1, jj] - Z[ii - 1, jj + 2]) + np.abs(Z[ii + 1, jj] - Z[ii + 1, jj + 2])
        v_ = np.abs(Z[ii - 1, jj] - Z[ii + 1, jj]) + np.abs(Z[ii - 2, jj - 1] - Z[ii, jj - 1]) + np.abs(Z[ii - 2, jj + 1] - Z[ii, jj + 1]) \
            + np.abs(Z[ii, jj - 1] - Z[ii + 2, jj - 1]) + np.abs(Z[ii, jj + 1] - Z[ii + 2, jj + 1])
        vh = _cub(Z[ii, jj - 3], Z[ii, jj - 1], Z[ii, jj + 1], Z[ii, np.minimum(jj + 3, Wh - 1)])
        vv = _cub(Z[ii - 3, jj], Z[ii - 1, jj], Z[ii + 1, jj], Z[np.minimum(ii + 3, Hh - 1), jj])
        w1, w2 = 1.0 / (1.0 + h_ ** 2), 1.0 / (1.0 + v_ ** 2)
        mix = (w1 * vh + w2 * vv) / (w1 + w2)
        val = np.where((1 + v_) / (1 + h_) > 1.15, vh, np.where((1 + h_) / (1 + v_) > 1.15, vv, mix))
        Z[ii, jj] = val
    Z = Z[6:6 + 2 * H, 6:6 + 2 * W]
    # a grade nova fica com o pixel antigo no CENTRO dos seus 4 filhos (meio pixel de ajuste)
    return cv2.warpAffine(Z, np.float32([[1, 0, 0.5], [0, 1, 0.5]]), (2 * W, 2 * H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def aumentar2x_bordas(img, com_rede=True):
    """'4 em 1': claro/escuro pela direção das bordas (e pela rede, se tiver: média das duas),
    cor pela interpolação suave (o olho vê detalhe no claro/escuro)."""
    ycc = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    H, W = img.shape[:2]
    Yb = bordas2x(ycc[..., 0])
    up = cv2.resize(ycc, (W * 2, H * 2), interpolation=cv2.INTER_CUBIC)
    if com_rede and rede() is not None:
        Yr = cv2.cvtColor(aumentar2x(img), cv2.COLOR_BGR2YCrCb).astype(np.float32)[..., 0]
        Yb = 0.5 * (Yb + Yr)
    up[..., 0] = Yb
    return cv2.cvtColor(np.clip(up, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)

MODO = "rede"     # "rede" (FSRCNN), "bordas" (4 em 1 pela direção das bordas) ou "bordas+rede" (média das duas)


def aumentar(img, fator=2, max_lado=6000, modo=None):
    modo = modo or MODO
    out = img
    for _ in range(max(1, int(round(np.log2(max(2, fator)))))):
        if max(out.shape[:2]) * 2 > max_lado:
            break
        out = aumentar2x(out) if modo == "rede" else aumentar2x_bordas(out, com_rede=(modo == "bordas+rede"))
    return out


if __name__ == "__main__":
    import glob, sys, time
    src = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(SAIDAS, "*", "entrada.*")))[0]
    im = cv2.imread(src)[100:400, 100:500]
    h, w = im.shape[:2]
    lo = cv2.resize(im, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    ps = lambda a, b: 10 * np.log10(255 ** 2 / np.mean((a.astype(float) - b.astype(float)) ** 2))
    t = time.time(); o = aumentar2x(lo); t = time.time() - t
    print("rede: %.2f dB (%.2fs) | bicúbico: %.2f dB | clássico: %.2f dB" % (ps(o, im), t, ps(cv2.resize(lo, (w, h), interpolation=cv2.INTER_CUBIC), im), ps(_classico(lo, 2), im)))
