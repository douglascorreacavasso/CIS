# -*- coding: utf-8 -*-
"""Motor anti-rebarba (11/11, douglas): verifica e corrige sozinho o corte em volta das esferas.

Rebarba = o que aparece NA BORDA do objeto recortado e não existe na imagem original:
  · anel escuro / contorno preto (o caso das 3 esferas 3D: a malha somava luz só dentro do grupo e escurecia fora);
  · falha na borda: linha de órbita ou brilho da imagem cortado bem no aro;
  · borda clara demais (halo duplicado).

Como funciona (laço fechado, automático depois de cada "Gerar"):
  1. fotografa o site parado (o mesmo Edge da calibração);
  2. para cada esfera, lê a FAIXA DA BORDA (0,90 a 1,12 do raio visível) em 72 setores, na foto e na original;
  3. setor com diferença forte (mais escuro, falha ou claro demais) = rebarba;
  4. correção: uma COSTURA — os pixels de verdade da original naquela faixa, só nos setores ruins, com
     transição macia — colada por cima da borda da esfera (anda junto com ela);
  5. fotografa de novo e confere; repete até 3 voltas (a faixa alarga um pouco a cada volta).
O resultado de cada volta fica em rebarba.json no trabalho, e o histórico (quantas achou/corrigiu) em
aprendizado/rebarba.json, para saber se o problema está voltando.
"""
import json
import os
import re
import time

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SETORES = 72
LIM_ESCURO = 22.0      # V (0..255): setor da foto mais escuro que a original por mais que isso = rebarba escura
LIM_CLARO = 40.0       # mais claro que isso = halo duplicado
LIM_LINHA = 0.55       # vale fino: o mínimo da foto na faixa < 55% do mínimo da original no mesmo setor


def _faixa(im, cx, cy, R, r0, r1, nr=16):
    """Amostra V (brilho) em coordenadas polares: (nr raios × SETORES)."""
    ang = np.linspace(0, 2 * np.pi, SETORES * 4, endpoint=False)
    rr = np.linspace(r0, r1, nr) * R
    X = (cx + rr[:, None] * np.cos(ang)[None, :]).astype(np.float32)
    Y = (cy + rr[:, None] * np.sin(ang)[None, :]).astype(np.float32)
    V = im.max(axis=2).astype(np.float32) if im.ndim == 3 else im.astype(np.float32)
    P = cv2.remap(V, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return P.reshape(nr, SETORES, 4).mean(axis=2)          # média dos 4 raios de cada setor


def verificar(orig, site, cx, cy, R, r0=0.90, r1=1.12):
    """Devolve dict com setores ruins e notas. R = raio visível (px)."""
    po = _faixa(orig, cx, cy, R, r0, r1)
    ps = _faixa(site, cx, cy, R, r0, r1)
    # suaviza um pouco entre setores (ruído de 1 setor não conta)
    k = np.array([.25, .5, .25])
    sm = lambda a: np.stack([np.convolve(np.r_[r[-1], r, r[0]], k, "valid") for r in a])
    po, ps = sm(po), sm(ps)
    escuro = (po - ps).max(axis=0)                         # pior raio do setor
    claro = (ps - po).max(axis=0)
    vale = ps.min(axis=0) / np.maximum(po.min(axis=0), 1.0)
    ruim_e = escuro > LIM_ESCURO
    ruim_l = (vale < LIM_LINHA) & (escuro > LIM_ESCURO * 0.5)
    ruim_c = claro > LIM_CLARO
    ruim = ruim_e | ruim_l | ruim_c
    return dict(ruins=[int(i) for i in np.nonzero(ruim)[0]], escuros=int(ruim_e.sum()), linhas=int(ruim_l.sum()), claros=int(ruim_c.sum()),
                pior_escuro=round(float(escuro.max()), 1), pior_claro=round(float(claro.max()), 1),
                nota=round(100.0 * (1 - ruim.mean()), 1))


def costura(orig, cx, cy, R, ruins, r0, r1, caixa):
    """PNG BGRA do tamanho da caixa do elemento (x0,y0,x1,y1 em px): pixels da original na faixa da borda, só nos setores ruins."""
    x0, y0, x1, y1 = [int(round(v)) for v in caixa]
    H, W = orig.shape[:2]
    w, h = x1 - x0, y1 - y0
    out = np.zeros((h, w, 4), np.uint8)
    ya, yb, xa, xb = max(0, y0), min(H, y1), max(0, x0), min(W, x1)
    out[ya - y0:yb - y0, xa - x0:xb - x0, :3] = orig[ya:yb, xa:xb]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx + x0 - cx, yy + y0 - cy) / max(R, 1.0)
    a = np.arctan2(yy + y0 - cy, xx + x0 - cx) % (2 * np.pi)
    setor = (a / (2 * np.pi) * SETORES).astype(int) % SETORES
    m = np.zeros(SETORES, np.float32); m[ruins] = 1.0
    m = np.maximum(m, np.maximum(np.roll(m, 1), np.roll(m, -1)) * 0.6)     # vizinhos entram meio forte (sem degrau)
    ang = m[setor]
    ang = cv2.GaussianBlur(ang, (0, 0), max(1.0, R * 0.04))
    # radial: cheio no meio da faixa, some nas pontas
    meio, larg = (r0 + r1) / 2, (r1 - r0) / 2
    rad = np.clip(1 - np.abs(d - meio) / larg, 0, 1) ** 0.7
    out[:, :, 3] = np.clip(ang * rad * 255, 0, 255).astype(np.uint8)
    return out


def _foto_edge(url, W, H, png):
    import calibrar as CAL
    perfil = os.path.join(os.environ.get("TEMP") or __import__("tempfile").gettempdir(), "edge_perfil_rebarba")   # (12/11) Mac/Linux: fora da pasta do site
    return CAL.fotografar(url, W, H, png, perfil)


def _registrar(resumo):
    p = os.path.join(AQUI, "aprendizado", "rebarba.json")
    try:
        hist = json.load(open(p, encoding="utf-8"))
    except Exception:
        hist = []
    hist.append(resumo)
    hist = hist[-300:]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(hist, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


from caminhos_cis import url_local as _cis_url_local

def verificar_e_corrigir(pasta, base_url=_cis_url_local(), voltas=3, fotografar=None, log=print, so=None):
    """Laço automático: foto → verifica a borda de cada esfera → costura nos setores ruins → foto de novo."""
    an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))["analise"]
    import glob
    entrada = (glob.glob(os.path.join(pasta, "entrada.*")) or [None])[0]
    if not entrada:
        return []
    orig = cv2.imdecode(np.fromfile(entrada, np.uint8), cv2.IMREAD_COLOR)
    W, H = int(an.get("largura") or orig.shape[1]), int(an.get("altura") or orig.shape[0])
    orig = cv2.resize(orig, (W, H), interpolation=cv2.INTER_AREA)
    idx = os.path.join(pasta, "index.html")
    html = open(idx, encoding="utf-8").read()
    esferas = []
    for e in an["elementos"]:
        if e.get("tipo") != "esfera" or e.get("ignorar") or "cx" not in e:
            continue
        if not re.search(r'id="%s"[^>]*class|class="[^"]*"[^>]*id="%s"' % (re.escape(e["id"]), re.escape(e["id"])), html) and ('id="%s"' % e["id"]) not in html:
            continue
        movel = bool(e.get("percurso_id")) or (e.get("movimento") or "auto") in ("flutuar", "percurso")
        if movel:
            continue          # esfera que sai do lugar: a borda muda a cada quadro (a foto parada não vale)
        rb = float((e.get("v3") or {}).get("raioBorda", 1.0)) if e.get("v4") else 1.0
        esferas.append((e["id"], e["cx"] * W, e["cy"] * H, e["r"] * W * rb, e["r"] * W, bool(e.get("v4"))))
    if so is not None:              # (12/11) Atualizar: só as esferas que mudaram
        esferas = [q for q in esferas if q[0] in so]
    if not esferas:
        return []
    foto = fotografar or _foto_edge
    png = os.path.join(pasta, "_rebarba.png")
    rel = os.path.basename(pasta)
    hist, ruins_por = [], {}
    for v in range(1, voltas + 2):
        site = foto("%s/saidas/%s/index.html?parado=1&rb=%d" % (base_url, rel, v), W, H, png)
        if site is None:
            log("rebarba: sem foto do site"); break
        html = open(idx, encoding="utf-8").read()
        mexeu = False
        r0, r1 = 0.90 - 0.03 * (v - 1), 1.12 + 0.03 * (v - 1)
        for eid, cx, cy, R, r_el, v4 in esferas:
            res = verificar(orig, site, cx, cy, R)
            res.update(esfera=eid, volta=v)
            hist.append(res)
            log("rebarba volta %d %s: nota %.1f (escuros %d, linhas %d, claros %d)" % (v, eid, res["nota"], res["escuros"], res["linhas"], res["claros"]))
            if not res["ruins"] or v > voltas:
                continue
            ac = sorted(set(ruins_por.get(eid, [])) | set(res["ruins"]))
            ruins_por[eid] = ac
            # caixa do elemento no HTML (left/top/width/height em %)
            m_ = re.search(r'id="%s"[^>]*style="left:([\d.]+)%%;top:([\d.]+)%%;width:([\d.]+)%%;height:([\d.]+)%%' % re.escape(eid), html)
            if not m_:
                continue
            l, t, w, h = [float(x) / 100 for x in m_.groups()]
            caixa = (l * W, t * H, (l + w) * W, (t + h) * H)
            im = costura(orig, cx, cy, R, ac, r0, r1, caixa)
            nome = "assets/%s_costura.png" % eid
            ok, buf = cv2.imencode(".png", im)
            buf.tofile(os.path.join(pasta, nome))
            tag = '<img class="costura" src="%s?v=%d" alt="" draggable="false">' % (nome, v)
            # dentro do próprio elemento (anda junto), por cima de tudo dele
            if 'class="costura" src="%s' % nome in html:
                html = re.sub(r'<img class="costura" src="%s[^"]*"' % re.escape(nome), '<img class="costura" src="%s?v=%d"' % (nome, v), html)
            else:
                k = html.find('id="%s"' % eid)
                fim = html.find(">", k) + 1 if k >= 0 else 0
                if fim <= 0:
                    continue
                html = html[:fim] + tag + html[fim:]      # logo dentro do elemento: cobre a caixa dele e fica por cima
            mexeu = True
        if ".costura{" not in html:
            html = html.replace("</style>", ".costura{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:30}</style>", 1)
        open(idx, "w", encoding="utf-8").write(html)
        if not mexeu:
            break
    if os.path.exists(png):
        os.remove(png)
    json.dump(hist, open(os.path.join(pasta, "rebarba.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if hist:
        prim = [h for h in hist if h["volta"] == 1]; ult = {}
        for h_ in hist:
            ult[h_["esfera"]] = h_
        _registrar(dict(quando=time.strftime("%Y-%m-%d %H:%M"), trabalho=rel, esferas=len(esferas),
                        com_rebarba_antes=sum(1 for h_ in prim if h_["ruins"]), com_rebarba_depois=sum(1 for h_ in ult.values() if h_["ruins"]),
                        nota_antes=round(float(np.mean([h_["nota"] for h_ in prim])), 1) if prim else None,
                        nota_depois=round(float(np.mean([h_["nota"] for h_ in ult.values()])), 1)))
    return hist
