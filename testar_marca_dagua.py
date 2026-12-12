# -*- coding: utf-8 -*-
"""Banco de testes da remoção de marca d'água (12/11): 5 "atacantes" criam marcas difíceis em fotos limpas,
a ferramenta tenta tirar, e a nota é comparada com a foto original (que o teste conhece e a ferramenta não).

  python testar_marca_dagua.py 2000            # 2000 cenários (padrão 500)
  python testar_marca_dagua.py 10000 --pasta minhas_fotos

Atacantes:
  1 texto     texto branco semitransparente (fontes, tamanhos, opacidade 15-75%)
  2 logo      logotipo colorido (círculo/estrela/anel + sigla), opacidade 20-90%
  3 mosaico   o mesmo texto repetido em diagonal pela foto toda
  4 contorno  texto com contorno escuro ou sombra (duas camadas: clara e escura)
  5 sujo      marca + JPEG forte, opacidade em degradê, foto com textura carregada
Comparação dentro da área da marca: nada (foto marcada), inpaint do OpenCV (borra) e a ferramenta.
"""
import glob
import json
import os
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np

from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
import marca_dagua as MD  # noqa: E402
import restaurador as RS  # noqa: E402

FONTES = [cv2.FONT_HERSHEY_SIMPLEX, cv2.FONT_HERSHEY_DUPLEX, cv2.FONT_HERSHEY_TRIPLEX, cv2.FONT_HERSHEY_COMPLEX,
          cv2.FONT_HERSHEY_PLAIN, cv2.FONT_ITALIC | cv2.FONT_HERSHEY_SIMPLEX]
PALAVRAS = ["SAMPLE", "© FOTO", "Shutter", "PREVIEW", "marca", "STOCK 24", "Douglas", "www.site.com", "DEMO", "@perfil"]
FOTOS = []


def _textura(rng, s=256):
    """Foto sintética com textura carregada (ruído fractal colorido + bordas)."""
    out = np.zeros((s, s, 3), np.float32)
    for k in (4, 8, 16, 32, 64):
        n = rng.random((k, k, 3)).astype(np.float32)
        out += cv2.resize(n, (s, s), interpolation=cv2.INTER_CUBIC) * (64.0 / k) ** 0.5
    out = (out - out.min()) / (np.ptp(out) + 1e-6) * 255
    for _ in range(rng.integers(2, 6)):
        c = tuple(int(v) for v in rng.integers(0, 255, 3))
        cv2.line(out, tuple(int(v) for v in rng.integers(0, s, 2)), tuple(int(v) for v in rng.integers(0, s, 2)), c, int(rng.integers(1, 6)))
    return out.astype(np.uint8)


def foto(rng, s=256):
    if FOTOS and rng.random() < 0.7:
        im = FOTOS[rng.integers(len(FOTOS))]
        H, W = im.shape[:2]
        e = rng.uniform(0.35, 1.0) * min(1.0, min(H, W) / 300.0)
        im2 = cv2.resize(im, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 1 else im
        H, W = im2.shape[:2]
        if H > s and W > s:
            y, x = rng.integers(0, H - s), rng.integers(0, W - s)
            return im2[y:y + s, x:x + s].copy()
    return _textura(rng, s)


def _texto(rng, s, alfa, mosaico=False):
    m = np.zeros((s, s), np.uint8)
    txt = PALAVRAS[rng.integers(len(PALAVRAS))]
    f = FONTES[rng.integers(len(FONTES))]
    esc = rng.uniform(0.6, 1.6)
    esp = int(rng.integers(1, 4))
    (tw, th), _ = cv2.getTextSize(txt, f, esc, esp)
    if mosaico:
        ang = rng.uniform(-35, 35)
        pad = np.zeros((s * 2, s * 2), np.uint8)
        passo_x, passo_y = tw + int(rng.integers(20, 60)), th * 3 + int(rng.integers(10, 40))
        for yy in range(0, 2 * s, passo_y):
            for xx in range((yy // passo_y % 2) * passo_x // 2, 2 * s, passo_x):
                cv2.putText(pad, txt, (xx, yy + th), f, esc, 255, esp, cv2.LINE_AA)
        R = cv2.getRotationMatrix2D((s, s), ang, 1)
        m = cv2.warpAffine(pad, R, (2 * s, 2 * s))[s // 2:s // 2 + s, s // 2:s // 2 + s]
        m = m.astype(np.float32) / 255.0
    else:
        x = int(rng.integers(5, max(6, s - tw - 5))); y = int(rng.integers(th + 5, s - 5))
        cv2.putText(m, txt, (x, y), f, esc, 255, esp, cv2.LINE_AA)
        m = m.astype(np.float32) / 255.0
    return np.clip(m, 0, 1) * alfa


def _logo(rng, s, alfa):
    m = np.zeros((s, s), np.uint8)
    cx, cy, r = int(rng.integers(50, s - 50)), int(rng.integers(50, s - 50)), int(rng.integers(14, 40))
    t = rng.integers(3)
    if t == 0:
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
        cv2.putText(m, "CX", (cx - r // 2, cy + r // 4), cv2.FONT_HERSHEY_DUPLEX, r / 30.0, 0, 2, cv2.LINE_AA)
    elif t == 1:
        pts = [(cx + r * np.cos(a) * (1 if i % 2 == 0 else 0.45), cy + r * np.sin(a) * (1 if i % 2 == 0 else 0.45))
               for i, a in enumerate(np.linspace(-np.pi / 2, 1.5 * np.pi, 11)[:-1])]
        cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_AA)
    else:
        cv2.circle(m, (cx, cy), r, 255, max(3, r // 4), cv2.LINE_AA)
        cv2.putText(m, "LOGO", (cx + r + 4, cy + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 255, 2, cv2.LINE_AA)
    return np.clip(m.astype(np.float32) / 255.0, 0, 1) * alfa


_LOGO_REAL = []


def _logo_real_mosaico(rng, s):
    """(22/11, doug: fotos do Titanic com "Photopark") a logo de verdade (molde do carimbo, aprendizado/marca_treino) repetida
    em grade desencontrada, com cópias CORTADAS nas bordas, tamanho, giro e força variados. É o caso que mais falha."""
    if not _LOGO_REAL:
        arq = os.environ.get("CIS_MARCA_LOGO_REAL")
        if not arq or not os.path.isfile(arq):
            return None
        d = np.load(arq)
        T = d["T"].astype(np.float32)
        _LOGO_REAL.append(T / max(1e-6, float(T.max())))
    T = _LOGO_REAL[0]
    e = rng.uniform(0.22, 0.5) * s / max(T.shape)
    t = cv2.resize(T, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    th, tw = t.shape
    pad = np.zeros((s * 2, s * 2), np.float32)
    px, py = tw + int(rng.integers(4, max(5, tw // 2))), th + int(rng.integers(4, max(5, th // 2)))
    for k, yy in enumerate(range(0, 2 * s - th, py)):
        for xx in range((k % 2) * px // 2, 2 * s - tw, px):
            pad[yy:yy + th, xx:xx + tw] = np.maximum(pad[yy:yy + th, xx:xx + tw], t)
    R = cv2.getRotationMatrix2D((s, s), rng.uniform(-12, 12), 1)
    ox, oy = int(rng.integers(0, s // 2)), int(rng.integers(0, s // 2))
    m = cv2.warpAffine(pad, R, (2 * s, 2 * s))[oy:oy + s, ox:ox + s]
    return np.clip(m, 0, 1) * rng.uniform(0.25, 0.6)


def cenario(sem):
    rng = np.random.default_rng(sem)
    tipo = ["texto", "logo", "mosaico", "contorno", "sujo"][sem % 5]
    if sem >= 200000 and os.environ.get("CIS_MARCA_LOGO_REAL") and (sem * 7919) % 100 < 35:
        tipo = "logo_real"
    # (22/11) FOCO NO FRACO: o treino massivo passa pesos por tipo (o que foi pior na prova e o que o doug reprovou
    # aparece mais); só no treino, nunca na prova nem na busca. Sorteio pela semente (não gasta o rng da foto).
    if 200000 <= sem < 900000 and os.environ.get("CIS_PESOS_TIPO"):
        try:
            pesos = {k: float(v) for k, v in json.loads(os.environ["CIS_PESOS_TIPO"]).items() if float(v) > 0}
            if not os.environ.get("CIS_MARCA_LOGO_REAL"):
                pesos.pop("logo_real", None)
            if pesos:
                u = ((sem * 2654435761) % 1000003) / 1000003.0 * sum(pesos.values())
                for k in sorted(pesos):
                    u -= pesos[k]
                    if u <= 0:
                        tipo = k
                        break
        except Exception:
            pass
    J = foto(rng)
    s = J.shape[0]
    I = J.astype(np.float32)
    if tipo == "texto":
        a = _texto(rng, s, rng.uniform(0.15, 0.75)); W = np.full(3, 255.0)
        I = a[..., None] * W + (1 - a[..., None]) * I
    elif tipo == "logo":
        a = _logo(rng, s, rng.uniform(0.2, 0.9)); W = rng.integers(0, 255, 3).astype(np.float32)
        I = a[..., None] * W + (1 - a[..., None]) * I
    elif tipo == "mosaico":
        a = _texto(rng, s, rng.uniform(0.12, 0.5), mosaico=True); W = np.full(3, 255.0)
        I = a[..., None] * W + (1 - a[..., None]) * I
    elif tipo == "logo_real":
        a = _logo_real_mosaico(rng, s)
        if a is None:
            a = _texto(rng, s, rng.uniform(0.12, 0.5), mosaico=True)
        W = np.full(3, 255.0) if rng.random() < 0.8 else np.full(3, float(rng.integers(0, 60)))
        I = a[..., None] * W + (1 - a[..., None]) * I
    elif tipo == "contorno":
        a = _texto(rng, s, 1.0)
        al = rng.uniform(0.3, 0.7)
        sombra = cv2.GaussianBlur(cv2.dilate(a, MD._ker(1)), (0, 0), 1.0) if rng.random() < 0.5 else \
            np.roll(np.roll(a, 2, 0), 2, 1)
        sombra = np.clip(sombra - a, 0, 1) * al * 0.8
        I = sombra[..., None] * 0 + (1 - sombra[..., None]) * I
        I = (a * al)[..., None] * 255 + (1 - (a * al)[..., None]) * I
        a = np.maximum(a * al, sombra)
        W = np.full(3, 255.0)
    else:
        a = _texto(rng, s, 1.0)
        grad = np.linspace(rng.uniform(0.15, 0.4), rng.uniform(0.45, 0.8), s, dtype=np.float32)[None, :]
        a = a * grad; W = np.full(3, 255.0)
        I = a[..., None] * W + (1 - a[..., None]) * I
    I = np.clip(I, 0, 255).astype(np.uint8)
    if tipo == "sujo" or rng.random() < 0.3:
        q = int(rng.integers(55, 85)) if tipo == "sujo" else int(rng.integers(80, 95))
        I = cv2.imdecode(cv2.imencode(".jpg", I, [cv2.IMWRITE_JPEG_QUALITY, q])[1], cv2.IMREAD_COLOR)
    verdade = (a > 0.03).astype(np.uint8) * 255
    return tipo, J, I, verdade, rng


def psnr(a, b, m):
    d = (a.astype(np.float32) - b.astype(np.float32))[m > 0]
    e = float(np.mean(d * d)) if d.size else 0.0
    return 99.0 if e < 1e-6 else 10 * np.log10(255.0 ** 2 / e)


def rodar_um(args):
    sem, conf = args
    for k, v in conf.items():
        if k in MD.CONF:
            MD.CONF[k] = v
        if k in MD.CONF_ESC:
            MD.CONF_ESC[k] = v
    tipo, J, I, verdade, rng = cenario(sem)
    if not verdade.any():
        return None
    area = cv2.dilate(verdade, MD._ker(2))
    # pessoa: pincelada folgada por cima (mosaico: só uma das cópias, o resto a ferramenta acha sozinha)
    alvo = verdade
    if tipo == "mosaico":
        n, lab, st, cen = cv2.connectedComponentsWithStats(cv2.dilate(verdade, MD._ker(6)))
        if n > 2:
            k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            alvo = ((lab == k) * 255).astype(np.uint8) & verdade
    pincel = cv2.dilate(alvo, MD._ker(int(rng.integers(3, 9))))
    t = time.time()
    esc = MD.escanear(I, pincel)
    out, info = MD.limpar(I, esc["mascara"], repetir=(tipo == "mosaico") or conf.get("repetir_sempre", False),
                          limiar=conf.get("limiar", 0.45), pincel=pincel)
    dt = time.time() - t
    inp = cv2.inpaint(I, cv2.dilate(esc["mascara"] if esc["mascara"].any() else pincel, MD._ker(2)), 4, cv2.INPAINT_TELEA)
    inter = ((esc["mascara"] > 0) & (verdade > 0)).sum(); uni = ((esc["mascara"] > 0) | (verdade > 0)).sum()
    alvo_area = cv2.dilate(alvo, MD._ker(2))
    return dict(tipo=tipo, nada=psnr(I, J, area), inpaint=psnr(inp, J, area), ferramenta=psnr(out, J, area),
                ferramenta_alvo=psnr(out, J, alvo_area), iou=float(inter) / max(1, uni), seg=dt,
                piorou=psnr(out, I, (cv2.dilate(verdade, MD._ker(4)) == 0).astype(np.uint8)) < 40,
                com_verdade=psnr(MD.tirar_camada(I, alvo)[0], J, alvo_area) if conf.get("oraculo") else 0.0,
                alvo_ferr=psnr(out, J, alvo_area))


def rodar_motores(args):
    """Todos os motores no mesmo cenário: medidas do auditor + nota verdadeira de cada um (para treinar/avaliar)."""
    sem, conf = args
    tipo, J, I, verdade, rng = cenario(sem)
    if not verdade.any():
        return None
    alvo = verdade
    if tipo == "mosaico":
        n, lab, st, cen = cv2.connectedComponentsWithStats(cv2.dilate(verdade, MD._ker(6)))
        if n > 2:
            k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            alvo = ((lab == k) * 255).astype(np.uint8) & verdade
    pincel = cv2.dilate(alvo, MD._ker(int(rng.integers(3, 9))))
    esc = MD.escanear(I, pincel)
    if not esc["mascara"].any():
        return None
    out, rel, cands = RS.restaurar(I, esc["mascara"])
    area = cv2.dilate(alvo, MD._ker(2))
    reais = {k: psnr(c[0], J, area) for k, c in cands.items()}
    return dict(tipo=tipo, medidas=rel["medidas"], reais=reais, escolhido=rel["escolhido"], nada=psnr(I, J, area),
                fora=psnr(out, I, (cv2.dilate(verdade, MD._ker(4)) == 0).astype(np.uint8)))


def treinar_ou_avaliar(n, inicio, treinar):
    with Pool(max(1, (os.cpu_count() or 2)), initializer=carregar, initargs=(None if "--pasta" not in sys.argv else sys.argv[sys.argv.index("--pasta") + 1],)) as pool:
        res = []
        for k, r in enumerate(pool.imap_unordered(rodar_motores, [(s, {}) for s in range(inicio, inicio + n)], chunksize=4)):
            if r:
                res.append(r)
            if (k + 1) % max(1, n // 10) == 0:
                print("  %d%% (%d de %d)" % (100 * (k + 1) // n, k + 1, n), flush=True)
    if treinar:
        d = {}
        for k in RS.MOTORES:
            X = [r["medidas"][k] for r in res if k in r["medidas"]]
            y = [r["reais"][k] for r in res if k in r["reais"]]
            if X:
                d["X_" + k] = np.array(X, np.float32); d["y_" + k] = np.minimum(np.array(y, np.float32), 60)
        os.makedirs(RS.APR, exist_ok=True)
        np.savez_compressed(RS.ARQ_SINT, **d)
        print("seletor treinado com %d cenários -> %s" % (len(res), RS.ARQ_SINT))
        return res
    print("%-9s %5s %7s %s" % ("atacante", "n", "nada", "  ".join("%9s" % k[:9] for k in RS.MOTORES) + "   ESCOLHA  MELHOR-POSSÍVEL"))
    for tp in ["texto", "logo", "mosaico", "contorno", "sujo", "TODOS"]:
        rr = [r for r in res if tp == "TODOS" or r["tipo"] == tp]
        if not rr:
            continue
        linha = []
        for k in RS.MOTORES:
            v = [r["reais"][k] for r in rr if k in r["reais"]]
            linha.append("%9.2f" % np.median(v) if v else "%9s" % "-")
        esc = np.median([r["reais"][r["escolhido"]] for r in rr])
        best = np.median([max(r["reais"].values()) for r in rr])
        print("%-9s %5d %7.2f %s   %7.2f  %7.2f" % (tp, len(rr), np.median([r["nada"] for r in rr]), "  ".join(linha), esc, best))
    from collections import Counter
    print("motor escolhido:", dict(Counter(r["escolhido"] for r in res)))
    print("mexeu fora da marca (PSNR<40 fora):", "%.1f%%" % (100 * np.mean([r["fora"] < 40 for r in res])))
    return res


def carregar(pasta=None):
    try:                                   # cada processo usa 1 núcleo (a LaMa sozinha pegaria todos e trava)
        import torch
        torch.set_num_threads(1)
    except Exception:
        pass
    if FOTOS:
        return
    arqs = glob.glob(os.path.join(pasta, "**", "*.*"), recursive=True) if pasta else []
    arqs += glob.glob(os.path.join(SAIDAS, "*", "entrada.*"))
    limite = 60
    for extra in [x for x in os.environ.get("CIS_FOTOS_LIMPAS", "").split(";") if x and os.path.isdir(x)]:
        arqs = glob.glob(os.path.join(extra, "*.*")) + arqs          # (22/11) fotos limpas do doug para o treino massivo
        limite = 300
    for a in sorted(arqs, key=lambda x: (0 if os.environ.get("CIS_FOTOS_LIMPAS") and any(x.startswith(e) for e in os.environ["CIS_FOTOS_LIMPAS"].split(";") if e) else 1, x))[:limite]:
        im = cv2.imread(a) if a.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")) else None
        if im is not None and min(im.shape[:2]) >= 260:
            FOTOS.append(im)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 500
    pasta = sys.argv[sys.argv.index("--pasta") + 1] if "--pasta" in sys.argv else None
    inicio = int(sys.argv[sys.argv.index("--inicio") + 1]) if "--inicio" in sys.argv else 0
    conf = json.loads(sys.argv[sys.argv.index("--conf") + 1]) if "--conf" in sys.argv else {}
    carregar(pasta)
    if "--treinar" in sys.argv or "--avaliar" in sys.argv:
        return treinar_ou_avaliar(n, inicio, "--treinar" in sys.argv)
    t = time.time()
    with Pool(max(1, (os.cpu_count() or 2)), initializer=carregar, initargs=(pasta,)) as pool:
        res = [r for r in pool.imap_unordered(rodar_um, [(s, conf) for s in range(inicio, inicio + n)], chunksize=8) if r]
    print("%d cenários em %.0fs (%d fotos de base + texturas)" % (len(res), time.time() - t, len(FOTOS)))
    print("%-9s %5s %8s %8s %10s %6s %6s" % ("atacante", "n", "nada", "inpaint", "ferramenta", "IoU", "s/img"))
    tab = {}
    for tp in ["texto", "logo", "mosaico", "contorno", "sujo", "TODOS"]:
        rr = [r for r in res if tp == "TODOS" or r["tipo"] == tp]
        if not rr:
            continue
        md = lambda k: float(np.median([r[k] for r in rr]))
        ganhou = float(np.mean([r["ferramenta"] > r["inpaint"] for r in rr]))
        tab[tp] = dict(n=len(rr), nada=md("nada"), inpaint=md("inpaint"), ferramenta=md("ferramenta"), iou=md("iou"),
                       seg=md("seg"), venceu_inpaint=ganhou, piorou_fora=float(np.mean([r["piorou"] for r in rr])))
        tab[tp]["oraculo"] = md("com_verdade"); tab[tp]["alvo"] = md("alvo_ferr")
        print("%-9s %5d %8.2f %8.2f %10.2f %6.2f %6.2f   vence o inpaint em %.0f%%, mexeu fora da marca em %.1f%%%s" % (
            tp, len(rr), tab[tp]["nada"], tab[tp]["inpaint"], tab[tp]["ferramenta"], tab[tp]["iou"], tab[tp]["seg"],
            100 * ganhou, 100 * tab[tp]["piorou_fora"],
            "  | com a marca exata: %.2f (mesma área: %.2f)" % (tab[tp]["oraculo"], tab[tp]["alvo"]) if conf.get("oraculo") else ""))
    if "--json" in sys.argv:
        json.dump(tab, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
