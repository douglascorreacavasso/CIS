# -*- coding: utf-8 -*-
"""(17/11, doug: "estilos de letra que você poderia ter analisado e aprendido; vários exemplos dessas mesmas letras para
aprender e adicionar ao repertório") REPERTÓRIO DE LETRAS AUTOMÁTICO.

Passa em todos os trabalhos do CIS (as imagens que ele já analisou) e, para cada texto lido com segurança, usa a MESMA
ferramenta do "📚 Aprender esta fonte" (fontes_cis.aprender): acha a fonte mais parecida, o peso, a inclinação, o
contorno, a cor, e guarda as letras de verdade de cada estilo (aprendizado/fontes). Cada texto entra uma vez só
(aprendizado/fontes_aprendidas.jsonl). Roda sozinho pelo executor, pouco por vez, e retoma de onde parou.

  python aprender_fontes_lote.py [--max 40] [--minutos 20]
Parar com calma: criar  aprendizado\\PARAR_FONTES.txt
"""
import glob
import json
import os
import re
import sys
import time

CIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, CIS)
import cv2  # noqa: E402
import analisador as A  # noqa: E402
import fontes_cis as FC  # noqa: E402
from caminhos_cis import fontes_sites  # noqa: E402

FEITOS = os.path.join(CIS, "aprendizado", "fontes_aprendidas.jsonl")
PARAR = os.path.join(CIS, "aprendizado", "PARAR_FONTES.txt")
BASES = fontes_sites()

try:
    sys.path.insert(0, r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\FABRICA_REGRAS_V1\DESTILACAO_PAGINADA_V1")
    import paginacao
    paginacao.limitar(os.getpid(), 2)
except Exception:
    pass


def _feitos():
    s = set()
    if os.path.isfile(FEITOS):
        for ln in open(FEITOS, encoding="utf-8"):
            try:
                s.add(json.loads(ln)["chave"])
            except Exception:
                pass
    return s


def _bom(t):
    tx = str(t.get("texto") or "").strip()
    if len(tx) < 3 or len(tx) > 40 or not re.search(r"[A-Za-zÀ-ú]{3}", tx):
        return False
    if re.search(r"[«»_|~^`{}<>]", tx):          # leitura torta
        return False
    return (t.get("conf") or t.get("texto_conf") or 80) >= 60


def main():
    a = sys.argv
    maximo = int(a[a.index("--max") + 1]) if "--max" in a else 40
    minutos = float(a[a.index("--minutos") + 1]) if "--minutos" in a else 20
    fim = time.time() + minutos * 60
    feitos = _feitos()
    n, novos_estilos, letras = 0, set(), 0
    pastas = sorted({d for b in BASES for d in glob.glob(os.path.join(b, "2*"))}, key=os.path.getmtime, reverse=True)
    for d in pastas:
        if n >= maximo or time.time() > fim or os.path.exists(PARAR):
            break
        try:
            an = json.load(open(os.path.join(d, "analise.json"), encoding="utf-8"))
        except Exception:
            continue
        an = an.get("analise", an)
        textos = [t for t in an.get("elementos") or [] if t.get("tipo") == "texto" and t.get("caixa") and not t.get("ignorar") and _bom(t)]
        if not textos:
            continue
        ent = next((os.path.join(d, f) for f in sorted(os.listdir(d)) if f.startswith("entrada")), None)
        img = A.ler_imagem(ent) if ent else None
        if img is None:
            continue
        H, W = img.shape[:2]
        for t in textos:
            if n >= maximo or time.time() > fim:
                break
            chave = "%s|%s|%s" % (os.path.basename(d), t.get("id"), t.get("texto"))
            if chave in feitos or t["caixa"][3] * H < 14:
                continue
            try:
                r = FC.aprender(img, t["caixa"], t["texto"], origem=os.path.basename(d))
            except Exception as ex:
                r = dict(erro=str(ex)[:120])
            n += 1
            feitos.add(chave)
            with open(FEITOS, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(chave=chave, quando=time.strftime("%Y-%m-%d %H:%M:%S"), estilo=(r or {}).get("id"),
                                         letras_novas=(r or {}).get("letras_novas"), erro=(r or {}).get("erro")), ensure_ascii=False) + "\n")
            if r and r.get("id"):
                novos_estilos.add(r["id"])
                letras += int(r.get("letras_novas") or 0)
            print("%d %s → estilo %s, %s letras novas" % (n, chave[:70], (r or {}).get("id"), (r or {}).get("letras_novas")), flush=True)
    b = FC.banco()
    print("VOLTA: %d textos, %d estilos tocados, %d letras novas; repertório: %d estilos" % (n, len(novos_estilos), letras, len(b.get("fontes") or {})), flush=True)


if __name__ == "__main__":
    main()
