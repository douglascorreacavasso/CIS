# 1 – CIS

*Pasta criada pelo Claude em 13/11/2026. Texto do Douglas copiado do documento "LISTA DESENVOLVER DOMINGO" (v5) sem mudar palavras; o resto é organização e sugestão.*

**Estado:** já existe (desenho atual abaixo)

**Atenção:** CIS em ajuste agora: não mover (pedido seu de 13/11).

## Regras
- Vale o processo geral: ver `00 - LEIA-ME.md` na pasta de cima.
- Primeiro: varredura de falhas, erros e melhorias; depois integrar ao cérebro.
- Rodar o programa de genoma que converte para o formato do cérebro e informar o nível e o teste.
- Faltam: ferramenta de janelas em triângulo com recorte em camadas e ferramentas para sites de jogos.

## Fluxo da ideia (sugestão)
![fluxo da ideia](fluxo_ideia.png)

## Desenho atual (o que existe hoje)

### Local: `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site`
(não foi movido; só inventariado)

- Total (sem .venv, node_modules, backups): 6324 arquivos, 1627.4 MB
- Tipos: .png 3982, .json 899, .jpg 897, .html 249, .js 168, .py 92, .ps1 6, .pb 5, .jsonl 4, .bat 3

| Item | Tipo | O que diz o próprio arquivo |
| --- | --- | --- |
| `aprendizado/` | pasta (49 arq.) |  |
| `config/` | pasta (1 arq.) |  |
| `instalador/` | pasta (3 arq.) |  |
| `modelos/` | pasta (6 arq.) |  |
| `referencia/` | pasta (1 arq.) |  |
| `saidas/` | pasta (6065 arq.) |  |
| `testes/` | pasta (119 arq.) |  |
| `web/` | pasta (17 arq.) |  |
| `analisador.py` | arquivo | Analisador de imagem -> estrutura de site. |
| `apagador.py` | arquivo | APAGADOR do CIS (Clone Imagem Site) (10/11, pedido do Douglas): tira um objeto pequeno da imagem (a esfera/bolinha que vai passar |
| `aprendiz_erros.py` | arquivo | Aprendizado de máquina com as MARCAÇÕES de erro do usuário (local, numpy, sem modelo externo). |
| `aprendizado.py` | arquivo | Aprendizado com as correções do usuário (local, sem modelo externo). |
| `astros.py` | arquivo | EFEITOS DE ASTROS (10/11 21:28, pedido do Douglas). |
| `avaliar.py` | arquivo | Régua da réplica, v2 — técnicas do Design2Code, DCGen, ScreenCoder e do "AI Website Cloner", tudo local e grátis, |
| `calibrar.py` | arquivo | Calibração por mimetismo (laço fechado): o site gerado é fotografado (Edge headless, animação parada), comparado |
| `cerebro_cis.py` | arquivo | Cérebro do CIS (12/11, Douglas): o aprendizado do programa num GRAFO, no espírito do cérebro do Nerael. |
| `cis.py` | arquivo | CIS - Clone Imagem Site: o programa (12/11, Douglas). Abre o servidor e a janela do CIS, no Windows, Mac ou Linux. |
| `compat_site.py` | arquivo | COMPATIBILIDADE DO SITE (12/11, Douglas): o que roda num navegador e não em outro, e o que é "dinâmico". |
| `componentes.py` | arquivo | Componentes de site do CIS (12/11, Douglas): carrossel, galeria, lista, abas, acordeão, formulários, botão com senha, |
| `DESINSTALAR - Windows.bat` | arquivo |  |
| `diario_aprendizado.py` | arquivo | Registro de TUDO que o CIS aprende (12/11, Douglas) + a "rede" de fórmulas, regras e receitas. |
| `direcoes.py` | arquivo | MANUAL DE DIREÇÕES por imagem (10/11, pedido do Douglas): o que ele marca (✨ efeitos, movimento escolhido, |
| `dispositivo.py` | arquivo | (12/11, Douglas) Onde o CIS faz as contas pesadas: placa de vídeo (CUDA) ou processador/RAM. |
| `efeitos.py` | arquivo | Direções marcadas pelo usuário com a ferramenta ✨ Efeitos (10/11, pedido do Douglas: "um pré-manual de instruções |
| `efeitos_aprender.py` | arquivo | Efeitos que o CIS ainda não conhece (12/11, Douglas): botões, listas, cartões... |
| `esfera_v3.py` | arquivo | Esfera no esquema do "NERAEL — Editor de Esfera V3" do Douglas (editor_esfera_v3.html): |
| `estrelas.py` | arquivo | ESTRELA PULSANDO (10/11, pedido do Douglas): "estrelas ao fundo, bolinhas com uma luz projetada; quero que pisquem |
| `exportar.py` | arquivo | Exportação do site gerado, bem configurada. |
| `fontes_cis.py` | arquivo | Ferramenta de TEXTO do CIS + banco de fontes aprendidas (12/11, Douglas). |
| `fundo_site.py` | arquivo | Plano de fundo do site (12/11, Douglas). |
| `fundo_tirar.py` | arquivo | Tirar o plano de fundo (12/11, Douglas), como no Word: marca-texto MANTER (verde) / REMOVER (vermelho), ponta fina, |
| `gerador.py` | arquivo | Gerador: transforma a análise (analisador.py) num site HTML/CSS/JS. |
| `imagem_robusta.py` | arquivo | LEITOR DE IMAGEM À PROVA DE TUDO (12/11, Douglas): aceita qualquer formato que o OpenCV ou o Pillow leiam |
| `importar_site.py` | arquivo | Importar uma PASTA DE SITE (12/11, Douglas): o CIS abre o index.html num navegador sem janela, tira a foto da página |
| `INICIAR.bat` | arquivo |  |
| `INSTALAR - Windows.bat` | arquivo |  |
| `layout.py` | arquivo | Estrutura da página (técnicas do DCGen e do ScreenCoder, melhoradas) e versão para CELULAR. |
| `LEIA-ME.md` | arquivo | CIS - Clone Imagem Site (imagem → site) |
| `marca_api.py` | arquivo | Rotas da área "Remoção de marca d'água" (12/11). Cada sessão guarda as fotos em saidas/_marca/<sessao>/: |
| `marca_dagua.py` | arquivo | REMOÇÃO DE MARCA D'ÁGUA E LOGOTIPO (12/11, Douglas). |
| `nitido.py` | arquivo | ANTI-BORRÃO (10/11 21:25, pedido do Douglas): "uma marcação pintada, levemente sutil, como marca-texto. Quando eu |
| `nuvens.py` | arquivo | FAZER NUVENS (10/11, pedido do Douglas): gera nuvens realistas no estilo das imagens dele (cúmulos "couve-flor" |
| `oclusao.py` | arquivo | OCLUSÃO DE ESFERAS / PLANETAS (10/11 20:15, pedido do Douglas). |
| `paleta_area.py` | arquivo | Paleta / padrão por ÁREA (12/11, Douglas): cada área marcada ganha a sua paleta (de uma imagem de referência, de uma |
| `plataforma.py` | arquivo | Plataforma (12/11, Douglas): o CIS roda igual no Windows (8, 8.1, 10, 11), no Mac e no Linux. |
| `preservar.py` | arquivo | (12/11, Douglas) "Analisar" sem perder o que você fez, e "Atualizar" que só refaz o que mudou. |
| `realce.py` | arquivo | AUTO-REALCE, AUTO-AJUSTE E AUTOCORREÇÃO para imagens de alta resolução (10/11 21:28, pedido do Douglas). |
| `rebarba.py` | arquivo | Motor anti-rebarba (11/11, douglas): verifica e corrige sozinho o corte em volta das esferas. |
| `RECEITA_REPLICA.md` | arquivo | Receita da réplica (o que aprendemos na imagem 12, para usar em todas as páginas) |
| `redirecionador.py` | arquivo |  |
| `requirements.txt` | arquivo |  |
| `restaurador.py` | arquivo | MOTOR DE RESTAURAÇÃO ADAPTATIVO (12/11, Douglas): vários motores concorrem na mesma marca, um AUDITOR mede cada |
| `servidor.py` | arquivo | Servidor local do programa "CIS - Clone Imagem Site" (imagem → site). |
| `sumir.py` | arquivo | Pincel mágico "sumir objeto" (11/11, douglas). |
| `superres.py` | arquivo | MELHORAR RESOLUÇÃO (12/11, Douglas): aumenta a imagem 2× (ou 4× = 2× duas vezes) com uma rede neural pequena |
| `testar_imagens.py` | arquivo | Teste bruto do leitor de imagens (12/11): todos os formatos e vários tipos de arquivo estragado. |
| `testar_marca_dagua.py` | arquivo | Banco de testes da remoção de marca d'água (12/11): 5 "atacantes" criam marcas difíceis em fotos limpas, |
| `texto_api.py` | arquivo | (12/11, Douglas) Rotas da ferramenta de TEXTO e dos EFEITOS aprendidos (chamadas pelo servidor.py). |
| `vento.py` | arquivo | VENTO (10/11 21:25, pedido do Douglas): "efeito de vento normal, vento cósmico 3D, ventos com leves tons e |
| `vento_pincel.py` | arquivo | PINCÉIS DE VENTO (11/11, Douglas): "4 estilos, iguais aos da imagem, só que animados; eu desenho o percurso". |
| `vento_replica.py` | arquivo | RÉPLICA DE VENTO (11/11, Douglas: "clonar esse estilo de vento separado da imagem... quero igual"). |
| `verificacao.json` | arquivo |  |
| `verificar.py` | arquivo | VERIFICAR E INSTALAR (12/11, Douglas): confere tudo que o CIS precisa e instala o que faltar, no Windows (8, 8.1, |
| `versao_codigo.py` | arquivo | Impressão digital do código do CIS (12/11): muda quando qualquer .py muda. O cis.py usa para saber se o servidor |
| `vetorizador.py` | arquivo | Vetorizador de objetos luminosos (neon + vidro) -> SVG multicamadas, medido da própria imagem. |

## Descrição do Douglas

*[+] Descrição do Douglas*
1 – faça uma varredura nele procurando falhas e erros !  e melhorias  depois integre no cérebro  . execute o programa de genoma que converte programas para o formado do cérebro e já da seu nível ! informa o nível dele e o teste no cérebro !
# este programa vai dar a habilidade de criar sites e tb criar sites por imagens ! e esboços .. user vai pedir e Nerael por baixo pode usar ele como um programa cheio de ferramentas para gerar o sites para o user !
CIS, programa atual especializado em transformar imagens em sites, editar sites, remover marcas d'água de imagens e criar sites do zero, sejam sites para jogos ou sites normais, com inúmeras ferramentas para diversos tipos de operações. Permite salvar o projeto e exportar o site gerado final, vincular múltiplas páginas e fazer para telas de múltiplos dispositivos. Falta acrescentar algumas telas de ferramentas, como por exemplo a ferramenta específica de múltiplas janelas em formato de triângulo com recorte em camadas. E ferramentas para criar sites de jogos, especialmente um site que é um jogo, basicamente. Talvez ferramentas específicas ou um modo específico só para sites de jogos. Ou não, né? Só ferramentas ali que dê para dar um mini joguinho no site.

## Pesquisas (internet e GitHub)

- [abi/screenshot-to-code](https://github.com/abi/screenshot-to-code) – transforma print ou esboço em HTML/Tailwind/React; referência direta para o "imagem vira site" do CIS. (Conhecido; conferir versão atual.)
- [GrapesJS](https://github.com/GrapesJS/grapesjs) – editor visual de sites aberto (arrastar blocos, várias páginas, exportar HTML/CSS). Bom molde para as telas de ferramentas.
- [ArtBIT/html5-mandala](https://github.com/ArtBIT/html5-mandala) – recorte e espelhamento radial de imagem em canvas; ideia para a ferramenta de janelas em triângulo com recorte em camadas.

## Próximos passos (processo geral)
1. Pesquisa completa (net + GitHub) e mimetismo das ferramentas.
2. Desenho da arquitetura detalhada nesta pasta.
3. Bancadas de ataque (50 mil/15 agentes; 1 milhão de cenários; 100 mil/30 agentes) ou as do projeto.
4. Revisão final e entrega para teste do Douglas.