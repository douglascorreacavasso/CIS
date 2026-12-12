# Leia primeiro

## O que é

O CIS recebe uma imagem de referência e gera um site editável com HTML, CSS, JavaScript, componentes clicáveis e efeitos visuais.

## Abrir

- Windows: `INICIAR.bat`
- Linux: `iniciar.sh`
- macOS: `INICIAR - Mac.command`
- Entrada Python: `cis.py` ou `CIS - Clone Imagem Site.pyw`

## Peças principais

- `servidor.py`: servidor local e rotas da interface.
- `analisador.py`: análise visual.
- `gerador.py`: geração do site.
- `web/index.html`: interface do aplicativo.
- `caminhos_cis.py`: contrato do local de saída.
- `aprendizado/`: aprendizado persistente do CIS.

## Onde ficam os sites

Os sites não ficam dentro do código. O padrão é:

`E:\PROJETOS\CIS - SITES GERADOS\00_NOVOS_SITES`

As saídas históricas consolidadas estão nas demais subpastas dessa mesma pasta.

## Observação importante

A organização está pronta, mas a homologação completa ainda não. Não publique binários nem anuncie instaladores como aprovados sem executar o checklist de `documentos/HOMOLOGACAO.md`.

