# -*- coding: utf-8 -*-
"""(17/11, doug: "fazer versão modo claro; eu escolho a paleta e ele vai gerando; não precisa redesenhar, usa os
desenhos e muda a paleta") VERSÃO DA PÁGINA EM OUTRA PALETA, a partir da imagem boa (a de resolução maior).

modo_claro(img): o que é escuro e sem cor (fundo do espaço, painéis, letra branca) troca de claridade — o fundo vira
céu claro, o painel fica claro e a letra fica escura —; o que é cor viva e clara (neon, esferas, botões) fica, só um
pouco mais suave. Com `ref` (uma imagem da versão clara, mesmo pequena), o tom do fundo copia o tom da referência.
recolorir(img, ref): só passa a paleta da referência para a imagem (média e espalhamento de cor), sem inverter nada.
Uso: python paleta_versao.py <imagem> <saida.png> [referencia] [claro|paleta]
"""
import sys

import cv2
import numpy as np


def _lab(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)


def _bgr(lab):
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def modo_claro(img, ref=None, forca=1.0, caixas_texto=None, caixas_botao=None):
    lab = _lab(img)
    L, a, b = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    C = np.sqrt(a * a + b * b)
    # peso de "cor viva e clara" (fica): croma alto e claridade média/alta
    viva = np.clip((C - 18) / 20.0, 0, 1) * np.clip((L - 50) / 50.0, 0, 1)
    # miolo branco dentro de brilho colorido (centro da esfera, núcleo do átomo) também fica claro; letra branca em
    # painel escuro e sem cor em volta, não
    Cviz = cv2.GaussianBlur(C, (0, 0), 6)
    viva = np.maximum(viva, np.clip((Cviz - 24) / 18.0, 0, 1) * np.clip((L - 120) / 60.0, 0, 1))
    # dentro das caixas de TEXTO, letra clara e sem cor vira escura (mesmo perto de brilho), como na versão clara
    if caixas_texto:
        H_, W_ = L.shape
        mt = np.zeros((H_, W_), np.float32)
        manter = np.zeros((H_, W_), np.float32)
        botoes = {tuple(c) for c in (caixas_botao or [])}
        caixas_texto = list(caixas_texto) + [c for c in (caixas_botao or []) if c not in caixas_texto]
        for (x, y, w, h) in caixas_texto:
            y0, y1, x0, x1 = int(max(0, y * H_)), int(min(H_, (y + h) * H_)), int(max(0, x * W_)), int(min(W_, (x + w) * W_))
            if y1 <= y0 or x1 <= x0:
                continue
            # botão de cor viva (fundo colorido): fica IGUAL ao original, rótulo branco e tudo (a versão clara do jogo
            # mantém os botões); letra em fundo escuro (painel/espaço, mesmo com brilho colorido em volta, como o
            # título) vira escura
            if (x, y, w, h) in botoes and float(np.median(C[y0:y1, x0:x1])) > 35 and float(np.percentile(L[y0:y1, x0:x1], 30)) > 55:
                manter[y0:y1, x0:x1] = 1
            elif float(np.percentile(L[y0:y1, x0:x1], 30)) < 110:
                mt[y0:y1, x0:x1] = 1
        viva = viva * (1 - mt * np.clip(1 - (C - 20) / 25.0, 0, 1))
    viva = cv2.GaussianBlur(viva, (0, 0), 1.2)
    inv = 255 - L
    # o escuro invertido vira claro mas não branco estourado (céu/painel claros); a letra branca vira escura (roxo-escuro)
    inv = 60 + inv * (235 - 60) / 255.0
    Ln = (1 - viva * forca) * inv + viva * forca * np.clip(L * 0.92 + 18, 0, 255)
    # tom das áreas invertidas: pastel (pouca cor) puxado para o tom da referência
    if ref is not None:
        rl = _lab(cv2.resize(ref, (256, int(256 * ref.shape[0] / ref.shape[1])), interpolation=cv2.INTER_AREA))
        claro = rl[..., 0] > 170
        ta, tb = (float(rl[..., 1][claro].mean()) - 128, float(rl[..., 2][claro].mean()) - 128) if claro.any() else (6.0, -14.0)
    else:
        ta, tb = 6.0, -14.0
    an = (1 - viva) * (a * 0.35 + ta * 0.65) + viva * a * 0.95
    bn = (1 - viva) * (b * 0.35 + tb * 0.65) + viva * b * 0.95
    # letra escura (era clara e sem cor) fica num roxo profundo, como na versão clara do jogo
    letra = np.clip((L - 170) / 60.0, 0, 1) * np.clip(1 - C / 25.0, 0, 1) * (1 - viva)
    if caixas_texto:
        letra = np.maximum(letra, mt * np.clip((L - 150) / 50.0, 0, 1) * np.clip(1 - (C - 20) / 25.0, 0, 1))
    an = an * (1 - letra) + 18 * letra
    bn = bn * (1 - letra) + (-30) * letra
    out = _bgr(np.dstack([Ln, an + 128, bn + 128]))
    if caixas_texto and manter.any():
        mk = cv2.GaussianBlur(manter, (0, 0), 2.0)[..., None]
        out = (out * (1 - mk) + img[..., :3] * mk).astype(np.uint8)
    return out


def recolorir(img, ref, forca=1.0):
    """Reinhard em Lab: média e espalhamento de cor da referência."""
    s, r = _lab(img), _lab(ref)
    out = s.copy()
    for c in range(3):
        ms, ss = s[..., c].mean(), s[..., c].std() + 1e-6
        mr, sr = r[..., c].mean(), r[..., c].std() + 1e-6
        out[..., c] = (s[..., c] - ms) * (sr / ss) + mr
    out = s * (1 - forca) + out * forca
    return _bgr(out)


if __name__ == "__main__":
    img = cv2.imdecode(np.fromfile(sys.argv[1], np.uint8), 1)
    ref = cv2.imdecode(np.fromfile(sys.argv[3], np.uint8), 1) if len(sys.argv) > 3 and sys.argv[3] not in ("-", "") else None
    modo = sys.argv[4] if len(sys.argv) > 4 else "claro"
    out = modo_claro(img, ref) if modo == "claro" else recolorir(img, ref)
    cv2.imencode(".png", out)[1].tofile(sys.argv[2])
    print("ok", out.shape)
