# HTTrack Website Copier → CIS: o que agrega

Estudo feito pelo **RIP** em 21/12/2026 (desafio 1, parte 3), partindo só do atalho da área de trabalho
(`HTTrack Website Copier.lnk` → `C:\Program Files\WinHTTrack\WinHTTrack.exe`).

## Dossiê do HTTrack (resumo do RIP)
- **Plataforma:** nativo C/C++ (Win32), interface **MFC**; 539 arquivos, 14 MB; 246 fontes `.c/.h` incluídas em `src/`.
- **Executáveis:** `WinHTTrack.exe` (interface), `httrack.exe` (motor de linha de comando), `webhttrack.exe`
  (interface pelo navegador), `proxytrack.exe` (serve o espelho/cache como proxy).
- **Bibliotecas:** `libhttrack.dll` (motor), `htsjava.dll` / `htsswf.dll` (módulos que leem .class e .swf),
  OpenSSL (`libeay32`/`ssleay32`), zlib, MFC 9.
- **Licença:** **GPL-3**. Copiar código dele obrigaria o CIS a virar GPL. Por isso o CIS reproduz o
  **comportamento documentado** com código próprio.
- **Opções:** 159 opções de linha de comando em 12 grupos (ação, proxy, limites, controle de fluxo, links,
  estrutura, robô, identificação do navegador, log/índice/cache, especialista, guru, perigosas).

## O CIS antes
O `baixar_site.py` copia **uma página**, renderizada pelo Edge, com recursos, troca de `src/srcset/url()/@import`,
respeito ao robots.txt e limites (400 arquivos, 60 MB). Muito bom para a página que vai virar editor, mas não copia
o **site**.

## O que o HTTrack tem e o CIS não tinha
| Recurso do HTTrack (opção) | Para o CIS serve para | Situação |
|---|---|---|
| Espelhar seguindo links com profundidade (`-rN`) | copiar o site inteiro (todas as páginas que viram editor/aula) | **feito** em `espelho_site.py` |
| Escopo: mesmo endereço / domínio / pasta / só descer (`-a -d -S -D`) | não sair do site do cliente | **feito** |
| Regras `+padrão` / `-padrão`, a última vence (`-%S`, filtros) | excluir `.zip`, área administrativa, vídeos pesados | **feito** |
| Recursos de outros servidores perto das páginas (`-n`) | fontes e imagens de CDN aparecerem offline | **feito** (`recursos_externos`) |
| Troca de links entre páginas, relativos (`-K0`) | abrir o espelho offline e navegar | **feito** (com `#âncora`) |
| Link não copiado aponta para o site (`-x`/`-K`) | nunca link quebrado para arquivo inexistente | **feito** |
| Nome local com query (`%q`, estrutura `-N`) | `lista?p=1` e `lista?p=2` não se sobrescrevem | **feito** |
| Cache para atualização (`-C2`, ETag/Last-Modified, 304) | rodar de novo baixa só o que mudou | **feito** (com original guardado) |
| Retentativas (`-RN`) e tempo limite (`-TN`) | rede instável | **feito** |
| Educação com o servidor: robots.txt e Crawl-delay (`-s2`), intervalo entre pedidos (`-%c`) | não ser bloqueado, não sobrecarregar | **feito** |
| Limites de arquivos/bytes/tempo (`-M -E -m`) | não encher o disco | **feito** |
| Índice do espelho (`-I`) e relatório | ver o que veio, o que mudou e os erros | **feito** (`INDICE_ESPELHO.html` + `relatorio.json`) |
| Continuar espelho interrompido (`-i`) | queda de energia no meio | parcial: a 2ª rodada reaproveita o cache (304) |
| Apagar locais que sumiram do site (`-X`) | espelho limpo | não feito |
| Várias conexões simultâneas (`-cN`), taxa máxima (`-AN`) | velocidade | não feito (um pedido por vez, de propósito) |
| Arquivo único `.mht` (`-%M`) | entregar o site num arquivo | não feito |
| Proxy (`-P`) e ProxyTrack | rede de empresa / servir o cache | não feito |
| Leitura de .class / .swf | sites antigos com Java/Flash | não vale a pena (tecnologias mortas) |

## Como usar
```
python espelho_site.py https://exemplo.com/ "E:\PROJETOS\CIS - SITES GERADOS\espelhos\exemplo" -r 2 --regras "-*.zip -*/admin/*"
```
Rodar de novo no mesmo destino = atualização incremental. Abra `INDICE_ESPELHO.html` no destino.

## Testes
`python testes/testar_espelho_site.py`: 44 verificações com **servidor HTTP local de verdade** (sem internet).
Cobre profundidade, escopo, regras, robots.txt, CSS dentro de CSS, srcset, query, acentos, troca de links,
2ª rodada com 304 (só a página alterada é baixada de novo), limites e intervalo entre pedidos.

## Próximo passo sugerido
Ligar o espelho ao fluxo do CIS: cada página HTML do espelho vira entrada do "Importar site" (foto + itens
medidos → editor), e o `aprender()` do `baixar_site.py` roda em todas as páginas, alimentando o grafo (GEP) com
o estilo do site inteiro, não só de uma página.

## Rodada 2 — reverificação (21/12, noite)
Conferindo opção por opção do HTTrack contra o `espelho_site.py`, faltavam na linha de comando ou no motor:
| HTTrack | CIS agora |
|---|---|
| `-i` continuar cópia interrompida | `--continuar` (estado salvo em `.cis_espelho/estado.json` quando para por limite) |
| `-F` User-Agent | `--agente` |
| `-A` taxa máxima | `--taxa-kbs` |
| `-T` tempo limite, `-R` tentativas | `--tempo`, `--tentativas` |
| `-M` / `-m` / `-E` limites total, por arquivo e de tempo | `--max-mb`, `--max-mb-arquivo`, `--max-minutos` (já existiam no motor, agora na linha de comando) |
| `-n` arquivos "perto" (imagens de outros domínios) | padrão ligado; `--so-do-site` desliga |
| `-%q` query string | `--sem-query` |
| `-%L` lista de endereços | `--lista arquivo.txt` |
| `hts-log.txt` | `.cis_espelho/espelho.log` |
| `-s0` ignorar robots | `--ignorar-robots` (só em site seu) |
Ainda não: conexões em paralelo (`-c`), proxy (`-P`), cookies/login. Testes: 51/51.
