# -*- coding: utf-8 -*-
"""Teste do exportar: gera os 3 tipos, abre cada um DIRETO DO DISCO (file://, sem servidor) e mede a nota contra a original.
O exportado tem que dar a mesma nota do site servido (sem perder cor calibrada, motor 3D ou imagens)."""
import sys, os, glob, json, zipfile, shutil, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, exportar as EXP, avaliar as AV, calibrar as C, analisador as A
from caminhos_cis import SAIDAS
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pasta = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else [p for p in sorted(glob.glob(os.path.join(SAIDAS, "*pagina_12"))) if "__" not in p][-1]
an, orig, site = AV.fotografar_pasta(pasta)
ref = AV.avaliar(orig, site, an)["nota"]
print("servido:", ref)
tmp = tempfile.mkdtemp(prefix="exp_")
perfil = os.path.join(os.environ["TEMP"], "edge_perfil_tom")
W, H = orig.shape[1], orig.shape[0]
res = {}
for tipo in ("site", "arquivo", "completo"):
    nome, dados = EXP.exportar(pasta, tipo)
    d = os.path.join(tmp, tipo); os.makedirs(d)
    if nome.endswith(".zip"):
        with open(os.path.join(d, nome), "wb") as fh: fh.write(dados)
        with zipfile.ZipFile(os.path.join(d, nome)) as z:
            z.extractall(d); lista = z.namelist()
        idx = os.path.join(d, "index.html")
    else:
        idx = os.path.join(d, nome)
        with open(idx, "wb") as fh: fh.write(dados)
        lista = [nome]
    url = "file:///" + idx.replace("\\", "/") + "?parado=1"
    s = C.fotografar(url, W, H, os.path.join(tmp, "_%s.png" % tipo), perfil)
    nota = AV.avaliar(orig, s, an)["nota"] if s is not None else None
    res[tipo] = dict(arquivo=nome, kb=round(len(dados) / 1024), nota=nota, itens=len(lista),
                     sobra=[f for f in lista if f.startswith(("_", "analise_original")) or f.endswith(("_avaliar.png",))])
    print(tipo, json.dumps(res[tipo], ensure_ascii=False))
ok = all(r["nota"] is not None and abs(r["nota"] - ref) <= 1.0 and not r["sobra"] for r in res.values())
print("RESULTADO:", "PASSOU" if ok else "FALHOU")
shutil.rmtree(tmp, ignore_errors=True)
