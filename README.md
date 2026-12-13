# CIS — Clone Imagem Site

O CIS é um programa local que transforma imagens e layouts em sites HTML/CSS/JavaScript, preservando o desenho visual e acrescentando componentes, interações e animações editáveis.

**Idealização e desenvolvimento do projeto: Douglas Corrêa Cavasso.**  
Desenvolvido com apoio de ferramentas de inteligência artificial.

## Estado atual

Esta é a base consolidada em 12/12/2026 a partir das cópias encontradas em `E:\PROJETOS\CIS`. A organização foi concluída, mas a versão ainda está **EM HOMOLOGAÇÃO**: os instaladores multiplataforma e todos os testes exigidos pelo protocolo universal ainda não foram comprovados em ambientes limpos.

## Como abrir no Windows

1. Execute `INICIAR.bat`.
2. O servidor local abre em `http://127.0.0.1:8765`.
3. Os sites novos são gravados fora do repositório, por padrão em `E:\PROJETOS\CIS - SITES GERADOS\00_NOVOS_SITES`.

O local das saídas pode ser alterado com a variável de ambiente `CIS_SAIDAS_DIR`.

## Estrutura

- Código Python principal na raiz, preservado para não quebrar os imports existentes.
- `web/`: interface e biblioteca de efeitos do programa.
- `aprendizado/`: dados e modelos aprendidos usados pelo CIS.
- `modelos/`: modelos pequenos incorporáveis; o modelo grande Big-LAMA não entra no Git.
- `testes/`: scripts, dados e evidências úteis de teste.
- `documentos/`: documentação consolidada, contratos e histórico.
- `capturas/`: capturas reais da interface.
- `instalador/`: fontes dos instaladores atuais; ainda não equivalem a instaladores homologados.
- `scripts/`: verificações de manutenção do projeto.
- `assets/`: identidade visual e diagramas.

## Documentação

- [Comece aqui](LEIA_PRIMEIRO.md)
- [Interface para outros programas](INTERFACE.md)
- [Estado técnico](ESTADO.md)
- [Documentação consolidada](documentos/DOCUMENTACAO.md)
- [Homologação](documentos/HOMOLOGACAO.md)
- [Manual histórico detalhado](LEIA-ME.md)

## GitHub

Repositório: <https://github.com/douglascorreacavasso/CIS>

O conteúdo remoto encontrado em 12/12/2026 era apenas um backup parcial. Esta base local deve ser validada antes de substituir o conteúdo do repositório.

## Licença

Consulte [LICENSE](LICENSE). Bibliotecas e componentes de terceiros mantêm suas próprias licenças.


## Três fluxos de criação

[Manual de imagem → site, edição de site existente e criação do zero](documentos/FLUXOS_CRIACAO.md).
