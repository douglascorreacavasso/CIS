# CIS — R2 auditoria de compatibilidade da janela integrada

Estado: R1 opcional preservada, atalho normal não modificado. O requisito de continuidade do perfil existente não está homologado. Revisão local do fonte instalado no commit 9ce3f8a7a2952070e3f766a3583736d5a195f8f7.

- `cis.py` inicia o servidor local e aceita `--sem-janela`; o backend usa loopback e, em modo normal, acompanha pings para encerrar quando nenhuma janela estiver ativa.
- `plataforma.py` 70–82 usa Edge/Chrome `--app` no perfil de navegador padrão de propósito, com comentário explícito sobre preservação da continuidade de favoritos, posições e salvar no mesmo arquivo.
- 46 ocorrências de localStorage em dez módulos do editor/interface (editor 21, grupos_ferr 4, jogo_site 2, marca 2, ram 5, redirecionador 2, tela 4, texto_editar 2, tour_inicio 2, ui_nova 2). Somente código, sem acessar valores, perfil, sites ou projetos pessoais.
- R1 usa WebView2 com armazenamento separado `webview-preview`. Passar teste de persistência no novo perfil não demonstra que o perfil original foi preservado. A continuidade de eventuais permissões de arquivos também não foi comprovada; a inspeção desses módulos não encontrou chamadas explícitas showSaveFilePicker/showOpenFilePicker/IndexedDB.
- Nenhuma migração de perfil, leitura de dados pessoais, execução do servidor real, alteração de atalho, código instalado, ARCH-NEURAL, NERAEL ou tema global. A janela R1 segue como candidato opcional, sem promoção.
- Para concluir: definir uma migração seletiva e reversível de estado do CIS, aprovada pelo usuário, ou outro host que reutilize exatamente o perfil sem copiar/ler dados alheios. Homologar fluxo de projeto sintético e reinício, download/salvamento, autoencerramento, abrir/minimizar/maximizar/fechar e estética antes de mudar o atalho.

R1: https://github.com/douglascorreacavasso/CIS/tree/51677897c0bd232d7c75d264ae011b5a8b354abd/experiencias/ui-frameless-host-r1-20261225
