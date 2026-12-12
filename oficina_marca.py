# -*- coding: utf-8 -*-
"""(15/11, pedido do doug) OFICINA INTERNA DE RECEITAS: a bancada mora DENTRO do CIS.

Enquanto o CIS está aberto, a oficina trabalha sozinha em segundo plano, devagar (um cenário por vez, com pausa, e
para quando você está usando o programa):
  1. monta um cenário com resposta conhecida: uma foto limpa (das imagens que já passaram pelo CIS ou textura) com
     uma marca posta por ela (texto, logo, mosaico, contorno, sujo);
  2. roda a população de receitas (ordem dos motores + as variáveis de cada passo, ver variaveis_marca.py) e mede
     quanto cada uma devolveu da foto verdadeira;
  3. guarda as medidas para o JUIZ (é ele que escolhe nas suas fotos, onde a resposta não existe);
  4. de tempos em tempos troca as piores por receitas novas: troca a ordem, repete um passo, muda variáveis, cruza
     o começo de uma com o fim de outra;
  5. SÓ FICA O QUE SOBE: uma receita só entra no livro quando ganha, em média, do melhor motor sozinho e da que já
     estava no livro para a mesma situação.

Seu retorno manda mais que o laboratório: 👍 numa receita põe ela (e variações dela) na população; 👎 tira a receita
daquela situação e a oficina tenta outras combinações. Estado em aprendizado/oficina_marca.json.
"""
import json
import os
import random
import threading
import time

import numpy as np

import receitas_marca as RM
import restaurador as RS
import variaveis_marca as VM

ARQ = os.path.join(RS.APR, "oficina_marca.json")
ARQ_EXEMPLOS = os.path.join(RS.APR, "oficina_juiz.npz")
SIMPLES = ["C:m", "F:m", "P:m", "T:m", "N:m", "O:m", "G:m", "K:m", "C:r"]
LETRAS = [l for l in RM.LETRAS if l not in ("L", "X")]
TAM_POP = 28
PAUSA = 1.5                    # segundos de folga entre um cenário e outro (modo leve)
MIN_N = 12                     # cenários mínimos de uma situação antes de promover
GANHO_MIN = 0.2                # dB acima do melhor motor sozinho

_trava = threading.Lock()
_fio = None
_ocupado = 0.0                 # marca_api avisa quando você está usando: a oficina espera


def avisar_uso():
    global _ocupado
    _ocupado = time.time()


def _ler():
    try:
        return json.load(open(ARQ, encoding="utf-8"))
    except Exception:
        return dict(ligada=True, semente=500000, cenarios=0, testes=0, promovidas=0, populacao={}, descobertas=[], inicio=None)


def _gravar(e):
    os.makedirs(RS.APR, exist_ok=True)
    tmp = ARQ + ".tmp"
    json.dump(e, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ)


def estado():
    e = _ler()
    pop = e.get("populacao", {})
    melhores = sorted(((k, v) for k, v in pop.items() if v.get("n", 0) >= 5), key=lambda kv: -kv[1]["soma"] / kv[1]["n"])[:8]
    return dict(ligada=e.get("ligada", True), rodando=bool(_fio and _fio.is_alive()), cenarios=e.get("cenarios", 0),
                testes=e.get("testes", 0), promovidas=e.get("promovidas", 0), populacao=len(pop),
                melhores=[dict(receita=k, texto=RM.descrever(k), media_db=round(v["soma"] / v["n"], 2), n=v["n"]) for k, v in melhores],
                descobertas=e.get("descobertas", [])[-10:], variaveis=VM.contar(), inicio=e.get("inicio"),
                juiz=juiz_confiavel()[1], juiz_confiavel=juiz_confiavel()[0])


def ligar(sim=True):
    e = _ler()
    e["ligada"] = bool(sim)
    _gravar(e)
    if sim:
        iniciar()
    return estado()


def iniciar():
    """Começa o fio da oficina (uma vez por processo). Chamado pelo marca_api quando a área é usada."""
    global _fio
    with _trava:
        if _fio and _fio.is_alive():
            return
        if not _ler().get("ligada", True):
            return
        _fio = threading.Thread(target=_laco, name="oficina_marca", daemon=True)
        _fio.start()


# ------------------------------------------------------------------ população
def _sementes(e):
    pop = e.setdefault("populacao", {})
    base = list(SIMPLES) + [r["receita"] for r in (RM.livro().get("geral") or [])]
    for sit, rr in (RM.livro().get("por_situacao") or {}).items():
        base += [r["receita"] for r in rr]
    for sit, vv in (RM.livro().get("votos") or {}).items():
        base += [k for k, v in vv.items() if v.get("bom", 0) > v.get("ruim", 0)]
    for r in base:
        pop.setdefault(r, dict(n=0, soma=0.0, sit={}))


def _valida(ps):
    out = []
    for p in ps:
        l = p.split(":")[0]
        if l == "K":
            if not out and p.startswith("K:m"):
                out.append(p)
            elif len(out) == 1 and out[0].startswith("K:m") and p.startswith("K:r"):
                out.append(p)
            continue
        out.append(p)
    return out[:6]


def mutar(r, rng):
    """Uma receita nova a partir de r: troca a ordem, repete, insere, tira, troca letra/área ou muda variáveis."""
    ps = RM._passos(r)
    op = rng.choice(["variavel", "variavel", "variavel", "inserir", "repetir", "trocar", "tirar", "letra", "area"])
    if op == "variavel" and ps:
        i = rng.randrange(len(ps))
        l, a, v = VM.ler_passo(ps[i])
        ps[i] = VM.escrever_passo(l, a, VM.sortear(l, rng, v))
    elif op == "inserir":
        l = rng.choice(LETRAS)
        a = rng.choice("rob") if l != "K" else "r"
        v = VM.sortear(l, rng) if rng.random() < 0.5 else {}
        ps.insert(rng.randrange(len(ps) + 1), VM.escrever_passo(l, a, v))
    elif op == "repetir" and ps:
        i = rng.randrange(len(ps))
        l, a, v = VM.ler_passo(ps[i])
        ps.insert(i + 1, VM.escrever_passo(l, "r", v))          # "o 1 de novo sobre o resultado"
    elif op == "trocar" and len(ps) > 1:
        i = rng.randrange(len(ps) - 1)
        ps[i], ps[i + 1] = ps[i + 1], ps[i]
    elif op == "tirar" and len(ps) > 1:
        ps.pop(rng.randrange(len(ps)))
    elif op == "letra" and ps:
        i = rng.randrange(len(ps))
        l, a, v = VM.ler_passo(ps[i])
        ps[i] = VM.escrever_passo(rng.choice(LETRAS), a, {})
    elif op == "area" and ps:
        i = rng.randrange(len(ps))
        l, a, v = VM.ler_passo(ps[i])
        ps[i] = VM.escrever_passo(l, rng.choice("mrob"), v)
    ps = _valida(ps)
    return ">".join(ps) if ps else r


def cruzar(a, b, rng):
    pa, pb = RM._passos(a), RM._passos(b)
    if not pa or not pb:
        return a
    ps = _valida(pa[:rng.randint(1, len(pa))] + pb[rng.randint(0, len(pb) - 1):])
    return ">".join(ps) if ps else a


def _renovar(e, rng):
    """As piores saem; entram filhas das melhores. Receitas com 👎 na situação não voltam; com 👍 ganham filhas."""
    pop = e["populacao"]
    media = {k: v["soma"] / v["n"] for k, v in pop.items() if v["n"] >= 4}
    if len(media) < 6:
        return
    ordem = sorted(media, key=lambda k: -media[k])
    fora = [k for k in ordem[TAM_POP // 2:] if k not in SIMPLES and pop[k]["n"] >= 8]
    for k in fora[: max(0, len(pop) - TAM_POP + 8)]:
        pop.pop(k, None)
    votos = RM.livro().get("votos") or {}
    boas = [k for vv in votos.values() for k, v in vv.items() if v.get("bom", 0) > v.get("ruim", 0)]
    pais = ordem[:8] + boas
    novos = 0
    while novos < 8:
        c = mutar(rng.choice(pais), rng) if rng.random() < 0.65 else cruzar(rng.choice(pais), rng.choice(pais), rng)
        if c and c not in pop:
            pop[c] = dict(n=0, soma=0.0, sit={})
            novos += 1


# ------------------------------------------------------------------ promoção (só fica o que sobe)
def _promover(e):
    pop = e["populacao"]
    lv = RM.livro()
    ps = lv.setdefault("por_situacao", {})
    ruins = {sit: {k for k, v in vv.items() if v.get("ruim", 0) > v.get("bom", 0)} for sit, vv in (lv.get("votos") or {}).items()}
    mudou = []
    sits = {s for v in pop.values() for s in v.get("sit", {})}
    for sit in sits:
        m = {k: v["sit"][sit][1] / v["sit"][sit][0] for k, v in pop.items() if v.get("sit", {}).get(sit, [0])[0] >= MIN_N}
        if not m:
            continue
        simples = max((m[k] for k in SIMPLES if k in m), default=None)
        if simples is None:
            continue
        atual = {r["receita"]: r for r in ps.get(sit, [])}
        melhor_atual = max((m.get(k, -99) for k in atual), default=-99)
        cands = sorted((k for k in m if k not in SIMPLES and k not in ruins.get(sit, set())), key=lambda k: -m[k])
        for k in cands[:2]:
            if m[k] > simples + GANHO_MIN and m[k] > melhor_atual + 0.05 and k not in atual:
                ent = dict(receita=k, media_db=round(m[k], 2), n=pop[k]["sit"][sit][0], ganho_db=round(m[k] - simples, 2),
                           texto=RM.descrever(k), de="oficina", quando=time.strftime("%Y-%m-%d %H:%M"))
                ps[sit] = sorted([ent] + list(atual.values()), key=lambda r: -r.get("media_db", 0))[:4]
                mudou.append(dict(ent, situacao=sit))
                melhor_atual = m[k]
                break
    if mudou:
        RM.gravar_livro(lv)
        try:
            import gep_cis
            for m in mudou:
                gep_cis.variaveis_da_receita(m["receita"])
        except Exception as ex:
            print("oficina: grafo das variáveis falhou:", ex)
        e["promovidas"] = e.get("promovidas", 0) + len(mudou)
        e.setdefault("descobertas", []).extend(mudou)
        e["descobertas"] = e["descobertas"][-60:]
    return mudou


# ------------------------------------------------------------------ um cenário
def _cenario(sem, receitas):
    import testar_receitas_marca as TR
    TR.TM.carregar(None)
    return TR.rodar_receitas((sem, receitas))


def um_ciclo(e, rng):
    _sementes(e)
    pop = e["populacao"]
    # as que têm menos testes primeiro (todas acabam medidas), no máximo 14 por cenário
    receitas = sorted(pop, key=lambda k: (pop[k]["n"], rng.random()))[:14]
    sem = e.get("semente", 500000)
    e["semente"] = sem + 1
    r = _cenario(sem, receitas)
    if not r:
        return None
    for k, v in r["notas"].items():
        if k not in pop:
            continue
        p = pop[k]
        p["n"] += 1
        p["soma"] += float(min(v, 60.0))
        s = p.setdefault("sit", {}).setdefault(r["sit"], [0, 0.0])
        s[0] += 1
        s[1] += float(min(v, 60.0))
    e["cenarios"] = e.get("cenarios", 0) + 1
    e["testes"] = e.get("testes", 0) + len(r["notas"])
    _conferir_juiz(e, r)                 # antes de aprender com este cenário: o juiz acertou sem ver a resposta?
    _guardar_exemplos(r["X"])
    # grafo (contrato GEP): as 2 melhores e a pior do cenário viram episódios da simulação própria
    try:
        import gep_cis
        ordem = sorted(r["notas"], key=lambda k: -r["notas"][k])
        for k in ordem[:2] + ordem[-1:]:
            ganho = r["notas"][k] - r["nada"]
            gep_cis.episodio(k, r["sit"], 0.5 + max(-0.5, min(0.5, ganho / 20.0)),
                             texto="cenário %d (%s): %.1f dB, sem mexer %.1f dB" % (sem, r["tipo"], r["notas"][k], r["nada"]),
                             origem="simulacao_propria")
    except Exception as ex:
        print("oficina: grafo falhou:", ex)
    return r


def _conferir_juiz(e, r):
    """Prova cega do juiz em cada cenário: entre as receitas que rodaram, a que ele escolhe ganha (de verdade) do jeito
    de sempre (carimbo, ou a camada quando não tem carimbo)? O app só deixa a receita substituir o jeito de sempre
    quando esse acerto passa de 70% em 30 cenários ou mais."""
    notas = r["notas"]
    base = "K:m" if "K:m" in notas else "C:m" if "C:m" in notas else None
    if base is None or len(r["X"]) != len(notas):
        return
    jz = RM.juiz()
    prev = {k: jz.nota(np.asarray(x, np.float32)) for k, (x, _) in zip(notas, r["X"])}
    esc = max(prev, key=prev.get)
    if prev[esc] <= prev[base] + 0.25:
        esc = base
    j = e.setdefault("juiz", dict(n=0, acertos=0, ganho=0.0, ganho_possivel=0.0))
    j["n"] += 1
    j["acertos"] += int(notas[esc] >= notas[base] - 0.1)
    j["ganho"] += float(notas[esc] - notas[base])
    j["ganho_possivel"] += float(max(notas.values()) - notas[base])


def juiz_confiavel():
    j = _ler().get("juiz") or {}
    n = j.get("n", 0)
    return n >= 30 and j.get("acertos", 0) / n >= 0.7 and j.get("ganho", 0) > 0, dict(
        n=n, acerto=round(j.get("acertos", 0) / n, 3) if n else None, ganho_medio=round(j.get("ganho", 0) / n, 2) if n else None,
        ganho_possivel=round(j.get("ganho_possivel", 0) / n, 2) if n else None)


_buf = []


def _guardar_exemplos(X, forcar=False):
    """Medidas + nota verdadeira viram exemplos do juiz (gravados em lote)."""
    _buf.extend(X)
    if len(_buf) < 200 and not forcar:
        return
    Xn = np.array([x for x, _ in _buf], np.float32)
    yn = np.array([v for _, v in _buf], np.float32)
    _buf.clear()
    if os.path.isfile(ARQ_EXEMPLOS):
        d = np.load(ARQ_EXEMPLOS)
        if d["X"].ndim == 2 and d["X"].shape[1] == Xn.shape[1]:
            Xn, yn = np.concatenate([d["X"], Xn])[-60000:], np.concatenate([d["y"], yn])[-60000:]
    np.savez_compressed(ARQ_EXEMPLOS, X=Xn, y=yn)
    RM.juiz(recarregar=True)


def _laco():
    rng = random.Random()
    e = _ler()
    e["inicio"] = e.get("inicio") or time.strftime("%Y-%m-%d %H:%M")
    while True:
        e2 = _ler()
        if not e2.get("ligada", True):
            _gravar(e)
            return
        if time.time() - _ocupado < 20:          # você está usando o CIS: espera
            time.sleep(3)
            continue
        try:
            um_ciclo(e, rng)
        except Exception as ex:
            print("oficina: cenário falhou:", ex)
        if e.get("cenarios", 0) % 6 == 0:
            _renovar(e, rng)
        if e.get("cenarios", 0) % 12 == 0:
            _promover(e)
        # o que entrou de fora enquanto o cenário rodava (combinações do "tá errado", ligar/pausar) não se perde
        e2 = _ler()
        e["ligada"] = e2.get("ligada", True)
        for k, v in (e2.get("populacao") or {}).items():
            e["populacao"].setdefault(k, v)
        e["ultimo"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _gravar(e)
        time.sleep(PAUSA)


# ------------------------------------------------------------------ "tá errado": outras combinações para esta foto
def outras(img, M, cor=None, proteger=None, carimbo=None, carimbo_pronto=None, atual=None, n=4, tentativas=24, tempo_max=40.0):
    """Você disse que ficou errado: a oficina monta combinações novas (variações da receita usada, das melhores da
    situação e das que você aprovou), mede com o juiz e devolve as n melhores para você escolher."""
    t = time.time()
    H, W = img.shape[:2]
    K = RM.tirar_carimbo(img, carimbo, proteger, pronto=carimbo_pronto)
    if K is not None:
        M = M | K["M2"]
    caixa = RM.recorte(M, H, W)
    P = RM.preparar(img, M, cor, proteger, caixa=caixa, K=K, carimbo=carimbo)
    if not P["M"].any():
        return []
    sit = RS.situacao(P["cv"])
    rng = random.Random()
    pais = [p for p in ([atual] if atual else []) + RM.candidatas(sit, com_carimbo=K is not None) if p]
    e = _ler()
    pais += [k for k, v in sorted(e.get("populacao", {}).items(), key=lambda kv: -(kv[1]["soma"] / max(1, kv[1]["n"])))[:6]]
    vistos, cands = set([atual]) if atual else set(), []
    while len(cands) < tentativas and time.time() - t < tempo_max:
        c = mutar(rng.choice(pais), rng) if rng.random() < 0.7 else cruzar(rng.choice(pais), rng.choice(pais), rng)
        if K is None and c.startswith("K:"):
            continue
        if c in vistos:
            continue
        vistos.add(c)
        r = RM.aplicar(P, c)
        if r is None:
            continue
        J, tipo, feito = r
        cands.append((RM.juiz().nota(RM.medidas(P, J, tipo)), feito, J, tipo))
    cands.sort(key=lambda q: -q[0])
    x0, y0, x1, y1 = caixa
    out, usados = [], set()
    for nota, rec, Jc, tc in cands:
        if rec in usados:
            continue
        usados.add(rec)
        J = img.copy(); J[y0:y1, x0:x1] = Jc
        tipo = np.zeros(img.shape[:2], np.uint8); tipo[y0:y1, x0:x1] = tc
        out.append(dict(receita=rec, texto=RM.descrever(rec), nota=round(nota, 2), J=J, tipo=tipo, situacao=sit))
        if len(out) >= n:
            break
    # as combinações novas entram na população da oficina (ela vai medir de verdade nos cenários)
    pop = e.setdefault("populacao", {})
    for o in out:
        pop.setdefault(o["receita"], dict(n=0, soma=0.0, sit={}))
    _gravar(e)
    return out
