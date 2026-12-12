#!/bin/bash
# Linux/Mac: abre o CIS (na 1a vez, instala o que faltar)
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then exec .venv/bin/python cis.py; else bash instalador/instalar_unix.sh; fi
