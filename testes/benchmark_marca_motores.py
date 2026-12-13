"""Avaliação do pipeline existente em imagens sintéticas de restauração.
Sem imagens externas, sem treinamento, sem escrita nos dados de aprendizado.
"""
import json
from contextlib import redirect_stdout
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import restaurador as RS


def casos():
    rng = np.random.default_rng(125)
    y, x = np.mgrid[:80, :120]
    bases = {
        "gradiente": np.stack([30+x, 40+y, 60+x//2+y//2], -1),
        "textura": rng.integers(40, 210, (80, 120, 3)),
        "grade": np.repeat(np.where((x%15<2)|(y%12<2), 220, 50)[..., None], 3, axis=2),
        "interface": np.full((80,120,3), 55, np.uint8),
        "contornos": np.full((80,120,3), 32, np.uint8),
    }
    cv2.rectangle(bases["interface"], (4, 4), (115, 20), (180,110,45), -1)
    cv2.putText(bases["interface"], "CIS", (30, 48), cv2.FONT_HERSHEY_SIMPLEX, .9, (230,230,230), 2)
    cv2.circle(bases["contornos"], (57, 40), 14, (210,180,150), 2)
    cv2.line(bases["contornos"], (8, 10), (105, 66), (245,245,245), 2)
    for nome, base in bases.items():
        ref = base.astype(np.uint8)
        m = np.zeros(ref.shape[:2], np.uint8)
        m[32:42, 52:60] = 255
        prot = np.zeros_like(m)
        prot[29:45, 51:53] = 255
        im = ref.copy()
        im[m > 0] = (240, 240, 240)
        yield nome, ref, im, m, prot


def metricas(ref, j, roi):
    err = j[roi].astype(np.float32) - ref[roi]
    mae = float(np.mean(np.abs(err)))
    mse = float(np.mean(err**2))
    # Erro de gradiente espacial, avaliado na região editável.
    def grad(a):
        g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)
        return np.hypot(cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3),cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3))
    erro_grad = float(np.mean(np.abs(grad(j)[roi] - grad(ref)[roi])))
    return dict(mae=round(mae,3), psnr_roi=round(float(10*np.log10(255**2/mse)),3) if mse else None,
                erro_gradiente=round(erro_grad,3))


def executar():
    rows = []
    for nome, ref, im, m, prot in casos():
        before = im.copy()
        motores = list(RS.MOTORES)
        # O CI não baixa pesos opcionais; indisponibilidade não é reprovação.
        if not RS.lama_presente():
            motores.remove("lama")
        t = time.perf_counter()
        with patch.object(RS, "seletor", return_value=SimpleNamespace(treinado=False)), patch.object(RS, "receita_para", return_value=None), patch.object(RS, "rostos", return_value=[]), patch.object(RS, "pesos_pessoa", return_value={}):
            with redirect_stdout(sys.stderr):
                out, rel, cand = RS.restaurar(im, m, proteger=prot, motores=motores, outras=None)
        allowed = cv2.dilate(np.where(prot > 0, 0, m).astype(np.uint8), RS.MD._ker(4)) > 0
        allowed &= prot == 0
        roi = (m > 0) & (prot == 0)
        assert np.array_equal(before, im), "entrada alterada"
        assert np.array_equal(out[~allowed], before[~allowed]), "resultado alterou área protegida"
        for motor in RS.MOTORES:
            if motor not in cand:
                rows.append(dict(caso=nome, motor=motor, estado="sem_candidato"))
                continue
            j, tipo = cand[motor]
            assert j.shape == ref.shape and j.dtype == np.uint8
            assert np.array_equal(j[~allowed], before[~allowed]), motor
            assert not tipo[~allowed].any(), motor
            rows.append(dict(caso=nome, motor=motor, estado="avaliado", **metricas(ref,j,roi),
                             escolhido=motor==rel.get("escolhido")))
        print("CENARIO", nome, "candidatos", len(cand), "segundos", round(time.perf_counter()-t,3), "consenso", rel.get("diagnostico_motores",{}).get("consenso"), file=sys.stderr)
    return rows


if __name__ == "__main__":
    rows = executar()
    summary = {k: sum(r["motor"]==k and r["estado"]=="avaliado" for r in rows) for k in RS.MOTORES}
    print("COBERTURA", json.dumps(summary), file=sys.stderr)
    print(json.dumps(dict(resultados=rows, cobertura=summary), indent=2))
