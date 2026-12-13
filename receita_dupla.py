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
def mascara_por_modelo(img, caixa, limiar=0.52, dilatar=1, outras=None):
    """Acha todas as cópias da marca usando UMA cópia de exemplo (a caixa) como molde.

    Serve para o teste em lote: o doug pincela uma vez no programa; aqui o molde faz o papel do pincel.
    """
    x, y, w, h = [int(v) for v in caixa]
    molde = img[y:y + h, x:x + w]
    if molde.size == 0:
        return np.zeros(img.shape[:2], np.uint8), []
    achados = []
    alvos = [img] + list(outras or [])
    for alvo in alvos:
        if alvo is None or alvo.shape[0] < h or alvo.shape[1] < w:
            continue
        res = cv2.matchTemplate(alvo, molde, cv2.TM_CCOEFF_NORMED)
        picos = res > limiar
        # um achado por região (não adianta marcar 400 pixels vizinhos do mesmo logo)
        n, rot, stats, _ = cv2.connectedComponentsWithStats(picos.astype(np.uint8), 8)
        for i in range(1, n):
            if stats[i, cv2.CC_STAT_AREA] < 4:
                continue
            sub = res[rot == i]
            if sub.size == 0:
                continue
            k = int(np.argmax(sub))
            yy, xx = np.nonzero(rot == i)
            px, py = int(xx[k]), int(yy[k])
            achados.append((alvo is img, px, py, w, h, float(res[py, px])))
    M = np.zeros(img.shape[:2], np.uint8)
    for principal, px, py, ww, hh, _ in achados:
        if principal:
            M[py:py + hh, px:px + ww] = 255
    if dilatar:
        M = cv2.dilate(M, MD._ker(dilatar))
    return M, achados


def caixa_automatica(img):
    """Chute da caixa de uma cópia: o trecho mais 'repetido' da foto (a marca é o que se repete igual).

    Usado só quando o doug não passa --caixa. Devolve (x, y, w, h) ou None.
    """
    H, W = img.shape[:2]
    lado = max(48, min(H, W) // 6)
    passo = max(8, lado // 4)
    melhor = None
    for y in range(0, H - lado, passo):
        for x in range(0, W - lado, passo):
            molde = img[y:y + lado, x:x + lado]
            res = cv2.matchTemplate(img, molde, cv2.TM_CCOEFF_NORMED)
            copias = int((res > 0.93).sum())
            if copias >= 3:
                nota = copias * float(np.std(res))
                if melhor is None or nota > melhor[0]:
                    melhor = (nota, x, y, lado, lado)
    if melhor is None:
        return None
    return melhor[1:]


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


def remover_resquicios(J, M, cor=None, forca=1.0, iteracoes=4, limiar=0.01, raio=9):
    """2ª receita: tira só o véu que sobrou, dentro da marca (e 1 px em volta), sem refazer a camada.

    Devolve (J2, info). `info` traz quantos pixels mudaram e quanto o resto caiu.
    """
    if M is None or not M.any():
        return J.copy(), dict(pixels=0, resto_antes=0.0, resto_depois=0.0, iteracoes=0)
    saida = J.copy()
    regiao = cv2.dilate(M, MD._ker(2))
    resto_antes = float((RM.resto(saida, M, cor) > 0).sum())
    mudou = 0
    for volta in range(max(1, iteracoes)):
        veu = _veu_local(saida, regiao, cor, raio)
        # máscara suave: só o que passa do limiar entra, e entra proporcionalmente (sem corte duro)
        m = np.clip((veu - limiar) / max(limiar, 1e-3), 0, 1)
        m = cv2.GaussianBlur(m, (0, 0), 0.8) * (regiao > 0)
        if float(m.max()) <= 1e-4:
            break
        # cor do véu: a cor da marca, ou o branco/preto do sinal medido
        if cor is not None:
            W = np.asarray(cor, np.float32)
        else:
            W = np.full(3, 255.0 if float(np.median(veu[regiao > 0])) >= 0 else 0.0, np.float32)
        alfa = np.clip(forca * m * np.maximum(veu, 0), 0, 0.55)[..., None]
        # subtração local do véu: mesma forma da conta da camada, mas com a opacidade medida AGORA e limitada
        novo = (saida.astype(np.float32) - alfa * W) / (1 - alfa)
        novo = np.clip(novo, 0, 255).astype(np.uint8)
        mudou += int((np.abs(novo.astype(np.int16) - saida.astype(np.int16)).max(2) > 0).sum())
        saida = novo
        forca *= 0.7
    resto_depois = float((RM.resto(saida, M, cor) > 0).sum())
    return saida, dict(pixels=mudou, resto_antes=resto_antes, resto_depois=resto_depois,
                       iteracoes=max(1, iteracoes),
                       queda=round(1 - resto_depois / resto_antes, 3) if resto_antes else 0.0)


# ------------------------------------------------------------------ as duas juntas
def receita_dupla(img, M, cor=None, repetir=True, M_total=None, forca=1.0, iteracoes=4, limiar=0.01):
    """Roda a receita atual e, sobre o resultado, a receita de resquícios.

    M        máscara da marca (a pincelada do doug)
    M_total  máscara com TODAS as cópias (opcional; sem ela, a 2ª passada usa a mesma M, em todas as cópias achadas)
    """
    t = time.time()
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
    """Três recortes lado a lado: original, receita atual, receita dupla."""
    x, y, w, h = caixa
    recortes = []
    for im, rotulo in ((origem, "ANTES"), (j1, "1ª RECEITA"), (j2, "1ª + 2ª (DUPLA)")):
        x0 = max(0, x - w // 2); y0 = max(0, y - h // 2)
        rec = im[y0:y0 + h * 2, x0:x0 + w * 2]
        rec = cv2.resize(rec, (largura // 3, int((largura // 3) * rec.shape[0] / max(1, rec.shape[1]))))
        cv2.putText(rec, rotulo, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(rec, rotulo, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1, cv2.LINE_AA)
        recortes.append(rec)
    altura = max(r.shape[0] for r in recortes)
    recortes = [cv2.copyMakeBorder(r, 0, altura - r.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(20, 20, 20))
                for r in recortes]
    return np.hstack(recortes)


def testar(pasta, n=3, caixa=None, saida=None, forca=1.0, iteracoes=4, limiar=0.01, limiar_molde=0.52):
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
        caixa_foto = tuple(int(v) for v in caixa) if caixa else caixa_automatica(img)
        if not caixa_foto:
            relatorio.append(dict(foto=os.path.basename(caminho), erro="não achei a marca; passe --caixa"))
            continue
        M, achados = mascara_por_modelo(img, caixa_foto, limiar_molde)
        Mtotal = np.zeros(img.shape[:2], np.uint8)
        for principal, px, py, w, h, nota in achados:
            if principal:
                Mtotal[py:py + h, px:px + w] = 255
        r = receita_dupla(img, M, M_total=cv2.dilate(Mtotal, MD._ker(1)) if Mtotal.any() else None,
                          forca=forca, iteracoes=iteracoes, limiar=limiar)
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
    p.add_argument("--saida", default="")
    p.add_argument("--forca", type=float, default=1.0)
    p.add_argument("--iteracoes", type=int, default=4)
    p.add_argument("--limiar", type=float, default=0.01)
    p.add_argument("--molde", type=float, default=0.52, help="semelhança mínima para achar as cópias")
    a = p.parse_args(argv)
    caixa = tuple(int(v) for v in a.caixa.split(",")) if a.caixa else None
    testar(a.fotos, a.n, caixa, a.saida or None, a.forca, a.iteracoes, a.limiar, a.molde)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
