# -*- coding: utf-8 -*-
"""(27/11/2026, Claude, pedido do doug) SCANNER DO SITE + TIPOS DE SITE: o PRIMEIRO passo obrigatório antes de qualquer efeito.

Receita geral (Feedbacks\\01 - CIS (460 sites)\\RECEITA_SCANNER_DO_SITE.md), 6 passos:
  1. olhar a página inteira (scanner)            -> olhar(analise)            : sinais medidos (contagens, tamanhos, palavras)
  2. tipo do site pela fórmula de pontos           -> pontuar(sinais)          : pontos de cada tipo, o 1º, a certeza
  3. regras do tipo (o que pode e o que não pode)  -> julgar(analise, tipo)     : o que sai e por quê
  4. receita de efeitos com ORÇAMENTO              -> receita(tipo)  + orçamento: do mais importante ao menos
  5. conferir antes de entregar                    -> conferir(analise, tipo)   : nada proibido sobrou, cabe no orçamento, caixas dentro
  6. aprender com o doug (x, marcação, descrição)  -> aprender_x / aprender_faltou / aprender_descricao / tipo novo
Números ajustados com os 460 sites da tela de aval (relatório 27NOV_cis_marcacao). Tudo o que é aprendido fica em
aprendizado/tipos_site_aprendido.json e no grafo do CIS (gep_cis); NADA do que já funcionava é apagado: o aprendido SOMA.

Ligação: gerador.gerar_site chama scanner_antes_dos_efeitos(...) antes de desenhar qualquer coisa. Para desligar num site:
opção "scanner": False. Para forçar um tipo: opção "tipo_site": "viagens" (ou a descrição do doug).
"""
import json
import os
import re
import time
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
# O aprendizado consolidado fica na única raiz operacional do CIS.
_CIS_PRINCIPAL = AQUI
_PASTA_AP = os.environ.get("CIS_TIPOS_SITE_PASTA") or (os.path.join(_CIS_PRINCIPAL, "aprendizado")
                                                      if os.path.isdir(os.path.join(_CIS_PRINCIPAL, "aprendizado")) else os.path.join(AQUI, "aprendizado"))
ARQ_APRENDIDO = os.path.join(_PASTA_AP, "tipos_site_aprendido.json")
ARQ_NEGATIVAS = os.path.join(_PASTA_AP, "marcas_negativas.jsonl")
VERSAO = "tipos_site 1.0 (27/11/2026)"

# ---------------------------------------------------------------- o que é EFEITO (o resto é conteúdo: texto, botão, foto...)
EFEITOS = {"nuvem", "planeta", "efeito", "estrela", "vento", "pulso_raio", "aneis", "plasma", "sumir", "particula", "orbita",
           "galaxia", "seta", "trajetoria"}
MOV_PARADO = {None, "", "auto", "fixo", "nenhum", "parado"}
FAMILIA = dict(nuvem="raios", vento="vento", planeta="brilho", estrela="brilho", efeito="efeito", pulso_raio="pulso",
               aneis="pulso", plasma="pulso", sumir="sumir", particula="particula", orbita="giro", galaxia="giro",
               seta="seta", trajetoria="seta")


def _sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn")


def _area(e):
    c = e.get("caixa") or [0, 0, 0, 0]
    return max(0.0, float(c[2])) * max(0.0, float(c[3]))


def eh_efeito(e):
    """Elemento que ANIMA/ENFEITA (não é conteúdo). Um botão com movimento também conta (o movimento é o efeito)."""
    if e.get("tipo") in EFEITOS:
        return True
    fx = e.get("fxo") or {}
    return (e.get("movimento") not in MOV_PARADO) or bool(fx.get("sempre"))


def _do_doug(e):
    """Efeito que o PRÓPRIO doug pôs na tela do CIS (manual, sem ter sido copiado de outra tela): o scanner não tira."""
    # (01/12) irmão de um botão do doug com o mesmo efeito (regra "botões iguais têm o mesmo efeito") conta como do doug
    return (bool(e.get("manual") or e.get("do_manual")) and not e.get("herdado_de") and not e.get("sugestao")) or bool(e.get("familia_do_doug"))


# ---------------------------------------------------------------- PASSO 1: olhar a página inteira (sem mexer em nada)
PALAVRAS = {
    "loja": ["carrinho", "cart", "comprar", "buy", "add to cart", "adicionar", "frete", "shop", "loja", "produto", "product",
             "desconto", "sale", "checkout", "promo", "oferta", "envio gratis", "free shipping", "colecao", "collection"],
    "viagens": ["reserva", "reservar", "booking", "book now", "hotel", "hospedagem", "destino", "destination", "viagem", "travel",
                "voo", "flight", "check-in", "check in", "tour", "pousada", "resort", "trip", "turismo", "praia", "passagem"],
    "restaurante": ["cardapio", "pizza", "burger", "hamburguer", "comida", "food", "restaurante", "restaurant", "delivery",
                    "pedir", "order now", "chef", "prato", "bebida", "coffee", "cafeteria", "lanche", "sabor", "receita"],
    "institucional": ["quem somos", "sobre nos", "about us", "nossos servicos", "our services", "nossa empresa", "missao",
                      "clientes", "parceiros", "solucoes", "solutions", "empresa", "company", "consultoria", "fale conosco"],
    "landing": ["get started", "comece", "cadastre", "sign up", "inscreva", "free trial", "teste gratis", "gratis",
                "watch demo", "demo", "download", "baixe", "start now", "comece agora", "join", "early access", "waitlist"],
    "portfolio": ["portfolio", "projetos", "projects", "works", "trabalhos", "galeria", "gallery", "studio", "estudio",
                  "fotografia", "photography", "case", "designer", "ilustracao", "art direction"],
    "blog": ["blog", "noticias", "news", "artigo", "article", "leia mais", "read more", "posts", "categoria", "autor",
             "comentarios", "publicado", "newsletter", "materia"],
    "servico": ["agende", "agendar", "agendamento", "schedule", "appointment", "planos", "plans", "pricing", "mensal", "/mes",
                "/month", "assinatura", "depoimentos", "testimonials", "consulta", "orcamento"],
    "painel": ["dashboard", "painel", "pedidos", "relatorio", "configuracoes", "settings", "usuario", "login", "entrar", "senha",
               "password", "perfil", "notificacoes", "status", "pendente", "filtrar", "exportar", "conta", "admin", "total"],
    "jogo": ["nivel", "level", "xp", "jogar", "play", "score", "pontos", "vidas", "missao", "ranking", "fase", "inventario"],
    "arte": ["galaxia", "galaxy", "planeta", "planet", "universo", "universe", "space", "cosmos", "nebula", "orbita", "estrelas"],
}
RE_PRECO = re.compile(r"(r\$|us\$|\$|€|£)\s?\d|\d+[.,]\d{2}\s?(r\$|reais|usd|eur)|/\s?(mes|month|mo)\b")
RE_DATA = re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\b\d{1,2} de [a-z]+\b|\b(jan|feb|fev|mar|apr|abr|may|mai|jun|jul|aug|ago|sep|set|oct|out|nov|dec|dez)[a-z]* \d{1,2}\b")


def olhar(analise):
    """Passo 1. Lê a análise do CIS (o que ele viu na imagem) e devolve os SINAIS da página. Não muda nada."""
    a = analise.get("analise", analise)
    W, H = float(a.get("largura") or 1), float(a.get("altura") or 1)
    els = [e for e in a.get("elementos") or [] if not e.get("ignorar") and e.get("caixa")]
    tx = " ".join(str(e.get("texto") or "") for e in els)
    txs = _sem_acento(tx)
    # telas de rolagem: no PC a tela é 16:9 (altura = 0,5625 × largura); no celular (imagem estreita) a tela é ~1:2,1
    cel = W < 520
    s = dict(largura=W, altura=H, telas=round(H / max(1.0, W * (2.1 if cel else 0.5625)), 2), celular=cel)
    cont = {}
    for e in els:
        cont[e["tipo"]] = cont.get(e["tipo"], 0) + 1
    s["contagem"] = cont
    bts = [e for e in els if e["tipo"] in ("botao", "botao_icone")]
    s["botoes"] = len(bts)
    s["botoes_grandes"] = sum(1 for e in bts if _area(e) >= 0.004)
    s["botoes_pequenos"] = s["botoes"] - s["botoes_grandes"]
    s["links_menu"] = sum(1 for e in els if e.get("link_menu"))
    ims = [e for e in els if e["tipo"] in ("imagem", "cartao") or (e["tipo"] == "painel" and _area(e) > 0.05)]
    s["imagens"] = len(ims)
    s["area_imagens"] = round(min(1.0, sum(_area(e) for e in ims)), 3)
    s["campos"] = cont.get("campo", 0)
    s["cartoes"] = cont.get("cartao", 0)
    s["textos"] = cont.get("texto", 0)
    s["palavras"] = len(re.findall(r"[a-z]{2,}", txs))
    s["precos"] = len(RE_PRECO.findall(txs))
    s["datas"] = len(RE_DATA.findall(txs))
    # (ajuste com os 460) esfera "de verdade": nem um pontinho (< 0,15% da imagem) nem um círculo do tamanho da página (> 30%),
    # que nos sites reais do catálogo era detecção errada do fundo
    esf = [e for e in els if (e["tipo"] in ("esfera", "planeta") or e.get("planeta")) and 0.0015 <= _area(e) <= 0.30]
    s["esferas"] = len(esf)
    s["area_esferas"] = round(min(1.0, sum(_area(e) for e in esf)), 3)
    s["efeitos"] = sum(1 for e in els if eh_efeito(e))
    # (ajuste com os 460) efeitos GRANDES (raios, nuvens, vento de 1% da imagem para cima) = a imagem é sobre o efeito
    s["area_efeitos"] = round(min(1.0, sum(_area(e) for e in els if e["tipo"] in EFEITOS and 0.01 <= _area(e) <= 0.9)), 3)
    s["barra_jogo"] = cont.get("barra_jogo", 0) + cont.get("vaga", 0)
    s["fundo_escuro"] = bool(a.get("fundo_escuro"))
    s["cores"] = len(a.get("paleta") or [])
    # texto à esquerda em coluna (menu lateral de painel)
    s["coluna_esquerda"] = sum(1 for e in els if e["tipo"] in ("texto", "botao") and e["caixa"][0] < 0.18 and e["caixa"][2] < 0.2)
    pal = {}
    for t, L in PALAVRAS.items():
        n = 0
        for w in L:
            n += min(3, len(re.findall(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", txs)))
        pal[t] = n
    s["palavras_chave"] = pal
    s["site_importado"] = bool(a.get("site_importado"))
    s["_texto"] = txs[:6000]
    return s


# ---------------------------------------------------------------- PASSO 2: tipo do site (fórmula de pontos)
MINIMO = 3.0           # nenhum tipo chegou a isso = "simples"
CERTEZA_BAIXA = 0.25   # (1º - 2º) / 1º abaixo disso: perguntar ao doug (campo "descrição do site")
TIPOS = ["loja", "viagens", "restaurante", "institucional", "landing", "portfolio", "blog", "servico", "painel", "jogo", "arte",
         "simples"]
NOME_TIPO = dict(loja="loja", viagens="viagens/hotel", restaurante="restaurante", institucional="institucional/empresa",
                 landing="landing page (uma oferta)", portfolio="portfólio", blog="blog/notícias", servico="serviço/agendamento",
                 painel="painel/app (tela de sistema)", jogo="jogo (tela de jogo)", arte="arte/espacial (esferas e planetas)",
                 simples="simples", indefinido="sem tipo certo (página grande; espera tipo novo)")


def pontuar(s, aprendido=None):
    """Passo 2. Pontos de cada tipo = palavras-chave (até 3 por palavra) × peso + sinais de forma da página."""
    ap = aprendido if aprendido is not None else carregar()
    k = s["palavras_chave"]
    p = {t: 1.0 * k.get(t, 0) for t in TIPOS if t != "simples"}
    p["loja"] += 1.5 * min(4, s["precos"]) + (1.5 if s["cartoes"] >= 3 and s["precos"] >= 2 else 0)
    p["servico"] += 0.8 * min(3, s["precos"]) * (1 if k.get("servico", 0) else 0.3)
    p["landing"] += (1.5 if s["telas"] <= 2.2 and 1 <= s["botoes_grandes"] <= 6 else 0) + (1.0 if 1 <= s["campos"] <= 3 else 0)
    p["portfolio"] += (2.0 if s["area_imagens"] >= 0.35 and s["palavras"] < 160 else 0)
    p["blog"] += (2.0 if s["palavras"] > 450 else 0) + 1.0 * min(3, s["datas"])
    p["painel"] += (2.0 if s["campos"] >= 3 else 0) + (2.0 if s["coluna_esquerda"] >= 6 else 0) + \
                   (1.5 if s["botoes"] >= 25 and s["textos"] >= 40 else 0)
    p["jogo"] += 3.0 * min(2, s["barra_jogo"])
    if s["area_esferas"] >= 0.02:     # (ajuste com os 460) esferas minúsculas não fazem um site ser "arte"
        p["arte"] += 1.2 * min(6, s["esferas"]) + (2.0 if s["area_esferas"] >= 0.04 else 0) + \
                     (1.5 if s["palavras"] < 60 and s["esferas"] >= 2 else 0)
    if s["area_efeitos"] >= 0.08 and s["palavras"] < 150 and not s["site_importado"]:
        p["arte"] += 3.0 + 2.0 * min(1.0, s["area_efeitos"])
    # o que foi aprendido com o doug (descrições e tipos novos) SOMA aos pontos; nada antigo é apagado
    # cada correção do doug para o tipo t faz as palavras-chave de t valerem +0,5 (até +2)
    for t, d in (ap.get("pesos_extra") or {}).items():
        if t in p:
            p[t] += min(2.0, 0.5 * float(d.get("_correcoes", 0))) * min(3, k.get(t, 0))
    novos = ap.get("tipos_novos") or {}
    for nome, tn in novos.items():            # tipos que o DOUG criou (pela descrição) disputam sempre
        if not str(tn.get("origem", "")).startswith("CIS agrupou"):
            p[nome] = _pontos_tipo_novo(s, tn)
    s_ = max(p.values()) if p else 0
    pequeno = s["botoes"] <= 15 and s["telas"] <= 3.5
    if s_ < MINIMO and pequeno:
        p["simples"] = MINIMO + 1.0
    elif s_ < MINIMO:
        # (ajuste com os 460) página GRANDE sem sinal de nenhum tipo NÃO é "simples": fica "indefinido" (regras sóbrias) e
        # entra na fila de tipo novo (agrupar_indefinidos) para o CIS criar o tipo dela. Os tipos que o CIS criou sozinho
        # (grupos de indefinidos) só disputam aqui, no lugar do indefinido
        p["indefinido"] = MINIMO
        p["simples"] = 1.0
        for nome, tn in novos.items():
            if str(tn.get("origem", "")).startswith("CIS agrupou"):
                v = _pontos_tipo_novo(s, tn) + 0.5
                if v > MINIMO:
                    p[nome] = v
    else:
        p["simples"] = max(0.0, 3.0 - 0.1 * s["botoes"] - 0.5 * s["telas"])
    ordem = sorted(p.items(), key=lambda kv: -kv[1])
    t1, s1 = ordem[0]
    s2 = ordem[1][1] if len(ordem) > 1 else 0.0
    cert = round((s1 - s2) / max(1.0, s1), 2)
    return dict(tipo=t1, pontos={t: round(v, 2) for t, v in ordem}, certeza=cert, certeza_baixa=cert < CERTEZA_BAIXA)


def _pontos_tipo_novo(s, tn):
    """Tipo criado pelo CIS/doug: palavras dele + parecença com os sites dele (centro dos sinais)."""
    pts = 0.0
    c = tn.get("centro") or {}
    if c:
        dif = 0.0
        for kk in ("telas", "botoes", "imagens", "campos", "palavras", "esferas", "area_imagens"):
            a, b = float(s.get(kk, 0)), float(c.get(kk, 0))
            dif += abs(a - b) / (abs(a) + abs(b) + 1.0)
        pts += max(0.0, 6.0 * (1 - dif / 7.0) - 1.5)
    return round(pts + 2.0 * sum(1 for w in tn.get("palavras") or [] if w in (s.get("_texto") or "")), 2)


# ---------------------------------------------------------------- PASSO 3 e 4: regras e receitas de cada tipo
# orcamento = quantos efeitos o site pode ter; area_min = efeito em coisa menor que isso (fração da imagem) não pode;
# permite = famílias de efeito que cabem; texto_efeito = pode efeito em cima de texto/botão lido errado como efeito?
# herdado_min = efeito copiado de outra tela só fica se a cópia for pelo menos tão parecida.
REGRAS = {
    "simples":       dict(orcamento=1, area_min=0.03, permite={"respirar", "brilho"}, texto_efeito=False, herdado_min=0.9,
                          frase="sem efeito em botão pequeno; no máximo um leve movimento na imagem principal"),
    "loja":          dict(orcamento=2, area_min=0.01, permite={"respirar", "destaque_botao"}, texto_efeito=False, herdado_min=0.85,
                          frase="destaque no botão de comprar e no preço; nada que atrapalhe ler o produto"),
    "viagens":       dict(orcamento=3, area_min=0.02, permite={"respirar", "raios", "vento", "destaque_botao"}, texto_efeito=False,
                          herdado_min=0.8, frase="movimento suave nas fotos de paisagem; botão de reserva em destaque"),
    "restaurante":   dict(orcamento=2, area_min=0.02, permite={"respirar", "destaque_botao"}, texto_efeito=False, herdado_min=0.85,
                          frase="foco nas fotos de comida; botão de pedir e horário bem visíveis"),
    "institucional": dict(orcamento=2, area_min=0.02, permite={"respirar", "destaque_botao"}, texto_efeito=False, herdado_min=0.85,
                          frase="sóbrio: um movimento leve na foto principal e destaque no contato"),
    "landing":       dict(orcamento=1, area_min=0.01, permite={"destaque_botao", "respirar"}, texto_efeito=False, herdado_min=0.85,
                          frase="um só efeito chamando para o botão principal; nada que distraia"),
    "portfolio":     dict(orcamento=3, area_min=0.02, permite={"respirar", "transicao"}, texto_efeito=False, herdado_min=0.8,
                          frase="transições nas imagens da galeria; texto quieto"),
    "blog":          dict(orcamento=1, area_min=0.03, permite={"respirar"}, texto_efeito=False, herdado_min=0.9,
                          frase="texto quieto; no máximo a imagem de destaque com movimento leve"),
    "servico":       dict(orcamento=2, area_min=0.015, permite={"destaque_botao", "respirar"}, texto_efeito=False, herdado_min=0.85,
                          frase="destaque em 'agende' e nos planos; depoimentos parados"),
    "indefinido":    dict(orcamento=2, area_min=0.02, permite={"respirar", "destaque_botao", "brilho"}, texto_efeito=False,
                          herdado_min=0.85, frase="tipo ainda não conhecido: sóbrio, poucos efeitos, só em coisa grande"),
    "painel":        dict(orcamento=0, area_min=1.0, permite=set(), texto_efeito=False, herdado_min=1.01,
                          frase="tela de sistema: nada de efeito; só os cliques certos"),
    "jogo":          dict(orcamento=8, area_min=0.0005, permite={"pulso", "particula", "brilho", "giro", "seta", "raios", "efeito",
                                                                  "destaque_botao", "sumir"}, texto_efeito=True, herdado_min=0.65,
                          frase="tela de jogo: barras e partículas podem animar; botões pequenos não"),
    "arte":          dict(orcamento=14, area_min=0.0004, permite={"raios", "vento", "brilho", "efeito", "pulso", "particula", "giro",
                                                                   "seta", "sumir", "respirar"}, texto_efeito=False, herdado_min=0.65,
                          frase="arte com esferas/planetas: os efeitos são o assunto; nada de efeito em texto"),
}
# PASSO 4: receita de cada tipo (o que fazer, do mais importante ao menos; para quando o orçamento acaba)
RECEITAS = {
    "simples": [("imagem principal", "respirar", "leve", "9 s"), ],
    "loja": [("botão comprar/preço", "destaque_botao", "média", "ao passar o mouse"), ("foto do produto", "respirar", "leve", "10 s")],
    "viagens": [("foto de paisagem principal", "respirar", "leve", "12 s"), ("botão de reserva", "destaque_botao", "média", "ao passar"),
                ("céu/nuvens grandes", "raios", "leve", "contínuo")],
    "restaurante": [("foto de comida principal", "respirar", "leve", "10 s"), ("botão pedir", "destaque_botao", "média", "ao passar")],
    "institucional": [("foto principal", "respirar", "leve", "12 s"), ("botão de contato", "destaque_botao", "leve", "ao passar")],
    "landing": [("botão principal", "destaque_botao", "média", "ao passar"), ],
    "portfolio": [("imagens da galeria", "transicao", "leve", "ao passar"), ("imagem de capa", "respirar", "leve", "12 s")],
    "blog": [("imagem de destaque", "respirar", "leve", "12 s")],
    "servico": [("botão agende", "destaque_botao", "média", "ao passar"), ("foto principal", "respirar", "leve", "10 s")],
    "painel": [],
    "indefinido": [("foto principal", "respirar", "leve", "12 s"), ("botão principal", "destaque_botao", "leve", "ao passar")],
    "jogo": [("barras de nível", "pulso", "leve", "contínuo"), ("partículas", "particula", "média", "contínuo"),
             ("objetos grandes", "brilho", "média", "contínuo")],
    "arte": [("esferas/planetas grandes", "brilho", "média", "contínuo"), ("raios/nuvens", "raios", "média", "contínuo"),
             ("partículas e estrelas", "particula", "leve", "contínuo"), ("vento", "vento", "leve", "contínuo")],
}


# (27/11, doug: "o CIS não deve ter de adivinhar tudo") CONHECIMENTO DE FÁBRICA (base_fabrica.py): os arquétipos que ainda
# não estavam aqui (imobiliária, educação, saúde, evento, ONG, link-na-bio) entram na fórmula, nas regras e nas receitas.
# É base FIXA: o aprendizado (tipos_site_aprendido.json) só soma por cima.
try:
    import base_fabrica as BF
    for _t, _a in BF.ARQUETIPOS.items():
        if _a.get("palavras") and _t not in PALAVRAS:
            PALAVRAS[_t] = list(_a["palavras"])
        if _a.get("regra") and _t not in REGRAS:
            REGRAS[_t] = dict(_a["regra"])
        if _t in BF.RECEITAS_NOVAS and _t not in RECEITAS:
            RECEITAS[_t] = list(BF.RECEITAS_NOVAS[_t])
        NOME_TIPO.setdefault(_t, _a["nome"])
        if _t not in TIPOS and _t in PALAVRAS:
            TIPOS.insert(len(TIPOS) - 1, _t)
except Exception as _ex:
    print("tipos_site: base de fábrica não carregou:", _ex)


def regras_do_tipo(tipo, aprendido=None):
    ap = aprendido if aprendido is not None else carregar()
    tn = (ap.get("tipos_novos") or {}).get(tipo)
    base = dict(REGRAS.get(tipo) or REGRAS.get((tn or {}).get("parecido_com") or "simples") or REGRAS["simples"])
    base["permite"] = set(base["permite"])
    base["proibicoes_aprendidas"] = [p for p in ap.get("proibicoes") or [] if p.get("tipo_site") in (tipo, "*")]
    base["faltou_aprendido"] = [p for p in ap.get("faltou") or [] if p.get("tipo_site") == tipo]
    return base


def _prioridade(e):
    """Do mais importante ao menos: grande, feito pelo doug, parecido com a tela de onde veio."""
    return (1 if _do_doug(e) else 0, _area(e), float(e.get("herdado_corr") or 0))


def julgar(analise, tipo, aprendido=None, vetos=None):
    """Passo 3 + 4. Devolve [(elemento, motivo)] dos efeitos que a regra do tipo NÃO deixa ficar. Não muda nada."""
    a = analise.get("analise", analise)
    R = regras_do_tipo(tipo, aprendido)
    vetos = vetos or set()
    sai, fica = [], []
    for e in a.get("elementos") or []:
        if e.get("ignorar") or not e.get("caixa") or not eh_efeito(e):
            continue
        if e.get("id") in vetos:
            sai.append((e, "o doug apagou esta marcação (x)")); continue
        if _do_doug(e):
            fica.append(e); continue
        fam = FAMILIA.get(e.get("tipo"), "movimento")
        ar = _area(e)
        motivo = None
        if fam not in R["permite"] and not (fam == "movimento" and "respirar" in R["permite"] and ar >= R["area_min"]):
            motivo = "tipo %s não usa efeito de %s" % (tipo, fam)
        elif ar < R["area_min"]:
            motivo = "efeito em elemento pequeno (%.2f%% da imagem; o tipo %s pede no mínimo %.2f%%)" % (100 * ar, tipo, 100 * R["area_min"])
        elif e.get("herdado_de") and float(e.get("herdado_corr") or 0) < R["herdado_min"]:
            motivo = "efeito copiado de outra tela só %d%% parecida (o tipo %s pede %d%%)" % (100 * float(e.get("herdado_corr") or 0), tipo, 100 * R["herdado_min"])
        elif not R["texto_efeito"] and e.get("tipo_detectado") in ("texto", "botao", "cartao", "info") and e.get("tipo") in EFEITOS:
            motivo = "era %s e virou efeito (%s): o tipo %s não põe efeito em texto/botão" % (e.get("tipo_detectado"), e.get("tipo"), tipo)
        if motivo is None:
            for p in R["proibicoes_aprendidas"]:
                if p.get("tipo_el") == e.get("tipo") and ar <= float(p.get("area_max", 1)) * 1.5 and \
                        (not p.get("herdado") or e.get("herdado_de")):
                    motivo = "o doug disse 'não' a %s parecido neste tipo de site (%s)" % (e.get("tipo"), p.get("de", "x"))
                    break
        if motivo:
            sai.append((e, motivo))
        else:
            fica.append(e)
    fica.sort(key=_prioridade, reverse=True)
    for e in fica[R["orcamento"]:]:
        if not _do_doug(e):
            sai.append((e, "passou do orçamento de efeitos do tipo %s (%d)" % (tipo, R["orcamento"])))
    return sai


def _eh_conteiner(e, els, minimo=2):
    """(30/11) quadro com 2 ou mais itens (botão, texto, campo, esfera...) inteiros dentro dele"""
    x, y, w, h = [float(v) for v in e["caixa"]]
    n = 0
    for q in els:
        if q is e or q.get("ignorar") or not q.get("caixa") or q.get("tipo") in ("efeito", "nuvem", "fundo"):
            continue
        qx, qy, qw, qh = [float(v) for v in q["caixa"]]
        if qw * qh >= w * h * 0.6:
            continue
        ix = max(0.0, min(x + w, qx + qw) - max(x, qx))
        iy = max(0.0, min(y + h, qy + qh) - max(y, qy))
        if ix * iy >= 0.8 * qw * qh:
            n += 1
            if n >= minimo:
                return True
    return False


def aplicar_receita(analise, tipo, aprendido=None):
    """Passo 4. Segue a receita do tipo, do mais importante ao menos, e para quando o orçamento acaba. Hoje a receita
    APLICA sozinha só o passo 'respirar' (zoom lento e leve, 'data-mov=respirar' no gerador) na imagem principal: a maior
    imagem/cartão/painel com 5% da página ou mais, sem movimento. Os outros passos ficam como plano em tipo_site.receita
    (o gerador já tem os efeitos de botão pelo fxo). Efeito do doug conta no orçamento mas nunca é tirado."""
    a = analise.get("analise", analise)
    R = regras_do_tipo(tipo, aprendido)
    passos = list(RECEITAS.get(tipo, []))
    # o que o doug marcou como "faltou" neste tipo (2 vezes ou mais) entra na receita
    for f in R.get("faltou_aprendido") or []:
        if f.get("n", 0) >= 2 and f.get("efeito") == "respirar" and not any(p[1] == "respirar" for p in passos):
            passos.insert(0, ("imagem principal (aprendido do doug)", "respirar", "leve", "10 s"))
    # (30/11) o "respirar" que a receita pôs antes num contêiner ou num bloco do doug sai (não foi pedido por ele)
    for e in a.get("elementos") or []:
        if (str(e.get("movimento_por") or "").startswith("receita do tipo") and e.get("movimento") == "respirar" and e.get("caixa")
                and (e.get("origem") == "aval_doug" or _eh_conteiner(e, a.get("elementos") or []))):
            e["movimento"] = "auto"
            e["movimento_por"] = "tirado 30/11: contêiner não respira inteiro (pedido do doug)"
    ativos = [e for e in a.get("elementos") or [] if not e.get("ignorar") and e.get("caixa") and eh_efeito(e)]
    sobra = R["orcamento"] - len(ativos)
    feitos = []
    for alvo, efeito, forca, dur in passos:
        if sobra <= 0:
            break
        if efeito != "respirar":
            continue
        # (cartão fica de fora: ele é um link clicável; o "respirar" é uma cópia que não pega clique)
        # (30/11, doug: "animou o contêiner e não as esferas em si"; "era só uma animação na imagem, não do contêiner")
        # quadro que tem outros itens em cima (botões, textos, esferas) é CONTÊINER: não respira inteiro.
        # Bloco marcado pelo doug sem pedir movimento também não (ele marcou a foto/bloco, não pediu animação).
        cand = [e for e in a.get("elementos") or [] if not e.get("ignorar") and e.get("caixa") and e.get("tipo") in ("imagem", "painel")
                and _area(e) <= 0.6
                and _area(e) >= 0.05 and e.get("movimento") in MOV_PARADO and not e.get("fxo")
                and e.get("origem") != "aval_doug" and not _eh_conteiner(e, a.get("elementos") or [])]
        if not cand:
            continue
        e = max(cand, key=_area)
        e["movimento"] = "respirar"
        e["movimento_por"] = "receita do tipo %s: %s (%s, %s)" % (tipo, alvo, forca, dur)
        feitos.append(dict(id=e.get("id"), efeito="respirar", alvo=alvo))
        sobra -= 1
    return feitos


def conferir(analise, tipo, aprendido=None):
    """Passo 5. O que sobrou cabe nas regras? Devolve a lista de problemas (vazia = pode entregar)."""
    a = analise.get("analise", analise)
    R = regras_do_tipo(tipo, aprendido)
    prob = []
    ativos = [e for e in a.get("elementos") or [] if not e.get("ignorar") and e.get("caixa") and eh_efeito(e)]
    for e, m in julgar(analise, tipo, aprendido):
        prob.append("%s %s: %s" % (e.get("tipo"), e.get("id"), m))
    if len([e for e in ativos if not _do_doug(e)]) > R["orcamento"]:
        prob.append("efeitos acima do orçamento (%d > %d)" % (len(ativos), R["orcamento"]))
    for e in a.get("elementos") or []:
        c = e.get("caixa") or []
        if not e.get("ignorar") and len(c) >= 4 and eh_efeito(e) and (c[0] + c[2] < 0 or c[1] + c[3] < 0 or c[0] > 1 or c[1] > 1):
            prob.append("marcação %s fora da imagem" % e.get("id"))
    return prob


# ---------------------------------------------------------------- PASSO 6: aprender com o doug
def carregar():
    try:
        return json.load(open(ARQ_APRENDIDO, encoding="utf-8"))
    except Exception:
        return dict(versao=VERSAO, pesos_extra={}, proibicoes=[], faltou=[], tipos_novos={}, descricoes={})


def _gravar(ap):
    os.makedirs(os.path.dirname(ARQ_APRENDIDO), exist_ok=True)
    tmp = ARQ_APRENDIDO + ".tmp"
    json.dump(ap, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ_APRENDIDO)


def _grafo(rotulo, texto, tipo_site, nota, fatos=None):
    """Cada aprendizado vira episódio no grafo do CIS (mesmo formato de aval_cis/gep_cis). O grafo nunca derruba nada."""
    try:
        import gep_cis
        with gep_cis._trava:
            g = gep_cis._abrir()
            try:
                tid = g.no("tipo_site_" + gep_cis._slug(tipo_site), "tipo de site: %s" % NOME_TIPO.get(tipo_site, tipo_site),
                           tipo="conceito", camada="tipos_site", origem="claude_infraestrutura")
                rid = g.no("regra_" + gep_cis._slug(rotulo)[:80], texto[:600], tipo="padrao", camada="tipos_site",
                           fatos=fatos or {}, origem="douglas_feedback")
                g.aresta(rid, tid, "receita_de", 0.5, origem="douglas_feedback")
                ep = g.episodio(entrada=texto[:600], nos=[tid, rid], origem="douglas_feedback")
                g.feedback(ep, nota=nota, texto=texto[:600], origem="douglas_feedback")
            finally:
                g.fechar()
    except Exception as ex:
        print("tipos_site: grafo falhou:", ex)


def aprender_x(trabalho, elemento, tipo_site, motivo="não"):
    """O doug clicou no x de uma marcação do CIS: 'isso foi feito errado aqui'. Grava o NÃO e cria a proibição do tipo."""
    ap = carregar()
    reg = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), trabalho=trabalho, id=elemento.get("id"), tipo_el=elemento.get("tipo"),
               nome=elemento.get("nome"), caixa=elemento.get("caixa"), area=round(_area(elemento), 5),
               herdado=bool(elemento.get("herdado_de")), tipo_site=tipo_site, motivo=motivo or "não")
    os.makedirs(os.path.dirname(ARQ_NEGATIVAS), exist_ok=True)
    with open(ARQ_NEGATIVAS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(reg, ensure_ascii=False) + "\n")
    if eh_efeito(elemento) or elemento.get("tipo") in EFEITOS:
        # a proibição vale para elementos PARECIDOS (mesmo tipo, tamanho até 1,5× este) neste tipo de site
        for p in ap.setdefault("proibicoes", []):
            if p.get("tipo_site") == tipo_site and p.get("tipo_el") == reg["tipo_el"]:
                p["area_max"] = max(float(p.get("area_max", 0)), reg["area"]); p["n"] = p.get("n", 1) + 1
                p["herdado"] = p.get("herdado") and reg["herdado"]
                break
        else:
            ap["proibicoes"].append(dict(tipo_site=tipo_site, tipo_el=reg["tipo_el"], area_max=reg["area"], herdado=reg["herdado"], n=1,
                                         de="x do doug em %s" % trabalho))
    _gravar(ap)
    _grafo("x_%s_%s" % (tipo_site, reg["tipo_el"]), "x do doug: %s (%s) em %s - %s" % (reg["nome"] or reg["tipo_el"], reg["id"], trabalho, motivo),
           tipo_site, 0.0, reg)
    return reg


def aprender_faltou(trabalho, caixa, nota, tipo_site):
    """Marcação nova do doug = 'faltou isso': a receita do tipo ganha o efeito (contado; vira passo da receita com 2+)."""
    ap = carregar()
    txt = _sem_acento(nota)
    fam = "respirar" if re.search(r"movimento|mexer|respir|anima", txt) else ("destaque_botao" if re.search(r"bot", txt) else "outro")
    for f in ap.setdefault("faltou", []):
        if f.get("tipo_site") == tipo_site and f.get("efeito") == fam:
            f["n"] = f.get("n", 1) + 1; f.setdefault("exemplos", []).append(nota[:80]); break
    else:
        ap["faltou"].append(dict(tipo_site=tipo_site, efeito=fam, n=1, exemplos=[nota[:80]]))
    _gravar(ap)
    _grafo("faltou_%s_%s" % (tipo_site, fam), "faltou (doug) em %s: %s" % (trabalho, nota), tipo_site, 1.0, dict(caixa=caixa))


# (27/11 22:23, doug: classificar pela FUNÇÃO) os tipos pela função vêm PRIMEIRO: "rede social" caía em "ong" (por "social")
# e "aplicativo de conversa" caía em "painel" (por "aplicativo")
TIPO_POR_PALAVRA = [("plataforma_video", r"v[ií]deo|youtube|streaming|netflix|vimeo|twitch|filmes e series"),
                    ("mensageiro", r"mensageir|whatsapp|telegram|bate-?papo|(app|aplicativo) de (conversa|mensage)|messenger"),
                    ("rede_social", r"rede social|redes sociais|facebook|instagram"),
                    ("chatbot", r"chat ?bot|chatgpt|gemini|conversa com (a )?ia|assistente de ia"),
                    ("busca", r"buscador|motor de busca|site de busca"), ("login", r"tela de (login|entrar)|pagina de login"),
                    ("imobiliaria", r"imobili|imove|imovel|aluguel|real estate"), ("educacao", r"curso|escola|educa|faculdade|aula"),
                    ("saude", r"saude|clinic|medic|hospital|dentist|odonto"), ("evento", r"evento|festival|congresso|show|ingresso"),
                    ("ong", r"\bong\b|instituto|doac|caridade|social"), ("linkbio", r"link ?(na|in) ?bio|linktree|meus links"),
                    ("loja", r"loja|e-?commerce|venda|produto|shop"), ("viagens", r"viage|hotel|turis|pousada|reserva|travel"),
                    ("restaurante", r"restaura|comida|cardap|lanch|pizza|cafe"), ("institucional", r"instituc|empresa|corporat"),
                    ("landing", r"landing|uma oferta|pagina de venda|captura"), ("portfolio", r"portf|galeria|fotograf"),
                    ("blog", r"blog|notici|revista|artigo"), ("servico", r"servi|agend|clinica|consult|planos"),
                    ("painel", r"painel|dashboard|sistema|admin|app de|aplicativo"), ("jogo", r"jogo|game"),
                    ("arte", r"espac|planeta|esfera|galax|arte"), ("simples", r"simples|basico|limpo|minimal")]


def tipo_da_descricao(txt):
    t = _sem_acento(txt)
    for tipo, rx in TIPO_POR_PALAVRA:
        if re.search(rx, t):
            return tipo
    return None


def aprender_descricao(trabalho, descricao, sinais, tipo_cis):
    """A descrição do doug ('site de viagens', 'site simples'...) corrige o tipo e ajusta os pontos da fórmula.
    Descrição que não cabe em nenhum tipo = TIPO NOVO (com o centro dos sinais deste site; regras do mais parecido)."""
    ap = carregar()
    descricao = str(descricao or "").strip()
    if not descricao:
        return None
    ap.setdefault("descricoes", {})[trabalho] = dict(texto=descricao, tipo_cis=tipo_cis, quando=time.strftime("%Y-%m-%d %H:%M:%S"))
    tipo = tipo_da_descricao(descricao)
    if tipo is None:
        nome = re.sub(r"[^a-z0-9]+", "_", _sem_acento(descricao)).strip("_")[:40] or "novo"
        tn = ap.setdefault("tipos_novos", {}).setdefault(nome, dict(nome=descricao, sites=[], centro={}, palavras=[],
                                                                  parecido_com=tipo_cis, criado=time.strftime("%Y-%m-%d")))
        if trabalho not in tn["sites"]:
            tn["sites"].append(trabalho)
            n = len(tn["sites"])
            for k in ("telas", "botoes", "imagens", "campos", "palavras", "esferas", "area_imagens"):
                tn["centro"][k] = round((float(tn["centro"].get(k, 0)) * (n - 1) + float(sinais.get(k, 0))) / n, 3)
        tipo = nome
    elif tipo != tipo_cis:
        # o CIS errou: as palavras-chave do tipo certo que apareceram neste site valem mais (+0,5 cada vez)
        pe = ap.setdefault("pesos_extra", {}).setdefault(tipo, {})
        pe["_correcoes"] = pe.get("_correcoes", 0) + 1
    _gravar(ap)
    _grafo("descricao_%s" % tipo, "descrição do doug para %s: '%s' (o CIS tinha dito %s)" % (trabalho, descricao, tipo_cis), tipo,
           1.0 if tipo == tipo_cis else 0.0, dict(trabalho=trabalho))
    return tipo


def vetos_do_trabalho(trabalho):
    """Ids que o doug apagou com o x neste trabalho (valem na próxima vez que o site for gerado)."""
    out = set()
    if not trabalho or not os.path.isfile(ARQ_NEGATIVAS):
        return out
    for ln in open(ARQ_NEGATIVAS, encoding="utf-8"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("trabalho") and (r["trabalho"] == trabalho or r["trabalho"].endswith("/" + trabalho)) and r.get("id"):
            out.add(r["id"])
    return out


def regras_clique_ligadas():
    """As regras de clique da base de fábrica que o aprendizado com o doug deixou ligadas (None = todas)."""
    arq = os.path.join(_PASTA_AP, "regras_doug.json")
    try:
        L = json.load(open(arq, encoding="utf-8")).get("regras_clique_ligadas")
        return set(L) if L else None
    except Exception:
        return None


def sugestoes_clicaveis(analise):
    try:
        import base_fabrica as BF
        return BF.sugerir_clicaveis(analise, regras_clique_ligadas())
    except Exception as ex:
        print("tipos_site: sugestões de clique falharam:", ex)
        return []


CHAVES_CENTRO = ("telas", "botoes", "imagens", "campos", "palavras", "esferas", "area_imagens")


def _distancia(s, c):
    return sum(abs(float(s.get(k, 0)) - float(c.get(k, 0))) / (abs(float(s.get(k, 0))) + abs(float(c.get(k, 0))) + 1.0)
               for k in CHAVES_CENTRO)


def agrupar_indefinidos(lista, minimo=5, limite=1.6, gravar=False):
    """Tipo NOVO criado pelo próprio CIS: sites 'indefinido' que se parecem entre si (distância dos sinais < limite) e
    são pelo menos 'minimo' viram um tipo 'grupo_auto_N' (regras do 'indefinido' até o doug dar nome pela descrição).
    lista = [(trabalho, sinais)]. Devolve os grupos; com gravar=True eles entram em tipos_site_aprendido.json."""
    grupos = []
    for trab, s in lista:
        melhor = None
        for g in grupos:
            d = _distancia(s, g["centro"])
            if d < limite and (melhor is None or d < melhor[0]):
                melhor = (d, g)
        if melhor:
            g = melhor[1]; g["sites"].append(trab); n = len(g["sites"])
            for k in CHAVES_CENTRO:
                g["centro"][k] = round((g["centro"][k] * (n - 1) + float(s.get(k, 0))) / n, 3)
        else:
            grupos.append(dict(sites=[trab], centro={k: float(s.get(k, 0)) for k in CHAVES_CENTRO}))
    bons = [g for g in grupos if len(g["sites"]) >= minimo]
    if gravar and bons:
        ap = carregar()
        tn = ap.setdefault("tipos_novos", {})
        for i, g in enumerate(sorted(bons, key=lambda g: -len(g["sites"])), 1):
            nome = "grupo_auto_%d" % i
            tn[nome] = dict(nome="grupo automático %d (sem nome: diga o tipo na descrição do site)" % i, sites=g["sites"],
                            centro=g["centro"], palavras=[], parecido_com="indefinido", criado=time.strftime("%Y-%m-%d"),
                            origem="CIS agrupou %d sites que não cabiam em nenhum tipo" % len(g["sites"]))
        _gravar(ap)
    return bons


# ---------------------------------------------------------------- tudo junto
def identificar(analise, tipo_forcado=None, aprendido=None):
    ap = aprendido if aprendido is not None else carregar()
    s = olhar(analise)
    r = pontuar(s, ap)
    if tipo_forcado:
        tf = tipo_da_descricao(tipo_forcado) or (tipo_forcado if tipo_forcado in TIPOS or tipo_forcado in (ap.get("tipos_novos") or {}) else None)
        if tf:
            r = dict(r, tipo=tf, forcado=True)
    r["nome"] = NOME_TIPO.get(r["tipo"], (ap.get("tipos_novos") or {}).get(r["tipo"], {}).get("nome", r["tipo"]))
    r["sinais"] = s
    return r


def scanner_antes_dos_efeitos(img, analise, op=None, pasta=None):
    """PRIMEIRO PASSO OBRIGATÓRIO do gerador. Identifica o tipo, aplica as regras (tira o efeito que não cabe, com o motivo),
    confere e grava o resultado em analise['tipo_site']. Efeito posto pelo próprio doug nunca é tirado."""
    op = op or {}
    if op.get("scanner") is False:
        return None
    ap = carregar()
    trabalho = os.path.basename(os.path.normpath(pasta)) if pasta else None
    desc = (ap.get("descricoes") or {}).get(trabalho or "", {}).get("texto")
    # (01/12, conserto) o scanner julga DE NOVO a cada geração: antes, o que ele tirava ficava gravado para sempre e, pior,
    # um BOTÃO/texto/cartão com efeito saía INTEIRO do site (93 conteúdos em 31 sites da tela de aval: 38 botões, 30 textos).
    # Agora desfaz o que ele mesmo tirou na vez anterior e, em conteúdo, tira só o EFEITO (o botão fica).
    for e in analise.get("analise", analise).get("elementos") or []:
        if str(e.get("ignorado_por") or "").startswith("scanner do site"):
            e.pop("ignorar", None)
            e.pop("ignorado_por", None)
        if "movimento_tirado" in e:
            e["movimento"] = e.pop("movimento_tirado")
            e.pop("efeito_tirado_por", None)
    r = identificar(analise, op.get("tipo_site") or desc, ap)
    sai = julgar(analise, r["tipo"], ap, vetos_do_trabalho(trabalho))
    for e, motivo in sai:
        if e.get("tipo") not in EFEITOS and "o doug apagou" not in motivo:
            e["movimento_tirado"] = e.get("movimento")
            e["movimento"] = "auto"
            e["efeito_tirado_por"] = "scanner do site (%s): %s" % (r["tipo"], motivo)
            continue
        e["ignorar"] = True
        e["ignorado_por"] = "scanner do site (%s): %s" % (r["tipo"], motivo)
    r["tirados"] = [dict(id=e.get("id"), tipo=e.get("tipo"), motivo=m) for e, m in sai]
    # (27/11) clicáveis que a BASE DE FÁBRICA reconhece e o CIS não tinha marcado (menu no topo, verbo de ação, campo...),
    # só as regras que o aprendizado com o doug deixou ligadas (aprendizado/regras_doug.json)
    r["clicaveis_novos"] = []
    if op.get("clicaveis_base", True):
        try:
            a_ = analise.get("analise", analise)
            ja_sb = [int(e["id"][2:]) for e in a_.get("elementos") or [] if re.fullmatch(r"sb\d+", str(e.get("id") or ""))]
            for k_, g in enumerate(sugestoes_clicaveis(a_)):
                el = dict(id="sb%d" % (max(ja_sb or [0]) + k_ + 1), tipo=g["tipo"], caixa=g["caixa"], texto=g.get("texto") or "", origem_ui=True,
                          sugerido_por="base de fábrica: %s" % g["regra"], revisao="clicável reconhecido pela regra '%s'" % g["regra"])
                if g["tipo"] == "cartao":
                    el["acao"] = "link"
                a_.setdefault("elementos", []).append(el)
                r["clicaveis_novos"].append(dict(id=el["id"], tipo=el["tipo"], regra=g["regra"]))
        except Exception as ex:
            print("scanner: clicáveis da base falharam:", ex)
    r["aplicados"] = aplicar_receita(analise, r["tipo"], ap) if op.get("receita_tipo", True) else []
    r["conferencia"] = conferir(analise, r["tipo"], ap)
    r["regra"] = REGRAS.get(r["tipo"], {}).get("frase", "")
    r["receita"] = RECEITAS.get(r["tipo"], [])
    r["versao"] = VERSAO
    r.pop("sinais", None)
    a = analise.get("analise", analise)
    a["tipo_site"] = r
    if sai:
        print("scanner do site: tipo %s (certeza %.2f), %d efeito(s) tirado(s) pela regra do tipo" % (r["tipo"], r["certeza"], len(sai)))
    return r
