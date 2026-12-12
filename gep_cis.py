# -*- coding: utf-8 -*-
"""(15/11) O aprendizado da remoção de marca d'água no FORMATO DO CÉREBRO (contrato GEP V1, biblioteca única gep.py).
Arquivo: E:\\NERAEL_GEP\\cis.gep.sqlite. O CIS nunca escreve no cérebro; um importador único faz isso depois.

O que vira grafo:
  motores (letras) ............ nós 'procedimento'      cis:motor_c, cis:motor_k ...
  áreas (m, r, o, b) ......... nós 'conceito'          cis:area_r ...
  variáveis do catálogo ...... nós 'variavel' ligados ao motor (variavel_de), com histórico dos valores que ficaram
  receitas ................... nós 'receita' ligados aos motores (usa) e na ordem (antes_de entre os passos)
  situações .................. nós 'estado'            cis:sit_media_textura_grosso
  cada cenário da oficina .... episódio origem 'simulacao_propria' (nota = quanto voltou da foto)
  cada foto sua .............. episódio 'uso_programa'; o seu 👍/👎 é feedback 'douglas_feedback'
Toda falha só enfraquece; nada é apagado (regra do contrato).
"""
import hashlib
import os
import re
import sys
import threading

sys.path.insert(0, r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS")
ARQ = os.environ.get("CIS_GEP_ARQ") or r"E:\NERAEL_GEP\cis.gep.sqlite"      # a cópia de teste aponta para outro arquivo
_trava = threading.Lock()
_base_feita = False


def _abrir():
    from gep import GEP
    return GEP("cis", ARQ, versao_programa="CIS 15/11 receitas+oficina", autor="cis")


def _slug(s):
    s = re.sub(r"[^a-z0-9_]+", "_", str(s).lower().replace("·", " ").replace("ã", "a").replace("é", "e").replace("í", "i").replace("ç", "c"))
    return s.strip("_")[:100] or "x"


def _base(g):
    """Motores, áreas e variáveis (estrutura; origem claude_infraestrutura). Uma vez por arquivo."""
    global _base_feita
    if _base_feita:
        return
    import receitas_marca as RM
    import variaveis_marca as VM
    for l, (nome, _m) in RM.LETRAS.items():
        mid = g.no("motor_" + l.lower(), "motor %s: %s" % (l, nome[:200]), tipo="procedimento", camada="marca_dagua",
                   origem="claude_infraestrutura")
        for v in VM.CATALOGO.get(l, []):
            if not g.con.execute("SELECT 1 FROM gep_variaveis WHERE no_id=?", ("cis:var_%s_%s" % (l.lower(), v[0]),)).fetchone():
                g.variavel("%s_%s" % (l.lower(), v[0]), float(v[1]) if v[4] is not bool else (1.0 if v[1] else 0.0),
                           minimo=float(v[2]), maximo=float(v[3]), unidade="", de=mid, origem="claude_infraestrutura")
    for a, txt in RM.AREAS.items():
        g.no("area_" + a, "área %s: %s" % (a, txt), tipo="conceito", camada="marca_dagua", origem="claude_infraestrutura")
    _base_feita = True


def _no_receita(g, receita, origem):
    import receitas_marca as RM
    import variaveis_marca as VM
    rid = g.no("receita_" + hashlib.sha1(receita.encode()).hexdigest()[:16], receita[:600], tipo="receita", camada="marca_dagua",
               fatos=dict(receita=receita, texto=RM.descrever(receita)[:500]), origem=origem)
    ant = None
    for p in RM._passos(receita):
        l, a, vals = VM.ler_passo(p)
        if l not in RM.LETRAS or a not in RM.AREAS:
            # 22/11 (Claude): passo que não é motor+área conhecidos (ex.: "SITE ate=0.86 ...") criava ligação
            # para nó que não existe (6 ligações quebradas de 17/11). O passo continua no texto da receita.
            continue
        mid = "cis:motor_" + l.lower()
        g.aresta(rid, mid, "usa", 1.0, origem=origem)
        g.aresta(mid, "cis:area_" + a, "usa", 0.5, origem=origem)
        if ant and ant != mid:
            g.aresta(ant, mid, "antes_de", 0.5, origem=origem)
        ant = mid
    return rid


def _no_sit(g, sit, origem):
    return g.no("sit_" + _slug(sit), "situação: %s" % sit, tipo="estado", camada="marca_dagua", origem=origem)


def episodio(receita, situacao, nota, texto="", origem="simulacao_propria", entrada=""):
    """Um uso (oficina ou foto sua) da receita na situação, com nota 0..1. Devolve o id do episódio (ou None)."""
    try:
        with _trava:
            g = _abrir()
            try:
                _base(g)
                rid = _no_receita(g, receita, origem)
                sid = _no_sit(g, situacao or "?", origem)
                g.aresta(rid, sid, "receita_de", 0.5, origem=origem)
                ep = g.episodio(entrada=(entrada or "%s | %s" % (situacao, receita))[:600], nos=[rid, sid], origem=origem)
                if nota is not None:
                    g.feedback(ep, nota=max(0.0, min(1.0, float(nota))), texto=texto[:600], origem=origem)
                return ep
            finally:
                g.fechar()
    except Exception as ex:                  # o grafo nunca derruba a remoção
        print("gep_cis: falhou:", ex)
        return None


def feedback(ep, nota, texto=""):
    """Seu 👍 (1) ou 👎 (0) num episódio já gravado."""
    if not ep:
        return
    try:
        with _trava:
            g = _abrir()
            try:
                g.feedback(ep, nota=float(nota), texto=texto[:600], origem="douglas_feedback")
            finally:
                g.fechar()
    except Exception as ex:
        print("gep_cis: feedback falhou:", ex)


def variaveis_da_receita(receita, origem="simulacao_propria"):
    """Os valores de variáveis de uma receita que entrou no livro ficam no histórico das variáveis."""
    import receitas_marca as RM
    import variaveis_marca as VM
    try:
        with _trava:
            g = _abrir()
            try:
                _base(g)
                for p in RM._passos(receita):
                    l, a, vals = VM.ler_passo(p)
                    for k, v in vals.items():
                        inf = VM._info(l, k)
                        if inf:
                            g.variavel("%s_%s" % (l.lower(), k), float(v), minimo=float(inf[2]), maximo=float(inf[3]),
                                       de="cis:motor_" + l.lower(), origem=origem)
            finally:
                g.fechar()
    except Exception as ex:
        print("gep_cis: variáveis falharam:", ex)
