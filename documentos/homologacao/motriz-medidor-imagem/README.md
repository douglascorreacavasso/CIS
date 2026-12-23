# CIS × MOTRIZ: medidor de imagem CPU 0.1.1 — candidato opt-in

Base CIS: 9ce3f8a7a2952070e3f766a3583736d5a195f8f7. Motor Medidor de Imagem CPU 0.1.1, subcomponente real da composição MÉTRON 0.1.2 (gate MOTRIZ [c69057ad2](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/commit/c69057ad2c375fd38fef6d177ff93079e7f72868); consolidação [1229a5ec](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/commit/1229a5ec4a95b69a8ffb94b7316ec6fd14697c8e)). As fontes próprias são incorporadas de forma isolada em motriz_medidor; somente importações qualificadas do motor mudam, fórmulas e núcleo são preservados. Hashes no source-manifest.json.

## Usar
No checkout candidato, com NumPy e Pillow já presentes:
- Padrão anterior: `python -B comparar_capturas.py original.png copia.png`
- Opt-in: `python -B comparar_capturas.py original.png copia.png --motriz`
- API Python: `comparar(original,reconstruido,motriz=True)`.
Sem opt-in, relatório anterior inalterado. Sem reduzir/redimensionar divergências; dimensões diferentes ainda levantam erro. A extensão retorna bloco motriz com caixas, alerta RGB anterior preservado, alerta ΔE perceptual, média/máximo e nitidez. Tile 32–128 px, 16–2048 px de imagem e até 256 tiles; fora disso, abstenção. Não interfere em aprovação/reconstrução automática, não é OCR nem interpretação de página. Não há instalação ou captura de terceiros.

## A/B congelado
3 seeds independentes (211 treino; 371 e 991 holdout), 7 famílias, 21 pares de formulários raster autorais 128×128. Métrica de alerta por tile: A = RGB >20 no mesmo tile (regra anterior); B = A OU ΔE máximo >=4 e média >=0,35. Critérios prévios: aumento de recall no holdout >=20 pontos percentuais, sem falso positivo adicional e sem retirar alertas RGB. Limiar heurístico, não padrão perceptual universal. Sem ajuste posterior.

**Holdout:** 14 pares / 224 tiles; 16 positivos e 208 negativos. A 6 TP / 10 FN / 0 FP / 208 TN = recall 37,5%. B 14 TP / 2 FN / 0 FP / 208 TN = recall 87,5%, +50 pontos percentuais; ganho aprovado neste fixture. Duas mudanças muito pequenas e de baixo contraste foram perdidas pelo candidato; contraprovas mantidas. Não extrapolar para capturas reais, OCR, acessibilidade ou outras telas.

Quatro regressões originais de testar comparar_capturas passaram. CLI e API deram resultado igual; default idêntico nos 21 pares; dimensões inválidas e pequenas recusadas/abstidas. Evidência PNG gerada de um par real sintético: a direita aponta tiles em que RGB não alertou. Sem imagens de sites.

Reprodução: a partir da raiz do checkout, com Python/NumPy/Pillow disponíveis: `python -B -c "import sys,runpy;sys.argv=['prova_motriz_medidor.py',r'PASTA_ABSOLUTA_VAZIA'];runpy.run_path('testes/prova_motriz_medidor.py',run_name='__main__')"`. Use pasta vazia própria; o teste cria fixtures e laudo sem tocar perfis existentes.
