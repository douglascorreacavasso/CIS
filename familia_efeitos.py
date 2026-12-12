# -*- coding: utf-8 -*-
"""(01/12/2026, regra do doug) BOTÕES IGUAIS TÊM O MESMO EFEITO.

O doug, no item 10 do aval (loja de produtos, 3 cartões de produto lado a lado): "só o botão do meio sobe; os do lado
fazem uma marcação crua. Eles têm o mesmo padrão de formato, só muda o desenho interno. Botões do mesmo site com o mesmo
formato têm o mesmo efeito. Existem exceções, mas a regra padrão é essa."

O que faz: acha as FAMÍLIAS de elementos repetidos do mesmo site (mesmo tamanho, alinhados numa fileira ou numa coluna,
vizinhos) e, quando um deles tem efeito (posto pelo doug, de preferência, ou por outra regra), os outros da família
recebem o mesmo efeito e passam a se comportar igual ao passar o mouse (mesmo tipo). Exceções respeitadas: o que o doug
marcou com outro efeito, o que está travado (🔒) e o que ele mandou ficar parado.

Roda no gerador, logo depois do scanner do tipo do site (para a regra do tipo não tirar o efeito herdado).
Desligar: opção "familia_efeito": False. Infraestrutura do Claude; não é aprendizado autônomo do Nerael."""

CLASSES = {"botao": "clique", "botao_icone": "clique", "cartao": "clique", "imagem": "imagem"}
MOV_COPIA = {"brilhar", "pulsar", "flutuar", "respirar", "girar", "girar3d"}   # nunca copia percurso/órbita
TOL = 1.35          # tamanho: largura e altura até 35% diferentes
ALINHA = 0.30       # centro na mesma linha/coluna: até 30% da altura/largura
VAO = 1.25          # vizinhos: vão até 1,25 × a largura (fileira) ou a altura (coluna)


def _cx(e):
    c = e.get("caixa")
    if not c or len(c) < 4 or c[2] <= 0 or c[3] <= 0:
        return None
    return [float(v) for v in c[:4]]


def _do_doug(e):
    return e.get("origem") == "aval_doug" or e.get("manual") or e.get("editado")


def _tem_efeito(e):
    mov = (e.get("movimento") or "auto")
    fxo = {k: v for k, v in (e.get("fxo") or {}).items() if v not in (None, "", "nenhum")}
    return mov in MOV_COPIA or bool(fxo)


def _parecidos(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    if not (1 / TOL <= aw / bw <= TOL and 1 / TOL <= ah / bh <= TOL):
        return False
    acx, acy, bcx, bcy = ax + aw / 2, ay + ah / 2, bx + bw / 2, by + bh / 2
    if abs(acy - bcy) <= ALINHA * max(ah, bh):          # mesma fileira
        vao = max(bx - (ax + aw), ax - (bx + bw))
        return vao <= VAO * max(aw, bw)
    if abs(acx - bcx) <= ALINHA * max(aw, bw):          # mesma coluna
        vao = max(by - (ay + ah), ay - (by + bh))
        return vao <= VAO * max(ah, bh)
    return False


def familias(elementos):
    """grupos (listas de elementos) com 2 ou mais repetidos do mesmo formato"""
    cand = [e for e in elementos if not e.get("ignorar") and CLASSES.get(e.get("tipo")) and _cx(e)]
    pai = list(range(len(cand)))

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i
    for i in range(len(cand)):
        for j in range(i + 1, len(cand)):
            if CLASSES[cand[i]["tipo"]] == CLASSES[cand[j]["tipo"]] and _parecidos(_cx(cand[i]), _cx(cand[j])):
                pai[raiz(i)] = raiz(j)
    g = {}
    for i, e in enumerate(cand):
        g.setdefault(raiz(i), []).append(e)
    return [v for v in g.values() if len(v) >= 2]


def _iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    iw = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    ih = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    i = iw * ih
    return i / max(1e-9, aw * ah + bw * bh - i)


def _dist_vizinhos(c, e, els):
    """quão diferente é o tamanho c do vizinho mais parecido na mesma fileira/coluna (log da razão; 9 = sem vizinho)"""
    import math
    x, y, w, h = c
    melhor = 9.0
    for o in els:
        oc = _cx(o)
        if o is e or o.get("ignorar") or not oc or CLASSES.get(o.get("tipo")) != CLASSES.get(e.get("tipo")):
            continue
        ox, oy, ow, oh = oc
        if abs((y + h / 2) - (oy + oh / 2)) <= ALINHA * max(h, oh) or abs((x + w / 2) - (ox + ow / 2)) <= ALINHA * max(w, ow):
            melhor = min(melhor, max(abs(math.log(w / ow)), abs(math.log(h / oh))))
    return melhor


def _caixa_exata(els):
    """a caixa que o doug desenha no aval é à mão (maior ou menor que o botão). Quando a marca dele só pediu efeito num
    item que o CIS já tinha achado (pedido "faltou o efeito"), usa a caixa exata do item achado, para o botão marcado
    ficar do MESMO tamanho dos irmãos (no item 10 o do meio ficou 25% mais alto que os do lado)."""
    mudou = []
    for e in els:
        if e.get("origem") != "aval_doug" or "faltou o efeito" not in str(e.get("pedido_doug") or "") or e.get("caixa_exata_de"):
            continue
        c = _cx(e)
        if not c:
            continue
        melhor = max(((_iou(c, _cx(o)), o) for o in els if o is not e and o.get("ignorar") and _cx(o)
                      and CLASSES.get(o.get("tipo"))), default=(0, None), key=lambda t: t[0])
        # só troca se o tamanho fica MAIS parecido com o dos vizinhos da mesma fileira/coluna (no item 14 o achado era
        # maior que os ícones irmãos e a caixa do doug estava mais perto deles)
        if melhor[1] is not None and melhor[0] >= 0.5 and _dist_vizinhos(_cx(melhor[1]), e, els) < _dist_vizinhos(c, e, els):
            e["caixa_doug"] = list(e["caixa"])
            e["caixa"] = list(melhor[1]["caixa"])
            e["caixa_exata_de"] = melhor[1].get("id")
            mudou.append(dict(id=e.get("id"), modelo=melhor[1].get("id"), o_que=["caixa exata do item achado"]))
    return mudou


def unificar(analise):
    """aplica a regra; devolve a lista do que mudou (id, modelo, o quê)"""
    a = analise.get("analise", analise)
    els = a.get("elementos") or []
    mudou = _caixa_exata(els)
    for fam in familias(els):
        # exceção: a opção ESCOLHIDA de um grupo de escolha única fica diferente de propósito (não serve de modelo)
        com = [e for e in fam if _tem_efeito(e) and not (e.get("escolhido") and e.get("grupo"))]
        if com:
            modelo = next((e for e in com if _do_doug(e)), com[0])
        else:
            # sem efeito em nenhum: ainda assim todos se comportam igual ao passar o mouse (mesmo tipo: o do doug ou o da maioria)
            tipos = [e.get("tipo") for e in fam]
            if len(set(tipos)) < 2:
                continue
            do_doug = [e for e in fam if _do_doug(e)]
            modelo = do_doug[0] if do_doug else max(fam, key=lambda e: (tipos.count(e.get("tipo")), e.get("tipo") == "botao"))
        for e in fam:
            if e is modelo or e.get("travado") or (e.get("movimento") in ("nenhum", "parado") and _do_doug(e)):
                continue
            if _do_doug(e) and _tem_efeito(e):          # exceção: o doug deu outro efeito a este
                continue
            o_que = []
            mov = modelo.get("movimento") or "auto"
            if mov in MOV_COPIA and (e.get("movimento") or "auto") != mov:
                e["movimento"] = mov
                o_que.append("movimento " + mov)
            fxo = {k: v for k, v in (modelo.get("fxo") or {}).items() if v not in (None, "", "nenhum")}
            if fxo and e.get("fxo") != modelo.get("fxo"):
                e["fxo"] = dict(modelo["fxo"])
                o_que.append("efeitos de objeto")
            # mesmo comportamento ao passar o mouse: o tipo do modelo (ex.: o doug marcou o cartão do meio como botão)
            if e.get("tipo") != modelo.get("tipo") and CLASSES.get(e.get("tipo")) == CLASSES.get(modelo.get("tipo")):
                o_que.append("tipo %s → %s" % (e.get("tipo"), modelo.get("tipo")))
                e["tipo_antes_familia"] = e.get("tipo")
                e["tipo"] = modelo["tipo"]
            # o modelo marcado pelo doug é desenhado como botão recortado da imagem; o irmão achado sozinho seria só uma
            # área de clique por cima (outro efeito ao passar o mouse). Pede ao gerador para desenhar igual ao modelo.
            if _do_doug(modelo) and not _do_doug(e) and not e.get("como_modelo"):
                e["como_modelo"] = True
                o_que.append("desenho igual ao do %s" % modelo.get("id"))
            if _do_doug(modelo):
                e["familia_do_doug"] = True     # o scanner do tipo do site não tira (vale como efeito do doug)
            if o_que:
                e["efeito_familia"] = modelo.get("id")
                e["revisao"] = ((e.get("revisao") or "") + "; " if e.get("revisao") else "") + \
                    "mesmo efeito do %s (botões iguais do mesmo site têm o mesmo efeito, regra do doug 01/12)" % modelo.get("id")
                mudou.append(dict(id=e.get("id"), modelo=modelo.get("id"), o_que=o_que))
    if mudou:
        a["familia_efeitos"] = mudou
        print("família de botões iguais: %d elemento(s) com o mesmo efeito do vizinho" % len(mudou))
    return mudou
