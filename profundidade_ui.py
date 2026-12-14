"""Pistas de relevo 2D em capturas de UI. Não estima distância física nem z-index."""
import numpy as np
from hierarquia_ui import _box


def _lum(a):
    return a[...,0]*.114 + a[...,1]*.587 + a[...,2]*.299


def sombra(img, caixa):
    """Compara exterior próximo e distante de uma caixa, nas quatro bordas.
    Exige fundo externo estável, sombra gradual e dois lados concordantes."""
    H,W = img.shape[:2]
    b = _box({"caixa":caixa})
    if b is None:
        return None
    x,y,X,Y = [int(round(v*n)) for v,n in zip(b,(W,H,W,H))]
    w,h = X-x,Y-y
    if min(w,h)<24:
        return None
    p = max(3,min(12,int(min(w,h)*.12)))
    if min(x,y,W-X,H-Y)<3*p:
        return None
    ax,bx = x+w//4,X-w//4
    ay,by = y+h//4,Y-h//4
    # Faixas sem cantos. Cada perfil vai da borda para fora.
    faixas = [img[y-3*p:y,ax:bx][::-1], img[Y:Y+3*p,ax:bx],
              img[ay:by,x-3*p:x][:,::-1].transpose(1,0,2),
              img[ay:by,X:X+3*p].transpose(1,0,2)]
    sinais = {}
    for lado,a in zip(("cima","baixo","esquerda","direita"),faixas):
        g = _lum(a.astype(np.float32))
        perto, meio, longe = [float(np.median(q)) for q in np.split(g,3,axis=0)]
        if float(np.std(g[2*p:])) > 9 or float(np.std(g[:p],axis=1).mean()) > 12:
            continue
        if longe-perto >= 7 and perto+2 <= meio <= longe-2 and longe-meio >= 3:
            sinais[lado] = round(longe-perto,1)
    if len(sinais)<2:
        return None
    return {"tipo":"sombra_provavel","lados":sinais,"natureza":"pista_visual_2d"}


def pistas(img, elementos):
    """Somente diagnósticos; não modifica os componentes originais."""
    saida = []
    for e in elementos:
        if e.get("ignorar") or e.get("tipo") not in ("painel","cartao","info","area","botao","campo") or not e.get("id"):
            continue
        if len(saida)>=500:
            break
        if e.get("do_site"):
            estilo = e.get("estilo_site") or {}
            sh = estilo.get("sombra")
            if isinstance(sh,str) and sh.strip() not in ("","none"):
                saida.append({"id":str(e["id"]),"tipo":"sombra_css","origem":"dom","valor":sh[:500]})
                continue
        q = sombra(img,e.get("caixa"))
        if q:
            saida.append(dict(q,id=str(e["id"]),origem="imagem"))
    return saida
