import numpy as np


def _medir(x,y):
    dif=np.abs(x-y)
    mapa=dif.max(axis=2)
    h,w=mapa.shape
    # Grade normalizada, com regiões disjuntas inclusive em dimensões ímpares.
    linhas=min(8,h); colunas=min(8,w)
    regioes=[]
    for iy in range(linhas):
        y0,y1=iy*h//linhas,(iy+1)*h//linhas
        for ix in range(colunas):
            x0,x1=ix*w//colunas,(ix+1)*w//colunas
            r=mapa[y0:y1,x0:x1]
            regioes.append({"caixa_px":[x0,y0,x1-x0,y1-y0],
                "mae_rgb_0_255":round(float(dif[y0:y1,x0:x1].mean()),4),
                "pixels_desvio_maior_que_20_pct":round(float((r>20).mean()*100),4),
                "pixels_desvio_maior_que_20":int((r>20).sum())})
    regioes.sort(key=lambda r:(-r["pixels_desvio_maior_que_20"],-r["mae_rgb_0_255"],r["caixa_px"][1],r["caixa_px"][0]))
    dados={"largura":int(w),"altura":int(h),
            "mae_rgb_0_255":round(float(dif.mean()),4),
            "mae_por_canal_rgb_0_255":[round(float(v),4) for v in dif.mean(axis=(0,1))],
            "pixels_diferentes_pct":round(float((mapa>0).mean()*100),4),
            "pixels_desvio_maior_que_20_pct":round(float((mapa>20).mean()*100),4),
            "grade":[linhas,colunas],"regioes":regioes,
            "natureza":"comparacao_pixel_a_pixel_sem_limiar_de_aprovacao"}
    return dados,mapa

def ciede2000(lab1, lab2):
    """CIEDE2000 vetorizado (Sharma et al. 2005). Entradas (...,3) em Lab real."""
    L1, a1, b1 = lab1[..., 0], lab1[..., 1], lab1[..., 2]
    L2, a2, b2 = lab2[..., 0], lab2[..., 1], lab2[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25.0 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp = L2 - L1
    dCp = C2p - C1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh) / 2)
    Lpm = (L1 + L2) / 2
    Cpm = (C1p + C2p) / 2
    hs = h1p + h2p
    hpm = np.where(np.abs(h1p - h2p) > 180, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2), hs / 2)
    hpm = np.where(C1p * C2p == 0, hs, hpm)
    T = (1 - 0.17 * np.cos(np.radians(hpm - 30)) + 0.24 * np.cos(np.radians(2 * hpm))
         + 0.32 * np.cos(np.radians(3 * hpm + 6)) - 0.20 * np.cos(np.radians(4 * hpm - 63)))
    dtheta = 30 * np.exp(-((hpm - 275) / 25) ** 2)
    Rc = 2 * np.sqrt(Cpm ** 7 / (Cpm ** 7 + 25.0 ** 7))
    Sl = 1 + 0.015 * (Lpm - 50) ** 2 / np.sqrt(20 + (Lpm - 50) ** 2)
    Sc = 1 + 0.045 * Cpm
    Sh = 1 + 0.015 * Cpm * T
    Rt = -np.sin(np.radians(2 * dtheta)) * Rc
    return np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))

def _dice(s1, s2):
    """Sørensen-Dice sobre pares de letras (sem espaços, minúsculas)."""
    s1, s2 = "".join(s1.lower().split()), "".join(s2.lower().split())
    if not s1 and not s2:
        return 1.0
    if len(s1) < 2 or len(s2) < 2:
        return 1.0 if s1 == s2 else 0.0
    from collections import Counter
    p1, p2 = Counter(s1[i:i + 2] for i in range(len(s1) - 1)), Counter(s2[i:i + 2] for i in range(len(s2) - 1))
    return 2.0 * sum((p1 & p2).values()) / (sum(p1.values()) + sum(p2.values()))
