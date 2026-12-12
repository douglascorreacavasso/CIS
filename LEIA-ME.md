# CIS - Clone Imagem Site (imagem → site)

Programa local que recebe uma imagem (feita por IA ou desenhada) e gera um site em HTML/CSS/JS que copia a imagem, com botões de verdade, esferas clicáveis e animações para o que sugere movimento.

## Como abrir

1. Dê dois cliques no atalho **CIS - Clone Imagem Site** (Área de Trabalho, menu Iniciar ou dentro da pasta do programa). Ele abre sem janela preta. O `INICIAR.bat` continua funcionando como reserva (e troca o atalho antigo pelo novo na primeira vez).
2. A janela do CIS abre em http://127.0.0.1:8765 (só funciona neste computador).
3. Para fechar, feche a janela do CIS: o servidor (e a janela preta, se abriu pelo .bat) fecha junto.

## Como usar

1. **Escolher imagem…**, arrastar a imagem para o lado esquerdo, colar (Ctrl+V) ou escolher um **Exemplo** (imagens do jogo das esferas em `D:\PROGRAMAS\MY_AI\03_JOGOS_SIMULACOES_E_EXPERIMENTOS_VISUAIS\JOGO ESFERAS NERAEL`).
2. **Reconstrução**: *Fiel* (recortes exatos, fica igual à imagem), *Misto* (botões e campos refeitos em CSS com o texto lido), *Recriado* (painéis, textos e esferas refeitos em CSS).
3. **Base visual**: CSS puro, Tailwind ou Bootstrap 5. **Animação**: CSS, GSAP ou nenhuma. **Entrada 3D** e **Fundo 3D (Three.js)** opcionais.
4. **Analisar** (10 a 20 segundos). Esquerda: original com as detecções coloridas. Direita: o site funcionando.
5. Aba **Elementos**: trocar tipo, corrigir texto, desmarcar. Depois **Gerar de novo** (não precisa reanalisar).
6. **Baixar ZIP** ou **Abrir pasta**. Cada site fica em `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site\saidas\<data>_<nome>\` com `index.html`, `assets\fundo.jpg`, `assets\fundo_extraido.jpg` (fundo sem os objetos) e os recortes `assets\e*.png`.

## Corrigir, ensinar e dar movimento (09/11, versão 2)

- **Barra de ferramentas** (à esquerda da imagem, com ícone e nome): Selecionar (mover, canto, raio, Delete, duplo clique edita texto), Esfera, Botão, Área (objeto/grupo), Nuvem, Estrela, Fazer nuvem, Percurso, Movimento, Texto, Desfazer (Ctrl+Z), Zoom +/−, Apagar (lixeira; aceita arrastar o item até ela). A imagem nunca é arrastada.
- **Esfera V4 (fórmula do Douglas, 09/11 tarde)**: esferas grandes no modo Camadas usam `web\esfera3d.js` (copiado para `assets\`): corpo no tom medido, malha geodésica fina girando em 3D (some no centro, luz maior na beirada, bolinhas de luz nos nós), símbolo e letra copiados da imagem em alta resolução como camadas transparentes com aura fina, satélites percorrendo a órbita inteira e sumindo atrás. Parâmetros em `data-e4` de cada esfera (`densNos`, `velocidade`, `orbitas`).
- **Esfera 3D (Editor V3)**: no modo Camadas cada esfera é gerada com a mesma receita do `referencia\editor_esfera_v3.html` do Douglas (7 camadas CSS: núcleo escuro + rampa de cor, faixa colorida externa, faixa interna, dissolução branca para dentro e para fora, vidro, letra; mini esferas em órbita) com os parâmetros medidos da imagem, mais o detalhe luminoso (rede/ícone/letra) vetorizado por cima. Botão **Esfera 3D** na barra (ou "3D" no painel do item) abre os mesmos controles do V3 e aceita colar o JSON do V3.
- **Seta**: ferramenta Seta cria uma seta (cauda → ponta); com Selecionar, a bolinha rosa do meio curva, as pontas movem; painel com espessura, cor, velocidade da luz e "reta". Setas detectadas também ganham essas alças ao serem selecionadas. Pontos de percurso também são arrastáveis.
- **Sem recortes**: o padrão é "Camadas (sem recortes)": esferas (inclusive planetas) viram SVG multicamadas 3D girando devagar; botões, ícones e setas viram código. "Recortes da imagem" só existe se você pedir.
- **Aprendizado**: cada correção (tipo, área, o que faltou, movimento) é guardada em `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site\aprendizado\exemplos.jsonl` ao clicar em "Gerar de novo" e é usada nas próximas análises de objetos parecidos. "esquecer" recomeça (o arquivo antigo fica guardado).
- **Movimento por objeto**: automático, parado, flutuar, esfera 3D girando devagar, girar no plano, pulsar, seguir percurso. **✎ percurso** desenha um ou vários caminhos com sentido.
- **Percurso (item separado, 10/11)**: ferramenta **Percurso**: clique os pontos na linha, duplo clique termina (fecha sozinho se o fim chegar perto do começo). O caminho é um item próprio (linha amarela tracejada com setas do sentido); esferas são **vinculadas** a ele, não copiadas. Mover/redimensionar uma esfera não mexe no caminho, e vice-versa.
  - **Painel do percurso (e da Esfera 3D) não fica na frente**: abre encaixado à direita, por cima do site gerado. Arraste pelo título para qualquer lugar; solte perto de uma borda ou canto e ele encaixa ali (aparece a sombra azul). **▁** recolhe numa abinha (clique nela para abrir), **⇆** troca de lado, **👁** deixa transparente. A posição fica lembrada.
  - **Nós (estilo CorelDRAW/AutoCAD)**: com o percurso selecionado, **duplo clique na linha cria um nó**, **duplo clique num nó apaga**; arrastar um nó curva só o trecho perto dele.
  - **Vincular** mostra uma faixa amarela fixa no topo ("VINCULANDO…") com **✓ concluir**, para ficar claro quando o modo está ligado.
- **Modo foco (⛶ foco ou F2)**: a área de edição ocupa a tela toda. **✓ Gerar de novo** volta para lado a lado e destaca o site gerado.
- **Botões do topo**: **🔍 Analisar imagem** = lê a imagem do zero (fica apagado depois da 1ª vez). **✓ Gerar de novo (aplicar ajustes)** = aplica as suas marcações; pulsa quando tem ajuste seu ainda não aplicado.
- **✨ Efeitos de objeto** (painel de qualquer item → ✨ efeitos; biblioteca em `web\fx_objeto.js`, vai junto no site): um efeito por linha, combináveis, com prévia ao vivo no recorte do próprio objeto, força e cor; aplicar nas selecionadas / em todos do mesmo tipo / copiar e colar.
  - *Ao passar o mouse*: levantar, crescer, encolher, neon, inclinar 3D, magnético, faixa de luz, contorno neon girando, gelatina, balançar, tremer, quicar, girar 360°, virar 3D, arco-íris, sombra longa, glitch, holofote (o resto escurece), afundar, anéis saindo.
  - *Ao clicar nele*: ondulação, confete, faíscas, apertar, pulo, giro, flash, onda de choque, estrelas, corações, tremor.
  - *O tempo todo*: respirar, flutuar, neon pulsando, brilho passando, aura girando, estrelinhas cintilando, balanço leve, arco-íris lento, sombra dançante, batimento, neon falhando (letreiro).
  - *Com o mouse andando no site*: seguir o mouse, seguir de leve, olhar para o mouse, profundidade (paralaxe), fugir, ímã, inclinar. Quando o objeto sai do lugar, o fundo atrás dele é preenchido pelo entorno.
  - *Acontecimentos do site*: clique em qualquer lugar → pula / onda (atraso pela distância) / vai até o clique e volta / gira; ao abrir → cai quicando / surge do zoom; parado 4 s → acena; espaço → pula; ao rolar → aparece.
  - *Cursor do site inteiro* (opção “Cursor” no topo): rastro de brilho, estrelas, faíscas a cada clique, anel neon.
- **⚡ Raios detalhados** (botão “⚙ detalhar raios” no topo; e “⚡ raio desta nuvem” no painel de cada nuvem marcada): o automático é a base. Jeito (automático / brilho + raio / só o efeito luminoso / só o raio / desligado), ritmo (aleatório / cada nuvem no seu tempo / em sequência pela ordem / todas juntas), intervalo mínimo e máximo, duração do clarão, piscadas, comprimento do raio, espessura, galhos, tamanho do brilho, direção, cores; por nuvem também ordem, frequência e atraso.
  - **Vincular**: selecione uma ou várias esferas (Shift+clique), clique **🔗 vincular a um percurso** e depois na linha do caminho. Ou, no painel do caminho, **🔗 vincular esferas** e clique nelas. **⛓ desvincular** solta.
  - **Forma**: **⭕ arredondar** calcula a elipse/círculo que você tentou desenhar e ajusta todos os pontos (mantém o sentido; os pontos continuam editáveis), **◯ círculo** força círculo perfeito, **〰 suavizar**, **⟋ endireitar**, **⋯ espaçar igual**, **⇄ inverter**, fechado, tempo de volta.
  - **Trechos ocultos** (passar por trás de botões ou sair da tela): **🖱 marcar no caminho** (dois cliques na linha) ou **＋ trecho oculto** com de/até em %. O tempo **não para**: a esfera some suavemente e reaparece adiante; o trecho pode ter tempo próprio (ex.: 1,5 s fora da tela). Rosa pontilhado no editor.
  - **Várias esferas**: todas no mesmo relógio, cada uma com sua **fase** ("auto" = começa onde está desenhada; se estiver um pouco fora da linha, desliza até ela). **⚖ distribuir igual** espaça as fases.
  - **Esfera da própria imagem**: quando a esfera marcada é pequena (ou aparência "cópia exata"), ela é recortada da imagem com o brilho original e o lugar dela é **apagado e reconstruído** pelo que tem em volta (`apagador.py`: tira o halo, continua as linhas que passam por ali, preenche com textura/pirâmide/Telea/Navier-Stokes e escolhe a emenda menos visível).
- **Marcação de esfera = “aqui tem uma esfera, detecte”**: a ferramenta Esfera procura a esfera que já existe na imagem e encaixa na borda real (mesmo marcando metade, deslocado ou grande demais). Se não achar, **não cria nada**: a marca fica vermelha tracejada "não achei esfera" e o aviso aparece. Só cria se você marcar **“se não achar, crie”**. Desmarque "procurar a esfera da imagem" para criar direto.
- **Botões marcados mantêm o desenho e o texto**: o botão continua `<button>` clicável, mas o visual é o recorte exato da imagem (alta resolução, 2×), preservando design, brilho e luminosidade do texto. Desmarque **“manter desenho/texto”** no painel do item para refazer em CSS.
- **⚡ Relâmpagos nas nuvens**: clarões e raios só dentro das nuvens do fundo.
- **Esferas**: no Misto e no Recriado viram SVG multicamadas (30 camadas de cor medidas + neon + halo), sem imagem colada.
- **Botões**: botão achado fica com o desenho da imagem (clicável); botão marcado mantém o recorte exato em alta resolução. Caixas de borda apagada viram "área de informação" (não clicável).

### Novidades de 10/11 (noite, parte 2)
- **Nada se perde**: o editor salva sozinho as marcações a cada mudança (chip "✓ salvo" no alto). **📂 abrir trabalho salvo** reabre a imagem com todas as marcações. **💾 exportar marcações** baixa um arquivo; **📥 importar** carrega de volta (substitui ou junta).
- **Recorte da esfera em percurso**: vai só a esfera e a luz redonda dela (a luz em volta é medida por anel, então órbitas e o fio que desce NÃO vão junto). No lugar onde ela estava, a órbita que passava por trás é continuada e o fio que chegava nela não vaza luz. Botão **🔁 ainda não ficou bom** no painel da esfera: refaz com mais precisão e guarda esse nível para as próximas esferas (aprendizado/recorte_esfera.json).
- **Raios só onde você pediu**: as nuvens que ele acha sozinho viram marcações "nuvem automática" com ✨. Apagou a marcação, acabou o raio ali. Daqui em diante só as nuvens da lista têm raio.
- **Estrelas aprendem**: as estrelas que você marca viram modelo; ele procura as parecidas na imagem e marca como sugestão ✨ (aceitar, apagar, ou "apagar todas as sugestões deste tipo"). As que você apagar não voltam.
- **Planeta**: marcado como planeta (tipo planeta ou texto "planeta") é aceito mesmo com textura. Parado, fica a imagem real; em movimento, anda a cópia real dele (nunca uma esfera refeita).
- **🌅 Nascer do Sol** (painel do planeta → luz): o lado aceso do planeta respira devagar, com um brilho que corre pelo crescente. Bem mais sutil e lento que as estrelas. Força e tempo ajustáveis.
- **🌌 Galáxia** (tipo "galáxia" na lista de tipos): *distante* = as partes da luz acendem uma de cada vez (um lado, o outro, o miolo), bem de leve; *próxima* = uma faixa de luz gira pelos braços (a imagem não gira, então não deforma), o miolo respira e os pontinhos mais claros cintilam.
- **🖍 Anti-borrão** (ferramenta nova): pinte como marca-texto por cima do desenho borrado. Ao gerar, ele recorta esse desenho da imagem original, nítido, tira o fundo (transparência) e põe numa camada por cima. Teclas [ e ] mudam o pincel; com o anti-borrão selecionado, pintar soma traços nele.
- **🌬 Vento** (ferramenta nova): arraste a área. Tipos: normal (fios de ar), cósmico 3D (poeira vindo de longe em perspectiva), rajadas, redemoinho. Direção, força, quantidade, visibilidade, cor e "tons leves".
- **✨ Realce** (nas opções): automático (escolhe pelos números da imagem e pelo que você escolheu antes em imagens parecidas), manual (nitidez, contraste local, cor; ele aprende com os seus valores) ou desligado. "corrigir borrado" volta a imagem original onde o fundo ficou borrado sem você pedir.
- **Site gerado**: zoom (− / + / 1:1, ou Ctrl + rodinha em cima do site; Alt + arrastar anda) e **⛶ foco** para o site ocupar a tela.
- **Painéis soltos**: Esfera 3D, Percurso, Efeitos, Raios, Opções da ferramenta e Visor ganharam a alça ⠿ para arrastar; 📌 volta ao lugar.
- **Lista de elementos**: mudar tipo ou movimento ali (ex.: "esfera 3D girando") agora vale igual ao painel da forma.

#### Ideias de efeitos sutis para a galáxia próxima (para escolher)
1. **Luz girando nos braços** (já feito): faixa de luz passa pelos braços devagar, sensação de rotação sem deformar.
2. **Miolo respirando** (já feito): o núcleo acende e apaga bem de leve.
3. **Estrelas da galáxia cintilando** (já feito): os pontos mais claros piscam fora de sincronia.
4. **Paralaxe em camadas**: o miolo, os braços e as estrelas da frente se mexem um pouquinho diferente com o mouse (profundidade).
5. **Poeira escura passando**: uma névoa escura muito fraca desliza pelos braços (as faixas de poeira da galáxia).
6. **Brilho de nascimento de estrelas**: pontinhos rosados que acendem devagar nas bordas dos braços e somem.
7. **Halo pulsando**: a luz difusa em volta da galáxia cresce 2–3% e volta, num ritmo bem lento.
8. **Giro real bem lento só do miolo**: o centro (que é redondo) gira 1 grau a cada poucos segundos; os braços ficam.
9. **Reflexo ao passar o mouse**: ao passar, a galáxia clareia um pouco onde o mouse está (lanterna suave).
10. **Supernova rara**: a cada 30–60 s um ponto num braço dá um clarão curto e some.

### Novidades de 10/11 (noite)

- **Zoom de verdade**: Ctrl + roda do mouse aproxima mirando no mouse; as barras de rolagem alcançam a imagem inteira e as marcações acompanham o tamanho real. Arrastar a imagem: botão do meio ou Espaço + arrastar. Mini mapa no canto (arraste para navegar). Ctrl+0 ou clique no indicador volta a 100%.
- **Painel do item sempre à vista**: fica dentro da parte da imagem que você está vendo, mesmo com zoom; painéis flutuantes não saem da tela.
- **Camada** em todo objeto (1 = fundo … 12 = por cima de tudo).
- **Esferas: cópia exata x 3D**: selecione várias com Shift e use “converter as N para cópia exata” (a imagem real delas andando, sem 3D, mais leve) ou “refazer em 3D”. Esfera ligada a percurso já usa cópia exata no automático. A ferramenta “Esfera 3D” não marca esfera: só ajusta as camadas 3D.
- **Trecho oculto arrastando**: no painel do percurso, “🖌 arrastar no caminho”, depois clique, segure e arraste pela linha; o trecho muda de cor. Cada trecho escolhe “some (esmaece)” ou “passa POR BAIXO até a camada N”.
- **⭐ Estrela** (ferramenta): arraste do centro até a borda de uma estrela do fundo. O programa separa a luz da estrela do fundo, acha a direção dos raios de luz desenhados e, no site, a estrela pulsa: a luz cresce e cada raio vira um feixe que estica e volta. Painel: tamanho do pulso, tempo de um pulso (frequência), força, forma (pulso, suave, batida dupla, cintilar), fase (aleatória ou junto), feixes, cor; “aplicar a todas”, “🎲 frequências diferentes”, “usar nas próximas”. Código: `estrelas.py`.
- **☁ Fazer nuvem** (ferramenta): arraste um retângulo onde quer uma nuvem nova, desenhada pelo programa no estilo das nuvens realistas (cúmulos “couve-flor”). Tom: clara (pêssego/rosa), escura (violeta), mista (clara em cima, escura embaixo), branca, tempestade, pôr do sol. Formato: cúmulo, torre, faixa, banco subindo de baixo, bolinhas. Detalhe 1–10, direção da luz, borda macia, brilho na borda, deriva/respira/parada, “🎲 outra nuvem”, “⬇ PNG” para usar em qualquer site. Código: `nuvens.py` (prévia em `/api/nuvem`).
- **Cor dos raios**: no “⚙ detalhar raios” e no raio de cada nuvem: automático (nuvem clara = branco, nuvem escura = violeta), mistura (cada raio sorteia uma cor da lista), ou uma cor fixa: branco, violeta, **preto** (núcleo escuro com brilho violeta), rosa, azul, dourado, vermelho, verde, ou escolher as duas cores. Cada nuvem pode ter a sua.

### Novidades de 10/11 (fim da tarde)

- **Ctrl+C / Ctrl+V**: copia a marcação selecionada (e as outras com Shift) e cola onde o mouse estiver; Ctrl+Z desfaz. Colar uma IMAGEM com uma análise aberta agora pergunta antes de trocar.
- **Painel do item solto**: arraste pelo ⠿ e ele fica onde você largar, mesmo com zoom; 📌 volta a seguir o item. Ctrl + roda em cima dos painéis é o zoom da imagem (não o do navegador).
- **Tipos novos**: “planeta (aprendizado)” fica como está na imagem e ensina o detector a achar planetas; “imagem” = faz parte do desenho, não vira item, e também ensina.
- **Alças nos nós do percurso** (como no CorelDRAW): cada nó tem um losango para frente e outro para trás. Direção = inclinação da linha no nó; comprimento = quanto estica. Ctrl trava em 0°/45°/90°, Shift deixa as duas iguais, Alt mexe só uma (bico). Botões “⟋ trechos retos” e “〰 curvas automáticas”.
- **✏ Contorno livre**: botão (e área, cartão, painel, campo, manter) com qualquer formato. Arraste os nós; duplo clique na borda cria nó, duplo clique no nó apaga. No site o objeto é recortado nesse formato e só reage dentro dele.
- **💡 Efeitos sugeridos** por tipo no painel ✨ (botão, desenho, esfera, texto, cartão). Desenho marcado como “manter por cima” agora também aceita efeitos.

## O que ele reconhece

| Tipo | Vira no site |
|---|---|
| botão (com texto) | `<button>` real; hover com brilho, clique com onda; seta "→" do botão anda no hover |
| botão ícone | botão com o recorte do ícone, pulsando |
| campo (busca) | `<input>` real onde dá para digitar |
| esfera | flutua, brilha no hover, fica selecionada ao clicar; a esfera grande inclina seguindo o mouse |
| seta | anda na direção para onde aponta |
| órbita / trajetória | linha de luz correndo pelo caminho, com um cometa |
| cartão / painel | área que acende no hover (cartão); no Recriado vira painel de vidro |
| texto | no Fiel: texto invisível selecionável por cima da imagem; no Recriado: texto real |

Para dar uma ação real a um clique, edite `const ACOES = { ... }` no fim do `index.html` gerado, por exemplo `'Iniciar Jornada': () => location.href = 'jogo.html'`.

## Peças (tudo local e gratuito)

- `analisador.py`: OpenCV (bordas, molduras neon, círculos, discos coloridos, setas, órbitas) + Tesseract por+eng (3 passadas na imagem inteira e releitura ampliada de cada botão).
- `gerador.py`: recortes com transparência do brilho, extração do fundo por pirâmide (sem riscos), montagem do HTML.
- `servidor.py`: servidor só para 127.0.0.1, porta 8765. `web\index.html`: tela dividida + manual.
- Opcional: **Modelo de visão local** (Ollama + qwen2.5vl:7b, já instalado) corrige textos e dá título. Precisa abrir o Ollama antes.
- Python usado: `C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe` (só o interpretador; o programa não lê nem mexe no cérebro).

## Limites conhecidos

- Acentos e letras estilizadas às vezes saem trocados ("Catélogo"); corrigir na aba Elementos ou ligar o modelo de visão.
- Algumas esferas com desenho dentro (cérebro, átomo) não são achadas e ficam no fundo (no modo Fiel isso não aparece).
- No modo Recriado, títulos decorativos gigantes ficam como imagem (não são refeitos em texto) e textos de leitura fraca também.
- Tailwind, Bootstrap, GSAP, Three.js e a fonte Exo 2 vêm de CDN; com CSS puro + animação CSS o site funciona sem internet.

## Tela nova (10/11, 22:40) — estilo CorelDRAW / Photoshop / CodePen

Sem a coluna da direita: ficam só os dois painéis (Imagem original / edição e Site gerado / edição). Tudo o que existia continua lá.

* **Barra de cima:** Escolher / Analisar imagem, Gerar de novo, Importar / Salvar / Exportar projeto, abrir trabalho salvo, Exportar site, nova aba, Salvar pasta do site.
* **Faixa de ferramentas:** todas as ferramentas do editor (antes na lateral) em 3 linhas; atalhos Camadas, Código, Efeitos, Anotação, Links, Estrutura, **Opções** (todas as configurações da geração, num painel que abre por cima; Esc fecha); **Alinhar** (esq/centro/dir/topo/meio/base), **Distribuir** (espaço igual e mesmo tamanho), **Organizar** (frente/subir/descer/trás = camada), Zoom.
  Para alinhar ou distribuir: Shift + clique em 2 ou mais itens.
* **Linha de páginas:** escolher página, ‹ ›, Nova página, **Vincular botão à página** (selecione o botão no desenho e escolha a página; ao Gerar de novo, no site o botão leva para lá), Responsivo (Desktop/Tablet/Mobile/Deitado = "ver em"), Ajustar / Preencher.
* **Painel esquerdo:** Mostrar detecções, Guias (centro e terços), Grade, trocar imagem (original/fundo), foco.
* **Painel direito:** selo "Site pronto", **Inspecionar** (ligado, ou Alt + clique no site: marca as linhas daquele objeto no HTML, CSS e JS da aba Código e seleciona o item no desenho), ver em, zoom, recarregar, foco.
* **Área de baixo** (a borda de cima arrasta para mudar a altura):
  * à esquerda, **Páginas do projeto**: cada imagem vira uma página. "+ Nova página" deixa a tela vazia para a próxima imagem; clicar numa página abre ela (salva a atual antes). Renomear, subir, descer, tirar do projeto (o trabalho continua salvo). 🔗n = quantos botões levam para ela;
  * **Elementos** (a tabela de sempre), **Camadas** (agrupadas por camada, 👁 mostra/esconde, 🔒 trava para não arrastar, ↑↓ muda de camada), **Código** (3 colunas HTML · CSS · JS: edite e clique Aplicar, ou deixe "ao vivo"; se quebrar fica vermelho e "voltar ao anterior" desfaz; "código gerado" volta ao do gerador; "gravar no site" grava o index.html e guarda uma cópia em index_editado.html; Ctrl+S aplica), **Estrutura do site** (árvore de arquivos com prévia e tamanho), **Links** (para onde cada botão leva), **Manual**.
* **Barra de status** embaixo: análise, elementos, páginas, site, links, tamanho.
* **Exportar site** com 2 ou mais páginas no projeto gera um ZIP só: página 1 = index.html, as outras = pagina-2.html, pagina-3.html… com os links entre elas já certos.

Atenção: "Gerar de novo" refaz o código do site; o que você mexeu à mão na aba Código fica guardado em index_editado.html.
Próxima etapa (só depois do seu OK): versões de celular (em pé e deitado), convertidas por etapas.

### Mexer no tamanho sem pegar o que está por baixo (10/11, 19:55)
* Com uma esfera, estrela ou planeta selecionado, **a borda inteira** do círculo muda o tamanho (não só o ponto branco), e ela ganha de qualquer outro item por baixo. Aparecem 8 pontos em volta para mostrar isso. O tamanho muda a partir de onde você pegou, sem pulo.
* **🎯 Só este** (na faixa) ou a tecla **T**: trava o item selecionado. Arraste dentro dele para mover; na borda ou em qualquer lugar fora dele para aumentar ou diminuir. Nada mais é selecionado enquanto está travado, e os botões do painel (efeitos etc.) continuam valendo para ele. **T** de novo ou **Esc** solta.
* O painel do item agora procura um lado livre (direita, esquerda, embaixo, em cima); se nenhum couber sem cobrir o item, ele vai para cima do site, à direita.

### Camadas, luz e vento mágico (10/11, 20:15–20:35)
* **Esferas grandes paradas** (P, D, T): o site usa a cópia exata da imagem, sem furo no fundo. Acabou a rebarba preta e o desenho fica nítido como no original (não precisa de anti-borrão nelas).
* **Planetas com "girar"**: o que está na frente (nuvem, outro planeta) é recortado e vai para uma camada acima (`frente_<id>.png`); o planeta fica atrás e a parte escondida é refeita com a própria superfície dele (`oclusao.py`).
* **Planeta com "pulsar"** agora pulsa **luz** (brilho e cor dele), não tamanho. A luz de nascer do Sol fica no painel do planeta → **luz → 🌅 nascer do Sol**.
* **Efeito "pulsar" numa área sem texto** (ex.: canto roxo): vira pulso de luz com as cores da própria área, sem branquear. A **galáxia** também clareia com as próprias cores.
* **Trechos ocultos do percurso**: clique (ou passe o mouse) num trecho da lista e ele pisca em magenta, bem grosso, por cima do caminho. Assim você sabe qual vai editar ou apagar.
* **Vento → tipo "✨ mágico 3D (purpurina em massa)"**: centenas de partículas leves de brilho indo juntas para a direção escolhida. As de perto são maiores, mais rápidas e desfocadas; as de longe são pequenas e lentas, e todas cintilam. Use **seguir percurso** para a purpurina andar pelo caminho (ex.: em volta da garrafa); **espalhar** controla a largura da faixa.
* **Vento seguindo o caminho (10/11, 21:07):** ligue o vento a um percurso (**seguir percurso** ou **↗ novo percurso**) e TODOS os tipos andam pelo caminho desenhado. Desenhe começando onde o vento nasce (longe).
* **vem de longe (3D):** no começo do caminho as partículas são pequenas, juntas e lentas; andando, crescem, abrem para os lados e aceleram, até passar "na cara" de quem olha. Vem ligado na brisa e em caminhos abertos.
* **Tipo 🍃 brisa sutil:** poucas partículas de poeira macia, às vezes uma folhinha girando e virando no ar, às vezes um brilho. **folhas** (0 = só poeira) e **espalhar** (quanto abre perto). Sem percurso, ela nasce embaixo e sobe.

### Ventos em fitas, órbitas e planeta (11/11)
* **4 ventos novos** (painel do vento → tipo), todos no mesmo motor de fitas (curvas Bézier com halo, faixa colorida e núcleo fino, brilho aditivo, purpurina espaçada andando nas fitas):
  * 🌫 **Brisa Etérea do Horizonte**: fitas suaves azul/lilás subindo pelas laterais (a mais discreta);
  * 🪶 **Névoa de Seda Astral**: véus largos e transparentes ondulando devagar;
  * 🌀 **Correntes Espirais Luminosas**: filamentos finos e brilhantes com redemoinhos nas pontas;
  * 🪽 **Asas de Vento Cósmico**: dois fluxos que se abrem do centro de baixo (mar) em V, azul → violeta → rosa → dourado.
  Sem percurso, a caixa decide o lado: caixa larga = os dois lados; caixa à esquerda ou à direita = só aquele lado. Com percurso ligado, as fitas seguem o caminho.
* **Intensidade**: quantidade 1 = uma ou outra partícula, bem espaçadas; na brisa, **folhas** = quantas folhas no ar; **ritmo** "acelera no começo e depois vem suave" (padrão) ou constante.
* O vento agora fica **atrás** de textos, esferas e botões (logo acima do fundo), a não ser que você escolha outra camada.
* **Ele acha vento na imagem**: na primeira geração de cada trabalho, se a arte tem fitas de vento desenhadas, aparece uma sugestão ✨ de vento no estilo parecido (aceite ou apague). Os estilos que você usa ficam em `aprendizado/vento.json` e viram o estilo preferido das próximas sugestões.
* **Botões voltaram a ficar por cima** das bolinhas que orbitam (os botões clicáveis tinham ficado sem camada). Nos trechos ocultos, as opções agora dizem claramente: "por baixo de TUDO", "por baixo das outras esferas e dos botões", … e a antiga "só do que está por cima de tudo" virou "quase não passa por baixo".
* **Esferas grandes paradas**: o recorte agora é só o corpo da esfera, e as bolinhas que andam são tiradas da cópia (não ficam duplicadas paradas).
* **Planeta com "pulsar"**: pulsa luz só no lado que já é claro nele; o resto fica igual. Ganha também umas piscadinhas bem pequenas no lado escuro ("civilização"); para tirar, `pl_fx.civilizacao = false`.

### 🧬 Réplica de vento (11/11, 23:38) — fica igual à imagem do GPT
1. Ferramenta **Vento** → marque a área (ou a tela toda) → tipo **🧬 RÉPLICA**.
2. **📥 escolher a imagem com vento**: mande a MESMA imagem com o vento desenhado (do GPT).
3. Gere o site.

O que ele faz (`vento_replica.py`): alinha as duas imagens (o GPT redesenha ~1% maior e ~10 px deslocado), acha o que é vento (luz fina NOVA, com direção bem definida, fora de botões/textos/esferas, em forma de fita), separa a imagem com vento em **fundo sem vento + camada do vento** e mede o "tempo ao longo da fita" (de baixo, onde nasce, até a ponta). No site, perto do vento o fundo vira o da imagem do GPT e a camada é desenhada por WebGL: pulsos de luz andando pelas fitas, ondulação leve e a purpurina piscando, com o brilho médio igual ao da imagem.
Conferido nas 4 imagens de referência: o site parado fica **97–98% igual** à imagem do GPT na área do vento (sem a réplica: 73–76%). Perto dos botões/textos/esferas fica a SUA imagem (a do GPT tem esses itens um pouco deslocados).
Controles: força = velocidade dos pulsos · visível = força dos pulsos · espalhar = ondulação · quantidade = purpurina piscando. As imagens de vento que você manda ficam guardadas em `aprendizado/ventos/`.

## Vento nos 4 estilos, animado no SEU percurso (11/11)
- No painel do vento escolha **tipo = 🖌 ESTILO das imagens**. Os estilos são: astral suave, purpurina + linhas brancas, linhas coloridas e auras de prisma.
- As fitas são as de verdade, tiradas das 4 imagens de referência com `vento_pincel.py`. Elas ficam guardadas em `aprendizado/ventos/estilos/<estilo>/`.
- Desenhe o caminho com **↗ novo percurso** e ligue o vento nele. Comece o traço onde o vento NASCE.
  - **curvas = automático:** uma linha reta já basta. Ele faz o feixe abrir e curvar no jeito do estilo e tira tremidas e bicos do seu traço.
  - **seguir exatamente o meu traço:** sem curva extra.
  - **curvas mais fortes:** o feixe ondula mais.
- **cores:**
  - automático: as cores da imagem do estilo;
  - paleta deste site: as cores vivas da imagem do site;
  - uma cor que eu escolho: o núcleo continua claro.
- **Animação (WebGL):**
  - uma correnteza fraca e constante desliza pelas fitas;
  - duas ondas defasadas correm do começo até a ponta, uma atrás da outra.
  - Com "reduzir movimento" o vento fica parado.
- **Para ensinar um estilo novo:** `vento_pincel.aprender_estilo(nome, imagem_limpa, imagem_com_vento, elementos)`.
- A réplica (🧬) agora também anima: a correnteza segue as fitas e ondas alternadas vêm chegando.

## Ferramenta Vento desenhada + profundidade + Pincel mágico (11/11, 00:30)
- **Vento:** não tem mais retângulo. Aperte onde o vento NASCE (longe), arraste até a PONTA (perto) e solte.
  - Ele cria o caminho e um vento "🖌 ESTILO das imagens" ligado nesse caminho. A bolinha marca o começo e a seta marca a ponta.
  - No painel ficam o estilo, as curvas, as cores e a **🔭 profundidade**:
    - "vem de longe (3D)";
    - **distância** de 1 a 10: no começo a fita é pequena, junta e mais apagada, e vai crescendo até a ponta;
    - **tempo da onda** em segundos;
    - **⇄ inverter começo/ponta**.
  - O próximo vento já nasce com o último estilo que você usou.
  - Para mudar o desenho do caminho, clique na linha dele e arraste os nós.
- **🪄 Pincel mágico** (`sumir.py`): pinte por cima de um objeto e, ao Gerar de novo, ele SOME.
  - O lugar é refeito com a textura de verdade da vizinhança, por preenchimento por exemplos em várias escalas (como o "preenchimento inteligente" do Photoshop). Não é só borrar.
  - Teclas [ e ] mudam a grossura do pincel.
  - O resultado fica guardado em cache (assets/sumir_*.png). Só refaz quando você muda os traços.

## Motor anti-rebarba das esferas (11/11, 01:00)
- **Causa do anel preto nas esferas 3D:** a malha (canvas) soma luz, mas só dentro do grupo da esfera. Fora do corpo, os pixels escuros dela viravam um contorno preto por cima da imagem e cortavam as órbitas no aro. Agora a malha é recortada exatamente no corpo (`esfera_v3.html_v4`).
- **`rebarba.py`:** roda sozinho depois de cada Gerar.
  - Fotografa o site parado (com o mesmo Edge da calibração).
  - Lê a faixa da borda de cada esfera parada (0,90 a 1,12 do raio) em 72 setores e compara com a original.
  - Marca como rebarba o setor mais escuro, com linha cortada ou com halo duplicado.
  - Cola uma **costura** com os pixels de verdade da original só nesses setores, com transição macia.
  - Confere de novo, até 3 voltas.
- Cada trabalho grava o resultado em `rebarba.json`. O histórico (antes e depois) fica em `aprendizado/rebarba.json`.
- **Para desligar:** opção `rebarba: false`.
- (11/11 01:05) **Tempo da animação do vento:** todos os tipos ganharam o controle "tempo da animação ×". 1 é o normal, 2 leva o dobro do tempo (mais suave e delicado), 4 é bem lento e 0,5 é mais rápido. A força continua separada: comprimento e intensidade.
- (11/11 01:15) **Vento mais devagar e mais natural:**
  - **força** agora vai de 0,1 a 10, então dá para usar abaixo de 1.
  - **tempo da animação** vai até 12× (6 = brisa bem lenta).
  - **brisa alternada** vai de 0 a 10: a velocidade sopra, acalma e volta sem repetir certinho (3 ondas lentas fora de fase). Vale para todos os tipos, inclusive estilo e réplica.

## Novidades de 11/11 (noite)

- **Nome do site exportado**: o zip/HTML sai sempre como `CIS_AAAA-MM-DD_HHhMM` (nunca o nome da imagem).
- **Site salvo com a brisa/vento**: as texturas do vento, a máscara das nuvens e o fundo dos raios vão embutidos no arquivo, então funcionam até abrindo o `index.html` direto do computador.
- **Botão "Nuvem" virou "Raios"** (arraste em volta de uma nuvem para ela ganhar relâmpagos; "Fazer nuvem" continua criando nuvem nova).
- **Esferas não reagem ao clique no site** (sem contorno de seleção). Só reagem se tiverem link, ação ou efeito de clique/mouse.
- **Ícone do CIS**: o hexágono do canto da tela é o ícone do programa. O `INICIAR.bat` abre o CIS numa janela própria do Edge (aparece o ícone do CIS na barra de tarefas) e cria uma vez o atalho "CIS - Clone Imagem Site" na Área de Trabalho.
- **Esfera no percurso passa POR TRÁS** dos botões, textos, cartões, setas e das outras esferas (até das marcadas depois). Para passar na frente: painel da esfera → "passar NA FRENTE dos botões e objetos".
- **Linha de luz no percurso** (painel do percurso, seção 4): fina, multicolorida (5 cores), partículas de luz brilhando ou grossa (cometa). Cor = a mesma da esfera ou escolhida; espessura; quanto tempo o rastro demora para sumir; linha do caminho inteiro; partículas.
- **Órbita** (🪐 no painel da esfera grande): cria um caminho em volta dela (as menores selecionadas com Shift já entram). Tamanho, inclinação, ângulo e qual lado é o de trás. A parte de trás passa por trás da esfera do centro, a da frente passa na frente. Os nós continuam arrastáveis para deformar; mexer nos controles refaz a elipse.
- **Troca de órbita** (seção 6): "depois de N voltas passa para o percurso X". Ela troca no ponto em que os dois caminhos mais se aproximam. Para voltar, faça o mesmo no outro percurso.
- **Troca de cor**: passando perto (ou na frente) de outra esfera, a esfera pega a cor dela, rápido e suave ("pega e fica" ou "só enquanto está perto").
- **Pincel mágico apaga o objeto inteiro**: se a pincelada pegar boa parte de um planeta/esfera/estrela (ou de algo destacado do fundo), ele some inteiro, mesmo a parte que o pincel não pegou. Dá para desligar no painel ("apagar o objeto inteiro").
- **Esfera que anda = esfera 3D limpa** (aparência "automático" ou "esfera 3D limpa"): em vez de recortar a imagem (que levava o fundo escuro em volta), o CIS desenha a esfera com as cores dela, luz, sombra, borda brilhante, reflexo e um brilho só de luz em volta. "Cópia exata" continua disponível. Na troca de cor ela passa pelo claro (não atravessa verde/roxo).
- **Pincel mágico mais suave**: o brilho e a cor do lugar apagado seguem o entorno de TODOS os lados (cima↔baixo, esquerda↔direita), sem "buraco" mais escuro. Ponta do pincel agora vai até 1 px (campo "px" no painel e teclas [ e ]); pincel fininho apaga só o que pintou.

## Novidades de 12/11

- **Órbita**: por padrão a órbita é mais aberta (passa por cima e por baixo da esfera, sem cortar o rosto dela) e a linha de luz nunca cruza por dentro da esfera do centro. Para deixar cruzar: painel do percurso → "a linha pode cruzar na frente da esfera".
- **Linha que já existe na imagem** (painel do percurso, seção 4): *mesclar* (mantém a da imagem e soma a nova, como era), *usar a de baixo* (a linha some da imagem e só aparece por onde a bolinha passa, sumindo depois de X segundos) ou *substituir* (some de vez e fica a linha de luz desenhada). Largura da linha em px. O CIS protege letras, esferas e objetos marcados: só tira a linha do fundo.
- **Salvar projeto**: na primeira vez pergunta onde salvar (arquivo `CIS_projeto_<data>.json`). Depois, ou depois de "Importar projeto", **atualiza o mesmo arquivo**. "Exportar projeto" = salvar como (arquivo novo). Em navegador sem essa permissão ele baixa uma cópia.
- **Salvamento automático com resgate**: além do automático de sempre, guarda cópias em `saidas\_temporarios` (1 por minuto, as 30 últimas por trabalho). Clique no "✓ salvo" lá em cima para ver a lista e **↺ resgatar**. Se ficou algo sem salvar no arquivo, ele avisa ao abrir.
- **Plano de fundo do site** (⚙ Opções → "Plano de fundo do site"):
  - *automático*: como era;
  - *100% da tela sem cortar*: o desenho fica inteiro no meio e o fundo dele é estendido para os lados, em cima e embaixo (espelhado e desfocado, sem emenda), em qualquer tela, até celular em pé;
  - *tamanho fixo*: largura em px; as sobras podem ser *borradas* (como em vídeo), *cor lisa* ou *estendidas*;
  - *zoom com scroll*: começa com zoom num ponto (botão "escolher ponto") e vai abrindo conforme desce a página; pode girar junto;
  - *girar*: graus para o fundo importado;
  - *importar fundo*: só atrás, nas sobras, ou trocando o fundo do próprio desenho (atrás dos objetos recortados).
- **Tirar fundo** (ferramenta ✂ "Tirar fundo", como no Word): ao escolher, ele já mostra o que acha que é objeto (**verde**, fica) e o que é fundo (**apagado**, sai). Pinte com o marca-texto **manter** (verde) ou **remover** (vermelho); a seleção é refeita na hora. Tecla **X** troca manter/remover (Alt + pintar também); **[ e ]** mudam a ponta, até 1 px. "👁 ver resultado" mostra como fica.
  - *fundo novo*: imagem importada, o mesmo borrado, o mesmo escuro, cor lisa ou degradê;
  - *fundo inteligente*: as cores do fundo novo iluminam a borda dos objetos e puxam um pouco o tom deles;
  - *levar o brilho em volta*: o glow que os objetos tinham vem junto;
  - *🎨 paleta de uma imagem*: as cores de uma imagem de referência passam para os objetos que ficam (com força);
  - o que estava no fundo que saiu (nuvem, estrela, planeta) deixa de animar no site.
- **Copiar efeito com o percurso e espelhar** (painel do item):
  - *⧉ copiar com percurso*: copia o vento (ou a esfera que anda) junto com o caminho dele, e também os outros itens selecionados com Shift;
  - *⇋ cópia espelhada*: faz a cópia já virada, do outro lado da imagem (ex.: vento da direita → vento igual na esquerda);
  - *⇋ espelhar*: vira o item e o caminho no mesmo lugar;
  - arrastar o vento agora arrasta o caminho junto, e arrastar um dos selecionados com Shift leva todos.
- **Ferramentas em grupos (estilo AutoCAD)**: na faixa de cima cada grupo mostra a última ferramenta usada; o **▾** (ou clique direito, ou segurar o clique) abre as outras. Grupos: *Seleção* (selecionar, área/retângulo, varinha, laço/pontos), *Componentes do site* (botão, texto e os novos componentes), *Apagar / recortar* (pincel mágico, tirar fundo, intocado, ignorar tudo), *Nitidez* (anti-borrão, manter por cima), *Efeitos* (efeitos, copiar efeito, movimento).
- **Paleta CIS** (na direita): as ferramentas especiais do CIS (esfera, esfera 3D, raios, fazer nuvem, estrela, percurso, vento). Arraste pelo ⠿ para mudar de lugar (ela lembra); duplo clique no ⠿ recolhe.
- **Biblioteca de componentes** (grupo ▾ *Componentes do site*; arraste um retângulo onde ele fica): carrossel (deslizar, esmaecer, cubo 3D, coverflow, zoom; setas, bolinhas, arrastar), galeria com lightbox, lista, abas, acordeão/FAQ, **formulários** (contato, newsletter, currículo, login, orçamento, inscrição, pesquisa ou os seus campos; máscara e conferência de CPF, CNPJ, telefone, CEP, e-mail, URL; ao enviar: mensagem, abrir o e-mail, baixar as respostas ou guardar no navegador), **botão com senha** (a senha vai como resumo SHA-256, com espera depois de errar), contador, barras/círculos de progresso, linha do tempo, tabela de preços, janela pop-up (no clique, ao entrar, ao tentar sair, depois de 5 s), menu (vira ☰ no celular, pode ficar fixo), contagem regressiva, depoimentos, cartões 3D que viram, **reação a teclas** (link, mensagem, clicar num item, sacudir), **efeito do mouse** (rastro, lanterna, estrelinhas, partículas, ondas, cometa), voltar ao topo, barra de leitura, bloco de texto, vídeo.
  - Todo componente tem **entrada ao rolar** (17: surgir, subir, descer, laterais, zoom, girar, virar 3D, desfocar, cortina, elástico, quicar, onda um por um, acender, máquina de escrever...) e **reação** (20: levantar, brilho, neon, pulsar, tremer, balançar, gradiente, borda se desenhando, vidro, afundar, onda no clique, confete, estrelinhas, magnético, inclinar 3D...), cores e tamanho da letra.
  - Sem nenhuma biblioteca de fora. O que nem todo navegador tem aparece com ⚠ no painel e vai anotado no começo do index.html exportado (o site continua funcionando; só aquele efeito muda).
- **Janelas em órbita** (componente): formas (triângulo, hexágono, losango, círculo, estrela, quadrado, portal) girando em volta como planetas, com profundidade (a de trás fica menor e mais apagada). Cada uma é uma janela 3D que mostra **outra página do site** e leva para ela no clique. "📑 usar as páginas do projeto" preenche sozinho; a imagem de cada página vai junto para o site exportado.
- **Paleta na área** (grupo ▾ Efeitos): arraste em volta de uma área ou objeto e escolha a paleta dela: pronta (neon, pôr do sol, oceano, floresta, pastel, fogo, gelo, ouro, galáxia, retrô, monocromáticas), de uma imagem de referência, de uma cor, ou harmonizar com o resto da imagem. Só nos objetos da área ou na área inteira. Também põe um **padrão** (listras, diagonais, pontos, círculos, xadrez, grade, hexágonos, ondas, textura) com força, tamanho, ângulo e cor. Cada área tem a sua; "contorno livre" deixa a área com qualquer forma; 👁 prévia mostra antes de gerar.
- **📂 Importar site** (ao lado de "Escolher imagem"): escolha a PASTA de um site pronto (com o index.html). O CIS abre o site no Edge sem janela, tira a foto da página inteira (vira a imagem do trabalho) e **mede os itens de verdade**: botões e links (com o texto e o destino), campos do formulário, títulos, imagens, menu. Eles entram no editor no lugar do que o detector acharia, e o site original fica guardado em `saidas\<trabalho>\site_original`. Limite: 80 MB de arquivos de site (pastas `node_modules` e `.git` são puladas).
- **🧠 Aprendizado** (botão ao lado de Opções): o registro de tudo que ele aprende (cada análise, geração, correção e site importado: o jeito da imagem, o que você marcou, os valores que escolheu) fica em `aprendizado\registro\` — **só a última semana**; o dia mais velho sai quando entra um novo. Antes de sair, cada linha já foi digerida na **rede** `aprendizado\rede_cis.json` (organizada como a do Nerael, mas separada dela): fórmulas (valor típico = média ± desvio), escolhas mais comuns, ligações (o que aparece junto), regras "SE … ENTÃO …" com confiança e receitas (ferramentas que você usa juntas). "⬇ baixar a rede" leva tudo para o projeto maior.

## Tela nova (12/11, manhã)

- **Central de projetos** abre junto com o programa: Novo projeto (do zero), A partir de imagem, A partir de site, Importar projeto, e os 5 projetos mais recentes (miniatura, páginas, data, "✓ salvo" ou "◷ temporário"). Os temporários são os rascunhos que o CIS guarda sozinho, mesmo sem clicar em Salvar. "Recuperação automática" abre as cópias de segurança. O botão 🏠 Início volta para ela. (Para abrir direto no editor: `http://127.0.0.1:8765/?direto`.)
- **Modo por página** (barra de cima): Imagem→Site = duas telas; Por site e Do zero = uma tela só (com "Editar | Site" para ver o resultado). Cada página tem o seu modo e ele troca a qualquer hora sem perder nada.
- **Do zero**: escolha o tamanho (1440×900, 1920×1080, página longa, celular) e a cor; o retângulo em branco vira a página e você monta tudo com as ferramentas.
- **Uma barra só de projeto**: projeto (menu com renomear, importar/exportar, abrir trabalho salvo, nova aba, pasta do site), abas das páginas (duplo clique renomeia, clique direito move/tira), ＋ nova página (do zero / imagem / site), Analisar, Gerar, Desfazer, Salvar, Exportar, responsivo.
- **Ferramentas em ARCO**: os grupos (Seleção e navegação, Desenho e texto, Componentes, Efeitos especiais, Ajustes da imagem, Interações, Estrutura) enchem a faixa de cima; o que não cabe desce pela coluna da esquerda e depois pela da direita. Ícones novos no mesmo traço, cor por grupo.
- **Biblioteca de componentes** pesquisável, com ★ favoritos (aparecem direto na barra) e mais usados.
- **Barra do item selecionado** no título da tela de edição: Texto, Efeito, Movimento, "leva para a página…", duplicar, frente/trás, apagar; com 2+ itens aparecem alinhar e distribuir.
- A gaveta de baixo começa recolhida enquanto a página está vazia.


## Instalar em qualquer computador (12/11)

- **Windows 8, 8.1, 10 e 11**: dois cliques em `INSTALAR - Windows.bat`. Ele acha ou instala o Python certo para o seu Windows (8 → 3.8, 8.1 → 3.11, 10/11 → 3.12, sem pedir administrador), cria o ambiente `.venv` do CIS, instala numpy/OpenCV/scipy, o Tesseract com português, confere o navegador e cria os atalhos (Área de Trabalho e menu Iniciar). `DESINSTALAR - Windows.bat` tira os atalhos e o `.venv` (os projetos em `saidas` ficam).
- **Mac**: dois cliques em `INSTALAR - Mac.command` (se o Mac bloquear: botão direito > Abrir). Instala Homebrew/Python se faltar, Tesseract e cria `~/Applications/CIS.app`.
- **Linux** (Ubuntu/Debian, Fedora, Arch, openSUSE): `bash "INSTALAR - Linux.sh"`. Cria o atalho no menu de aplicativos.
- `python verificar.py` confere tudo a qualquer hora (`--auto` instala o que faltar); o relatório fica em `verificacao.json`.
- `INICIAR.bat` (Windows), `INICIAR - Mac.command` e `iniciar.sh` abrem o CIS pelo `cis.py`, que sobe o servidor e abre a janela própria.

## Navegadores e sites dinâmicos (12/11)

- Todo site gerado passa pelo `compat_site.py`: prefixos `-webkit-`, `inset` e `dvh` com alternativa, e um kit de JS que só age onde o navegador não tem o recurso (IntersectionObserver, ResizeObserver, crypto.subtle fora de https, etc.). Internet Explorer ganha um aviso em vez de página quebrada.
- `COMPATIBILIDADE.md` (na pasta do site e dentro do ZIP) lista cada recurso usado com a versão mínima do Chrome/Edge, Firefox e Safari, o que já foi consertado e as **partes dinâmicas** (API, formulário que envia, WebSocket, CDN...) que precisam de servidor ou internet.
- **Importar site**: rola a página inteira antes de medir (pega o que carrega rolando) e avisa o que o site original tem de dinâmico.

## Redirecionador (12/11)

Um link só que leva cada visitante para um lugar diferente conforme o aparelho dele.

- Abra pelo cartão **Site de redirecionamento** na central ("O que vamos criar?") ou pelo botão **↗ Redirecionador** no topo. A tela é `web/redirecionador.html`.
- Cada **caminho** é um cartão: **SE** (condições: aparelho, tipo de aparelho, sistema, navegador/app, idioma, país pelo idioma, fuso, horário, dia da semana, largura da tela, site de origem, parâmetro no link, robô de prévia) **ENTÃO** (link de destino). Os caminhos valem na ordem (↑ ↓); o primeiro que servir ganha. Quem não cair em nenhum vai para o **link padrão**.
- Um caminho pode **dividir entre vários links** com pesos (teste A/B). Há modelos prontos: iPhone/iPad → App Store, Android → Google Play, computador, inglês, dentro do Instagram, horário comercial, campanha `utm_source`.
- **Simulador**: escolhe um aparelho (iPhone, Android, iPad, PC, Mac, robô do WhatsApp...) e o cartão que ele pega acende em verde; a tabela mostra para onde vai cada aparelho.
- **Código**: o `index.html` pronto, atualizado a cada mudança (copiar ou baixar). **Salvar** grava em `saidas\redirecionadores\<nome>\` (`index.html` + `redirecionador.json` para reabrir).
- No site publicado, `?cis_teste=1` no fim do link mostra o que o aparelho detectou e o destino, sem redirecionar.
- Arquivos: `web/redirecionador.html`, `web/redirecionador.js` (construtor), `web/redirecionador_motor.js` (detecção, copiada para o site gerado), `web/redirecionador_entrada.js` (cartão e botão), `redirecionador.py` (rotas `/api/redir/...`).

## Remoção de marca d'água e melhora de resolução (12/11)

Abre pelo cartão **Remover marca d'água** na Central ou pelo botão **Marca d'água** no grupo *Ajustes da imagem*. É uma tela própria, separada do editor.

1. **＋ Fotos**: uma foto ou a galeria inteira (pode arrastar).
2. **Pincel (B)** por cima da marca, com folga. Ele escaneia sozinho: letras em vermelho, símbolos em laranja. Clique numa parte (na foto ou na lista) para desligar o que não é marca. **Borracha (E)** tira da pincelada. **Proteger (P)** pinta em azul o que nunca pode mudar (rosto, detalhe importante). `[` e `]` mudam a ponta; roda do mouse dá zoom; botão direito arrasta.
3. **Remover marca desta foto**: 8 motores concorrem e o seletor escolhe o melhor:
   - *Tirar a camada*: recupera a foto de baixo da camada semitransparente pela conta J = (I − a·W)/(1 − a). São pixels reais, sem borrar.
   - *Frequências*: tom do entorno + textura fina recuperada.
   - *Partículas*: cor dos vizinhos + textura em espelho de fora da borda.
   - *Telea* e *Navier-Stokes* (OpenCV), e *Clonagem* (carimbo + pincel de recuperação).
   - *LaMa* (rede neural; só aparece com `torch` instalado e `modelos/big-lama.pt`).
   - *Várias fotos*: pixels reais de outra foto do mesmo cenário.
4. **Antes / Depois / Confiança** (segure ESPAÇO para comparar). Na Confiança, verde = recuperado, amarelo = estimado, vermelho = inventado.
5. **👍 / 👎** em cada resultado ensina o seletor. Fica em `aprendizado/marca_experiencias.jsonl`, pesa 5× e nunca é apagado.
6. **Executar em todas**: a marca da foto de exemplo é procurada em todas as fotos, primeiro na mesma posição e depois na foto toda, em escalas de 75% a 133%, inteira ou em parte. Cada cópia é confirmada pela "prova da camada" (a forma tem que bater), para não apagar textura parecida.
7. **Resolução**: original, 2× ou 4× (rede FSRCNN em numpy puro, roda em qualquer computador). Depois: **Baixar**, **Baixar todas** ou **Usar na página** (abre no editor para virar site).

Regras fixas: nada muda fora da área da marca; a área protegida não é tocada; se a marca passa por um rosto (com `modelos/face_yunet.onnx`), o motor que inventa pixels não é aplicado sozinho.

Banco de testes: `python testar_marca_dagua.py 2000` mede contra a foto verdadeira com 5 atacantes (texto, logo colorido, mosaico diagonal, contorno/sombra, JPEG/degradê/textura). `--treinar` retreina o seletor e `--avaliar --inicio 100000` testa em cenários novos.

## Novidades de 12/11 (noite) — R8 a R14

- **Analisar não desfaz o que você fez (R8)**: analisar de novo a mesma página mantém todas as suas marcações e ajustes finos; da análise nova só entra o que é novo de verdade (aparece com ✦ novo). O que você apagou não volta (fica em `saidas\<trabalho>\apagados.json`). O **cérebro do CIS** (`cerebro_cis.py`, `aprendizado\cerebro_cis.json`) é um grafo: cada vez que você mantém, apaga, esconde ou muda uma detecção ele reforça as ligações (situação → ação); regras nascem das ligações fortes e ele dá a opinião dele sobre cada detecção nova (Aprendizado → 🕸 Cérebro que decide).
- **Atualizar (só o que mudou)**: compara com o último envio e refaz só o que mudou + o que encosta nele (efeito dominó). Esferas que não mudaram mantêm a calibração. Medido: 1 mudança 22 s (antes 361 s); sem mudança, resposta na hora.
- **Arrastar sem travar (R9)**: as marcações só são desenhadas na parte visível da imagem (zoom 8×: 0,5 Mpx em vez de 20 Mpx). Painel do site: **⏸** pausa as animações do site; **🧠** tabela de uso de RAM + **Economia de RAM** (menos pixels nas marcações e o site pausa sozinho enquanto você arrasta/pinta).
- **Carregamento automático**: componente "Carregando" (grupo Interações) com forma, estilo, cor, texto, %, tempo mínimo/máximo e saída editáveis. "Todas as páginas" faz ele entrar em toda página do projeto; apagar/esconder numa página tira só dela; desligar "todas as páginas" na origem tira das outras.
- **Celular/tablet em pé (R11)**: com a prévia de celular ou tablet escolhida aparece "em pé: deixa / gire seu celular / forçar deitado". Só age em aparelho de toque (no computador nada muda).
- **Pincel mágico (R12)**: passa de novo DEPOIS de tirar as esferas (o fundo copiado já está limpo) e continua as linhas que atravessam a área apagada (erro na linha caiu de 63 para 13 nos testes). Ordem das ferramentas no gerador: tirar fundo → paleta → pincel mágico → texto trocado → linha do percurso → esferas/efeitos → fundo → pincel 2ª passada → camadas.
- **Placa de vídeo ou processador (R6)**: Configurações → "Processar com": placa de vídeo (CUDA, padrão; se não tiver NVIDIA usa o processador sozinho) ou processador. Fica em `config\dispositivo.json`.
- **Janela e atalho (R13)**: fechou a janela do CIS = o servidor sai em até 2 minutos (12 s se fechou de verdade; recarregar a página não fecha). O instalador cria o atalho com o ícone e o nome do CIS (pythonw, sem janela preta) na Área de Trabalho, no menu Iniciar e na pasta do programa (`instalador\atalhos.ps1`).
- **Ferramenta Texto (R14)**: clique num texto (achado ou marcado) e a caixinha abre EMBAIXO dele. Digite: as letras que mudaram são refeitas no mesmo estilo (fonte parecida achada desenhando o mesmo texto nas fontes do computador, mesmo tamanho, cor, peso, inclinação e contorno); as que não mudaram ficam com os pixels de verdade, com o mesmo espaçamento. Arrastando por cima das letras ele diz se pegou o texto inteiro ou letras inteiras (pedaço de letra vira a letra toda). **📚 Aprender esta fonte** guarda a fórmula e as letras de verdade no **banco de fontes** (`aprendizado\fontes_cis.json` + `aprendizado\fontes_glifos\`), usado em qualquer texto depois.
- **Efeitos que o CIS não conhece (R14)**: na análise, botões/listas/cartões são conferidos com a simulação de CSS; os que nem o melhor desenho explica ficam com ⚠ no painel. **🔬 Aprender este efeito** (ou marcar um que você achou interessante) simula centenas de cenários (gradiente, borda, cantos, brilho por fora e por dentro, sombra, reflexo) e confere no navegador de verdade até bater; a receita CSS entra no site e vai para `aprendizado\efeitos_aprendidos.json` / `.md` (lista, fórmula, receita e regra) e para o cérebro. Limite honesto: o botão neon em pílula da página de teste ainda fica "desconhecido" (16,5 dB).


## Marca d'água: receitas, variáveis e oficina interna (15/11)

- **Receitas encadeadas** (`receitas_marca.py`): vários motores em sequência, cada um sobre o resultado do anterior (ex.: carimbo → carimbo de novo no que sobrou → camada no resto). Letras: C camada, F frequências, P partículas, T Telea, N Navier-Stokes, X clonagem, O tons e cores, G grupos, L LaMa, K carimbo. Áreas: m marca inteira, r o que sobrou, o parte opaca, b borda.
- **Tudo é variável** (`variaveis_marca.py`): 120 variáveis no catálogo (raio, borda, textura, limiar do que sobrou, prova do carimbo...). Cada passo carrega as suas: `C:r{hf=0.9;borda_px=2}`.
- **Oficina interna** (`oficina_marca.py`): enquanto o CIS está aberto e você não está usando, ela monta cenários com resposta conhecida, testa receitas (ordem + variáveis), cria receitas novas (troca a ordem, repete, muda variáveis, cruza) e só põe no livro o que ganha do motor sozinho. Pausa/liga no painel 📈 Aprendizado. Estado em `aprendizado/oficina_marca.json`.
- **Juiz às cegas**: a oficina confere em cada cenário se o juiz teria escolhido certo sem ver a resposta. A receita só substitui o jeito de sempre quando ele acerta 70% em 30 cenários ou mais; antes disso ela aparece como opção.
- **👎 Tá errado: outras combinações**: monta combinações novas para a foto aberta; o 👍 numa delas vira voto da receita (e a oficina continua dela); o 👎 tira a receita daquela situação.
- **Grafo no formato do cérebro** (`gep_cis.py`, contrato GEP V1): motores, variáveis, receitas, situações, episódios da oficina e os seus 👍/👎 em `E:\NERAEL_GEP\cis.gep.sqlite`. O CIS não escreve no cérebro.
- **LaMa ligado**: `.venv\Lib\site-packages\zz_torch_do_projeto.pth` usa o torch do ambiente do projeto (apagar o arquivo desliga).
- Laboratório de fora (mais rápido, vários processos): `python testar_receitas_marca.py buscar 6 100 --proc 2` e `validar 300`.

## Site pelo link, efeitos dos vídeos e ajustes de tela (15/11, noite)

- **A partir de site → link**: o cartão "A partir de site" (e o botão Importar site) abre uma caixa: cole o link e clique "Abrir e replicar". O CIS abre a página no Edge sem janela (depois do JavaScript), copia HTML, estilos, imagens e fontes para `site_original\` (scripts saem da cópia; a lista fica em `scripts_originais\lista.txt`), tira a foto da página, mede botões, campos e títulos e abre no editor. O estilo do site (fontes, cores, efeitos, blocos) vai para `site_original\estilo_aprendido.json` e para o grafo do CIS (`E:\NERAEL_GEP\cis.gep.sqlite`). Código: `baixar_site.py`. Ainda dá para escolher a pasta de um site, como antes.
- **Efeito dos vídeos** (ferramenta nova, componente `efeito_video`): os 27 efeitos reproduzidos dos vídeos marcados para o CIS ficam em `web\efeitos_videos\` (catálogo em `catalogo.json`). Marque a área, escolha o efeito; matiz, saturação, brilho e forma do recorte fazem as variações. O efeito vai junto na pasta `efeitos\` do site gerado/exportado.
- **Tela**: a imagem ficava espremida à direita com uma faixa preta (o visor ia para uma 2ª coluna do grid); a legenda de cores de baixo cortava a 2ª linha; o site importado deixava o quadro vazio. Corrigidos (bloco `ajustes-design-15nov` no `web\index.html`).
- **Servidor**: fila de conexões 5 → 128. Com o CIS ocupado, a página pedia muitas imagens juntas e várias eram recusadas (imagens quebradas e fundo faltando no site).
- **Régua com imagem estreita** (ex.: tela de celular de 218 px): o Edge sem janela não abre menor que ~500 px e a foto do site saía com o canto ampliado; agora fotografa maior na mesma proporção e reduz (`avaliar.py`).
