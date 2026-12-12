# (12/11, Douglas) CIS – Redirecionador: guarda os "sites de redirecionamento" montados na tela web/redirecionador.html.
# O código (index.html) é escrito no navegador, pelo próprio construtor; aqui só salvamos e listamos, numa pasta por
# redirecionador:  saidas/redirecionadores/<nome>/index.html  +  redirecionador.json (os cartões, para reabrir e editar).
# Ligado ao servidor.py por duas linhas (rotas /api/redir/...), para não mexer no resto do servidor.
import os, re, json, time, unicodedata

SUB = "redirecionadores"


def _slug(nome):
    s = unicodedata.normalize("NFKD", str(nome or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    return s[:60] or "redirecionador"


def _base(saidas):
    b = os.path.join(saidas, SUB)
    os.makedirs(b, exist_ok=True)
    return b


def _pasta(saidas, nome):
    """pasta de um redirecionador, só dentro de saidas/redirecionadores (nada de ../)"""
    if not re.fullmatch(r"[a-z0-9_]{1,60}", nome or ""):
        return None
    return os.path.join(_base(saidas), nome)


def _gravar(arq, texto):
    with open(arq + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)
    os.replace(arq + ".tmp", arq)


def _url(pasta):
    return "/saidas/%s/%s/index.html" % (SUB, pasta)


def get(rota, q, saidas):
    """devolve (objeto, código) ou None se a rota não for do redirecionador"""
    if rota == "/api/redir/lista":
        b, itens = _base(saidas), []
        for p in os.listdir(b):
            arq = os.path.join(b, p, "redirecionador.json")
            if os.path.isfile(arq):
                try:
                    with open(arq, encoding="utf-8") as fh:
                        nome = (json.load(fh) or {}).get("nome") or p
                except Exception:
                    nome = p
                t = os.path.getmtime(arq)
                itens.append(dict(pasta=p, nome=nome, t=t, quando=time.strftime("%d/%m %H:%M", time.localtime(t)), url=_url(p)))
        itens.sort(key=lambda x: -x["t"])
        return dict(itens=itens), 200
    if rota == "/api/redir/abrir":
        p = (q.get("pasta") or [""])[0]
        pasta = _pasta(saidas, p)
        arq = pasta and os.path.join(pasta, "redirecionador.json")
        if not arq or not os.path.isfile(arq):
            return {"erro": "redirecionador não encontrado"}, 404
        with open(arq, encoding="utf-8") as fh:
            return dict(projeto=json.load(fh), url=_url(p)), 200
    return None


def post(rota, dados, saidas):
    if rota == "/api/redir/salvar":
        html = dados.get("html") or ""
        projeto = dados.get("projeto") or {}
        if not html.lstrip().lower().startswith("<!doctype html") or len(html) > 2_000_000:
            return {"erro": "código inválido"}, 400
        # reaproveita a pasta se o projeto já foi salvo antes (renomear não cria outra pasta)
        p = str(projeto.get("pasta") or "")
        if not re.fullmatch(r"[a-z0-9_]{1,60}", p):
            p0 = p = _slug(dados.get("nome"))
            k = 2
            while os.path.exists(os.path.join(_base(saidas), p)):   # nome repetido de outro redirecionador: não sobrescreve
                p = "%s_%d" % (p0[:56], k)
                k += 1
        pasta = _pasta(saidas, p)
        os.makedirs(pasta, exist_ok=True)
        projeto["pasta"] = p
        projeto["salvo_em"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _gravar(os.path.join(pasta, "index.html"), html)
        _gravar(os.path.join(pasta, "redirecionador.json"), json.dumps(projeto, ensure_ascii=False, indent=1))
        return dict(ok=True, pasta=p, url=_url(p), caminho=os.path.join(pasta, "index.html")), 200
    return None
