# CIS — ARTESÃO: observação de links R1 (24/12/2026)

**Candidato, sem promoção.** IDs aprovados: 01, 02, 03, 07, 08, 10, 11, 12, 13, 14, 17, 27.

## Resultados e escopo
- 12/12 documentos de entrada públicos responderam HTTP 200; robots permitia a coleta limitada do documento. Isto não comprova que o jogo funciona, que o URL oferece licença de reutilização, nem que a interface foi vista.
- Primeira execução: 12/12 resultados negativos, preservados no diário como falha de operação, não como evidência de site inválido. A mensagem de progresso com seta Unicode do CIS falhou na saída CP1252. A falha foi reproduzida sem rede.
- Segunda execução: 12/12 observações candidatas aceitas pela entrada nativa `baixar_site.arquivos_do_link`, `capturar` e `estilo_do_site`, a partir exclusivamente de contagens e descritores genéricos previamente observados; nenhuma nova requisição. Cada recibo nativo: 2 arquivos temporários neutros, 0 recursos, 0 scripts. Os arquivos temporários foram removidos. Não houve captura visual, execução do jogo ou reprodução de fontes/assets/áudio.
- O histórico de aprendizagem candidato isolado (`diario_aprendizado.registrar`) preserva os 12 eventos negativos e 12 positivos limitados à observação, com 16 nós analíticos. Sem GEP produtivo, sem treinamento de rede produtiva, sem importação dos nós. 
- A rotina integral de clonagem nativa faz downloads de dependências; por isso foi usada somente com adaptadores restritos aos descritores, sem coleta de recursos nem geração de HTML público reproduzido.
- A primeira coleta respeitou HTTPS público, robots com falha fechada, limite de 1,5 MB/documento, atraso por origem, sem redirecionamento, sem cookies e sem executar JavaScript. Nenhum HTML bruto ou texto de página foi retido. A prova pública contém somente IDs, estados, contagens e hashes.
- Não havia processo CIS ativo nem lock de execução contínua antes da auditoria; o lote concluiu. A coleta contínua de 500 referências anterior (143 tentativas: 28 aprovadas, 55 rejeitadas, 60 bloqueadas) é separada.

## Correção de codificação (proposta mínima testada)
O progresso da rotina nativa usa o caractere U+2192. Para executar um processo candidato Python, configurar `PYTHONIOENCODING=utf-8:backslashreplace` e iniciar com `python -X utf8 ...`. Esta opção corrige o canal de logging e não altera o conteúdo ou a lógica de captura. Não relançar clonagem integral de sites proprietários. 
O arquivo `test_utf8_progress.py` é uma regressão autônoma sem rede: reproduz falha CP1252 estrita no stream e no subprocesso e confirma o fluxo completo preservando a seta no UTF-8. Rodou no Windows com Python 3.14, **3/3**. A execução nativa dos 12 itens também completou em UTF-8 a partir dos descritores, sem rede. A instalação não foi alterada.

## Provas de integridade
- Fonte nativa baixar_site.py: SHA256 `76cc7085ab78ff7410c1dd91d5b41a619eb677839c94612bf33b2b7ee4a22192`
- Recibo da coleta inicial: SHA256 `ec996e95bd14698511a3d3d3809e7156e49f0497703f945d879116e1504d41f7`
- Recibo replay: SHA256 `0b2429058b467c4ee62595382bcf8c7347fb3c67863a89c35c2bc594c22aafc3`
- Grafo candidato isolado: SHA256 `490095519f96c32fcb0bc7f5c1d0488dcf5d7674f39a60948af1c5dee76428e5`

`receipt-sanitized.json` contém a projeção sanitizada por ID, com hashes originais (não é o recibo integral). 

## Próxima etapa: referência visual
A árvore local contém `imagem_robusta.ler` (leitura robusta de imagem), `correspondencia_visual.localizar` e `parear_imagem` (pareamento de imagem). Avaliar a capacidade em capturas previamente fornecidas/autorizadas, sem recuperar assets de terceiros. Comparar descritores de composição e controles com referências originais próprias, registrar erro por elemento e aprovar somente contra evidência visual independente. Não alegar clone visual, precisão de gameplay ou aprendizado de design a partir das contagens de páginas de entrada. 
