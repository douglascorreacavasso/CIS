# -*- coding: utf-8 -*-
"""(22/11, doug: "você mesmo dá o seu feedback de cada item antes do meu") FEEDBACK DO CLAUDE na galeria da marca
d'água (Downloads\\Feedbacks\\01 CIS\\marca d'água\\galeria\\GALERIA_AVAL.html), separado do aval do doug.

(30/11, rodada 8, Opus) A RÉGUA AGORA É A DO DOUG (regua_doug_marca.py, na pasta do programa): calibrada nas 289
marcações que ele fez na galeria da rodada 7. A régua antiga (extração boa ≥ 85% / 60% e dB) concordava com ele em
48% dos itens; a nova concorda em 91% (validação cruzada). Cada prova é julgada pela própria imagem da galeria
(com marca | o CIS tirou | original), do jeito que o doug vê:
  ✅ aprovado  = quase nada sobrou: sem contorno fantasma, sem anel, sem clarão, sem borrão
  🟡 revisar   = a régua acha que ele não reprova (nota ≥ 0,70), mas ainda sobra um pouco
  ❌ reprovado = nota < 0,70 (sobra, contorno fantasma, anel ou clarão que ele reprova)
  ⚪ sutil     = marca quase invisível (o doug: "testes com marcas muito sutis são desnecessários")
Fotos reais (sem original): o que eu vi olhando, escrito em OLHADAS abaixo.
(06/12, rodada 10) O motivo traz o RISQUINHO (traço fino na borda da forma, régua do doug): a fração da borda da marca
com resíduo, escuro e claro; com risquinho acima do limite o item não sai "aprovado".
A régua antiga (veredito_prova, por extração boa e dB) continua aqui para quem ainda a chama."""
import html
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
PASTA = r"C:\Users\Douglas\Downloads\Feedbacks\01 CIS\marca d'água\galeria"  # (01/12) pasta só do CIS
OLHADAS = {
    "20261121_193747/00": ("aprovado", "conferi (06/12, rodada 10): a saída desta foto é IGUAL pixel a pixel à das rodadas 6 a 9 "
                                       "(diferença 0), que o doug olhou em 30/11 e disse que tirou 100% da marca sem borrar, "
                                       "mesmo com zoom. O acabamento do risquinho da rodada 10 não mexe nela (ela não tem a "
                                       "grade de JPEG; só foto JPEG passa pelo acabamento)."),
}


def veredito_prova(boa, db):
    """Régua ANTIGA (até a rodada 7): extração boa e dB. Concordava com o doug em só 48% dos itens."""
    if boa >= 0.85 and db >= 28:
        return "aprovado", "extração boa %.0f%%, %.1f dB: quase não sobrou marca" % (100 * boa, db)
    if boa < 0.60 or db < 20:
        return "reprovado", "extração boa %.0f%%, %.1f dB: sobrou marca visível" % (100 * boa, db)
    return "revisar", "extração boa %.0f%%, %.1f dB: sobrou marca fraca ou fantasma em parte" % (100 * boa, db)


def veredito_imagem(arq_img):
    """Régua do doug na imagem da galeria (3 colunas iguais: com marca | o CIS tirou | original)."""
    import cv2
    import regua_doug_marca as RD
    import numpy as np
    try:   # (01/12) imdecode: o cv2.imread não abre caminho com acento ("marca d'água")
        im = cv2.imdecode(np.fromfile(arq_img, dtype=np.uint8), cv2.IMREAD_COLOR)
    except (OSError, ValueError):
        im = None
    if im is None or im.shape[1] < 3 * 16:
        return None
    w = im.shape[1] // 3
    v, nota, mot, f = RD.julgar(im[:, :w], im[:, w:2 * w], im[:, 2 * w:3 * w], jpeg=False)
    return v, mot


ICONE = {"aprovado": "✅ aprovado", "revisar": "🟡 revisar", "reprovado": "❌ reprovado", "sutil": "⚪ sutil (não conta)"}


def bloco(v, m):
    return ('<div class="claude-fb" style="margin:0 0 8px;padding:6px 9px;border-radius:10px;background:#eef2ff;color:#2b2b40;font-size:15px">'
            '<b>Feedback do Claude</b> (não é o seu): %s — %s</div>' % (ICONE.get(v, v), html.escape(m)))


def aplicar(arq=None):
    arq = arq or os.path.join(PASTA, "GALERIA_AVAL.html")
    base = os.path.dirname(arq)
    s = open(arq, encoding="utf-8").read()
    s = re.sub(r'<div class="claude-fb".*?</div>', "", s)
    lista, cont = [], {}

    def troca(m):
        titulo, sub, resto = m.group(1), m.group(2), m.group(3)
        real = re.search(r"Foto real (\S+)", titulo)
        img = re.search(r'<img[^>]*src="([^"]+)"', resto)
        if real:
            v, mot = OLHADAS.get(real.group(1), ("revisar", "foto real sem original: não dá para medir; eu ainda não olhei esta"))
        else:
            r = veredito_imagem(os.path.join(base, img.group(1))) if img else None
            if r is None:
                n = re.search(r"([\d.]+) dB, extração boa (\d+)%", html.unescape(sub))
                if not n:
                    return m.group(0)
                r = veredito_prova(int(n.group(2)) / 100.0, float(n.group(1)))
            v, mot = r
        cont[v] = cont.get(v, 0) + 1
        lista.append(dict(item=titulo, veredito=v, motivo=mot))
        return '<h3>%s</h3><div class="sub">%s</div>%s%s' % (titulo, sub, bloco(v, mot), resto)

    s = re.sub(r'<h3>(.*?)</h3><div class="sub">(.*?)</div>(.*?<img[^>]*>)', troca, s, flags=re.S)
    open(arq, "w", encoding="utf-8").write(s)
    json.dump(dict(regua="doug (regua_doug_marca.py, rodada 8) + risquinho (rodada 10)", contagem=cont, itens=lista),
              open(os.path.join(base, "FEEDBACK_CLAUDE.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return cont


if __name__ == "__main__":
    print(aplicar(sys.argv[1] if len(sys.argv) > 1 else None))
