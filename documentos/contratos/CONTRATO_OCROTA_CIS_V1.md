# Contrato Ocrota ↔ CIS, versão 1 (01/12/2026)

Pedido do doug (01/12 17:47): réplica EXATA do que o vídeo mostra, até a animação do desenho, quadro a quadro.
O **Ocrota** vê, extrai e julga (não escreve código de site). O **CIS** constrói o site e as animações. Os dois conversam
por arquivos até o Ocrota aprovar; só então vai para a revisão do doug. Se o doug reprovar, os dois corrigem.
Escrito pelo Claude (infraestrutura); não é aprendizado autônomo do Nerael.

## Pontos fortes de cada um
| Ocrota | CIS |
|---|---|
| lê o vídeo quadro a quadro, OCR, acha e rastreia o desenho | escreve o HTML/CSS/JS do site e as animações |
| tira o fundo do desenho e gera os quadros com transparência | posiciona, escala e anima cada peça no tempo exato |
| mede posição, escala, rotação e tempo de cada peça em cada quadro | captura o próprio site em qualquer instante (relógio parado) |
| compara o site com o vídeo e diz o que está errado | corrige pelo feedback e devolve versão nova |

## Pasta de troca
`E:\PROJETOS\CIS\TROCA_OCROTA\<id>\` (um `<id>` por vídeo, ex.: `video_002`).

```
<id>\pedido.json            Ocrota → CIS (a especificação)
<id>\quadros\<peça>\000.png Ocrota → CIS (quadros do desenho, PNG com transparência; ou um GIF/APNG em <peça>.gif)
<id>\ref\0000.png ...       Ocrota (quadros do vídeo usados para comparar; o CIS não precisa)
<id>\site\index.html        CIS → Ocrota (o site; abre sozinho, sem servidor)
<id>\resposta.json          CIS → Ocrota (versão, o que foi feito, avisos)
<id>\captura\0000.png ...   CIS (o site fotografado nos mesmos instantes do vídeo, quando pedido)
<id>\feedback.json          Ocrota → CIS (o que está errado e quanto)
<id>\historico.jsonl        os dois (uma linha por volta do laço)
```

## pedido.json
```json
{
  "id": "video_002", "versao_pedido": 1,
  "tela": {"w": 1080, "h": 1920, "fundo": "#0b0b14"},        // ou "fundo_imagem": "fundo.png"
  "duracao_s": 8.0, "laco": true,
  "capturar": {"fps": 10},                                  // opcional: o CIS fotografa o site nesses instantes
  "pecas": [
    {"id": "borboleta", "tipo": "sprite", "z": 5,
     "quadros": "quadros/borboleta", "fps": 24,              // pasta com 000.png, 001.png… (ou "gif": "quadros/borboleta.gif")
     "caixa": [420, 800, 240, 200],                         // x, y, largura, altura na tela, em px
     "trajeto": [[0.0, 420, 800, 1.0, 0, 1.0],              // [t (s), x, y, escala, rotação (graus), opacidade]
                 [4.0, 600, 650, 1.1, 10, 1.0],
                 [8.0, 420, 800, 1.0, 0, 1.0]],
     "suave": "linear"},                                     // linear | ease-in-out | steps
    {"id": "titulo", "tipo": "texto", "z": 6, "caixa": [80, 120, 920, 120],
     "texto": "Python Turtle", "fonte": "Consolas", "tamanho": 64, "cor": "#ffffff", "peso": 700,
     "aparece": [1.0, 8.0]},                                  // [entra, sai] em s (opcional)
    {"id": "menu1", "tipo": "botao", "z": 7, "caixa": [40, 40, 160, 60], "texto": "Home", "acao": "link:#",
     "imagem": "quadros/menu1/000.png"},                     // botão com o desenho exato (opcional)
    {"id": "foto", "tipo": "imagem", "z": 1, "caixa": [0, 0, 1080, 1920], "imagem": "fundo.png"}
  ]
}
```
Tipos de peça: `sprite` (desenho animado quadro a quadro), `imagem` (parada), `texto`, `botao` (clicável), `forma`
(`"forma": "retangulo|circulo|linha"`, `"cor"`, `"borda"`). Toda peça aceita `trajeto` e `aparece`.
Coordenadas sempre em px da `tela`; o CIS escala tudo junto para caber na janela (proporção mantida).

## resposta.json (CIS)
`{"id", "versao_pedido", "versao_site", "arquivo": "site/index.html", "pecas": n, "avisos": [...], "capturas": "captura/" ou null}`

## feedback.json (Ocrota)
```json
{"versao_site": 1, "aprovado": false, "nota": 0.82,
 "pecas": [{"id": "borboleta", "erro": "posicao", "dx": -6, "dy": 4},
           {"id": "borboleta", "erro": "tempo", "dt": 0.25},
           {"id": "borboleta", "erro": "escala", "fator": 0.95},
           {"id": "titulo", "erro": "faltou"}, {"id": "x9", "erro": "sobrou"}],
 "comentario": "texto livre"}
```
O CIS aplica `dx/dy` (px), `dt` (s, atrasa ou adianta o trajeto e os quadros), `fator` (escala) e `rotacao` (graus)
como AJUSTES por peça, guardados em `<id>\ajustes.json` (somam volta a volta), refaz o site e responde de novo.
`faltou`/`sobrou`/`cor`/`forma` voltam ao Ocrota na resposta como aviso quando o CIS não consegue resolver sozinho
(ex.: falta o desenho daquela peça).

## O laço
1. Ocrota escreve `pedido.json` + quadros.
2. CIS: `python ocrota_site.py montar <pasta>` → `site\index.html` + `resposta.json` (+ `captura\` se pedido).
3. Ocrota compara `captura\` com `ref\` e escreve `feedback.json`.
4. CIS: `python ocrota_site.py ajustar <pasta>` → aplica o feedback e volta ao passo 2.
5. `aprovado: true` → vai para a revisão do doug. Reprovado pelo doug → os dois corrigem a partir da nota dele.

Captura avulsa: `python ocrota_site.py capturar <pasta> --fps 10` (o site fotografado com o relógio das animações parado
em cada instante, mesmo tamanho da `tela`).

## Atualização 01/12 (formato do Ocrota aceito)
O Ocrota propôs a pasta `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\15NOV_ocrota\ponte_cis\<n do vídeo>\`
com `spec.json` (caixas e movimento em fração), `sprites\<id>` (frames RGBA, .gif ou .webp), `quadro_base.png`, `fundo.png`
e `feedback_<k>.json`; o CIS escreve `site\index.html` e `pronto.json {"rodada":k}`; até 5 rodadas; provas na ordem 66, 63, 18.
O `ocrota_site.py` lê esse formato direto (e também o `pedido.json` acima). dx/dy do feedback em fração da tela.

## Atualização 01/12 noite: gatilhos, ações, corda com mola
- Animação com `"gatilho"`: `auto` (toca sozinha), `clique` (parada no 1º quadro até clicar nela), `hover` (toca com o mouse em cima, para ao sair).
- Ação em elemento: `"acao": "sprite:<id>:ir:<t_s>"` leva a animação `<id>` ao instante t e toca dali; `"acao": "liga:--on"` alterna a variável CSS.
- Captura: `CIS_RELOGIO.parar(t)` ignora os gatilhos (todas no relógio geral); `parar(t, {gatilhos:true})` respeita.
- Forma `"forma": "elipse"` (borda de baixo da cúpula, por exemplo).
- Elemento `"tipo": "corda"`: `ancora` [x,y] (fração), `comprimento` (fração da altura), `cor`, `espessura`, `puxador` {raio, cor},
  `limiar` (fração do comprimento; passou = liga/desliga), `liga` (variável CSS, padrão `--on`), `mola` {k, amortece}. Puxa em qualquer
  direção e volta balançando (mola amortecida); o puxão que passa do limiar alterna `--on` e a classe `ligado` no body.

## Atualização 01/12 21h: estados
- Elemento com `"so_quando": "ligado" | "desligado"`: aparece só nesse estado (classe `ligado` no body, alternada pela corda ou por `liga:--on`).
- Corda com `"cor_ligado"`: troca a cor da linha quando liga.
- `"capturar": {"fps": N, "estados": ["desligado","ligado"]}`: o CIS grava `captura\estado_<nome>.png` (um quadro parado em cada estado)
  e `captura\corda_0000.png…` (1 s puxando a 1ª corda na diagonal + 1 s de volta de mola, N quadros por segundo), com `captura\estados.json`.
- Elemento botão com `"transparente": true`: área de clique invisível por cima do desenho (aria-label = texto), com contorno só no foco do teclado (06/12).
