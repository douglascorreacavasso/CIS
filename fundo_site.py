# -*- coding: utf-8 -*-
"""Plano de fundo do site (12/11, Douglas).

Modos (op["fundo"]["modo"]):
  · "auto"     = como era (op["tela"]: bordas / preencher / lisa);
  · "tela100"  = ocupa 100% da tela SEM cortar nada: o desenho fica inteiro no meio e o fundo da imagem é ESTENDIDO
                 para os lados/em cima/embaixo (espelhado e desfocado aos poucos, sem emenda), para qualquer tamanho de tela;
  · "fixo"     = tamanho fixo (px); as sobras: "borrado" (versão desfocada, como em vídeo), "cor" (cor lisa) ou "estendido";
  · "zoom"     = começa com zoom num ponto da imagem e, conforme desce o scroll, vai abrindo até mostrar tudo
                 (pode girar junto);
Extras: "giro" (graus) gira o fundo importado / estendido; "img" = fundo importado pela pessoa ("lados" = só atrás,
nas sobras; "trocar" = vira o fundo do próprio desenho, atrás dos objetos recortados).
"""
import os

import cv2
import numpy as np


def estender(fundo, fator=2.2):
    """Fundo maior que a imagem: o original no meio e, em volta, o próprio fundo espelhado, cada vez mais desfocado
    e um pouco mais escuro (não dá para ver a emenda nem o espelho)."""
    H, W = fundo.shape[:2]
    px, py = int(W * (fator - 1) / 2), int(H * (fator - 1) / 2)
    big = cv2.copyMakeBorder(fundo, py, py, px, px, cv2.BORDER_REFLECT_101)
    bh, bw = big.shape[:2]
    blur1 = cv2.GaussianBlur(big, (0, 0), max(3, W / 90))
    blur2 = cv2.GaussianBlur(big, (0, 0), max(10, W / 16))
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    dx = np.maximum(np.maximum(px - xx, xx - (px + W)), 0) / max(1, px)
    dy = np.maximum(np.maximum(py - yy, yy - (py + H)), 0) / max(1, py)
    d = np.clip(np.hypot(dx, dy), 0, 1)[..., None]
    a1 = np.clip(d * 6, 0, 1)                    # logo depois da borda já desfoca um pouco
    out = big * (1 - a1) + blur1 * a1
    a2 = np.clip((d - 0.06) / 0.35, 0, 1)        # o espelho vira só cor e luz (não dá para ler letras/botões invertidos)
    out = out * (1 - a2) + blur2 * a2
    out *= 1 - 0.35 * d                          # escurece devagar para fora
    return np.clip(out, 0, 255).astype(np.uint8)


def girar(img, graus):
    if not graus:
        return img
    H, W = img.shape[:2]
    M = cv2.getRotationMatrix2D((W / 2, H / 2), -float(graus), 1.0)
    return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT_101)


def aplicar(pagina, op, pasta, fundo, fundo_limpo=None):
    """Mexe no HTML pronto (classe no body + CSS + JS) e grava os arquivos do fundo. fundo = imagem do fundo (BGR)."""
    F = op.get("fundo") or {}
    modo = F.get("modo") or "auto"
    giro = float(F.get("giro") or 0)
    css, js, cls = [], [], ["fundo-" + modo]
    usr = F.get("img") if F.get("img") and os.path.isfile(os.path.join(pasta, F.get("img"))) else None
    if usr and F.get("lados", "lados") == "trocar":
        # o fundo importado vira o fundo do próprio desenho (atrás dos objetos recortados)
        u = cv2.imread(os.path.join(pasta, usr))
        if u is not None:
            H, W = fundo.shape[:2]
            s = max(W / u.shape[1], H / u.shape[0])
            u = cv2.resize(u, (int(u.shape[1] * s + 1), int(u.shape[0] * s + 1)), interpolation=cv2.INTER_AREA)
            y0, x0 = (u.shape[0] - H) // 2, (u.shape[1] - W) // 2
            fundo = girar(u[y0:y0 + H, x0:x0 + W], giro)
            cv2.imwrite(os.path.join(pasta, "assets", "fundo.jpg"), fundo, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if modo == "tela100" or (modo == "fixo" and F.get("sobras") == "estendido"):
        lados = bool(usr) and F.get("lados", "lados") == "lados"
        u = cv2.imread(os.path.join(pasta, usr)) if lados else None
        if u is not None:
            cv2.imwrite(os.path.join(pasta, "assets", "fundo_ext.jpg"), girar(u, giro), [cv2.IMWRITE_JPEG_QUALITY, 86])
            tam = "cover"            # fundo importado: cobre a tela inteira, atrás do desenho
        else:
            # só o FUNDO (sem textos, botões e objetos) é espelhado para fora; o meio continua o desenho inteiro
            fonte = fundo_limpo if fundo_limpo is not None and fundo_limpo.shape == fundo.shape else fundo
            ext = estender(fonte)
            H, W = fundo.shape[:2]; py, px = (ext.shape[0] - H) // 2, (ext.shape[1] - W) // 2
            ext[py:py + H, px:px + W] = fundo
            cv2.imwrite(os.path.join(pasta, "assets", "fundo_ext.jpg"), ext, [cv2.IMWRITE_JPEG_QUALITY, 86])
            tam = "calc(2.2 * var(--pw)) auto"     # alinhado com o desenho: mesmo centro, 2,2× a largura do palco
        css.append("body.fundo-%s::before{content:'';position:fixed;inset:0;z-index:-1;pointer-events:none;filter:none;transform:none;"
                   "background:url(assets/fundo_ext.jpg) center/%s no-repeat}" % (modo, tam))
        css.append("body.fundo-%s{background:transparent}" % modo)
    elif usr:
        css.append("body.fundo-%s::before{content:'';position:fixed;inset:-4%%;z-index:-1;pointer-events:none;"
                   "filter:none;background:url(%s) center/cover no-repeat;transform:rotate(%.1fdeg) scale(%.3f)}" % (modo, usr, giro, 1 + abs(np.sin(np.radians(giro))) * 0.6))
        css.append("body.fundo-%s{background:transparent}" % modo)
    if modo == "fixo":
        larg = int(F.get("largura") or fundo.shape[1])
        css.append("body.fundo-fixo .palco{width:min(%dpx, 100vw)!important}" % larg)
        if F.get("sobras", "borrado") == "borrado" and not usr:
            css.append("body.fundo-fixo::before{content:'';position:fixed;inset:-8%;z-index:-1;pointer-events:none;"
                       "background:url(assets/fundo.jpg) center/cover no-repeat;filter:blur(34px) brightness(.62) saturate(1.15)}")
            css.append("body.fundo-fixo{background:transparent}")
        elif F.get("sobras") == "cor":
            css.append("body.fundo-fixo{background:%s!important}body.fundo-fixo::before{display:none!important}" % (F.get("cor") or "var(--borda)"))
    if modo == "zoom":
        z = max(1.05, float(F.get("zoom") or 2.2))
        fx, fy = float(F.get("zx", 0.5)) * 100, float(F.get("zy", 0.5)) * 100
        alt = max(150, int(F.get("altura_scroll") or 260))
        css.append("body.fundo-zoom{display:block;height:%dvh}"
                   "body.fundo-zoom .palco{position:sticky;top:calc((100vh - min(100vh, 100vw / var(--ar))) / 2);margin:0 auto;"
                   "transform-origin:%.2f%% %.2f%%;will-change:transform}" % (alt, fx, fy))
        js.append("""(function(){ const p = document.querySelector('.palco'); if (!p || /[?&]parado=1/.test(location.search)) return;
  const Z = %.3f, G = %.2f; let pend = false;
  const f = () => { pend = false; const H = document.documentElement.scrollHeight - innerHeight, t = H > 0 ? Math.min(1, Math.max(0, scrollY / H)) : 1;
    const e = t * t * (3 - 2 * t), z = Z + (1 - Z) * e, g = G * (1 - e);
    p.style.transform = 'scale(' + z.toFixed(4) + ')' + (G ? ' rotate(' + g.toFixed(2) + 'deg)' : ''); };
  addEventListener('scroll', () => { if (!pend) { pend = true; requestAnimationFrame(f); } }, {passive: true}); addEventListener('resize', f); f(); })();""" % (z, float(F.get("giro_scroll") or 0)))
    if modo == "auto" and not usr and not css:
        return pagina
    css.append(":root{--pw:min(100vw, calc(100vh * var(--arn)))}")
    pagina = pagina.replace("<body class=\"", "<body class=\"%s " % " ".join(cls), 1)
    if 'class="' not in pagina.split("<body", 1)[1].split(">", 1)[0]:
        pagina = pagina.replace("<body", '<body class="%s"' % " ".join(cls), 1)
    ar = "%d / %d" % (fundo.shape[1], fundo.shape[0])
    pagina = pagina.replace("</style>", ":root{--arn:calc(%s)}\n%s\n</style>" % (ar, "\n".join(css)), 1)
    if js:
        pagina = pagina.replace("</body>", "<script>%s</script>\n</body>" % "\n".join(js), 1)
    return pagina
