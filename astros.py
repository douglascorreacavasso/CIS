# -*- coding: utf-8 -*-
"""EFEITOS DE ASTROS (10/11 21:28, pedido do Douglas).

1. PLANETA — "nascer do Sol": o lado iluminado do planeta pulsa de leve, bem mais sutil e mais lento que as
   estrelas, como luz de Sol batendo e refletindo. Mede na imagem QUAL lado está aceso (luz acima da mediana do
   disco + a borda de atmosfera), faz uma camada só com essa luz (cor real dele) e o site soma por cima (screen),
   respirando devagar; um brilho na borda acesa corre levemente de um lado para o outro do crescente.
2. GALÁXIA DISTANTE — "atividade": a luz da galáxia (acima do fundo local) é dividida em partes (um lado, o
   outro, o miolo) e cada parte acende um pouco, uma de cada vez, alternando. Bem sutil.
3. GALÁXIA PRÓXIMA — "luz girando nos braços": a imagem NÃO gira (deformaria o desenho detalhado); o que gira é
   uma faixa de luz (máscara cônica) que passa pelos braços, dando a sensação de rotação; o miolo respira; os
   pontos mais claros cintilam.
Tudo é camada por cima da imagem original (a imagem continua no fundo, nítida)."""
import os, json, math
import numpy as np, cv2

PADRAO_PLANETA = dict(efeito="nascer_sol", intensidade=5, periodo=7.0)
PADRAO_GALAXIA = dict(modo="distante", intensidade=5, periodo=9.0, partes=3, giro=40.0, cintilar=True)


def _escrever(caminho, img):
    ok, buf = cv2.imencode(".png", img)
    if ok:
        with open(caminho, "wb") as f:
            f.write(buf.tobytes())


def _luz_acima_do_fundo(rec, k):
    k = max(9, int(k) | 1)
    fundo = cv2.morphologyEx(rec, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    fundo = cv2.GaussianBlur(fundo, (0, 0), k / 4)
    return np.clip(rec.astype(np.float32) - fundo.astype(np.float32), 0, 255)


def luz_planeta(img, cx, cy, r):
    """Camada do lado aceso do planeta (BGRA) + direção da luz (graus, 0 = direita, 90 = baixo) + bbox."""
    H, W = img.shape[:2]
    R = r * 1.12
    x0, y0, x1, y1 = max(0, int(cx - R)), max(0, int(cy - R)), min(W, int(cx + R) + 1), min(H, int(cy + R) + 1)
    rec = img[y0:y1, x0:x1].astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    disco = d <= r
    L = rec.max(axis=2)
    med = float(np.median(L[disco])) if disco.any() else 0
    alto = float(np.percentile(L[disco], 97)) if disco.any() else 255
    aceso = np.clip((L - med) / max(8.0, alto - med), 0, 1) ** 1.2
    # pertinho da borda (atmosfera acesa) entra; fora do planeta some rápido
    aceso *= np.clip((R - d) / max(1.0, R - r), 0, 1)
    aceso = cv2.GaussianBlur(aceso, (0, 0), max(0.8, r * 0.03))
    peso = aceso * disco
    if peso.sum() > 1:
        mx, my = float((peso * (xx - cx)).sum() / peso.sum()), float((peso * (yy - cy)).sum() / peso.sum())
        ang = math.degrees(math.atan2(my, mx))
    else:
        ang = 0.0
    cor = np.clip(rec * 1.05 + 6, 0, 255)
    out = np.dstack([cor.astype(np.uint8), (aceso * 255).astype(np.uint8)])
    return out, ang, [x0, y0, x1 - x0, y1 - y0]


def _mascara_elipse(h, w, borda=0.22):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    return np.clip((1 - d) / borda, 0, 1)


def luz_galaxia(img, caixa_px, contorno_px=None):
    """Luz da galáxia (BGRA, acima do fundo) no recorte da caixa, borda suave (elipse ou contorno marcado)."""
    H, W = img.shape[:2]
    x, y, w, h = caixa_px
    x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(W, int(x + w) + 1), min(H, int(y + h) + 1)
    rec = img[y0:y1, x0:x1]
    hh, ww = rec.shape[:2]
    luz = _luz_acima_do_fundo(rec, max(hh, ww) * 0.45)
    a = np.clip(luz.max(axis=2) / 255.0 * 1.6, 0, 1) ** 0.9
    if contorno_px is not None and len(contorno_px) >= 3:
        m = np.zeros((hh, ww), np.uint8)
        cv2.fillPoly(m, [np.array([[int(p[0] - x0), int(p[1] - y0)] for p in contorno_px], np.int32)], 255)
        m = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), max(2.0, min(hh, ww) * 0.04))
    else:
        m = _mascara_elipse(hh, ww)
    a *= m
    # (10/11 20:15, Douglas) a luz é a PRÓPRIA cor da galáxia mais forte (mais brilho e cor), sem véu branco
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 2] = np.clip(hsv[..., 2] * 1.45 + 4, 0, 255)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.2, 0, 255)
    cor = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    a = np.clip(a * 1.6, 0, 1)
    return np.dstack([cor, (a * 255).astype(np.uint8)]), [x0, y0, x1 - x0, y1 - y0]


def _partes(rgba, n, ang0=None):
    """Divide a luz em n partes: miolo + (n-1) setores pelo ângulo (cada parte com borda macia)."""
    h, w = rgba.shape[:2]
    a = rgba[..., 3].astype(np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w]
    # centro = onde a luz é mais forte (o núcleo)
    bl = cv2.GaussianBlur(a, (0, 0), max(2.0, min(h, w) * 0.06))
    cy, cx = np.unravel_index(int(np.argmax(bl)), bl.shape)
    d = np.hypot((xx - cx) / (w / 2), (yy - cy) / (h / 2))
    miolo = np.clip((0.32 - d) / 0.14, 0, 1)
    ang = np.arctan2(yy - cy, xx - cx)
    if ang0 is None:
        ang0 = 0.0
    saida = [miolo]
    k = max(1, n - 1)
    for i in range(k):
        c = ang0 + i * 2 * math.pi / k
        da = np.abs((ang - c + math.pi) % (2 * math.pi) - math.pi)
        setor = np.clip((math.pi / k * 1.15 - da) / (math.pi / k * 0.5), 0, 1) * (1 - miolo * 0.7)
        saida.append(setor)
    out = []
    for m in saida:
        q = rgba.copy()
        q[..., 3] = (a * m * 255).astype(np.uint8)
        out.append(q)
    return out, (cx / w, cy / h)


def _pontos_claros(rgba, maximo=14):
    """Os pontinhos mais claros (estrelas da galáxia) para cintilar."""
    a = rgba[..., 3].astype(np.float32)
    th = cv2.morphologyEx(a, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    pts = []
    mp = th.copy()
    h, w = a.shape
    for _ in range(maximo):
        _, v, _, (x, y) = cv2.minMaxLoc(mp)
        if v < 40:
            break
        pts.append((x / w, y / h, float(v) / 255))
        cv2.circle(mp, (x, y), max(6, int(min(h, w) * 0.05)), 0, -1)
    return pts


def aplicar(els, img, pasta, W, H):
    """Elementos: planeta/esfera com pl_fx (efeito de luz) e tipo "galaxia". img = a imagem de trabalho (W x H)."""
    nodos, usou = [], False
    os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)
    for el in els:
        try:
            if el.get("tipo") in ("esfera", "planeta") and (el.get("pl_fx") or {}).get("efeito") not in (None, "", "nenhum"):
                cfg = dict(PADRAO_PLANETA, **(el.get("pl_fx") or {}))
                cx, cy, r = el["cx"] * W, el["cy"] * H, el["r"] * W
                rgba, ang, bb = luz_planeta(img, cx, cy, r)
                arq = "assets/luz_%s.png" % el["id"]
                _escrever(os.path.join(pasta, arq), rgba)
                k = float(cfg["intensidade"]) / 5.0
                per = max(2.5, float(cfg["periodo"]))
                # brilho que corre pela borda acesa: posição no lado da luz
                gx, gy = 50 + 38 * math.cos(math.radians(ang)), 50 + 38 * math.sin(math.radians(ang))
                nodos.append((float(el.get("camada") or 6) + 0.2, (
                    '<div class="astro-luz nascer-sol" aria-hidden="true" data-astro="%s" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;'
                    '--per:%.2fs;--k:%.3f;--ang:%.1fdeg;--gx:%.1f%%;--gy:%.1f%%;z-index:%d">'
                    '<img src="%s" alt="" draggable="false"><i></i></div>') % (
                    el["id"], bb[0] / W * 100, bb[1] / H * 100, bb[2] / W * 100, bb[3] / H * 100, per, k, ang + 90, gx, gy,
                    2 * int(el.get("camada") or 6) + 1, arq)))
                usou = True
            elif el.get("tipo") == "galaxia":
                cfg = dict(PADRAO_GALAXIA, **(el.get("galaxia") or {}))
                x, y, w, h = el["caixa"]
                cont = [[p[0] * W, p[1] * H] for p in el["contorno"]] if len(el.get("contorno") or []) >= 3 else None
                rgba, bb = luz_galaxia(img, [x * W, y * H, w * W, h * H], cont)
                k = float(cfg["intensidade"]) / 5.0
                per = max(3.0, float(cfg["periodo"]))
                z = 2 * int(el.get("camada") or 1) + 1
                pos = "left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%" % (bb[0] / W * 100, bb[1] / H * 100, bb[2] / W * 100, bb[3] / H * 100)
                camadas = []
                if cfg["modo"] == "distante":
                    partes, (mx, my) = _partes(rgba, max(2, int(cfg.get("partes") or 3)))
                    ordem = list(range(1, len(partes))) + [0]       # um lado, o outro... e o miolo por último
                    for j, idx in enumerate(ordem):
                        arq = "assets/gal_%s_%d.png" % (el["id"], idx)
                        _escrever(os.path.join(pasta, arq), partes[idx])
                        camadas.append('<img src="%s" alt="" draggable="false" style="animation-delay:%.2fs">' % (arq, -per + j * per / len(partes)))
                    cls = "galaxia-ativa"
                else:
                    arq = "assets/gal_%s.png" % el["id"]
                    _escrever(os.path.join(pasta, arq), rgba)
                    partes, (mx, my) = _partes(rgba, 2)
                    arqm = "assets/gal_%s_miolo.png" % el["id"]
                    _escrever(os.path.join(pasta, arqm), partes[0])
                    camadas.append('<img class="giro" src="%s" alt="" draggable="false">' % arq)
                    camadas.append('<img class="miolo" src="%s" alt="" draggable="false">' % arqm)
                    if cfg.get("cintilar", True):
                        for (px, py, v) in _pontos_claros(rgba):
                            camadas.append('<b style="left:%.2f%%;top:%.2f%%;--v:%.2f;animation-delay:%.2fs"></b>' % (
                                px * 100, py * 100, min(1.0, v * 1.4), -((px * 7.3 + py * 3.1) % 1) * 4))
                    cls = "galaxia-perto"
                nodos.append((float(el.get("camada") or 1) + 0.3, (
                    '<div class="astro-luz %s" aria-hidden="true" data-astro="%s" style="%s;--per:%.2fs;--k:%.3f;--mx:%.1f%%;--my:%.1f%%;--giro:%.1fs;z-index:%d">%s</div>') % (
                    cls, el["id"], pos, per, k, mx * 100, my * 100, max(8.0, float(cfg.get("giro") or 40)), z, "".join(camadas))))
                usou = True
        except Exception:
            import traceback; traceback.print_exc()
    return nodos, (CSS if usou else "")


CSS = r"""
/* (10/11) efeitos de astros: luz por cima da imagem original */
.astro-luz{position:absolute;pointer-events:none;mix-blend-mode:screen}
.astro-luz img{position:absolute;inset:0;width:100%;height:100%;display:block}
.galaxia-ativa,.galaxia-perto{mix-blend-mode:normal}
.nascer-sol img{opacity:calc(.10 * var(--k));animation:nascer-sol var(--per) ease-in-out infinite}
.nascer-sol i{position:absolute;left:var(--gx);top:var(--gy);width:34%;height:34%;transform:translate(-50%,-50%) rotate(var(--ang));
  border-radius:50%;background:radial-gradient(closest-side,rgba(255,250,235,.55),rgba(255,240,210,.16) 55%,transparent);
  filter:blur(2px);opacity:0;animation:nascer-brilho var(--per) ease-in-out infinite}
@keyframes nascer-sol{0%,100%{opacity:calc(.10 * var(--k))}45%{opacity:calc(.42 * var(--k))}60%{opacity:calc(.34 * var(--k))}}
@keyframes nascer-brilho{0%,100%{opacity:0;transform:translate(-62%,-50%) rotate(var(--ang)) scaleX(.7)}
  50%{opacity:calc(.5 * var(--k));transform:translate(-38%,-50%) rotate(var(--ang)) scaleX(1)}}
.galaxia-ativa img{opacity:0;animation:gal-parte var(--per) ease-in-out infinite}
@keyframes gal-parte{0%,100%{opacity:0}18%{opacity:calc(.6 * var(--k))}36%{opacity:0}}
@property --gal-a{syntax:'<angle>';inherits:false;initial-value:0deg}
.galaxia-perto .giro{opacity:calc(.34 * var(--k));
  -webkit-mask-image:conic-gradient(from var(--gal-a) at var(--mx) var(--my),transparent 0deg,#000 50deg,transparent 110deg,transparent 180deg,#000 230deg,transparent 290deg);
  mask-image:conic-gradient(from var(--gal-a) at var(--mx) var(--my),transparent 0deg,#000 50deg,transparent 110deg,transparent 180deg,#000 230deg,transparent 290deg);
  animation:gal-giro var(--giro) linear infinite}
@keyframes gal-giro{to{--gal-a:360deg}}
.galaxia-perto .miolo{opacity:0;animation:gal-miolo var(--per) ease-in-out infinite}
@keyframes gal-miolo{0%,100%{opacity:calc(.08 * var(--k))}50%{opacity:calc(.38 * var(--k))}}
.galaxia-perto b{position:absolute;width:5px;height:5px;margin:-2.5px 0 0 -2.5px;border-radius:50%;
  background:radial-gradient(closest-side,#fff,rgba(255,255,255,.4) 45%,transparent);opacity:0;animation:gal-cint 4s ease-in-out infinite}
@keyframes gal-cint{0%,100%{opacity:0;transform:scale(.6)}50%{opacity:var(--v);transform:scale(1.4)}}
@media (prefers-reduced-motion:reduce){.astro-luz *{animation:none!important}}
"""
