# -*- coding: utf-8 -*-
"""Reavalia (sem gerar de novo) a última pasta de cada página de teste com a régua atual."""
import sys, os, glob, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import avaliar as AV
from caminhos_cis import SAIDAS
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "12,14,15,17,20").split(",")]:
    ps = sorted(glob.glob(os.path.join(SAIDAS, "*pagina_%02d" % n)))
    if not ps: continue
    r = AV.avaliar_pasta(ps[-1], log=lambda *a: None)
    print(n, json.dumps({k: r.get(k) for k in ("nota", "visual", "visual_sem_texto", "pixels_iguais", "cor_delta_e", "blocos_texto", "texto", "posicao", "linhas_texto")}, ensure_ascii=False))
    print("   faltando:", r.get("textos_faltando")); print("   diferentes:", r.get("textos_diferentes"))
