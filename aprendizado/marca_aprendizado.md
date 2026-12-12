# Aprendizado da remoção de marca d'água

Gerado pelo CIS em 21/11/2026 20:22. Nada aqui é apagado: cada correção sua soma.

## Fórmulas

- **Tirar a camada (alfa):** `J = (I − a·W) / (1 − a)` (I = foto com marca, W = cor da marca, a = opacidade × forma (0..1))
- **Quanto de marca no pixel:** `a = ⟨I − B, W − B⟩ / |W − B|² − |parte que não aponta para W|` (B = fundo estimado em volta; o que não aponta para a cor da marca é textura da foto)
- **Opacidade da marca:** `s = argmin |degrau na borda de J(s)|, perto de s₀ = mínimos quadrados em escala suave`
- **Borda antisserrilhada:** `forma = 1 no miolo, a/s na borda` (pixel meio coberto vira meia marca)
- **Partículas:** `J = TELEA(entorno) + 0.6 × detalhe fino espelhado de fora da borda` (onde a > 0.86 a foto de baixo está perdida)
- **Tons → cores do entorno:** `L da camada; cor = (1−w)·cor da camada + w·(cor vizinha + 0.15·ΔL), w = (a − 0.15)/0.45` (onde a marca é forte, a cor que sobra é cinza: a cor vem dos vizinhos, o tom vem da foto)
- **Grupos de pixels:** `miolo = Σ wᵢ·grupoᵢ / Σ wᵢ, wᵢ = exp(−dᵢ/h), os k=6 grupos 9×9 mais parecidos num raio de 40 px`
- **Consenso:** `mediana pesada pixel a pixel; peso = softmax(nota/2) × aprovação da pessoa (👍 1 · sem marcar 0.5 · 👎 0.1)`
- **Cópias (mosaico):** `correlação do molde com a foto toda + rede v₁, v₂ que soma mais marca; cada ponto conferido`

## Regras aprendidas (situação → motor que você aprovou)

- se média · liso · grosso → telea (4 de 14 vezes)
- se média · textura · grosso → particulas (9 de 59 vezes)

## Receitas (ajustes finos por situação)

- ainda nenhuma (dê 👎 e use "Tentar com ajustes")

## Evolução

- experiências suas: 101
- acerto do seletor nas suas escolhas (sem ver a resposta): 14%
