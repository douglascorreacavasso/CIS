# -*- coding: utf-8 -*-
"""(27/11/2026, Claude, pedido do doug) BASE FIXA: PADRÕES DE PLATAFORMAS ESPECÍFICAS e das PÁGINAS dentro delas.
Cada plataforma é um SUBTIPO de um tipo genérico da base de fábrica (base_fabrica.ARQUETIPOS): loja, rede social,
plataforma de vídeo, mensageiro, busca, chatbot, viagens, restaurante (delivery), serviço (banco), blog (notícias, wiki),
link-na-bio e login.
(27/11 22:23, correção do doug) O tipo genérico é a FUNÇÃO PRINCIPAL do site (base_fabrica.REGRA_FUNCAO): assistir vídeo,
conversar, comprar, se relacionar, procurar. Ter perfil, comentário ou curtir NÃO faz de um site uma rede social.
YouTube e Netflix -> plataforma_video; WhatsApp Web e Telegram Web -> mensageiro. Uma página pode ter função diferente da
plataforma: campo "tipo_pagina" da página (Messenger = conversa; Marketplace = loja). tipo_da_pagina() devolve o certo.
Casos em dúvida que o doug ainda vai decidir (deixados como estavam): TikTok, Pinterest e LinkedIn (DUVIDAS_TIPO).
Para cada plataforma:
  dominios        : endereço (sinal mais forte quando existe)
  codigo          : sinais no código da página (regex no HTML: meta og:site_name, nomes de scripts/classes típicos)
  visual          : sinais que se veem (cores do logotipo/cabeçalho em hex, nome do logotipo, posição do menu)
  paginas         : cada página típica, com
                    url (regex no endereço), texto (regex no texto da tela), estrutura,
                    clicaveis = [(nome, regex no texto/aria-label/title/placeholder/href, é_icone_sem_texto)]
  efeitos         : regra de efeito (réplica de plataforma conhecida: copiar o comportamento dela, nunca enfeitar)
Fontes: o desenho PÚBLICO dessas plataformas (páginas abertas, sem login) estudado em 27/11 e, para as páginas que só
existem com login (feed, Messenger, Gmail...), os padrões conhecidos de design delas, marcados "nao_testado_ao_vivo".
O aprendizado nunca escreve aqui; ele soma em aprendizado/*.json.
"""
import re

VERSAO = "base_plataformas 1.1 (27/11/2026 noite: tipo pela função; YouTube/Netflix = plataforma_video, WhatsApp/Telegram = mensageiro)"
EFEITO_PLATAFORMA = ("réplica de plataforma conhecida: copiar os estados dela (passar o mouse, clicar, abrir menu), "
                     "sem efeito decorativo; imagem de produto/vídeo pode ter o zoom/hover que a própria plataforma tem")


def C(nome, rx, icone=False):
    return (nome, rx, icone)


BUSCA = C("busca", r"busca|buscar|pesquis|search|procur|o que voc[eê] (quer|est[aá])|digite")
CARRINHO = C("carrinho (ícone)", r"carrinho|cart|sacola|bag|basket", True)
CONTA = C("conta/entrar", r"entr(ar|e)|login|log in|sign in|minha conta|conta|account|perfil|crie (a sua )?conta|cadastr")
FAVORITO = C("favoritar (coração)", r"favorit|wishlist|lista de desejos|curtir|like|salvar", True)
MENU = C("menu/categorias", r"menu|categorias|departamentos|todos|all|navega")
COMPRAR = C("comprar/adicionar", r"comprar|compre|adicionar (ao|à) (carrinho|sacola)|add to (cart|bag)|buy now|buy")
LOGIN_BOTAO = C("botão entrar", r"^entrar$|^log ?in$|^sign in$|continuar|continue|pr[oó]xim|next|avan[cç]ar")
CAMPO_EMAIL = C("campo e-mail/usuário", r"e-?mail|usu[aá]rio|username|telefone|phone|celular")
CAMPO_SENHA = C("campo senha", r"senha|password|passcode")

PLATAFORMAS = {
    # ------------------------------------------------------------ LOJAS E MARKETPLACES (tipo genérico: loja)
    "mercado_livre": dict(nome="Mercado Livre", generico="loja", dominios=["mercadolivre.com", "mercadolibre.com", "mlstatic.com"],
        codigo=[r"mlstatic\.com", r"andes-", r"ui-search", r"nav-header-menu", r"meli"],
        visual=dict(cores=["#FFE600", "#FFF159", "#3483FA"], logo="mercado livre (aperto de mãos)", menu="faixa amarela no topo com busca no meio"),
        paginas={
            "inicio": dict(url=r"mercadolivre\.com\.br/?($|\?)", texto=r"ofertas do dia|mais vendidos|categorias",
                           estrutura="cabeçalho amarelo (logo, busca, CEP, menu), carrossel de banners, faixas de ofertas",
                           clicaveis=[BUSCA, CARRINHO, CONTA, MENU, C("ofertas", r"ofertas"), C("CEP/endereço", r"cep|enviar para|informe seu", True)]),
            "lista": dict(url=r"lista\.mercadolivre|/_|_Desde_|ofertas", texto=r"resultados|ordenar por|filtr|frete gr[aá]tis",
                          estrutura="filtros à esquerda, grade/lista de produtos com foto, preço e frete",
                          clicaveis=[BUSCA, C("filtros", r"filtr|ordenar|mais relevantes|condi[cç][aã]o|pre[cç]o"), C("produto (cartão)", r"/MLB|produto|MLB-"),
                                     CARRINHO, FAVORITO]),
            "produto": dict(url=r"/MLB-|produto\.mercadolivre|/p/MLB", texto=r"comprar agora|adicionar ao carrinho|estoque dispon",
                            estrutura="galeria à esquerda, título/preço/compra à direita, descrição e perguntas embaixo",
                            clicaveis=[C("comprar agora", r"comprar agora"), C("adicionar ao carrinho", r"adicionar ao carrinho"), FAVORITO,
                                       C("quantidade", r"quantidade"), C("galeria/miniaturas", r"imagem|foto|thumbnail", True), C("perguntar", r"pergunt")]),
            "carrinho": dict(url=r"/gz/cart|carrinho", texto=r"carrinho|continuar a compra", estrutura="itens, quantidade, resumo e continuar",
                             clicaveis=[C("continuar compra", r"continuar"), C("excluir item", r"excluir|remover", True)], ao_vivo=False),
            "checkout": dict(url=r"checkout", texto=r"forma de pagamento|endere[cç]o", estrutura="passos de entrega e pagamento",
                             clicaveis=[C("continuar", r"continuar"), C("pagamento", r"pix|cart[aã]o|boleto")], ao_vivo=False)}),
    "amazon": dict(nome="Amazon", generico="loja", dominios=["amazon.com", "amazon.com.br", "media-amazon.com"],
        codigo=[r"nav-logo", r"a-button", r"media-amazon", r"\bAmazon\b", r"twotabsearchtextbox"],
        visual=dict(cores=["#131921", "#232F3E", "#FF9900", "#FFD814"], logo="amazon (sorriso laranja)", menu="cabeçalho preto com busca branca e botão laranja"),
        paginas={
            "inicio": dict(url=r"amazon\.com(\.br)?/?($|\?|ref=)", texto=r"ofertas|todos|mais vendidos",
                           estrutura="cabeçalho preto, faixa 'Todos', carrossel e cartões de categoria",
                           clicaveis=[BUSCA, CARRINHO, CONTA, C("menu Todos (hambúrguer)", r"todos|all|menu", True), C("ofertas", r"ofertas|deals")]),
            "lista": dict(url=r"/s\?|/s/|k=", texto=r"resultados|ordenar|patrocinado", estrutura="filtros à esquerda, lista de produtos",
                          clicaveis=[BUSCA, C("filtros", r"filtr|ordenar|avalia|pre[cç]o|marca"), C("produto (cartão)", r"/dp/|/gp/"), CARRINHO]),
            "produto": dict(url=r"/dp/|/gp/product", texto=r"adicionar ao carrinho|comprar agora|em estoque",
                            estrutura="galeria à esquerda, informações no meio, caixa de compra à direita",
                            clicaveis=[C("adicionar ao carrinho", r"adicionar ao carrinho|add to cart"), C("comprar agora", r"comprar agora|buy now"),
                                       C("quantidade", r"quantidade|qty"), C("miniaturas", r"imagem|image|thumbnail|altImages", True), CARRINHO]),
            "carrinho": dict(url=r"/cart|/gp/cart", texto=r"carrinho|fechar pedido|subtotal", estrutura="itens e subtotal",
                             clicaveis=[C("fechar pedido", r"fechar pedido|proceed|finalizar"), C("excluir", r"excluir|delete")]),
            "checkout": dict(url=r"/checkout|/buy/", texto=r"pagamento|endere[cç]o", estrutura="endereço, pagamento, revisar",
                             clicaveis=[C("continuar", r"continuar|usar este")], ao_vivo=False)}),
    "magalu": dict(nome="Magalu (Magazine Luiza)", generico="loja", dominios=["magazineluiza.com.br", "magalu.com", "mlcdn.com.br"],
        codigo=[r"magazineluiza", r"mlcdn\.com\.br", r"magalu", r"data-testid"],
        visual=dict(cores=["#0086FF", "#0F62FE", "#FFFFFF"], logo="magalu (azul)", menu="cabeçalho azul com busca e ícones à direita"),
        paginas={
            "inicio": dict(url=r"magazineluiza\.com\.br/?($|\?)", texto=r"ofertas|categorias|magalu", estrutura="cabeçalho azul, banners, vitrines",
                           clicaveis=[BUSCA, CARRINHO, CONTA, MENU, FAVORITO]),
            "lista": dict(url=r"/busca/|/l/|/categoria", texto=r"resultados|ordenar|filtr", estrutura="filtros e grade de produtos",
                          clicaveis=[BUSCA, C("filtros", r"filtr|ordenar|pre[cç]o|marca"), C("produto (cartão)", r"/p/"), CARRINHO]),
            "produto": dict(url=r"/p/", texto=r"adicionar [aà] sacola|comprar|calcular frete", estrutura="galeria, preço, botão sacola, frete",
                            clicaveis=[C("adicionar à sacola", r"sacola|comprar"), C("calcular frete/CEP", r"cep|frete"), FAVORITO, C("miniaturas", r"imagem|foto", True)]),
            "carrinho": dict(url=r"sacola|carrinho", texto=r"sacola|continuar", estrutura="itens e resumo", clicaveis=[C("continuar", r"continuar|fechar")], ao_vivo=False),
            "checkout": dict(url=r"checkout|pagamento", texto=r"pagamento", estrutura="pagamento", clicaveis=[C("pagar", r"pagar|continuar")], ao_vivo=False)}),
    "aliexpress": dict(nome="AliExpress", generico="loja", dominios=["aliexpress.com", "aliexpress.us", "alicdn.com"],
        codigo=[r"alicdn\.com", r"aliexpress", r"_global_"],
        visual=dict(cores=["#FD384F", "#FF4747", "#E43225"], logo="AliExpress (vermelho)", menu="busca grande no topo, categorias à esquerda"),
        paginas={
            "inicio": dict(url=r"aliexpress\.[a-z.]+/?($|\?)", texto=r"ofertas|super ofertas|categorias|choice", estrutura="busca, banners, grade infinita de produtos",
                           clicaveis=[BUSCA, CARRINHO, CONTA, MENU, C("ofertas", r"oferta|deal|sale")]),
            "lista": dict(url=r"/w/wholesale|SearchText|/category/", texto=r"resultados|ordenar|vendid", estrutura="filtros no topo, grade de produtos",
                          clicaveis=[BUSCA, C("filtros", r"filtr|ordenar|pre[cç]o|frete"), C("produto (cartão)", r"/item/"), CARRINHO]),
            "produto": dict(url=r"/item/", texto=r"comprar agora|adicionar ao carrinho|buy now", estrutura="galeria, variações, preço, comprar",
                            clicaveis=[C("comprar agora", r"comprar agora|buy now"), C("adicionar ao carrinho", r"adicionar ao carrinho|add to cart"), C("variações (cor/tamanho)", r"cor|tamanho|color|size"), FAVORITO]),
            "carrinho": dict(url=r"shoppingcart|/cart", texto=r"carrinho", estrutura="itens", clicaveis=[C("finalizar", r"finalizar|checkout|comprar")], ao_vivo=False),
            "checkout": dict(url=r"checkout|confirm", texto=r"pagamento", estrutura="pagamento", clicaveis=[C("pagar", r"pagar|pedido")], ao_vivo=False)}),
    "shein": dict(nome="Shein", generico="loja", dominios=["shein.com", "shein.com.br", "ltwebstatic.com"],
        codigo=[r"ltwebstatic", r"shein", r"she-"],
        visual=dict(cores=["#000000", "#FFFFFF", "#FA6338"], logo="SHEIN (preto, letras finas)", menu="logo no meio/esquerda, categorias em linha, ícones à direita"),
        paginas={
            "inicio": dict(url=r"shein\.com[a-z.]*/?($|\?)", texto=r"novidades|mulher|ofertas|sale", estrutura="categorias em linha, banners grandes de moda",
                           clicaveis=[BUSCA, CARRINHO, CONTA, MENU, FAVORITO]),
            "lista": dict(url=r"-sc-|/pdsearch/|-c-\d", texto=r"filtr|ordenar|resultados", estrutura="filtros, grade de roupas",
                          clicaveis=[BUSCA, C("filtros", r"filtr|ordenar|tamanho|cor"), C("produto (cartão)", r"-p-\d"), FAVORITO]),
            "produto": dict(url=r"-p-\d", texto=r"adicionar [aà] sacola|tamanho|add to bag", estrutura="galeria vertical, tamanho, cor, sacola",
                            clicaveis=[C("adicionar à sacola", r"sacola|add to bag|adicionar"), C("tamanho", r"tamanho|size"), FAVORITO]),
            "carrinho": dict(url=r"/cart", texto=r"sacola|carrinho", estrutura="itens", clicaveis=[C("finalizar", r"finalizar|checkout")], ao_vivo=False),
            "checkout": dict(url=r"checkout", texto=r"pagamento", estrutura="pagamento", clicaveis=[C("pagar", r"pagar|fazer pedido")], ao_vivo=False)}),
    "shopee": dict(nome="Shopee", generico="loja", dominios=["shopee.com.br", "shopee.com", "susercontent.com"],
        codigo=[r"shopee", r"susercontent", r"shopee-searchbar"],
        visual=dict(cores=["#EE4D2D", "#F53D2D", "#FF6633"], logo="Shopee (sacola laranja)", menu="cabeçalho laranja com busca e carrinho"),
        paginas={
            "inicio": dict(url=r"shopee\.com\.br/?($|\?)", texto=r"categorias|ofertas rel[aâ]mpago|mais procurados", estrutura="cabeçalho laranja, banners, categorias em ícones, ofertas",
                           clicaveis=[BUSCA, CARRINHO, CONTA, C("categorias (ícones)", r"categor"), C("ofertas", r"oferta|flash")]),
            "lista": dict(url=r"/search\?keyword|-cat\.", texto=r"resultados|filtr|relev", estrutura="filtros à esquerda, grade de produtos",
                          clicaveis=[BUSCA, C("filtros", r"filtr|ordenar|relev|pre[cç]o"), C("produto (cartão)", r"-i\.\d+\.\d+"), CARRINHO]),
            "produto": dict(url=r"-i\.\d+\.\d+|/product/", texto=r"comprar agora|adicionar ao carrinho", estrutura="galeria, variações, quantidade, comprar",
                            clicaveis=[C("comprar agora", r"comprar agora"), C("adicionar ao carrinho", r"adicionar ao carrinho"), C("quantidade", r"quantidade"), FAVORITO]),
            "carrinho": dict(url=r"/cart", texto=r"carrinho", estrutura="itens por loja", clicaveis=[C("continuar", r"continuar|comprar")], ao_vivo=False),
            "checkout": dict(url=r"checkout", texto=r"pagamento", estrutura="pagamento", clicaveis=[C("fazer pedido", r"fazer pedido")], ao_vivo=False)}),
    "olx": dict(nome="OLX", generico="loja", dominios=["olx.com.br", "olx.com"],
        codigo=[r"olx", r"olxbr", r"ds-"],
        visual=dict(cores=["#6E0AD6", "#F28000", "#8CE563"], logo="OLX (letras roxa, verde e laranja)", menu="cabeçalho branco com busca, 'Anunciar' laranja"),
        paginas={
            "inicio": dict(url=r"olx\.com\.br/?($|\?)", texto=r"anunciar|categorias|buscar", estrutura="busca, categorias em ícones, anúncios",
                           clicaveis=[BUSCA, C("anunciar", r"anunciar"), CONTA, C("categorias", r"categor|im[oó]veis|autos|ve[ií]culos")]),
            "lista": dict(url=r"\?q=|/brasil|/estado-", texto=r"resultados|an[uú]ncios|filtr|ordenar", estrutura="filtros, lista de anúncios",
                          clicaveis=[BUSCA, C("filtros", r"filtr|ordenar|pre[cç]o|categoria"), C("anúncio (cartão)", r"olx\.com\.br/.+/\d{6,}|/d/"), FAVORITO]),
            "produto": dict(url=r"-\d{9,}/?$|/\d{7,}|/d/", texto=r"chat|ver telefone|vendedor|comprar", estrutura="galeria, preço, vendedor, chat",
                            clicaveis=[C("chat/contato", r"chat|mensagem|contato|telefone"), FAVORITO, C("comprar", r"comprar")]),
            "carrinho": dict(url=r"carrinho|cart", texto=r"carrinho", estrutura="(OLX quase não tem carrinho)", clicaveis=[], ao_vivo=False),
            "checkout": dict(url=r"checkout|pagamento", texto=r"pagamento", estrutura="compra garantida", clicaveis=[], ao_vivo=False)}),
    "shopify": dict(nome="loja Shopify", generico="loja", dominios=["myshopify.com", "shopify.com"],
        codigo=[r"cdn\.shopify\.com", r"Shopify\.theme", r"shopify-section", r"/cart\.js", r"Shopify\.shop"],
        visual=dict(cores=[], logo="(da loja; não é da Shopify)", menu="tema padrão: logo à esquerda ou centro, menu em linha, busca/conta/carrinho à direita"),
        paginas={
            "inicio": dict(url=r"^https?://[^/]+/?(\?.*)?$", texto=r"shop|comprar|cole[cç]", estrutura="banner principal, coleções em destaque, rodapé com newsletter",
                           clicaveis=[C("carrinho (ícone)", r"cart|carrinho|bag", True), BUSCA, CONTA, MENU]),
            "lista": dict(url=r"/collections/", texto=r"filter|sort|filtr|ordenar|products", estrutura="filtros e grade da coleção",
                          clicaveis=[C("filtros", r"filter|sort|filtr|ordenar"), C("produto (cartão)", r"/products/"), CARRINHO]),
            "produto": dict(url=r"/products/", texto=r"add to cart|adicionar|buy it now|comprar", estrutura="galeria, variantes, quantidade, adicionar",
                            clicaveis=[C("adicionar ao carrinho", r"add to (cart|bag)|adicionar"), C("variantes", r"size|color|tamanho|cor"), C("quantidade", r"quantity|quantidade")]),
            "carrinho": dict(url=r"/cart", texto=r"cart|carrinho|checkout", estrutura="itens e checkout", clicaveis=[C("checkout", r"check ?out|finalizar")]),
            "checkout": dict(url=r"/checkouts?/", texto=r"payment|pagamento", estrutura="checkout da Shopify", clicaveis=[C("continuar", r"continue|pay")], ao_vivo=False)}),
    "nuvemshop": dict(nome="loja Nuvemshop", generico="loja", dominios=["lojavirtualnuvem.com.br", "nuvemshop.com.br", "mitiendanube.com"],
        codigo=[r"nuvemshop", r"tiendanube", r"d26lpennugtm8s\.cloudfront", r"js-addtocart", r"LS\.store"],
        visual=dict(cores=[], logo="(da loja)", menu="tema padrão: menu em linha, busca, carrinho com contador"),
        paginas={
            "inicio": dict(url=r"^https?://[^/]+/?(\?.*)?$", texto=r"produtos|comprar|frete", estrutura="banner, produtos em destaque, rodapé com formas de pagamento",
                           clicaveis=[CARRINHO, BUSCA, MENU, CONTA]),
            "lista": dict(url=r"/produtos/?$|/search|/categorias?/|q=", texto=r"filtr|ordenar|produtos", estrutura="filtros e grade",
                          clicaveis=[C("filtros", r"filtr|ordenar"), C("produto (cartão)", r"/produtos/[^/]+"), CARRINHO]),
            "produto": dict(url=r"/produtos/[^/]+/?$", texto=r"comprar|adicionar ao carrinho|calcular", estrutura="galeria, variações, comprar, calcular frete",
                            clicaveis=[C("comprar", r"comprar|adicionar"), C("calcular frete", r"calcular|cep"), C("quantidade", r"quantidade")]),
            "carrinho": dict(url=r"/carrinho|/cart", texto=r"carrinho", estrutura="itens", clicaveis=[C("finalizar", r"finalizar|iniciar compra")], ao_vivo=False),
            "checkout": dict(url=r"checkout", texto=r"pagamento", estrutura="checkout", clicaveis=[], ao_vivo=False)}),
    # ------------------------------------------------------------ REDES SOCIAIS (tipo genérico: rede social), e nesta mesma
    # seção (para não mudar a ordem de desempate da fórmula) o YouTube (plataforma_video) e o WhatsApp/Telegram (mensageiro)
    "facebook": dict(nome="Facebook", generico="rede_social", dominios=["facebook.com", "fb.com", "fbcdn.net"],
        codigo=[r"fbcdn", r"facebook", r"__fb", r"x1n2onr6"],
        visual=dict(cores=["#1877F2", "#F0F2F5", "#FFFFFF"], logo="f branco em círculo azul", menu="barra branca no topo: logo+busca à esquerda, abas no meio, ícones à direita"),
        paginas={
            "pagina_empresa": dict(url=r"facebook\.com/(?!marketplace|groups|messages)[A-Za-z0-9.\-]+/?$", texto=r"curtir|seguir|seguidores|publica[cç][oõ]es|sobre",
                                   estrutura="capa, foto de perfil, nome, botões seguir/mensagem, abas (publicações, sobre, fotos)",
                                   clicaveis=[C("seguir/curtir", r"seguir|curtir|follow|like"), C("mensagem", r"mensagem|message"), C("abas da página", r"publica|sobre|fotos|about|photos"), C("entrar", r"entrar|log in"), C("criar conta", r"criar|create")]),
            "perfil_pessoa": dict(url=r"facebook\.com/(profile\.php|[a-z0-9.]+$)", texto=r"amigos|adicionar amigo", estrutura="capa, foto, nome, amigos, publicações",
                                  clicaveis=[C("adicionar amigo", r"adicionar|add friend"), C("mensagem", r"mensagem|message")], ao_vivo=False),
            "feed": dict(url=r"facebook\.com/?$", texto=r"no que voc[eê] est[aá] pensando|what's on your mind", estrutura="3 colunas: atalhos, feed, contatos",
                         clicaveis=[C("criar publicação", r"pensando|on your mind"), C("curtir/comentar/compartilhar", r"curtir|comentar|compartilhar"), C("abas topo (ícones)", r"in[ií]cio|v[ií]deo|marketplace|grupos", True)], ao_vivo=False),
            "marketplace": dict(url=r"/marketplace", texto=r"marketplace|comprar|vender", estrutura="filtros à esquerda, grade de anúncios", tipo_pagina="loja",
                                clicaveis=[BUSCA, C("anúncio (cartão)", r"/marketplace/item/"), C("categorias", r"ve[ií]culos|im[oó]veis|categor"), C("entrar", r"entrar|log in")]),
            "grupo": dict(url=r"/groups/", texto=r"grupo|participar|membros", estrutura="capa, nome do grupo, participar, abas",
                          clicaveis=[C("participar", r"participar|join"), C("abas", r"sobre|discuss|about")]),
            # (27/11 22:23) o Messenger continua DENTRO do Facebook, mas a função da página é conversar
            "messenger": dict(url=r"/messages|messenger\.com", texto=r"conversas|mensagens|chats", estrutura="lista de conversas à esquerda, conversa no meio, caixa de texto embaixo", tipo_pagina="conversa",
                              clicaveis=[C("caixa de mensagem", r"aa|mensagem|message"), C("enviar (ícone)", r"enviar|send", True), C("conversa (item)", r"conversa|chat")], ao_vivo=False)}),
    "instagram": dict(nome="Instagram", generico="rede_social", dominios=["instagram.com", "cdninstagram.com"],
        codigo=[r"instagram", r"cdninstagram", r"_aa"],
        visual=dict(cores=["#E1306C", "#833AB4", "#F77737", "#FFFFFF"], logo="câmera em degradê / letreiro 'Instagram'", menu="menu lateral à esquerda (PC) ou barra embaixo (celular)"),
        paginas={
            "perfil": dict(url=r"instagram\.com/[A-Za-z0-9._]+/?$", texto=r"seguidores|seguindo|publica[cç][oõ]es|followers|posts", estrutura="foto redonda, nome, números, seguir, grade 3 colunas",
                           clicaveis=[C("seguir", r"seguir|follow"), C("post (miniatura)", r"/p/|/reel/"), C("entrar", r"entrar|log in"), C("cadastrar", r"cadastr|sign up")]),
            "post": dict(url=r"/p/", texto=r"curtid|coment|likes|comments", estrutura="foto/vídeo à esquerda, comentários à direita",
                         clicaveis=[C("curtir (coração)", r"curtir|like", True), C("comentar (balão)", r"coment", True), C("compartilhar (avião)", r"compartilhar|share", True), C("salvar", r"salvar|save", True)]),
            "reels": dict(url=r"/reels?/", texto=r"reels|curtid|coment", estrutura="vídeo vertical, botões na lateral direita",
                          clicaveis=[C("curtir", r"curtir|like", True), C("comentar", r"coment", True), C("som", r"[aá]udio|som|mute|audio", True)]),
            "loja": dict(url=r"/shop|/shopping", texto=r"loja|shop|ver na loja", estrutura="grade de produtos marcados", clicaveis=[C("produto", r"produto|product")], ao_vivo=False)}),
    "tiktok": dict(nome="TikTok", generico="rede_social", dominios=["tiktok.com", "tiktokcdn.com"],
        codigo=[r"tiktok", r"tiktokcdn", r"DivVideoContainer|e2e"],
        visual=dict(cores=["#000000", "#FE2C55", "#25F4EE"], logo="nota musical com sombra ciano/rosa", menu="menu à esquerda (Para você, Explorar, Seguindo)"),
        paginas={
            "perfil": dict(url=r"tiktok\.com/@[^/]+/?($|\?)", texto=r"seguidores|seguindo|curtidas|followers", estrutura="foto, nome, números, seguir, grade de vídeos",
                           clicaveis=[C("seguir", r"seguir|follow"), C("vídeo (miniatura)", r"/video/"), C("entrar", r"entrar|log in")]),
            "video": dict(url=r"/video/\d+", texto=r"coment|curtid|compartilh", estrutura="vídeo vertical no meio, botões na direita, comentários",
                          clicaveis=[C("curtir", r"curtir|like", True), C("comentar", r"coment", True), C("compartilhar", r"compartilh|share", True), C("seguir", r"seguir|follow")]),
            "inicio": dict(url=r"tiktok\.com/?($|\?|foryou|explore)", texto=r"para voc[eê]|explorar|for you", estrutura="menu à esquerda, vídeo no meio",
                           clicaveis=[C("menu Para você/Explorar", r"para voc|explor|for you"), C("entrar", r"entrar|log in"), BUSCA])}),
    # (27/11 22:23, doug) YouTube = SITE/PLATAFORMA DE VÍDEOS (função: assistir vídeo), não rede social
    "youtube": dict(nome="YouTube", generico="plataforma_video", dominios=["youtube.com", "youtu.be", "ytimg.com"],
        codigo=[r"ytInitialData", r"ytimg", r"ytd-", r"youtube"],
        visual=dict(cores=["#FF0000", "#0F0F0F", "#FFFFFF"], logo="triângulo branco no retângulo vermelho", menu="hambúrguer + logo à esquerda, busca no meio, entrar à direita"),
        paginas={
            "inicio": dict(url=r"youtube\.com/?($|\?|feed)", texto=r"in[ií]cio|shorts|inscri[cç][oõ]es|home", estrutura="menu lateral, grade de vídeos",
                           clicaveis=[BUSCA, C("menu (hambúrguer)", r"guia|guide|menu", True), C("vídeo (miniatura)", r"/watch\?v="), C("entrar", r"fazer login|sign in|entrar")]),
            "video": dict(url=r"/watch\?v=|/shorts/", texto=r"inscrever|visualiza|views|coment", estrutura="player grande, título, canal+inscrever, sugestões à direita",
                          clicaveis=[C("play/pause", r"reproduzir|pausar|play|pause|\(k\)", True), C("inscrever-se", r"inscrever|subscribe"), C("gostei", r"gostei|like", True),
                                     C("compartilhar", r"compartilhar|share"), C("vídeo sugerido", r"/watch\?v="), C("tela cheia", r"tela cheia|full ?screen|\(f\)", True)]),
            "canal": dict(url=r"youtube\.com/(@|channel/|c/)", texto=r"inscritos|subscribers|v[ií]deos|videos", estrutura="banner, foto, nome, inscrever, abas",
                          clicaveis=[C("inscrever-se", r"inscrever|subscribe"), C("abas (vídeos, shorts...)", r"v[ií]deos|shorts|playlists|in[ií]cio|home"), C("vídeo (miniatura)", r"/watch\?v=")])}),
    "x_twitter": dict(nome="X (Twitter)", generico="rede_social", dominios=["x.com", "twitter.com", "twimg.com"],
        codigo=[r"twimg", r"data-testid=\"?(tweet|primaryColumn)", r"twitter"],
        visual=dict(cores=["#000000", "#FFFFFF", "#1D9BF0"], logo="X branco/preto", menu="menu à esquerda com ícones, coluna central"),
        paginas={
            "perfil": dict(url=r"(x|twitter)\.com/[A-Za-z0-9_]+/?$", texto=r"seguidores|seguindo|posts|followers", estrutura="capa, foto, nome, seguir, posts",
                           clicaveis=[C("seguir", r"seguir|follow"), C("entrar", r"entrar|log in|sign in"), C("criar conta", r"criar conta|sign up|create")]),
            "post": dict(url=r"/status/\d+", texto=r"respost|curtid|replies|likes", estrutura="post e respostas",
                         clicaveis=[C("responder (balão)", r"respond|reply", True), C("repostar", r"repost|retweet", True), C("curtir", r"curtir|like", True)])}),
    "linkedin": dict(nome="LinkedIn", generico="rede_social", dominios=["linkedin.com", "licdn.com"],
        codigo=[r"licdn", r"linkedin", r"artdeco"],
        visual=dict(cores=["#0A66C2", "#FFFFFF", "#F3F2EF"], logo="'in' branco no quadrado azul", menu="barra branca com ícones (Início, Rede, Vagas)"),
        paginas={
            "empresa": dict(url=r"/company/", texto=r"seguidores|funcion[aá]rios|followers|employees|seguir", estrutura="capa, logo, nome, seguir, sobre, vagas",
                            clicaveis=[C("seguir", r"seguir|follow"), C("entrar", r"entrar|sign in"), C("ver vagas", r"vagas|jobs"), C("cadastrar", r"cadastr|join|sign up")]),
            "vaga": dict(url=r"/jobs/(view|search)|/jobs/?", texto=r"candidatar|candidatura|apply|vaga|job", estrutura="título da vaga, empresa, candidatar-se, descrição",
                         clicaveis=[C("candidatar-se", r"candidat|apply"), C("salvar vaga", r"salvar|save"), C("entrar", r"entrar|sign in")]),
            "perfil": dict(url=r"/in/", texto=r"conex[oõ]es|experi[eê]ncia|connections|experience", estrutura="capa, foto, nome, título, experiência",
                           clicaveis=[C("conectar/seguir", r"conectar|seguir|connect|follow"), C("entrar", r"entrar|sign in")])}),
    "pinterest": dict(nome="Pinterest", generico="rede_social", dominios=["pinterest.com", "pinimg.com", "br.pinterest.com"],
        codigo=[r"pinimg", r"pinterest"],
        visual=dict(cores=["#E60023", "#FFFFFF"], logo="P branco no círculo vermelho", menu="busca grande no topo, grade em colunas (mosaico)"),
        paginas={
            "ideias": dict(url=r"/ideas|/search|pinterest\.com(\.br)?/?$|br\.pinterest\.com/?$", texto=r"ideias|explorar|pins?\b", estrutura="mosaico de imagens",
                           clicaveis=[BUSCA, C("pin (imagem)", r"/pin/"), C("entrar", r"entrar|log in"), C("cadastrar", r"cadastr|sign up")]),
            "pin": dict(url=r"/pin/\d+", texto=r"salvar|coment|save", estrutura="imagem grande à esquerda, salvar e detalhes à direita",
                        clicaveis=[C("salvar", r"salvar|save"), C("compartilhar", r"compartilh|share", True), C("mais pins", r"/pin/")])}),
    # (27/11 22:23, doug) WhatsApp Web e Telegram Web = MENSAGEIROS (função: conversar), não rede social
    "whatsapp_web": dict(nome="WhatsApp Web", generico="mensageiro", dominios=["web.whatsapp.com", "whatsapp.com", "whatsapp.net"],
        codigo=[r"whatsapp"],
        visual=dict(cores=["#25D366", "#00A884", "#F0F2F5"], logo="telefone no balão verde", menu="lista de conversas à esquerda, conversa à direita"),
        paginas={
            "entrar_qr": dict(url=r"web\.whatsapp\.com", texto=r"qr|escaneie|celular|whatsapp web|use o whatsapp", estrutura="QR code e passos para entrar",
                              clicaveis=[C("entrar com número", r"n[uú]mero|phone|telefone|link with"), C("baixar app", r"baixar|download")]),
            "conversa": dict(url=r"web\.whatsapp\.com", texto=r"digite uma mensagem|type a message", estrutura="lista de conversas, conversa, caixa de texto",
                             clicaveis=[C("caixa de mensagem", r"mensagem|message"), C("enviar (ícone)", r"enviar|send", True), C("anexar (clipe)", r"anexar|attach", True), C("emoji", r"emoji", True)], ao_vivo=False)}),
    "telegram_web": dict(nome="Telegram Web", generico="mensageiro", dominios=["web.telegram.org", "telegram.org", "t.me"],
        codigo=[r"telegram"],
        visual=dict(cores=["#2AABEE", "#229ED9", "#FFFFFF"], logo="avião de papel branco no círculo azul", menu="lista à esquerda, conversa à direita"),
        paginas={
            "entrar_qr": dict(url=r"web\.telegram\.org", texto=r"qr|log in|telefone|phone|entrar", estrutura="QR code ou número",
                              clicaveis=[C("entrar com número", r"n[uú]mero|phone|telefone|log in by phone")]),
            "conversa": dict(url=r"web\.telegram\.org", texto=r"mensagem|message", estrutura="lista, conversa, caixa de texto",
                             clicaveis=[C("caixa de mensagem", r"mensagem|message"), C("enviar", r"enviar|send", True)], ao_vivo=False)}),
    # ------------------------------------------------------------ GOOGLE E CHATBOTS (tipo genérico: busca/serviço, chatbot)
    "google": dict(nome="Google", generico="busca", dominios=["google.com", "google.com.br", "gstatic.com"],
        codigo=[r"gstatic", r"google", r"name=\"?q\"?"],
        visual=dict(cores=["#4285F4", "#EA4335", "#FBBC05", "#34A853"], logo="Google colorido", menu="logo no meio, caixa de busca, dois botões; apps no canto"),
        paginas={
            "busca": dict(url=r"google\.com(\.br)?/?($|\?(?!.*q=)|webhp)", texto=r"pesquisa google|estou com sorte|google search", estrutura="logo, caixa de busca, 2 botões",
                          clicaveis=[C("caixa de busca", r"pesquis|search|q\b"), C("pesquisa google", r"pesquisa google|google search"), C("estou com sorte", r"sorte|lucky"),
                                     C("apps (9 pontos)", r"apps|aplicativos|google apps", True), C("entrar", r"fazer login|sign in")]),
            "resultados": dict(url=r"/search\?", texto=r"resultados|todas|imagens|not[ií]cias|all|images", estrutura="busca no topo, abas, lista de resultados",
                               clicaveis=[C("caixa de busca", r"pesquis|search"), C("abas (Imagens, Notícias...)", r"imagens|not[ií]cias|v[ií]deos|images|news"), C("resultado (link)", r"^https?://(?!.*google)")]),
            # (27/11 22:23) a busca é a função do Google; Maps, Gmail, Drive e login são páginas com outra função (tipo_pagina)
            "maps": dict(url=r"google\.com(\.br)?/maps|maps\.google", texto=r"pesquise no google maps|rotas|directions", estrutura="mapa inteiro, busca no canto, botões de zoom", tipo_pagina="mapa",
                         clicaveis=[C("busca do mapa", r"pesquis|search"), C("rotas", r"rotas|directions"), C("zoom +/-", r"aumentar|diminuir|zoom", True), C("camadas", r"camadas|layers", True)]),
            "gmail": dict(url=r"mail\.google\.com|gmail", texto=r"escrever|caixa de entrada|compose|inbox", estrutura="menu à esquerda (Escrever), lista de e-mails", tipo_pagina="email",
                          clicaveis=[C("escrever", r"escrever|compose"), C("caixa de entrada", r"entrada|inbox")], ao_vivo=False),
            "drive": dict(url=r"drive\.google\.com", texto=r"meu drive|novo|my drive", estrutura="menu à esquerda (Novo), grade de arquivos", tipo_pagina="arquivos",
                          clicaveis=[C("novo", r"novo|new"), C("meu drive", r"meu drive|my drive")], ao_vivo=False),
            "login": dict(url=r"accounts\.google\.com", texto=r"fazer login|e-mail ou telefone|sign in|email or phone", estrutura="cartão central: logo, campo, Próxima", tipo_pagina="login",
                          clicaveis=[CAMPO_EMAIL, C("próxima", r"pr[oó]xima|next"), C("criar conta", r"criar conta|create account"), C("esqueceu", r"esqueceu|forgot")])}),
    "chatgpt": dict(nome="ChatGPT", generico="chatbot", dominios=["chatgpt.com", "chat.openai.com", "openai.com"],
        codigo=[r"openai", r"chatgpt", r"prompt-textarea"],
        visual=dict(cores=["#FFFFFF", "#212121", "#000000"], logo="nó/flor da OpenAI", menu="histórico à esquerda, caixa de conversa embaixo no meio"),
        paginas={"conversa": dict(url=r"chatgpt\.com|chat\.openai", texto=r"pergunte|ask anything|como posso ajudar|what can i help|mensagem", estrutura="histórico (lateral), mensagens, caixa de texto com enviar",
                                  clicaveis=[C("caixa de conversa", r"pergunte|ask|mensagem|message|prompt"), C("enviar (seta)", r"enviar|send", True), C("anexar (+)", r"anexar|attach|upload|\+", True),
                                             C("entrar", r"entrar|log in"), C("cadastrar", r"cadastr|sign up"), C("nova conversa / histórico", r"nova conversa|new chat|hist[oó]rico|sidebar|barra lateral", True)])}),
    "gemini": dict(nome="Gemini", generico="chatbot", dominios=["gemini.google.com", "bard.google.com"],
        codigo=[r"gemini", r"bard"],
        visual=dict(cores=["#4285F4", "#9B72CB", "#FFFFFF"], logo="estrela de 4 pontas em degradê", menu="menu à esquerda, caixa 'Pergunte ao Gemini' embaixo"),
        paginas={"conversa": dict(url=r"gemini\.google\.com", texto=r"pergunte ao gemini|ask gemini|gemini|ol[aá]", estrutura="menu, saudação, caixa de conversa",
                                  clicaveis=[C("caixa de conversa", r"pergunte|ask|insira|enter a prompt|prompt"), C("enviar", r"enviar|send", True), C("entrar", r"fazer login|sign in|entrar"), C("menu", r"menu|principal", True)])}),
    "claude_ai": dict(nome="Claude", generico="chatbot", dominios=["claude.ai", "anthropic.com"],
        codigo=[r"claude", r"anthropic"],
        visual=dict(cores=["#D97757", "#F5F4ED", "#1F1E1D"], logo="asterisco laranja", menu="histórico à esquerda, caixa de conversa no meio"),
        paginas={"conversa": dict(url=r"claude\.ai", texto=r"claude|como posso ajudar|how can i help|continue with|continuar com", estrutura="(sem login: tela de entrada) caixa de conversa e histórico",
                                  clicaveis=[C("continuar com Google", r"google"), C("campo e-mail", r"e-?mail"), C("continuar", r"continu"), C("caixa de conversa", r"mensagem|message|reply|ajudar")])}),
    "copilot": dict(nome="Copilot", generico="chatbot", dominios=["copilot.microsoft.com", "bing.com/chat"],
        codigo=[r"copilot", r"microsoft"],
        visual=dict(cores=["#FFFFFF", "#F7F5F2"], logo="logo colorido do Copilot", menu="caixa de mensagem no meio, sugestões"),
        paginas={"conversa": dict(url=r"copilot\.microsoft\.com", texto=r"mensagem|message copilot|copilot|ol[aá]", estrutura="saudação, sugestões, caixa de conversa",
                                  clicaveis=[C("caixa de conversa", r"mensagem|message|pergunt|ask"), C("enviar/voz", r"enviar|send|voz|voice|microfone|microphone", True), C("entrar", r"entrar|sign in")])}),
    # ------------------------------------------------------------ OUTROS COMUNS
    "booking": dict(nome="Booking.com", generico="viagens", dominios=["booking.com", "bstatic.com"],
        codigo=[r"bstatic", r"booking"], visual=dict(cores=["#003580", "#006CE4", "#FEBB02"], logo="Booking.com (azul)", menu="faixa azul com abas, caixa de busca amarela"),
        paginas={"inicio": dict(url=r"booking\.com/?($|index|\?)", texto=r"pesquisar|destino|check-in|para onde", estrutura="faixa azul, caixa de busca (destino, datas, pessoas)",
                                clicaveis=[C("destino", r"para onde|destino|where"), C("datas", r"check-?in|data|date"), C("pessoas", r"adulto|h[oó]spede|guest|crian"), C("pesquisar", r"pesquisar|search"), CONTA]),
                 "resultados": dict(url=r"searchresults", texto=r"propriedades|filtr|ordenar", estrutura="filtros à esquerda, lista de hotéis",
                                    clicaveis=[C("filtros", r"filtr|ordenar|pre[cç]o"), C("ver disponibilidade", r"disponibilidade|availability"), C("hotel (cartão)", r"/hotel/")])}),
    "airbnb": dict(nome="Airbnb", generico="viagens", dominios=["airbnb.com", "airbnb.com.br", "muscache.com"],
        codigo=[r"muscache", r"airbnb"], visual=dict(cores=["#FF385C", "#FFFFFF"], logo="símbolo 'bélo' rosa", menu="busca em pílula no topo, categorias em ícones"),
        paginas={"inicio": dict(url=r"airbnb\.com(\.br)?/?($|\?|homes)", texto=r"onde|check-in|h[oó]spedes|where|experi", estrutura="busca em pílula, categorias em ícones, grade de casas",
                                clicaveis=[C("onde/destino", r"onde|where|destino"), C("datas", r"check|data|date"), C("hóspedes", r"h[oó]spede|guest"), C("buscar (lupa)", r"buscar|search", True), C("acomodação (cartão)", r"/rooms/"), FAVORITO]),
                 "acomodacao": dict(url=r"/rooms/", texto=r"reservar|h[oó]spedes|comodidades|reserve", estrutura="fotos em mosaico, detalhes, caixa de reserva à direita",
                                    clicaveis=[C("reservar", r"reservar|reserve|verificar disponibilidade"), C("mostrar fotos", r"fotos|photos"), C("compartilhar", r"compartilh|share"), FAVORITO])}),
    "decolar": dict(nome="Decolar", generico="viagens", dominios=["decolar.com", "despegar.com"],
        codigo=[r"decolar", r"despegar"], visual=dict(cores=["#4300D2", "#FFFFFF", "#FA0050"], logo="decolar (roxo)", menu="abas de produto (passagens, hotéis, pacotes) e busca"),
        paginas={"inicio": dict(url=r"decolar\.com/?($|\?)", texto=r"passagens|hot[eé]is|pacotes|buscar", estrutura="abas, caixa de busca, ofertas",
                                clicaveis=[C("abas (passagens/hotéis/pacotes)", r"passagens|hot[eé]is|pacotes|voos"), C("origem/destino", r"origem|destino|para onde"), C("buscar", r"buscar|pesquisar"), CONTA]),
                 "hoteis": dict(url=r"/hoteis|/hotels", texto=r"hot[eé]is|buscar|destino", estrutura="busca de hotéis e ofertas",
                                clicaveis=[C("destino", r"destino|para onde"), C("buscar", r"buscar|pesquisar"), C("datas", r"data|entrada|sa[ií]da")])}),
    "ifood": dict(nome="iFood", generico="restaurante", dominios=["ifood.com.br"],
        codigo=[r"ifood", r"static-images\.ifood"], visual=dict(cores=["#EA1D2C", "#FFFFFF"], logo="ifood (vermelho)", menu="endereço e busca no topo, categorias em ícones"),
        paginas={"inicio": dict(url=r"ifood\.com\.br/?($|\?|inicio)", texto=r"restaurantes|mercado|endere[cç]o|entrar|pe[cç]a", estrutura="endereço, busca, restaurantes, categorias",
                                clicaveis=[C("endereço", r"endere[cç]o|cep|localiza"), BUSCA, C("entrar", r"entrar"), C("restaurante (cartão)", r"/delivery/")]),
                 "restaurante": dict(url=r"/delivery/", texto=r"card[aá]pio|adicionar|sacola|entrega", estrutura="capa, dados do restaurante, cardápio em seções, sacola",
                                     clicaveis=[C("item do cardápio", r"adicionar|r\$"), C("sacola", r"sacola"), C("busca no cardápio", r"busca|pesquis")])}),
    # (27/11 22:23) streaming = plataforma de vídeo (função: assistir vídeo); antes era um tipo "streaming" que não existia na base
    "netflix": dict(nome="Netflix", generico="plataforma_video", dominios=["netflix.com", "nflxext.com", "nflximg.net"],
        codigo=[r"nflx", r"netflix"], visual=dict(cores=["#E50914", "#000000"], logo="NETFLIX vermelho", menu="logo à esquerda, idioma e Entrar à direita, foto de fundo escura"),
        paginas={"inicio": dict(url=r"netflix\.com/[a-z\-]*/?($|\?)", texto=r"filmes, s[eé]ries|assine|entrar|vamos l[aá]|get started", estrutura="hero escuro, campo de e-mail e 'Vamos lá', perguntas frequentes",
                                clicaveis=[C("entrar", r"entrar|sign in"), C("campo e-mail", r"e-?mail"), C("vamos lá/assinar", r"vamos l|get started|assine|come[cç]"), C("idioma", r"idioma|language|portugu"), C("perguntas (acordeão)", r"\?$|o que [eé]|quanto custa")]),
                 "login": dict(url=r"/login", texto=r"entrar|senha|password", estrutura="cartão escuro de login", tipo_pagina="login",
                               clicaveis=[CAMPO_EMAIL, CAMPO_SENHA, LOGIN_BOTAO])}),
    "banco": dict(nome="banco/fintech (página pública)", generico="servico", dominios=["nubank.com.br", "bancointer.com.br", "inter.co", "itau.com.br", "bb.com.br", "c6bank.com.br", "picpay.com"],
        codigo=[r"nubank|inter|itau|bancodobrasil|c6|picpay"], visual=dict(cores=["#820AD1", "#FF7A00", "#EC7000", "#FCFC30"], logo="(do banco)", menu="menu em linha, 'Abrir conta' em destaque"),
        paginas={"inicio": dict(url=r"/?($|\?)", texto=r"abr(a|ir) (sua )?conta|cart[aã]o|empr[eé]stimo|conta digital|pix", estrutura="hero com 'abrir conta', produtos, app",
                                clicaveis=[C("abrir conta", r"abr(a|ir)|pe[cç]a|baixe|quero"), C("acessar/entrar", r"acess|entrar|login"), MENU, C("produtos", r"cart[aã]o|conta|empr[eé]st|investi")])}),
    "noticias": dict(nome="portal de notícias (G1, UOL)", generico="blog", dominios=["g1.globo.com", "globo.com", "uol.com.br"],
        codigo=[r"globo|uol|glbimg"], visual=dict(cores=["#C4170C", "#1E1E1E", "#F7BE00"], logo="g1 vermelho / UOL amarelo", menu="cabeçalho com menu de seções e busca"),
        paginas={"capa": dict(url=r"(g1\.globo\.com|uol\.com\.br)/?($|\?)", texto=r"not[ií]cias|[uú]ltimas|economia|pol[ií]tica|esportes", estrutura="manchetes com foto, lista de notícias, seções",
                              clicaveis=[C("manchete (link)", r"https?://.*(g1|uol).*/"), C("menu de seções", r"menu|se[cç][oõ]es", True), BUSCA]),
                 "materia": dict(url=r"/noticia/|/\d{4}/\d{2}/\d{2}/|\.ghtml|\.htm", texto=r"publicad|atualizad|compartilh", estrutura="título, autor/data, texto longo, relacionadas",
                                 clicaveis=[C("compartilhar", r"compartilh|whatsapp|facebook|twitter|share", True), C("relacionadas", r"https?://")])}),
    "wikipedia": dict(nome="Wikipedia", generico="blog", dominios=["wikipedia.org", "wikimedia.org"],
        codigo=[r"wikipedia|mw-|wikimedia"], visual=dict(cores=["#FFFFFF", "#3366CC", "#202122"], logo="globo de quebra-cabeça", menu="menu à esquerda, abas Artigo/Discussão, busca no topo"),
        paginas={"artigo": dict(url=r"/wiki/", texto=r"origem: wikip|editar|ver hist[oó]rico|refer[eê]ncias", estrutura="título, índice, texto longo com links azuis, caixa de informações",
                                clicaveis=[BUSCA, C("links do texto", r"/wiki/"), C("editar", r"editar|edit"), C("idiomas", r"idiomas|languages"), C("índice", r"in[ií]cio|conte[uú]do|toc")])}),
    "wordpress": dict(nome="WordPress/blog padrão", generico="blog", dominios=["wordpress.com", "wordpress.org", "wp.com"],
        codigo=[r"wp-content", r"wp-includes", r"wp-json", r"generator\"? content=\"?WordPress"],
        visual=dict(cores=[], logo="(do blog)", menu="cabeçalho com título do blog e menu, posts com título/data/resumo"),
        paginas={"blog": dict(url=r"/(blog|news)?/?$|/\d{4}/\d{2}/", texto=r"leia mais|read more|publicado|posted|categorias|coment", estrutura="lista de posts, barra lateral",
                              clicaveis=[C("título do post (link)", r"/\d{4}/\d{2}/|/blog/|/news/"), MENU, BUSCA, C("leia mais", r"leia mais|read more|continue")])}),
    "linktree": dict(nome="Linktree/link na bio", generico="linkbio", dominios=["linktr.ee", "linktree.com", "beacons.ai"],
        codigo=[r"linktree|linktr\.ee"], visual=dict(cores=["#43E660", "#254F1A"], logo="asterisco verde do Linktree", menu="avatar, nome, lista vertical de botões"),
        paginas={"perfil": dict(url=r"linktr\.ee/[^/]+", texto=r"linktree|join|cookie", estrutura="avatar, nome, botões grandes empilhados, ícones de redes",
                                clicaveis=[C("botão de link", r"https?://(?!.*linktr)"), C("redes (ícones)", r"instagram|tiktok|youtube|twitter|facebook", True), C("compartilhar", r"compartilh|share", True)])}),
    "login_generico": dict(nome="página de login genérica", generico="login", dominios=["login.", "accounts.", "auth.", "signin."],
        codigo=[r"type=\"?password", r"autocomplete=\"?(current-password|username)"], visual=dict(cores=[], logo="(do serviço)", menu="cartão central com logo, campos e botão"),
        paginas={"login": dict(url=r"login|signin|sign-in|entrar|accounts|auth", texto=r"senha|password|entrar|sign in|e-?mail", estrutura="logo, campo usuário/e-mail, senha, entrar, esqueci, criar conta",
                               clicaveis=[CAMPO_EMAIL, CAMPO_SENHA, LOGIN_BOTAO, C("esqueci a senha", r"esquec|forgot"), C("criar conta", r"criar|cadastr|sign up|create")])}),
}


# o NOME/MARCA como aparece escrito na tela (rodapé "© 2026 ...", títulos, botões "Entrar no ..."): o que um leitor de imagem
# (OCR) também vê. Ajustado com o teste ao vivo de 27/11.
MARCAS = {
    "mercado_livre": [r"mercado ?livre", r"mercado ?pago"], "amazon": [r"amazon", r"prime video", r"kindle"], "magalu": [r"magalu", r"magazine luiza"],
    "aliexpress": [r"aliexpress", r"choice"], "shein": [r"shein"], "shopee": [r"shopee"], "olx": [r"\bolx\b"],
    "shopify": [r"shopify", r"shop pay"], "nuvemshop": [r"nuvemshop", r"tiendanube"],
    "facebook": [r"facebook", r"meta ©|© ?\d{4} meta|meta platforms"], "instagram": [r"instagram"], "tiktok": [r"tiktok"],
    "youtube": [r"youtube"], "x_twitter": [r"\bx corp|termos de servi[cç]o.*\bx\b|novidades do x|o que est[aá] acontecendo|happening now|twitter"],
    "linkedin": [r"linkedin"], "pinterest": [r"pinterest"], "whatsapp_web": [r"whatsapp"], "telegram_web": [r"telegram"],
    "google": [r"google"], "chatgpt": [r"chatgpt", r"openai"], "gemini": [r"gemini"], "claude_ai": [r"claude", r"anthropic"],
    "copilot": [r"copilot"], "booking": [r"booking\.com|genius"], "airbnb": [r"airbnb"], "decolar": [r"decolar"], "ifood": [r"ifood"],
    "netflix": [r"netflix"], "banco": [r"nubank|banco inter|\binter\b.*conta|ita[uú]|banco do brasil|c6 bank|picpay"],
    "noticias": [r"\bg1\b|globo\.com|\buol\b"], "wikipedia": [r"wikip[eé]dia", r"wikimedia"], "wordpress": [r"wordpress"],
    "linktree": [r"linktree"], "login_generico": [r"esqueceu (a|sua) senha|forgot (your )?password|keep me signed in|manter conectado"],
}


# (27/11 22:23) casos com duas funções fortes: NÃO mudados sozinhos; ficam como estão até o doug decidir.
DUVIDAS_TIPO = {
    "tiktok": dict(hoje="rede_social", alternativa="plataforma_video",
                   rede_social="a pessoa segue, é seguida, comenta e manda mensagem; o feed 'Seguindo' é de quem você segue",
                   plataforma_video="a função principal é assistir vídeo curto, um atrás do outro; dá para usar sem seguir ninguém (Para você)"),
    "pinterest": dict(hoje="rede_social", alternativa="rede_imagens (galeria/busca de ideias por imagem)",
                      rede_social="tem perfil, seguidores, seguir e comentários nos pins",
                      rede_imagens="a função principal é procurar e salvar IDEIAS em imagens (mosaico, pastas); quase ninguém usa para conversar"),
    "linkedin": dict(hoje="rede_social", alternativa="rede_profissional (vagas e currículo)",
                     rede_social="é uma rede: conexões, seguir, feed de publicações, curtir e comentar",
                     rede_profissional="a função que mais traz gente é emprego: vagas, candidatar-se, perfil como currículo"),
}


def tipo_da_pagina(plataforma, pagina=None):
    """Tipo pela FUNÇÃO da página: o tipo_pagina da página (Messenger = conversa, Marketplace = loja, login...) ou, se ela
    não tiver um próprio, o tipo genérico da plataforma."""
    P = PLATAFORMAS.get(plataforma) or {}
    pg = (P.get("paginas") or {}).get(pagina) or {}
    return pg.get("tipo_pagina") or P.get("generico")


def _neutra(c):
    """Cor neutra (branco, preto, cinza) não diz qual é a plataforma: quase todas usam."""
    return max(c) - min(c) < 28


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def reconhecer(url="", html="", texto="", cores=None, com_endereco=True, com_codigo=True):
    """Fórmula de reconhecimento: pontos por plataforma = endereço (6) + sinais de código (1,5 cada, até 6) + nome/logo no
    texto (2) + cores do cabeçalho (1 por cor parecida, até 3). Depois, a página: url (3) + texto (2) de cada página.
    com_endereco/com_codigo=False simulam o caminho só pela IMAGEM (o que se vê: texto e cores)."""
    import unicodedata
    u, h = (url or "").lower(), (html or "")[:3_000_000]
    t = "".join(ch for ch in unicodedata.normalize("NFD", (texto or "").lower()) if unicodedata.category(ch) != "Mn")
    host = re.sub(r"^https?://", "", u).split("/")[0]
    pts = {}
    for k, p in PLATAFORMAS.items():
        s = 0.0
        if com_endereco and u:
            ds = [d for d in p["dominios"] if d in host or (("/" in d) and d in u)]
            if ds:      # (ajuste do teste ao vivo) o domínio mais específico ganha: gemini.google.com vence google.com
                s += 6 + 0.1 * max(len(d) for d in ds)
        if com_codigo and h:
            s += min(6.0, 1.5 * sum(1 for rx in p["codigo"] if re.search(rx, h, re.I)))
        # marca escrita na tela (o que se lê na imagem): 1,5 por vez, até 6. (ajuste do teste ao vivo: uma loja cita
        # "Instagram" 1 ou 2 vezes no rodapé; a própria marca aparece muitas vezes)
        n_m = sum(len(re.findall(rx, t)) for rx in MARCAS.get(k, []))
        if n_m:
            s += min(6.0, 1.5 * n_m)
        # cores típicas: só as que NÃO são neutras (branco/preto/cinza quase todo site tem)
        if cores and p["visual"].get("cores"):
            s += min(3.0, 1.5 * sum(1 for c in p["visual"]["cores"] if not _neutra(_hex(c)) and any(_dist(_hex(c), cc) < 38 for cc in cores if not _neutra(cc))))
        pts[k] = s
    ordem = sorted(pts.items(), key=lambda kv: -kv[1])
    plat, sp = ordem[0]
    if sp < 3:
        return dict(plataforma=None, pagina=None, pontos=dict(ordem[:3]))
    P = PLATAFORMAS[plat]
    pp = {}
    for nome, pg in P["paginas"].items():
        s = 0.0
        if com_endereco and u and re.search(pg["url"], u, re.I):
            s += 3
        if re.search(pg["texto"], t, re.I):
            s += 2
        pp[nome] = s
    pag = max(pp.items(), key=lambda kv: kv[1])[0] if pp else None
    return dict(plataforma=plat, pagina=pag, pontos=dict(ordem[:3]), pontos_pagina=pp,
                generico=P.get("generico"), tipo_pagina=tipo_da_pagina(plat, pag))   # (27/11 22:23) o tipo pela função


def icones_do_html(html):
    """Botões só com ícone costumam ter o nome DENTRO do desenho (<svg aria-label="Comentar">) e não no botão: cada um vira
    um clicável de ícone (aprendido no teste ao vivo de 27/11: Instagram, X, TikTok)."""
    out = []
    for m in re.finditer(r"<svg[^>]*?aria-label=\"([^\"]{2,60})\"", html or "", re.I):
        out.append(dict(texto="", aria=m.group(1), icone=True))
    for m in re.finditer(r"<title>([^<]{2,40})</title>\s*<path", html or "", re.I):
        out.append(dict(texto="", aria=m.group(1), icone=True))
    return out


def achar_clicaveis(plataforma, pagina, clicaveis, html=""):
    """Confere os clicáveis principais esperados da página na lista de clicáveis lidos (texto, aria, title, placeholder,
    href) e nos ícones com nome dentro do desenho. Devolve [(nome, achou, quantos, é_icone)]."""
    P = PLATAFORMAS.get(plataforma) or {}
    pg = (P.get("paginas") or {}).get(pagina) or {}
    clicaveis = list(clicaveis) + icones_do_html(html)
    out = []
    for nome, rx, icone in pg.get("clicaveis") or []:
        n = 0
        for c in clicaveis:
            alvo = " | ".join(str(c.get(k) or "") for k in ("texto", "aria", "title", "placeholder", "href", "name", "testid"))
            if re.search(rx, alvo, re.I):
                n += 1
        out.append((nome, n > 0, n, icone))
    return out
