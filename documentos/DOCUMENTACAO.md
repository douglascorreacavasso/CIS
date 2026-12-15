# Documentação consolidada do CIS

## Identificação

**Idealização e desenvolvimento do projeto: Douglas Corrêa Cavasso.**  
Desenvolvido com apoio de ferramentas de inteligência artificial.

## Objetivo

Transformar uma imagem de interface em um site local editável, mantendo fidelidade visual e permitindo reconstrução, componentes funcionais, animações, efeitos, páginas ligadas e aprendizagem a partir das correções do usuário.

## Arquitetura

O CIS usa um servidor Python local. A interface em `web/` chama as rotas de `servidor.py`; `analisador.py` identifica elementos; `gerador.py` produz HTML/CSS/JavaScript; módulos especializados tratam marca d'água, componentes, texto, esferas, efeitos, vento, nuvens, catálogo e preservação visual.

O código Python continua na raiz por compatibilidade com imports históricos. A separação lógica é documentada sem renomear contratos existentes.

## Persistência

- `aprendizado/`: modelos, exemplos e feedbacks usados pelo programa.
- `E:\PROJETOS\CIS - SITES GERADOS`: sites e projetos gerados.
- `modelos/`: modelos pequenos necessários a recursos opcionais.
- Big-LAMA: não é versionado por exceder o limite prático do GitHub; a cópia histórica permanece na área de recuperação.

## Desenvolvimento da ferramenta de remoção de marcas d'água e restauração autorizada — 12/12/2026

**Estado: em desenvolvimento, não homologado.** Base auditada: commit `385925525c28b573a8c921aba6e7c83568994c66`. Objetivo: restaurar imagens próprias, licenciadas para edição ou produzidas na bancada, preservando o desenho, texto, cores e geometria que o CIS utilizará na geração de sites. Não presumir que a existência de uma imagem pública autoriza retirar créditos. Preferir sempre o arquivo original sem sobreposição quando disponível. Não tratar a reconstrução de áreas opacas como recuperação fiel do conteúdo perdido.

### Rodada 31 — modo combinado de qualidade e avaliação local (15/12/2026)

Concluída a integração do modo `ampliar_contornos`: preserva os pontos isolados da entrada e aplica a contenção de contornos na ampliação 2×/4×. Em 1× não altera pixels. Mantém a proteção, a prévia reversível, o histórico e os três modos anteriores da terceira receita. O modo clássico continua padrão. A quarta receita não foi modificada.

Commits de integração, testes e bancada: `38da975fc3c5b9dcbf3a94894eb762644828067a`, `9be4e03653afe99db25f6d91e0b6b84ea362b7b2`, `1fb4c346843fdc240734e8a9fdf35347548641b1`. CI confirmada: **105 testes aprovados, zero reprovados (1,916 s)**, job 152258843015, https://github.com/douglascorreacavasso/CIS/actions/runs/49461327959. Artefato 16843020677 conferido: 50 resultados, cinco superfícies, duas escalas, cinco métodos incluindo bilinear. Novas métricas: MAE do pior bloco 16×16, percentil 95 do erro por pixel e MAE nas regiões de contraste da referência sintética.

Em 4×, MAE Clássico / Combinado: bordas 0,582031 / 0,578125; textura 2,736837 / 2,780640; brilhos 0,200195 / 0,165771; bordas coloridas 0,605469 / 0,602865; misto 1,769694 / 1,785950. Nos brilhos o pior bloco caiu de 12,8125 para 8,453125; no cenário misto caiu de 9,292969 para 9,160156 apesar do aumento do MAE global. O modo combinado não é universalmente superior e pode preservar ruído ou reduzir contraste fino legítimo. A escolha permanece manual. Não houve reprocessamento das 13 fotografias nem homologação visual no navegador; o comparativo é de referências sintéticas sem marcas, não prova recuperação de detalhe óptico ou eficácia adicional de remoção.

### Rodada 30 — preservação de detalhes pontuais e bancada de qualidade (14/12/2026)

Base conferida: `ce8b10cff5935448dfcfa1804a1c01eaa24a9d1f`. Novo modo opcional Somente ampliar na terceira receita: mantém a contenção de halos clássica na ampliação, mas desativa a correção de impulsos isolados, pois brilhos pontuais legítimos podem parecer ruído. Em 1×, este modo preserva a entrada pixel a pixel. O modo Clássico permanece padrão, Contornos continua disponível, e as demais receitas não foram modificadas. O relatório distingue pixels isolados detectados dos corrigidos.

Commits `6ba807b1dad5c36d020c15f9224687477af1b006`, `96bcad210e9a2cc1bcda3dcdb92a1271302407f1`, `9ae74b58eaea9aeaace05384379251f71cf343c7`, `de0f23dc9e058e7e307fcda52192b550f8d4055f`, `1f6539b1971a6c1d7fbc4451213de9ccc2b502b9`. Dois testes novos verificam preservação de detalhes pontuais, proteção, identidade em 1× e fluxo de prévia pela API. A bancada reproduzível usa três imagens sintéticas próprias sem marcas, duas escalas e quatro métodos, produzindo 24 medidas MAE/PSNR e painel PNG. CI https://github.com/douglascorreacavasso/CIS/actions/runs/49289444888; **103 testes aprovados, zero reprovados (2,836 s)**. Artefato 16752262074 conferido: MAE em 4× (Clássico / Contornos / Somente ampliar): bordas 0,582031 / 0,578125 / 0,582031; textura 2,736837 / 2,780640 / 2,736837; brilhos 0,200195 / 0,200195 / 0,169189. Somente ampliar preservou os três brilhos que o filtro clássico interpretou como impulsos. Contornos não é universalmente melhor, pois aumentou o erro de textura. O modo Somente ampliar também preserva ruído real e pode ser inadequado para imagens com impulsos indesejados. Não houve reprocessamento das 13 fotografias nem comprovação de melhoria de remoção de resíduos.

### Rodada 29 — contenção de ondulações na ampliação (14/12/2026)

Base conferida: `af0e21f40013aac4fec1e63b977252144293fcdf`. Novo modo experimental Contornos seguros na terceira receita: após a ampliação Lanczos e contenção clássica, limita cada amostra ao intervalo das quatro amostras adjacentes na resolução de entrada. Preserva as regiões protegidas segundo a política anterior. O modo Clássico permanece como padrão e a quarta receita não foi modificada. O novo modo pode reduzir contraste fino legítimo, razão pela qual a prévia exige aprovação.

Commits `7f52e7e829da92b5583ca5a7762f7cf0937cc7e9`, `1eb1e8c0e0ec11b6664b1ce580b4a4f1e0e4e7b3`, `29660c4befc37109c0e1e99e63baa7955012b94c`, `372833241a70bcd48edbd72260fb9a0aadbb246e`. Três testes novos verificam superfícies constantes em bordas de contraste horizontal e vertical em 2× e 4×, equivalência do modo clássico, proteção e fluxo de prévia pela API. A primeira CI identificou uma premissa incorreta no teste: o método clássico já resolve o degrau simples. O teste foi corrigido para uma transição com nível intermediário (commit `1c92148f46156efe3843090c61d4b17d90a2aab5`), na qual existe ondulação residual mensurável. CI final: **101 testes aprovados, zero reprovados (2,098 s)**, job 151625647486. https://github.com/douglascorreacavasso/CIS/actions/runs/49281624958. O teste usa degraus sintéticos com referência conhecida, não demonstra recuperação óptica nem redução de resíduos de marca em fotografias. O lote de 13 fotos não foi reprocessado e não houve homologação visual do navegador.

### Rodada 28 — otimização da ampliação fotográfica (14/12/2026)

Base conferida: `45c61c55fb194a3e97991ff5f1f30e8aba6f5157`. Na terceira receita, a contenção de halos usa broadcasting em faixas de 32 linhas nativas, eliminando dois buffers RGB de limites na resolução ampliada. A restauração das regiões protegidas usa máscaras por faixa. A ampliação Lanczos e os limites de intensidade permanecem os mesmos. O fator de escala deve ser inteiro 1, 2 ou 4; máscaras com tipos incompatíveis, valores não finitos ou negativos são recusadas. As quatro receitas permanecem disponíveis.

Commits `fbbb4b0da3227b53342c6ad62d75def0dca1b6ae` e `4eeff6f13fff66e515c21c3e32f507614a797cfe`. Dois novos testes verificam equivalência pixel a pixel em 18 combinações de dimensões, escalas e tamanhos de faixa, proteção na resolução final e parâmetros inválidos. CI confirmada: **98 testes aprovados, zero reprovados (2,897 s)**, job 151597733970. https://github.com/douglascorreacavasso/CIS/actions/runs/49273556131. A economia dos dois buffers ampliados corresponde a seis bytes por pixel de saída, descontados os dois buffers nativos; não é uma medição de pico de RAM. Não houve reprocessamento das 13 fotografias nem homologação visual; a mudança é de eficiência e robustez, não de remoção de marcas nem recuperação de detalhe óptico.

### Rodada 27 — aplicação em faixas e proteção em múltiplas resoluções (14/12/2026)

Base conferida: `646ab4c485628549014ecbf9a91bff30f38ed5f5`. A aplicação das correções existentes na quarta receita agora trabalha em faixas de 64 linhas, evitando criar temporários float32 de toda a imagem para a subtração, saturação e arredondamento. A auditoria reutiliza o mapa de diferenças. A máscara de proteção é validada antes de processar; nos modos Validado e Curvo, a redução da máscara usa ponto flutuante para não perder uma única amostra protegida em 4×. A redução histórica permanece no Legado. Os filtros de geração de correções e seus limites não foram ampliados.

Commits `4762fc5c7b476c0c87b47431a058dd558abe00ef` e `6dd92ffba31619be4d775a7547798027b9a1df70`. Três novos testes verificam equivalência pixel a pixel do cálculo em faixas em 12 combinações de dimensões e tamanho de faixa, máscaras malformadas e proteção de amostra única em 4×. CI confirmada: **96 testes aprovados, zero reprovados (2,233 s)**, job 151449695997. https://github.com/douglascorreacavasso/CIS/actions/runs/49229456556. A aplicação em faixas reduz temporários por construção; não foi medida a RAM total nem o tempo em fotografias reais. Ainda existem buffers integrais no algoritmo. As 13 fotografias Titanic não foram reprocessadas; não há comprovação de melhora visual adicional.

### Rodada 26 — consistência da auditoria e proteção contra entradas inválidas (14/12/2026)

Base conferida: `222e1a4d976536861b6a251359c96d2376a224b2`. O auditor da quarta receita agora valida dimensões, tipos, proporção da escala e máscaras finitas não negativas. Normaliza máscaras de intensidade para booleanas antes das operações. A contagem de componentes aprovadas considera apenas alterações que efetivamente sobreviveram à proteção e ao filtro multiescala; a quantidade de referências aceitas é informada separadamente. Os métodos Legado, Validado e Curvo permanecem disponíveis. A geração dos candidatos não foi modificada.

Commits `765c203762e0783a8fee6fbe9128662825847965`, `61402fa88956de9b20479a1caf008e4814111c07`. Dois novos testes cobrem contagem após filtros, máscaras de intensidade, entradas inválidas e proteção. CI https://github.com/douglascorreacavasso/CIS/actions/runs/49212427713; **93 testes aprovados, zero reprovados**, job 151394994670. Não foram reprocessadas as fotografias Titanic; trata-se de robustez e qualidade do diagnóstico, sem comprovação de ganho visual.

### Rodada 25 — validação experimental de superfícies curvas (14/12/2026)

Base conferida: `fc62c5be5786e111ad77276631f88a0fadb50377`. Novo modo opcional Curvo na quarta receita: quando o plano local não representa a superfície, o auditor considera um modelo quadrático com duas partições espaciais, verificações em amostras reservadas, condicionamento numérico e concordância das previsões. O modo não altera a geração do candidato, apenas sua validação. Mantém as regras multiescala e proteção, o modo Validado como padrão e o Legado disponível. O relatório contabiliza regiões com referência curva, sem tratá-las como prova de restauração exata.

Commits `574726f402690bd2a62c9905ec48c05bdc637407`, `2eb6cfe4926972e9ed05b76685cf6e52c3c45d5a`, `0b496e833d1a9d1bc7b487ab1d0e897e762e698b`. Dois novos testes verificam aceitação de uma correção sintética em superfície curva, preservação da curvatura limpa e de regiões protegidas, e recusa de textura e referências insuficientes. CI confirmada: 91 testes aprovados, zero reprovados. https://github.com/douglascorreacavasso/CIS/actions/runs/49210221575. Não houve nova execução das 13 fotografias reais nesta rodada. A referência curva é uma hipótese de iluminação local, não uma referência limpa real. O modo experimental pode rejeitar regiões complexas e não comprova redução dos resíduos nas fotos anteriores.

### Rodada 24 — auditoria multiescala e proteção de detalhes finos (14/12/2026)

Base conferida: `e737f185444bf98f17b6ca9c348acfc37a913520`. O auditor do modo Validado agora verifica também a variação da correção dentro de cada bloco correspondente a um pixel nativo na imagem ampliada. A média reduzida pode esconder oscilações artificiais; a nova regra recusa blocos com amplitude da alteração superior a três níveis em qualquer canal. Um único pixel protegido bloqueia todo o bloco correspondente, e a leitura da proteção em resolução nativa usa ponto flutuante para evitar arredondamento para zero. Escalas não inteiras são recusadas pelo auditor por falta de correspondência exata. O método Legado permanece disponível e não foi alterado. A regra é conservadora e pode recusar correções legítimas que variam dentro do bloco.

Commits `3139c3618361f46fca798a96cd6c72f12177d8fc`, `0d7a7f951549d8e079012399a775d5409338a014`. Dois novos testes comparam candidatos de mesma média, porém com artefatos diferentes em resolução integral (2× e 4×), e verificam a proteção de uma única amostra em escala 4×. CI confirmada: 89 testes aprovados, zero reprovados. https://github.com/douglascorreacavasso/CIS/actions/runs/49203221325. Não houve reprocessamento das 13 fotos nem medição de melhora visual real nesta rodada. Trata-se de proteção de qualidade, não de aumento comprovado da eficácia de remoção.

### Rodada 23 — controle independente de qualidade da quarta receita (13/12/2026)

Base conferida: `113718dde363da4f621badca2a305fca9e96d684`. O novo modo Validado verifica as alterações propostas pela quarta receita contra uma estimativa local independente, ajustada a referências fora da área alterada e da proteção. Rejeita componentes sem referências em todos os lados, superfícies incompatíveis com o plano local, mudanças que aumentam o erro em qualquer canal além da tolerância e componentes excessivamente grandes. Mantém resolução, proteção e histórico. O modo Legado permanece selecionável, e a chamada direta antiga mantém o padrão legado. A interface usa o modo Validado por padrão e mostra a quantidade de pixels recusados.

Commits `ba4e24afcfe4f1a76991c852c17039e7505d6bf9`, `3e70c793d9c012e8c7e23ff784519188fc3da8aa`, `d8967608752d355e377de9f1a350faa65ea3262c`, `015b5a103f20bfe293189aa60c4eabdfdfc87ef7`. CI https://github.com/douglascorreacavasso/CIS/actions/runs/49192645825; resultado a confirmar. Dois testes novos verificam recusa de alterações indevidas em gradiente limpo e textura, aprovação de correção sintética consistente, proteção e compatibilidade do modo legado. A estimativa plana não é prova de fidelidade ao original; o novo filtro pode recusar alterações corretas em superfícies complexas. Nesta rodada não houve reprocessamento das fotos Titanic nem aprovação visual em fotografias reais. A mudança é de controle de qualidade, não comprova aumento da eficácia de remoção.

### Rodada 22 — quarta receita de acabamento residual e teste das 13 fotos (13/12/2026)

Base conferida: `ba2493ec9d928ef8b3862344d1d561b7b7389053`. A receita dupla já presente não foi substituída. O módulo `acabamento_residual.py` usa a diferença entre a imagem original e a primeira restauração para delimitar regiões previamente alteradas. Estima pequenos desvios de cor em regiões com referência local homogênea, limita a intensidade da correção e recusa regiões sem evidência suficiente. Opera sobre a saída da terceira receita, mantendo a resolução e as demais correções. A API exige a terceira etapa aceita, recupera a referência da primeira por hash, apresenta a prévia e arquiva a terceira antes de qualquer promoção explícita. O novo fluxo não é uma recuperação exata comprovada e pode deixar resíduos, especialmente em regiões texturizadas.

Commits `07339dc1a415420aad0c8d85e65d6a30c309923a`, `8f454a77dfec63341b8a0414c28d6d171b557dcc`, `71260b1f226bafb348a3357874465cd59f13a5e7`, `5bf7d7f3b798605bf2cd5ee7c912ef98f7062110`, `ce94dcd9ec8974d9b4bb9ed832a6418ed62e065a`. CI confirmado: **85 testes aprovados, zero reprovados (2,095 s)**, job 151282144551, https://github.com/douglascorreacavasso/CIS/actions/runs/49177450651. Os dois testes novos exercitam a sequência com histórico e a redução de erro num cenário sintético, mantendo áreas protegidas e pixels externos.

Bancada local: 13/13 fotografias Titanic, reutilizando a primeira restauração histórica persistida, executando a segunda variante conservadora com máscara das diferenças entre original e primeira, a terceira com ampliação 2× e a quarta. Módulos de retoque, qualidade e residual conferidos pelo hash dos blobs. Todas as saídas 2160 × 1622, todos os originais preservados por SHA-256. A quarta receita alterou 21.125 pixels no conjunto (1.422 a 1.987 por fotografia na resolução ampliada). Alteração não equivale a melhoria: a inspeção do comparativo da foto 1 não demonstrou melhora visual substancial. Não há referência limpa para medir erro real. **Homologação visual pendente.** O lote foi execução direta dos módulos, não de ponta a ponta no navegador, e a primeira etapa não foi reexecutada. As imagens pessoais, comparativos e ZIP permaneceram fora do repositório. As novas prévias são experimentais e não devem substituir versões anteriores sem revisão.

### Rodada 21 — terceira receita de qualidade fotográfica (13/12/2026)

Base conferida: `044c71ce729a64c2fa7f8dcbecaccfae69da367a`. Nova etapa independente `qualidade_foto.melhorar`, posterior à restauração e ao acabamento. Corrige impulsos isolados somente em vizinhanças homogêneas, preserva regiões protegidas em resolução nativa e oferece ampliação 1×, 2× ou 4× por Lanczos com contenção de overshoot e limite de dimensões. Não faz redetecção da marca, não altera geometria nem promete recuperação de detalhe óptico. Rotas `qualidade` e `aceitar_qualidade` verificam hashes da imagem anterior e da prévia, impedem reaplicação imediata sobre o mesmo resultado e arquivam a etapa anterior. A interface gera a prévia da terceira receita após aceitar a segunda ou quando ela não produz candidatos; a promoção continua explícita. Fatores maiores podem exceder os limites e ser recusados. Não há homologação visual no navegador do removedor.

CI confirmado: **83 testes aprovados, zero reprovados (2,024 s)**, job 151276917629, https://github.com/douglascorreacavasso/CIS/actions/runs/49175793774. Quatro novos testes verificam fluxo de três etapas, histórico, proteção, impulso isolado e dimensões. Commits `a542c063b555e04902d85384990d4d683acd63e7`, `5b66240d744446329f0dfca2848740e354fad0f7`, `14425221edc9533cf3474950ab3e14b352217034`, `c99e4db1d1e6da4383f30f4da6226c96c9f3c82f`, `85e9527bb557b332260231b741443f64190ae11a`.

Teste local real da foto Titanic nº 1, com módulos Carimbo, retoque e qualidade conferidos por hash de blob Git: primeira etapa reproduziu o resultado histórico pixel a pixel (1080 × 811); segunda receita conservadora avaliou 80 componentes da máscara anterior, aceitou 1, recusou 79 e alterou somente 4 pixels; terceira receita corrigiu 1 impulso isolado e ampliou a prévia para 2160 × 1622. A sequência levou 20,71 s no ambiente de teste; o arquivo original permaneceu intacto. A comparação visual não demonstrou redução relevante dos resíduos; **não homologada**. As imagens pessoais e as prévias não foram publicadas no GitHub. A ampliação quadruplicou a contagem de pixels por interpolação, não é prova de ganho de detalhe real. O teste de foto foi execução direta dos módulos, não teste de interface gráfica.

### Rodada 20 — segunda receita independente sobre o resultado final (13/12/2026)

Base conferida: `1f51669304331582e3cb46daf8247e794d458c52`. A rodada 19 de reconhecimento automático havia sido reprovada; a solução adotada não é repetir o detector do Carimbo. A nova seção **4 · Segunda receita (acabamento)** trabalha sobre os bytes da imagem final da primeira restauração, com a resolução existente, sem recalcular a primeira etapa. O modo Seleção anterior utiliza a máscara já persistida e tenta apenas a variante conservadora de superfícies lisas. O modo Defeitos marcados usa uma seleção explícita (caneta Defeito) e oferece até quatro variantes de retoque. Não substitui a imagem enquanto a pessoa não aceitar uma prévia. Alterações fora da seleção dilatada em um pixel e nas áreas protegidas são descartadas. Prévia sem alterações não é promovida. A aceitação verifica o SHA-256 da base e da prévia, arquiva a primeira etapa e não gera treinamento automático. É uma receita encadeada independente que reutiliza os quatro algoritmos de retoque existentes, não um novo detector de resíduos nem garantia de qualidade perceptual.

API: `acabamento` gera prévias e `aceitar_acabamento` promove uma delas explicitamente. A interface permite abrir primeira etapa e prévias em resolução integral. Commits `1603cbbbf7b42302f65f038a46c98ad422d22a71`, `043eeb230383874a47863c051487fd394213c6ae`, `83bedd172468fd3a07f40a5b0dc462c7c38f2f41`. CI confirmado: **79 testes aprovados, zero reprovados (1,811 s)**, job 151273654130, https://github.com/douglascorreacavasso/CIS/actions/runs/49174781940. Quatro regressões novas verificam exigência de primeira etapa, reconstrução sintética exata de gradiente a partir de uma base já alterada, preservação da primeira etapa e do original, proteção e recusa de prévia obsoleta. Nenhuma fotografia Titanic foi reprocessada nesta rodada; não há homologação de navegador do removedor nem comprovação de redução dos resíduos reais. Usar em imagens próprias ou autorizadas para restauração.

### Rodada 18 — retoque conservador de superfícies lisas (13/12/2026)

Base conferida: `fcc6701fe1b93e2b869de252248c9b50e5a02986`. Acrescentada a variante opcional `plano` ao retoque localizado: ajusta um plano de iluminação por canal e por componente da seleção, usando pixels de referência do entorno. Exige amostras em todos os lados, posto completo e erro baixo no entorno (percentil 95 ≤ 1,5 e máximo ≤ 4 níveis de intensidade). Recusa regiões texturizadas, sem referência suficiente ou extrapolação fora da faixa. Quando recusa, não substitui o resultado. É uma estimativa local, não uma recuperação comprovada de pixels originais. Os três métodos de retoque anteriores permanecem disponíveis e com precedência original enquanto a nova opção não recebe aprovação positiva. Interface apresenta o nome da variante e registra tentativas sem alteração para permitir avançar na comparação.

CI confirmado: 75 testes aprovados, zero reprovados (2,118 s), job 151230341324, https://github.com/douglascorreacavasso/CIS/actions/runs/49161225447. Na bancada de três superfícies, os nove valores anteriores permanecem iguais; o plano obteve MAE 0 no gradiente (melhor resultado anterior 0,9074) e recusou faixas e diagonais. Dois testes novos verificam gradiente inteiro exatamente reconstruído, preservação da entrada, recusa de textura e borda e ordem legada. A nova bancada visual independente publica PNG e JSON com três casos sintéticos próprios; CI https://github.com/douglascorreacavasso/CIS/actions/runs/49161264397, concluído com sucesso (job 151230466511, artefato 16696445874). Comparativo visual inspecionado: MAE na seleção original, gradiente 126,3333 → Telea 2,4609 → plano 0; iluminação diagonal 113 → Telea 2,4626 → plano 0; textura 100,9184 → Telea 86,898 → plano 100,9184 (recusa sem alteração). O último não é restauração bem-sucedida.

Commits `78dd9c8eab3c667ef13c176ab7ce615dec08ba75`, `0f3f577b27d6c4e21ab75adf4f7e81aeda60783a`, `08131ace2c96e606b54f960ec3121c13d506cf80`, `8a97c9e7387bb57678fd35ac5869cdeebeda1c4a`, `7063f506a832a4ecb6f4ce9c104409f759464e62`. Nenhuma alteração no Carimbo histórico, no acervo de aprendizado ou nos três fluxos de sites. A melhora medida restringe-se ao cenário sintético liso; não representa aprovação de fotografias reais. As fotos Titanic, GPU, LaMa e interface do removedor no navegador não foram homologados.

### Rodada 17 — limites de atuação do Carimbo e da varredura localizada (13/12/2026)

Base: `21f1dab2af5431d314c2656c75493a620c45d943`. O Carimbo reaplicava a proteção em algumas etapas intermediárias, mas caminhos posteriores de preenchimento e acabamento podiam modificar pixels protegidos. Agora a proteção é reaplicada na saída do próprio motor, com exclusão da máscara correspondente. Sem proteção, mantém o comportamento anterior. A API valida o retângulo de foco, bloqueia alterações fora dele mesmo quando uma etapa global expande a seleção, e inclui na máscara os pixels efetivamente alterados pelo acabamento do Carimbo.

Commits `fc2563f21a75bb6df105c62f08c389301e24879c`, `22b58e5330e045317d97ead41cd0d633db9a80a6`, `469cff20a3fcadb43f3d0f908a99df1b3b200f2a`. Três novos testes de integração e unidade simulam caminhos de acabamento, expansão indevida e foco inválido. CI https://github.com/douglascorreacavasso/CIS/actions/runs/49159817405; **73 testes aprovados, zero reprovados (2,119 s), job 151225825319.** Os nove resultados sintéticos de retoque permaneceram iguais; benchmarks CPU e verificação JavaScript concluídos.

Limites: não houve nova avaliação das 13 fotos Titanic, GPU, LaMa ou interface gráfica. A mudança melhora o confinamento das alterações, não comprova remoção adicional nem fidelidade perceptual. Os dados de aprendizagem permanecem intactos. A máscara contabiliza também alterações efetivas do acabamento inicial, não é prova de remoção correta. A ampliação opcional é um processamento distinto, com mudança de resolução.

### Rodada 16 — consistência da avaliação do aprendizado (13/12/2026)

Base: `92404599794e28e8874234205a2a01061b13dc1e`. A leitura JSONL do seletor, pesos, relatório e avaliação cronológica agora usa o mesmo leitor, com fechamento explícito do arquivo e isolamento de registros estruturalmente inválidos. O relatório distingue exemplos sintéticos válidos, experiências estruturalmente válidas e registros/amostras inválidos. A curva cronológica prevê antes de aprender cada voto, incorpora rejeições anteriores sem vencedor e não inclui no denominador situações em que o motor escolhido não pôde ser avaliado. Essa curva mede concordância com votos históricos avaliáveis, não fidelidade visual ou qualidade de remoção. O acervo original é preservado.

Dois testes novos verificam o relatório com registros corrompidos, contagem de exemplos e ordem temporal de rejeições/aprovações. Commits `1d347f436ff6bc0e4a66fd6a79fa945cfc60841b`, `fd1c171857cd7454d86afbb338d87a47cc948d21`. CI https://github.com/douglascorreacavasso/CIS/actions/runs/49159354566; **70 testes aprovados, zero reprovados (2,249 s), job 151224332305.** Os nove resultados de MAE da bancada de superfícies permaneceram idênticos. Nenhum motor de restauração foi substituído, nem as fotos Titanic reprocessadas. A comparação visual permanece pendente.

### Rodada 15 — robustez do seletor e recusa de resultados sem nota (13/12/2026)

Base atual conferida: `c54b0058c127d6e96af456985b2e3563a08c60e2`. As alterações recentes de criação e edição de sites não foram modificadas. O seletor agora valida o formato das amostras (12 medidas), notas, pesos e valores finitos, isolando registros inválidos em memória sem reescrever o acervo. NPZ com quantidades incompatíveis por motor não contamina os outros. Consultas inválidas não produzem nota artificial. Se nenhum candidato tiver avaliação válida, o fluxo não promove um resultado arbitrário; a preferência em regiões de rosto também não pode escolher um candidato inelegível. Isso não significa que a avaliação heurística ou a classificação de confiança comprove qualidade perceptual.

**68 testes aprovados, zero reprovados (2,159 s)**, execução https://github.com/douglascorreacavasso/CIS/actions/runs/49158505808, job 151221598584. Três novas regressões verificam amostras incompatíveis e não finitas, previsão preservada com amostras válidas e escolha sem nota, inclusive quando há rosto. Os arquivos de treino de teste permaneceram byte a byte iguais. Os nove resultados sintéticos de retoque permanecem idênticos à rodada 13; os benchmarks CPU e verificação JavaScript concluíram.

Commits `91085423189b9127e43f8022e29d23e33e96dd74`, `98743efdf43ac3f4cb281ce9c16670b6ff04bd1a`. Carimbo e demais motores não substituídos. Limites: não houve auditoria semântica de todos os exemplos históricos, validação completa de arquivos de treino corrompidos, reprocessamento Titanic, GPU, LaMa ou homologação em navegador. Há aviso ResourceWarning de leitura do JSONL em teste; não provocou falha, mas fechamento explícito do arquivo permanece ponto de manutenção. A recusa de todos os candidatos sem nota pode exigir revisão do treinamento em situações sem cobertura. Não há melhora visual mensurada nesta rodada.

### Rodada 14 — aprendizagem somente com avaliação explícita (13/12/2026)

Base: `5a4b4dae96ea24232ad2dc531efa662f8d031ffe`. Foi localizado um erro no fluxo de comparação dos candidatos: clicar num resultado apenas para visualizá-lo registrava uma experiência positiva no seletor. A interface também podia inferir uma reprovação do candidato anterior ao aprovar outro, sem voto explícito do operador. A rota escolher agora admite `ensinar=false`, preservando o comportamento dos clientes legados que omitem o parâmetro. A interface envia false na comparação e true nos votos; somente os votos explícitos alimentam as experiências, variantes e receitas. A comparação continua escolhendo um resultado local recuperável no histórico. Nenhum dado de aprendizagem existente foi apagado, corrigido retroativamente ou considerado validado.

Três regressões novas exercitam a API isolada: comparação sem chamada de aprendizagem, aprovação explícita e reprovação explícita sem modificação da imagem. Commits `e4a5db453a63efa3d4f342503fbca99c26fb377e`, `4ad28bd8e290b893cf2dcd80d0f30c37087f4031`, `e146f3638e1fcc209caec471f0ef90720a89612e`. CI confirmado: 65 testes aprovados, zero reprovados (2,138 s), https://github.com/douglascorreacavasso/CIS/actions/runs/49154055649, job 151207342029; verificação JavaScript e benchmarks CPU concluídos. Não modifica os motores de restauração, não reprocessa as fotografias Titanic, não prova melhoria visual nem elimina a possibilidade de feedback incorreto já existente. A homologação perceptual continua pendente.

### Rodada 13 — escolha direcional alternativa (13/12/2026)

Base: `ecdb7b22874896362709e97f32045b98f1d31f6e`. Confirmação da rodada 12: CI 49151959607, job 151200660427, 60 testes aprovados em 1,907 s. Nove combinações sintéticas reduziram o MAE em relação à imagem com defeito. Nas faixas e diagonais, a variante lados atingiu MAE 0 dentro da seleção original; isso não implica reconstrução perfeita fora dessa região nem generaliza para fotos reais.

No motor direcional, a direção principal por componente continua preservada. Para pixels que ela não alcança, o retoque manual agora escolhe o menor custo finito entre as alternativas, em vez da primeira direção válida. Chamadas legadas mantêm o comportamento anterior por padrão, inclusive o caminho histórico do Carimbo. O custo é heurístico, não garantia de qualidade perceptual. Dois testes novos cobrem a direção principal, a alternativa de menor custo, limites de seleção, comportamento legado e 200 subcasos determinísticos com ordens direta e inversa. Execução: https://github.com/douglascorreacavasso/CIS/actions/runs/49153512058. **Resultado confirmado: 62 testes aprovados, zero reprovados (2,013 s), job 151205610910.** Os nove valores de MAE da bancada anterior permaneceram idênticos; portanto não houve regressão nessa bancada, mas tampouco melhora visual mensurável nesses nove casos.

Commits: `248cfd83c0fc1bd1d959482b47d694129f5029ac`, `52bbf6277b9b83d74ee75a2424719610ca8f4883`, `219a737fb412dce78c7363a0a3e23e529713b30b`. Não há nova homologação das fotografias Titanic, interface, GPU ou qualidade perceptual. Nenhuma mudança nos arquivos de aprendizagem nem no algoritmo histórico do Carimbo.

### Rodada 12 — integridade do histórico e avaliação de superfícies (13/12/2026)

Base: `edb587274d1d7023226aa2c7cc847307e5fe10f7`. O desfazer dependia de uma cópia mutável anterior ao retoque. Uma falha na gravação de uma segunda edição podia substituir essa cópia mesmo sem alterar o resultado. O desfazer agora utiliza a versão anterior arquivada por SHA-256, valida a integridade dos bytes e não depende desse arquivo mutável. Cópias históricas corrompidas são reparadas somente quando os bytes correspondentes ao hash estão disponíveis no resultado corrente. A primeira edição pode retornar aos bytes exatos do original normalizado. Backups antigos sem referência verificável não são restaurados automaticamente.

Quatro novos testes verificam corrupção do histórico, reparação de cópia por bytes conhecidos, falha simulada de disco antes da substituição e primeiro desfazer. **59 regressões aprovadas, zero reprovadas, em 2,225 s**, execução https://github.com/douglascorreacavasso/CIS/actions/runs/49151927572. Bancada adicional de nove combinações (três superfícies sintéticas com original conhecido e três variantes de retoque), incluindo invariantes de preservação e MAE. Execução https://github.com/douglascorreacavasso/CIS/actions/runs/49151959607; resultado ainda a confirmar.

Commits: `9034c4d5a6eebf625a64d5347ecc2862122b3ced`, `34513d583ea524333402401a90f7e872564e9699`, `557a1aa22f99ff8e4f227b6dcec30eec63865d65`. Não altera o Carimbo, os dados de aprendizagem nem a lógica de seleção visual dos motores. A sessão ainda não oferece transação atômica envolvendo todos os arquivos e metadados; não há teste de desligamento abrupto. A qualidade nas fotografias Titanic não foi homologada nesta rodada.

### Rodada 11 — retoques sem perda de resolução e desfazer seguro (13/12/2026)

Base: `96e07b514f57891347ab5edda1ef0940d160191e`. O retoque anteriormente reduzia a imagem ampliada à dimensão original. Agora opera nas dimensões do resultado atual, redimensiona máscaras por vizinho próximo, limita alterações à seleção dilatada em um pixel e exclui a proteção. Recusa máscara sem referência externa ou saída de formato inválido. A prévia não aceita possui URL própria e não substitui o resultado; tentativas sem alteração não são promovidas. Desfazer verifica SHA-256 do resultado corrente para evitar substituir uma edição posterior. Backups legados sem hash não são restaurados automaticamente pelo desfazer. O histórico continua disponível para versões já arquivadas.

A configuração de cópia direcional passou a ser local à chamada, sem modificar a configuração global. O valor padrão das chamadas históricas permanece compatível. A interface sincroniza a imagem após desfazer e não promove tentativa sem alteração. Nenhum dado de aprendizado ou código do Carimbo foi alterado.

Quatro novos testes: retoque real em imagem ampliada com preservação de pixels e desfazer, prévia isolada, recusa de desfazer obsoleto, isolamento de configuração em exceção. CI monitora também `restaurar_cena.py`. Execução: https://github.com/douglascorreacavasso/CIS/actions/runs/49151662642. Resultado confirmado: 55 regressões aprovadas, zero reprovadas (2,022 s), job 151199700566; os dois benchmarks e os três cenários de referência concluíram. Commits `0a35192a61f4ee0c31c81552bfdb0d66200741f6`, `748016d207cdbab65d5ba558d6d73e3f795f3386`, `d4151c6ed9fa7253c1aaaa4e9a838e51d7e7562e`, `26b15d5d4554ced35ea02039637d5994920390d2`, `88e9e30f85dbe66dc352b590a60e31fce1d444e0`, `d8592c2c42809d5e7fbfa8ab91e829166e327095`.

Limitações: não há transação única envolvendo todos os arquivos de sessão; a interface ainda não foi validada em navegador nesta rodada; o teste de retoque usa imagem sintética, não fotos Titanic. Não houve homologação visual nem treinamento de novos motores. Restauração de imagens próprias ou autorizadas permanece o escopo.

### Rodada 10 — preservação de resultados e correção do fluxo de restauração (13/12/2026)

Base conferida: `ab6ebad2fc6eb714903db34abd247303b68ad848`. A decisão é manter a qualidade previamente aprovada como referência, não presumir que uma nova execução é superior. O motor histórico Carimbo (`7f94a165489be8a417a7f5a697eed5456d84ec39`) e os dados de aprendizado foram preservados.

- Antes de substituir o PNG escolhido em remover, escolher, retocar, desfazer retoque, aumentar ou galeria, o resultado anterior é arquivado por SHA-256 na sessão local, em `_historico/<índice>/<hash>.png`. Conteúdo idêntico é deduplicado. A recuperação exige hash válido, confere integridade e não gera voto de treinamento. Histórico recuperável somente para versões gravadas após esta implementação, ou existentes antes de sua primeira substituição.
- Carimbo: valida dimensões e tipo de saída, reaplica proteção, recusa resultado sem alterações e distingue pixels efetivamente alterados de indicação de cobertura. O resultado anterior permanece salvo. O retoque complementar só assume um resultado quando um motor realmente o produz. Nenhum novo método de remoção de sobreposição foi introduzido.
- Restaurador: candidatos de forma ou tipo incompatível deixam de interromper a escolha dos demais. A preferência por referência alternativa considera a cobertura da região solicitada, não somente a proporção entre os pixels declarados pelo motor.
- Corrigida a codificação dos separadores e espaços em URLs públicas de imagens.
- Interface: seção Histórico de resultados, miniaturas e recuperação explícita; linguagem do painel não promete que a escolha automática é a melhor nem que todas as marcas detectadas foram removidas. CI verifica sintaxe de JavaScript.
- Evidência já confirmada: 50 regressões aprovadas, zero reprovadas (2,155 s), benchmark CPU e referências concluídos, run https://github.com/douglascorreacavasso/CIS/actions/runs/49150720482, job 151196736300. Teste adicional de prioridade de referência parcial e verificação da interface adicionados posteriormente.

Commits: `6be40f7e0885446c71bdc2995b1089265700be51`, `009d53a6bc276318f07ed5d1e609f6bade78cb68`, `96fbf68a199cc99294d18e477669ca680585e478`, `4c3300965dfed8b7809434bce455ec7b272e2a5b`, `ab4168b907a15b5f190e32bd168dc6a8f4de3f32`, `0d5992537c7c71cc37e8791e7d4378a856ff3e95`, `9944582ce4b799cbc6dc4707bfc3fd4b54a20ad7`.

Limites: histórico aumenta o uso do disco conforme versões distintas; não tem limpeza automática. A recuperação restaura os bytes do resultado, não todos os parâmetros de processamento. Interface real, Windows, LaMa, GPU e qualidade perceptual não homologados. Não houve processamento das fotos pessoais nesta rodada. Nenhuma garantia de recuperação integral ou remoção completa; utilizar somente imagens próprias ou autorizadas para edição. A qualidade visual histórica segue reprovada até nova validação com material autorizado.

### Rodada 09 — 100 mil ciclos de verificação e repetição após correções (13/12/2026)

A revisão local de base foi `74d0a551637ce244fd14072382b2cc21d2b2354a`. Os três módulos examinados foram comparados por hash Git com a revisão atual antes das alterações. Bancada CPU determinística (seed 20261213, OpenCV 4.13.0, NumPy 2.3.5), 20 mil microcasos por grupo, executada duas vezes com a mesma sequência de entradas; total de 200 mil chamadas de verificação. Não são 200 mil execuções completas do aplicativo, fotografias, agentes ou alterações de código.

| Grupo | Casos por execução | Falhas antes | Falhas depois |
| --- | ---: | ---: | ---: |
| Limites de dimensão | 20000 | 2239 | 0 |
| Decodificação de máscaras | 20000 | 0 | 0 |
| Consenso | 20000 | 2000 | 0 |
| Escaneamento e limites da seleção | 20000 | 3909 | 0 |
| Integridade de restauração de superfícies | 20000 | 0 | 0 |
| Total | 100000 | 8148 | 0 |

Antes: 91.852 casos aprovados em 27,053 s. Depois: 100.000 invariantes aprovados em 24,588 s. Foram reproduzidos e corrigidos três tipos de defeito: produto de dimensões NumPy sujeito a overflow, falha do consenso ao receber candidatos com formas incompatíveis, fechamento morfológico invadindo lacunas não selecionadas. Commits `a2a266e7bef7968ca2f446ba34c21990b01f22dc`, `c647f736186d63110dc3d81ad0c6b9d4a6e5b72e`, `a24f749b132824f0141b0a705e047b16fadddc0d`. Os hashes dos três módulos testados após correção coincidiram com os arquivos publicados. Três regressões direcionadas acrescentadas em `e6342c7cec9d2def2a811a7615dc869c93419821`; execução CI https://github.com/douglascorreacavasso/CIS/actions/runs/49115480080. **CI confirmado: 46 testes aprovados, zero reprovados (1,845 s), job 151084678728; execução completa bem-sucedida.**

**Qualidade visual continua REPROVADA.** Na bancada de superfícies sintéticas (24×32, defeito de 3×3, 10 mil casos por motor Telea/NS alternados), o MAE em relação à referência original melhorou em 15.546, piorou em 4.422 e ficou igual em 32. A distribuição não mudou depois das correções de integridade, que não alteraram os dois motores avaliados.

| Superfície | Casos | MAE menor | MAE maior | Igual |
| --- | ---: | ---: | ---: | ---: |
| Gradiente | 4000 | 3961 | 39 | 0 |
| Faixas | 4000 | 2606 | 1388 | 6 |
| Diagonais | 4000 | 2661 | 1330 | 9 |
| Textura | 4000 | 3009 | 979 | 12 |
| Círculo | 4000 | 3309 | 686 | 5 |

O estudo distingue invariantes de qualidade. A documentação oficial OpenCV 4.13 (https://docs.opencv.org/4.13.0/d7/d8b/group__photo__inpaint.html) define as máscaras binárias de região editável e os dois algoritmos clássicos. O estudo de avaliação de intervenção espacial (https://link.springer.com/article/10.1007/s44163-026-01767-2) fundamenta a distinção entre fidelidade na região e preservação fora dela; o projeto Hypothesis (https://github.com/HypothesisWorks/hypothesis) demonstra a utilidade de entradas geradas e redução de contraexemplos. Nesta rodada usamos NumPy com seed fixa, não Hypothesis. Recomendações: medir continuidade de bordas e similaridade estrutural, registrar piores casos, testar resoluções maiores e comparar contra referência limpa conhecida. Não treinar nem aprovar resultados somente pela ausência de exceção.

As fotografias pessoais não foram publicadas; o relatório da rodada anterior registrou 0/13 aprovadas visualmente. Nesta rodada não houve nova homologação do lote Titanic nem avaliação de LaMa/GPU. Nenhuma promessa de remoção perfeita. O seletor sem treino e a qualidade em superfícies geométricas seguem pendentes. Os 11 motores e arquivos de aprendizagem foram mantidos.

### Rodada 08 — homologação do fluxo da API e preparação do lote Titanic (13/12/2026)

Base: `f1596178d07c30b48116a07520c92e82554aa709`. Foi executada uma nova bateria, sem alterar motores ou dados históricos. Novos testes importam a API real e utilizam diretório temporário, leitor, codificador, persistência, máscaras, motores CPU e resposta real da rota; oficina, aquecimento LaMa, seletor treinado e detecção de rostos isolados para não alterar aprendizagem nem depender de GPU. Receitas desligadas nos casos novos.

- Fluxo de envio → restauração de defeito sintético → gravação de candidatos e mapa de confiança → validação do resultado e SHA-256 do original. Proteção e áreas fora da autorização preservadas pixel a pixel; erro reduzido frente ao defeito; máscara inválida não sobrescreve resultado existente.
- Lote de 13 uploads sintéticos distintos: índices independentes, conteúdo e hashes dos 13 originais verificados. Este teste não equivale a restaurar as 13 fotos reais.
- Escaneamento de texto sintético próprio com original conhecido: mede cobertura de detecção e MAE antes/depois, testa a rota real de restauração após escanear. **Executado:** cobertura dos pixels da marca sintética 100%; MAE de 110,000 para 0,721875, motor Telea; carimbo detectado. Resultado restrito ao cenário simples de fundo uniforme. CI 42 testes aprovados, 0 reprovados (1,923 s), benchmarks anteriores aprovados, job 151070174559. Teste adicional do caminho real de remoção por carimbo, com proteção e original conhecido, publicado no commit `235bd39764d75c60e129aceee2fd72020d8e8b79`; **Resultado confirmado:** 43 testes aprovados, 0 reprovados (1,862 s), run https://github.com/douglascorreacavasso/CIS/actions/runs/49110977744, job 151070424901. Carimbo executado pela rota real: 1 cópia, MAE 110,000 → 4,079505 na região editável, proteção e original preservados. Redução de MAE aproximada de 96,29% no cenário sintético; não significa percentual de recuperação em fotografias reais. Os dois benchmarks e os três cenários de referência também concluíram.
- CI do commit `bbf2ce764fe45d30600f78d34053294af61239fa`: 41 métodos aprovados, zero reprovados (0,414 s), 24 execuções do benchmark clássico, 45 candidatos da bancada principal e três cenários de referência concluídos. Run 49110834291, job 151069963868. Nova execução do commit `13bd0cd93d03689bd25b0f979bf294071ebb7e2e`: https://github.com/douglascorreacavasso/CIS/actions/runs/49110899154.

O histórico de desenvolvimento menciona 13 fotos Titanic testadas em 02/12/2026, com resíduos na foto 7 (escada) e bordas. As fotografias originais não foram localizadas na árvore Git nem na busca da biblioteca nesta rodada; não substituir por imagens semelhantes nem afirmar que foram testadas. Aguardar fornecimento das imagens próprias ou autorizadas para edição, preferencialmente junto dos originais de referência se existirem. O lote histórico permanece NÃO TESTADO nesta versão. LaMa, GPU, interface Windows e remoção completa em fotografias reais não homologados. O problema de seleção sem treino da rodada 07 permanece aberto; aprovação de integridade não significa aprovação da qualidade visual.

### Rodada 07 — referências alternativas e avaliação do seletor (13/12/2026)

Base: `e5d835726946d8733316feea702521fbbf97df76`. O mecanismo de várias fotos rejeita alinhamentos não finitos, usa mediana da diferença de iluminação no anel conhecido, exige erro fotométrico P90 do anel <= 12 e diferença residual superior a max(2, 2 × P90) para aceitar pixels de referência. Limiares iniciais heurísticos, não calibrados em fotografias reais; podem rejeitar referências válidas e não provam ausência de alterações semânticas. Testes sintéticos de referência limpa deslocada com mudança de luz, mesma imagem defeituosa com mudança de luz, outra cena e alinhamento não finito.

A bancada agora compara o MAE do candidato escolhido com o menor MAE dos candidatos produzidos no mesmo cenário; o original é usado apenas para mensuração offline. Empate em MAE arredondado a três casas é contado como melhor/empate. Também executa o motor de várias fotos isoladamente com três alternativas e exige recuperação exata na região sintética limpa e recusa das duas referências incompatíveis. Não houve treinamento nem alteração dos dados de aprendizagem. O benchmark do seletor continua sem modelo treinado, portanto não valida decisões do modelo pessoal. MAE isolado não é métrica de qualidade perceptual universal.

Commits: `2f28a576eb3de4c434f66af94a0a4b8d9f102592` (motor), `7c193efa9dbc79bdd7158eef75b7976f3d75bfbc` (quatro testes novos), `cfca122315c1104cbc09f77327595af0e81d1f4e` (bancada). Execução final: https://github.com/douglascorreacavasso/CIS/actions/runs/49064784593. **Resultado confirmado:** 39 regressões aprovadas, zero reprovadas (0,416 s); quatro novos testes aprovados. Benchmark clássico de 24 casos, 45 candidatos do benchmark principal e três cenários adicionais de referência concluídos. Referência limpa deslocada: MAE 0 na ROI, erro de gradiente 24,703; mesma imagem defeituosa e outra cena recusadas. Dez dos 11 motores agora têm pelo menos um candidato medido em bancada; LaMa não testado.

| Cenário | Escolhido pelo seletor sem treino | Menor MAE | MAE escolhido | MAE mínimo |
| --- | --- | --- | ---: | ---: |
| contornos | tons | grupos | 75,529 | 4,771 |
| grade | particulas | grupos | 40,514 | 0 |
| gradiente | particulas | ns | 1,667 | 1,195 |
| interface | grupos | frequencias | 85,500 | 65,871 |
| textura | frequencias | ns | 42,119 | 40,210 |

Achado crítico: 0/5 escolhas coincidiram com o menor MAE arredondado. Média simples da diferença de MAE: 26,6564. A maior divergência é em contornos (70,758), seguida de grade (40,514). Não declarar aprovação da qualidade do seletor; a bancada passou nos testes de execução e integridade, mas a heurística sem treino precisa de revisão, especialmente para estruturas geométricas. Comparações restritas aos candidatos gerados nestes cinco cenários. Não alterar os pesos para decorar estes cinco casos; separar calibração e avaliação futura. Job 150924435129, artefato 16655102567. Homologação integral: NÃO TESTADO.

### Rodada 06 — máscaras, elegibilidade do seletor e contornos (13/12/2026)

Base: `20413af516f8c12c7090dc38afa0d3f0b969d23f`. Objetivo: evitar perda silenciosa da proteção declarada pelo usuário, separar notas válidas negativas de notas ausentes e ampliar a avaliação de restauração em imagens sintéticas autorizadas.

- Máscara ausente continua significando máscara vazia; máscara fornecida e ilegível agora interrompe a operação. Validação de base64, limite de bytes e dimensões reconhecidas antes de decodificar; formatos de máscara desconhecidos são recusados. Preservada a regra de alfa para RGBA e redimensionamento por vizinho próximo. Limiar de 16 bits proporcional ao de 8 bits. Ainda não há teste real de todos os canvases, formatos ou dispositivos.
- O consenso conserva a mediana ponderada por blocos. No pipeline, elegibilidade explícita separa pontuações finitas negativas de pontuações ausentes ou não finitas; chamadas antigas sem elegibilidade mantêm o filtro anterior. O seletor prioriza candidatos com notas válidas. Diagnóstico de consenso gerado, insuficiência de notas ou indisponibilidade. Não se garante que gerar mais candidatos significa melhor resultado visual.
- Bancada ampliada de quatro para cinco cenários de 120 × 80: gradiente, textura, grade, interface e contornos. Além do MAE na região editável, mede PSNR e erro médio absoluto da magnitude do gradiente Sobel. Logs dos motores redirecionados para stderr para manter JSON válido. Não mede OCR, semântica ou fidelidade completa de textos. LaMa e várias fotos continuam não avaliados por ausência de pesos/referências.
- Seis testes novos: máscara ausente versus inválida, alfa/redimensionamento, dimensão excessiva antes de decode, 16 bits, consenso com notas negativas e seleção com notas inválidas.

**Evidência confirmada:** execução intermediária https://github.com/douglascorreacavasso/CIS/actions/runs/49063424976, 35 testes aprovados; no conjunto anterior de quatro cenários o consenso passou de 2/4 para 4/4. Execução final https://github.com/douglascorreacavasso/CIS/actions/runs/49063474454, job 150920274540, 35 regressões aprovadas, zero reprovadas (0,307 s). Benchmark clássico de 24 execuções concluído; benchmark ampliado produziu 45 candidatos avaliados em 55 combinações planejadas, nove motores com 5/5 cada, incluindo consenso; LaMa e várias fotos 0/5 cada. Todos os candidatos produzidos passaram nos invariantes de integridade verificados. Artefato 16655390184.

Commits: `60ec26aaa2b692ac2f67ff33953d6046c9b92ff9` (máscaras), `b457018fc54b78eee27ce7337fe5a6a3de59ca80` (notas), `4bb86b719a2779920939d24b87d82d2de3d04743` (regressão), `a107fb7250ff75a100b1a97dd82ebe5eeabb0321` (bancada).

Pendências: métricas em resoluções maiores, OCR e geometria em imagens autorizadas, avaliação do seletor frente ao original conhecido, processamento com referência alternativa, LaMa, memória/VRAM real, segurança integral, UI e instaladores. Nenhum motor removido nem dados históricos alterados. Homologação integral: NÃO TESTADO.

### Rodada 05 — limites de dimensões e bancada dos motores (13/12/2026)

Base: `67ec9c137f55e2fbdae2d81442b31c068468dd19`. Limite inicial conservador: 36 milhões de pixels decodificados no leitor compartilhado, sem alterar o limite anterior de 12.000 pixels por lado para redimensionamento. PNG com IHDR válido para inspeção tem dimensões lidas diretamente; outros formatos reconhecidos pelo Pillow têm dimensão inspecionada sem carregar pixels. Rejeição de dimensões inválidas e avisos de descompressão excessiva. O fallback de remoção de prefixo também passa pela inspeção antes da decodificação. Formatos não reconhecidos pelo inspetor continuam no caminho legado, com limite após decodificação e antes de normalização; por isso não há proteção pré-decode universal. A máscara da API ainda possui caminho separado a revisar. Imagens acima do limite devem ser reduzidas em uma cópia externa; não alterar o arquivo original. O limite não é garantia de consumo máximo de RAM e precisa de avaliação em hardware real.

Cinco regressões adicionais: PNG com cabeçalho gigante bloqueado antes de chamar o decoder, JPEG inspecionado sem carregar pixels, PNG válido preservado pixel a pixel, limite pós-decode antes de normalização e cabeçalhos inválidos/desconhecidos. Pillow incluído no CI e leitor incluído nos gatilhos.

Nova bancada `testes/benchmark_marca_motores.py`: quatro imagens sintéticas de 120 × 80 px, com gradiente, textura, grade e interface; defeito retangular e área protegida. Executa restaurador real, com seletor sem treino simulado, receitas desativadas, detecção de rostos simulada, pesos de feedback neutros, sem fotos alternativas e sem baixar LaMa. Mede MAE na região editável e verifica entrada intacta, dimensões/dtype, igualdade fora da autorização e mapa de tipos limitado à área. Não é teste de qualidade perceptual nem de todo o produto.

| Motor | Candidatos avaliados / 4 |
| --- | ---: |
| camada | 4 |
| frequencias | 4 |
| particulas | 4 |
| telea | 4 |
| ns | 4 |
| clonagem | 4 |
| lama | 0 |
| varias_fotos | 0 |
| tons | 4 |
| grupos | 4 |
| consenso | 2 |

34 candidatos avaliados em 44 combinações previstas; 10 sem candidato (incluindo LaMa sem pesos e várias fotos sem referência). Os dois cenários sem consenso não devem ser interpretados como falha reproduzida; investigar a elegibilidade do motor. Nove dos 11 mecanismos produziram candidatos; todos os candidatos gerados passaram nos invariantes verificados. MAE detalhado no artefato JSON, não estabelecer ranking geral a partir de quatro imagens pequenas.

**CI confirmado:** 29 regressões aprovadas, zero reprovadas (0,501 s no último workflow); benchmark clássico de 24 execuções e novo benchmark concluídos. Evidência: https://github.com/douglascorreacavasso/CIS/actions/runs/49060874738 (job 150911911156, artefato 16653652957). Commits: `5954b4691890ca57f13c18227135005732e052d5`, `1177fd5c19dda8c0d1793dc5a00370fb8a7e4d1f`, `b8c9753b6ce96d2e4e975c893cea8d3d4e4afab4`, `bdc0f9f4c4a3c06663d48139d0219dc5721d7ad1`, `b04a817a6cf6d142980ebdfaa75a61fc6f9f7d7b` e `0f76ad06c6fd39bc9fa2f5aedf08d60df349b254`.

Pendências: validação de todos os formatos antes de alocar pixels, máscaras recebidas, qualidade em imagens reais autorizadas, benchmarking de memória e GPU, referência para várias fotos, LaMa, interface, instaladores. Nenhum motor ou dados de aprendizagem removidos. Homologação integral: NÃO TESTADO.

### Rodada 04 — memória e concorrência (12/12/2026)

Base anterior: `1f175a791721c37d4e1f48b3cc0c929b451ae738`.

| ID | Melhoria | Limite |
| --- | --- | --- |
| P01 | Consenso por blocos de linhas: pilha, ordenação e mediana ponderada calculadas em blocos; mapa de tipos por máximo incremental | Mantém os candidatos completos em RAM; limite de 1 milhão de elementos da pilha por bloco, exceto mínimo de uma linha |
| P02 | Descartar notas não finitas no consenso e recusar pesos inválidos ou soma zero | O seletor geral ainda necessita validação própria de notas |
| P03 | Se o consenso falhar por MemoryError, manter candidatos individuais disponíveis | Não impede encerramento por falta de memória pelo sistema operacional |
| P04 | Serializar operações mutáveis da API de restauração por trava não bloqueante; liberar em finally | Uma instância do servidor; operação concorrente recebe mensagem para tentar novamente, sem fila automática |
| P05 | Consultas de estado da oficina e aprendizado continuam acessíveis enquanto processamento está em andamento | Não garante isolamento da oficina em segundo plano nem de outros processos |
| P06 | Testes de equivalência da mediana ponderada, pesos inválidos, concorrência real de threads e liberação da trava em exceção | Bancada isolada; fluxo HTTP/UI real ainda não homologado |

Commits: `852f2c1e45416382bf8be3b3af00a75848f4779d` (consenso), `0380a57ae3e402f049359aeff7e89e5a013ae895` (trava), `52c0aaf67a88c1130463720d483202a966ffb8c4` (integração servidor), `69afc789c87285cf6409d6d8178e8e4603701e01` (testes).

A meta é preservar a equivalência pixel a pixel para entradas válidas, não alterar a qualidade do resultado. O orçamento de elementos limita temporários, mas não é uma medida de consumo efetivo de RAM. Não declarar redução percentual de memória sem perfil comparativo real. Quatro novos métodos de regressão, além dos vinte anteriores. **Resultado CI confirmado:** 24 métodos de regressão aprovados, 0 reprovados (0,289 s), incluindo os quatro novos. Equivalência exata de imagem e mapa em nove subcasos de blocos e três dimensões, concorrência com threads reais e operação simulada, pesos inválidos e liberação da trava. Benchmark clássico de 24 execuções novamente concluído; artefato 16644740981. Evidência: https://github.com/douglascorreacavasso/CIS/actions/runs/49038976397 (job 150840558231).

Pendências: limite de pixels antes da decodificação, memória de todos os candidatos e galerias, cancelamento/fila e progresso visual, controle da configuração global durante aprendizagem, testes com imagens grandes reais, medição RAM/VRAM, integração completa da interface e plataformas desktop. Nenhum motor removido; dados históricos não modificados.

### Rodada 03 — segurança da importação web (12/12/2026)

Base: `3d37264ff0451f23df47a9163f9affe3fa66b5de`. Objetivo: proteger o servidor local e as imagens de trabalho sem modificar os motores de restauração.

| ID | Melhoria | Estado da verificação |
| --- | --- | --- |
| S01 | Restringir importação remota a HTTP/HTTPS e portas padrão, sem credenciais na URL | APROVADO em teste isolado |
| S02 | Verificar endereços DNS públicos, incluindo IPv4/IPv6, e rejeitar destinos privados, locais, reservados, multicast, endereços de transição e respostas mistas | APROVADO nos casos simulados |
| S03 | Conectar ao IP validado preservando o hostname HTTP/TLS, sem proxy implícito | APROVADO com transporte simulado; TLS real pendente |
| S04 | Validar cada redirecionamento antes de nova conexão e limitar a cinco redirecionamentos | Bloqueio de redirect privado APROVADO; cadeia real pendente |
| S05 | Aceitar resposta HTTP 200 com tipo de imagem, octet-stream ou sem tipo declarado; rejeitar HTML declarado e entradas vazias | APROVADO nos casos simulados |
| S06 | Limitar a 40 MiB pelo cabeçalho e pelos bytes efetivamente recebidos | APROVADO nos casos simulados |
| S07 | Limitar corpo HTTP das rotas /api/marca/ a 56 MiB antes da leitura; rejeitar comprimento inválido e Transfer-Encoding | APROVADO em teste isolado do tratador |
| S08 | Adicionar servidor.py aos gatilhos de regressão da restauração | Alteração publicada |

Decisão de segurança: links de rede interna, localhost, portas alternativas e URLs com credenciais não são aceitos na importação remota; para imagens próprias nesses ambientes, utilizar a importação por arquivo local. Algumas origens públicas podem declarar MIME incorreto ou depender de autenticação; não há promessa de compatibilidade com todas as páginas. Sem cookies nem autenticação automática. A política não tenta contornar restrições de acesso nem substitui a autorização de uso da imagem. O prazo de download é verificado entre etapas e leituras, com timeout de socket; não constitui garantia absoluta de 30 segundos, especialmente durante DNS e operações bloqueantes. Limite de pixels antes da decodificação, timeout do corpo recebido, concorrência e TLS real ainda precisam de validação.

Commits: `548b609faa48f5eb23a76cffc1bceaf6f336bc07` (importação), `03ee3cd6cb06b6769bc0870fbdf19602028e300b` (HTTP), `fa727791695e60393779ba6aa530744e6f96028f` (regressões), `774fb3b8c24fdedf93a573cf2998a86d82cd5baf` (gatilhos CI).

**Evidência confirmada:** execução https://github.com/douglascorreacavasso/CIS/actions/runs/49019173735, job 150776419151. 20 métodos de regressão aprovados, zero reprovados (0,368 s); seis métodos novos com subcasos de DNS, URL, download, redirect, tamanho e tipo da resposta, e envelope HTTP. O benchmark sintético anterior de 24 execuções também concluiu e o artefato foi publicado. A rede, DNS, transporte e tratador foram simulados nos novos testes; não houve teste contra sites de terceiros, TLS real, Windows ou GPU. Nenhum motor ou dado de aprendizagem foi removido. Homologação integral: NÃO TESTADO.

### Rodada 02 — integridade e persistência (12/12/2026)

Base: `0fd692df84417e58eb06f20fa595efbe0d38840a`. A primeira prioridade é evitar perda de dados, antes de ajustar a qualidade visual.

| ID | Alteração | Evidência / limite |
| --- | --- | --- |
| I01 | Todas as gravações PNG da API usam codificação validada e arquivo temporário único no mesmo diretório, flush/fsync e substituição atômica | Código publicado; não é uma transação envolvendo todos os arquivos da sessão |
| I02 | Estado JSON usa o mesmo mecanismo atômico; falha de publicação mantém a versão anterior | Teste de falha simulada adicionado |
| I03 | Alocação de índices de fotos protegida por trava em uma instância do servidor, com recusa de sobrescrita | Não garante exclusão mútua entre processos ou instalações distintas |
| I04 | SHA-256 dos bytes de entrada e do PNG normalizado registrado no estado de novos uploads | Não armazena os bytes brutos de origem nem verifica automaticamente uploads históricos |
| I05 | Limite de 40 MiB para base64, validação de formato e rejeição de entrada vazia | Limite do corpo HTTP e de pixels antes do decode ainda pendentes |
| I06 | Se nenhum motor produzir candidato, ou toda a área estiver protegida, o resultado anterior não é substituído | Testes isolados da rota com dependências simuladas |
| I07 | Ampliação calculada antes da publicação do resultado final | Falha da ampliação não substitui a imagem anterior neste fluxo; metadados/candidatos não são transacionais |
| I08 | Identificador de candidato validado e arquivo ausente/ilegível rejeitado antes de seleção | Teste de integração da interface pendente |

Commits: `f0cf0dc1732539544f4b9cf93c3a627fd9c9b4d0` (código), `1ebdf28b6ec73c732c241b5bcb8cf12e30bd4607` (testes). Execução CI sobre o código, antes dos nove testes adicionais: https://github.com/douglascorreacavasso/CIS/actions/runs/49018365939 — sucesso. Os novos testes cobrem PNG de 16 bits e hash, recusa de sobrescrita, falha de publicação, falha de codificação, JSON, base64 válido/inválido, limite, ausência de motor e proteção total. **Resultado confirmado da nova execução:** 14 testes de regressão aprovados, zero reprovados (0,160 s), incluindo os nove novos testes. O benchmark de CPU de 24 casos foi novamente concluído e seu artefato publicado. Evidência: https://github.com/douglascorreacavasso/CIS/actions/runs/49018421562 (job 150773973428). Os testes de persistência utilizam arquivos temporários reais; as falhas de codificação/publicação e dependências de rota são simuladas. O conjunto não comprova queda de energia real, concorrência multiprocesso ou instalação em Windows.

Continuam pendentes: validação de destino/redirect de URL, limites de recursos antes da decodificação, concorrência entre processos e entre etapas de uma sessão, transação de múltiplos arquivos, inspeção do hash na leitura, retenção do original bruto com política de espaço, recuperação após queda de energia e regressão integral de UI, GPU e instaladores. A atomicidade aqui é por arquivo, não promessa de durabilidade total após perda de energia. Não foram removidos motores nem alterados os dados de aprendizagem.

### 1. Inventário técnico da versão encontrada

| Componente | Papel observado | Situação |
| --- | --- | --- |
| marca_api.py | Rotas de importação, escaneamento, seleção, remoção, galeria, biblioteca, retoques, ampliação e feedback | Código revisado; fluxo integral não testado |
| marca_dagua.py | Máscaras, esqueletos, camada, identificação de repetições e preenchimento | Funções identificadas; acurácia pendente |
| carimbo.py | Modelo de carimbo, decomposição de sobreposição e tratamento de regiões opacas | Código parcialmente revisado; acurácia pendente |
| restaurador.py | Candidatos, auditor, seletor, consenso, mapa de confiança, variantes e LaMa | Fluxo principal revisado |
| apagador.py | Reconstrução especializada de objetos circulares, textura, halo e linhas | Preservado; não confundir com a API de marcas |
| receitas_marca.py / oficina_marca.py | Combinações, avaliação e aprendizagem | Contratos observados na API; avaliação completa pendente |
| retoque_marca.py | Retoque direcional, interpolação e Telea | Revisado |
| imagem_robusta.py | Decodificação e normalização de imagens | Revisado parcialmente |
| cena.py / restaurar_cena.py | Estrutura e preenchimento orientado pela cena | Contratos observados |
| biblioteca_carimbos.py | Biblioteca de modelos | Contrato observado |
| superres.py | Ampliação opcional | Contrato observado |
| servidor.py / web/ | Integração do servidor local com interface existente | Rotas identificadas; navegação real pendente |

Motores cadastrados no restaurador: camada, frequências, partículas, Telea, Navier–Stokes, clonagem, LaMa, várias fotos, tons, grupos e consenso. Não substituir essa arquitetura por um único algoritmo. O seletor utiliza notas e experiências; o julgamento visual sem original não comprova exatidão.

### 2. Diagnóstico e primeira rodada aplicada

| ID | Achado e efeito | Tratamento | Estado |
| --- | --- | --- | --- |
| M01 | Listagem aceitando somente dois dígitos: o índice 100 era ignorado e podia ser reutilizado | Reconhecer nomes canônicos de originais com mais dígitos; ignorar derivados e diretórios | APROVADO no teste unitário; fluxo de upload pendente |
| M02 | Retoque expande a máscara e podia atingir áreas protegidas | Reaplicar proteção ao resultado final; rejeitar máscara totalmente protegida | Alteração publicada; regressão pendente |
| M03 | Resultado anterior ilegível ou variante inexistente não recebia tratamento explícito | Validar antes de chamar o motor | Alteração publicada; regressão pendente |
| M04 | Galeria assumia sucesso mesmo quando nenhum motor produzia resultado | Informar ausência de resultado e motivo, sem sobrescrever o resultado anterior | Alteração publicada; regressão pendente |
| M05 | Carimbo declarava 100% recuperado apesar de haver estimativas e áreas opacas | Classificar conservadoramente como estimado; registrar contagem de opacos já fornecida pelo motor, excluir áreas protegidas da máscara e corrigir contagem vazia | Alteração publicada; classificação granular pendente |
| M06 | Variantes aplicavam dilatação sem reaplicar proteção ao candidato e mapa | Limitar ambos à área autorizada | APROVADO no teste isolado com candidato simulado; UI pendente |
| M07 | Configuração temporária podia permanecer alterada após exceção fora do motor | Usar gerenciador de contexto no ciclo dos motores | Alteração publicada; concorrência ainda não resolvida |
| M08 | Consenso não aplicava explicitamente o limite ao mapa de tipos | Aplicar a mesma máscara de autorização ao mapa | Alteração publicada; regressão pendente |

Riscos adicionais de auditoria (não corrigidos nesta rodada): download por URL sem política de destino/redirect completa; sessões e índices alocados sem trava explícita; gravações de imagens sem verificação de retorno de imwrite; alteração simultânea de configuração global; consumo de memória do consenso e da galeria; normalização para BGR 8 bits e composição da transparência sobre branco; perda de resolução no retoque posterior à ampliação; falhas do LaMa memorizadas até reinicialização/troca de dispositivo. Revisar antes de modificar contratos existentes. Não confundir achado estático com falha reproduzida.

### 3. Pesquisa comparativa e decisões técnicas

| Referência | Contribuição | Uso proposto no CIS |
| --- | --- | --- |
| OpenCV Telea e Navier–Stokes | Preenchimento local por informação do entorno | Baselines rápidos de CPU; testar bordas, máscaras estreitas e fundos lisos |
| Criminisi, Pérez e Toyama (2004) | Propagação de estruturas e síntese por exemplos | Comparar com clonagem e preenchimento de textura existente |
| Barnes et al., PatchMatch (2009) | Correspondência aproximada de patches | Avaliar custo e qualidade em fundos repetitivos; sem importar implementação sem licença |
| GIMP / Resynthesizer | Fluxo de cura por textura e seleção manual | Referência de usabilidade; GPL-3.0 exige revisão antes de incorporar código |
| LaMa (WACV 2022) / IOPaint | Inpainting neural para regiões extensas | Manter motor opcional existente; verificar pesos, licença, desempenho e fallback |
| GIMP, máscaras de camada | Edição não destrutiva | Separar máscara, proteção, histórico e saída |
| scikit-image metrics | Métricas de qualidade com referência | Avaliação independente, sem exigir dependência de produção |
| Dekel et al. (CVPR 2017) | Evidencia limites e riscos de marcas visíveis | Referência de contexto e proteção de autoria; ensaios somente em material autorizado |
| WDNet (WACV 2021) | Estudo de decomposição de marcas visíveis | Referência científica; não confundir reconstrução estimada com original |

A pesquisa não implica que os projetos foram instalados nem que um modelo novo supera os motores atuais. Avaliar licença do código, dos pesos, dos datasets e de redistribuição separadamente. Não utilizar imagens coletadas indiscriminadamente de sites; criar fixtures e utilizar materiais com permissão.

Fontes consultadas em 12/12/2026:
- https://docs.opencv.org/4.5.3/d7/d8b/group__photo__inpaint.html
- https://www.microsoft.com/en-us/research/publication/region-filling-and-object-removal-by-exemplar-based-inpainting/
- https://gfx.cs.princeton.edu/pubs/Barnes_2009_PAR/index.php
- https://github.com/bootchk/resynthesizer
- https://developer.gimp.org/core/algorithm/inpainting/
- https://www.gimp.org/tutorials/Layer_Masks/
- https://github.com/advimman/lama
- https://www.iopaint.com/models/erase/lama
- https://scikit-image.org/docs/stable/api/skimage.metrics.html
- https://research.google/pubs/on-the-effectiveness-of-visible-watermarks/
- https://ieeexplore.ieee.org/abstract/document/9423339

### 4. Backlog priorizado de evolução (propostas; não implementadas salvo seção 2)

| Área | Prioridade | Entregáveis |
| --- | --- | --- |
| Integridade | P0 | 1. Original imutável; 2. hash do original; 3. escrita atômica e validação de PNG; 4. prevenção de sobrescrita e conflitos; 5. limite de pixels antes de decodificar; 6. rejeição clara de entrada malformada; 7. tratamento de disco cheio; 8. recuperação após interrupção |
| Segurança | P0 | 9. Validar protocolo, destino e redirecionamentos de downloads; 10. impedir acesso involuntário a serviços privados; 11. limitar corpo, tempo e concorrência; 12. validar nomes e parâmetros; 13. política de privacidade das imagens; 14. auditoria de dependências e pesos; 15. permitir apagar sessões próprias de forma segura |
| Máscaras | P1 | 16. Prévia separada da imagem; 17. edição por pincel/borracha e zoom; 18. máscara de proteção sempre dominante; 19. precisão de bordas e transparência; 20. múltiplas regiões independentes; 21. undo/redo; 22. indicar áreas não selecionadas; 23. validar tamanho e coordenadas no servidor |
| Fidelidade | P1 | 24. Comparação por fundo liso, gradiente, textura e desenho geométrico; 25. proteção de texto, ícones, linhas e logotipos legítimos; 26. usar original/layer autorizado quando disponível; 27. avaliar continuidade de borda; 28. evitar halos e desfoque; 29. manter perfil de cor e transparência quando suportado; 30. diferenciar estimativa de reconstrução neural; 31. medir diferenças fora da região; 32. evitar ampliação automática que mascare defeitos |
| Seleção | P1 | 33. Comparar motores sob o mesmo orçamento e máscara; 34. usar conjunto de validação separado do treino; 35. medir taxa de escolha do melhor candidato; 36. apresentar alternativas e motivo da escolha; 37. lidar com empate, ausência de motor e notas não finitas; 38. calibração de confiança; 39. revisão manual nos casos ambíguos |
| Performance | P1 | 40. Medir latência p50/p95 e RAM/VRAM; 41. evitar carregar galeria integralmente quando possível; 42. dividir regiões grandes em blocos com emenda validada; 43. fila com cancelamento/progresso; 44. CPU fallback; 45. tratar falta de VRAM; 46. evitar concorrência em configuração mutável; 47. verificar pesos e cache antes de uso |
| Interface e aprendizagem | P2 | 48. Antes/depois com divisor e zoom sincronizado; 49. sobreposição de diferenças; 50. mapa de confiança com legenda explícita; 51. histórico de tentativas e desfazer; 52. tutorial com imagens sintéticas; 53. tooltips PT/EN; 54. mensagens acionáveis; 55. exportação com nome distinto; 56. fluxo guiado para iniciantes; 57. teclado e acessibilidade |
| Validação e distribuição | P2 | 58. Testes de todos os formatos aceitos; 59. regressão da API e UI; 60. testes Windows 10/11, Linux/macOS; 61. instalação/atualização/rollback; 62. CI com artefatos de logs; 63. capturas reais; 64. documentação e manual bilíngues; 65. downloads reais e índice profissional |

Sequência: integridade e segurança antes de otimizar qualidade; instrumentação e conjunto de referência antes de ajustar o seletor; somente promover novo motor após comparação e aprovação. Os requisitos de UI/distribuição são transversais ao CIS, não devem causar regressão na geração de sites.

### 5. Arquitetura desejada e contratos

Entrada autorizada → leitura validada → cópia de trabalho → seleção e proteção → candidatos com metadados → auditoria de integridade → ranking e revisão → saída não destrutiva → feedback opcional. Preservar rotas atuais e os dados de aprendizagem. A proteção deve dominar todas as operações, inclusive variantes, consenso, receitas e retoques. A ampliação deve ser um passo distinto, com mapa e dimensões coerentes. Registrar identificador da sessão, hash, versão de motor, parâmetros, tempo, status e métricas; não armazenar credenciais ou imagens em logs. A falha de um motor não deve impedir os demais; a falha de todos não deve substituir uma saída válida anterior. Disponibilizar trilha de revisão sem afirmar que o conteúdo oculto foi recuperado com certeza.

### 6. Bancada de testes e resultados desta rodada

Benchmark de referência: `testes/benchmark_marca_sintetico.py`, executado em Python/Linux, CPU, OpenCV 4.13.0 e NumPy 2.3.5. Quatro fundos sintéticos de 300 × 180 px (gradiente, textura aleatória, grade, interface) e três opacidades (25%, 65%, 100%), com texto TESTE criado pelo script. Cada caso tem original conhecido e máscara exata. Duas técnicas × 12 casos = **24 execuções reais**. As 24 passaram nas verificações de dimensão, dtype, imutabilidade da entrada e igualdade exata fora da máscara. Isso mede OpenCV isolado, não o pipeline completo do CIS. Não existem limiares de qualidade homologados.

| Motor | MAE médio na máscara (menor melhor) | PSNR médio por caso na máscara (dB; maior melhor) | Tempo médio nesta execução |
| --- | ---: | ---: | ---: |
| Telea | 20,265 | 23,658 | 4,820 ms |
| Navier–Stokes | 21,790 | 25,243 | 4,433 ms |

MAE por fundo, Telea / NS: gradiente 0,935 / 0,264; textura 20,546 / 21,205; grade 40,484 / 44,868; interface 19,094 / 20,824. As médias das diferentes métricas podem ordenar os motores de forma diferente. O teste indica que não há vencedor universal e que a estrutura da cena precisa de atenção. O tempo é de referência, não representa a máquina do usuário nem imagens grandes.

Regressões adicionadas em `testes/test_regressao_marca.py`: cinco métodos de teste (sintaxe, índices canônicos, máscara vazia/protegida, motores clássicos com proteção e variantes protegidas). Executados no GitHub Actions, Ubuntu/Python 3.11, com checkout do repositório: 5 aprovados, 0 reprovados (0,091 s). Os testes usam mocks para isolar seletor, receitas, rostos e candidato de variante; não constituem homologação de todos os motores. O workflow `.github/workflows/marca-regressao.yml` também executou novamente o benchmark de 24 casos com sucesso e publicou o JSON. Evidência: https://github.com/douglascorreacavasso/CIS/actions/runs/49018097798 (job 150772916746; artefato benchmark-marca-cpu, ID 16636020046). Total nesta rodada: 24 execuções sintéticas locais + 24 no CI, além dos cinco métodos de regressão. Comandos de desenvolvedor a partir da raiz:

```text
python testes/benchmark_marca_sintetico.py
python -m unittest discover -s testes -p test_regressao_marca.py -v
```

Matriz futura: fundos uniformes, gradientes, padrões repetidos, texto pequeno, bordas e fotografias autorizadas; diferentes tamanhos de região, opacidades e compressões; RGBA, JPEG, PNG, WEBP, TIFF; máscara vazia, integral, no limite, totalmente protegida e conflitante; lote com 100+ imagens; arquivos danificados; falta de GPU, pesos, disco, RAM e interrupções; cliques simultâneos; comparação com original; testes de fluxo UI → API → arquivo e de geração posterior de site. Usar dados sintéticos reproduzíveis e separar imagens de ajuste/validação. Métricas: MAE, PSNR e SSIM na região e borda, pixels alterados fora da autorização, cobertura de máscara, latência, memória, taxa de falhas, acerto de seleção e inspeção humana. Limiar obrigatório de integridade: zero pixels alterados em área protegida e fora da região autorizada, sem ampliação; zero sobrescritas de originais. Limiares perceptuais por categoria a calibrar, não inventar.

### 7. Homologação e evidências

| Verificação | Estado |
| --- | --- |
| Acesso ao GitHub e identificação da base | APROVADO |
| Benchmark isolado OpenCV: integridade dos 24 casos | APROVADO |
| Qualidade perceptual dos motores do CIS | NÃO TESTADO |
| Regressões adicionadas no repositório (5 métodos; cobertura limitada) | APROVADO |
| GitHub Actions: benchmark e publicação do artefato | APROVADO |
| Rotas de galeria e retoque em servidor real | NÃO TESTADO |
| LaMa, CUDA, CPU fallback e pesos | NÃO TESTADO |
| Segurança, concorrência, arquivos grandes e recuperação | NÃO TESTADO |
| UI, capturas reais e distribuição multiplataforma | NÃO TESTADO |
| Homologação integral | NÃO TESTADO |

O ambiente de execução não conseguiu clonar o GitHub (DNS indisponível); a leitura e escrita ocorreram pelo conector GitHub. O GitHub Actions compensou parcialmente a restrição de clonagem local e concluiu o conjunto automatizado de CPU. A pasta Windows local não foi acessada. Nenhum teste completo em Windows, instalador ou GPU foi realizado. Os commits desta rodada são revisáveis e reversíveis; não representam uma versão final. Não foram alterados arquivos de aprendizagem nem removidos motores. Não criar outro documento de desenvolvimento por versão: acrescentar evidências, correções e resultados nesta seção, mantendo o histórico consolidado em ordem decrescente.

## Histórico da consolidação

### 12/12/2026 — consolidação e limpeza

- Inventariados 158.493 arquivos e aproximadamente 17 GB na estrutura antiga.
- Identificada uma junção quebrada chamada `PROGRAMA` que apontava para uma pasta ausente em Downloads.
- Comparadas as duas bases principais por caminho e hash.
- Adotada a base `ORIGEM_E\CIS - Clone Imagem Site` por conter a versão funcional mais completa.
- Incorporada a versão mais avançada de `aval_cis.py` e os dados de aprendizagem comprovadamente mais recentes da cópia de testes.
- Removidos da raiz operacional backups, caches, ambiente virtual, logs, cópias `.antes` e resultados volumosos de treino.
- Reunidos 3.340 sites/páginas históricas numa pasta externa única, preservando os grupos de origem.
- Alterado o contrato interno de saída para impedir que novos sites voltem a misturar-se ao código.
- Preservada a estrutura anterior numa área de recuperação reversível.

## Histórico anterior

O histórico detalhado legado está em `ESTADO_HISTORICO.md`; a arquitetura original está em `ARQUITETURA_ORIGINAL.md`.

## Instalação e uso

Consulte `README.md`, `LEIA_PRIMEIRO.md` e o manual histórico `LEIA-ME.md`. Os scripts atuais de instalação ainda precisam de homologação real conforme `HOMOLOGACAO.md`.

