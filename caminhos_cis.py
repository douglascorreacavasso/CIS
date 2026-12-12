# -*- coding: utf-8 -*-
r"""Caminhos persistentes do CIS.

O código permanece em ``E:\PROJETOS\CIS`` e os sites gerados ficam fora do
repositório, na pasta irmã ``CIS - SITES GERADOS``. O local pode ser alterado
com a variável de ambiente ``CIS_SAIDAS_DIR`` sem mudar o contrato das rotas
``/saidas`` usado pela interface.
"""
import os


RAIZ_PROJETO = os.path.dirname(os.path.abspath(__file__))
SAIDAS_PADRAO = os.path.join(
    os.path.dirname(RAIZ_PROJETO),
    "CIS - SITES GERADOS",
    "00_NOVOS_SITES",
)
SAIDAS = os.path.abspath(os.environ.get("CIS_SAIDAS_DIR", SAIDAS_PADRAO))


def fontes_sites():
    """Pastas de trabalhos que podem alimentar rotinas de análise/treino."""
    raiz_historica = os.path.dirname(SAIDAS)
    grupos = [SAIDAS]
    if os.path.isdir(raiz_historica):
        grupos.extend(
            os.path.join(raiz_historica, nome)
            for nome in sorted(os.listdir(raiz_historica))
            if nome != os.path.basename(SAIDAS)
            and os.path.isdir(os.path.join(raiz_historica, nome))
        )
    return grupos

