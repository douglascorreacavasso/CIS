# -*- coding: utf-8 -*-
"""(01/12/2026, regras gerais tiradas das marcações do doug na tela de aval) O EFEITO VAI NO OBJETO, NÃO NO CONTÊINER.

- Item 6 (galeria de fotos): "o estilo de animação é mais sofisticado; neste caso era apenas uma animação na imagem dela e
  não do contêiner" → cartão/botão que é uma FOTO: a foto cresce dentro da moldura (zoom), a moldura não sobe.
- Item 12 (loja gamer): "animou o contêiner e não as esferas em si" → cartão com ÍCONE + texto (Jogos Digitais, Consoles…):
  o ícone ganha o efeito (cresce e brilha), o cartão só clareia.
- Itens 3, 5, 7, 10 ("faltou efeito no botão", "muito superficiais"): botão comum (pílula com texto) sobe e brilha
  (é o efeito que o doug aprovou no item 10).

classificar(rec, forma) olha o recorte do botão (BGR, já na forma medida) e devolve ("foto"|"icone"|"botao", caixa_do_icone).
Infraestrutura do Claude; não é aprendizado autônomo do Nerael."""
import cv2
import numpy as np


def _fundo(rec, m):
    """cor do fundo do botão: mediana do anel de 3 px por dentro da forma"""
    anel = (m > 0) & ~(cv2.erode(m, np.ones((7, 7), np.uint8)) > 0)
    if anel.sum() < 10:
        anel = m > 0
    return np.median(rec[anel].reshape(-1, 3), axis=0)


def classificar(rec, fx, fy, fw, fh):
    """rec: recorte BGR; (fx,fy,fw,fh): a forma medida do botão dentro do recorte (px)."""
    H, W = rec.shape[:2]
    x0, y0 = max(0, int(fx)), max(0, int(fy))
    x1, y1 = min(W, int(fx + fw)), min(H, int(fy + fh))
    if x1 - x0 < 12 or y1 - y0 < 12:
        return "botao", None
    r = rec[y0:y1, x0:x1]
    h, w = r.shape[:2]
    m = np.full((h, w), 255, np.uint8)
    g = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32)
    # foto: textura fina na maior parte do botão (desvio local alto em muitos pontos, muitas cores)
    media = cv2.blur(g, (5, 5))
    desvio = np.sqrt(np.maximum(0, cv2.blur(g * g, (5, 5)) - media * media))
    textura = float((desvio > 10).mean())
    q = (r // 32).reshape(-1, 3)
    cores = len(np.unique(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]))
    # ícone + texto (vem ANTES da foto: cartão de fundo brilhante com ícone não é foto; item 12): cartão largo com um desenho compacto separado do texto (esquerda ou direita)
    if w / float(h) >= 1.6:
        bg = _fundo(r, m)
        dif = np.abs(r.astype(np.int16) - bg.astype(np.int16)).max(2)
        msk = (dif > 45).astype(np.uint8)
        msk = cv2.dilate(msk, np.ones((5, 5), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(msk)
        cands = []
        # borda/brilho da moldura (encosta em cima ou embaixo e é larga) não conta: nem como ícone nem como vizinho
        def _moldura(s):
            return (s[1] <= 1 or s[1] + s[3] >= h - 1) and s[2] >= 0.5 * w
        for k in range(1, n):
            if _moldura(st[k]):
                continue
            cx, cy, cw, ch, ar = st[k]
            if not (0.35 * h <= ch <= 0.95 * h and 0.55 <= cw / float(ch) <= 1.7 and ar >= 0.18 * cw * ch):
                continue
            centro = (cx + cw / 2.0) / w
            if not (centro <= 0.42 or centro >= 0.75):
                continue
            # separado do resto (texto) por um vão
            outros = [st[j] for j in range(1, n) if j != k and st[j][4] > max(8, 0.05 * ar) and not _moldura(st[j])]
            vao = min([max(o[0] - (cx + cw), cx - (o[0] + o[2])) for o in outros] or [w])
            if vao < 0.12 * cw:
                continue
            cands.append((ar, (x0 + cx, y0 + cy, cw, ch)))
        if cands:
            return "icone", max(cands)[1]
    # foto: textura fina na maior parte do botão e muitas cores (galeria; item 6)
    if textura > 0.6 and cores >= 60 and min(h, w) >= 40:
        return "foto", None
    return "botao", None


# o CSS fica no gerador.py (junto do .botao-img), dentro da string formatada com %%


def decidir(img, els):
    """(01/12) decide o efeito de CADA botão olhando a FAMÍLIA inteira (botões iguais têm o mesmo efeito): classifica cada
    um pelo recorte da caixa e a família fica com a classe da maioria (empate = botão comum). Ícone: quem não achou o próprio
    usa a posição relativa do ícone dos irmãos (mesmo desenho, mesma posição). Grava e["_fx_obj"] = (classe, ícone relativo)."""
    import familia_efeitos as FE
    H, W = img.shape[:2]
    for e in els:
        if e.get("ignorar") or e.get("tipo") not in ("botao", "cartao") or not e.get("caixa"):
            continue
        x, y, w, h = [float(v) for v in e["caixa"][:4]]
        x, y, w, h = x * W, y * H, w * W, h * H
        pad = max(2.0, 0.1 * h)
        x0, y0 = int(max(0, x - pad)), int(max(0, y - pad))
        x1, y1 = int(min(W, x + w + pad)), int(min(H, y + h + pad))
        rec = img[y0:y1, x0:x1]
        if rec.size == 0:
            continue
        q, ic = classificar(rec, x - x0, y - y0, w, h)
        # cartão que o CIS (ou o doug) já sabe que é FOTO (galeria que amplia, "foto" na marcação): foto, sem dúvida
        txt_ = ("%s %s %s" % (e.get("acao") or "", e.get("revisao") or "", e.get("pedido_doug") or "")).lower()
        if e.get("tipo") == "cartao" and ("ampliar" in txt_ or "amplia" in txt_ or "foto" in txt_):
            q, ic = "foto", None
        rel = None
        if ic:
            ix, iy, iw, ih = ic
            rel = ((ix - (x - x0)) / w, (iy - (y - y0)) / h, iw / w, ih / h)
        e["_fx_obj"] = (q, rel)
    for fam in FE.familias(els):
        mem = [e for e in fam if e.get("_fx_obj")]
        if len(mem) < 2:
            continue
        votos = {}
        for e in mem:
            votos[e["_fx_obj"][0]] = votos.get(e["_fx_obj"][0], 0) + 1
        topo = max(votos.values())
        venc = [k for k, v in votos.items() if v == topo]
        classe = venc[0] if len(venc) == 1 else "botao"
        rels = [e["_fx_obj"][1] for e in mem if e["_fx_obj"][0] == "icone" and e["_fx_obj"][1]]
        med = tuple(float(np.median([r[i] for r in rels])) for i in range(4)) if rels else None
        for e in mem:
            if classe == "icone":
                e["_fx_obj"] = ("icone", e["_fx_obj"][1] if e["_fx_obj"][0] == "icone" and e["_fx_obj"][1] else med)
            else:
                e["_fx_obj"] = (classe, None)
