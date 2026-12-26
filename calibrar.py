# -*- coding: utf-8 -*-
"""Calibração por mimetismo (laço fechado): o site gerado é fotografado (Edge headless, animação parada), comparado
REGIÃO POR REGIÃO com a imagem original, e o mapa de cor/força de cada esfera V4 é corrigido:
  - matiz das linhas (ex.: na vermelha, laranja à esquerda/alto/embaixo, rosa à direita),
  - saturação das linhas,
  - FORÇA do neon (quanta luz de linha há naquela região).
O mapa fica em assets/<id>_cores.png (RGB = cor, alpha = força: forca = alpha/255*1.6, 1.0 = normal).
Só mexe no mapa (uma medida); nada de recorte da imagem."""
import os, re, json, glob, subprocess, math
import cv2
import numpy as np

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PY_SISTEMA = os.environ.get("CIS_PY_FOTO") or r"C:\Users\Douglas\AppData\Local\Python\pythoncore-3.14-64\python.exe"
FMAX = 1.6           # força máxima codificada no alpha
CALIBRAR_FIOS = False   # medido: ajustar os fios junto com a névoa não converge (os dois se compensam); fica fixo


def ler(p):
    return cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)


def gravar(p, im):
    ok, buf = cv2.imencode(os.path.splitext(p)[1] or ".png", im)
    if ok:
        buf.tofile(p)


def fotografar(url, W, H, png, perfil):
    if os.path.exists(png):
        os.remove(png)
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + perfil,
                    "--window-size=%d,%d" % (W, H), "--virtual-time-budget=7000", "--screenshot=" + png, url],
                   capture_output=True, timeout=180)
    if not os.path.exists(png):
        # (22/11) o Edge 158 deixou de gravar a foto sem janela neste PC (reverificar, calibrar e a nota falhavam
        # calados): tira pelo Chromium do Playwright, no Python do sistema
        try:
            subprocess.run([PY_SISTEMA, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ferramentas", "foto_playwright.py"),
                            url, str(W), str(H), png, "3000"], capture_output=True, timeout=180)
        except Exception:
            pass
    im = ler(png) if os.path.exists(png) else None
    if im is None:
        return None
    if im.ndim == 3 and im.shape[2] == 4:
        im = im[:, :, :3]
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)


def _linhas(im, cx, cy, R, x0, y0, x1, y1):
    """Pixels de LINHA/brilho (top-hat do brilho) e a energia de linha por pixel."""
    rec = im[y0:y1, x0:x1]
    V = rec.max(axis=2).astype(np.float32)
    k = max(5, int(R / 10)) | 1
    th = cv2.morphologyEx(V.astype(np.uint8), cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    return rec.astype(np.float32), th


def _media_suave(val, peso, s):
    num = cv2.GaussianBlur(val * peso[..., None] if val.ndim == 3 else val * peso, (0, 0), s)
    den = cv2.GaussianBlur(peso, (0, 0), s)
    return num / np.maximum(den[..., None] if val.ndim == 3 else den, 1e-4), den


def corrigir_esfera(orig, site, cx, cy, R, mapa_bgra, ganho=1.0):
    """Compara linhas da original e do site no disco (0.4–1.0 do raio) e devolve o mapa corrigido + resumo do erro."""
    H, W = orig.shape[:2]
    x0, y0 = int(max(0, cx - R)), int(max(0, cy - R))
    x1, y1 = int(min(W, cx + R)), int(min(H, cy + R))
    ro, tho = _linhas(orig, cx, cy, R, x0, y0, x1, y1)
    rs, ths = _linhas(site, cx, cy, R, x0, y0, x1, y1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    zona = ((d > 0.4) & (d < 0.99)).astype(np.float32)
    s = max(3.0, R / 7.0)
    # cor das linhas (pixels de linha pesados pela força da linha)
    po = zona * (tho > 25) * (tho / 255.0)
    ps = zona * (ths > 25) * (ths / 255.0)
    co, deno = _media_suave(ro, po, s)
    cs, dens = _media_suave(rs, ps, s)
    # força do neon da região = energia média de linha (densidade × brilho)
    eo, _ = _media_suave(tho, zona, s)
    es, _ = _media_suave(ths, zona, s)
    n = mapa_bgra.shape[0]
    rz = lambda a, inter=cv2.INTER_AREA: cv2.resize(a, (n, n), interpolation=inter)
    co, cs, deno, dens, eo, es = rz(co), rz(cs), rz(deno), rz(dens), rz(eo), rz(es)
    ok = (deno > 0.01) & (dens > 0.01)
    hso = cv2.cvtColor(np.clip(co, 0, 255).astype(np.uint8)[None].reshape(n, n, 3), cv2.COLOR_BGR2HSV).astype(np.float32)
    hss = cv2.cvtColor(np.clip(cs, 0, 255).astype(np.uint8).reshape(n, n, 3), cv2.COLOR_BGR2HSV).astype(np.float32)
    dh = (hso[..., 0] - hss[..., 0] + 90) % 180 - 90            # graus/2 do OpenCV, circular
    dsat = hso[..., 1] - hss[..., 1]
    razao = np.clip((eo + 2) / (es + 2), 0.5, 2.0)
    dh[~ok] = 0
    dsat[~ok] = 0
    razao[~ok] = 1
    # suaviza a correção (regiões, não pixels)
    dh = cv2.GaussianBlur(dh, (0, 0), 1.2)
    dsat = cv2.GaussianBlur(dsat, (0, 0), 1.2)
    razao = cv2.GaussianBlur(razao, (0, 0), 1.2)
    bgr = mapa_bgra[..., :3]
    a = mapa_bgra[..., 3].astype(np.float32) if mapa_bgra.shape[2] == 4 else np.full((n, n), 255.0 / FMAX, np.float32)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 0] = (hsv[..., 0] + 1.4 * ganho * dh) % 180
    hsv[..., 1] = np.clip(hsv[..., 1] + 1.2 * ganho * dsat, 40, 255)
    forca = np.clip(a / 255.0 * FMAX * razao ** ganho, 0.25, FMAX)
    novo = np.dstack([cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR), np.clip(forca / FMAX * 255, 0, 255).astype(np.uint8)])
    resumo = dict(matiz_med=round(float(np.abs(dh[ok]).mean() * 2), 1) if ok.any() else 0,
                  sat_med=round(float(np.abs(dsat[ok]).mean()), 1) if ok.any() else 0,
                  forca_med=round(float(np.abs(np.log(razao[ok])).mean()), 3) if ok.any() else 0)
    return novo, resumo


def corrigir_nevoa(orig, site, cx, cy, R, nevoa, ganho=1.0, atencao=None):
    """NÉVOA DE LUZ por região (tom + intensidade do neon de cada lugar, baixa frequência): compara a luz média
    da original e do site em cada região do disco e soma a diferença que falta na névoa (luz aditiva).
    Onde o site passou da original, a névoa diminui. Devolve (névoa nova BGR n×n, erro médio)."""
    H, W = orig.shape[:2]
    n = nevoa.shape[0]
    x0, y0 = int(round(cx - R)), int(round(cy - R))
    lado = int(round(2 * R))
    def recorte(im):
        out = np.zeros((lado, lado, 3), np.float32)
        xa, ya = max(0, x0), max(0, y0)
        xb, yb = min(W, x0 + lado), min(H, y0 + lado)
        out[ya - y0:yb - y0, xa - x0:xb - x0] = im[ya:yb, xa:xb]
        return out
    ro, rs = recorte(orig), recorte(site)
    s = max(2.0, R / 12.0)
    bo = cv2.GaussianBlur(ro, (0, 0), s)
    bs = cv2.GaussianBlur(rs, (0, 0), s)
    dif = cv2.resize(bo - bs, (n, n), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx + 0.5 - n / 2, yy + 0.5 - n / 2) / (n / 2)
    dentro = (d < 0.97).astype(np.float32)[..., None]
    # correção suave entre células vizinhas (sem blocos quadrados na luz)
    corr = cv2.GaussianBlur(dif * dentro, (0, 0), 1.3)
    if atencao is not None:            # onde o usuário marcou (ou o modelo prevê que marcaria): corrige até 2× mais forte
        corr *= (1.0 + cv2.resize(recorte(np.dstack([atencao] * 3))[..., 0], (n, n), interpolation=cv2.INTER_AREA))[..., None]
    nv = np.clip(cv2.GaussianBlur(nevoa.astype(np.float32), (0, 0), 0.6) + ganho * 0.8 * corr * dentro, 0, 255)
    erro = float(np.abs(dif[d < 0.97]).mean())
    return nv.astype(np.uint8), erro


def corrigir_borda(orig, site, cx, cy, R, borda, ganho=1.0, atencao=None):
    """Onde o site ficou MAIS claro que a original perto da borda (ex.: aro branco demais na vermelha), tira luz
    da 'luz da borda' (setor × anel), canal por canal. A névoa só soma; aqui é a correção para baixo."""
    H, W = orig.shape[:2]
    s = max(2.0, R / 14.0)
    pad = int(3 * s)
    x0, y0 = int(max(0, cx - R - pad)), int(max(0, cy - R - pad))
    x1, y1 = int(min(W, cx + R + pad)), int(min(H, cy + R + pad))
    dif = cv2.GaussianBlur(orig[y0:y1, x0:x1].astype(np.float32), (0, 0), s) - cv2.GaussianBlur(site[y0:y1, x0:x1].astype(np.float32), (0, 0), s)
    S = borda["setores"]
    NS = len(S)
    for k in range(NS):
        th = (k + 0.5) / NS * 2 * math.pi
        for j, a in enumerate(borda["aneis"]):
            x, y = int(cx + a * 0.995 * R * math.cos(th)) - x0, int(cy + a * 0.995 * R * math.sin(th)) - y0
            if not (0 <= y < dif.shape[0] and 0 <= x < dif.shape[1]):
                continue
            b, g, r = dif[y, x]
            f_ = 1.0 + (float(atencao[y + y0, x + x0]) if atencao is not None else 0.0)
            S[k][j] = [int(max(0, c + ganho * 0.8 * f_ * min(0.0, dc))) for c, dc in zip(S[k][j], (r, g, b))]
    return borda


def energia_concentrada(im, cx, cy, R, n=36):
    """Luz CONCENTRADA junto da beirada (0,78–1,0 do raio), setor por setor: energia de detalhe fino
    (top-hat pequeno do brilho) — fios, riscos e pontos fortes, não a névoa."""
    H, W = im.shape[:2]
    x0, y0 = int(max(0, cx - R - 2)), int(max(0, cy - R - 2))
    x1, y1 = int(min(W, cx + R + 2)), int(min(H, cy + R + 2))
    V = im[y0:y1, x0:x1].max(axis=2).astype(np.uint8)
    k = max(3, int(R / 25)) | 1
    th = cv2.morphologyEx(V, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy) / R
    a = (np.arctan2(yy - cy, xx - cx) % (2 * np.pi)) / (2 * np.pi) * n
    out = []
    for s in range(n):
        m = (d > 0.78) & (d < 1.0) & (a >= s) & (a < s + 1)
        out.append(float(th[m].mean()) if m.any() else 0.0)
    return np.array(out)


from caminhos_cis import url_local as _cis_url_local

def calibrar(pasta, base_url=_cis_url_local(), voltas=2, log=print, so=None):
    """Laço: foto → compara → corrige mapas. Devolve lista de resumos por volta e esfera."""
    with open(os.path.join(pasta, "analise.json"), encoding="utf-8") as fh:
        an = json.load(fh)["analise"]
    entrada = (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
    if not entrada:
        return []
    W, H = int(an.get("largura") or 0), int(an.get("altura") or 0)
    orig = ler(entrada)
    if orig.ndim == 3 and orig.shape[2] == 4:
        orig = orig[:, :, :3]
    if not W or not H:
        H, W = orig.shape[:2]
    orig = cv2.resize(orig, (W, H), interpolation=cv2.INTER_AREA)
    idx = os.path.join(pasta, "index.html")
    html0 = open(idx, encoding="utf-8").read()
    esferas = []
    for e in an["elementos"]:
        arq = os.path.join(pasta, "assets", "%s_cores.png" % e["id"])
        if e.get("tipo") == "esfera" and e.get("v4") and os.path.exists(arq):
            rb = float((e.get("v3") or {}).get("raioBorda", 0.85))
            esferas.append((e["id"], e["cx"] * W, e["cy"] * H, e["r"] * W * rb, arq))
    if so is not None:              # (12/11) Atualizar: só as esferas que mudaram (as outras já estão calibradas)
        esferas = [q for q in esferas if q[0] in so]
    if not esferas:
        return []
    perfil = os.path.join(os.environ.get("TEMP", pasta), "edge_perfil_calibrar")
    png = os.path.join(pasta, "_calibra.png")
    rel = os.path.basename(pasta)
    hist = []
    atencao, img_hash = None, None
    for v in range(1, voltas + 1):
        site = fotografar("%s/saidas/%s/index.html?parado=1&cal=%d" % (base_url, rel, v), W, H, png, perfil)
        if site is None:
            log("calibrar: sem foto do site")
            break
        html = open(idx, encoding="utf-8").read()
        if v == 1:
            try:   # atenção aprendida: marcações do usuário nesta imagem + onde o modelo prevê que ele marcaria
                import aprendiz_erros as AE
                img_hash = AE.hash_imagem(orig)
                peso, _ = AE.mapa_atencao(orig, site, an, img_hash)
                if peso is not None and peso.max() > 0:
                    atencao = cv2.resize(peso.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
                    log("calibrar: atenção em %d pedaços (marcados/previstos)" % int((peso > 0.2).sum()))
            except Exception as ex:
                log("calibrar atenção: %s" % ex)
        for eid, cx, cy, R, arq in esferas:
            m = ler(arq)
            if m is None:
                continue
            if m.ndim == 2:
                m = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)
            if m.shape[2] == 3:
                m = np.dstack([m, np.full(m.shape[:2], int(255 / FMAX), np.uint8)])
            novo, res = corrigir_esfera(orig, site, cx, cy, R, m, ganho=1.0 if v == 1 else 0.7)
            gravar(arq, novo)
            arq_n = os.path.join(pasta, "assets", "%s_nevoa.png" % eid)
            if os.path.exists(arq_n):
                nv, err = corrigir_nevoa(orig, site, cx, cy, R, ler(arq_n)[:, :, :3], ganho=1.0, atencao=atencao)
                gravar(arq_n, nv)
                res["nevoa_erro"] = round(err, 1)
                nome_n = "assets/%s_nevoa.png" % eid
                html = re.sub(re.escape(nome_n) + r"(\?v=\d+)?", nome_n + "?v=%d" % v, html)
            # luz da borda: tirar onde passou (dentro do data-e4 desta esfera)
            m_ = re.search(r"(id=\"%s\"[^>]*>.*?data-e4=')([^']*)(')" % re.escape(eid), html, re.S)
            if m_:
                try:
                    import html as _h
                    dados = json.loads(_h.unescape(m_.group(2)))
                    if dados.get("fios") and CALIBRAR_FIOS:
                        eo, es_ = energia_concentrada(orig, cx, cy, R, len(dados["fios"])), energia_concentrada(site, cx, cy, R, len(dados["fios"]))
                        raz = np.clip((eo + 1.0) / (es_ + 1.0), 0.5, 2.0)
                        raz = (raz + np.roll(raz, 1) + np.roll(raz, -1)) / 3.0      # vizinhos juntos (sem degrau)
                        dados["fios"] = [round(float(np.clip(f * r_ ** (1.0 if v == 1 else 0.7), 0.2, 4.0)), 3) for f, r_ in zip(dados["fios"], raz)]
                        res["concentrada_erro"] = round(float(np.abs(np.log(raz)).mean()), 3)
                    if dados.get("borda"):
                        dados["borda"] = corrigir_borda(orig, site, cx, cy, R, dados["borda"], ganho=1.0 if v == 1 else 0.7, atencao=atencao)
                        novo_js = json.dumps(dados).replace("'", "&#39;")
                        html = html[:m_.start(2)] + novo_js + html[m_.end(2):]
                except Exception as ex:
                    log("calibrar borda %s: %s" % (eid, ex))
            res.update(volta=v, esfera=eid)
            hist.append(res)
            log("calibrar volta %d %s: matiz %.1f° sat %.1f força %.3f névoa %s" % (v, eid, res["matiz_med"], res["sat_med"], res["forca_med"], res.get("nevoa_erro")))
            # o navegador precisa buscar o mapa novo (versão no endereço)
            nome = "assets/%s_cores.png" % eid
            html = re.sub(re.escape(nome) + r"(\?v=\d+)?", nome + "?v=%d" % v, html)
        open(idx, "w", encoding="utf-8").write(html)
    # foto final só para o resumo
    site = fotografar("%s/saidas/%s/index.html?parado=1&cal=fim" % (base_url, rel), W, H, png, perfil)
    if site is not None:
        for eid, cx, cy, R, arq in esferas:
            _, res = corrigir_esfera(orig, site, cx, cy, R, ler(arq), ganho=0.0)
            arq_n = os.path.join(pasta, "assets", "%s_nevoa.png" % eid)
            if os.path.exists(arq_n):
                res["nevoa_erro"] = round(corrigir_nevoa(orig, site, cx, cy, R, ler(arq_n)[:, :, :3], ganho=0.0)[1], 1)
            res["concentrada_erro"] = round(float(np.abs(np.log((energia_concentrada(orig, cx, cy, R) + 1) / (energia_concentrada(site, cx, cy, R) + 1))).mean()), 3)
            res.update(volta="final", esfera=eid)
            hist.append(res)
            log("calibrar final %s: matiz %.1f° sat %.1f força %.3f névoa %s" % (eid, res["matiz_med"], res["sat_med"], res["forca_med"], res.get("nevoa_erro")))
    if os.path.exists(png):
        os.remove(png)
    with open(os.path.join(pasta, "calibracao.json"), "w", encoding="utf-8") as fh:
        json.dump(hist, fh, ensure_ascii=False, indent=1)
    return hist
