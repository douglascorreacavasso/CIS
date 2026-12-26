# -*- coding: utf-8 -*-
"""(16/11, pedido do doug) AVAL DO DOUG: cada site que o CIS fez para treino passa pelo aval dele, um por um, numerado.
Tela: saidas/_aval/index.html (imagem que era para replicar à esquerda, o site funcionando à direita).

Cada aval vira aprendizado de verdade:
  - aprendizado/aval_doug.jsonl (no CIS que serve a tela e no CIS principal, se for outra pasta): número, trabalho,
    veredito (aprovado / reprovado / revisar), etiquetas (detectou errado, faltou, sobrou, cor, posição...), anotação e
    as caixas marcadas na imagem;
  - as caixas marcadas entram no modelo de erros do CIS (o mesmo do "marcar erro no site": aprendiz_erros);
  - o grafo do CIS (E:\\NERAEL_GEP\\cis.gep.sqlite) ganha um episódio com o feedback do doug (douglas_feedback).
Nada é apagado: avaliar de novo acrescenta uma linha; vale a última.
"""
import json
import os
import shutil
import time

from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(SAIDAS, "_aval")
ARQ_ITENS = os.path.join(PASTA, "itens.json")
ARQ = os.path.join(RAIZ, "aprendizado", "aval_doug.jsonl")
CIS_PRINCIPAL = RAIZ
ETIQUETAS = ["detectou errado", "faltou objeto", "sobrou objeto", "cor errada", "posição/tamanho", "texto errado",
             "efeito/animação", "botão não funciona", "imagem borrada", "emenda/rebarba", "celular quebrou"]


def _ler_avals():
    out = {}
    for arq in {ARQ, os.path.join(CIS_PRINCIPAL, "aprendizado", "aval_doug.jsonl")}:
        if os.path.isfile(arq):
            for ln in open(arq, encoding="utf-8"):
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                # a chave é o TRABALHO (o número pode mudar quando entram réplicas novas na lista)
                k = r.get("trabalho") or r.get("num")
                if k is not None and (k not in out or r.get("quando", "") >= out[k].get("quando", "")):
                    out[k] = r
    return out


def _regerados():
    arq = os.path.join(PASTA, "regerados_27nov.json")
    try:
        return json.load(open(arq, encoding="utf-8"))
    except Exception:
        return {}


def itens():
    return json.load(open(ARQ_ITENS, encoding="utf-8")) if os.path.isfile(ARQ_ITENS) else []


def tratar(d):
    acao = str(d.get("acao") or "lista")
    if acao == "lista":
        av = _ler_avals()
        L = itens()
        rgs = _regerados()
        for it in L:
            a = av.get(it.get("trabalho")) or av.get(it["num"])
            it["aval"] = a and {k: a.get(k) for k in ("veredito", "etiquetas", "nota", "caixas", "negativas", "descricao", "quando")}
            # (27/11 10:07, doug) site GERADO DE NOVO com as regras novas: etiqueta "nova versão 27/11", a antiga ao lado e
            # o aval antigo vira "aval da versão antiga" (aguardando nova avaliação)
            rg = rgs.get(it.get("trabalho"))
            if rg:
                it["nova_versao"] = dict(rotulo="nova versão 27/11", antigo=rg.get("antigo"), quando=rg.get("quando"),
                                         tipo=rg.get("tipo_nome") or rg.get("tipo"), tirados=len(rg.get("tirados") or []),
                                         aplicados=len(rg.get("aplicados") or []), clicaveis=len(rg.get("clicaveis_novos") or []))
                if it["aval"] and str(it["aval"].get("quando") or "") < str(rg.get("quando") or ""):
                    it["aval_antigo"], it["aval"] = it["aval"], None
        cont = {}
        for it in L:
            v = (it.get("aval") or {}).get("veredito") or ("aguardando" if it.get("nova_versao") else "falta")
            cont[v] = cont.get(v, 0) + 1
        return dict(itens=L, contagem=cont, etiquetas=ETIQUETAS)
    if acao == "deteccoes":
        # (22/11, doug) as marcações do CIS desenhadas na imagem da esquerda, cada uma com o nome do que é
        num = int(d["num"])
        it = next((x for x in itens() if x["num"] == num), None)
        pasta = os.path.join(SAIDAS, str((it or {}).get("trabalho") or ""))
        try:
            an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))
        except Exception:
            return dict(itens=[])
        an = an.get("analise", an)
        NOME = dict(botao="botão", botao_icone="botão (ícone)", campo="campo", cartao="cartão (link)", esfera="esfera", planeta="planeta",
                    deslizante="controle de arrastar", chave="chave liga/desliga", barra_jogo="barra de nível", vaga="vaga da fila",
                    nuvem="raios", estrela="estrela (pulso)", efeito="efeito", vento="vento", pulso_raio="raio de pulso", aneis="anéis de luz",
                    plasma="plasma", galaxia="galáxia", particula="partícula", seta="seta animada",
                    # (30/11, doug: "eu tenho que ver o que ele detectou, para saber a precisão") a estrutura também aparece
                    texto="texto", painel="painel", info="bloco", imagem="imagem", area="área", trajetoria="trajetória",
                    orbita="órbita", intocado="intocado", manter="manter")
        ESTRUTURA = {"texto", "painel", "info", "imagem", "area", "trajetoria", "orbita", "intocado", "manter"}
        ACAO = dict(ampliar="foto (ampliar)", link="link", topo="volta ao topo", opcao="opção")
        # (27/11, doug) o tipo do site (scanner) e o que a regra do tipo tiraria; cada marcação leva o id do elemento para
        # o "x" do doug (feedback negativo) apontar exatamente para ela
        ts, tira = None, {}
        try:
            import copy as _copy
            import tipos_site as TS
            r = TS.identificar(an, (_ler_avals().get((it or {}).get("trabalho")) or {}).get("descricao"))
            sai = TS.julgar(_copy.deepcopy(an), r["tipo"])
            tira = {e.get("id"): m for e, m in sai}
            ts = dict(tipo=r["tipo"], nome=r["nome"], certeza=r["certeza"], certeza_baixa=r["certeza_baixa"],
                      pontos=dict(list(r["pontos"].items())[:4]), regra=TS.REGRAS.get(r["tipo"], {}).get("frase", ""), tirados=len(sai))
        except Exception as ex:
            print("aval: tipos_site falhou:", ex)
        out = []
        for e in an.get("elementos") or []:
            if e.get("ignorar") or not e.get("caixa") or e.get("tipo") not in NOME:
                continue
            nome = ACAO.get(e.get("acao")) or NOME[e["tipo"]]
            if e.get("link_menu"):
                nome = "link do menu"
            txt = str(e.get("texto") or "").strip()
            d_ = dict(caixa=[round(float(v), 4) for v in e["caixa"][:4]], nome=nome + (": " + txt[:24] if txt else ""), tipo=e["tipo"], id=e.get("id"))
            if e.get("id") in tira:
                d_["tira"] = tira[e["id"]]
            if e["tipo"] in ESTRUTURA and not e.get("acao"):
                d_["grupo"] = "estrutura"
            if e.get("origem") == "aval_doug":
                d_["doug"] = True
            out.append(d_)
        # (30/11, doug) CATÁLOGO DE ELEMENTOS (varredura completa): o que ele achou além das marcações do CIS — plano de fundo,
        # faixas, imagens e imagem de fundo, ícones, logo, listas, separadores e o que o detector aprendido propõe. Lilás
        # tracejado com o nome claro; o x do doug numa delas vira aprendizado (catalogo_aprender lê as negativas "cat_...").
        padrao = None
        try:
            cat = an.get("catalogo")
            if not cat:
                import cv2 as _cv2
                import numpy as _np
                import catalogo as CATL
                ent = next((os.path.join(pasta, f) for f in ("entrada.png", "entrada.jpg") if os.path.isfile(os.path.join(pasta, f))), None)
                im_ = _cv2.imdecode(_np.fromfile(ent, _np.uint8), _cv2.IMREAD_COLOR) if ent else None
                cat = CATL.catalogar(im_, an.get("elementos") or []) if im_ is not None else None
            if cat:
                padrao = (cat.get("padrao") or {}).get("resumo")
                for c in cat.get("itens") or []:
                    if str(c.get("origem", "")).startswith("cis:") or c.get("classe") in ("texto", "bloco"):
                        continue
                    apr = str(c.get("origem", "")).startswith("aprendido")
                    out.append(dict(caixa=[round(float(v), 4) for v in c["caixa"][:4]], nome=(c.get("nome") or c["classe"]) + (" (aprendido)" if apr else ""),
                                    tipo="cat_" + c["classe"], classe=c["classe"] + ("_fundo" if c.get("subtipo") == "fundo" else ""),
                                    id="cat_" + str(c.get("id")), grupo="catalogo", vira=c.get("vira"), conf=c.get("conf")))
        except Exception as ex:
            print("aval: catálogo falhou:", ex)
        # (27/11, doug) clicáveis que a BASE DE FÁBRICA reconhece e o CIS não tinha marcado (verde tracejado: "sugestão")
        try:
            import tipos_site as TS
            NREG = dict(menu_no_topo="link do menu", verbo_de_acao="botão (verbo de ação)", texto_em_painel="botão (texto em caixa)",
                        rotulo_de_campo="campo", cartoes_repetidos="cartão (link)", rodape_links="link do rodapé")
            for k_, g in enumerate(TS.sugestoes_clicaveis(an)):
                out.append(dict(caixa=g["caixa"], nome="sugestão: %s%s" % (NREG.get(g["regra"], g["regra"]), (": " + g["texto"][:20]) if g.get("texto") else ""),
                                tipo=g["tipo"], id="sug%d" % (k_ + 1), sug=g["regra"]))
        except Exception as ex:
            print("aval: sugestões falharam:", ex)
        return dict(itens=out, tipo_site=ts, padrao=padrao)
    if acao == "salvar":
        num = int(d["num"])
        it = next((x for x in itens() if x["num"] == num), None)
        if it is None:
            raise ValueError("item %s não existe" % num)
        caixas = [dict(caixa=[round(float(v), 4) for v in c["caixa"]][:4], nota=str(c.get("nota") or "")[:1000], lado=str(c.get("lado") or "imagem"))
                  for c in d.get("caixas") or [] if c.get("caixa")]
        r = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), num=num, grupo=it["grupo"], trabalho=it.get("trabalho"),
                 titulo=it.get("titulo"), veredito=str(d.get("veredito") or "revisar"),
                 etiquetas=[e for e in d.get("etiquetas") or [] if isinstance(e, str)][:20], nota=str(d.get("nota") or "")[:2000],
                 caixas=caixas, origem="douglas_feedback")
        # (27/11, doug) x nas marcações do CIS (feedback NEGATIVO) e a descrição do site (tipo, com as palavras dele)
        negativas = [dict(id=str(c.get("id") or "")[:40], nome=str(c.get("nome") or "")[:120], tipo=str(c.get("tipo") or "")[:40],
                          caixa=[round(float(v), 4) for v in (c.get("caixa") or [])][:4], motivo=str(c.get("motivo") or "não")[:500])
                     for c in d.get("negativas") or [] if c.get("id")]
        descricao = str(d.get("descricao") or "").strip()[:300]
        if negativas:
            r["negativas"] = negativas
        if descricao:
            r["descricao"] = descricao
        for arq in {ARQ, os.path.join(CIS_PRINCIPAL, "aprendizado", "aval_doug.jsonl")}:
            try:
                os.makedirs(os.path.dirname(arq), exist_ok=True)
                with open(arq, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            except OSError:
                pass
        aprendeu = None
        if caixas and it.get("trabalho"):
            aprendeu = _aprender_caixas(it["trabalho"], caixas, d.get("_base_url"))
        _grafo(it, r)
        tipos = _aprender_tipos(it, r)
        if caixas or any(str(q.get("id") or "").startswith("cat") for q in negativas):
            _pedir_treino_catalogo()     # (30/11, doug) marca dele = aprendizado do catálogo (treina 2 min depois da última mexida)
        return dict(ok=True, aprendeu=aprendeu, tipos=tipos)
    if acao == "exportar":
        # (16/11, regra do doug) arquivo em Downloads com TODOS os avals (os gravados + os que só estão no navegador)
        av = _ler_avals()
        locais = d.get("locais") or {}
        L = []
        for it in itens():
            a = av.get(it.get("trabalho")) or av.get(it["num"]) or locais.get(it.get("trabalho"))
            if a:
                L.append(dict(num=it["num"], grupo=it["grupo"], trabalho=it.get("trabalho"), titulo=it.get("titulo"),
                              veredito=a.get("veredito"), etiquetas=a.get("etiquetas"), nota=a.get("nota"), caixas=a.get("caixas"),
                              quando=a.get("quando"), salvo_no_cis=it.get("trabalho") in av or it["num"] in av))
        destino = os.path.join(os.path.expanduser("~"), "Downloads", "CIS_aval_doug_%s.json" % time.strftime("%Y-%m-%d_%H-%M"))
        json.dump(dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), total=len(L), avals=L), open(destino, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return dict(ok=True, arquivo=destino, total=len(L))
    raise ValueError("ação desconhecida: " + acao)


_TREINO = dict(pedido=0.0, thread=None)


def _pedir_treino_catalogo():
    """(30/11, doug: "qualquer marcação minha num item que ele não detectou vira aprendizado") treina de novo o detector
    aprendido do catálogo com TODAS as caixas do aval, 2 minutos depois da última mexida (o aval salva sozinho a cada
    poucos segundos; assim não treina a cada salvamento). Uma linha de execução só, leve (~15 s)."""
    import threading
    _TREINO["pedido"] = time.time()
    t = _TREINO.get("thread")
    if t is not None and t.is_alive():
        return

    def rodar():
        while True:
            while time.time() - _TREINO["pedido"] < 120:
                time.sleep(10)
            ini = time.time()
            try:
                import catalogo_aprender as CA
                import catalogo as CATL
                r = CA.treinar_e_gravar()
                try:
                    shutil.copy2(r["arquivo"], os.path.join(CIS_PRINCIPAL, "aprendizado", "catalogo_modelo.pkl"))
                except Exception:
                    pass
                CATL._MOD.clear()
                print("aval: catálogo treinado de novo:", r.get("sites"), "sites", r.get("exemplos"), flush=True)
            except Exception as ex:
                print("aval: treino do catálogo falhou:", ex, flush=True)
            if _TREINO["pedido"] <= ini:
                break

    th = threading.Thread(target=rodar, daemon=True)
    _TREINO["thread"] = th
    th.start()


from caminhos_cis import url_local as _cis_url_local

def _aprender_caixas(trabalho, caixas, base_url):
    """As caixas do doug entram no modelo de erros do CIS (o mesmo do 'marcar erro no site')."""
    try:
        import aprendiz_erros as AE
        import avaliar as AV
        pasta = os.path.join(SAIDAS, trabalho)
        an, orig, site = AV.fotografar_pasta(pasta, base_url or _cis_url_local())
        if site is None:
            return dict(erro="não consegui fotografar o site")
        X = AE.caracteristicas(orig, site, an)
        AE.guardar(trabalho, AE.hash_imagem(orig), caixas, X)
        m = AE.treinar() or {}
        with open(os.path.join(pasta, "apontamentos.json"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), marcas=caixas, de="aval do doug"), ensure_ascii=False) + "\n")
        return dict(exemplos=m.get("exemplos"), auc=m.get("auc"))
    except Exception as ex:
        return dict(erro=str(ex)[:200])


def _aprender_tipos(it, r):
    """(27/11, doug) Passo 6 do scanner do site: o x = 'não' (proibição no tipo), a caixa nova com nota = 'faltou isso',
    a descrição = corrige o tipo (ou cria um tipo novo). Só o que é NOVO neste aval entra (salvar de novo não conta 2 vezes)."""
    try:
        import tipos_site as TS
        trab = it.get("trabalho") or ""
        an = json.load(open(os.path.join(SAIDAS, trab, "analise.json"), encoding="utf-8"))
        an = an.get("analise", an)
        ant = _ler_avals_antes(trab, r["quando"])
        ja_neg = {c.get("id") for c in (ant or {}).get("negativas") or []}
        ja_cx = {json.dumps(c.get("caixa")) for c in (ant or {}).get("caixas") or []}
        idf = TS.identificar(an, r.get("descricao"))
        tipo = idf["tipo"]
        por_id = {e.get("id"): e for e in an.get("elementos") or []}
        n = 0
        for c in r.get("negativas") or []:
            if c["id"] in ja_neg:
                continue
            e = dict(por_id.get(c["id"]) or {}, nome=c.get("nome"))
            e.setdefault("tipo", c.get("tipo")); e.setdefault("caixa", c.get("caixa")); e.setdefault("id", c["id"])
            TS.aprender_x(trab, e, tipo, c.get("motivo"))
            n += 1
        for c in r.get("caixas") or []:
            if c.get("lado", "imagem") == "imagem" and c.get("nota") and json.dumps(c.get("caixa")) not in ja_cx:
                TS.aprender_faltou(trab, c["caixa"], c["nota"], tipo)
        if r.get("descricao") and r["descricao"] != (ant or {}).get("descricao"):
            tipo = TS.aprender_descricao(trab, r["descricao"], TS.olhar(an), TS.identificar(an)["tipo"]) or tipo
        return dict(tipo=tipo, negativas=n)
    except Exception as ex:
        print("aval: aprender tipos falhou:", ex)
        return dict(erro=str(ex)[:200])


def _ler_avals_antes(trabalho, quando):
    """O último aval deste trabalho ANTES do que acabou de ser gravado."""
    melhor = None
    if os.path.isfile(ARQ):
        for ln in open(ARQ, encoding="utf-8"):
            try:
                x = json.loads(ln)
            except ValueError:
                continue
            if x.get("trabalho") == trabalho and x.get("quando", "") < quando and (melhor is None or x["quando"] >= melhor["quando"]):
                melhor = x
    return melhor


def _grafo(it, r):
    try:
        import gep_cis
        nota = {"aprovado": 1.0, "reprovado": 0.0}.get(r["veredito"], 0.5)
        with gep_cis._trava:
            g = gep_cis._abrir()
            try:
                tid = g.no("trabalho_" + gep_cis._slug(it.get("trabalho") or str(it["num"])), ("réplica %s: %s" % (it["num"], it.get("titulo") or ""))[:300],
                           tipo="entidade", camada="avaliacoes", fatos=dict(grupo=it["grupo"], trabalho=it.get("trabalho")), origem="uso_programa")
                nos = [tid]
                for e in r["etiquetas"]:
                    nid = g.no("erro_" + gep_cis._slug(e), "erro de réplica: %s" % e, tipo="padrao", camada="avaliacoes", origem="douglas_feedback")
                    g.aresta(tid, nid, "causa", 0.5, origem="douglas_feedback")
                    nos.append(nid)
                ep = g.episodio(entrada=("aval %s (%s) %s" % (it["num"], it["grupo"], it.get("titulo") or ""))[:600], nos=nos, origem="douglas_feedback")
                g.feedback(ep, nota=nota, texto=(r["veredito"] + ": " + r["nota"])[:600], origem="douglas_feedback")
            finally:
                g.fechar()
    except Exception as ex:
        print("aval: grafo falhou:", ex)


def montar(desafios_jsonl, catalogo_jsonl, jarvis_json):
    """Monta saidas/_aval/itens.json com TODOS os trabalhos de treino, numerados: desafios, catálogo e Jarvis."""
    os.makedirs(os.path.join(PASTA, "orig"), exist_ok=True)
    L, n = [], 0

    def junta(grupo, trabalho, titulo, orig_url, extra):
        nonlocal n
        if not trabalho or not os.path.isfile(os.path.join(SAIDAS, trabalho, "index.html")):
            return
        n += 1
        L.append(dict(dict(num=n, grupo=grupo, trabalho=trabalho, titulo=titulo, imagem=orig_url,
                           site="/saidas/%s/index.html" % trabalho), **extra))

    for ln in open(desafios_jsonl, encoding="utf-8"):
        r = json.loads(ln)
        if r.get("id") and not r.get("erro"):
            junta("DESAFIOS CIS", r["id"], r["arquivo"], "/saidas/%s/entrada.png" % r["id"], dict(arquivo=r["arquivo"]))
    vistos = set()
    for ln in open(catalogo_jsonl, encoding="utf-8"):
        r = json.loads(ln)
        if r.get("id") and not r.get("erro") and r["url"] not in vistos:
            vistos.add(r["url"])
            junta("Catálogo 1.000 (site real)", r["id"], r.get("nome") or r["url"], "/saidas/%s/entrada.png" % r["id"],
                  dict(url_real=r["url"], categoria=r.get("categoria")))
    for r in json.load(open(jarvis_json, encoding="utf-8")):
        dst = os.path.join(PASTA, "orig", os.path.basename(r["original"]))
        if os.path.isfile(r["original"]):
            shutil.copy2(r["original"], dst)
        junta("Jarvis (BIM)", r["trabalho_cis"], "vídeo %s" % r["video"], "/saidas/_aval/orig/" + os.path.basename(r["original"]),
              dict(nota_cis=r.get("nota_cis"), obs=r.get("obs") or ""))
    # (16/11, doug: "todos os que usaram o CIS, sem exceção") os outros trabalhos: uma versão de cada imagem (a mais nova),
    # da cópia de teste (outras conversas) e do CIS principal (pasta ligada em saidas/_cis_principal)
    import hashlib
    ja = {i["trabalho"] for i in L}
    shas = set()
    for i in L:
        e = _entrada(os.path.join(SAIDAS, i["trabalho"]))
        if e:
            shas.add(hashlib.sha256(open(e, "rb").read()).hexdigest())
    for grupo, base, pre in (("Outras conversas (cópia de teste)", SAIDAS, ""),
                             ("CIS principal (trabalhos de 09 a 15/11)", os.path.join(SAIDAS, "_cis_principal"), "_cis_principal/")):
        if not os.path.isdir(base):
            continue
        por_sha = {}
        for dnome in sorted(os.listdir(base)):
            if dnome.startswith("_") or "__" in dnome or (pre + dnome) in ja:
                continue
            pasta = os.path.join(base, dnome)
            e = _entrada(pasta)
            if not e or not os.path.isfile(os.path.join(pasta, "index.html")):
                continue
            h = hashlib.sha256(open(e, "rb").read()).hexdigest()
            if h in shas:
                continue
            por_sha[h] = (dnome, os.path.basename(e))            # ordem por nome = por data: fica a mais nova
        for h, (dnome, ent) in sorted(por_sha.items(), key=lambda kv: kv[1][0]):
            shas.add(h)
            junta(grupo, pre + dnome, dnome[16:] or dnome, "/saidas/%s%s/%s" % (pre, dnome, ent), dict(versoes_da_mesma_imagem="a mais nova"))
    # (17/11, conversa SCAN3D) réplicas 3D do SCAN3D: cada saidas/_robos3d/<id>/item.json vira um item para o aval do doug
    base3d = os.path.join(SAIDAS, "_robos3d")
    if os.path.isdir(base3d):
        for dnome in sorted(os.listdir(base3d)):
            arq3d = os.path.join(base3d, dnome, "item.json")
            if os.path.isfile(arq3d):
                try:
                    it3d = json.load(open(arq3d, encoding="utf-8"))
                except ValueError:
                    continue
                n += 1
                L.append(dict(it3d, num=n))
    json.dump(L, open(ARQ_ITENS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return len(L)


def _entrada(pasta):
    for f in ("entrada.png", "entrada.jpg", "entrada.jpeg", "entrada.webp"):
        if os.path.isfile(os.path.join(pasta, f)):
            return os.path.join(pasta, f)
    return None
