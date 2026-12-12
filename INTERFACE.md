# Interface do CIS

## Processo

- Linguagem principal: Python.
- Interface: HTML/CSS/JavaScript servida localmente.
- Endereço padrão: `http://127.0.0.1:8765`.
- Variável de porta: `PORTA_IMAGEM_SITE`.
- Variável de saída: `CIS_SAIDAS_DIR`.

## Entrada executável

```text
python cis.py
```

O inicializador abre o servidor e a janela do programa. As rotas HTTP existentes permanecem definidas em `servidor.py`; nenhuma API foi renomeada durante a consolidação.

## Dados persistentes

- Aprendizado: `aprendizado/`.
- Sites e projetos gerados: caminho definido por `caminhos_cis.SAIDAS`.
- Grafo opcional: `E:\NERAEL_GEP\cis.gep.sqlite`, quando a integração GEP está disponível.

## Compatibilidade

Os nomes físicos e contratos existentes foram preservados. Alterações futuras de rotas, payloads ou nomes de módulos exigem migração explícita, inventário de chamadores e testes de regressão.

