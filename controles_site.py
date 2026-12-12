# -*- coding: utf-8 -*-
"""(17/11, doug, tela "Configurações": "os controles de volume são botões de arrastar com estilo próprio; se ele não
conseguir reproduzir, reproduz 100% e adiciona no catálogo de variações") CONTROLES DE VERDADE COM O DESENHO DA IMAGEM.

  deslizante (controle de arrastar): a parte cheia, o trilho vazio e a bolinha são recortados da própria imagem; no site
      a bolinha anda com o mouse/dedo, a parte cheia acompanha e o "80%" ao lado muda;
  chave (liga/desliga): a pílula sem a bolinha + a bolinha recortadas; clique troca de lado; desligada fica sem cor.
O jogo lê e muda: CIS_JOGO.controle('sl1').valor / .definir(0.5); evento 'mudou' no elemento.
Cada controle marcado vira modelo no CATÁLOGO (aprendizado/controles/): na próxima imagem o CIS procura os parecidos
pela forma (comparação de recorte em várias escalas) e já cria o controle sozinho.
"""
import glob
import hashlib
import json
import os

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.abspath(__file__))
CATALOGO = os.path.join(RAIZ, "aprendizado", "controles")


def _px(c, W, H):
    x, y, w, h = c
    return int(max(0, x * W)), int(max(0, y * H)), int(min(W, (x + w) * W)), int(min(H, (y + h) * H))


def _bolinha(rec):
    """a bolinha: maior mancha clara e redonda; se não houver, a coluna mais clara."""
    hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
    S, V = hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    h, w = rec.shape[:2]
    for lim in (225, 200, 175):
        m = ((V > lim) & (S < 110)).astype(np.uint8)
        n, lab, st, cen = cv2.connectedComponentsWithStats(m)
        cand = [i for i in range(1, n) if st[i, 3] >= 0.35 * h and 0.55 <= st[i, 2] / max(1.0, st[i, 3]) <= 1.8]
        if cand:
            i = max(cand, key=lambda q: st[q, 4])
            r = max(st[i, 2], st[i, 3]) / 2.0
            return float(cen[i][0]), float(cen[i][1]), max(r, 0.3 * h)
    col = V.mean(axis=0)
    cx = float(np.argmax(col))
    return cx, h / 2.0, 0.45 * h


def _sprite_circulo(img, cx, cy, r):
    x0, y0, x1, y1 = int(cx - r - 2), int(cy - r - 2), int(cx + r + 3), int(cy + r + 3)
    H, W = img.shape[:2]
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    rec = img[y0c:y1c, x0c:x1c]
    yy, xx = np.mgrid[y0c:y1c, x0c:x1c]
    a = np.clip((r + 1.5 - np.hypot(xx - cx, yy - cy)) / 2.0, 0, 1)
    return np.dstack([rec, (a * 255).astype(np.uint8)]), (x0c, y0c, x1c - x0c, y1c - y0c)


def medir_e_recortar(el, img, pasta, W_an=None, H_an=None):
    """recorta as partes do controle (resolução cheia) e devolve os dados para o site; grava o modelo no catálogo."""
    H, W = img.shape[:2]
    x0, y0, x1, y1 = _px(el["caixa"], W, H)
    rec = img[y0:y1, x0:x1]
    if rec.size == 0 or min(rec.shape[:2]) < 6:
        return None
    h, w = rec.shape[:2]
    bx, by, br = _bolinha(rec)
    os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)
    pre = "assets/ctl_%s" % el["id"]
    bola, bb = _sprite_circulo(img, x0 + bx, y0 + by, br)
    cv2.imwrite(os.path.join(pasta, pre + "_bola.png"), bola)
    # o controle sem a bolinha (o lugar dela preenchido pelo entorno)
    mk = np.zeros((h, w), np.uint8)
    cv2.circle(mk, (int(bx), int(by)), int(br + 2), 255, -1)
    limpo = cv2.inpaint(rec, mk, 5, cv2.INPAINT_TELEA)
    d = dict(tipo=el["tipo"], caixa=el["caixa"], bola=pre + "_bola.png",
             bola_caixa=[bb[0] / W, bb[1] / H, bb[2] / W, bb[3] / H], raio=br / float(w))
    if el["tipo"] == "deslizante":
        v = float(np.clip((bx - br * 0.2) / max(1.0, w - br * 0.4), 0, 1))
        a, b = int(max(1, bx - br)), int(min(w - 1, bx + br))
        cheio = limpo[:, :max(2, a)]
        vazio = limpo[:, min(w - 2, b):]
        cv2.imwrite(os.path.join(pasta, pre + "_cheio.png"), cv2.resize(cheio, (w, h), interpolation=cv2.INTER_LINEAR))
        cv2.imwrite(os.path.join(pasta, pre + "_vazio.png"), cv2.resize(vazio, (w, h), interpolation=cv2.INTER_LINEAR))
        d.update(valor=round(el.get("controle", {}).get("valor", v) if el.get("controle", {}).get("valor") is not None else v, 3),
                 cheio=pre + "_cheio.png", vazio=pre + "_vazio.png")
    else:
        # a pílula de verdade dentro da caixa (a caixa marcada pode ser maior): parte colorida/clara ligada à bolinha
        hsv_ = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
        cor_ = (((hsv_[..., 1] > 110) & (hsv_[..., 2] > 150)) | ((hsv_[..., 2] > 225) & (hsv_[..., 1] < 90))).astype(np.uint8)
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats(cor_)
        li = lab_[int(min(h - 1, by)), int(min(w - 1, bx))]
        if li > 0:
            px0, px1 = st_[li, 0], st_[li, 0] + st_[li, 2]
        else:
            px0, px1 = 0, w
        lig = bx > (px0 + px1) / 2.0
        cv2.imwrite(os.path.join(pasta, pre + "_pilula.png"), limpo)
        folga = max(1.0, (px1 - px0) * 0.03)
        d.update(ligado=bool(el.get("controle", {}).get("ligado", lig)), pilula=pre + "_pilula.png",
                 pos_lig=round((px1 - br - folga) / float(w), 4), pos_desl=round((px0 + br + folga) / float(w), 4))
    if el.get("manual"):
        try:
            guardar_modelo(el["tipo"], rec)
        except Exception:
            pass
    return d


def guardar_modelo(tipo, rec):
    os.makedirs(CATALOGO, exist_ok=True)
    h = hashlib.md5(cv2.imencode(".png", rec)[1].tobytes()).hexdigest()[:10]
    arq = os.path.join(CATALOGO, "%s_%s.png" % (tipo, h))
    if not os.path.isfile(arq):
        cv2.imwrite(arq, rec)
        json.dump(dict(tipo=tipo, w=rec.shape[1], h=rec.shape[0]), open(arq[:-4] + ".json", "w", encoding="utf-8"))
    return arq


IRMAO_FOLGA = 0.07          # (25/11) o irmão na mesma coluna/linha de um controle achado vale a partir de 0,82 − 0,07


def achar_pelo_catalogo(img, elementos, minimo=0.82):
    """procura na imagem os controles do catálogo (formas já vistas), em várias escalas."""
    modelos = sorted(glob.glob(os.path.join(CATALOGO, "*.png")))
    if not modelos:
        return 0
    H, W = img.shape[:2]
    f = 1000.0 / W
    g = cv2.cvtColor(cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    achados = []
    for m in modelos:
        tipo = os.path.basename(m).split("_")[0]
        t0 = cv2.imread(m, cv2.IMREAD_GRAYSCALE)
        if t0 is None:
            continue
        for s in (0.7, 0.8, 0.9, 1.0, 1.12, 1.25, 1.4):
            t = cv2.resize(t0, None, fx=s * f, fy=s * f, interpolation=cv2.INTER_AREA)
            if t.shape[0] < 8 or t.shape[1] < 8 or t.shape[0] >= g.shape[0] or t.shape[1] >= g.shape[1]:
                continue
            r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)
            ys, xs = np.nonzero(r >= minimo - IRMAO_FOLGA)
            for yy, xx in zip(ys, xs):
                achados.append((float(r[yy, xx]), tipo, [xx / g.shape[1], yy / g.shape[0], t.shape[1] / g.shape[1], t.shape[0] / g.shape[0]]))
    achados.sort(key=lambda q: -q[0])
    fica = []

    def iou(a, b):
        ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
        iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
        return ix * iy / max(1e-9, a[2] * a[3] + b[2] * b[3] - ix * iy)
    ja = [e["caixa"] for e in elementos if e.get("tipo") in ("deslizante", "chave") and e.get("caixa") and not e.get("ignorar")]
    fortes = [a for a in achados if a[0] >= minimo]
    for v, tipo, c in fortes:
        if any(iou(c, q) > 0.3 for q in ja + [q[2] for q in fica]):
            continue
        fica.append((v, tipo, c))
    # (25/11, doug, tela Configurações: a 3ª chave só aparecia depois de marcar de novo) o controle achado serve de
    # MODELO para o irmão: o mesmo desenho, do mesmo tamanho, na MESMA COLUNA (ou linha) de um já achado, vale com um
    # pouco menos de igualdade (o fundo em volta muda de um painel para outro)
    for v, tipo, c in achados:
        if v >= minimo or any(iou(c, q) > 0.3 for q in ja + [q[2] for q in fica]):
            continue
        if any(t_ == tipo and abs(c[2] - q[2]) < 0.1 * q[2] and abs(c[3] - q[3]) < 0.1 * q[3]
               and (abs(c[0] - q[0]) < 0.25 * q[2] or abs(c[1] - q[1]) < 0.25 * q[3]) for v_, t_, q in fica if v_ >= minimo):
            fica.append((v, tipo, c))
    n = {"deslizante": 0, "chave": 0}
    for v, tipo, c in fica:
        n[tipo] = n.get(tipo, 0) + 1
        elementos.append(dict(id="%s%d" % ("sl" if tipo == "deslizante" else "ch", 100 + n[tipo]), tipo=tipo, caixa=[round(q, 5) for q in c], origem_ui=True,
                              revisao=("achado pelo catálogo de controles (%.0f%% igual a um que você marcou)" % (100 * v)) if v >= minimo else
                              ("irmão de um controle achado na mesma coluna/linha (%.0f%% igual ao que você marcou)" % (100 * v))))
    return len(fica)


JS = r"""<style>
.palco .el.ctl{touch-action:none;z-index:60}
.palco .el.ctl img{position:absolute;pointer-events:none;user-select:none;-webkit-user-drag:none}
.palco .el.ctl .c-cheio,.palco .el.ctl .c-vazio{inset:0;width:100%;height:100%;opacity:0}
.palco .el.ctl.mexeu .c-cheio,.palco .el.ctl.mexeu .c-vazio{opacity:1}
.palco .el.ctl .c-bola{transition:left .18s cubic-bezier(.2,.8,.2,1);cursor:grab}
.palco .el.ctl.arrastando .c-bola{transition:none;cursor:grabbing}
.palco .el.ctl.chave{cursor:pointer}.palco .el.ctl.chave .c-pil{inset:0;width:100%;height:100%;transition:filter .25s}
.palco .el.ctl.chave.desligada .c-pil{filter:grayscale(.95) brightness(.55)}
.ctl-rotulo{position:absolute;z-index:61;display:flex;align-items:center;justify-content:flex-start;font:600 1.05cqw/1 system-ui,sans-serif;color:#eef2ff;white-space:nowrap}
</style>
<script>
/* (17/11) controles com o desenho da imagem. Ex.: CIS_JOGO.controle('sl1').definir(0.5) · el.addEventListener('mudou', ...) */
window.CIS_JOGO = window.CIS_JOGO || {};
(function(){
  const todos = {};
  document.querySelectorAll('.el.ctl').forEach(el => {
    const d = JSON.parse(el.dataset.ctl || '{}'); const bola = el.querySelector('.c-bola'); const palco = el.parentElement;
    const r = el.getBoundingClientRect.bind(el);
    let rot = null;
    const escreve = (v) => { if (!d.rotulo) return; if (!rot) { rot = document.createElement('div'); rot.className = 'ctl-rotulo';
        const c = d.rotulo; rot.style.cssText += `left:${(c[0] - .004) * 100}%;top:${(c[1] - .006) * 100}%;width:${(c[2] + .02) * 100}%;height:${(c[3] + .012) * 100}%;background:${d.fundo_rotulo || '#0b1030'}`;
        palco.appendChild(rot); } rot.textContent = Math.round(v * 100) + '%'; };
    if (d.tipo === 'deslizante') {
      const cheio = el.querySelector('.c-cheio'), vazio = el.querySelector('.c-vazio');
      const pinta = v => { v = Math.max(0, Math.min(1, v)); d.valor = v; const L = d.bola_esq + v * d.bola_curso;
        bola.style.left = (L * 100) + '%'; const corte = (L + d.bola_meia) * 100;
        cheio.style.clipPath = `inset(0 ${100 - corte}% 0 0)`; vazio.style.clipPath = `inset(0 0 0 ${corte}%)`; };
      pinta(d.valor);
      const peloMouse = ev => { const b = r(); return (ev.clientX - b.left) / b.width; };
      el.addEventListener('pointerdown', ev => { el.setPointerCapture(ev.pointerId); el.classList.add('arrastando', 'mexeu');
        const mv = e2 => { pinta((peloMouse(e2) - d.bola_esq - d.bola_meia) / d.bola_curso); escreve(d.valor); };
        mv(ev); const up = () => { el.classList.remove('arrastando'); el.removeEventListener('pointermove', mv); el.removeEventListener('pointerup', up);
          el.dispatchEvent(new CustomEvent('mudou', {detail: d.valor})); };
        el.addEventListener('pointermove', mv); el.addEventListener('pointerup', up); });
      todos[el.id] = { get valor(){ return d.valor; }, definir(v){ el.classList.add('mexeu'); pinta(v); escreve(d.valor); el.dispatchEvent(new CustomEvent('mudou', {detail: d.valor})); return this; } };
    } else {
      const pos = () => { bola.style.left = ((d.ligado ? d.pos_lig : d.pos_desl) * 100 - d.bola_meia * 100) + '%'; el.classList.toggle('desligada', !d.ligado);
        el.setAttribute('aria-checked', d.ligado ? 'true' : 'false'); };
      pos();
      const troca = () => { d.ligado = !d.ligado; pos(); el.dispatchEvent(new CustomEvent('mudou', {detail: d.ligado})); };
      el.addEventListener('click', troca); el.addEventListener('keydown', e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); troca(); } });
      todos[el.id] = { get valor(){ return d.ligado; }, definir(v){ d.ligado = !!v; pos(); el.dispatchEvent(new CustomEvent('mudou', {detail: d.ligado})); return this; } };
    }
  });
  CIS_JOGO.controle = id => todos[id] || null;
})();
</script>"""


def html(el, d, rotulo=None, fundo_rotulo=None):
    """o pedaço de HTML do controle (posições em % da caixa do controle)."""
    x, y, w, h = el["caixa"]
    bx, by, bw, bh = d["bola_caixa"]
    meia = bw / 2.0 / w
    dados = dict(tipo=d["tipo"], bola_meia=round(meia, 4))
    bola = '<img class="c-bola" src="%s" alt="" draggable="false" style="top:%.3f%%;height:%.3f%%;width:%.3f%%">' % (
        d["bola"], (by - y) / h * 100, bh / h * 100, bw / w * 100)
    if d["tipo"] == "deslizante":
        esq = 0.0
        v0 = min(1.0, max(0.0, ((bx - x) / w) / max(1e-6, 1 - 2 * meia)))      # mesma posição da bolinha da imagem
        dados.update(valor=round(v0, 4), bola_esq=esq, bola_curso=round(1 - 2 * meia, 4), rotulo=rotulo, fundo_rotulo=fundo_rotulo)
        corpo = '<img class="c-vazio" src="%s" alt=""><img class="c-cheio" src="%s" alt="">%s' % (d["vazio"], d["cheio"], bola)
        cls, extra = "ctl deslizante", ' role="slider" aria-valuemin="0" aria-valuemax="100" aria-valuenow="%d" tabindex="0"' % round(100 * d["valor"])
    else:
        dados.update(ligado=d["ligado"], pos_lig=d["pos_lig"], pos_desl=d["pos_desl"])
        corpo = '<img class="c-pil" src="%s" alt="">%s' % (d["pilula"], bola)
        cls, extra = "ctl chave", ' role="switch" tabindex="0"'
    import html as H_
    return '<div class="el %s" id="%s" data-tipo="%s" data-ctl=\'%s\'%s style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%">%s</div>' % (
        cls, el["id"], d["tipo"], H_.escape(json.dumps(dados), quote=True), extra, x * 100, y * 100, w * 100, h * 100, corpo)
