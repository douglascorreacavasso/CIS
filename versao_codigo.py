# -*- coding: utf-8 -*-
"""Impressão digital do código do CIS (12/11): muda quando qualquer .py muda. O cis.py usa para saber se o servidor
que já está aberto é de uma versão antiga (aí fecha ele e abre o novo, em vez de mostrar a tela nova sem as rotas)."""
import glob
import hashlib
import os

RAIZ = os.path.dirname(os.path.abspath(__file__))


def atual():
    h = hashlib.sha1()
    for f in sorted(glob.glob(os.path.join(RAIZ, "*.py"))):
        try:
            st = os.stat(f)
            h.update(("%s:%d:%d;" % (os.path.basename(f), st.st_size, int(st.st_mtime))).encode())
        except OSError:
            pass
    return h.hexdigest()[:12]
