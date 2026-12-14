# -*- coding: utf-8 -*-
"""RECEITA DUPLA: a receita de sempre e, DEPOIS, uma receita só de resquícios (13/12/2026, pedido do doug).

O problema que o doug levantou: a receita atual tira a maior parte da marca, mas deixa resquícios — o véu fraco que
sobra na letra, o contorno (halo) em volta do traço e as bordas que o primeiro passe não fechou.

A ideia dele: não repetir a mesma receita. São DUAS receitas diferentes:
  1ª  a receita atual (camada semitransparente: J = (I - a·W) / (1 - a)), que recupera o que está debaixo;
  2ª  esta, especializada em resquício: em vez de refazer a conta da camada, ela MEDE o que ainda sobrou (o mesmo
      medidor de resto do programa), estima o véu local contra o fundo suave e desconta só esse véu, com uma
      máscara suave — é subtração local de véu + fechamento de borda, não a conta da camada outra vez.

Uso pela linha de comando (teste nas fotos do Titanic):
    python receita_dupla.py --fotos "E:/PROJETOS/Titanic/ORIGEM_E/fotos  TITANIC" --n 3
    python receita_dupla.py --fotos <pasta> --caixa 300,60,160,100     # uma cópia da marca, se a detecção falhar

Uso pelo programa:
    from receita_dupla import receita_dupla
    r = receita_dupla(img, M, cor=None)
    r["J"]        resultado final (1ª + 2ª)
    r["J1"]       resultado só da receita atual
    r["info"]     números das duas passadas
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.abspath(__file__))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

import marca_dagua as MD  # noqa: E402
import receitas_marca as RM  # noqa: E402


# ------------------------------------------------------------------ máscara da marca
def _tophat(img, escala=1.0):
    """Realce do que é claro e fino (a marca) sobre o fundo, na escala da foto."""
    L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    k = max(3, int(round(7 * escala)))
    return cv2.morphologyEx(L, cv2.MORPH_TOPHAT, MD._ker(k)).astype(np.float32)


def mascara_por_modelo(img, caixa, limiar=0.42, dilatar=0, outras=None, formas=None):
    """Acha TODAS as cópias da marca usando uma cópia de exemplo (a caixa) como molde.

    O molde é a FORMA da marca (o realce claro do top-hat), não a cor da foto: assim a mesma forma é achada em cima
    de fundo claro ou escuro. A máscara sai com a forma real de cada cópia (borda suave), não um retângulo.
    """
    x, y, w, h = [int(v) for v in caixa]
    if w < 6 or h < 6:
        return np.zeros(img.shape[:2], np.uint8), []
    escala = max(0.35, min(1.0, img.shape[1] / 900.0))
    topo = _tophat(img, escala)
    molde = topo[y:y + h, x:x + w]
    if molde.size == 0 or float(molde.std()) < 1e-3:
        return np.zeros(img.shape[:2], np.uint8), []
    # o molde normalizado (0..1) é a "forma" da marca nesta foto
    forma = (molde - molde.min()) / max(1e-3, float(molde.max() - molde.min()))
    alvos = [(True, topo, img.shape[:2])]
    for extra in (outras or []):
        if extra is None:
            continue
        te = _tophat(extra, escala)
        alvos.append((False, te, extra.shape[:2]))

    M = np.zeros(img.shape[:2], np.uint8)
    achados = []
    for principal, mapa, (H, W) in alvos:
        if H < h + 2 or W < w + 2:
            continue
        res = cv2.matchTemplate(mapa, (forma * 255).astype(np.float32), cv2.TM_CCOEFF_NORMED)
        picos = (res >= limiar).astype(np.uint8)
        n, rot, stats, _ = cv2.connectedComponentsWithStats(picos, 8)
        for i in range(1, n):
            if stats[i, cv2.CC_STAT_AREA] < 3:
                continue
            ys, xs = np.nonzero(rot == i)
            k = int(np.argmax(res[ys, xs]))
            px, py = int(xs[k]), int(ys[k])
            nota = float(res[py, px])
            achados.append((principal, px, py, w, h, nota))
            if not principal:
                continue
            pedaco = mapa[py:py + h, px:px + w]
            if pedaco.shape != forma.shape:
                continue
            # a marca naquele lugar: o que da forma está acima da metade do molde
            rel = pedaco / max(1e-3, float(np.percentile(pedaco, 92)))
            pedaco_m = np.clip((rel - 0.28) / 0.55, 0, 1)
            pedaco_m = (pedaco_m * 255).astype(np.uint8)
            roi = M[py:py + h, px:px + w]
            M[py:py + h, px:px + w] = np.maximum(roi, pedaco_m)
    if dilatar:
        M = cv2.dilate(M, MD._ker(dilatar))
    return M, achados


def caixa_automatica(img):
    """Acha sozinho UMA cópia da marca para servir de molde (sem depender do pincel).

    A marca de banco de imagens é um véu claro fino repetido: o "top-hat" branco realça as letras e o ícone; os
    pedaços são agrupados, os grupos iguais são a marca, e a caixa de um deles vira o molde. Tudo proporcional ao
    tamanho da foto, então funciona em 512 px e em 2000 px.
    """
    H, W = img.shape[:2]
    L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    escala = max(0.35, min(1.0, W / 900.0))
    k = max(3, int(round(7 * escala)))
    topo = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, MD._ker(k))
    lim = max(10, float(np.percentile(topo, 99.0)))
    bin_ = (topo >= lim).astype(np.uint8) * 255
    if bin_.sum() == 0:
        return None
    junto = cv2.dilate(bin_, MD._ker(max(6, int(round(26 * escala)))))
    n, rot, stats, cent = cv2.connectedComponentsWithStats(junto, 8)
    grupos = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < (junto.size * 0.0008) or area > (junto.size * 0.06):
            continue
        if w < 12 or h < 8 or w > W * 0.5 or h > H * 0.5:
            continue
        grupos.append((x, y, w, h, area))
    if len(grupos) < 3:
        return None
    # os grupos de tamanho parecido são as cópias da mesma marca
    larg = int(np.median([g[2] for g in grupos]))
    alt = int(np.median([g[3] for g in grupos]))
    parecidos = [g for g in grupos if 0.6 * larg <= g[2] <= 1.5 * larg and 0.6 * alt <= g[3] <= 1.5 * alt]
    if len(parecidos) < 3:
        parecidos = grupos
    # escolhe o mais "cheio" (letra + ícone inteiros) e devolve a caixa justa
    melhor = max(parecidos, key=lambda g: g[4])
    x, y, w, h, _ = melhor
    dentro = bin_[y:y + h, x:x + w] > 0
    ys, xs = np.nonzero(dentro)
    if len(xs) < 20:
        return None
    folga = max(2, int(round(3 * escala)))
    x0 = max(0, x + int(xs.min()) - folga); y0 = max(0, y + int(ys.min()) - folga)
    x1 = min(W, x + int(xs.max()) + 1 + folga); y1 = min(H, y + int(ys.max()) + 1 + folga)
    if (x1 - x0) < 10 or (y1 - y0) < 8:
        return None
    return (x0, y0, x1 - x0, y1 - y0)


# ------------------------------------------------------------------ 2ª receita
def _veu_local(J, regiao, cor=None, raio=9):
    """Quanto de véu (marca clara/escura) ainda existe em J, medido contra o fundo suave em volta.

    Diferente da 1ª receita: aqui não se procura a opacidade global da camada; mede-se, pixel a pixel, o desvio
    suave que ainda tem a cor da marca. É o que sobra depois que a camada principal saiu.
    """
    I = J.astype(np.float32)
    L = cv2.cvtColor(np.clip(J, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = MD._ker(raio)
    clara = cor is None or float(np.mean(cor)) >= 128
    # fundo = versão da foto sem os traços finos da marca (abre o claro / fecha o escuro)
    if clara:
        fundo_L = cv2.morphologyEx(L, cv2.MORPH_OPEN, k)
        veu_L = (L - fundo_L) / np.maximum(255.0 - fundo_L, 25.0)
    else:
        fundo_L = cv2.morphologyEx(L, cv2.MORPH_CLOSE, k)
        veu_L = (fundo_L - L) / np.maximum(fundo_L, 25.0)
    veu_L = np.clip(veu_L, 0, 1.2) * (regiao > 0)
    if cor is not None:
        # confere se o desvio aponta para a cor da marca; o que não aponta é textura da foto
        B = cv2.GaussianBlur(I, (0, 0), raio)
        D = np.asarray(cor, np.float32)[None, None, :] - B
        R = I - B
        dir_ = (R * D).sum(2) / np.maximum((D * D).sum(2), 900.0)
        veu_L = veu_L * np.clip(dir_ / np.maximum(veu_L, 1e-3), 0, 1.5)
        veu_L = np.clip(veu_L, 0, 1.2)
    return veu_L.astype(np.float32)


def _veu_escuro(J, regiao, raio=9):
    """O contrário: a mancha ESCURA que sobra quando a conta da 1ª receita passa do ponto."""
    L = cv2.cvtColor(np.clip(J, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = MD._ker(raio)
    fundo = cv2.morphologyEx(L, cv2.MORPH_CLOSE, k)
    veu = np.clip((fundo - L) / np.maximum(fundo, 25.0), 0, 1.2) * (regiao > 0)
    return veu.astype(np.float32)


def remover_resquicios(J, M, cor=None, forca=1.0, iteracoes=4, limiar=0.01, raio=9, devolver_escuro=False):
    """2ª receita: tira só o que sobrou da 1ª, sem refazer a camada.

    Duas frentes, porque o resquício tem dois sinais:
      • véu CLARO que ficou (letra apagada) → desconta o véu medido agora;
      • fantasma ESCURO (a conta da 1ª passou do ponto) → devolve o brilho do fundo, com peso medido.
    Nada fora da região da marca é tocado. Devolve (J2, info).
    """
    if M is None or not M.any():
        return J.copy(), dict(pixels=0, resto_antes=0.0, resto_depois=0.0, iteracoes=0)
    saida = J.copy()
    regiao = cv2.dilate(M, MD._ker(2))
    resto_antes = float((RM.resto(saida, M, cor) > 0).sum())
    escuro_antes = float((RM.resto(saida, M, cor, inverso=True) > 0).sum())
    mudou = 0
    passo = forca
    for volta in range(max(1, iteracoes)):
        veu = _veu_local(saida, regiao, cor, raio)
        m = np.clip((veu - limiar) / max(limiar, 1e-3), 0, 1)
        m = cv2.GaussianBlur(m, (0, 0), 0.8) * (regiao > 0)
        if float(m.max()) > 1e-4:
            W = np.asarray(cor, np.float32) if cor is not None else np.full(
                3, 255.0 if float(np.median(veu[regiao > 0])) >= 0 else 0.0, np.float32)
            alfa = np.clip(passo * m * np.maximum(veu, 0), 0, 0.55)[..., None]
            novo = np.clip((saida.astype(np.float32) - alfa * W) / (1 - alfa), 0, 255).astype(np.uint8)
            mudou += int((np.abs(novo.astype(np.int16) - saida.astype(np.int16)).max(2) > 0).sum())
            saida = novo
        if devolver_escuro:
            # fantasma escuro (a 1ª passada tirou demais): em vez de clarear, continua a textura do entorno
            mancha = _veu_escuro(saida, regiao, raio)
            md = np.clip((mancha - 0.035) / 0.10, 0, 1)
            md = cv2.GaussianBlur(md, (0, 0), 1.0) * (regiao > 0)
            buraco = (md > 0.35).astype(np.uint8) * 255
            if buraco.any():
                preenchido = cv2.inpaint(saida, buraco, 4, cv2.INPAINT_TELEA)
                peso = np.clip(md * 0.85, 0, 0.85)[..., None]
                novo = np.clip(saida.astype(np.float32) * (1 - peso)
                               + preenchido.astype(np.float32) * peso, 0, 255).astype(np.uint8)
                mudou += int((np.abs(novo.astype(np.int16) - saida.astype(np.int16)).max(2) > 0).sum())
                saida = novo
        passo *= 0.7
    resto_depois = float((RM.resto(saida, M, cor) > 0).sum())
    return saida, dict(pixels=mudou, resto_antes=resto_antes, resto_depois=resto_depois,
                       escuro_antes=escuro_antes,
                       escuro_depois=float((RM.resto(saida, M, cor, inverso=True) > 0).sum()),
                       iteracoes=max(1, iteracoes),
                       queda=round(1 - resto_depois / resto_antes, 3) if resto_antes else 0.0)


# ------------------------------------------------------------------ as duas juntas
def receita_dupla(img, M, cor=None, repetir=True, M_total=None, forca=1.0, iteracoes=4, limiar=0.01,
                  a_max=None):
    """Roda a receita atual e, sobre o resultado, a receita de resquícios.

    M        máscara da marca (a pincelada do doug)
    M_total  máscara com TODAS as cópias (opcional; sem ela, a 2ª passada usa a mesma M, em todas as cópias achadas)
    """
    t = time.time()
    if a_max is not None:
        J1, info1 = MD.tirar_camada(img, M, cor, a_max=float(a_max))
        if repetir:
            try:
                Mt0, _ = MD.todas_as_copias(img, M, info1.get("cor"))
                Mt0[M > 0] = 0
                if Mt0.any():
                    J1, info1b = MD.tirar_camada(J1, Mt0, info1.get("cor"), a_max=float(a_max))
                    info1["repeticao"] = info1b
            except Exception:  # noqa: BLE001
                pass
    else:
        J1, info1 = MD.limpar(img, M, cor=cor, repetir=repetir)
    alvo = M_total if M_total is not None and M_total.any() else M
    if M_total is None and repetir:
        # a 2ª passada precisa cobrir as cópias que a 1ª achou: reconstrói a máscara com elas
        try:
            Mt, _ = MD.todas_as_copias(img, M, info1.get("cor"))
            alvo = (M | Mt)
        except Exception:  # noqa: BLE001 - sem cópias, fica a máscara original
            alvo = M
    J2, info2 = remover_resquicios(J1, alvo, cor=info1.get("cor") or cor,
                                   forca=forca, iteracoes=iteracoes, limiar=limiar)
    resto1 = float((RM.resto(J1, alvo, info1.get("cor")) > 0).sum())
    resto2 = float((RM.resto(J2, alvo, info1.get("cor")) > 0).sum())
    return dict(
        J=J2, J1=J1, info=dict(receita_atual=info1, resquicios=info2,
                               resto_pixels=dict(antes=resto1, depois=resto2),
                               queda=round(1 - resto2 / resto1, 3) if resto1 else 0.0,
                               segundos=round(time.time() - t, 2)),
    )


# ------------------------------------------------------------------ teste em lote
def _painel(origem, j1, j2, caixa, largura=1500):
    """Três recortes lado a lado, bem de perto: original, receita atual, receita dupla."""
    x, y, w, h = caixa
    folga_x, folga_y = int(w * 0.55), int(h * 0.9)
    x0 = max(0, x - folga_x); y0 = max(0, y - folga_y)
    x1 = min(origem.shape[1], x + w + folga_x); y1 = min(origem.shape[0], y + h + folga_y)
    recortes = []
    lado = largura // 3
    for im, rotulo in ((origem, "ANTES"), (j1, "1ª RECEITA"), (j2, "1ª + 2ª (DUPLA)")):
        rec = im[y0:y1, x0:x1]
        alt = max(1, int(lado * rec.shape[0] / max(1, rec.shape[1])))
        rec = cv2.resize(rec, (lado, alt), interpolation=cv2.INTER_CUBIC)
        cv2.putText(rec, rotulo, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(rec, rotulo, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1, cv2.LINE_AA)
        recortes.append(rec)
    altura = max(r.shape[0] for r in recortes)
    recortes = [cv2.copyMakeBorder(r, 0, altura - r.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(20, 20, 20))
                for r in recortes]
    return np.hstack(recortes)


def testar(pasta, n=3, caixa=None, saida=None, forca=1.0, iteracoes=4, limiar=0.01, limiar_molde=0.52,
           caixa_rel=None, a_max=None):
    fotos = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        fotos += glob.glob(os.path.join(pasta, ext))
        fotos += glob.glob(os.path.join(pasta, ext.upper()))
    fotos = sorted(set(fotos))[:max(1, n)]
    if not fotos:
        raise SystemExit(f"Nenhuma foto em {pasta}")
    saida = saida or os.path.join(RAIZ, "saidas", "receita_dupla")
    os.makedirs(saida, exist_ok=True)
    relatorio = []
    for caminho in fotos:
        img = cv2.imread(caminho)
        if img is None:
            continue
        if caixa_rel:
            H, W = img.shape[:2]
            x0, y0, x1, y1 = caixa_rel
            caixa_foto = (int(x0 * W), int(y0 * H), max(8, int((x1 - x0) * W)), max(8, int((y1 - y0) * H)))
        else:
            caixa_foto = tuple(int(v) for v in caixa) if caixa else caixa_automatica(img)
        if not caixa_foto:
            relatorio.append(dict(foto=os.path.basename(caminho), erro="não achei a marca; passe --caixa"))
            continue
        # a pincelada do doug: o retângulo em volta da cópia que ele marcou; a forma sai do realce claro
        px0, py0, pw, ph = caixa_foto
        L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        topo = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, MD._ker(7))
        M = np.zeros(img.shape[:2], np.uint8)
        roi = topo[py0:py0 + ph, px0:px0 + pw]
        lim = max(5.0, float(np.percentile(roi, 80)))
        M[py0:py0 + ph, px0:px0 + pw] = (roi > lim).astype(np.uint8) * 255
        M = cv2.morphologyEx(M, cv2.MORPH_CLOSE, MD._ker(2))
        M = cv2.dilate(M, MD._ker(1))
        achados = [(True, px0, py0, pw, ph, 1.0)]
        if not M.any():
            cv2.rectangle(M, (px0, py0), (px0 + pw, py0 + ph), 255, -1)
        r = receita_dupla(img, M, M_total=M, forca=forca, iteracoes=iteracoes, limiar=limiar,
                          a_max=a_max)
        nome = os.path.splitext(os.path.basename(caminho))[0]
        cv2.imwrite(os.path.join(saida, f"{nome}_1receita.jpg"), r["J1"], [cv2.IMWRITE_JPEG_QUALITY, 95])
        cv2.imwrite(os.path.join(saida, f"{nome}_dupla.jpg"), r["J"], [cv2.IMWRITE_JPEG_QUALITY, 95])
        painel = _painel(img, r["J1"], r["J"], (caixa_foto[0], caixa_foto[1], caixa_foto[2], caixa_foto[3]))
        cv2.imwrite(os.path.join(saida, f"{nome}_comparacao.jpg"), painel, [cv2.IMWRITE_JPEG_QUALITY, 92])
        relatorio.append(dict(foto=os.path.basename(caminho), caixa=list(caixa_foto),
                              copias=len(achados), **r["info"]))
        print(f"{os.path.basename(caminho)}: resto {r['info']['resto_pixels']['antes']} -> "
              f"{r['info']['resto_pixels']['depois']} ({r['info']['queda'] * 100:.1f}% menos), "
              f"{r['info']['segundos']}s")
    with open(os.path.join(saida, "relatorio.json"), "w", encoding="utf-8") as f:
        json.dump(dict(fotos=relatorio, parametros=dict(forca=forca, iteracoes=iteracoes, limiar=limiar)),
                  f, ensure_ascii=False, indent=2)
    print(f"Saída em {saida}")
    return relatorio


def principal(argv=None):
    p = argparse.ArgumentParser(description="Receita dupla: receita atual + receita de resquícios")
    p.add_argument("--fotos", required=True, help="pasta com as fotos")
    p.add_argument("--n", type=int, default=3, help="quantas fotos testar")
    p.add_argument("--caixa", default="", help="x,y,w,h de uma cópia da marca (opcional)")
    p.add_argument("--caixa-rel", default="", help="mesma caixa em fração da foto: x0,y0,x1,y1 (0 a 1)")
    p.add_argument("--saida", default="")
    p.add_argument("--forca", type=float, default=1.0)
    p.add_argument("--iteracoes", type=int, default=4)
    p.add_argument("--limiar", type=float, default=0.01)
    p.add_argument("--molde", type=float, default=0.52, help="semelhança mínima para achar as cópias")
    p.add_argument("--a-max", type=float, default=0.0, help="teto de opacidade da 1ª receita (0 = padrão)")
    a = p.parse_args(argv)
    caixa = tuple(int(v) for v in a.caixa.split(",")) if a.caixa else None
    caixa_rel = tuple(float(v) for v in a.caixa_rel.split(",")) if a.caixa_rel else None
    testar(a.fotos, a.n, caixa, a.saida or None, a.forca, a.iteracoes, a.limiar, a.molde, caixa_rel,
           a.a_max or None)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())


def mascara_por_consenso(img, caixa, limiar=0.45, corte=0.10):
    """Máscara da marca tirada do CONSENSO entre as cópias (o que muda é a foto; o que fica é a marca).

    Usa uma cópia de exemplo só para achar as outras; a forma sai da mediana das cópias alinhadas.
    """
    x, y, w, h = [int(v) for v in caixa]
    if w < 6 or h < 6:
        return np.zeros(img.shape[:2], np.uint8), []
    molde = img[y:y + h, x:x + w]
    res = cv2.matchTemplate(img, molde, cv2.TM_CCOEFF_NORMED)
    picos = (res >= limiar).astype(np.uint8)
    n, rot, stats, _ = cv2.connectedComponentsWithStats(picos, 8)
    achados = []
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 3:
            continue
        ys, xs = np.nonzero(rot == i)
        k = int(np.argmax(res[ys, xs]))
        achados.append((int(xs[k]), int(ys[k]), float(res[ys[k], xs[k]])))
    if not achados:
        return np.zeros(img.shape[:2], np.uint8), []

    L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = MD._ker(9)
    alfas = []
    for px, py, _ in achados:
        pedaco = L[py:py + h, px:px + w]
        if pedaco.shape != (h, w):
            continue
        fundo = cv2.morphologyEx(pedaco, cv2.MORPH_OPEN, k)
        a = np.clip((pedaco - fundo) / np.maximum(255.0 - fundo, 25.0), 0, 1)
        alfas.append(a)
    if not alfas:
        return np.zeros(img.shape[:2], np.uint8), achados
    consenso = np.median(np.stack(alfas), 0)
    suave = cv2.GaussianBlur(consenso, (0, 0), 1.0)
    forma = np.clip((suave - corte) / max(corte, 1e-3), 0, 1)
    forma_u8 = (forma * 255).astype(np.uint8)
    M = np.zeros(img.shape[:2], np.uint8)
    for px, py, _ in achados:
        roi = M[py:py + h, px:px + w]
        M[py:py + h, px:px + w] = np.maximum(roi, forma_u8)
    return M, achados


def _periodo(B):
    """Período (dy, dx) da repetição da marca, pela autocorrelação do mapa de traços claros."""
    h, w = B.shape[:2]
    F = np.fft.rfft2(B.astype(np.float32))
    c = np.fft.irfft2(F * np.conj(F), s=B.shape).real
    c[0, 0] = 0
    # procura o pico mais forte fora do centro, com período plausível
    min_d, max_d = 24, max(48, min(h, w) // 2)
    melhor = None
    for dy in range(-max_d, max_d + 1, 1):
        for dx in range(0, max_d + 1, 1):
            d = (dy * dy + dx * dx) ** 0.5
            if d < min_d:
                continue
            valor = c[dy % h, dx % w]
            if melhor is None or valor > melhor[0]:
                melhor = (valor, dy, dx)
    if melhor is None:
        return None
    _, dy, dx = melhor
    return abs(dy) or 1, abs(dx) or 1


def mascara_por_periodo(img, corte=0.55, escala_min=0.5):
    """A marca de banco de imagens é um carimbo repetido: acha o período e a fase e monta a máscara dobrando a foto.

    Dobrar (juntar todas as repetições no mesmo quadradinho) faz o fundo — que muda de cópia para cópia — sumir, e
    sobra só o que se repete igual: a marca. Depois a máscara é estampada de volta na foto inteira.
    """
    escala = max(escala_min, min(1.0, img.shape[1] / 800.0))
    pequena = cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA) if escala < 1 else img
    topo = _tophat(pequena, 1.0)
    if float(topo.max()) < 8:
        return np.zeros(img.shape[:2], np.uint8), {}
    B = (topo > max(10.0, float(np.percentile(topo, 99.2)))).astype(np.uint8)
    B = cv2.dilate(B, MD._ker(1))
    if B.sum() < 200:
        return np.zeros(img.shape[:2], np.uint8), {}
    per = _periodo(B)
    if per is None:
        return np.zeros(img.shape[:2], np.uint8), {}
    dy, dx = per
    h, w = B.shape[:2]
    acumulado = np.zeros((dy, dx), np.float32)
    contagem = np.zeros((dy, dx), np.float32)
    for oy in range(0, h - dy + 1, dy):
        for ox in range(0, w - dx + 1, dx):
            acumulado += B[oy:oy + dy, ox:ox + dx]
            contagem += 1
    if float(contagem.min()) < 1:
        return np.zeros(img.shape[:2], np.uint8), {}
    fracao = acumulado / np.maximum(contagem, 1)
    quadro = (fracao >= corte).astype(np.uint8) * 255
    if quadro.sum() < 30:
        return np.zeros(img.shape[:2], np.uint8), {"periodo": (dy, dx)}
    # estampa o quadro na foto inteira, ampliado de volta para a escala original
    if escala < 1:
        quadro = cv2.resize(quadro, (max(2, int(round(dx / escala))), max(2, int(round(dy / escala)))),
                            interpolation=cv2.INTER_NEAREST)
        per = (quadro.shape[0], quadro.shape[1])
    dyf, dxf = per
    M = np.zeros(img.shape[:2], np.uint8)
    for oy in range(0, img.shape[0], dyf):
        for ox in range(0, img.shape[1], dxf):
            pedaco = quadro[:min(dyf, img.shape[0] - oy), :min(dxf, img.shape[1] - ox)]
            M[oy:oy + pedaco.shape[0], ox:ox + pedaco.shape[1]] = np.maximum(
                M[oy:oy + pedaco.shape[0], ox:ox + pedaco.shape[1]], pedaco)
    return M, {"periodo": per, "escala": escala}
