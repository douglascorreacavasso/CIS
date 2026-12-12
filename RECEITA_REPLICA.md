# Receita da réplica (o que aprendemos na imagem 12, para usar em todas as páginas)

Escrita em 09/11/2026 a partir das correções do Douglas. Vale para qualquer objeto luminoso (neon + vidro), não só esferas.

## 1. Antes de mexer: olhar
- Fazer a **lupa** (recorte ampliado da original ao lado do gerado): `testes\lupa.py`.
- Quando aparecer um defeito, ligar/desligar camada por camada para achar a causa: `testes\camadas_print.py <id>`.
- Medir a cor anel por anel original × gerado: `testes\medir_tom.py` (`testes\print_e_medir.ps1`).
- Trabalhar na **resolução cheia** da imagem (Full HD ou mais). Nada de reduzir para extrair desenho.

## 2. Esfera (fórmula do Douglas)
Camadas, de baixo para cima:
1. **Corpo**: cores tiradas do "vidro" sem desenhos (fundo estimado por abertura morfológica) anel por anel. **O centro é escuro/preto.** Nunca pintar cor no centro. (`vetorizador.perfil_fundo`)
2. **Malha 3D** (`web\esfera3d.js`): teia de triângulos **grandes e curvos** (geodésica de 162 nós, nós deslocados, ~35% das arestas tiradas; arestas são arcos sobre a esfera), girando devagar.
   - Linhas: nuvem larga e fraca atrás + aura intensa na cor (um pouco mais clara) + fio claro por cima.
   - **Somem indo para o centro** (translúcida no meio), fortes na beirada; a luz começa a acender já a ~15% do raio.
   - Pontos de luz nos nós; alguns maiores, com anel.
3. **Cor por lugar**: mapa de cor neon tirado da própria esfera (`vetorizador.mapa_cores`, peso = brilho³, saturado e estourado). A vermelha tem 3 tons (laranja no alto, vermelho embaixo, rosa à direita); as outras são de uma cor só. Linhas, nós, faixa interna e aro usam a cor do lugar.
4. **Faixa de luz por dentro da borda** entrando bem para dentro, num tom um pouco mais claro da cor do lugar; **aro** com faixa intensa na cor + fio claro.
5. **Símbolo e letra**: extração de **luz** pixel a pixel = imagem − corpo que o site desenha por baixo; PNG com alpha = luz; somado com `mix-blend-mode: plus-lighter`. Assim corpo + luz = imagem original (traço fino, branco do miolo e aura colorida exatos). Janela segue a distância ao traço, **só no miolo (até ~0,72–0,8 do raio)**: senão pega o brilho do aro e vira um borrão no alto da esfera. (`vetorizador.camada_emissao`)
6. **Aura de fora**: é a da própria imagem (fica no fundo; só o disco da esfera é recriado). O motor só reforça um pouco junto do aro.
7. **Satélites**: esferas pequenas perto da grande (inclusive "setas" redondas) viram satélites; percorrem a órbita inteira no ângulo da linha da imagem, somem atrás da esfera; só os trechos de linha que existem na imagem são desenhados.

## 2b. Luz é SOMA, não tinta (correção de 09/11 noite)
- Toda camada de luz (malha, faixa interna, aro, símbolo, letra) é somada (`globalCompositeOperation='lighter'` no canvas + `mix-blend-mode: plus-lighter` no canvas e nas imagens). Pintar por cima cria um véu leitoso que lava a cor; somar mantém o azul saturado.
- O aro da original é **branco quente** (saturação 9–60) com halo na cor, mais forte no alto à esquerda (de onde vem a luz), macio (com leve desfoque).
- Logo dentro do aro há 2–3 **arcos de vidro** concêntricos finos, uma **malha secundária finíssima** além da grande, **linhas pontilhadas** e **pontos de luz em estrela** (núcleo branco + 4 raios).
- Centro e raio da esfera: ajustados pelo próprio aro branco (etorizador.ajustar_aro_branco), senão o aro sai deslocado alguns pixels.
- A busca do símbolo fica longe do aro (até 0,82 do raio), senão junta com o brilho do aro e some.
- Conferir com `testes\regiao_marcada.py <id> <ângulos>`: amplia a região e mede brilho/saturação raio por raio, original × gerado.

## 2c. Medir em vez de inventar (correção de 09/11, círculos vermelhos na amarela)
- **Pontos de luz**: os nós brilhantes da original ficam em lugares exatos. `vetorizador.pontos_de_luz` (top-hat da brancura, só pontos ISOLADOS, espaçados) → `pontos` no data-e4 → o motor desenha cada um no lugar, com tamanho, cor e força medidos (pisca de leve). Nós aleatórios grandes caem de 0,2 para 0,08. Pontos dentro do símbolo/letra ficam de fora (já estão na camada de luz).
- **Luz da borda setor × anel**: `vetorizador.luz_da_borda` mede, em 48 setores e 11 anéis (0,5 a 1,0 do raio), a luz da imagem sem as linhas menos o corpo. O motor soma isso exatamente. Na amarela, a faixa logo dentro do aro é vidro QUASE BRANCO (saturação ~110), não amarelo saturado (o motor antigo dava 236). O miolo não recebe nada (fica escuro).
- A mesma luz da borda é descontada do símbolo/letra (`camada_emissao(..., borda=)`), senão a estrela fica estourada (luz contada duas vezes).
- **Aro por setor**: `vetorizador.perfil_aro` dá posição, largura, brancura e cor do fio do aro. Com a luz da borda medida, o aro desenhado é só um fio fino por cima.
- **Poeira**: `vetorizador.poeira_de_luz` conta os pontinhos de 1–2 px por área; o motor espalha a mesma quantidade na superfície.
- **Órbita**: um trecho de órbita que cai dentro de OUTRA esfera grande é desenho dessa esfera, não órbita (gerava um risco azul vertical sobre a vermelha).
- Ferramentas: `testes\pontos_luz.py <id>` (marca os pontos na original e no site), `testes\medir_aro.py <id>`, `testes\camadas_print.py <id>` (agora com `sem_orbitas`).

## 2d. Calibração por mimetismo em laço fechado (correção de 09/11, marcas verdes na vermelha)
- Medir uma vez não basta: as linhas são SOMADAS ao corpo, então a cor final de cada região não é a cor do mapa. Na vermelha, as linhas das camadas interna e do aro saíam 10–15° puxadas para o rosa e todas com o mesmo brilho (o mapa forçava brilho máximo), sem a névoa laranja da esquerda/alto/baixo.
- `calibrar.py` (chamado pelo servidor depois de gerar; 5 voltas): fotografa o site (Edge, parado), compara com a original REGIÃO POR REGIÃO e corrige:
  1. mapa de cor (`eNN_cores.png`): matiz e saturação das linhas; o alpha virou a FORÇA do neon da região (alpha/255·1,6; 1,0 = normal), usada pelo motor nas linhas;
  2. névoa de luz (`eNN_nevoa.png`, 64×64, somada sobre o disco): soma a luz de baixa frequência que falta (tom + intensidade de cada lugar);
  3. luz da borda (dentro do data-e4): tira luz onde o site passou da original.
- Resultado na imagem 12 (erro médio por região, 0–255): vermelha 6,8 → 3,4; amarela 6,0 → 2,5; azul 5,3 → 2,8. Fica em `saidas\<site>\calibracao.json`.
- Medir as 4 camadas (miolo, interna, aro, aura) × setores: `testes	ons_por_regiao.py <id> [setores]`.

## 2e. Luz concentrada, não névoa (correção de 10/11)
- A luz que a calibração acrescenta NÃO pode ir como névoa (vira fumaça). Ela passa por uma máscara de fios finos fixa na vista: 170 arcos de vidro quase concêntricos (densos junto da borda), 70 riscos curtos colados no aro, 60 fios curvos por dentro (`esfera3d.js luzConcentrada`). A calibração continua acertando a quantidade de luz de cada região, mas ela aparece só onde passa um fio.
- Medido: o brilho de cada setor da beirada já batia (percentis 20/50/90 iguais); a diferença era a forma da luz.
- Tentativa que NÃO serviu: calibrar a força dos fios junto com a névoa (os dois se compensam e o erro sobe); detector de manchas médias (pegava linhas de órbita e pontas do símbolo).
- Recorte do símbolo/letra: o peso zera na beirada do recorte, senão a luz que sobra vira um quadrado claro.

## 2f. Régua de semelhança (Design2Code, local)
- `avaliar.py`: depois da calibração o servidor fotografa o site e dá nota 0–100 com visual (SSIM), cor (ΔE Lab), texto (OCR), blocos de texto achados e posição. Também grava `avaliacao.json` e `avaliacao_mapa.jpg` (original | site | onde difere). Na tela, é o chip "nota de semelhança".
- Toda mudança tem que subir a nota sem baixar nenhuma das 6 páginas: `testesvaliar_6.py`.

## 2g. Correções achadas pela régua (10/11)
- Escala das órbitas: o canvas das órbitas tem 300% da caixa (3 raios) = 9 raios; o motor usava 5 → satélites e trechos de órbita saíam 1,8× longe (bolinha em cima de "Explore", bolhas nas caixas, risco sobre a vermelha).
- Geração idempotente: "absorvida" é recalculada toda vez (antes a 2ª geração saía diferente da 1ª).
- Decoração ≠ elemento: partícula dentro de caixa/botão = ícone da caixa (fica do fundo); "botão de ícone" sem texto e redondo nas órbitas de uma esfera = satélite (fica do fundo); "botão de ícone" isolado = planeta/lua (fica do fundo, mas continua clicável com área invisível).
- Esferas médias (raio ≥ 0,03 da largura, não planeta) usam o motor V4; o ícone central (catálogo) vem por `vetorizador.mascara_icone_central` como camada de luz.
- Botão: o texto é relido também no MENOR canal (texto branco em botão colorido).
- Resultado (nota 0–100): 12: 74,2→79,4 · 14: 76,2→87,4 · 15: 89,6→90,7 · 17: 86,7→89,6 · 20/23: 88,4→88,7 (20 e 23 são o mesmo arquivo).

## 2h. Técnicas dos clonadores, melhoradas (10/11)
- **Régua v2** (`avaliar.py`): Design2Code (pareamento ótimo Hungarian/Jonker-Volgenant, Sørensen-Dice, CIEDE2000, posição) + ScreenCoder (aparência sem o texto) + pixelmatch do "AI Website Cloner" (% de pixels iguais). Melhorias: junta texto partido em dois no site; ignora o que o OCR leu mal na ORIGINAL (conf < 70).
- **DCGen** (`layout.py`): divisão recursiva por linhas de separação, mas sobre a CAMADA DE ELEMENTOS (em arte não existe faixa uniforme). **ScreenCoder**: rótulos cabeçalho/ações/conteúdo/rodapé por regra espacial. Melhoria: versão CELULAR (regiões empilhadas e ampliadas, cada uma com sua fatia do fundo; no computador nada muda). Ver no PC: `index.html?celular=1`. Grava `layout.json`.
- **Tokens de design** (skills de recriar tela): cores sem repetição (CIEDE2000 < 8), escalas de texto/raio/espaço em `cqw` → `:root{--cor-…}` + `tokens.json`.
- **Variantes** (screenshot-to-code): opção 🔀 gera camadas × texto refeito e escolhe pela nota. Medido: texto refeito perde em todas as páginas (63–76 × 80–92) → padrão = camadas.
- **Exportar** (`exportar.py`): site limpo / arquivo único / completo. Os mapas de cor/névoa vão embutidos (data:), senão aberto do disco (file://) o navegador bloqueia getImageData e a esfera perde a calibração.
- **Aprendizado com marcações** (`aprendiz_erros.py`): ✏️ marcar erro → regressão logística sobre medidas por pedaço (SSIM, CIEDE2000, pixels, brilho, saturação, matiz, detalhe fino, esfera/borda/botão/texto). Usado na régua (destaques verdes) e na calibração (até 2× mais forte nos lugares marcados/previstos). Semeado com as 7 marcações do Douglas na página 12.
- **Botões que passavam como outra coisa** (achado pela bateria sintética: 51% dos botões!): `analisador.promover_botoes` relê o texto da pílula e vira botão. No site fica CLICÁVEL com o desenho da imagem (refazer em CSS baixou a semelhança −1,4 a −3,3 nas 6 páginas — medido e revertido).
- **Idempotência**: contador de ids e sorteio do k-means zerados por geração (antes gerar 2× dava sites diferentes).
- **Bateria permanente** (`testesateria.py`): 15 unidades + páginas sintéticas com gabarito (precisão/revocação por tipo) + regressão das 6 páginas contra `testes\linha_base.json` (cai > 1,5 ponto ou visual > 0,005 = falha).

## 2i. Régua estável, pedidos do Douglas e direções (10/11 manhã)
- **Régua**: o OCR da tela inteira muda a divisão em blocos quando QUALQUER parte muda; o título NERAEL (pixels idênticos) sumia da conta e a nota oscilava ~7 pontos. Agora cada linha da original é relida no MESMO recorte nos dois lados (`avaliar.py`), e a máscara do "visual sem texto" usa só as caixas da original. Notas antigas não são comparáveis com as novas.
- **Medido com a régua estável**: motor com malha mais limpa (metade da malha fina, fios de vidro só junto da beirada, menos fios caóticos e poeira) = sobe; limitar o crescimento do desenho a 0,06 R = desce (o "risco" acima do cérebro existe na original) → voltou para 0,12 R.
- **Giro**: o motor usava o tempo em milissegundos como segundos (uma volta a cada 42 ms). Agora uma volta em ~90 s; a esfera V4 não balança mais a caixa inteira (`data-mov="fixo"`), só a malha gira.
- **Satélite**: o detector media corpo + aura + pedaço da órbita (1,5× maior, centro deslocado); `vetorizador.refinar_bolinha` acha o corpo pela borda (Hough).
- **Seta achada sozinha** fica parada no fundo (a "placa retangular" que andava); só anda se for marcada.
- **Caixa na fileira das áreas de informação** não vira botão.
- **Desenho da esfera** vai em 2× (Lanczos + nitidez leve) para não borrar quando a tela amplia.
- **Relâmpago**: a nuvem acende por dentro com a própria textura (fraco) + raio ramificado (tronco e galhos, núcleo branco fino, aura na cor), 2–3 piscadas.
- **✨ Efeitos (direções)**: `efeitos.py` + `web/editor.js`. Texto: letras achadas por top-hat, separadas por coluna, copiadas em camadas; efeito só na luz (brilho + aura), parado = igual à imagem. Objeto: girar/parado/pulsar/flutuar nos elementos de dentro; sem elemento, a área vira recorte em elipse. **Manual por imagem**: `direcoes.py` grava em `aprendizado\direcoes\<hash>.json` e reaplica ao abrir a mesma imagem (a bateria usa `usar_manual=False`).

## 3. Erros que já aconteceram (não repetir)
- Linhas grossas e aura dilatada → errado; tudo fino, aura curta.
- Cor no centro → errado; centro escuro.
- Recorte colado da imagem para a esfera → errado ("migué"); só o desenho (símbolo/letra) pode vir da imagem, e como **luz**, não como recorte.
- Linhas brancas sem a aura colorida → errado.
- Malha de células pequenas e retas → errado; grandes e curvas.
- `mix-blend-mode` não funciona dentro de `transform-style: preserve-3d` → a esfera V4 fica `flat` (o 3D é desenhado no canvas).
- `radial-gradient` sem `closest-side` estica os stops 1,41×.
- O motor JS precisa ler a configuração no bloco `.e4` (já errei e tudo ficou azul).
- Luz pintada por cima (sem soma) → véu leitoso; aro azul em vez de branco → errado.
