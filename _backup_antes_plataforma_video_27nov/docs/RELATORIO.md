# CIS: marcação no lugar certo, scanner do site, tipos de site, base de fábrica e aprendizado com as suas anotações (27/11/2026)

Feito pelo Claude, a pedido do doug (feedbacks de 27/11 às 00:41, 00:45, 00:47 e 09:22).
**Página com todos os prints, antes e depois:** `C:\Users\Douglas\Downloads\Feedbacks\01 - CIS (460 sites)\PROVA_MARCACAO_27NOV.html`
(as imagens estão na subpasta `prints_27nov` ao lado dela).

## 1. A marcação deslocada e a parte de baixo que não deixava marcar

**Causa (a mesma para os dois problemas).** Na tela de aval, a altura da camada das marcações azuis e da área de marcar era
copiada da imagem **uma vez só**, quando a imagem terminava de carregar. Se a janela mudava depois (maximizar, zoom do
navegador, a barra de rolagem aparecer ou sumir), a imagem mudava de tamanho e as camadas não:
- janela maior: a imagem cresce e as marcações ficam encolhidas para **cima** (perto do topo quase nada, no fim da imagem até
  863 px acima do botão). A parte de baixo fica **fora** da área de marcar, então ali não dava para marcar;
- ao reabrir a página, a cópia era refeita no tamanho novo, e por isso "consertava sozinho".

As outras hipóteses foram conferidas e não eram a causa: o tamanho da imagem guardada é igual ao da imagem analisada nos 444
sites que têm análise (as coordenadas são frações 0 a 1 da imagem certa); não há corte nem outra escala; o cabeçalho e a
rolagem não entram na conta. O site da direita não tem esse problema porque ele é um iframe que se ajusta sozinho.

**Conserto** (`E:\PROJETOS\CIS\CIS_TESTE_DESAFIOS\saidas\_aval\index.html`; cópia antes: `index.html.antes_marcacao_27nov`):
a imagem, as marcações e a área de marcar agora ficam dentro do mesmo quadro, que tem sempre o tamanho da imagem. O navegador
mantém isso sozinho. Não há mais nada copiado. Vale para os 460 e para os próximos, porque a tela é a mesma.
Também consertei: em janela baixa (1100 x 700) a parte de baixo da tela crescia e espremia a imagem até ela sumir. Agora a
imagem tem sempre pelo menos 260 px de altura, e a parte de baixo rola dentro dela mesma.

**As suas marcações já gravadas estão certas.** Desenhei as 3 do item 1 (00:47) na imagem original, e elas caem em cima do
Watch Demo, do cartão do gráfico e do botão LANDING PAGE (o print está na página). Só 3 das 143 caixas passam um pouco da
borda da imagem, por terem sido arrastadas até a borda. Nada precisou ser corrigido.

**Prova** (Edge sem janela, 10 sites: 1, 2, 12, 17, 26, 50, 63, 300, 400 e 450; em cada um medi todas as marcações e arrastei
uma caixa nos últimos 30 px da imagem):

| cenário | erro antes | marca embaixo antes | erro depois | marca embaixo depois |
| --- | --- | --- | --- | --- |
| abre em 1280 e a janela cresce para 1920 | 56 a 863 px (9 de 10 sites) | 1 de 10 | 0 px em todos | 10 de 10 |
| abre em 1920 e a janela diminui para 1100 | 71 a 1105 px (10 de 10) | 0 de 10 | 0 px em todos | 10 de 10 |

## 2. O "x" nas marcações do CIS, a descrição do site e o tipo na tela

- Cada marcação do CIS tem um **x**. Ao clicar, a marcação fica riscada em vermelho ("NÃO") e você pode escrever o porquê, ou
  só apertar Enter (vale "não"). Ao salvar, isso vai no aval e entra no aprendizado: a regra do tipo de site ganha a proibição
  para elementos **parecidos** (mesmo tipo, até 1,5 vez o tamanho). No teste, um x numa nuvem de um site "arte" fez sair
  outras 6 nuvens parecidas. Clicar de novo no x desfaz. Testado nas 20 aberturas da prova (nada foi salvo no seu aval).
- O campo **"descrição do site"** é opcional ("site de viagens", "site simples"...). Ele corrige o tipo. Se a descrição não
  bater com nenhum tipo, o CIS cria um **tipo novo** com esse nome.
- Embaixo da anotação aparece o tipo que o CIS achou, a certeza, a regra do tipo e quantos efeitos o scanner tiraria
  (pontilhado amarelo). Os clicáveis que a base de fábrica reconheceu aparecem em verde tracejado ("sugestão").
- Servidor: `aval_cis.py` (cópia antes: `aval_cis.py.antes_marcacao_27nov`) grava `negativas` e `descricao` no
  `aval_doug.jsonl` (cópia de teste e CIS principal), em `aprendizado\marcas_negativas.jsonl` e no grafo.
- O servidor da porta 8801 foi reiniciado com o código novo (janela minimizada "Tela de aval do CIS (porta 8801)"). Havia
  **dois** servidores abertos na mesma porta (um de 22/11 e um de 27/11 00:30); ficou só um.

## 3. Scanner do site (a sua receita de 6 passos), tipos, regras e receitas

Código: `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site\tipos_site.py` (há cópia igual na cópia de teste). Ele é chamado
como **primeiro passo** de `gerador.gerar_site`, antes de qualquer efeito (cópia antes: `gerador.py.antes_scanner_27nov`).
1. **Olhar** a página: telas de rolagem (no celular a tela é 1:2,1), contagens, tamanhos, palavras-chave, preços, datas,
   esferas de verdade, efeitos grandes.
2. **Fórmula de pontos** por tipo: cada palavra-chave vale até 3, mais os sinais de forma. Mínimo 3. Abaixo dele, o site é
   "simples" se for pequeno, ou "indefinido" se for grande. Certeza = (1º − 2º) / 1º; abaixo de 0,25, a tela pede a descrição.
3. **Regras do tipo**: que famílias de efeito cabem, área mínima do efeito, parecença mínima de um efeito copiado de outra
   tela, se pode efeito em texto, e o orçamento.
4. **Receita com orçamento**, do mais importante ao menos. O passo "respirar" é aplicado de verdade: um zoom lento de 3% em
   10 s, dentro da moldura da imagem principal. É uma cópia do pedaço da imagem, parada no lugar e sem pegar clique, que
   respeita "menos movimento". No item 1 ele pegou a foto da montanha.
5. **Conferir**: nada proibido sobrou, cabe no orçamento, as caixas estão dentro da imagem.
6. **Aprender**: o x, as marcações com nota ("faltou"), a descrição, e tipo novo automático para grupos de 5 ou mais
   "indefinidos" parecidos.
Efeito que **você** pôs à mão nunca é tirado. Para desligar num site: opção `scanner: False`.

**Ajustes que fiz na sua receita, e por quê:** (a) "simples" só vale para página pequena. Páginas grandes sem sinal de
nenhum tipo (77 sites reais do catálogo) não são simples: ficaram "indefinido", com regras sóbrias, e viraram 4 tipos novos
automáticos (`grupo_auto_1` a `4`). Eles ganham nome quando você escrever a descrição. (b) Precisei de um tipo
**"arte/espacial"** para as imagens de esferas, planetas e raios, onde os efeitos são o assunto; sem ele, a regra apagaria o
que você quer. (c) "Esfera" só conta entre 0,15% e 30% da imagem, porque nos sites reais o CIS achava um "círculo" do tamanho
da página. (d) Os tipos que o CIS cria sozinho só disputam com páginas grandes, porque antes eles roubavam o item 1 do "simples".

**Os 460 por tipo** (base de fábrica, sem aprendizado): arte 136 · simples 104 · indefinido 46 · painel/app 43 · loja 38 ·
portfólio 26 · landing 16 · blog 16 · educação 11 · sem análise 7 (réplicas 3D) · jogo 5 · viagens 3 · restaurante 3 ·
serviço 2 · evento 2 · institucional 1 · link-na-bio 1. A tabela com os efeitos antes e depois de cada tipo está na página.

**5 exemplos** de efeito errado que a regra tira (com a imagem marcada na página): nº 1 simples (6 de 6 efeitos copiados de
outra tela: raios minúsculos na montanha e no rodapé); nº 3 loja (11 de 11: setas e trajetórias); nº 22 painel (4 de 4);
nº 76 arte (2 de 10: um "Q" de texto virou efeito "sumir", e um efeito copiado de uma tela só 62% parecida); nº 2 landing
(10 de 10).

## 4. Conhecimento de fábrica (base fixa, separada do que o CIS aprende)

Código: `CIS - Clone Imagem Site\base_fabrica.py`. É a base **fixa**. O que o CIS aprende fica em outros arquivos
(`aprendizado\tipos_site_aprendido.json` e `aprendizado\regras_doug.json`) e só soma por cima.
- **Elementos básicos** (16): link, botão, menu, busca, formulário, carrossel, cartão de produto, preço, selo, rodapé, logotipo,
  redes sociais, aviso de cookies, pop-up, chat flutuante e WhatsApp. Cada um tem a função, como reconhecer pelo HTML e pela
  imagem, e um cuidado. Regra de ouro: link é a **função** (leva a algum lugar ou faz uma ação), não a aparência.
- **Arquétipos** (19): loja, landing, institucional, portfólio, blog, restaurante, hotel/viagem, SaaS com planos, imobiliária,
  educação, saúde, evento, ONG, link-na-bio, simples, painel, jogo e arte. Cada um tem a estrutura, os sinais, os
  elementos-chave e os efeitos que cabem e que não cabem. Há também 6 regras de acessibilidade (não animar texto longo,
  respeitar "menos movimento", poder parar movimento de mais de 5 s, nada piscando, um botão principal só).
- **Regras de reconhecer clicável na imagem** (6): verbo de ação, texto em caixa, menu no topo, rótulo de campo, cartões
  repetidos e links do rodapé.

## 5. As suas anotações como base do aprendizado

**Onde estavam:** no CIS, em `E:\PROJETOS\CIS\CIS_TESTE_DESAFIOS\aprendizado\aval_doug.jsonl` e
`CIS - Clone Imagem Site\aprendizado\aval_doug.jsonl`, e na sua cópia `Downloads\CIS_aval_doug_2026-11-27_03-31.json`.
Nada estava só no navegador, e nada foi apagado. São **32 sites, com 143 caixas**: 85 de botão que faltou (contando as sem
nota), 29 de área, cartão ou palavras clicáveis, 18 de campo, formulário ou lista, e 11 de "faltou efeito/leve movimento".
Ainda não havia nenhum x nem descrição (eles chegaram hoje). O quadro de cada site está na página.

**Prova honesta** (aprendi com 22 sites; 10 ficaram separados: 3, 6, 9, 12, 15, 18, 21, 24, 27 e 30):

| | suas caixas de clicável nos separados | o CIS acertou |
| --- | --- | --- |
| CIS de ontem | 42 | 0 |
| base de fábrica, sem aprender | 42 | 8 (19%) |
| base + aprendido nos 22 | 42 | 8 (19%) |

Nos 32 sites, a base sozinha acerta 26 de 132. A regra "menu no topo" acerta 31 das 37 sugestões. Nenhuma regra caiu abaixo do
mínimo de acerto, então o aprendizado deixou todas ligadas, e por isso o número no teste não mudou.
**Efeitos:** onde você pediu um "leve movimento", a base sozinha pôs no lugar 0 de 5 nos separados; com o aprendido, **2 de 5**.
Onde você escreveu que os efeitos eram extras ou desnecessários (nº 4 e nº 11), o scanner tira **8 de 8** e **6 de 6**.
**O que ainda falta (limite real):** a maior parte dos botões que você marcou não tem texto que o CIS tenha lido: são ícones
(coração, lupa, carrinho), botões fantasma, setas e campos vazios. Para esses é preciso um detector de botão pela imagem
(forma e cor), que é o trabalho da bancada de clique (`revisar_analise.py`). Não mexi nele.

**Aplicado aos 460:** as marcações dos 460 foram recalculadas (`saidas\_aval\det\*.json`; cópia antes:
`BANCADA_AVAL_MARCACAO\det_antes_27nov.zip`). Elas agora trazem o tipo, o que a regra tiraria e os clicáveis sugeridos. O
gerador aplica o scanner, os clicáveis da base e a receita toda vez que gerar um site. **Não gerei de novo os 460 sites**
no lugar: você está avaliando a versão atual e o seu aval ficaria valendo para um site trocado por baixo. Testei a geração em
cópias (nº 1, 2, 3, 22, 26 e 76): os efeitos errados saem, o "respirar" entra no nº 1 e os clicáveis da base entram (6 no nº 26).
Os prints de **10 sites que você não anotou** (44, 77, 225, 256, 429, 107, 39, 244, 36 e 210, um de cada tipo), antes e
depois, estão na página.
**Grafo do CIS** (`E:\NERAEL_GEP\cis.gep.sqlite`): 151 episódios novos com origem douglas_feedback (cada anotação, cada
"faltou" e a precisão de cada regra). Só foi acrescentado; nada foi apagado.

## 6. Erro antigo achado e consertado no gerador

Desde 23/11, o JavaScript do carrossel tinha dois `%` dentro de um texto que o Python formata com `%`. Na geração dava "not
enough arguments for format string", e **nenhuma ação de clique** (ampliar foto, link, opção, carrossel) entrava nos sites
gerados. Isso pode explicar parte dos "botão não funciona". Conferi com o gerador antigo: o erro já existia. Consertei
trocando por `%%`. Depois do conserto, as ações entram (`cis-lightbox` no HTML dos nº 1, 3, 22 e 26).

## 7. Receitas no formato do Triângulo

- `E:\PROJETOS\RIP - replica imagem programas\OFICINA_FORJA\receitas_gerais.py`: duas regras novas em `REGRAS`
  (`marcacao_deslocada` e `efeito_sem_scanner`), mais o passo a passo em `RECEITAS_INTERFACE` (quando usar, como reconhecer,
  passos e prova). Cópia antes: `.antes_marcacao_27nov`. O arquivo compila e carrega (17 regras).
- `FORJA\TRIANGULO_V1\REGRAS_GERAIS.md`: duas linhas na tabela e a seção "Regras de interface". Cópia antes: `.antes_marcacao_27nov`.
- O Triângulo estava rodando `triangulo_desenvolver_prova_26nov`. O pedido de CIS dele mexe em `web\marca.js` e
  `novo/passos_marca.py`, que eu não toquei. O `desenvolver.py` dele também não foi tocado.

## Arquivos mexidos (todos com cópia antes)
`CIS_TESTE_DESAFIOS\saidas\_aval\index.html` · `CIS_TESTE_DESAFIOS\aval_cis.py` · `gerador.py` (CIS principal e cópia de
teste) · `receitas_gerais.py` · `REGRAS_GERAIS.md`. Novos: `tipos_site.py` e `base_fabrica.py` (nas duas pastas do CIS),
`aprendizado\tipos_site_aprendido.json`, `aprendizado\regras_doug.json` e `aprendizado\marcas_negativas.jsonl` (este nasce
no primeiro x). Bancada com os scripts de prova: `E:\PROJETOS\CIS\BANCADA_AVAL_MARCACAO`. No C ficaram só o relatório, a
página de prova com os prints (31 MB) e os arquivos do programa; as cópias de teste foram apagadas.

## Resumo
1. Marcação acima do botão e parte de baixo sem marcar: a altura das camadas era copiada uma vez só, e a janela mudava depois. Agora as camadas acompanham a imagem: 0 px de erro em 10 sites e 2 larguras, e marcar embaixo funciona em 20 de 20 (antes 1 de 20).
2. As suas marcações gravadas estão certas; nada precisou ser corrigido.
3. Novo na tela: x com "não" (vira proibição para parecidos), descrição do site, tipo e regra à vista, e clicáveis sugeridos em verde.
4. Scanner do site (a sua receita) é o 1º passo do gerador; os 460 estão em 16 tipos mais 4 tipos novos automáticos; no nº 1 ele tira os 6 efeitos errados e põe o leve movimento.
5. Base de fábrica fixa: 16 elementos, 19 arquétipos e 6 regras de clique; o aprendizado só soma por cima.
6. Com as suas 32 anotações: nos sites separados, os clicáveis acertados passam de 0 para 8 de 42; o leve movimento no lugar, de 0 para 2 de 5; os efeitos que você chamou de desnecessários saem todos. Os ícones sem texto ainda dependem do detector de clique.
7. Erro antigo consertado: desde 23/11 nenhuma ação de clique entrava nos sites gerados.
8. Grafo: 151 episódios do doug; Triângulo: 2 receitas novas; os 460 não foram gerados de novo no lugar (o seu aval está em andamento).


## 8. Sites gerados de novo (decisão do doug, 27/11 10:07)

- **Quais:** os 32 que você já avaliou. São todos os que têm aval ou nota no registro; os avals de 22/11 eram de versões
  antigas que já não estão na lista. Os outros 428 ficaram como estavam.
- **A versão antiga** de cada um, junto com o seu aval, está em `CIS_TESTE_DESAFIOS\saidas\<trabalho>\_antes_27nov\`
  (`index.html`, `assets`, `analise.json` e `aval_antigo.json`). A análise antiga, sem o scanner, foi a base da geração nova.
- **O que mudou no total:** 152 efeitos tirados, 10 leves movimentos postos e 84 clicáveis novos da base de fábrica. A lista,
  site por site, está em `Feedbacks\01 - CIS (460 sites)\REGERADOS_27NOV.html`. O registro é
  `saidas\_aval\regerados_27nov.json`, e o script, `BANCADA_AVAL_MARCACAO\regerar_avaliados.py`. Rodar de novo não refaz
  os sites que já foram regerados.
- **Na tela de aval** esses 32 aparecem:
  - com a bolinha azul e a etiqueta "nova versão 27/11 · aguardando nova avaliação" (com o tipo e o que mudou);
  - com o botão "ver a versão antiga", que troca o site da direita;
  - com o seu aval antigo embaixo;
  - no filtro "nova versão (aguardando)".

  Quando você salvar um aval novo, ele passa a valer.
- **Conferido:** o servidor da porta 8801 foi reiniciado e devolve 32 itens "aguardando". No print do nº 1, a etiqueta e o
  botão aparecem, a versão antiga abre, e a marcação segue com 0 px de erro. Não toquei em `web\marca.js` nem nas telas do
  CIS principal; o combinado com o Triângulo está no `ESTADO.md` do CIS.


## 9. Padrões de plataformas específicas (pedido do doug, 27/11 10:27)

**Onde ficou (base fixa, separada do aprendizado):** `CIS - Clone Imagem Site\base_plataformas.py` (com cópia na pasta
de teste). Ele é carregado por `base_fabrica.py` (`PLATAFORMAS`, `reconhecer_plataforma` e `clicaveis_da_plataforma`).
O aprendizado nunca escreve nele.
- **34 plataformas, 99 páginas típicas.** Cada plataforma é subtipo de um tipo genérico (loja, rede social, busca, chatbot,
  viagens, restaurante, streaming, serviço, blog e link-na-bio). Lojas: Mercado Livre, Amazon, Magalu, AliExpress, Shein,
  Shopee, OLX, Shopify e Nuvemshop. Redes: Facebook, Instagram, TikTok, YouTube, X, LinkedIn, Pinterest, WhatsApp Web e
  Telegram Web. Google: busca, resultados, Maps, Gmail, Drive e login. Chatbots: ChatGPT, Gemini, Claude e Copilot.
  Outros: Booking, Airbnb, Decolar, iFood, Netflix, banco/fintech, G1/UOL, Wikipedia, WordPress, Linktree e login genérico.
- Cada plataforma tem: domínios, sinais no código, sinais visuais (cores do cabeçalho em hex, logotipo, posição do menu), a
  marca como aparece escrita na tela, as páginas (endereço, texto, estrutura típica) e os clicáveis principais de cada
  página, com os **ícones sem texto** marcados (carrinho, coração, lupa, play, curtir, comentar, compartilhar, enviar, 9
  pontos, hambúrguer...). A regra de efeito é a mesma para todas: numa réplica de plataforma conhecida, copiar o
  comportamento dela, sem efeito decorativo.
- **Fórmula de reconhecimento:** domínio (6 pontos, e o mais específico ganha), sinais de código (1,5 cada, até 6), marca
  escrita na tela (1,5 por vez, até 6) e cores típicas que não sejam branco, preto ou cinza (1,5 cada, até 3). A página
  dentro da plataforma: endereço (3) + texto (2).

**Teste ao vivo.** Foram 86 páginas reais, públicas e sem login. Usei o Edge sem janela com um perfil vazio, uma página de
cada vez com pausa (cerca de 1 por minuto), só para estudo. Foram pelo menos 2 páginas por plataforma. As páginas de
produto e de post foram abertas a partir de links reais das páginas de lista. Prints e dados estão em
`E:\PROJETOS\CIS\BANCADA_PLATAFORMAS\paginas` (88 MB, fora do C). A tabela por plataforma e página está em
`Feedbacks\01 - CIS (460 sites)\PLATAFORMAS_TESTE_27NOV.html`.

| | resultado |
| --- | --- |
| páginas que abriram de verdade | 65 de 86 (5 bloqueadas por verificação anti-robô, 9 quase vazias para visitante, 4 pediram login, 3 sem link para seguir) |
| plataforma certa (endereço + código + tela), nas 65 abertas | 64 de 65 |
| página certa dentro da plataforma, nas 65 abertas | 64 de 65 |
| plataforma certa **só pelo que se vê** (texto e cores, como numa imagem) | 46 de 65 |
| página certa só pelo que se vê | 30 de 65 |
| clicáveis principais esperados achados, nas 65 abertas | 210 de 254 (83%) |
| desses, ícones sem texto achados | 46 de 60 |

**O que foi testado ao vivo e o que não foi:**
- **Não abriram para o visitante** (ficaram pelos padrões conhecidos de design): Magalu e iFood (página vazia sem
  JavaScript), Shopee (captcha), Decolar (vazia), Netflix (só a tela de entrada) e Telegram Web (QR sem botões). Também
  não abriram: produto do Mercado Livre (a busca pediu verificação de conta), produto da Magalu e pin do Pinterest (sem
  link para seguir), produto da AliExpress (verificação), perfil de pessoa no LinkedIn (pediu login), Gmail (foi para o
  login do Google) e Copilot (foi para a página de termos da Microsoft).
- **Só pelo padrão de design, marcadas `ao_vivo=False` (24 páginas):** carrinho e checkout das lojas; feed, perfil de
  pessoa e Messenger do Facebook; loja do Instagram; conversa do WhatsApp Web e do Telegram; Gmail e Drive.
- **Limite honesto:** Shopify e Nuvemshop não mostram a própria marca na tela (a loja tem a marca dela), então pela imagem
  elas não são reconhecidas, só pelo código. Isso está certo e não é um erro da fórmula. Pela imagem, a Wikipedia só cita o
  nome uma vez e não chega ao mínimo.

**Ajustes feitos com o teste (anotados no código):**
- cores neutras (branco, preto, cinza) não contam, porque davam "Facebook" para tudo;
- a marca escrita conta por quantidade, porque uma loja cita "Instagram" no rodapé;
- o domínio mais específico vence (gemini.google.com ganha de google.com);
- endereço de anúncio da OLX (`-1539506114`) e página inicial de loja só quando o endereço é a raiz;
- os ícones têm o nome dentro do desenho (`<svg aria-label="Comentar">`), e o CIS agora lê esse nome (Instagram, X, TikTok).

A gymshark.com, que eu tinha posto como loja Shopify, não é Shopify. Troquei por colourpop.com, e o CIS acertou.
