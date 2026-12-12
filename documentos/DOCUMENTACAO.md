# Documentação consolidada do CIS

## Identificação

**Idealização e desenvolvimento do projeto: Douglas Corrêa Cavasso.**  
Desenvolvido com apoio de ferramentas de inteligência artificial.

## Objetivo

Transformar uma imagem de interface em um site local editável, mantendo fidelidade visual e permitindo reconstrução, componentes funcionais, animações, efeitos, páginas ligadas e aprendizagem a partir das correções do usuário.

## Arquitetura

O CIS usa um servidor Python local. A interface em `web/` chama as rotas de `servidor.py`; `analisador.py` identifica elementos; `gerador.py` produz HTML/CSS/JavaScript; módulos especializados tratam marca d'água, componentes, texto, esferas, efeitos, vento, nuvens, catálogo e preservação visual.

O código Python continua na raiz por compatibilidade com imports históricos. A separação lógica é documentada sem renomear contratos existentes.

## Persistência

- `aprendizado/`: modelos, exemplos e feedbacks usados pelo programa.
- `E:\PROJETOS\CIS - SITES GERADOS`: sites e projetos gerados.
- `modelos/`: modelos pequenos necessários a recursos opcionais.
- Big-LAMA: não é versionado por exceder o limite prático do GitHub; a cópia histórica permanece na área de recuperação.

## Histórico da consolidação

### 12/12/2026 — consolidação e limpeza

- Inventariados 158.493 arquivos e aproximadamente 17 GB na estrutura antiga.
- Identificada uma junção quebrada chamada `PROGRAMA` que apontava para uma pasta ausente em Downloads.
- Comparadas as duas bases principais por caminho e hash.
- Adotada a base `ORIGEM_E\CIS - Clone Imagem Site` por conter a versão funcional mais completa.
- Incorporada a versão mais avançada de `aval_cis.py` e os dados de aprendizagem comprovadamente mais recentes da cópia de testes.
- Removidos da raiz operacional backups, caches, ambiente virtual, logs, cópias `.antes` e resultados volumosos de treino.
- Reunidos 3.340 sites/páginas históricas numa pasta externa única, preservando os grupos de origem.
- Alterado o contrato interno de saída para impedir que novos sites voltem a misturar-se ao código.
- Preservada a estrutura anterior numa área de recuperação reversível.

## Histórico anterior

O histórico detalhado legado está em `ESTADO_HISTORICO.md`; a arquitetura original está em `ARQUITETURA_ORIGINAL.md`.

## Instalação e uso

Consulte `README.md`, `LEIA_PRIMEIRO.md` e o manual histórico `LEIA-ME.md`. Os scripts atuais de instalação ainda precisam de homologação real conforme `HOMOLOGACAO.md`.

