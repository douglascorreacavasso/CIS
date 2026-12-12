# -*- coding: utf-8 -*-
"""RÉGUA DO DOUG para a marca d'água do CIS (Claude/Opus, rodada 8, 30/11/2026). Trabalho do Claude: não é aprendizado
autônomo do CIS nem do Nerael. Calibrada nas 289 marcações que o doug fez na galeria da rodada 7 (30/11 20:14).

Entrada: I (com marca), R (o que o CIS tirou) e O (original sem marca), BGR uint8 do mesmo tamanho.
  medidas(I, R, O)  -> dicionário de medidas (sobra, fantasma na borda e no anel, borrão, mancha escura, mexeu...)
  julgar(I, R, O)   -> (veredito, nota 0..1, motivo)   veredito em aprovado / revisar / reprovado / sutil
A marca é o conjunto dos pixels em que I e O diferem mais de 14 tons (o que o olho vê). Marca quase invisível dá
"sutil" (o doug: "testes com marcas de água muito sutis são praticamente desnecessários").
As medidas são feitas na escala de 256 px (a da galeria que o doug olhou): imagem maior é reduzida antes.

(Rodada 10, Claude/Opus, 06/12/2026) RISQUINHO: o doug vê, depois de tirar a marca, um traço fino que segue a borda da
forma (contorno escuro/negativo ou claro) ou marca fraca na beira. risquinho(I, R, O) mede, na escala de até 512 px (a da
galeria da prova comum), a fração da borda da marca (a linha de 1 px dos dois lados do contorno) que tem resíduo
(|R - O| > 10 tons depois de uma média de ~3 px, gaussiana sigma 1: o traço é coerente, o chuvisco do JPEG
some na média) a até 1 px; separado em escuro (R mais escuro que o original) e claro. Entra nas medidas
(risq, risq_esc, risq_cla), no motivo do julgamento e no "aprovado" (risq <= APROVA['risq']); a nota calibrada nas
marcações do doug NÃO mudou (ele ainda não marcou risquinho de propósito para recalibrar)."""
import numpy as np
import cv2

LADO = 256
VERSAO = "doug_r7_v1+risquinho_r10"


def _k(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def _reduz(im):
    h, w = im.shape[:2]
    e = LADO / float(max(h, w))
    if e >= 0.999:
        return im
    return cv2.resize(im, (max(1, int(round(w * e))), max(1, int(round(h * e)))), interpolation=cv2.INTER_AREA)


def _grad(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))


def _jpeg(im, q=86):
    return cv2.imdecode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])[1], cv2.IMREAD_COLOR)


RISQ = dict(lado=512, lim=10, borda=1, zona=2, perto=1, sg=1.0)


def risquinho(I, R, O, jpeg=True, mapa=False):
    """(Rodada 10) Fração da borda da marca com resíduo fino. Devolve dict(risq, risq_esc, risq_cla, borda_px[, mapa])."""
    h, w = I.shape[:2]
    e = RISQ["lado"] / float(max(h, w))
    if e < 0.999:
        I, R, O = [cv2.resize(x, (max(1, int(round(w * e))), max(1, int(round(h * e)))), interpolation=cv2.INTER_AREA) for x in (I, R, O)]
    if jpeg:
        I, R, O = _jpeg(I), _jpeg(R), _jpeg(O)
    Ii, Ri, Oi = I.astype(np.int16), R.astype(np.int16), O.astype(np.int16)
    m = (np.abs(Ii - Oi).max(2) > 14).astype(np.uint8)
    out = dict(risq=0.0, risq_esc=0.0, risq_cla=0.0, borda_px=0)
    if m.sum() < 30:
        if mapa:
            out["mapa"] = np.zeros(m.shape, np.int8)
        return out
    borda = (cv2.dilate(m, _k(RISQ["borda"])) > 0) & ~(cv2.erode(m, _k(RISQ["borda"])) > 0)
    zona = (cv2.dilate(m, _k(RISQ["zona"])) > 0) & ~(cv2.erode(m, _k(RISQ["zona"])) > 0)
    d = (Ri - Oi).astype(np.float32)
    if RISQ.get("sg"):   # o traço é coerente ao longo da borda; o chuvisco do JPEG some na média de ~3 px
        d = cv2.GaussianBlur(d, (0, 0), RISQ["sg"])
    lim = RISQ["lim"]
    res = (np.abs(d).max(2) > lim) & zona
    dl = d.mean(2)
    esc = res & (dl < -0.6 * lim)
    cla = res & (dl > 0.6 * lim)
    perto = lambda x: cv2.dilate(x.astype(np.uint8), _k(RISQ["perto"])) > 0
    nb = float(borda.sum())
    out.update(risq=float(perto(res)[borda].sum() / nb), risq_esc=float(perto(esc)[borda].sum() / nb),
               risq_cla=float(perto(cla)[borda].sum() / nb), borda_px=int(nb))
    if mapa:
        mp = np.zeros(m.shape, np.int8)
        mp[borda & perto(res)] = 3
        mp[borda & perto(cla)] = 1
        mp[borda & perto(esc)] = 2
        out["mapa"] = mp
    return out


def medidas(I, R, O, jpeg=True):
    """jpeg=True: as três imagens passam pelo mesmo JPEG 86 da galeria (o doug julgou olhando o JPEG da galeria)."""
    rq = risquinho(I, R, O, jpeg=jpeg)
    I, R, O = _reduz(I), _reduz(R), _reduz(O)
    if jpeg:
        I, R, O = _jpeg(I), _jpeg(R), _jpeg(O)
    Ii, Ri, Oi = I.astype(np.int16), R.astype(np.int16), O.astype(np.int16)
    dIO = np.abs(Ii - Oi).max(2)
    dRO = np.abs(Ri - Oi).max(2)
    dRI = np.abs(Ri - Ii).max(2)
    marca = dIO > 14
    npx = int(marca.sum())
    tot = dIO.size
    f = dict(px=npx, px_frac=npx / float(tot))
    if npx < 20:
        f.update(vis=0.0, sobra=0.0, sobra30=0.0, resto=0.0, borda=0.0, anel=0.0, mexeu=0.0, borrao=0.0, escuro=0.0,
                 claro=0.0, fora=0.0, gfant=0.0, pico=0.0)
        f.update(risq=rq["risq"], risq_esc=rq["risq_esc"], risq_cla=rq["risq_cla"])
        return f
    m8 = marca.astype(np.uint8)
    miolo = cv2.erode(m8, _k(1)) > 0
    banda = marca & ~miolo                                   # beira da letra
    anel = (cv2.dilate(m8, _k(3)) > 0) & ~marca              # 1 a 3 px fora da marca
    perto = cv2.dilate(m8, _k(3)) > 0
    longe = cv2.dilate(m8, _k(9)) == 0
    f["vis"] = float(dIO[marca].mean())
    f["sobra"] = float((dRO[marca] > 14).mean())
    f["sobra30"] = float((dRO[marca] > 30).mean())
    # quanto da marca ficou (projeção do que sobrou na marca original, com sinal): 1 = nada saiu, 0 = saiu tudo
    a = (Ii - Oi).astype(np.float32)[perto]
    b = (Ri - Oi).astype(np.float32)[perto]
    f["resto"] = float(np.clip((a * b).sum() / max(1.0, (a * a).sum()), -1, 2))
    f["borda"] = float((dRO[banda] > 14).mean()) if banda.any() else 0.0
    f["anel"] = float((dRO[anel] > 10).mean()) if anel.any() else 0.0
    f["mexeu"] = float((dRI[marca] > 8).mean())
    gO, gR = _grad(O), _grad(R)
    temO = perto & (gO > 40)
    f["borrao"] = float(((gO - gR) > 40)[temO].mean()) if temO.any() else 0.0
    f["escuro"] = float(((Oi.mean(2) - Ri.mean(2)) > 10)[marca].mean())
    f["claro"] = float(((Ri.mean(2) - Oi.mean(2)) > 10)[marca].mean())
    f["fora"] = float((dRI[longe] > 10).sum()) / float(npx)
    # contorno fantasma: borda que sobra no resultado onde a foto não tem borda (a marca desenha um contorno)
    gI = _grad(I)
    nova = (gR - gO) > 25
    f["gfant"] = float(nova[perto & (gI > 40)].mean()) if (perto & (gI > 40)).any() else 0.0
    f["pico"] = float(np.percentile(dRO[perto], 95))
    f.update(risq=rq["risq"], risq_esc=rq["risq_esc"], risq_cla=rq["risq_cla"])
    return f


# --- decisão (calibrada nas 289 marcações do doug na galeria da rodada 7; ver opus\RELATORIO_RODADA8.md) -------------
# Logística (pesos de classe equilibrados) sobre a raiz de 4 medidas, todas com peso negativo (quanto mais, pior):
#   gfant = contorno fantasma (borda nova que a marca deixou), anel = mudou em volta da marca, claro = ficou mais claro
#   que a foto (marca branca que sobrou), sobra = parte da marca a mais de 14 tons do original.
# Validação cruzada (10 dobras × 5): AUC 0,908; com corte 0,7: 91,3% de concordância nas 3 classes (264 de 289);
# a régua antiga do feedback (extração boa e dB) concordava em 48,1% (139 de 289).
PESOS = dict(gfant=-4.68, anel=-3.8094, claro=-5.8238, sobra=-3.5184)
BIAS = 6.9285
CORTE = dict(vis_min=12.0, px_min=0.004, revisar=0.7)
# aprovado (o doug aprovou 3 de 289): quase nada sobra, sem contorno, sem anel, sem clarão/mancha e sem borrão
APROVA = dict(sobra=0.15, gfant=0.04, anel=0.03, claro=0.02, escuro=0.05, borrao=0.01,
              risq=0.03)   # (rodada 10) risquinho: todos os 14 aprovados da prova comum de 06/12 tinham <= 2% da borda


def nota(f):
    """Nota contínua 0..1: chance de o doug NÃO reprovar (1 = limpo para o olho dele)."""
    z = BIAS + sum(w * np.sqrt(max(0.0, f[k])) for k, w in PESOS.items())
    return float(1.0 / (1.0 + np.exp(-z)))


def aprova(f):
    return all(f.get(k, 0.0) <= v for k, v in APROVA.items())


def julgar(I, R, O, f=None, jpeg=True):
    """-> (veredito, nota, motivo, medidas). veredito: aprovado / revisar / reprovado / sutil."""
    f = f or medidas(I, R, O, jpeg=jpeg)
    if f["px_frac"] < CORTE["px_min"] or f["vis"] < CORTE["vis_min"]:
        return "sutil", 1.0, "marca quase invisível (não conta)", f
    n = nota(f)
    det = "sobra %.0f%%, contorno fantasma %.0f%%, anel %.0f%%, clarão %.0f%%" % (100 * f["sobra"], 100 * f["gfant"], 100 * f["anel"], 100 * f["claro"])
    if "risq" in f:   # (rodada 10) risquinho: traço fino na borda da forma
        det += ", risquinho %.0f%% da borda (escuro %.0f%%, claro %.0f%%)" % (100 * f["risq"], 100 * f["risq_esc"], 100 * f["risq_cla"])
    if n < CORTE["revisar"]:
        return "reprovado", n, "régua do doug %.2f: %s" % (n, det), f
    if aprova(f):
        return "aprovado", n, "régua do doug %.2f: quase nada sobrou (%s)" % (n, det), f
    return "revisar", n, "régua do doug %.2f: sobra pouco, mas %s" % (n, det), f
