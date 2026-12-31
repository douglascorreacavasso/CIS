# CIS — cinco botões de vidro óptico (candidato)

Entrada: Central → Aprender com site → Laboratório N10 → Bancada de vidro óptico. Cinco controles HTML ativos: Entrar (cristal incolor), Abrir (azul), Salvar (âmbar), Aplicar (fumê), Exportar (fosco). As ações da amostra registram o rótulo localmente; “Exportar painel autônomo” gera HTML interativo sem dependências externas. Não implica login ou persistência real.

## Nova técnica, separada da aproximação CSS existente

O plano de fundo é desenhado por código original em Canvas 2D, com linhas contínuas atravessando as cinco superfícies. Cada botão calcula distância assinada de retângulo arredondado; variação de normal na faixa chanfrada (15 px) e lente levemente convexa; desvio de amostragem por aproximação da lei de Snell e espessura aparente de 24 px; Fresnel-Schlick, absorção por material, microdispersão, halo especular, sombra de contato. As cores albedo são lidas e combinadas em linear e convertidas para sRGB. O vidro fosco usa amostragem local suavizada; o plano refratado coincide com as coordenadas da superfície subjacente. O rótulo é DOM real, não pixel pintado. 
- Canvas apenas em mudança de tamanho/nível; sem loop contínuo, DPR limitado a 1,5 e área total do fundo limitada; fallback CSS se Canvas indisponível.
- Foco visível, teclado, redução de movimento, cores forçadas, responsividade, sem câmera, credenciais ou rede no render.
- N1 desativa lente e preserva os rótulos. N10 não altera a escala de dez níveis do PLAYER e não corresponde a ray tracing ou render físico integral. O deslocamento calculado não é medida de óptica real; a amostra é analítica, estilizada e não simula caústicas ou múltiplas interfaces.
- Exportação HTML inclui exatos CSS/JS locais, sem dependências externas. 

Referências primárias de tecnologias: https://html.spec.whatwg.org/multipage/canvas.html e https://www.w3.org/TR/css-ui-4/. A técnica de Snell/Fresnel é uma aproximação de uma lente 2D e não um clone de motor proprietário. Código e padrão visual originais.

Prova: `python testes/evidencias_vidro_n10.py`, servidor CIS real, navegação à bancada, N1/N10, cinco materiais/clicks, teclado, export HTML aberto offline, modo mobile, fallback Canvas e zero erros/rede externa. Contraste representativo amostrado atrás dos rótulos; não equivale certificação de acessibilidade integral. Capturas e hashes em artifact CI. Sem merge, instalação física, treinamento neural ou homologação artística.
