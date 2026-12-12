# CIS

## Contexto e histórico (22/11/2026)

*Escrito pelo Claude em 22/11/2026 (pedido do doug: cada trabalho na pasta do seu projeto, com contexto e histórico nela). Infraestrutura minha, não aprendizado do Nerael.*

- **Item da lista de domingo:** 1
- **Estado em 21/11 (levantamento):** feito, em ajuste. 21/11: passo a passo da marca d'água instalado (21NOV_cis_imagine_vida_neurobica).
- **Programa:** `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site`
- **Trabalhos do executor ligados a este projeto:** `cis_ciclos_receitas_marca` (concluído), `cis_laco_criticos` (esperando), `cis_repertorio_letras` (esperando a próxima rodada), `cis_rodada_v6` (concluído), `imagine_laco_criticos` (concluído), `ocrota_ler_fotos_cis` (concluído), `organizar_pastas_e` (?), `registro_experimentos_importar` (esperando a próxima rodada), `vigia_cis_site` (esperando)
- **Relatórios:** `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso` (pastas com a data e o nome do projeto).

### Histórico (mais novo em cima)
- 22/11: caminhos das fichas do executor atualizados para `E:\PROJETOS\...` depois da reorganização do E: de 21/11.
- 21/11: levantamento da lista de domingo (`21NOV_levantamento_lista_domingo\HISTORICO_DESTA_CONVERSA.md`).

Quem mexer neste projeto: acrescente uma linha no histórico acima (data + o que fez + onde ficou).

## 22/11 (Claude) — treino massivo da marca d'água (pedido do doug, 06:47)
- Programa: `Downloads\CIS - Clone Imagem Site\ferramentas\treino_marca_massivo.py`. Ficha do executor: `cis_marca_treino_massivo_22nov` (pesada, espera a trava; até 3.000.000 de testes; retoma sozinha; FIM em `testes\treino_massivo\FIM.txt`).
- Dados: fotos limpas do doug (`Downloads\DESAFIO IMAGENS` + entradas do CIS) com marcas postas pelo treino (texto, logo, mosaico, contorno, sujo) e a LOGO REAL das fotos do Titanic ("Photopark", molde em `aprendizado\marca_treino\logo_real_escadaria.npz`) repetida em grade com cópias cortadas na borda.
- Ciclo: testa (cenários nunca vistos) → ensina (população de receitas evolui) → treina (a cada 5 ciclos grava livro e juiz do app) → arruma (prova fixa de 300; se piorou, volta o anterior). Progresso: `testes\treino_massivo\PROGRESSO.md`.
- Galeria: `Downloads\Feedbacks\CIS - marca d'agua (treino massivo)\GALERIA_AVAL.html` (300 provas + fotos reais do Titanic; com marca | CIS | original; nota, voz, salvar arquivo). A primeira sai ANTES do treino, a segunda DEPOIS.
- Passo a passo para leigo: já instalado em 21/11 (passos 0 a 5 na tela de marca d'água).
- Arquivos do CIS mexidos: `testar_marca_dagua.py` (tipo "logo_real" e fotos limpas extras) e `testar_receitas_marca.py` (sementes novas na busca, tipo logo_real na tabela); cópias `.antes_treino_massivo_22nov`.

## 22/11 12:15 — lógica de aprendizado do treino da marca d'água
Foco no fraco (tipo de marca pior na prova e o que o doug reprovou na galeria aparece mais no treino), rodada só fica se nenhum tipo cair mais de 3 pontos, notas do doug da galeria entram no treino e no grafo, cada prova vira experiência no grafo do CIS. Vale a partir do próximo reinício do treino massivo (ficha cis_marca_treino_massivo_22nov). Galeria de aval: Downloads\Feedbacks\CIS - marca d'agua (treino massivo)\GALERIA_AVAL.html.

## 22/11 14h — documento de Domingo atualizado
Item "1 – CIS" do LISTA DESENVOLVER DOMINGO 9.00 - DESENVOLVIMENTO.docx ganhou "O que o CIS já tem a mais (pedidos de 16 a 22/11)" (12 itens: o que faz, onde fica na tela, como usar) e "O que faltava, no estado de 22/11". Backup: E:\ORGANIZAR OUTROS\PROJETOS NERAEL\_BACKUP_LISTA_DOMINGO\LISTA_DOMINGO_antes_cis_22nov.docx. Gerador: scratchpad doc_cis_extras_22nov.py. REGRA do doug: todo extra novo do CIS entra também no documento (verificar o documento → conferir o programa → acrescentar os extras), editando com a trava FORJA\TRAVA_DOCUMENTO_DOMINGO.json.

## 22/11 noite — aval do doug (sites 1–17 e marca d'água)
- Tela de aval simples: marcações do CIS em azul com o nome na imagem; arrastar = marca sua (vira 🟡 revisar, pisca com caixinha de nota opcional); V = aprovado e próximo; Enter = salvar e próximo; R = reprovado; M = mostrar/esconder. Marcações lidas de saidas\_aval\det\<nº>.json (gerar_deteccoes_aval.py). Cópias .antes_aval_simples_22nov.
- Regras novas do que é clique (revisar_analise.clicaveis_do_aval_22nov): seta sozinha, ícone de menu, fileira de categorias. Rodada v7 na fila do executor (cis_rodada_v7; monta a tela, as marcações e o meu feedback).
- Marca d'água: 29 notas do doug (FEEDBACK_GALERIA_AVAL_2026-11-22-21-43.json): fantasma/contorno 27, borrão ~22, mancha escura ~22, nenhuma aprovada. Régua do olho (testar_receitas_marca._boa_olho) concorda com ele; o treino novo usa ela (refaz a prova "antes"). O treino atual (lógica velha) subiu de 36,2% para 38,6%. Restart precisa do ok do doug.

## 23/11 noite — Fable 5.2 (pedido do doug)
- Os dois Fable pararam no limite semanal do Fable (volta 29/11 9h). Trabalho salvo em E:\PROJETOS\CIS\BANCADA_MARCA\fable (estudo da marca: folhas, oráculo, forma; NADA instalado) e E:\PROJETOS\CIS\BANCADA_CLIQUE (gabarito dos itens 1–17 + 35 telas de controle, medir.py, cache).
- Clique: o Fable deixou o código "clique pela forma" em revisar_analise.py (FORMA_23NOV). Medido por mim: completo = certos 89→125 de 163 mas inventava botões em painel cheio (tela 435: 20→50); sem "dividir" e "barra" = certos 89→109, errados 86→82, controle igual → INSTALADO assim (contrato 0 falhas). Versão completa guardada em BANCADA_CLIQUE\revisar_analise_fable_parcial.py. Backup: CIS\_backup_antes_fable_clique_23nov.
- Gerador: ação "carrossel" (a seta troca as fotos do grupo; a foto ampliada segue a atual). Ainda não dispara em nenhuma das telas 1–17 (detecção de carrossel não achou).

## 24/11 — Opus 5.5 (pedido do doug: "mude para opus e continue")
- Clique: instalado o "clique pela forma, parte 2" (só revisar_analise.py; backup CIS\_backup_antes_opus_clique_24nov). Itens 1–17: certos 109→143 de 163 (88%), errados 82→27; controle 543→450 cliques; contrato 0 falhas (conferido por mim). Faltam 20 (cartões de categoria do 12, miniaturas do 13, campos sem texto, setas 10/17). Relatório: E:\PROJETOS\CIS\BANCADA_CLIQUE\RELATORIO_OPUS.md.
- Marca d'água: Opus nº 1 ainda trabalhando (E:\PROJETOS\CIS\BANCADA_MARCA\opus).
- 24/11 Marca d'água (Opus nº 1): instalado carimbo.py novo (backup CIS\_backup_antes_opus_marca_24nov; E: igual). Prova 300, régua do olho, app inteiro: 29,7%→31,6% (nenhum tipo caiu); só o motor: 31,2%→40,6%. Mancha escura 23,5%→13,9%, borrão 14,3%→9,3%. Foto real: 46 logos achadas (eram 25), sem manchas escuras, mas a logo ainda aparece como fantasma claro (olhei: visível). Próximo ganho: o juiz das receitas escolhe por dB e troca o motor em 238/300 → fazer o juiz usar a régua do olho. Relatório: E:\PROJETOS\CIS\BANCADA_MARCA\opus\RELATORIO.md.
- 24/11 Marca d'água (Opus nº 3): juiz pela régua do olho (JuizOlho, aprendizado\marca_juiz_olho.npz; hoje nenhuma receita ganha do motor, então o motor sempre fica) + encaixe fino por cópia no carimbo (_encaixe_lk). Prova 300 régua do olho, app inteiro: 31,6%→41,9% (nenhum tipo caiu). Foto real: sobra na letra 6,5→5,3 tons, mas o "Photopark" ainda se lê com zoom. Backup CIS\_backup_antes_opus_juiz_24nov. Relatório E:\PROJETOS\CIS\BANCADA_MARCA\opus\RELATORIO_JUIZ.md. Próximo: alfa de cada logo medido pelas 46 cópias (não o carimbo médio) e o livro ordenado pela régua do olho.
- 24/11 Marca d'água (Opus nº 4): alfa de cada pixel medido pelas cópias alinhadas (força igual ~0,50), grade de meio pixel, logos cortadas na beira (50 logos), cor da logo colorida, força em degradê no "sujo"; o treino passa a ordenar receitas pela régua do olho (vale ao reiniciar o treino). Prova 300 app: 41,9%→42,2%. Foto real: fantasma médio 6,0→2,9 tons (alvo ~2). Backup CIS\_backup_antes_opus_fantasma_24nov. Chaves no CONF: alfa_copias, fb_cor, lk_rampa, ac_*. Relatório RELATORIO_FANTASMA.md.
- 25/11 Clique (Opus nº 3): certos 143→155 de 163, errados 27→14, controle 450→429; botão irmão (Abrir Catálogo), 3 chaves na Configurações, cartões de categoria, miniaturas. Faltam 8. Galeria da marca refeita em 25/11 (GALERIA_AVAL_25NOV.html; a antiga em _ANTIGOS_SUBSTITUIDOS). Rodada v8 dos sites na fila (cis_rodada_v8).
- 25/11 tarde: meu feedback nos itens 1–17 refeito pela régua dos cliques (gabarito do aval do doug): 16 revisar, 1 aprovado — igual ao doug. autoavaliar_aval.py não aprova mais só pela aparência. A v7 (24/11 12:40) JÁ usava o clique da parte 2 (instalado 24/11 00:13); o que o doug vê de igual é a aparência — a diferença está nos cliques (marcações azuis).

## 27/11 (Claude, Triângulo modo desenvolver) — marca d'água passo a passo (feedback de 21/11)
Regras feitas como MÓDULO NOVO testado, sem mexer no CIS: `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0210_cis_marca_passos\novo\passos_marca.py` (etapas identifique → removendo → avalie → marque/pincel → fim, balões, marcação ACUMULATIVA, treino somado; VIGIA sem falha). Falta ligar em `web\marca.js` (âncoras no PONTO_DE_LIGACAO.md da pasta). Os passos 0 a 5 de 21/11 continuam como estão.


## 27/11 (Claude) - marcação da tela de aval, scanner do site, tipos, base de fábrica, anotações do doug
- Tela de aval (`CIS_TESTE_DESAFIOS\saidas\_aval\index.html`): marcação deslocada para cima e parte de baixo sem marcar = altura das camadas copiada uma vez no onload; agora imagem+marcações+área ficam no mesmo quadro (0 px em 10 sites x 2 larguras). x nas marcações do CIS (feedback negativo), campo "descrição do site", tipo/regra à vista, clicáveis sugeridos em verde. Cópias `.antes_marcacao_27nov`.
- `tipos_site.py` (scanner do site, 1º passo de `gerador.gerar_site`) e `base_fabrica.py` (conhecimento de fábrica fixo) no CIS principal e na cópia de teste. Aprendido em `CIS principal\aprendizado\tipos_site_aprendido.json`, `regras_doug.json`, `marcas_negativas.jsonl`.
- gerador: conserto do `%` do carrossel (desde 23/11 nenhuma ação de clique entrava). Cópia `gerador.py.antes_scanner_27nov`.
- 32 anotações do doug (143 caixas) viraram aprendizado + 151 episódios no grafo. Os 460 NÃO foram regenerados no lugar (aval em andamento); det/*.json recalculados.
- Relatório: `Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\27NOV_cis_marcacao\RELATORIO.md`; prints: `Downloads\Feedbacks\01 - CIS (460 sites)\PROVA_MARCACAO_27NOV.html`. Bancada: `E:\PROJETOS\CIS\BANCADA_AVAL_MARCACAO`.
- 27/11 10:08 (decisão do doug): os 32 sites que ele já avaliou foram GERADOS DE NOVO com as regras novas (152 efeitos tirados, 10 leves movimentos, 84 clicáveis novos). Versão antiga + aval em `saidas\<trabalho>\_antes_27nov\` (aval_antigo.json). Registro: `saidas\_aval\regerados_27nov.json`; a tela de aval mostra "nova versão 27/11 · aguardando nova avaliação" e "ver a versão antiga". Lista: `Downloads\Feedbacks\01 - CIS (460 sites)\REGERADOS_27NOV.html`. Os outros 428 ficaram como estavam.
- PARA O TRIÂNGULO (marca d'água passo a passo): o Claude NÃO mexeu em `web\marca.js` nem nas telas do CIS principal (`web\`); mexeu só na tela de aval da cópia de teste (`CIS_TESTE_DESAFIOS\saidas\_aval\index.html`), em `CIS_TESTE_DESAFIOS\aval_cis.py`, em `gerador.py` (nas duas pastas: o scanner no começo de `gerar_site` e o conserto do `%` do carrossel) e nos arquivos novos `tipos_site.py` e `base_fabrica.py`. Se for mexer no gerador, preserve o bloco "(27/11, doug) SCANNER DO SITE".
- 27/11 tarde (Claude): base fixa de PLATAFORMAS específicas em `CIS - Clone Imagem Site\base_plataformas.py` (34 plataformas, 99 páginas típicas; carregada por `base_fabrica.py`). Teste ao vivo em 86 páginas públicas (65 abriram): plataforma certa 64/65, página 64/65, só pelo visual 46/65, clicáveis principais 210/254. Tabela: `Downloads\Feedbacks\01 - CIS (460 sites)\PLATAFORMAS_TESTE_27NOV.html`; prints e dados: `E:\PROJETOS\CIS\BANCADA_PLATAFORMAS`.

## 27/11 tarde (Claude, Triângulo; sim do doug às 10:07) — passo a passo da marca d'água LIGADO na tela
- Mexi SÓ em `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site\web\marca.js` (CIS principal). Backup: `web\marca.js.antes_baloes_27nov`. Não mexi em gerador.py, na tela de aval (8801), em CIS_TESTE_DESAFIOS nem no servidor.
- O que entrou (dentro do IIFE do passo a passo de 13/11, comentário "(27/11) BALÕES + MARCAÇÃO ACUMULATIVA + TREINO SOMADO"): regras `PassosMarca` (tradução para JS do módulo do Triângulo, 28/28 nos casos dele); balão identifique → removendo → avalie (Ficou bom / Há resquícios) → marque (ou pincel mágico depois de 3 voltas) → Pronto!; marcação ACUMULATIVA (a anterior fica em azul e vai junto no "Tentar de novo"); treino SOMADO em `localStorage.cis_treino_marca` + a nota de sempre no servidor quando há ferramenta de retoque.
- Testado como usuário numa CÓPIA temporária do CIS (porta 8899, para não sujar o aprendizado): todas as etapas, 0 erros no console. Atalho, fotos e COMO TESTAR: `Downloads\Feedbacks\01 - CIS (460 sites)\Marca d'agua PASSO A PASSO (27.11, testar)`.
- Desfazer: `python "E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0210_cis_marca_passos\aplicar_ligacao.py" "<caminho do marca.js>" --reverter`.
