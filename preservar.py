# -*- coding: utf-8 -*-
"""(12/11, Douglas) "Analisar" sem perder o que você fez, e "Atualizar" que só refaz o que mudou.

1) mesclar(): a análise nova NUNCA apaga as suas marcações. Fica tudo o que você tem agora (com os seus ajustes
   finos); da análise nova só entra o que é novo de verdade. O que você apagou antes nesta imagem não volta
   (vale como aprendizado negativo) e o cérebro do CIS (grafo) dá a opinião dele sobre cada detecção nova.
2) mudancas(): compara os elementos de agora com os da última geração e diz quem mudou + quem é atingido
   (efeito dominó: quem encosta numa caixa que mudou, a órbita/percurso ligado, a esfera dentro da área).
3) guardar_esferas()/repor_esferas(): a calibração (cores, névoa, borda, costura) de uma esfera que NÃO mudou
   é guardada antes de gerar e reposta depois, então só as esferas mudadas passam pela calibração de novo.
"""
import hashlib
import json
import os
import re

import cerebro_cis as CER

IGNORAR_CHAVES = {"editado", "aprendido", "novo_da_analise", "opiniao_grafo"}


def _caixa(e):
    c = e.get("caixa") or [0, 0, 0, 0]
    if e.get("cx") is not None and e.get("r"):
        return [e["cx"] - e["r"], e["cy"] - e["r"], 2 * e["r"], 2 * e["r"]]
    return c


def iou(a, b):
    ax, ay, aw, ah = _caixa(a)
    bx, by, bw, bh = _caixa(b)
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    inter = ix * iy
    uni = aw * ah + bw * bh - inter
    return inter / uni if uni > 0 else 0.0


def _mesmo(a, b):
    """Mesma coisa? Caixas bem sobrepostas, ou centro de uma dentro da outra com tamanho parecido."""
    if iou(a, b) >= 0.35:
        return True
    ax, ay, aw, ah = _caixa(a)
    bx, by, bw, bh = _caixa(b)
    cx, cy = ax + aw / 2, ay + ah / 2
    dentro = bx <= cx <= bx + bw and by <= cy <= by + bh
    return dentro and 0.4 <= (aw * ah + 1e-9) / (bw * bh + 1e-9) <= 2.5


def arq_apagados(pasta):
    return os.path.join(pasta, "apagados.json")


def apagados(pasta):
    try:
        return json.load(open(arq_apagados(pasta), encoding="utf-8"))
    except Exception:
        return []


def anotar_apagados(pasta, originais, finais):
    """Quem estava na análise e você apagou: fica anotado (não volta numa análise nova desta imagem)."""
    ids = {e.get("id") for e in finais or []}
    lista = apagados(pasta)
    for o in originais or []:
        if o.get("id") not in ids and o.get("tipo") != "percurso" and not any(iou(o, q) > 0.85 and o.get("tipo") == q.get("tipo") for q in lista):   # (rodada final A1) só junta os quase idênticos
            lista.append(dict(id=o.get("id"), tipo=o.get("tipo"), caixa=o.get("caixa"), cx=o.get("cx"), cy=o.get("cy"), r=o.get("r")))
    with open(arq_apagados(pasta), "w", encoding="utf-8") as fh:
        json.dump(lista, fh, ensure_ascii=False)
    return lista


# (13/11, Douglas) "o Analisar só completa: não pode mudar o que eu marquei". Uma coisa nova que cai DENTRO de um item
# que você marcou à mão (botão, campo, texto...) é parte dele: não entra por cima. Área/efeito/vento são grupos: o que está dentro continua.
_INTEIROS = {"botao", "botao_icone", "campo", "texto", "texto_editado", "componente", "esfera", "estrela", "cartao", "painel", "intocado", "manter"}


def _dentro_de_marcado(n, atuais):
    nx, ny, nw, nh = _caixa(n)
    if nw * nh <= 0:
        return False
    for a in atuais:
        if not (a.get("manual") or a.get("editado")) or a.get("tipo") not in _INTEIROS or a.get("ignorar"):
            continue
        ax, ay, aw, ah = _caixa(a)
        ix = max(0.0, min(ax + aw, nx + nw) - max(ax, nx))
        iy = max(0.0, min(ay + ah, ny + nh) - max(ay, ny))
        if ix * iy >= 0.6 * nw * nh:
            return True
    return False


def mesclar(novos, atuais, pasta, img=None):
    """Junta a análise nova com o que você tem. Devolve (elementos, resumo)."""
    atuais = [dict(e) for e in atuais or []]
    neg = apagados(pasta)
    usados = set()
    entram, voltariam, ja_tem, grafo_esconde = [], 0, 0, 0
    proximo = 1 + max([int(m.group(1)) for e in atuais for m in [re.match(r"[a-z]+(\d+)$", str(e.get("id") or ""))] if m] + [0])
    for n in novos or []:
        if n.get("tipo") == "percurso":
            continue
        if any(_mesmo(n, a) for a in atuais) or _dentro_de_marcado(n, atuais):
            ja_tem += 1
            continue
        if any(_mesmo(n, q) and (q.get("tipo") == n.get("tipo") or iou(n, q) > 0.6) for q in neg):
            voltariam += 1               # você apagou isso antes: não volta
            continue
        e = dict(n)
        # id novo que não bate com nenhum seu
        while True:
            nid = "%s%d" % (re.sub(r"\d+$", "", str(e.get("id") or "e")) or "e", proximo)
            proximo += 1
            if nid not in usados and not any(a.get("id") == nid for a in atuais):
                break
        e["id"] = nid
        usados.add(nid)
        e["novo_da_analise"] = True
        op = None
        try:
            op = CER.opiniao(e, img)
        except Exception:
            pass
        if op:
            e["opiniao_grafo"] = dict(acao=op["acao"], energia=op["energia"], suporte=op["suporte"])
            # regra que já nasceu forte: você sempre apaga/esconde coisas assim → entra escondida (não vai para o site)
            if op["acao"] in ("acao:apagou", "acao:escondeu") and op["energia"] >= 0.6 and op["suporte"] >= 5:
                e["ignorar"] = True
                grafo_esconde += 1
        entram.append(e)
    res = dict(mantidos=len(atuais), novos=len(entram), ja_tinha=ja_tem, nao_voltaram=voltariam, escondidos_pelo_grafo=grafo_esconde)
    return atuais + entram, res


# ------------------------------------------------------------------ Atualizar (só o que mudou)
def _impressao(e):
    return hashlib.sha1(json.dumps({k: v for k, v in e.items() if k not in IGNORAR_CHAVES}, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def mudancas(antes, agora):
    """ids que mudaram (inclui novos e apagados) + o efeito dominó. Devolve (mudados, atingidos)."""
    A = {e.get("id"): e for e in antes or []}
    B = {e.get("id"): e for e in agora or []}
    mud = {k for k in set(A) | set(B) if k not in A or k not in B or _impressao(A[k]) != _impressao(B[k])}
    ating = set(mud)
    if mud:
        todos = list(B.values())
        caixas = [A.get(k) or B.get(k) for k in mud]
        for e in todos:
            k = e.get("id")
            if k in ating:
                continue
            # dominó: encosta numa caixa mudada, ou está ligado a ela (percurso, órbita, centro)
            lig = {e.get("percurso_id"), (e.get("orbita") or {}).get("centro") if isinstance(e.get("orbita"), dict) else None, e.get("centro")}
            if lig & mud or any(c is not None and iou(e, c) > 0.0 for c in caixas):
                ating.add(k)
    return mud, ating


ARQS_ESFERA = ("_cores.png", "_nevoa.png", "_costura.png")


def guardar_esferas(pasta, elementos, ids):
    """Guarda a calibração das esferas que não mudaram (arquivos + dados da borda no HTML)."""
    idx = os.path.join(pasta, "index.html")
    if not os.path.isfile(idx):
        return {}
    html = open(idx, encoding="utf-8").read()
    out = {}
    for e in elementos:
        k = e.get("id")
        if e.get("tipo") != "esfera" or k not in ids:
            continue
        g = dict(arquivos={}, e4=None, costura=False)
        for suf in ARQS_ESFERA:
            p = os.path.join(pasta, "assets", k + suf)
            if os.path.isfile(p):
                g["arquivos"][suf] = open(p, "rb").read()
        m = re.search(r"(id=\"%s\"[^>]*>.*?data-e4=')([^']*)(')" % re.escape(k), html, re.S)
        if m:
            g["e4"] = m.group(2)
        g["costura"] = ('class="costura" src="assets/%s_costura.png' % k) in html
        out[k] = g
    return out


def repor_esferas(pasta, guardado):
    """Depois de gerar: devolve a calibração guardada às esferas que não mudaram."""
    if not guardado:
        return 0
    idx = os.path.join(pasta, "index.html")
    html = open(idx, encoding="utf-8").read()
    n = 0
    for k, g in guardado.items():
        if ('id="%s"' % k) not in html:
            continue
        for suf, b in g["arquivos"].items():
            p = os.path.join(pasta, "assets", k + suf)
            if suf == "_costura.png" or os.path.isfile(p):
                with open(p, "wb") as fh:
                    fh.write(b)
        if g["e4"] is not None:
            m = re.search(r"(id=\"%s\"[^>]*>.*?data-e4=')([^']*)(')" % re.escape(k), html, re.S)
            if m:
                html = html[:m.start(2)] + g["e4"] + html[m.end(2):]
        nome = "assets/%s_cores.png" % k
        html = re.sub(re.escape(nome) + r"(\?v=\d+)?", nome + "?v=r", html)
        if g["costura"] and ('class="costura" src="assets/%s_costura.png' % k) not in html:
            i = html.find('id="%s"' % k)
            fim = html.find(">", i) + 1 if i >= 0 else 0
            if fim > 0:
                html = html[:fim] + '<img class="costura" src="assets/%s_costura.png?v=r" alt="" draggable="false">' % k + html[fim:]
                if ".costura{" not in html:
                    html = html.replace("</style>", ".costura{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:30}</style>", 1)
        n += 1
    open(idx, "w", encoding="utf-8").write(html)
    return n


def ler_json(p, padrao=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return padrao
