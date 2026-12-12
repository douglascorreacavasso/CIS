# -*- coding: utf-8 -*-
"""(18/11, doug: "cada programa tem que minerar REGRAS, FÓRMULAS e RECEITAS das próprias atividades, dos ajustes e dos
testes, e guardar nele; depois entra tudo de uma vez no Nerael") MINERADOR DO CIS → grafo do CIS (contrato GEP V1,
E:\\NERAEL_GEP\\cis.gep.sqlite). O CIS nunca escreve no cérebro; o importador único faz isso depois.

De onde sai cada coisa (autoria separada, como manda o contrato):
  REGRAS de correção (origem douglas_feedback) ... o que o detector achou × o que você deixou depois de mexer
      ex.: "detector disse texto (curto, no topo) → você pôs botão". Repetiu = novo episódio na mesma regra (reforço).
  RECEITAS de configuração (douglas_feedback) ..... o jeito que você configurou um tipo de objeto (movimento, efeitos,
      estrela, raios, anéis, plasma, vento...). A mesma configuração em outra tela reforça a mesma receita.
  RECEITAS automáticas (uso_programa) ............. o que o próprio CIS aplicou sozinho e ficou (herdado de outra tela,
      versão da mesma página, grupo de escolha, controle do catálogo).
  FÓRMULAS (uso_programa) ......................... os números de cada configuração viram variáveis com histórico
      (ex.: estrela.periodo, raio.feixes): a faixa que funciona sai do histórico, não de um valor fixo.
  REGRAS do código (claude_infraestrutura) ........ as regras que eu (Claude) escrevi no CIS, registradas uma vez,
      com o arquivo de onde vêm; nunca contam como aprendizado dele.
Chamado no fim de cada geração (servidor.gerar), num fio separado: nunca atrasa nem derruba o site.
"""
import hashlib
import json
import os
import re
import threading

from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
CAMPOS_ESTILO = ("movimento", "fxo", "pl_fx", "estrela", "raio", "aneis", "plasma", "vento", "efeito", "v3", "camada", "aparencia",
                 "nuvem", "galaxia", "barra", "acao", "paleta")
_trava = threading.Lock()


def _h(x):
    return hashlib.sha1(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:14]


def _contexto(e):
    """resumo grosso do lugar e tamanho (para a regra valer em outras telas, não só nesta)."""
    x, y, w, h = (e.get("caixa") or [0, 0, 0, 0])[:4]
    tam = "minusculo" if w * h < 0.0005 else "pequeno" if w * h < 0.005 else "medio" if w * h < 0.04 else "grande"
    onde = "topo" if y < 0.15 else "rodape" if y + h > 0.88 else "meio"
    pal = len(str(e.get("texto") or "").split())
    txt = "sem_texto" if pal == 0 else "1a3_palavras" if pal <= 3 else "frase"
    return "%s_%s_%s" % (tam, onde, txt)


def _estilo(e):
    return {k: e[k] for k in CAMPOS_ESTILO if e.get(k) not in (None, "", {}, [], "auto")}


def _numeros(prefixo, v, out):
    if isinstance(v, bool):
        return
    if isinstance(v, (int, float)):
        out[prefixo] = float(v)
    elif isinstance(v, dict):
        for k, q in v.items():
            _numeros(prefixo + "." + str(k), q, out)


def minerar_pasta(pasta):
    """lê analise_original.json (o que o CIS achou) e analise.json (o que ficou) de um trabalho e grava no grafo."""
    try:
        orig = json.load(open(os.path.join(pasta, "analise_original.json"), encoding="utf-8"))
        atual = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))
    except Exception:
        return None
    orig = {e.get("id"): e for e in (orig.get("analise", orig).get("elementos") or [])}
    an = atual.get("analise", atual)
    regras, receitas, auto, formulas = [], [], [], {}
    for e in an.get("elementos") or []:
        o = orig.get(e.get("id"))
        voce = (e.get("manual") or e.get("editado")) and not e.get("herdado_de") and not e.get("versao_de")
        # 1) regra de correção: tipo trocado ou item tirado por você
        if o is not None and voce:
            if o.get("tipo") != e.get("tipo") and not e.get("ignorar"):
                regras.append(("trocar", o.get("tipo"), e.get("tipo"), _contexto(o)))
            elif e.get("ignorar") and not o.get("ignorar"):
                regras.append(("tirar", o.get("tipo"), "nada", _contexto(o)))
        elif o is None and e.get("manual") and not e.get("herdado_de") and not e.get("versao_de"):
            regras.append(("faltou", "nada", e.get("tipo"), _contexto(e)))
        if e.get("ignorar"):
            continue
        st = _estilo(e)
        if st and voce:
            receitas.append((e.get("tipo"), st))
            for k, v in st.items():
                _numeros("%s.%s" % (e.get("tipo"), k), v, formulas)
        elif e.get("herdado_de") or e.get("versao_de") or e.get("grupo") or e.get("tipo") in ("deslizante", "chave", "barra_jogo"):
            auto.append((e.get("tipo"), "herdado" if e.get("herdado_de") else "versao" if e.get("versao_de") else "grupo" if e.get("grupo") else "controle"))
    gravar(os.path.basename(pasta), regras, receitas, auto, formulas)
    return dict(regras=len(regras), receitas=len(receitas), automaticas=len(auto), formulas=len(formulas))


def gravar(trabalho, regras, receitas, auto, formulas):
    import gep_cis as GC
    with _trava:
        g = GC._abrir()
        try:
            for acao, de, para, ctx in regras:
                rid = g.no("regra_%s_%s_%s_%s" % (acao, GC._slug(de)[:20], GC._slug(para)[:20], GC._slug(ctx)[:40]),
                           "regra (das suas correções): quando o CIS acha %s %s, você %s%s" % (
                               de, ctx.replace("_", " "), {"trocar": "troca para ", "tirar": "tira", "faltou": "acrescenta "}[acao],
                               "" if acao == "tirar" else para), tipo="regra", camada="regras_cis",
                           fatos=dict(acao=acao, de=de, para=para, contexto=ctx), origem="douglas_feedback")
                tid = g.no("tipo_" + GC._slug(de), "tipo de item: %s" % de, tipo="conceito", camada="tipos_cis", origem="claude_infraestrutura")
                g.aresta(rid, tid, "corrige", 1.0, origem="douglas_feedback")
                ep = g.episodio(entrada=("%s | %s %s→%s (%s)" % (trabalho, acao, de, para, ctx))[:600], nos=[rid, tid], origem="douglas_feedback")
                g.feedback(ep, nota=1.0, texto="correção feita pelo doug no editor", origem="douglas_feedback")
            for tipo, st in receitas:
                rid = g.no("receita_cfg_%s_%s" % (GC._slug(tipo)[:20], _h(st)),
                           ("receita (sua configuração) para %s: %s" % (tipo, json.dumps(st, ensure_ascii=False)))[:590], tipo="receita",
                           camada="receitas_cis", fatos=dict(tipo=tipo, estilo=st), origem="douglas_feedback")
                tid = g.no("tipo_" + GC._slug(tipo), "tipo de item: %s" % tipo, tipo="conceito", camada="tipos_cis", origem="claude_infraestrutura")
                g.aresta(rid, tid, "receita_de", 1.0, origem="douglas_feedback")
                ep = g.episodio(entrada=("%s | receita %s" % (trabalho, tipo))[:600], nos=[rid, tid], origem="douglas_feedback")
                g.feedback(ep, nota=1.0, texto="configuração deixada pelo doug", origem="douglas_feedback")
            for tipo, como in auto:
                rid = g.no("receita_auto_%s_%s" % (GC._slug(tipo)[:20], como), "receita automática do CIS: %s por %s" % (tipo, como),
                           tipo="receita", camada="receitas_cis", fatos=dict(tipo=tipo, como=como), origem="uso_programa")
                g.episodio(entrada=("%s | auto %s %s" % (trabalho, tipo, como))[:600], nos=[rid], origem="uso_programa")
            for nome, v in formulas.items():
                fid = g.no("formula_" + GC._slug(nome)[:100], "fórmula: faixa de %s que você usa (histórico na variável)" % nome,
                           tipo="padrao", camada="formulas_cis", fatos=dict(campo=nome), origem="uso_programa")
                g.variavel(GC._slug(nome)[:90], v, de=fid, origem="uso_programa")
        finally:
            g.fechar()


# regras que eu (Claude) escrevi no código do CIS: registradas UMA vez, com autoria de infraestrutura
REGRAS_CODIGO = [
    ("esfera_pela_forma", "revisar_analise.py", "esfera de cor achada pela forma: borda em volta ≥92% ou borda do mesmo sinal (≥70%) sem buraco >25%; imagem só reduz, nunca amplia"),
    ("herdar_so_configurado", "herdar_efeitos.py", "só serve de modelo o que o doug configurou (nada herdado de herdado)"),
    ("revisao_estavel", "revisar_analise.py", "rodar a revisão duas vezes dá o mesmo (régua sem os links criados; vizinho pela caixa da letra)"),
    ("busca_nao_e_menu", "revisar_analise.py", "frase no topo com palavra de ligação ou reticências não vira menu; com reticências vira campo"),
    ("icone_de_fileira_clica", "gerador.py", "ícone de uma fileira de ícones iguais é clicável mesmo dentro de painel"),
    ("nada_se_mexe_sem_marcar", "gerador.py", "nada se mexe nem acontece no site sem estar marcado na lista de efeitos"),
    ("versao_mesma_pagina", "versoes_pagina.py", "mesmas palavras (≥8 e ≥60%) = versão da mesma página; posições amarradas pelas palavras únicas"),
    ("treino_foco_no_fraco", "ferramentas/treino_marca_massivo.py", "treino da marca d'água: metade dos cenários igual para todos os tipos, metade pelo que está fraco ((1-extração boa)^1,5, mais as reprovações do doug na galeria)"),
    ("treino_so_fica_sem_queda", "ferramentas/treino_marca_massivo.py", "rodada do treino só fica se o total sobe (ou fica igual e o tipo mais fraco sobe 2 pontos) e nenhum tipo cai mais de 3 pontos"),
    ("clicaveis_aval_22nov", "revisar_analise.py", "do aval do doug (itens 1-17): seta sozinha é botão; ícone de menu é botão; fileira de 3+ palavras curtas com vão entre elas e sem parágrafo é menu/categorias (cada uma vira botão)"),
    ("regua_do_olho", "testar_receitas_marca.py", "régua do olho da marca d'água: pixel bom só se volta a 10 tons, não fica mais escuro, não perde textura (borrão) e não estraga em volta (fantasma)"),
    ("modo_claro", "paleta_versao.py", "modo claro: escuro sem cor inverte, cor viva fica; botão colorido fica igual; letra clara em fundo escuro vira escura"),
    ("botoes_iguais_mesmo_efeito", "familia_efeitos.py", "REGRA DO DOUG (01/12): botões iguais do mesmo site (mesmo formato e tamanho, na mesma fileira ou coluna; só muda o desenho de dentro) têm o mesmo efeito; o efeito de um (o do doug primeiro) vai para os outros. Exceções: outro efeito dado pelo doug, travado, opção escolhida de grupo de escolha única"),
    ("todo_botao_com_efeito", "gerador.py", "DAS MARCAÇÕES DO DOUG (itens 3, 5, 7, 10: 'faltou efeito no botão', 'muito superficiais'): todo botão achado é o recorte da imagem que sobe e brilha ao passar o mouse, não área de clique crua"),
    ("efeito_no_objeto", "efeito_objeto_botao.py", "DAS MARCAÇÕES DO DOUG (itens 6 e 12: 'animou o contêiner e não as esferas', 'era só a animação na imagem'): o efeito vai no objeto: foto cresce dentro da moldura; ícone de cartão (ícone + texto) cresce e brilha; decidido pela família de botões iguais"),
    ("scanner_nao_apaga_conteudo", "tipos_site.py", "o filtro do tipo de site tira só o EFEITO de botão/texto/cartão (nunca o conteúdo) e julga de novo a cada geração"),
]


def registrar_regras_do_codigo():
    import gep_cis as GC
    with _trava:
        g = GC._abrir()
        try:
            for nome, arq, txt in REGRAS_CODIGO:
                g.no("regra_codigo_" + nome, ("regra do código (%s): %s" % (arq, txt))[:590], tipo="regra", camada="regras_cis",
                     fatos=dict(arquivo=arq, autor="Claude 17-18/11"), origem="claude_infraestrutura")
        finally:
            g.fechar()


ESTADO = os.path.join(RAIZ, "aprendizado", "minerar_estado.json")


def minerar_correcoes():
    """REGRAS das suas correções guardadas pelo aprendizado do detector (aprendizado/exemplos.jsonl: o que ele achou ×
    o que você deixou) e dos seus apontamentos (apontamentos.jsonl). Lê só o que entrou desde a última vez."""
    import gep_cis as GC
    try:
        est = json.load(open(ESTADO, encoding="utf-8"))
    except Exception:
        est = {}
    feitos = 0
    with _trava:
        g = GC._abrir()
        try:
            arq = os.path.join(RAIZ, "aprendizado", "exemplos.jsonl")
            if os.path.isfile(arq):
                with open(arq, encoding="utf-8") as fh:
                    fh.seek(int(est.get("exemplos", 0)))
                    lote = {}
                    for ln in fh:
                        try:
                            r = json.loads(ln)
                        except Exception:
                            continue
                        if not r.get("corrigido"):
                            continue
                        de, para = r.get("detectado") or "nada", r.get("rotulo") or "nada"
                        if r.get("movimento"):
                            lote.setdefault(("movimento", de, str(r["movimento"])), []).append(r)
                        if de != para:
                            lote.setdefault(("trocar" if para != "ignorar" else "tirar", de, para), []).append(r)
                    est["exemplos"] = fh.tell()
                for (acao, de, para), rs in lote.items():
                    rid = g.no("regra_corr_%s_%s_%s" % (acao, GC._slug(de)[:24], GC._slug(para)[:24]),
                               ("regra (das suas correções no editor): quando o CIS acha %s, você %s" % (
                                   de, {"trocar": "troca para " + para, "tirar": "tira (não é item)", "movimento": "põe o movimento " + para}[acao]))[:590],
                               tipo="regra", camada="regras_cis", fatos=dict(acao=acao, de=de, para=para), origem="douglas_feedback")
                    tid = g.no("tipo_" + GC._slug(de), "tipo de item: %s" % de, tipo="conceito", camada="tipos_cis", origem="claude_infraestrutura")
                    g.aresta(rid, tid, "corrige", 1.0, origem="douglas_feedback")
                    for img in sorted({(r.get("imagem"), r.get("quando")) for r in rs}):
                        ep = g.episodio(entrada=("correção %s→%s (%s) em %s %s" % (de, para, acao, img[0], img[1]))[:600], nos=[rid, tid], origem="douglas_feedback")
                        g.feedback(ep, nota=1.0, texto="%d exemplo(s) nessa correção" % sum(1 for r in rs if (r.get("imagem"), r.get("quando")) == img),
                                   origem="douglas_feedback")
                        feitos += 1
            arq = os.path.join(RAIZ, "aprendizado", "apontamentos.jsonl")
            if os.path.isfile(arq):
                with open(arq, encoding="utf-8") as fh:
                    fh.seek(int(est.get("apontamentos", 0)))
                    for ln in fh:
                        try:
                            r = json.loads(ln)
                        except Exception:
                            continue
                        for m in r.get("marcas") or []:
                            if not m.get("nota"):
                                continue
                            rid = g.no("regra_apont_" + _h(m["nota"]), ("regra (seu apontamento na tela): %s" % m["nota"])[:590], tipo="regra",
                                       camada="regras_cis", fatos=dict(pagina=r.get("pagina"), caixa=m.get("caixa")), origem="douglas_feedback")
                            g.episodio(entrada=("apontamento em %s" % r.get("pagina"))[:600], nos=[rid], origem="douglas_feedback")
                            feitos += 1
                    est["apontamentos"] = fh.tell()
        finally:
            g.fechar()
    json.dump(est, open(ESTADO, "w", encoding="utf-8"))
    return feitos


def em_fundo(pasta):
    # Bancadas históricas sem avaliação do usuário não se misturam no grafo operacional do CIS.
    if "CIS_TESTE" in RAIZ.upper() and not os.environ.get("CIS_GEP_ARQ"):
        return

    def _f():
        try:
            minerar_pasta(pasta)
            minerar_correcoes()
        except Exception as ex:
            print("minerar_cis:", ex)
    threading.Thread(target=_f, daemon=True).start()


if __name__ == "__main__":
    import glob
    import sys
    registrar_regras_do_codigo()
    base = sys.argv[1] if len(sys.argv) > 1 else SAIDAS
    tot = dict(trabalhos=0, regras=0, receitas=0, automaticas=0, formulas=0)
    for d in sorted(glob.glob(os.path.join(base, "2*"))):
        r = minerar_pasta(d)
        if r:
            tot["trabalhos"] += 1
            for k, v in r.items():
                tot[k] += v
    tot["correcoes_e_apontamentos"] = minerar_correcoes()
    print(tot)
