# -*- coding: utf-8 -*-
"""(13/11, Douglas) ESBOÇO DA CENA antes de procurar a marca.

Antes de mexer na marca, o programa "desenha" a foto: acha as linhas retas (bordas de degrau, rodapé, porta...),
junta as que são paralelas em famílias (cada família aponta para um ponto de fuga = a perspectiva da cena),
e nas famílias com muitas linhas paralelas monta os PLANOS entre elas (no caso da escada: cada degrau = um piso
claro + um espelho escuro). Isso é um esboço 2,5D (linhas, perspectiva e planos), não um modelo 3D completo.

Para que serve:
  - o que é da cena NÃO é marca: linha longa e reta que atravessa a foto é degrau, não letra. O esboço tira essas
    linhas do mapa de "quanto de marca" antes de procurar o carimbo (a seleção não engorda em cima do degrau);
  - onde a marca é opaca e não sobrou nada da foto, o preenchimento continua as linhas do esboço (o degrau atravessa
    o buraco reto, em vez de virar borrão);
  - a tela mostra o esboço, para a pessoa ver o que o programa entendeu da foto.
"""
import cv2
import numpy as np


def linhas(img, minimo=None):
    """Segmentos retos longos: [(x0, y0, x1, y1, comprimento, ângulo em graus 0..180)]."""
    H, W = img.shape[:2]
    L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    minimo = minimo or max(25.0, 0.06 * max(H, W))
    seg = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(L)[0]
    out = []
    if seg is None:
        return out
    for x0, y0, x1, y1 in seg.reshape(-1, 4):
        c = float(np.hypot(x1 - x0, y1 - y0))
        if c >= minimo:
            out.append((float(x0), float(y0), float(x1), float(y1), c, float(np.degrees(np.arctan2(y1 - y0, x1 - x0)) % 180)))
    return out


def _familias(segs, tol=6.0):
    """Agrupa por direção (ângulo pesado pelo comprimento)."""
    fam = []
    for s in sorted(segs, key=lambda q: -q[4]):
        for f in fam:
            d = abs(((s[5] - f["ang"]) + 90) % 180 - 90)
            if d <= tol:
                f["segs"].append(s)
                f["peso"] += s[4]
                break
        else:
            fam.append(dict(ang=s[5], segs=[s], peso=s[4]))
    return sorted(fam, key=lambda f: -f["peso"])


def _fuga(segs):
    """Ponto de fuga da família (mínimos quadrados das retas). None se as linhas são paralelas de verdade."""
    if len(segs) < 3:
        return None
    A, b = [], []
    for x0, y0, x1, y1, c, _ in segs:
        n = np.array([y1 - y0, x0 - x1], np.float64)
        n /= np.linalg.norm(n) + 1e-9
        A.append(n * np.sqrt(c))
        b.append(n @ np.array([x0, y0]) * np.sqrt(c))
    A, b = np.array(A), np.array(b)
    p, res, rk, sv = np.linalg.lstsq(A, b, rcond=None)
    if rk < 2 or sv[-1] < 1e-3 * sv[0]:
        return None
    return [float(p[0]), float(p[1])]


def esboco(img, alt_marca=None):
    """Desenho da cena: famílias de linhas, ponto de fuga, planos (degraus) e a máscara das linhas da cena."""
    H, W = img.shape[:2]
    minimo = max(25.0, 0.06 * max(H, W), 2.2 * (alt_marca or 0))
    segs = linhas(img, minimo)
    fam = _familias(segs)
    mascara = np.zeros((H, W), np.uint8)
    for s in segs:
        cv2.line(mascara, (int(round(s[0])), int(round(s[1]))), (int(round(s[2])), int(round(s[3]))), 255, 3)
    planos = []
    if fam and len(fam[0]["segs"]) >= 4:
        f = fam[0]
        ang = np.radians(f["ang"])
        nrm = np.array([-np.sin(ang), np.cos(ang)])
        # posição de cada linha ao longo da normal: linhas na mesma posição = a mesma borda
        pos = sorted(((np.array([(s[0] + s[2]) / 2, (s[1] + s[3]) / 2]) @ nrm), s) for s in f["segs"])
        bordas = []
        for p, s in pos:
            if bordas and abs(p - bordas[-1][0]) < 4:
                bordas[-1][1].append(s)
            else:
                bordas.append([p, [s]])
        Lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        for (p0, s0), (p1, s1) in zip(bordas, bordas[1:]):
            meio = (p0 + p1) / 2
            # brilho médio da faixa entre as duas bordas (piso claro x espelho escuro)
            xs = np.linspace(0, W - 1, 24)
            amostras = []
            for x in xs:
                # ponto da faixa: anda pela normal até a posição 'meio'
                t = np.array([np.cos(ang), np.sin(ang)])
                base = nrm * meio + t * ((np.array([x, 0]) - nrm * meio) @ t)
                yy, xx = int(round(base[1])), int(round(base[0]))
                if 0 <= yy < H and 0 <= xx < W:
                    amostras.append(Lum[yy, xx])
            if amostras:
                planos.append(dict(de=round(float(p0), 1), ate=round(float(p1), 1), brilho=round(float(np.median(amostras)), 1)))
    familias = [dict(angulo=round(f["ang"], 1), linhas=len(f["segs"]), fuga=_fuga(f["segs"])) for f in fam[:4]]
    tipo = "degraus / faixas paralelas" if planos and len(planos) >= 3 else "linhas soltas" if segs else "sem linhas retas"
    return dict(segmentos=segs, familias=familias, planos=planos, mascara=mascara, tipo=tipo)


def desenhar(img, esb):
    """Imagem do esboço para a tela: foto apagada + linhas por família (cores) + planos alternados."""
    out = (cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR) * 0.35).astype(np.uint8)
    cores = [(80, 220, 255), (255, 170, 60), (120, 255, 120), (230, 120, 255)]
    fam = _familias(esb["segmentos"])
    for i, f in enumerate(fam[:4]):
        for s in f["segs"]:
            cv2.line(out, (int(s[0]), int(s[1])), (int(s[2]), int(s[3])), cores[i], 2, cv2.LINE_AA)
    cv2.putText(out, "%s: %d linhas, %d planos" % (esb["tipo"], len(esb["segmentos"]), len(esb["planos"])),
                (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    return out
