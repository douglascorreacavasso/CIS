# -*- coding: utf-8 -*-
"""AUTO-REALCE, AUTO-AJUSTE E AUTOCORREÇÃO para imagens de alta resolução (10/11 21:28, pedido do Douglas).

Age no FUNDO do site (assets/fundo.jpg), que é a imagem que o visitante mais vê:
  * autocorreção de borrado (padrão: ligada): compara, em blocos, a nitidez do fundo com a da imagem original.
    Onde o fundo perdeu nitidez SEM ter sido de propósito (fora das áreas tiradas/refeitas), volta a imagem
    original naquele bloco. É o "borrou demais sem eu pedir" corrigido sozinho;
  * nitidez (0–10): realce de borda (unsharp) na escala certa para a resolução da imagem;
  * contraste local (0–10): CLAHE só na luminância, misturado de leve (detalhe aparece sem estourar);
  * cor viva (0–10): saturação um pouco maior, protegendo o que já é muito saturado;
  * modo "auto": escolhe os valores pelas medidas da imagem (nitidez, contraste, cor, ruído, resolução) e pelo que
    o Douglas escolheu antes em imagens parecidas (vizinhos mais próximos no aprendizado/realce.json).
Cada vez que ele gera com valores dele, a escolha é guardada junto das medidas da imagem (aprendizado)."""
import os, json, time
import numpy as np, cv2

ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado", "realce.json")
PADRAO = dict(modo="auto", autocorrecao=True, nitidez=0, contraste=0, cor=0)


def medir(img):
    """Medidas simples da imagem (todas 0..1 aproximadamente)."""
    f = 900.0 / max(img.shape[:2])
    sm = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
    g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32)
    lap = cv2.Laplacian(g, cv2.CV_32F)
    nit = float(np.clip(np.log1p(lap.var()) / 9.0, 0, 1))
    contr = float(np.clip(g.std() / 80.0, 0, 1))
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    cor = float(np.clip(hsv[..., 1].mean() / 200.0, 0, 1))
    ruido = float(np.clip(np.median(np.abs(g - cv2.medianBlur(g.astype(np.uint8), 3).astype(np.float32))) / 12.0, 0, 1))
    brilho = float(g.mean() / 255.0)
    res = float(np.clip(max(img.shape[:2]) / 4000.0, 0, 1))
    return dict(nitidez=round(nit, 3), contraste=round(contr, 3), cor=round(cor, 3), ruido=round(ruido, 3), brilho=round(brilho, 3), resolucao=round(res, 3))


def _ler():
    try:
        return json.load(open(ARQ, encoding="utf-8"))
    except Exception:
        return {"exemplos": []}


def aprender(medidas, cfg):
    d = _ler()
    d.setdefault("exemplos", []).append(dict(m=medidas, cfg={k: cfg.get(k) for k in ("nitidez", "contraste", "cor")}, quando=time.strftime("%Y-%m-%d %H:%M")))
    d["exemplos"] = d["exemplos"][-300:]
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    with open(ARQ + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(ARQ + ".tmp", ARQ)


def sugerir(medidas):
    """Valores para o modo auto: regra pelas medidas, puxada para o que ele escolheu em imagens parecidas."""
    regra = dict(nitidez=round(float(np.clip((0.62 - medidas["nitidez"]) * 14 - medidas["ruido"] * 6, 0, 6)), 1),
                 contraste=round(float(np.clip((0.45 - medidas["contraste"]) * 12, 0, 5)), 1),
                 cor=round(float(np.clip((0.45 - medidas["cor"]) * 10, 0, 4)), 1))
    ex = _ler().get("exemplos") or []
    if not ex:
        return regra, 0
    chaves = ("nitidez", "contraste", "cor", "ruido", "brilho", "resolucao")
    v = np.array([medidas[k] for k in chaves])
    dist = [(float(np.linalg.norm(v - np.array([e["m"].get(k, 0) for k in chaves]))), e) for e in ex]
    dist.sort(key=lambda t: t[0])
    viz = [e for d_, e in dist[:5] if d_ < 0.35]
    if not viz:
        return regra, 0
    p = len(viz) / (len(viz) + 1.5)      # quanto mais vizinhos parecidos, mais vale o que ele escolheu
    out = {k: round(regra[k] * (1 - p) + p * float(np.mean([float(e["cfg"].get(k) or 0) for e in viz])), 1) for k in regra}
    return out, len(viz)


def _autocorrecao(fundo, img, mascara_uso, bloco=32):
    """Volta a original nos blocos onde o fundo ficou borrado sem querer."""
    H, W = fundo.shape[:2]
    if img.shape[:2] != (H, W):
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    gF = cv2.cvtColor(fundo, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gI = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    lF, lI = np.abs(cv2.Laplacian(gF, cv2.CV_32F)), np.abs(cv2.Laplacian(gI, cv2.CV_32F))
    k = (bloco, bloco)
    mF, mI = cv2.blur(lF, k), cv2.blur(lI, k)
    proibido = np.zeros((H, W), np.uint8)
    if mascara_uso is not None and mascara_uso.any():
        m = mascara_uso if mascara_uso.shape == (H, W) else cv2.resize(mascara_uso, (W, H), interpolation=cv2.INTER_NEAREST)
        proibido = cv2.dilate((m > 0).astype(np.uint8), np.ones((bloco + 1, bloco + 1), np.uint8))
    borrou = (mI > 4.0) & (mF < 0.6 * mI) & (proibido == 0)
    # só o que é diferente de verdade da original (não troca à toa)
    dif = cv2.blur(np.abs(gF - gI), k) > 1.5
    borrou &= dif
    if not borrou.any():
        return fundo, 0.0
    a = cv2.GaussianBlur(borrou.astype(np.float32), (0, 0), bloco / 3)[..., None]
    a = np.clip(a * 1.5, 0, 1) * (1 - cv2.GaussianBlur(proibido.astype(np.float32), (0, 0), 3)[..., None])
    out = (fundo.astype(np.float32) * (1 - a) + img.astype(np.float32) * a).astype(np.uint8)
    return out, round(float(borrou.mean()) * 100, 2)


def aplicar(fundo, img, mascara_uso, cfg_in):
    """Devolve (fundo ajustado, info)."""
    cfg = dict(PADRAO, **(cfg_in or {}))
    info = {}
    med = medir(img)
    info["medidas"] = med
    if cfg.get("modo") == "auto":
        sug, nviz = sugerir(med)
        cfg.update(sug)
        info["auto"] = dict(sug, vizinhos=nviz)
    elif cfg.get("modo") == "manual":
        try:
            aprender(med, cfg)
        except Exception:
            pass
    out = fundo
    if cfg.get("autocorrecao", True) and img is not None:
        out, pct = _autocorrecao(out, img, mascara_uso)
        info["autocorrecao_pct"] = pct
    H, W = out.shape[:2]
    if float(cfg.get("contraste") or 0) > 0:
        lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
        cl = cv2.createCLAHE(clipLimit=1.2 + 0.25 * float(cfg["contraste"]), tileGridSize=(8, 8)).apply(lab[..., 0])
        t = min(0.7, 0.07 * float(cfg["contraste"]))
        lab[..., 0] = np.clip(lab[..., 0].astype(np.float32) * (1 - t) + cl.astype(np.float32) * t, 0, 255).astype(np.uint8)
        out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    if float(cfg.get("cor") or 0) > 0:
        hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV).astype(np.float32)
        s = hsv[..., 1] / 255.0
        ganho = 0.035 * float(cfg["cor"])
        hsv[..., 1] = np.clip((s + ganho * s * (1 - s) * 2.2) * 255, 0, 255)
        out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    if float(cfg.get("nitidez") or 0) > 0:
        sig = 0.8 + 1.2 * (max(H, W) / 2400.0)
        bl = cv2.GaussianBlur(out, (0, 0), sig)
        amt = 0.09 * float(cfg["nitidez"])
        out = cv2.addWeighted(out, 1 + amt, bl, -amt, 0)
    info["usado"] = {k: cfg.get(k) for k in ("modo", "autocorrecao", "nitidez", "contraste", "cor")}
    return out, info
