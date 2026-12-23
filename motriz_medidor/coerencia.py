"""Additional spatial evidence for authored aligned synthetic pairs; no semantics."""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

def detectar_coerencia(x,y,base):
    if x.shape!=y.shape or x.ndim!=3 or x.shape[2]!=3:raise ValueError("RGB alinhado")
    h,w=x.shape[:2]
    def stop(s):return {"estado":"abster","motivo":s,"tiles":[],"homologado":False}
    if min(h,w)<16 or max(h,w)>512:return stop("limite_prova_16_512")
    if base.get("estado")!="medido":return stop("medidor_base_indisponivel")
    d=(y.astype(np.float32)-x.astype(np.float32))
    support=np.zeros((h,w),bool);accepted=0;ambiguous=0
    for size in (2,3,4):
        v=sliding_window_view(d,(size,size),axis=(0,1)).transpose(0,1,3,4,2)
        avg=v.mean(axis=(2,3));norm=np.linalg.norm(avg,axis=2)
        unit=avg/np.maximum(norm[:,:,None],1e-8)
        proj=(v*unit[:,:,None,None,:]).sum(axis=4)
        perp=np.linalg.norm(v-proj[:,:,:,:,None]*unit[:,:,None,None,:],axis=4)
        for a,b in zip(*np.nonzero((norm>=3.0)&(proj.min(axis=(2,3))>=1.25)&(perp.max(axis=(2,3))<=1.85))):
            if a<2 or b<2 or a+size+2>h or b+size+2>w:
                ambiguous+=1;continue
            ring=np.ones((size+4,size+4),bool);ring[2:size+2,2:size+2]=False
            q=d[a-2:a+size+2,b-2:b+size+2][ring]
            if np.abs(q.mean(axis=0)).max()>.75 or float(np.sqrt((q*q).mean()))>1.2:
                ambiguous+=1;continue
            support[a:a+size,b:b+size]=True;accepted+=1
    if support.mean()>.12:return stop("suporte_difuso_ambiguo")
    out=[]
    for tile in base["tiles"]:
        b,a,ww,hh=tile["caixa_px"];n=int(support[a:a+hh,b:b+ww].sum())
        old=bool(tile["alerta"]);add=bool(n and not old)
        out.append({"caixa_px":tile["caixa_px"],"alerta_previo":old,"alerta_coerente":add,"alerta":old or add,
                    "support_pixels":n,"estado":"alerta_previo" if old else ("revisar_coerencia" if add else "abster_sem_suporte")})
    return {"estado":"medido","natureza":"evidencia_espacial_nao_semantica","homologado":False,"tiles":out,"janela_aceita":accepted,"janela_contexto_rejeitado":ambiguous,"support_pixels":int(support.sum()),"alertas_adicionais":sum(t["alerta_coerente"] for t in out)}
