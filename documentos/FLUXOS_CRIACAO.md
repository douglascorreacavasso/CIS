# CIS — três fluxos de criação e edição

Atualização: 13/12/2026. Douglas Corrêa Cavasso.

Abra o CIS local pelo inicializador existente. A central de projetos oferece três caminhos, compartilhando o editor, histórico, componentes, prévia e exportação. Os modos não são três motores independentes.

## 1. Imagem → site
1. Na central, selecione **A partir de imagem** e escolha PNG, JPG ou WEBP.
2. Confira a imagem à esquerda. O rascunho é gravado e vinculado à página.
3. Clique em **Analisar**. O motor existente detecta elementos e produz HTML/CSS/JS. Corrija as caixas, tipos, textos, links e efeitos no editor.
4. Clique em **Atualizar**, confira a prévia e simule desktop/celular.
5. Salve o projeto e exporte o ZIP. Abra o index.html extraído; confira os elementos e links. A aparência e os efeitos detectados precisam de conferência humana.

## 2. Editar site existente
1. Selecione **A partir de site** e escolha a pasta local com HTML ou informe uma URL que você tenha autorização para copiar.
2. O CIS preserva arquivos importados em site_original, captura a página, mede elementos reais e reconstrói uma versão editável.
3. Na tela única, alterne **Editar / Site**. Selecione elementos, altere textos, cores, links e efeitos; Atualizar aplica as alterações.
4. A aba Código permite editar o HTML/CSS/JS da versão reconstruída; use Aplicar para prévia e Gravar no site para persistir. Atualizar pode substituir código manual (há cópia index_editado.html).
5. Para editar sem reconstruir, clique em **Arquivos** na barra do modo Por site. Escolha um HTML, CSS ou JS, edite, salve e exporte o ZIP da cópia. Os recursos e as demais páginas importadas são mantidos em site_editavel; site_original permanece intacto. A prévia é estática e isolada (sem executar scripts ou formulários). Arquivos de texto UTF-8 de até 2 MiB são editáveis; os demais recursos continuam no ZIP. Teste os scripts do site exportado separadamente.
6. Salve e exporte o resultado pelo caminho correspondente. A importação não altera o site original nem publica mudanças na hospedagem. A reconstrução não preserva necessariamente scripts, rotas, autenticação ou serviços de backend; o botão Arquivos é o editor separado do código-fonte estático importado. Use Edge/Chrome/Chromium ou Node + Playwright com navegador instalado.

## 3. Criar do zero
1. Selecione **Novo projeto — Do zero**.
2. Escolha tamanho, fundo e degradê; clique em Criar a página em branco. O fluxo espera o rascunho antes de gerar e não usa o reconhecedor automático de imagem.
3. Adicione elementos pela biblioteca e ferramentas manuais, marque links e efeitos e clique em Atualizar. Use Editar/Site para alternar entre desenho e visualização.
4. Salve e exporte. É possível adicionar páginas ao mesmo projeto, inclusive misturando modos.

## Homologação
- Teste automatizado: `python -m unittest discover -s testes -p test_fluxos_site.py -v`.
- O teste usa servidor local, uma imagem sintética PNG e uma pasta HTML de exemplo; verifica geração, edição persistente, reabertura e conteúdo do ZIP. Requer dependências Python, Tesseract e navegador compatível. Execute em uma cópia de teste; os motores podem registrar aprendizado na cópia.
- Validação manual: abra cada cartão da central, cancele e reabra a entrada, altere componentes, confira a prévia, salve, reinicie e reabra. Exporte e confira fora do CIS. Teste duas páginas com o mesmo nome e a remoção de todos os elementos.
- Sem resultados de execução ou capturas reais nesta revisão: não declarar os três fluxos homologados antes de executar os testes e registrar evidências visuais.

## Revisão de continuidade — 13/12/2026
- A exportação rejeita páginas sem site gerado e IDs duplicados, em vez de interromper a conexão.
- A importação rejeita caminhos inválidos e duplicados; o medidor não sobrescreve um arquivo original com nome coincidente.
- A prévia da cópia e o acesso direto a arquivos importados têm política de isolamento (scripts desativados). A exportação mantém o código.
- Testes adicionais: `python -m unittest discover -s testes -p test_importacao_site.py -v` e `python -m unittest discover -s testes -p test_site_fonte.py -v`.

- Respostas atrasadas de geração, importação e abertura não substituem uma entrada mais recente; exportação solicita atualização das alterações visuais pendentes da página ativa. Atualize as outras páginas antes de exportar.

### Capturas reais de homologação
Execute `python -m pip install playwright`, `python -m playwright install chromium` e `python testes/evidencias_fluxos.py` em uma cópia com dependências. O roteiro abre o navegador real, percorre os três cartões, importa fixtures, salva uma alteração na cópia original e captura a interface em `evidencias-fluxos/`. As imagens só existem quando a execução terminar; não são mockups. A homologação da inserção e edição manual de componentes continua separada.

### Interfaces modernas sem neon
Botões de ação com preenchimento uniforme, contraste local e texto central de OCR confiável preservam a caixa mesmo sem brilho ou borda. A evidência não confirma que a ação existia no original; configure o destino no editor. Campos com rótulos reconhecidos passam a usar tipos HTML nativos (e-mail, senha, telefone, busca e URL). Os demais continuam texto. Nenhum envio de formulário ou backend é inferido. Testes: `python -m unittest discover -s testes -p test_interface_modern.py -v`.

### Medição de sites importados
A medição agora considera o viewport final da captura, recorta caixas parcialmente fora da tela e reconhece controles ARIA (`role=button/link`). Registra sombra, posição, cursor, z-index e duração de transição como evidência do DOM, não como prova do efeito em hover. Tipos nativos conhecidos dos inputs são preservados; a análise não copia valores preenchidos dos campos (o arquivo original continua intacto). A reconstrução ainda não replica o backend nem todos os controles especiais.

### Hierarquia visual e efeitos sugeridos
Na aba Estrutura, após gerar/atualizar, aparece uma árvore dos elementos e grupos prováveis de formulário. Um container só recebe um filho se praticamente o contiver e tiver área maior; sobreposição parcial não cria parentesco. As sugestões de foco, realce e zoom são metadados consultivos, não mudam efeitos já escolhidos, nem simulam o backend. A lista usa até 2.000 elementos válidos e não modifica a malha visual. Teste: `python -m unittest discover -s testes -p test_hierarquia_ui.py -v`.

### Relevo visual e responsividade
A aba Estrutura registra sombras CSS medidas e pistas de sombra em capturas (gradiente exterior em pelo menos dois lados, fundo estável). São indícios de relevo 2D, não profundidade física nem prova de ordem de camadas. A geometria e os efeitos originais não são alterados. No plano móvel, janelas de recorte próximas das bordas respeitam o limite de ampliação e o corte para evitar repetição não invade uma região ocupada. Capturas verticais continuam sem divisão. Testes novos: `test_profundidade_ui.py` e `test_layout_responsivo.py`.

### Formulários sem contorno
A estrutura também propõe grupos sem painel explícito quando existem dois ou mais campos alinhados verticalmente, com dimensões e intervalos próximos, e um botão de ação logo abaixo. A aba Estrutura lista os grupos e seus campos e ações. Não são criados containers no HTML nem destinos de envio automaticamente; a hipótese precisa de conferência.

### Camadas, estilos e interação acessível
A estrutura lista sobreposições parciais de caixas (não estabelece a ordem das camadas), degradês, transparência, desfoque de fundo, animações e popups declarados no DOM. Esses estilos são dados de diagnóstico, não efeitos reconstruídos automaticamente. Nos sites gerados, botões nativos usam a ativação de teclado do navegador; controles personalizados sintetizam um único clique, sem interceptar a digitação dos campos. Foco visível e preferência de movimento reduzido são respeitados nos controles e no motor principal. O roteiro Chromium inclui captura móvel e teste de Enter/Espaço quando há botão nativo na amostra.

### Reconstrução de estilos medidos
No modo **Recriado**, botões, campos, cartões e painéis importados do DOM podem usar propriedades CSS computadas: cor, degradê, borda, raio, sombra, opacidade e desfoque de fundo. O motor converte medidas em px para cqw e aceita somente valores visuais restritos, sem URLs ou CSS arbitrário. Modos Fiel/Misto e a escolha explícita de manter desenho permanecem intactos. Efeitos manuais/aprendidos têm prioridade. Isso não recupera eventos, menus ou animações originais; fundos com transparência podem diferir quando o fundo reconstruído não coincide.

O roteiro de evidências também importa uma página com botão de degradê, opacidade, borda e vidro, verifica propriedades computadas na reconstrução e salva `05-estilos-original.png` e `06-estilos-reconstruido.png`. A escala das medidas usa a largura original da captura, inclusive quando a imagem foi reduzida para análise.

### Menus funcionais declarados
Controles importados com `aria-haspopup=menu/true` e `aria-controls` apontando para um popup têm seus rótulos e links coletados sem executar cliques. A reconstrução abre um menu local com navegação por teclado, Escape e clique externo; somente destinos HTTP/HTTPS explícitos são habilitados. Links relativos, âncoras e ações JS não recuperadas ficam desativados (o site-fonte mantém o código). Botões originalmente desativados não disparam ações. Escolhas manuais de ação ou link de projeto prevalecem. O roteiro Chromium verifica o menu aberto e fechado e gera `07-menu-aberto.png`.

### Submenus declarados
A importação percorre popups associados por ARIA em até quatro níveis (80 itens no total por controle), evita ciclos e não repete opções internas no menu pai. O runtime oferece navegação por níveis, Voltar, seta esquerda e restauração de foco, mantendo os destinos não recuperáveis desativados. O teste Chromium abre um submenu, verifica o link e retorna ao acionador antes de fechar. A aparência original dos popups e seus eventos JS não são reproduzidos automaticamente.

### Correção de submenu e comparação quantitativa
Na execução 49229367491, os testes unitários e HTTP passaram, mas o Chromium não encontrou o link do submenu depois do clique. A correção trata o clique externo na fase de captura, antes de renderizar e remover o botão anterior; também evita rolagem involuntária ao restaurar foco. A regressão verifica mouse, teclado, retorno de foco e fechamento externo. O novo `comparar_capturas.py` calcula erro absoluto médio RGB, porcentagem de pixels diferentes e porcentagem com desvio superior a 20, em capturas de dimensões idênticas, sem redimensionar. O roteiro publica `comparacao-estilos.json`; as métricas não implicam aprovação visual nem medem equivalência funcional.

### Mapa localizado de divergências
A execução 49273868208 passou nos testes unitários e HTTP, mas interrompeu o roteiro Chromium por falta da raiz do projeto no caminho de importação Python. O roteiro agora resolve essa raiz antes de importar o comparador. O relatório JSON ganhou métricas por canal RGB e grade de até 8×8 regiões ordenadas por quantidade de pixels com desvio superior a 20. A imagem `09-mapa-divergencias.png` marca desvios de 21–80 em amarelo e 81–255 em vermelho. A grade cobre todos os pixels sem sobreposição; o mapa não identifica sozinho a causa da divergência. O teste de submenu permanece obrigatório.

### Comparação de geometria e proteção contra regressão localizada
A execução 49276692225 concluiu com sucesso a integração dos três fluxos, incluindo o roteiro de submenu e o comparador. O comparador agora mede posição XY, dimensões WH e IoU (interseção sobre união) de caixas correspondentes medidas no mesmo viewport. O roteiro Chromium grava `geometria-botao.json`. A função `avaliar_candidato` compara duas versões com a mesma referência e rejeita um ganho médio que esconda regressão regional acima de 1 ponto RGB de MAE ou 1 ponto percentual de pixels divergentes; também exige redução de MAE global sem aumento da taxa global de divergências. Trata-se de um filtro conservador, não de homologação, e não altera automaticamente os arquivos. Os testes incluem uma melhora global que esconde um defeito local e um candidato idêntico.

### Tipografia medida no DOM
A execução 49281465866 confirmou os testes geométricos e o roteiro Chromium. No modo Recriado, controles importados passam a usar tamanho, família local/genérica, peso, estilo, espaçamento entre letras, altura de linha e alinhamento de texto medidos, em vez de impor sempre a tipografia neon do gerador. A fonte não é baixada nem incorporada; se estiver ausente, o navegador usa a alternativa disponível. O rótulo herda o peso medido e não recebe a margem artificial. O roteiro testa peso e tamanho proporcional e publica `tipografia-botao.json`. Modos Fiel/Misto e efeitos aprendidos não são alterados por esta regra.

### Espaçamento interno dos controles
A execução 49289556781 aprovou o roteiro tipográfico anterior. No modo Recriado, controles importados agora usam padding medido nos quatro lados, gap e alinhamento flex quando declarados, alinhamento de texto e quebra de linha do rótulo. A tipografia medida não é apagada nem reduzida automaticamente pelo ajuste legado de texto ao redimensionar. A regra vale apenas para CSS medido; o comportamento de ajuste anterior continua nos outros controles. O Chromium verifica padding proporcional, alinhamento, quebra e preservação do tamanho após resize, e publica `espacamento-botao.json`. Não reproduz layouts flex complexos de múltiplos filhos nem garante fontes indisponíveis.

### Auditoria em escala de referência
O teste 49304609413 aprovou os testes unitários e HTTP, mas o Chromium serializou `justify-content` como `flow-start`, não `flex-start`. O roteiro aceita essas representações equivalentes e verifica a posição física do rótulo em relação à borda/padding, sem ignorar desalinhamentos. O diagnóstico anterior também mostrou palco com 960 px dentro do viewport de 1440 px: o encaixe na altura alterava a escala. O parâmetro opcional `?cis_auditoria=1` desativa esse encaixe, posiciona o palco em (0,0) com largura do viewport e suprime o painel de ajuda e animações principais para comparação. Não muda a apresentação padrão. O Chromium produz captura, mapa e relatório geométrico separados nessa escala. A comparação deve usar viewport e rolagem equivalentes à referência; ainda não garante correspondência visual ou correção automática.

### Calibração geométrica experimental e reversível
A execução 49327634808 confirmou a auditoria alinhada e os três fluxos. O módulo `calibrar_geometria.py` ensaia no navegador até três candidatos (posição, dimensões, combinado) usando a caixa correspondente do DOM original e a reconstruída, somente em auditoria. Deslocamentos abaixo de 0,5 px ou acima de 32 px e IoU abaixo de 0,5 não são corrigidos por esse procedimento. Cada alternativa é capturada e avaliada pelas métricas globais e regionais, com requisito adicional de não piorar IoU. O estilo anterior é restaurado em `finally`; nada é gravado no site. A evidência real `calibracao-real.json` pode não ter candidatos se a geometria já estiver próxima; um controle positivo separado desloca um botão em 12 px e exige recuperar sua posição e restaurar o estado anterior. Os limiares são iniciais e nenhuma alternativa é homologada automaticamente.

### Calibração experimental de cores e acabamento
O novo `calibrar_cores.py` mede propriedades computadas do original e testa grupos de fundo (cor e degradê), texto, cores de borda, sombra e opacidade, isoladamente e em combinação. São no máximo seis alternativas, com lista restrita de propriedades e valores, sem URLs ou CSS arbitrário. O Chromium renderiza cada candidato, compara capturas globais/regionais e exige que a geometria do controle seja preservada. O atributo style original é restaurado entre alternativas e ao final. O roteiro grava `cores-real.json`, `cores-controle.json` e capturas por tentativa; o controle positivo altera a cor de fundo de um botão e exige recuperar a aparência original. Ainda é um ensaio de auditoria, não um ajuste persistente do projeto nem um mecanismo de reconhecimento de cores exclusivamente por imagem.

### Calibração conjunta de componentes
As execuções 49328565294 e 49331064042 confirmaram os testes geométricos e cromáticos anteriores. O módulo `calibrar_conjunto.py` combina os dois motores em até seis controles correspondentes informados explicitamente. Ensaia correções individuais, combinadas por controle e uma alternativa global (até 19 candidatos). Cada ensaio parte do estilo original, mede regressões por região, exige IoU não inferior em todos os controles e preservação geométrica dos que não recebem ajustes de posição/dimensões. Contêineres compartilhados ou aninhados são rejeitados. O estado é restaurado mesmo em falha. O roteiro publica `conjunto-real.json` e `conjunto-controle.json`, incluindo teste positivo com dois botões, um deslocado e outro com cor errada. Nenhum ajuste é persistido ou homologado automaticamente; não há correspondência inferida exclusivamente por imagem.

### Correspondência automática conservadora
A execução 49338539122 aprovou a calibração conjunta anterior. `correspondencia_ui.py` coleta controles visíveis no DOM de referência e na reconstrução alinhada, sem ler valores de campos. Associa botões e campos por papel e rótulo normalizado único nos dois lados, com IoU mínimo de 0,5 e ID válido exclusivo. Rótulos repetidos, ausentes, caixas distantes e papéis incompatíveis são recusados e registrados. Até seis correspondências alimentam o motor conjunto sem seleção manual; a evidência `correspondencias-dom.json` registra candidatos e recusas. O teste Chromium usa a correspondência automática da página importada. Não reconhece correspondências em imagens sem DOM, não resolve ambiguidades por suposição e não grava correções permanentes.

### Correspondência visual no fluxo imagem → site
`correspondencia_visual.py` utiliza caixas já detectadas na imagem e busca o recorte correspondente na captura alinhada, em escala idêntica, por correlação normalizada em tons de cinza. Exige textura, similaridade mínima 0,80, separação de 0,06 entre picos distintos e IoU mínimo 0,65 com um único controle reconstruído do mesmo tipo. Recusa repetições, caixas incompatíveis e associações muitos-para-um. Até seis hipóteses podem alimentar a calibração geométrica; nenhum CSS ou comportamento é inferido da imagem. O teste positivo sintético comprova deslocamento e ambiguidade; o roteiro do fluxo real publica `correspondencias-imagem.json` e captura alinhada, podendo recusar todas as correspondências quando a reconstrução não é suficientemente semelhante. Não é detecção visual global nem homologação automática.
