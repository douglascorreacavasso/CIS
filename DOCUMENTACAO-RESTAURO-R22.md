# R22 — restauração explícita por máscara (CIS)
Métodos opcionais dentro da ferramenta existente de remoção: apenas arquivos locais próprios/autorizados, sem URL e sem processamento automático. O usuário confirma, importa pelo botão R22, pinta a máscara com Marca, usa Proteger como veto, seleciona um dos três métodos, compara Antes/Depois, desfaz a prévia ou exporta novo PNG, máscara e recibo JSON. Originais nunca são sobrescritos, bytes exatos da entrada e respectivos metadados codificados ficam na cópia local imutável; a imagem derivada tem sidecar de proveniência em vez de copiar cegamente EXIF/ICC que poderia ser incompatível com a imagem normalizada. A ferramenta estima pixels ocultos, não recupera verdade perdida.
- Harmônico: solução iterativa Laplace (4 vizinhos, domínio limitado, Dirichlet conhecido); textura fina pode perder contraste.
- Curvatura: solução iterativa biharmônica (minimização de energia Laplaciana, passo 0,02); pode gerar suavização ou halos; rejeita extrapolação extrema, indica convergência.
- Quadrático robusto: mínimos quadrados ponderados Huber em base [1,x,y,x²,xy,y²] no anel observado; recusa textura/borda fora do modelo. Não duplica plano linear, Telea/Navier, patches, pirâmide, LaMa, consenso e outros métodos já existentes.
Limites: imagem BGR8 16 MP, máscara exata 25.000 pixels e <=15%, seleção interna com contexto e crop máximo 512×512, proteção prevalece, saída fora seleção idêntica. Máscara vazia, incompatível, extensa ou junto à borda é recusada. Nenhum modo escolhido automaticamente, nenhum treinamento/atribuição/fusão de pesos. R22 não usa oficina automática/LaMa nem envia imagens à rede.
## QA sintético
4 imagens próprias geradas por arrays (plano linear, curvatura, borda, textura), sobreposição artificial branca. MAE dentro máscara (menor melhor):
| caso | Telea | Navier | plano CIS | harmônico | curvatura | quadrático |
|---|---:|---:|---:|---:|---:|---:|
| linear |1.199|0.669|0.020|0.576|0.957|0.018|
| curvatura |1.228|0.291|134.353*|0.894|1.055|0.025|
| borda |13.326|18.524|abstain|25.488|13.549|abstain|
| textura |21.460|20.156|abstain|20.350|18.719|abstain|
* plano aceitou parte e não resolveu todo defeito; não é baseline melhor. Nenhum método é universalmente melhor, e nenhum foi escolhido automaticamente. Medidos PSNR, SSIM global sobre amostras mascaradas (não SSIM janela espacial), erro Laplaciano de textura e MAE fora máscara. 15/15 checks de proteção, área e dimensões. 13/13 verificações de entrada real CIS + Edge headless com runtime do próprio CIS embutido: import local e original exato, prévia com pintura real, export e SHA, desfazer, negativas autorização/URL/máscara/path, zero page errors. Não houve edição de arquivos de terceiros, treinamento, ou validação física da janela desktop. 
## Reversão e preservação
Patch limitado a restauro_r22.py, restauro_api_r22.py, marca_api.py, web/marca.js. Sem alteração do monitor de acervo, pesos ou SQLite. O backup anterior guarda SHA dos arquivos alterados e ausência dos módulos novos.

