# -*- coding: utf-8 -*-
"""Efeitos que o CIS ainda não conhece (12/11, Douglas): botões, listas, cartões...

Para cada botão/lista/cartão (ou o que você marcar com "🔬 aprender este efeito"):
  1. medir()     mede o que dá para ver: cor do miolo, gradiente (ângulo e cores), borda, cantos, brilho externo,
                 sombra deslocada, reflexo interno em cima;
  2. simular()   desenha o botão com esses números do jeito que o CSS desenharia (retângulo arredondado, gradiente,
                 borda, box-shadow por fora e por dentro), por cima do fundo de verdade;
  3. ajustar()   simula MUITOS cenários (busca por coordenadas + sorteios) até o desenho bater com a imagem;
  4. se nem o melhor cenário bate (nota baixa), o efeito é DESCONHECIDO: fica marcado para você ver e o que foi
     achado vira receita mesmo assim (melhor aproximação), para melhorar com os próximos exemplos.
A receita CSS final, a fórmula (números) e a regra (situação → receita) vão para aprendizado/efeitos_aprendidos.json,
para a lista de aprendizado (aprendizado/efeitos_aprendidos.md) e para o cérebro em grafo.
"""
import json
import math
import os
import threading
import time

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(RAIZ, "aprendizado", "efeitos_aprendidos.json")
MD = os.path.join(RAIZ, "aprendizado", "efeitos_aprendidos.md")
_TRAVA = threading.Lock()
NOTA_CONHECIDO = 26.0          # dB: acima disso o desenho CSS explica o efeito; abaixo = efeito desconhecido

CHAVES = ("cor1", "cor2", "angulo", "raio", "borda", "cor_borda", "glow", "cor_glow", "forca_glow",
          "sombra_dx", "sombra_dy", "sombra_blur", "forca_sombra", "reflexo", "glow_in", "forca_glow_in")


def _forma(h, w, raio, pad):
    """Máscara (float) de um retângulo arredondado h×w dentro de uma tela com `pad` de margem."""
    H, W = h + 2 * pad, w + 2 * pad
    m = np.zeros((H, W), np.uint8)
    r = int(max(0, min(raio, h / 2, w / 2)))
    x0, y0, x1, y1 = pad, pad, pad + w - 1, pad + h - 1
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1)
    cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255.0


def simular(p, h, w, pad, fundo):
    """Desenha o botão (como o CSS) sobre `fundo` (H×W×3, já com a margem). Devolve a imagem float."""
    out = fundo.astype(np.float32).copy()
    F = _forma(h, w, p["raio"], pad)
    # sombra deslocada (box-shadow dx dy blur cor)
    if p["forca_sombra"] > 0.01:
        M = np.float32([[1, 0, p["sombra_dx"]], [0, 1, p["sombra_dy"]]])
        s = cv2.warpAffine(F, M, (F.shape[1], F.shape[0]))
        s = cv2.GaussianBlur(s, (0, 0), max(0.5, p["sombra_blur"]))
        a = np.clip(s * p["forca_sombra"], 0, 1)[:, :, None]
        out = out * (1 - a)
    # brilho externo (box-shadow 0 0 glow cor)
    if p["forca_glow"] > 0.01 and p["glow"] > 0.5:
        g = cv2.GaussianBlur(F, (0, 0), p["glow"])
        a = np.clip(g * p["forca_glow"], 0, 1)[:, :, None]
        out = out * (1 - a) + np.array(p["cor_glow"], np.float32)[None, None, :] * a
    # miolo: gradiente linear (ângulo CSS: 180 = de cima para baixo)
    Hh, Ww = F.shape
    yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
    ang = math.radians(p["angulo"])
    dx, dy = math.sin(ang), -math.cos(ang)
    t = ((xx - pad - w / 2) * dx + (yy - pad - h / 2) * dy)
    L = abs(w * dx) + abs(h * dy)
    t = np.clip(t / max(1.0, L) + 0.5, 0, 1)[:, :, None]
    cor = np.array(p["cor1"], np.float32)[None, None, :] * (1 - t) + np.array(p["cor2"], np.float32)[None, None, :] * t
    if p["reflexo"] > 0.01:            # reflexo claro em cima (linear-gradient branco → transparente até 45%)
        r = np.clip(1 - (yy - pad) / max(1.0, 0.45 * h), 0, 1)[:, :, None] * p["reflexo"]
        cor = cor * (1 - r) + 255 * r
    Fa = F[:, :, None]
    out = out * (1 - Fa) + cor * Fa
    # brilho de dentro (box-shadow inset 0 0 blur cor)
    if p.get("forca_glow_in", 0) > 0.01 and p.get("glow_in", 0) > 0.5:
        gi = 1 - cv2.GaussianBlur(F, (0, 0), p["glow_in"])
        a = np.clip(gi * p["forca_glow_in"], 0, 1)[:, :, None] * Fa
        out = out * (1 - a) + np.array(p["cor_glow"], np.float32)[None, None, :] * a
    # borda
    if p["borda"] > 0.3:
        k = max(1, int(round(p["borda"])))
        dentro = cv2.erode((F > 0.5).astype(np.uint8), np.ones((2 * k + 1, 2 * k + 1), np.uint8)).astype(np.float32)
        anel = np.clip(F - dentro, 0, 1)[:, :, None]
        out = out * (1 - anel) + np.array(p["cor_borda"], np.float32)[None, None, :] * anel
    return out


def _psnr(a, b, peso=None):
    d = (a.astype(np.float32) - b.astype(np.float32)) ** 2
    mse = float((d.mean(2) * peso).sum() / peso.sum()) if peso is not None else float(d.mean())
    return 10 * math.log10(255 ** 2 / max(mse, 1e-6))


def _recorte(img, caixa, margem=0.35):
    H, W = img.shape[:2]
    x, y, w, h = [float(v) for v in caixa]
    bx0, by0 = int(round(x * W)), int(round(y * H))
    bw, bh = max(4, int(round(w * W))), max(4, int(round(h * H)))
    pad = int(max(4, margem * min(bw, bh) + 4))
    X0, Y0 = bx0 - pad, by0 - pad
    crop = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_REPLICATE)[Y0 + pad:Y0 + pad + bh + 2 * pad, X0 + pad:X0 + pad + bw + 2 * pad]
    return crop, bh, bw, pad


def medir(crop, h, w, pad):
    """Primeiro chute de cada número, direto da imagem."""
    c = crop.astype(np.float32)
    dentro = c[pad + h // 4:pad + 3 * h // 4, pad + w // 6:pad + 5 * w // 6]
    topo = c[pad + 2:pad + max(3, h // 4), pad + w // 6:pad + 5 * w // 6].reshape(-1, 3)
    baixo = c[pad + 3 * h // 4:pad + h - 2, pad + w // 6:pad + 5 * w // 6].reshape(-1, 3)
    esq = c[pad + h // 4:pad + 3 * h // 4, pad + 2:pad + max(3, w // 6)].reshape(-1, 3)
    dir_ = c[pad + h // 4:pad + 3 * h // 4, pad + 5 * w // 6:pad + w - 2].reshape(-1, 3)
    v_tb = np.abs(np.median(topo, 0) - np.median(baixo, 0)).sum()
    v_ed = np.abs(np.median(esq, 0) - np.median(dir_, 0)).sum()
    vertical = v_tb >= v_ed
    cor1 = np.median(topo if vertical else esq, 0); cor2 = np.median(baixo if vertical else dir_, 0)
    borda_px = c[pad:pad + 2, pad + w // 4:pad + 3 * w // 4].reshape(-1, 3)
    cor_borda = np.median(borda_px, 0)
    longe = np.concatenate([c[:max(1, pad // 3)].reshape(-1, 3), c[-max(1, pad // 3):].reshape(-1, 3)])
    fundo = np.median(longe, 0)
    perto = c[pad - max(2, pad // 3):pad - 1, pad + w // 4:pad + 3 * w // 4].reshape(-1, 3) if pad > 3 else longe
    cor_perto = np.median(perto, 0)
    glow_dif = float(np.abs(cor_perto - fundo).sum())
    cor_glow = np.clip(fundo + (cor_perto - fundo) * 3, 0, 255) if glow_dif > 12 else cor_borda
    return dict(cor1=[float(v) for v in cor1], cor2=[float(v) for v in cor2], angulo=180.0 if vertical else 90.0, raio=min(h, w) * 0.2,
                borda=1.5 if float(np.abs(cor_borda - np.median(dentro.reshape(-1, 3), 0)).sum()) > 40 else 0.0,
                cor_borda=[float(v) for v in cor_borda], glow=max(1.0, pad * 0.4), cor_glow=[float(v) for v in cor_glow],
                forca_glow=min(0.9, glow_dif / 120.0), sombra_dx=0.0, sombra_dy=0.0, sombra_blur=2.0, forca_sombra=0.0, reflexo=0.0,
                glow_in=max(1.0, h * 0.15), forca_glow_in=0.0), fundo


def _fundo_sem_botao(crop, h, w, pad):
    """O que está atrás do botão: a borda de fora do recorte espalhada para dentro (inpaint)."""
    m = np.zeros(crop.shape[:2], np.uint8)
    q = max(2, pad // 2)
    m[q:-q, q:-q] = 255
    return cv2.inpaint(crop, m, 5, cv2.INPAINT_TELEA)


PASSOS = dict(raio=(0, None, 3.0), borda=(0, 8, 0.7), glow=(0.5, None, 2.0), forca_glow=(0, 1, 0.1), sombra_dx=(-20, 20, 1.5),
              sombra_dy=(-20, 20, 1.5), sombra_blur=(0.5, 30, 2.0), forca_sombra=(0, 1, 0.1), reflexo=(0, 0.6, 0.06), angulo=(0, 360, 15),
              glow_in=(0.5, 40, 1.5), forca_glow_in=(0, 1, 0.1))


def ajustar(img, caixa, cenarios=300, semente=0):
    """Simula cenários até o desenho CSS bater com a imagem. Devolve dict(params, nota_db, base_db, cenarios, desconhecido)."""
    crop, h, w, pad = _recorte(img, caixa)
    p, _ = medir(crop, h, w, pad)
    fundo = _fundo_sem_botao(crop, h, w, pad)
    peso = np.ones(crop.shape[:2], np.float32)
    peso[pad:pad + h, pad:pad + w] = 0.6       # o texto no meio pesa menos (ele é refeito à parte)
    tx0, ty0 = pad + int(w * 0.18), pad + int(h * 0.25)
    peso[ty0:pad + h - int(h * 0.25), tx0:pad + w - int(w * 0.18)] = 0.05
    nota = lambda q: _psnr(simular(q, h, w, pad, fundo), crop, peso)
    # "o que o CIS já sabia": só miolo + borda + cantos (sem brilho, sombra, reflexo)
    simples = dict(p, forca_glow=0.0, forca_sombra=0.0, reflexo=0.0, forca_glow_in=0.0)
    base_db = nota(simples)
    melhor, mn = dict(p), nota(p)
    rng = np.random.default_rng(semente)
    feitos = 2
    PASSOS["raio"] = (0, min(h, w) / 2, max(1.0, min(h, w) / 12))
    PASSOS["glow"] = (0.5, pad * 1.2, max(1.0, pad / 8))
    escala = 1.0
    while feitos < cenarios:
        melhorou = False
        for k, (lo, hi, st) in PASSOS.items():
            for sinal in (1, -1):
                q = dict(melhor)
                v = q[k] + sinal * st * escala
                q[k] = float(np.clip(v, lo, hi if hi is not None else 1e9))
                if k == "angulo":
                    q[k] = q[k] % 360
                s = nota(q); feitos += 1
                if s > mn + 0.01:
                    melhor, mn, melhorou = q, s, True
                    break
        # cores: média ponderada pelo erro (miolo e brilho)
        for k in ("cor1", "cor2", "cor_borda", "cor_glow"):
            for _ in range(2):
                q = dict(melhor); q[k] = list(np.clip(np.array(q[k]) + rng.normal(0, 18 * escala, 3), 0, 255)); s = nota(q); feitos += 1
                if s > mn + 0.01:
                    melhor, mn, melhorou = q, s, True
        if not melhorou:
            escala *= 0.5
            if escala < 0.1:
                # sorteio largo: escapa de um ótimo local
                q = dict(melhor)
                for k, (lo, hi, st) in PASSOS.items():
                    if rng.random() < 0.4:
                        q[k] = float(np.clip(q[k] + rng.normal(0, st * 4), lo, hi if hi is not None else 1e9))
                s = nota(q); feitos += 1
                if s > mn:
                    melhor, mn = q, s
                escala = 1.0 if rng.random() < 0.3 else escala
                if escala < 0.1 and feitos > cenarios * 0.6:
                    break
    efeitos = []
    if melhor["forca_glow"] > 0.08: efeitos.append("brilho externo")
    if melhor["forca_sombra"] > 0.08: efeitos.append("sombra")
    if melhor["reflexo"] > 0.05: efeitos.append("reflexo interno")
    if melhor.get("forca_glow_in", 0) > 0.08: efeitos.append("brilho interno")
    if melhor["borda"] > 0.6: efeitos.append("borda")
    if np.abs(np.array(melhor["cor1"]) - melhor["cor2"]).sum() > 30: efeitos.append("gradiente")
    return dict(params={k: (round(v, 3) if isinstance(v, float) else [round(float(x), 1) for x in v]) for k, v in melhor.items()},
                nota_db=round(mn, 2), base_db=round(base_db, 2), ganho_db=round(mn - base_db, 2), cenarios=feitos,
                desconhecido=bool(mn < NOTA_CONHECIDO), efeitos=efeitos, tamanho=[w, h])


def _rgb(c, a=None):
    c = [int(round(v)) for v in c][::-1]          # BGR → RGB
    return "rgb(%d %d %d)" % tuple(c) if a is None else "rgb(%d %d %d / %.2f)" % (c[0], c[1], c[2], a)


def css(params, W, h_px):
    """Receita CSS (em cqw, como o resto do site do CIS) a partir dos números."""
    u = lambda px: "%.3fcqw" % (px / W * 100)
    p = params
    fundo = "linear-gradient(%ddeg,%s,%s)" % (round(p["angulo"]), _rgb(p["cor1"]), _rgb(p["cor2"]))
    if p["reflexo"] > 0.01:
        fundo = "linear-gradient(180deg,rgb(255 255 255 / %.2f),rgb(255 255 255 / 0) 45%%)," % p["reflexo"] + fundo
    sombras = []
    if p["forca_glow"] > 0.02:
        sombras.append("0 0 %s %s" % (u(p["glow"] * 2), _rgb(p["cor_glow"], min(1.0, p["forca_glow"]))))
    if p.get("forca_glow_in", 0) > 0.02:
        sombras.append("inset 0 0 %s %s" % (u(p["glow_in"] * 2), _rgb(p["cor_glow"], min(1.0, p["forca_glow_in"]))))
    if p["forca_sombra"] > 0.02:
        sombras.append("%s %s %s rgb(0 0 0 / %.2f)" % (u(p["sombra_dx"]), u(p["sombra_dy"]), u(p["sombra_blur"] * 2), p["forca_sombra"]))
    s = "background:%s;border-radius:%s;" % (fundo, u(p["raio"]))
    s += "border:%s solid %s;" % (u(max(1, p["borda"])), _rgb(p["cor_borda"])) if p["borda"] > 0.3 else "border:none;"
    s += "box-shadow:%s;" % (",".join(sombras) or "none")
    return s


# ------------------------------------------------------------------ aprender (lista, fórmula, receita, regra)
def _situacao(img, caixa, tipo):
    import cerebro_cis as CER
    return CER.conceitos(dict(tipo=tipo, caixa=caixa), img)


def aprender(img, caixa, tipo="botao", origem="", marcado=False, cenarios=300, navegador_rodadas=3):
    W = img.shape[1]
    r = ajustar(img, caixa, cenarios=cenarios)
    # fecha o ciclo no navegador de verdade (o desenho do CSS no navegador é a palavra final)
    try:
        p2, real = conferir_no_navegador(img, caixa, r["params"], rodadas=navegador_rodadas) if navegador_rodadas else (r["params"], None)
    except Exception:
        p2, real = r["params"], None
    if real is not None:
        r["params"], r["nota_navegador_db"] = p2, real
        r["desconhecido"] = bool(real < NOTA_CONHECIDO)
    receita = css(r["params"], W, r["tamanho"][1])
    sit = _situacao(img, caixa, tipo)
    item = dict(quando=time.strftime("%Y-%m-%d %H:%M"), tipo=tipo, origem=origem, marcado_por_voce=bool(marcado), situacao=sit,
                formula=r["params"], receita_css=receita, nota_db=r["nota_db"], nota_navegador_db=r.get("nota_navegador_db"), base_db=r["base_db"], ganho_db=r["ganho_db"],
                cenarios=r["cenarios"], desconhecido=r["desconhecido"], efeitos=r["efeitos"])
    with _TRAVA:
        try:
            d = json.load(open(ARQ, encoding="utf-8"))
        except Exception:
            d = dict(itens=[], regras={})
        d["itens"] = d["itens"][-2000:] + [item]
        # regra: situação (tipo + efeitos vistos) → receita mais recente e sua nota (a melhor fica)
        chave = tipo + ":" + ("+".join(sorted(r["efeitos"])) or "liso")
        atual = d["regras"].get(chave)
        if not atual or r["nota_db"] >= atual.get("nota_db", 0):
            d["regras"][chave] = dict(receita_css=receita, formula=r["params"], nota_db=r["nota_db"], vezes=(atual or {}).get("vezes", 0) + 1)
        else:
            atual["vezes"] = atual.get("vezes", 0) + 1
        os.makedirs(os.path.dirname(ARQ), exist_ok=True)
        with open(ARQ + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        os.replace(ARQ + ".tmp", ARQ)
        _escrever_md(d)
    try:
        import cerebro_cis as CER
        g = CER.grafo()
        with CER._TRAVA:
            g.experiencia(sit + ["efeito:" + e for e in r["efeitos"]], "receita:" + chave, 1.0)
            if r["desconhecido"]:
                g.experiencia(sit, "efeito:desconhecido", 1.0)
        CER.salvar()
    except Exception:
        pass
    return dict(item, regra=chave)


def _escrever_md(d):
    L = ["# Efeitos aprendidos (botões, listas, cartões)", "",
         "Gerado pelo CIS. Cada linha: o que foi visto, a nota do desenho CSS que mais se aproximou (dB, maior = mais parecido),",
         "quanto melhorou em relação ao que o CIS já sabia, e a receita CSS. **Desconhecido** = nem o melhor cenário bateu (< %.0f dB)." % NOTA_CONHECIDO, "",
         "## Regras (situação → receita)", ""]
    for k, v in sorted(d["regras"].items(), key=lambda kv: -kv[1].get("vezes", 0)):
        L.append("- **%s** (%d×, %.1f dB): `%s`" % (k, v.get("vezes", 0), v.get("nota_db", 0), v["receita_css"]))
    L += ["", "## Últimos exemplos", ""]
    for it in d["itens"][-40:][::-1]:
        L.append("- %s · %s%s · %s · %.1f dB (+%.1f) · %d cenários%s" % (it["quando"], it["tipo"], " (marcado por você)" if it.get("marcado_por_voce") else "",
                                                                   ", ".join(it["efeitos"]) or "liso", it["nota_db"], it["ganho_db"], it["cenarios"],
                                                                   " · **DESCONHECIDO**" if it["desconhecido"] else ""))
    with open(MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def regras():
    try:
        return json.load(open(ARQ, encoding="utf-8")).get("regras", {})
    except Exception:
        return {}


# ------------------------------------------------------------------ conferir no NAVEGADOR de verdade (fecha o ciclo)
def _png_data(im):
    import base64
    ok, b = cv2.imencode(".png", im)
    return "data:image/png;base64," + base64.b64encode(b.tobytes()).decode()


def _css_px(params):
    """Receita em px (para a página de teste, 1 px = 1 px do recorte)."""
    import re
    return re.sub(r"([\d.]+)cqw", lambda m: "%.2fpx" % (float(m.group(1))), css(params, 100.0, 0))


def conferir_no_navegador(img, caixa, params, rodadas=3, por_foto=16, semente=1, log=None):
    """Desenha a receita (e variações dela) no navegador de verdade, fotografa e fica com a que mais bate.
    Cada foto testa `por_foto` cenários lado a lado. Devolve (params, nota_db_real) ou (params, None) sem navegador."""
    import tempfile
    import calibrar as C
    nav = C.EDGE if os.path.isfile(C.EDGE or "") else None
    if not nav:
        try:
            import plataforma as PLAT
            nav = PLAT.navegador()
        except Exception:
            nav = None
    if not nav:
        return params, None
    C.EDGE = nav
    crop, h, w, pad = _recorte(img, caixa)
    fundo = _fundo_sem_botao(crop, h, w, pad)
    TH, TW = crop.shape[:2]
    peso = np.ones((TH, TW), np.float32)
    tx0, ty0 = pad + int(w * 0.18), pad + int(h * 0.25)
    peso[ty0:pad + h - int(h * 0.25), tx0:pad + w - int(w * 0.18)] = 0.05
    rng = np.random.default_rng(semente)
    melhor, mn = dict(params), None
    cols = 4
    fundo_url = _png_data(fundo)
    tmp = tempfile.mkdtemp(prefix="cis_efeito_")
    for rd in range(rodadas):
        cands = [dict(melhor)]
        while len(cands) < por_foto:
            q = dict(melhor)
            for k, (lo, hi, st) in PASSOS.items():
                if k in ("angulo",) or rng.random() < 0.5:
                    continue
                q[k] = float(np.clip(q[k] * (1 + rng.normal(0, 0.25)) + rng.normal(0, st * 0.5), lo, hi if hi is not None else 1e9))
            cands.append(q)
        linhas = (len(cands) + cols - 1) // cols
        Wp, Hp = TW * cols, TH * linhas
        tiles = "".join('<div style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;background:url(%s) 0 0/100%% 100%%">'
                        '<div style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;box-sizing:border-box;%s"></div></div>'
                        % ((i % cols) * TW, (i // cols) * TH, TW, TH, fundo_url, pad, pad, w, h, _css_px(q)) for i, q in enumerate(cands))
        html = '<!doctype html><html><body style="margin:0;background:#000;width:%dpx;height:%dpx;overflow:hidden">%s</body></html>' % (Wp, Hp, tiles)
        arq = os.path.join(tmp, "t%d.html" % rd)
        open(arq, "w", encoding="utf-8").write(html)
        foto = C.fotografar("file:///" + arq.replace("\\", "/").lstrip("/"), Wp, Hp, os.path.join(tmp, "t%d.png" % rd), os.path.join(tmp, "perfil"))
        if foto is None:
            break
        for i, q in enumerate(cands):
            t = foto[(i // cols) * TH:(i // cols + 1) * TH, (i % cols) * TW:(i % cols + 1) * TW]
            s = _psnr(t, crop, peso)
            if mn is None or s > mn + 0.01:
                melhor, mn = q, s
        if log:
            log("rodada %d no navegador: %.1f dB" % (rd + 1, mn or 0))
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return melhor, (round(mn, 2) if mn is not None else None)
