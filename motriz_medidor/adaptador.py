"""Opt-in CIS adapter. No image capture, OCR, resize or automatic acceptance."""
import numpy as np
from .motor import executar

# Pre-registered thresholds for local candidate alerts (not perceptual standards).
DELTA_E_MAX=4.0
DELTA_E_MEAN=.35
MAX_TILES=256

def _boundaries(n,tile):
    if n<16:return []
    b=list(range(0,n,tile))+[n]
    if len(b)>2 and b[-1]-b[-2]<16:
        # Rebalance last two rather than creating unsupported <16 px tile.
        b[-2]=(b[-3]+b[-1])//2
    return b

def detectar(x,y):
    """Image pair uint8/int16 RGB from CIS _ler. Same viewport. Baseline kept."""
    if x.shape!=y.shape or x.ndim!=3 or x.shape[2]!=3:raise ValueError("RGB alinhado")
    h,w=x.shape[:2]
    if min(h,w)<16 or max(h,w)>2048:
        return {"estado":"abster","motivo":"limites de dimensao 16..2048 px","homologado":False}
    tile=32
    while tile<128 and int(np.ceil(h/tile))*int(np.ceil(w/tile))>MAX_TILES:tile*=2
    xb,yb=_boundaries(w,tile),_boundaries(h,tile)
    if (len(xb)-1)*(len(yb)-1)>MAX_TILES or max(np.diff(xb))>128 or max(np.diff(yb))>128:
        return {"estado":"abster","motivo":"limite de tiles","homologado":False}
    tiles=[]
    for j in range(len(yb)-1):
        for i in range(len(xb)-1):
            x0,x1=xb[i],xb[i+1];y0,y1=yb[j],yb[j+1]
            a=x[y0:y1,x0:x1];b=y[y0:y1,x0:x1]
            # Baseline is identical >20 rule on same tile, not a tuned baseline.
            baseline=bool((np.abs(a.astype(np.int16)-b.astype(np.int16)).max(axis=2)>20).any())
            result=executar({"original":a,"reconstruida":b})
            if "erro" in result:return {"estado":"abster","motivo":result["erro"],"homologado":False}
            added=bool(result["delta_e_max"]>=DELTA_E_MAX and result["delta_e_media"]>=DELTA_E_MEAN)
            tiles.append({"caixa_px":[x0,y0,x1-x0,y1-y0],"alerta_rgb":baseline,
                          "alerta_perceptual":added,"alerta":baseline or added,
                          "delta_e_media":result["delta_e_media"],"delta_e_max":result["delta_e_max"],
                          "mae":result["mae"],"sharpness_original":result["sharpness_original"],
                          "sharpness_reconstruida":result["sharpness_reconstruida"]})
    return {"estado":"medido","motor":"Medidor de imagem CPU 0.1.1","escopo":"comparacao de cor em capturas alinhadas, nao OCR",
            "tile_nominal_px":tile,"limiares":{"delta_e_max":DELTA_E_MAX,"delta_e_media":DELTA_E_MEAN},
            "tiles":tiles,"total_alertas_rgb":sum(r["alerta_rgb"] for r in tiles),
            "total_alertas":sum(r["alerta"] for r in tiles),"homologado":False}

