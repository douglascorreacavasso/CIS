# CIS — prévia de restauração de marca própria branca repetida R1 (26/12/2026)

**Candidata, não instalada.** Autorização material próprio/permitido obrigatória. Não se destina a marcas de propriedade de terceiros. Modo prévia experimental adiciona botão ao painel existente e rota serializada; nenhum comportamento padrão, resultado aprovado, original, histórico ou oficina é substituído. O usuário pode baixar a prévia separada. Nenhum projeto, dado pessoal, perfil, servidor local ou porta 8765 foi acessado.

## Método
Pincel manual amplo em uma cópia, mapa de evidência branca, correlação em posições/ângulos e bordas cortadas com energia visível normalizada, consenso de cópias independentes, inversão da composição branca semitransparente. Pixels opacos estimados por preenchimento restrito; nada fora da máscara estimada ou proteção muda. Se falta repetição, abstém. Alfas desconhecidos são estimados, não equivalem a recuperação exata. Oracle usa alfa conhecido unicamente para avaliação.

## Banco e comparação
4 DEV +12 holdouts próprios independentes, quatro fontes holdout não vistas no DEV, seis famílias de cena, opacidade 22–96%, sombras, posições/ângulos e bordas recortadas; 4 controles sem marca. Originais procedurais não entram na inferência. Baseline commit 9ce3f8a7a2952070e3f766a3583736d5a195f8f7, ciclo nativo carimbo.achar → guardar/carregar → tirar (mesmo núcleo API), não inclui receitas automáticas.

| Métrica holdout | CIS nativo | R1 |
|---|---:|---:|
| MAE na máscara (menor é melhor) |40,0228|7,5892|
| SSIM máscara |0,3073|0,7968|
| PSNR global (dB) |28,23|40,00|
| Precisão máscara |69,55%|98,93%|
| Recall máscara |27,31%|84,77%|
| Recall borda |16,67%|80,34%|
| MAE fora máscara verdadeira |0,03229|0,01894|
| P50 s |0,7281|0,0668|

10/10 gates pré-registrados, 4/4 controles limpos preservados (baseline mudou 3), proteção e pixels fora da máscara previstos intactos. Não é 100%: caso 9212 MAE28,15, caso 9206 recall47,4%; oracle independente MAE1,39. Pixels fora da máscara verdadeira ainda alterados em média 58 (baseline579).

## Integração real e limites
`marca_api.py` acrescenta `previa_branco_r1` antes da oficina. `web/marca.js` adiciona aceite explícito e prévia separada; botão original intacto. Distribuidor real `tratar_serializado` em raiz de dados sintética: enviar, escanear, autorização recusada, prévia, sete cópias, idempotência, original/resultado/história/proteção, abstinência pincel vazio, sem oficina. Provas em api-proof.json. Node --check aprovado. GUI Chromium real não homologada: wrapper /usr/bin/chromium existe, binário /usr/lib/chromium/chromium ausente; download oficial Headless Shell retornou 403 e foi interrompido. Windows offline; nenhuma promoção/instalação.

## R2 (não promover)
12 novos holdouts de alta opacidade/sombra +4 controles. R2 separa sombra e preenchimento saturado estimado. 6/9 gates; MAE11,7067→11,2056 (−4,28%, alvo −8%), sombra12,1527→11,2428 (−7,49%, alvo −10%), SSIM0,72686→0,71892. Precisão99,58%, recall62,23%, 4/4 controles intactos; sombra aplicada 2/8, saturação 5/12. Manter R1 candidata, R2 apenas contraprova, sem retuning.

## Artefatos verificados
- PNG R1 SHA256 7c4279c607356d20a5d9f253e780e409e0961430b060f679044dca8023aa8138
- ZIP R1 SHA256 2bd1ff96c8e562c9968d1f6a6d0b39720b57562b60f311fe5a963a9b1fad2512
- PNG R2 SHA256 b5c3b8a32f7b1fd300bc35837ca4a2ee7edcc6c0c5ade34dc0d31ba9875551fc
- ZIP R2 SHA256 8d92dc987988d12ff4e3dad0adec0fbaec234b1c567daef977c8f53eebb6b9ef
- Todos originais sintéticos próprios, entregues na Library. Nenhum material privado.
