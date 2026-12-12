# -*- coding: utf-8 -*-
"""(12/11, Douglas) Onde o CIS faz as contas pesadas: placa de vídeo (CUDA) ou processador/RAM.

Preferência (Configurações → "Processar com"): "cuda" (padrão: usa a placa de vídeo NVIDIA se existir; se não existir
ou der erro, cai sozinho para o processador) ou "cpu" (sempre o processador, deixa a placa livre).
Guardado em config/dispositivo.json. Quem usa: LaMa (marca d'água), e o que mais vier com torch / OpenCV-DNN.
"""
import json
import os

RAIZ = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(RAIZ, "config", "dispositivo.json")
_INFO = None


def preferencia():
    try:
        p = json.load(open(ARQ, encoding="utf-8")).get("preferencia", "cuda")
    except Exception:
        p = "cuda"
    return p if p in ("cuda", "cpu") else "cuda"


def definir(pref):
    global _INFO
    pref = pref if pref in ("cuda", "cpu") else "cuda"
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    with open(ARQ, "w", encoding="utf-8") as fh:
        json.dump(dict(preferencia=pref), fh)
    _INFO = None
    return info()


def _cuda():
    """(tem_cuda, nome, memória GB) sem quebrar se o torch não estiver instalado."""
    try:
        import torch
        if torch.cuda.is_available():
            p = torch.cuda.get_device_properties(0)
            return True, p.name, round(p.total_memory / 2 ** 30, 1)
    except Exception:
        pass
    return False, None, None


def info():
    global _INFO
    if _INFO is None:
        tem, nome, mem = _cuda()
        cv_cuda = 0
        try:
            import cv2
            cv_cuda = cv2.cuda.getCudaEnabledDeviceCount()
        except Exception:
            pass
        pref = preferencia()
        _INFO = dict(preferencia=pref, cuda_disponivel=tem, placa=nome, memoria_gb=mem, opencv_cuda=bool(cv_cuda),
                     usando="cuda" if (pref == "cuda" and tem) else "cpu", nucleos=os.cpu_count())
    return dict(_INFO)


def torch_device():
    """'cuda' ou 'cpu' conforme a preferência e o que existe. No processador usa todos os núcleos."""
    d = info()["usando"]
    if d == "cpu":
        try:
            import torch
            torch.set_num_threads(max(1, (os.cpu_count() or 2) - 1))
        except Exception:
            pass
    return d


def preparar_dnn(net):
    """OpenCV-DNN: liga CUDA quando dá (OpenCV compilado com CUDA); senão fica no processador."""
    try:
        import cv2
        if info()["usando"] == "cuda" and info()["opencv_cuda"]:
            net.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
            net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
    except Exception:
        pass
    return net
