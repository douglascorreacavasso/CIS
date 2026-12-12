# Regras gerais do Triângulo (prontas para outros usos, por exemplo o juiz do duelo Orfeu × Hipnose)

Claude, 21/11/2026. Fonte: consertos REAIS e públicos de bug (TSSB-3M, CC BY 4.0, Python; 20 bibliotecas JS do GitHub,
MIT/BSD/Apache). A medição foi feita em projetos que o triângulo nunca viu (relatório:
`C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\19NOV_triangulo_ensinar\RELATORIO.md`).

## As 3 camadas de conferência (o que um juiz deve usar, nesta ordem)

1. **Roda sem erro?** (lógica básica). Python compila e o módulo carrega. JS e HTML compilam com o `node.exe` de verdade
   (`VIGIA_V1\achar_programa.py`, nunca um `node.js` do programa). O que não carregou é VERMELHO, nunca saudável. O que nem foi
   conferido também é vermelho ("NaoConferido"). Peças: `VIGIA_V1\basico.py` e `VIGIA_V1\codigo.py`.
2. **Cumpre o objetivo?** (o contrato). `CASOS` são os exemplos com a resposta certa. `PROPRIEDADES` são as leis que valem para
   qualquer entrada. Só é saudável depois da **prova forte**: todas as propriedades na força máxima, com semente nova. Para não
   deixar passar o conserto que só "decora": o atacante sorteia entradas FORA das listas comuns. Peça: `supervisor.py` + contrato.
3. **Laço de experimentos** (quando falha). As receitas e os moldes geram candidatos (trocar, tirar ou pôr variável e condição).
   O laboratório testa cada um numa cópia, o qualificador exige "nada que passava quebra, conserta algo, não piora em casos
   novos" e o consenso escolhe. O que funcionou vira **molde** no grafo (ok+1) e o que falhou perde ponto (falhou+1).
   Peças: `OFICINA_FORJA\oficina.py`, `oficina_js.py` e `receitas_gerais.py`; grafo `E:\NERAEL_GEP\rip_forja.gep.sqlite`.

## As regras por tipo de erro (em código: `receitas_gerais.REGRAS`)

| Tipo | Como reconhecer | O que tentar | Como confirmar |
| --- | --- | --- | --- |
| comparação trocada | erra só na borda ou com o sinal invertido | trocar < <= > >= == != is in | casos no limite e limite±1 |
| limite ±1 | o último item some, o índice estoura, o laço dá uma volta a mais ou a menos | ±1 em range, índice, fatia e retorno | listas de 0, 1 e 2 itens |
| variável errada | forma certa, valor de outra coisa | outro nome do escopo ou do arquivo, ou um molde (parecidos primeiro) | casos com valores diferentes em cada variável |
| atributo/método errado | chama o vizinho do certo (keys/items, append/extend) | outro .nome do arquivo ou um molde | tipo da saída |
| função errada | min/max, any/all, a ajudante errada | outro nome chamado | propriedade |
| argumentos | ordem trocada, argumento a mais ou a menos | trocar dois de lugar; tirar o último | casos assimétricos |
| vazio/nulo | quebra com vazio ou None/null/undefined | guarda "se vazio devolve X"; "x is not None and"; `?.` | casos vazios e nulos |
| condição | o if pega casos demais ou de menos | tirar uma parte do and/or; pôr ou tirar not/! | os dois lados da condição |
| divisão por zero | ZeroDivisionError, Infinity, NaN | `(d or 1)`, `max(1, d)` | casos com zero no denominador |
| tipo errado | TypeError, texto onde devia ser número | envolver com int/float/str/list/len/abs/round | tipo da saída igual ao esperado |
| texto/codificação | acento, maiúscula, espaço | tirar o acento (NFD), minúscula, strip | textos com acento e maiúscula |
| ordem de operações | parênteses errados, ordem de a + b | `a op (b op c)`; `b + a` | 3 operandos diferentes |
| estado não reiniciado | o 2º item herda lixo do 1º | zerar de novo dentro do laço; `ponto_fixo` | rodar 2 vezes, 2 itens seguidos |
| parada | laço sem fim, recursão sem base, último pedaço não guardado | limite do while; repetir o "guardar" depois do laço | o VIGIA marca "travou" |
| linha a mais | atribuição ou chamada que não devia estar lá | tirar a linha | nada que passava quebra |
| marcação deslocada (tela) | caixa por cima da imagem fica ACIMA do lugar (mais longe embaixo) e o fim da imagem não deixa marcar, depois de mudar a janela/zoom; ao recarregar fica certo | imagem + marcações + área de clique no MESMO quadro `position:relative`, camadas `inset:0`, caixas em %; nunca copiar `offsetHeight` uma vez no `onload`; coordenadas guardadas em fração 0..1 | abrir, mudar a janela (crescer e diminuir): erro 0 px em todas as marcações e caixa nasce nos últimos 30 px da imagem |
| efeito sem scanner (gerador) | efeito em botão pequeno, ícone ou texto; efeito copiado de tela pouco parecida; efeitos demais em site simples | rodar o scanner do site antes de qualquer efeito: tipo por fórmula de pontos → regras do tipo → receita com orçamento → conferir → aprender (x, marcação, descrição) | o que o usuário apagaria sai sozinho e o efeito manual dele fica |

**Fórmulas.** Nota de um molde = (vezes nos dados públicos + 3 × aprovados) / (1 + 2 × recusados); abaixo de 1,5 o molde não é
usado. Ordem das receitas = (sucessos + 1) / (usos + 2) por tipo de falha (o Arquiteto). A nota de um candidato é a **menor**
das métricas (casos visíveis, casos novos, consenso), nunca a média.

## Como um juiz usa (exemplo do duelo)

- Programa sem contrato: só a camada 1 (`basico.conferir(pasta)`). "Saudável" aqui quer dizer apenas que o código abre.
- Programa com contrato: `VIGIA.rodar(contrato, arquivo, ataques, semente, minimos)` e `VIGIA.contar(...)`. Para comparar dois
  lados, use a mesma semente e as mesmas propriedades nos dois e decida pela menor métrica.
- Para consertar: `supervisor.py --programa <id>`. Nos programas reais o conserto vira PROPOSTA; ele não aplica sozinho.

## Desenvolver do zero (26/11/2026, Claude, pedido do doug)

As regras acima são de CONSERTO. As de CRIAR (do pedido ao programa pronto com prova) ficam na Oficina da Forja:
`E:\PROJETOS\RIP – replica imagem programas\OFICINA_FORJA\RECEITAS_DESENVOLVIMENTO.md` (índice; gerado de
`receitas_desenvolvimento.py`), com 9 receitas gerais e 19 categorias de programa, cada uma com esqueleto pronto em
`moldes_desenvolvimento.py` (os 19 passam nos próprios testes). O modo é `OFICINA_FORJA\desenvolver.py`; os pedidos entram em
`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS` e o que travar vai para `...\PARA_O_CLAUDE.md`.
As mesmas 3 camadas valem lá: roda sem erro (sintaxe e carga), cumpre o objetivo (exemplos visíveis + escondidos), e o VIGIA
ataca (entradas sorteadas a partir dos exemplos; quebrar, travar, NaN ou não repetir = falha).


## Regras de interface (27/11/2026, Claude, pedido do doug: CIS, tela de aval dos 460)

Em código: `receitas_gerais.REGRAS['marcacao_deslocada']`, `REGRAS['efeito_sem_scanner']` e o passo a passo em
`receitas_gerais.RECEITAS_INTERFACE` (quando, reconhecer, passos, prova). Relatório com os prints:
`C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\27NOV_cis_marcacao\RELATORIO.md`.

**Marcação deslocada por escala/carregamento.** Causa real no CIS: a altura da camada das marcações e da área de clique
era copiada da imagem uma vez (`img.onload` → `offsetHeight`). Quando a janela crescia (maximizar, zoom, sumir a barra de
rolagem) a imagem crescia e as camadas não: as caixas (em %) ficavam encolhidas para cima (até 863 px acima no fim da imagem)
e a parte de baixo ficava fora da área de clique. Ao reabrir, a cópia era refeita no tamanho novo e "consertava sozinho".
Conserto geral: as camadas ficam dentro do mesmo quadro `position:relative` da imagem, com `inset:0` (o navegador mantém o
tamanho), caixas em %, cliques convertidos com `getBoundingClientRect()` da camada na hora. Prova: abrir, mudar a janela
nos dois sentidos, medir 0 px em todas as marcações e marcar nos últimos 30 px da imagem.

**Scanner do site antes de qualquer efeito.** Receita geral em `Feedbacks\01 - CIS (460 sites)\RECEITA_SCANNER_DO_SITE.md`,
implementada em `CIS - Clone Imagem Site\tipos_site.py` e chamada no começo de `gerador.gerar_site`. Fórmula de pontos por
tipo (palavras-chave até 3 cada + sinais de forma); mínimo 3 (abaixo: simples se pequeno, indefinido se grande); certeza =
(1º − 2º) / 1º, baixa abaixo de 0,25. Regras por tipo: famílias permitidas, área mínima do efeito, parecença mínima de
efeito copiado, efeito em texto, orçamento. Aprende com o x (proibição para parecidos), com a marcação nova (passo da receita)
e com a descrição (corrige o tipo ou cria tipo novo); grupos de 5+ indefinidos parecidos viram tipo novo automático.


## Entrega para outra pessoa (27/11/2026, Claude, pedido do doug: HIPNO-LAB para o beta tester)

**Regra geral do doug:** tudo o que for para outras pessoas tem de rodar em **qualquer computador** (Windows, Mac, Linux) e
**no celular** (Android e iPhone), sem instalar nada; quando precisar de algum programa, vem com **instalador automático**.

Caso real: a pasta `Feedbacks\03 - HIPNO-LAB` foi copiada para o beta tester, mas só tinha atalhos `.lnk` apontando para
`E:\PROJETOS\...`; no outro sistema apareceu "tipo de arquivo não suportado". Conserto: `pacote_beta_vozes.py` (gera o pacote)
e `importar_avaliacao_beta.py` (traz a avaliação de volta para o grafo), em `E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\PROGRAMA\ferramentas`.

Em código: `receitas_gerais.REGRAS['entrega_nao_portatil']`, o passo a passo em `receitas_gerais.RECEITA_ENTREGA` e a
conferência automática `receitas_gerais.conferir_entrega(pasta_ou_zip)` (devolve erros e avisos). Receita de desenvolvimento:
`OFICINA_FORJA\RECEITAS_DESENVOLVIMENTO.md`, seção "Entrega para outra pessoa".

**Lista de conferência (tudo tem de ser sim):**

1. Nada de atalho `.lnk`/`.url`: o arquivo de verdade vai dentro do pacote.
2. Nada de caminho absoluto (`E:\`, `C:\Users\`, `file:///E:/`). Tudo relativo à pasta do pacote, ou a mídia **embutida**
   na página (abre até de dentro do .zip e no celular, onde arquivo vizinho não é achado).
3. Formatos universais: áudio **MP3**, vídeo **MP4 H.264**, imagem JPG/PNG, documento PDF/HTML/TXT.
4. `ABRIR_AQUI.html` + `LEIA-ME.txt` na raiz; nomes de arquivo sem acento e sem espaço.
5. Medir o .zip; passou de ~16 MB, fazer também a versão **LEVE**.
6. Precisa de Python ou de outro programa: `INSTALAR.bat` automático (Python portátil + `.venv` na própria pasta) ou
   executável portátil, com versão para Windows e `instalar.sh`/`.command` + instruções para Mac e Linux.
7. **Caminho de volta do feedback:** notas guardadas sozinhas, botão "Enviar avaliação" (um arquivo com texto + dados JSON),
   "Copiar para o WhatsApp" e um importador do lado do doug que grava no grafo GEP com o nome do avaliador.
8. **Teste de verdade:** descompactar em outra pasta de outro disco (com espaço e acento no nome), abrir no Chrome, Edge e
   Firefox, no tamanho de PC e de celular; a mídia toca, o envio gera o arquivo e o importador lê esse arquivo.
9. Sem lixo no C: as cópias de teste são apagadas; no C só fica o pacote.
