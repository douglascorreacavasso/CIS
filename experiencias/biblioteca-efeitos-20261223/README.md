# Biblioteca de efeitos CIS — candidato 2026-12-23

13 conceitos identificados por inspeção estática de arquivos ZIP fornecidos. Os arquivos declaram MIT; nenhum código externo, asset, shader ou script foi incorporado/executado. Cada demonstração é uma implementação CSS/SVG original, offline; não equivale a clonagem pixel a pixel ou implementação dos motores 3D/GLSL originais. Os links são referência de conceito, não dependências.

| Conceito | Fonte declarada | Técnica original | Limitação |
|---|---|---|---|
| Luz sobre plano | [221.zip](https://codepen.io/ycw/pen/NPddqdm) | WebGPU / luz 3D | Gradiente radial responsivo e perspectiva. Não mede iluminação física. |
| Transmutação celeste | [celestial-transmutation.zip](https://codepen.io/VoXelo/pen/yygKOVy) | Three.js / shader | Esfera com halo e bandas; sem shader volumétrico original. |
| Botão 3D tátil | [chunky-3d-buttons.zip](https://codepen.io/Andrew-Fisher-the-decoder/pen/raMZQNe) | Canvas / perspectiva | Botão CSS pressionável com sombras e resposta de teclado. |
| Túnel caleidoscópico | [fractal-tunnel-kaleidoscopic.zip](https://codepen.io/daniel-mu-oz/pen/NPdLReb) | WebGL / fractal | Anéis concêntricos animados; sem fractal recursivo real. |
| Linha 3D em malha | [line2nodematerial-r184-tsl.zip](https://codepen.io/prisoner849/pen/ogBXRvN) | TSL / WebGPU | Linhas em SVG responsivo; não usa Line2NodeMaterial ou storage GPU. |
| Orbe líquido | [liquid-gooey-orb-shader.zip](https://codepen.io/TaminoMartinius/pen/MYJEyer) | WebGL / shader | Metaballs CSS com filtro e morfologia visual aproximada. |
| Criatura trigonométrica | [little-creature.zip](https://codepen.io/atzedent/pen/XJMJxae) | WebGL / trigonometria | Pétalas em movimento coordenado; sem simular organismo real. |
| Vila neon | [low-poly-neon-village.zip](https://codepen.io/VoXelo/pen/GgNawEE) | Three.js / GLSL | Cenário isométrico CSS e brilho; sem geometria 3D real. |
| Atrator estilizado | [matrix-style-aizawa-attractor.zip](https://codepen.io/VoXelo/pen/ogYXYyK) | RK4 / shader | Órbitas CSS neon; não integra as equações de Aizawa. |
| Nó visual | [not-a-mobius-knot.zip](https://codepen.io/atzedent/pen/QwdOWmZ) | WebGL / geometria | Três bandas cruzadas; não resolve topologia de Möbius. |
| Onda de pêndulos | [pendulum-wave.zip](https://codepen.io/lukeslp/pen/PwWdKMZ) | Three.js / relógio | Barras com fases progressivas; ritmo demonstrativo, sem relógio físico. |
| Água e ondulações | [realistic-interactive-pool-water.zip](https://codepen.io/tmpl/pen/YPZQxeN) | Three.js / shader | Ondas em gradiente e toque; não simula fluidos. |
| Céu 3D estilizado | [skydreams-a-3d-1k-fever-dream.zip](https://codepen.io/KilledByAPixel/pen/azpjRdx) | Canvas / projeção | Paralaxe CSS de nuvens e piso, sem motor original. |

Verificação: `python test_visual.py ../../web` a partir da pasta deste README, com Python/Playwright/Pillow e Microsoft Edge instalados. Cria `proof/` local com capturas e recibo. Não são comparações visuais A/B com os sites de terceiros. Este candidato não altera a main ou instalador.
