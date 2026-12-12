import glob, os, re, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from caminhos_cis import SAIDAS
p = sorted(glob.glob(os.path.join(SAIDAS, "*teste_v3")))[-1]
h = open(os.path.join(p, "index.html"), encoding="utf-8").read()
# cada .el esfera: do 'id="eNN"' até o próximo '<div class="el '
for m in re.finditer(r'<div class="el esfera[^"]*" id="(\w+)"', h):
    ini = m.start()
    fim = h.find('<div class="el ', ini + 10)
    seg = h[ini:fim if fim > 0 else len(h)]
    simb = re.search(r'class="simbolo"[^>]*><path d="([^"]*)"', seg)
    rede = re.search(r'class="rede"[^>]*><path d="([^"]*)"', seg)
    letra = re.search(r'class="letra"', seg)
    print(m.group(1), "tam", len(seg), "simbolo", len(simb.group(1)) if simb else 0, "rede", len(rede.group(1)) if rede else 0,
          "letra", bool(letra), "orbitas", seg.count("animateMotion"), "detalhe-inset", re.findall(r'v3-detalhe" style="inset:([^;]*)', seg)[:1])
