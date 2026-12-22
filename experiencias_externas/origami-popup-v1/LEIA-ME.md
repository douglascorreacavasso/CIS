# CIS × ORIGAMI — evidência visual da Mesa de Pop-up

Revisões fixas: [ORIGAMI c6d26d7](https://github.com/douglascorreacavasso/ORIGAMI/commit/c6d26d7df8c22c0488c831f4afeea99caf8f5c5a) e CIS `07e3182be9fc62fd3257e64cc961e58abcd5e0c5`. Modelo Castelo Real, Chromium/WebGL com SwiftShader, viewport 1440×1000, canvas de 732×634. Sequência de poses comandada pelo controle/renderizador do produto, não uma medição de tempo da animação nem certificação física.

- Nos cinco ângulos amostrados (0°, 45°, 90°, 135°, 180°), subir/descer devolveu pixels idênticos na mesma câmera.
- Uma duplicação coincidente inserida como controle não alterou os pixels. É um falso negativo para esse defeito geométrico, não uma aprovação da peça.
- O controle visual deslocado/recolorido produziu 2,258% de pixels diferentes; 2,0548% com desvio acima de 20. O mapa anexo localiza o contraste sem aprovar a geometria.
- O diário oficial CIS digeriu os sete episódios num snapshot isolado de cinco nós, com estatística real. Não houve treinamento neural nem alteração na base ativa.

## Reprodução

Sirva localmente a revisão do ORIGAMI na porta 53214 e rode `python capturar.py` numa pasta de trabalho vazia com Playwright e Chromium disponíveis. Ajuste `ORIGAMI_URL` se preciso e `CHROMIUM_PATH` para o binário de Chromium se não estiver no cache do Playwright. Rode `python analisar.py . evidencias --origami c6d26d7df8c22c0488c831f4afeea99caf8f5c5a`, com os módulos locais `comparar_capturas.py` e `diario_aprendizado.py` do CIS, Pillow e NumPy. Aponte para uma saída nova para não misturar os episódios.
