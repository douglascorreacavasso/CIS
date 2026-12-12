# -*- coding: utf-8 -*-
"""(27/11/2026, Claude, pedido do doug) CONHECIMENTO DE FÁBRICA do CIS: o que já se sabe sobre sites ANTES de qualquer
aprendizado. É a BASE FIXA: o que o CIS aprende com o doug (tipos_site_aprendido.json, aprendizado/regras_doug.json) ajusta
e acrescenta, mas nunca apaga nem reescreve este arquivo.

Três partes:
  ELEMENTOS   : os elementos básicos de página, como reconhecer pelo CÓDIGO (quando há HTML) e pela IMAGEM, e a FUNÇÃO.
                Regra de ouro: "link" é FUNÇÃO (leva a algum lugar ou faz uma ação), não aparência. Uma palavra pode ser um
                link, um botão pode ser um link, um cartão inteiro pode ser um link.
  ARQUETIPOS  : os tipos de site conhecidos, com estrutura típica, sinais, elementos-chave e os efeitos que cabem e que não
                cabem (convenções de design e de acessibilidade).
  REGRAS_CLIQUE: regras de reconhecer clicável na IMAGEM a partir do que o CIS já leu (textos, painéis), usadas por
                sugerir_clicaveis(). Cada regra tem um nome; o aprendizado liga/desliga e mede cada uma.
Fontes do conhecimento: convenções públicas de HTML (elementos a, button, input, nav, form, role=button), WCAG 2.2
(2.2.2 pausar/parar movimento, 2.3.3 animação por interação, prefers-reduced-motion) e padrões de interface comuns.
"""
import re
import unicodedata

VERSAO = "base_fabrica 1.1 (27/11/2026 noite: tipos pela função - plataforma_video, mensageiro, rede_social, busca, chatbot, login)"
ACESSIBILIDADE = [
    "não animar texto longo (parágrafos, listas, preços) nem fazer texto piscar",
    "respeitar quem prefere menos movimento (prefers-reduced-motion: sem animação contínua)",
    "movimento contínuo que dura mais de 5 s precisa poder parar (WCAG 2.2.2): preferir movimento leve e lento",
    "nada piscando mais de 3 vezes por segundo",
    "o botão principal (a ação do site) é o que ganha destaque; um só por tela",
    "efeito nunca esconde texto nem muda o lugar de onde se clica",
]

# ------------------------------------------------------------------ 1. ELEMENTOS BÁSICOS
ELEMENTOS = {
    "link": dict(funcao="leva a outro lugar (página, seção, site)",
                 html=["<a href>", "role=link", "item dentro de <nav>", "texto sublinhado ou de cor diferente dentro de parágrafo"],
                 imagem=["palavra sublinhada ou de cor de destaque", "item de menu (fileira de palavras curtas no topo ou no rodapé)",
                         "ícone clicável (seta, logo, rede social)", "cartão inteiro com foto e título"],
                 cuidado="pode ser palavra, ícone, botão ou cartão: olhar a função, não a aparência"),
    "botao": dict(funcao="faz uma ação (comprar, enviar, abrir, fechar, curtir) ou leva a uma ação principal",
                  html=["<button>", "<input type=submit|button>", "role=button", "<a> com classe btn/button", "cursor:pointer"],
                  imagem=["retângulo (às vezes arredondado ou em pílula) com texto curto (1 a 4 palavras)",
                          "cor de destaque ou só a borda (botão fantasma)", "verbo de ação (comprar, reservar, enviar, entrar, ver mais)",
                          "ícone sozinho num círculo/quadrado (coração, lupa, carrinho, fechar, play)"],
                  cuidado="botão com só ícone também é botão; seta ao lado de carrossel é botão"),
    "menu": dict(funcao="navegação entre as partes do site",
                 html=["<nav>", "<ul> de <a> no <header>", "botão hambúrguer (3 traços) com aria-expanded"],
                 imagem=["fileira de 3 a 8 palavras curtas no topo", "ícone de 3 traços (celular)", "coluna de itens à esquerda (painel)"],
                 cuidado="cada item do menu é um link"),
    "busca": dict(funcao="procurar no site", html=["<input type=search>", "role=search", "ícone de lupa junto de campo"],
                  imagem=["caixa clara comprida com lupa", "texto cinza 'buscar/search/pesquisar'"], cuidado="lupa sozinha também é botão"),
    "formulario": dict(funcao="enviar dados", html=["<form>", "<input>", "<textarea>", "<select>", "<label>", "checkbox/radio"],
                       imagem=["caixas claras empilhadas com rótulo (nome, e-mail, senha, mensagem)", "quadradinhos de marcar",
                               "botão enviar no fim"], cuidado="cada campo, caixa de marcar e lista de opções é um controle"),
    "carrossel": dict(funcao="mostra várias fotos/cartões um de cada vez",
                      html=["setas prev/next", "pontinhos (dots)", "aria-roledescription=carousel"],
                      imagem=["setas < > nos lados", "pontinhos embaixo", "fileira de cartões cortada na borda"],
                      cuidado="as setas e os pontinhos são botões"),
    "cartao_produto": dict(funcao="mostra e leva ao produto", html=["<article> com img + título + preço + botão"],
                           imagem=["foto + nome + preço, repetido em grade"], cuidado="o cartão inteiro é clicável; o coração e o carrinho são botões"),
    "preco": dict(funcao="informa valor", html=["classe price", "itemprop=price"], imagem=["R$ / $ / € seguido de número"],
                  cuidado="não animar o número do preço"),
    "selo": dict(funcao="destaca (novo, -20%, mais vendido)", html=["badge", "tag"], imagem=["etiqueta pequena colorida sobre foto"],
                 cuidado="selo não é botão"),
    "rodape": dict(funcao="links institucionais e contato", html=["<footer>"], imagem=["faixa no fim com várias colunas de links pequenos"],
                   cuidado="cada link do rodapé é link; o rodapé não ganha efeito"),
    "logotipo": dict(funcao="identidade; quase sempre leva ao início", html=["<a href='/'><img alt=logo>"],
                     imagem=["marca no canto superior esquerdo"], cuidado="é link para o início"),
    "redes_sociais": dict(funcao="leva às redes", html=["links para instagram/facebook/x/youtube/linkedin/tiktok"],
                          imagem=["fileira de 3 a 6 ícones pequenos iguais"], cuidado="cada ícone é um link"),
    "cookie_banner": dict(funcao="aviso de cookies", html=["texto 'cookies' + botões aceitar/recusar"],
                          imagem=["faixa no rodapé da tela com 'cookies' e 2 botões"], cuidado="botões aceitar/recusar; sem efeito"),
    "popup": dict(funcao="janela por cima (oferta, cadastro)", html=["role=dialog", "aria-modal"],
                  imagem=["caixa central com fundo escurecido e X"], cuidado="o X é botão de fechar"),
    "chat_flutuante": dict(funcao="abre conversa", html=["iframe/botão fixo no canto"], imagem=["bolha redonda no canto inferior direito"],
                           cuidado="é botão; no máximo um pulso leve"),
    "whatsapp": dict(funcao="abre o WhatsApp", html=["link wa.me / api.whatsapp.com"], imagem=["círculo verde com o ícone do WhatsApp no canto"],
                     cuidado="é link; no máximo um pulso leve"),
}

# ------------------------------------------------------------------ 2. ARQUÉTIPOS DE SITE
# palavras = sinais por palavra (sem acento, minúsculas); regra = o que pode (mesmos campos de tipos_site.REGRAS);
# receita = passos (alvo, efeito, força, duração) do mais importante ao menos.
def _r(orc, amin, permite, herd=0.85, frase=""):
    return dict(orcamento=orc, area_min=amin, permite=set(permite), texto_efeito=False, herdado_min=herd, frase=frase)


ARQUETIPOS = {
    "loja": dict(nome="loja (e-commerce)", estrutura="cabeçalho com busca e carrinho, vitrine/grade de produtos, filtros, rodapé",
                 elementos=["cartao_produto", "preco", "busca", "selo", "botao (comprar/adicionar)", "carrinho"],
                 cabem=["destaque leve no botão comprar ao passar o mouse", "zoom leve na foto do produto ao passar"],
                 nao_cabem=["animação contínua em preço ou grade", "efeito que atrapalhe ler o produto"]),
    "landing": dict(nome="landing page (uma oferta)", estrutura="hero com título + botão principal, benefícios, prova social, formulário, botão repetido",
                    elementos=["botao principal", "formulario curto", "depoimentos"], cabem=["um destaque chamando para o botão principal"],
                    nao_cabem=["vários efeitos competindo", "efeitos em ícones pequenos"]),
    "institucional": dict(nome="institucional/empresa", estrutura="hero, quem somos, serviços, clientes, contato, rodapé",
                          elementos=["menu", "logotipo", "botao contato", "rodape"], cabem=["movimento leve na foto principal"],
                          nao_cabem=["efeito em texto", "animação chamativa"]),
    "portfolio": dict(nome="portfólio", estrutura="galeria grande, poucos textos, nome da pessoa/estúdio, contato",
                      elementos=["galeria", "cartao (projeto)"], cabem=["transição suave ao passar nas imagens"], nao_cabem=["texto animado"]),
    "blog": dict(nome="blog/notícias", estrutura="lista de posts com título, data, resumo, categorias",
                 elementos=["link (título)", "categoria", "busca"], cabem=["no máximo a imagem de destaque com movimento leve"],
                 nao_cabem=["animar texto longo", "efeitos na lista de posts"]),
    "restaurante": dict(nome="restaurante", estrutura="hero com foto de comida, cardápio, reserva/pedido, horário e endereço",
                        elementos=["botao reservar/pedir", "itens do cardápio", "mapa"], cabem=["movimento leve na foto de comida", "destaque no botão reservar"],
                        nao_cabem=["efeito em texto do cardápio"]),
    "viagens": dict(nome="hotel/viagem", estrutura="hero com paisagem, busca de datas, destinos, reserva",
                    elementos=["formulario de datas", "botao reservar", "cartao destino"], cabem=["zoom lento na paisagem", "destaque no reservar"],
                    nao_cabem=["muitos efeitos sobre as datas e preços"]),
    "servico": dict(nome="SaaS/aplicativo com planos", estrutura="hero com produto, recursos, tabela de planos, depoimentos, botão teste grátis",
                    elementos=["tabela de planos", "botao teste gratis", "print do produto"], cabem=["movimento leve no print do produto", "destaque no plano recomendado"],
                    nao_cabem=["animar a tabela de preços"]),
    "imobiliaria": dict(nome="imobiliária", estrutura="busca de imóveis (cidade, tipo, preço), grade de imóveis, filtros, contato",
                        palavras=["imovel", "imoveis", "aluguel", "alugar", "venda", "apartamento", "casa", "quartos", "m2", "condominio", "corretor", "real estate", "bedrooms"],
                        elementos=["busca com filtros", "cartao imovel", "preco"], cabem=["zoom leve na foto do imóvel ao passar"], nao_cabem=["animar preços e filtros"],
                        regra=_r(2, 0.02, {"respirar", "destaque_botao"}, frase="foto do imóvel com zoom leve; filtros e preços parados")),
    "educacao": dict(nome="educação/curso", estrutura="hero do curso, módulos/aulas, professor, depoimentos, matrícula",
                     palavras=["curso", "cursos", "aula", "aulas", "matricula", "inscricao", "aluno", "alunos", "professor", "certificado", "modulo", "course", "learn", "lesson"],
                     elementos=["botao matricular", "lista de módulos"], cabem=["destaque no botão matricular", "movimento leve na foto do curso"],
                     nao_cabem=["animar a lista de aulas"], regra=_r(2, 0.02, {"respirar", "destaque_botao"}, frase="destaque no matricular; lista de aulas parada")),
    "saude": dict(nome="saúde/clínica", estrutura="hero calmo, especialidades, médicos, agendar, convênios, contato",
                  palavras=["clinica", "saude", "medico", "medica", "consulta", "exame", "especialidade", "paciente", "convenio", "odonto", "dentista", "health", "doctor", "clinic"],
                  elementos=["botao agendar", "cartao especialidade"], cabem=["só movimento muito leve; tom calmo"], nao_cabem=["efeitos chamativos, piscar, partículas"],
                  regra=_r(1, 0.03, {"respirar", "destaque_botao"}, herd=0.9, frase="tom calmo: no máximo um movimento muito leve; destaque em agendar")),
    "evento": dict(nome="evento", estrutura="data e local em destaque, programação, palestrantes, ingressos, contagem regressiva",
                   palavras=["evento", "ingresso", "ingressos", "inscreva", "programacao", "palestrante", "palestrantes", "local", "data", "ticket", "tickets", "speakers", "festival", "show"],
                   elementos=["botao ingresso", "contagem regressiva", "programação"], cabem=["destaque no botão de ingresso", "efeito no hero do evento"],
                   nao_cabem=["animar a programação"], regra=_r(3, 0.015, {"respirar", "destaque_botao", "brilho", "particula"}, frase="hero pode ter efeito; ingresso em destaque")),
    "ong": dict(nome="ONG/causa", estrutura="causa no hero, impacto em números, histórias, botão doar, transparência",
                palavras=["doe", "doar", "doacao", "voluntario", "voluntarios", "causa", "ong", "instituto", "projeto social", "donate", "volunteer", "impacto"],
                elementos=["botao doar", "números de impacto"], cabem=["destaque no doar", "movimento leve na foto da causa"],
                nao_cabem=["efeitos que pareçam propaganda"], regra=_r(2, 0.02, {"respirar", "destaque_botao"}, frase="destaque no doar; foto da causa com movimento leve")),
    "linkbio": dict(nome="página de link-na-bio", estrutura="foto/avatar, nome, lista vertical de botões grandes (links), ícones de redes",
                    palavras=["linktree", "link na bio", "meus links", "siga", "instagram", "tiktok", "youtube", "whatsapp", "spotify"],
                    elementos=["lista de botões (cada um é um link)", "redes_sociais", "avatar"], cabem=["destaque leve ao passar em cada botão"],
                    nao_cabem=["efeitos contínuos"], regra=_r(1, 0.01, {"destaque_botao"}, frase="cada botão é um link; só destaque ao passar")),
    "simples": dict(nome="simples (uma página)", estrutura="poucas seções, poucos botões, pouco conteúdo",
                    elementos=["botao principal", "imagem principal"], cabem=["um leve movimento na imagem principal"],
                    nao_cabem=["efeito em botão pequeno", "vários efeitos"]),
    "painel": dict(nome="painel/app (tela de sistema)", estrutura="menu lateral, tabelas, filtros, formulários",
                   elementos=["menu lateral", "tabela", "filtros", "campos", "botões de ação"], cabem=["nenhum efeito decorativo"],
                   nao_cabem=["qualquer animação decorativa"]),
    "jogo": dict(nome="jogo (tela de jogo)", estrutura="placar, barras de nível, botões de ação, cena", elementos=["barra de nível", "botões"],
                 cabem=["barras e partículas animando"], nao_cabem=["botões pequenos animando"]),
    "arte": dict(nome="arte/espacial (esferas e planetas)", estrutura="imagem com objetos (esferas, planetas, raios) e poucos textos",
                 elementos=["esferas", "raios", "partículas"], cabem=["os efeitos são o assunto"], nao_cabem=["efeito em texto"]),
    # (27/11 22:23, correção do doug: "o YouTube é um SITE/PLATAFORMA DE VÍDEOS; rede social é o Facebook, o X etc.")
    # Tipos pela FUNÇÃO principal do site (REGRA_FUNCAO abaixo). Os 4 últimos (rede social, busca, chatbot, login) já eram
    # citados em base_plataformas.py como tipo genérico, mas não existiam aqui; não têm "palavras", então NÃO entram na
    # fórmula de pontos dos sites comuns (tipos_site): só dão nome, estrutura e regra de efeito às plataformas.
    "plataforma_video": dict(nome="plataforma de vídeo (site de vídeos)", funcao="assistir vídeo",
                             estrutura="cabeçalho com busca e entrar; menu lateral; GRADE de miniaturas (capa + título + canal + visualizações); "
                                       "página do vídeo: PLAYER grande, título, CANAL com botão INSCREVER-SE/ASSINAR, gostei e compartilhar, "
                                       "descrição, COMENTÁRIOS ABAIXO do vídeo e sugestões ao lado; página do canal: banner, foto, nome, "
                                       "inscrever-se e abas (vídeos, shorts, playlists); streaming pago: fileiras de capas por categoria e assinar",
                             # (ajuste com os 460) "inscrever-se", "inscritos" e "assistir" saíram: aparecem em landing de
                             # webinar e em central de recursos (nº 96 e 253 viravam "vídeo" sem ser)
                             palavras=["subscribers", "visualizacoes", "assista agora", "watch now", "episodios", "temporada", "trailer",
                                       "playlist", "playlists", "shorts", "streaming", "ao vivo", "lives", "canais", "inscritos no canal"],
                             sinais=["miniaturas 16:9 repetidas em grade com tempo do vídeo no canto", "player com play/pausa, barra de tempo, "
                                     "volume e tela cheia", "botão inscrever-se/assinar ao lado do nome do canal", "comentários embaixo do vídeo",
                                     "domínio de vídeo (youtube, youtu.be, netflix, vimeo, twitch)"],
                             elementos=["player (play/pausa, barra de tempo, volume, tela cheia)", "miniatura de vídeo (cartão inteiro é link)",
                                        "canal + botao inscrever-se", "gostei / compartilhar", "comentários abaixo do vídeo", "busca"],
                             cabem=["a prévia/zoom leve que a própria plataforma faz ao passar o mouse na miniatura",
                                    "destaque leve no inscrever-se/assinar ao passar"],
                             nao_cabem=["qualquer efeito por cima do player ou do vídeo", "animar a grade de miniaturas",
                                        "efeito em títulos, descrição e comentários"],
                             regra=_r(1, 0.02, {"destaque_botao", "transicao"}, herd=0.9,
                                      frase="o vídeo é o assunto: nada por cima do player; no máximo destaque no inscrever-se e prévia ao passar na miniatura")),
    "mensageiro": dict(nome="mensageiro (aplicativo de conversa)", funcao="conversar com pessoas",
                       estrutura="LISTA DE CONVERSAS à esquerda (foto, nome, última mensagem, hora, contador de não lidas); CONVERSA à direita "
                                 "(balões: os meus de um lado, os da outra pessoa do outro); caixa 'digite uma mensagem' embaixo com emoji, "
                                 "anexar e enviar/microfone; sem login: tela de entrar com QR code ou número de telefone",
                       palavras=["digite uma mensagem", "type a message", "visto por ultimo", "last seen", "digitando", "nova conversa",
                                 "escaneie o qr", "scan the qr", "conversas arquivadas"],
                       sinais=["coluna de conversas com foto redonda + nome + hora", "balões de mensagem alternando lado", "caixa de texto "
                               "comprida embaixo com clipe e avião/microfone", "QR code grande na tela de entrar",
                               "domínio de mensageiro (web.whatsapp.com, web.telegram.org, messenger.com)"],
                       elementos=["conversa (item da lista)", "caixa de mensagem", "enviar (ícone)", "anexar (clipe)", "emoji", "busca de conversa"],
                       cabem=["nenhum efeito decorativo (só os estados de passar o mouse e clicar que o próprio app tem)"],
                       nao_cabem=["qualquer animação em mensagens, lista ou caixa de texto"],
                       regra=_r(0, 1.0, set(), herd=1.01, frase="tela de conversa: nada de efeito; só os cliques certos (conversa, caixa de mensagem, enviar)")),
    "rede_social": dict(nome="rede social", funcao="se relacionar (seguir pessoas, publicar, curtir, comentar)",
                        estrutura="feed de publicações de quem você segue; perfil com foto, nome, seguidores/seguindo e botão seguir; em cada "
                                  "publicação: curtir, comentar, compartilhar; menu de abas (início, amigos/rede, notificações, mensagens)",
                        elementos=["seguir/adicionar", "publicação (cartão)", "curtir/comentar/compartilhar (ícones)", "perfil", "criar publicação"],
                        cabem=["os estados da própria rede (curtir acende, menu abre)"], nao_cabem=["efeito decorativo no feed ou no perfil"],
                        regra=_r(1, 0.02, {"destaque_botao"}, herd=0.9, frase="réplica de rede: copiar os estados dela; nada decorativo no feed")),
    "busca": dict(nome="buscador", funcao="procurar (na internet)",
                  estrutura="logo no meio, caixa de busca grande, dois botões; resultados: busca no topo, abas (tudo, imagens, notícias) e lista de links",
                  elementos=["caixa de busca", "botão pesquisar", "abas", "resultado (link)"], cabem=["nenhum efeito decorativo"],
                  nao_cabem=["animar a caixa de busca ou os resultados"],
                  regra=_r(0, 1.0, set(), herd=1.01, frase="buscador: nada de efeito; a caixa de busca e os links são o que importa")),
    "chatbot": dict(nome="chatbot (conversa com IA)", funcao="conversar com uma IA (perguntar e receber resposta)",
                    estrutura="histórico de conversas à esquerda; pergunta e resposta no meio; caixa de pergunta embaixo com enviar e anexar; "
                              "sem lista de contatos (é isso que o separa do mensageiro)",
                    elementos=["caixa de conversa", "enviar (seta)", "anexar (+)", "nova conversa", "histórico"],
                    cabem=["nenhum efeito decorativo"], nao_cabem=["animar texto das respostas ou a caixa de conversa"],
                    regra=_r(0, 1.0, set(), herd=1.01, frase="chatbot: nada de efeito; caixa de conversa e enviar em evidência")),
    "login": dict(nome="tela de entrar (login)", funcao="entrar numa conta",
                  estrutura="cartão no meio com logo, campo e-mail/usuário, senha, botão entrar, esqueci a senha, criar conta",
                  elementos=["campo e-mail/usuário", "campo senha", "botão entrar", "esqueci a senha", "criar conta"],
                  cabem=["nenhum efeito decorativo"], nao_cabem=["qualquer animação nos campos"],
                  regra=_r(0, 1.0, set(), herd=1.01, frase="tela de entrar: nada de efeito; só os campos e o botão")),
}

# (27/11 22:23, doug) REGRA DE CLASSIFICAR (vale para os arquétipos, para base_plataformas.py e para o Triângulo):
REGRA_FUNCAO = ("classificar pela FUNÇÃO principal do site (assistir vídeo, conversar, comprar, se relacionar, procurar), "
                "não por ter perfil ou comentário. Perfil, comentário, curtir e seguir existem em quase toda plataforma e NÃO "
                "fazem dela uma rede social: o YouTube tem canal e comentários, mas é para ASSISTIR VÍDEO (plataforma_video); "
                "o WhatsApp tem contatos e foto, mas é para CONVERSAR (mensageiro); o Mercado Livre tem perguntas e avaliações, "
                "mas é para COMPRAR (loja). Uma PÁGINA dentro de uma plataforma pode ter função diferente da plataforma: o "
                "Messenger fica no Facebook com tipo de página 'conversa'; o Marketplace fica no Facebook com tipo de página "
                "'loja'. Caso com duas funções fortes (TikTok, Pinterest, LinkedIn): não mudar sozinho; perguntar ao doug.")
FUNCAO = {k: a.get("funcao") for k, a in ARQUETIPOS.items() if a.get("funcao")}
# receitas dos arquétipos novos (os antigos já estão em tipos_site.RECEITAS)
RECEITAS_NOVAS = {
    "imobiliaria": [("foto do imóvel principal", "respirar", "leve", "12 s"), ("botão de contato/visita", "destaque_botao", "leve", "ao passar")],
    "educacao": [("botão matricular", "destaque_botao", "média", "ao passar"), ("foto do curso", "respirar", "leve", "12 s")],
    "saude": [("botão agendar", "destaque_botao", "leve", "ao passar"), ("foto principal", "respirar", "muito leve", "14 s")],
    "evento": [("hero do evento", "respirar", "leve", "10 s"), ("botão ingresso", "destaque_botao", "média", "ao passar")],
    "ong": [("botão doar", "destaque_botao", "média", "ao passar"), ("foto da causa", "respirar", "leve", "12 s")],
    "linkbio": [("cada botão de link", "destaque_botao", "leve", "ao passar")],
    # (27/11 22:23) tipos pela função
    "plataforma_video": [("botão inscrever-se/assinar", "destaque_botao", "leve", "ao passar"),
                         ("miniaturas de vídeo", "transicao", "leve", "ao passar (a prévia da própria plataforma)")],
    "mensageiro": [], "rede_social": [("botão seguir", "destaque_botao", "leve", "ao passar")], "busca": [], "chatbot": [], "login": [],
}

# ------------------------------------------------------------------ 3. REGRAS DE RECONHECER CLICÁVEL NA IMAGEM
VERBOS_ACAO = ["comprar", "compre", "adicionar", "carrinho", "reservar", "reserve", "agendar", "agende", "enviar", "entrar", "login",
               "cadastrar", "cadastre", "inscreva", "assinar", "baixar", "download", "saiba mais", "ver mais", "veja mais", "ver todos",
               "comecar", "comece", "contato", "fale conosco", "doar", "doe", "matricule", "get started", "start", "sign up", "sign in",
               "log in", "buy", "shop", "add to cart", "book", "learn more", "read more", "see more", "view all", "watch", "demo",
               "subscribe", "contact", "try", "free trial", "explore", "explorar", "order", "pedir", "checkout", "create account",
               "criar conta", "next", "proximo", "anterior", "voltar", "continuar", "continue", "submit", "apply", "aplicar", "salvar", "save"]
ROTULOS_CAMPO = ["email", "e-mail", "nome", "name", "senha", "password", "telefone", "phone", "mensagem", "message", "buscar",
                 "search", "pesquisar", "cpf", "cep", "endereco", "address", "usuario", "username", "cidade", "data", "date"]


# (27/11, doug) PADRÕES DE PLATAFORMAS ESPECÍFICAS (Shopee, Mercado Livre, Amazon, Facebook, YouTube, Google, ChatGPT...):
# subtipos dos arquétipos acima, em base_plataformas.py (também base fixa). reconhecer_plataforma(url, html, texto, cores)
# diz a plataforma e a página; clicaveis_da_plataforma(...) confere os clicáveis principais esperados.
try:
    from base_plataformas import PLATAFORMAS, reconhecer as reconhecer_plataforma, achar_clicaveis as clicaveis_da_plataforma  # noqa: F401
    from base_plataformas import tipo_da_pagina, DUVIDAS_TIPO  # noqa: F401  (27/11 22:23: tipo pela função)
except Exception as _ex:            # a base de plataformas é opcional: sem ela o resto funciona igual
    PLATAFORMAS, DUVIDAS_TIPO = {}, {}
    print("base_fabrica: base de plataformas não carregou:", _ex)


def _sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn")


def _area(c):
    return max(0.0, c[2]) * max(0.0, c[3])


def _centro_dentro(a, b):
    cx, cy = a[0] + a[2] / 2, a[1] + a[3] / 2
    return b[0] <= cx <= b[0] + b[2] and b[1] <= cy <= b[1] + b[3]


REGRAS_CLIQUE = {
    "verbo_de_acao": "texto curto (até 4 palavras) com verbo de ação (comprar, reservar, get started, watch demo...) = botão",
    "texto_em_painel": "texto curto dentro de um painel/caixa pequeno (até 3% da imagem) = botão",
    "menu_no_topo": "fileira de 3+ textos curtos na mesma altura no topo da página (primeiros 12%) = cada um é link de menu",
    "rotulo_de_campo": "texto de campo (e-mail, nome, senha, buscar...) = campo de formulário (a caixa em volta)",
    "cartoes_repetidos": "3+ painéis/infos do mesmo tamanho alinhados = cartões clicáveis (o cartão inteiro)",
    "rodape_links": "textos curtos em colunas no fim da página (últimos 12%) = links do rodapé",
}


def sugerir_clicaveis(analise, ligadas=None):
    """Aplica as REGRAS_CLIQUE no que o CIS já leu e devolve sugestões NOVAS (que não caem em cima de um clicável que ele já
    marcou): [dict(caixa, tipo, regra, texto)]. 'ligadas' = conjunto de regras a usar (None = todas)."""
    a = analise.get("analise", analise)
    els = [e for e in a.get("elementos") or [] if not e.get("ignorar") and e.get("caixa") and len(e["caixa"]) >= 4]
    CLIC = {"botao", "botao_icone", "campo", "cartao", "chave", "deslizante"}
    ja = [e["caixa"] for e in els if e["tipo"] in CLIC]
    textos = [e for e in els if e["tipo"] in ("texto", "info") and str(e.get("texto") or "").strip()]
    caixas_painel = [e for e in els if e["tipo"] in ("painel", "info") and 0.0004 <= _area(e["caixa"]) <= 0.03]
    out = []
    def novo(c, tipo, regra, txt=""):
        if ligadas is not None and regra not in ligadas:
            return
        if any(_centro_dentro(c, j) or _centro_dentro(j, c) for j in ja):
            return
        if any(_centro_dentro(c, o["caixa"]) and _centro_dentro(o["caixa"], c) for o in out):
            return
        out.append(dict(caixa=[round(float(v), 4) for v in c[:4]], tipo=tipo, regra=regra, texto=str(txt)[:40]))
    for e in textos:
        t = _sa(e.get("texto")).strip()
        pal = re.findall(r"[a-z0-9]+", t)
        if 1 <= len(pal) <= 4 and any(re.search(r"(?<![a-z])" + re.escape(v) + r"(?![a-z])", t) for v in VERBOS_ACAO):
            dono = next((p for p in caixas_painel if _centro_dentro(e["caixa"], p["caixa"])), None)
            novo(dono["caixa"] if dono else e["caixa"], "botao", "verbo_de_acao", e.get("texto"))
        if any(re.search(r"(?<![a-z])" + re.escape(v) + r"(?![a-z])", t) for v in ROTULOS_CAMPO) and len(pal) <= 4:
            dono = next((p for p in caixas_painel if _centro_dentro(e["caixa"], p["caixa"])), None)
            if dono:
                novo(dono["caixa"], "campo", "rotulo_de_campo", e.get("texto"))
        if 1 <= len(pal) <= 3:
            dono = next((p for p in caixas_painel if _centro_dentro(e["caixa"], p["caixa"]) and _area(p["caixa"]) <= 0.03), None)
            if dono:
                novo(dono["caixa"], "botao", "texto_em_painel", e.get("texto"))
    topo = [e for e in textos if e["caixa"][1] < 0.12 and len(re.findall(r"[a-z0-9]+", _sa(e.get("texto")))) <= 3]
    for e in topo:
        mesmos = [q for q in topo if abs((q["caixa"][1] + q["caixa"][3] / 2) - (e["caixa"][1] + e["caixa"][3] / 2)) < 0.012]
        if len(mesmos) >= 3:
            novo(e["caixa"], "botao", "menu_no_topo", e.get("texto"))
    fim = [e for e in textos if e["caixa"][1] > 0.88 and len(re.findall(r"[a-z0-9]+", _sa(e.get("texto")))) <= 3]
    if len(fim) >= 4:
        for e in fim:
            novo(e["caixa"], "botao", "rodape_links", e.get("texto"))
    grandes = [e for e in els if e["tipo"] in ("painel", "info") and 0.003 <= _area(e["caixa"]) <= 0.2]
    for e in grandes:
        w, h = e["caixa"][2], e["caixa"][3]
        irm = [q for q in grandes if abs(q["caixa"][2] - w) < 0.15 * w and abs(q["caixa"][3] - h) < 0.15 * h and
               (abs(q["caixa"][1] - e["caixa"][1]) < 0.02 or abs(q["caixa"][0] - e["caixa"][0]) < 0.02)]
        if len(irm) >= 3:
            novo(e["caixa"], "cartao", "cartoes_repetidos")
    return out
