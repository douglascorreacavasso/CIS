"""Bancada de ampliação com referências sintéticas conhecidas, sem marcas."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import qualidade_foto as qf


def main():
    y,x=np.mgrid[:192,:256]
    borda=np.where(x<125,60,np.where(x<129,90,190))
    textura=120+45*np.sin(x/4.0)+30*np.cos(y/6.0)+20*np.sin((x+y)/2.5)
    pontos=np.full((192,256),25,np.uint8)
    for cy,cx in ((32,48),(88,124),(140,204)):
        pontos[cy:cy+4,cx:cx+4]=230
    refs={nome:np.repeat(np.rint(np.clip(a,0,255)).astype(np.uint8)[...,None],3,axis=2)
          for nome,a in (("Bordas",borda),("Textura",textura),("Brilhos",pontos))}
    refs["Bordas coloridas"]=np.stack((borda,250-borda,np.where(x<125,190,np.where(x<129,120,45))),axis=-1).astype(np.uint8)
    misto=refs["Textura"].copy()
    misto[:,:128]=refs["Bordas coloridas"][:,:128]
    misto[32:36,48:52]=230
    misto[136:140,204:208]=245
    refs["Misto"]=misto
    rows=[]
    canvas=np.full((78+len(refs)*236+12,1326,3),247,np.uint8)
    cv2.putText(canvas,"CIS | qualidade de ampliacao 4x - referencias sinteticas",(16,30),cv2.FONT_HERSHEY_SIMPLEX,.8,(30,30,30),2,cv2.LINE_AA)
    for j,t in enumerate(("Referencia","Classico","Contornos","Somente ampliar","Combinado")):
        cv2.putText(canvas,t,(16+j*262,60),cv2.FONT_HERSHEY_SIMPLEX,.55,(30,30,30),1,cv2.LINE_AA)
    for i,(nome,ref) in enumerate(refs.items()):
        # Máscara de regiões de contraste baseada na referência conhecida.
        # O benchmark não usa esta referência durante o processamento.
        k=np.ones((3,3),np.uint8)
        grad=(cv2.dilate(ref,k).astype(np.int16)-cv2.erode(ref,k)).max(2)
        critico=cv2.dilate((grad>=24).astype(np.uint8),np.ones((9,9),np.uint8))>0
        for fator in (2,4):
            entrada=cv2.resize(ref,(256//fator,192//fator),interpolation=cv2.INTER_AREA)
            modos=[("bilinear",cv2.resize(entrada,(256,192),interpolation=cv2.INTER_LINEAR),{})]
            for modo in ("classico","contornos","ampliar","ampliar_contornos"):
                out,info=qf.melhorar(entrada,fator,modo=modo)
                modos.append((modo,out,info))
            for modo,out,info in modos:
                d=out.astype(np.float64)-ref
                mse=float(np.mean(d*d))
                erro=np.abs(d).mean(2)
                blocos=erro.reshape(12,16,16,16).mean(axis=(1,3))
                rows.append(dict(cenario=nome,fator=fator,modo=modo,mae=round(float(erro.mean()),6),
                                 mae_pior_bloco_16=round(float(blocos.max()),6),
                                 p95_erro_pixel=round(float(np.percentile(erro,95)),6),
                                 mae_regioes_criticas=round(float(erro[critico].mean()),6) if critico.any() else None,
                                 pixels_regioes_criticas=int(critico.sum()),
                                 psnr_db=round(float(10*np.log10(255**2/mse)),4) if mse else None,
                                 pixels_isolados_corrigidos=info.get("pixels_isolados_corrigidos",0)))
            if fator==4:
                top=78+i*236
                for j,a in enumerate([ref]+[v[1] for v in modos[1:]]):
                    canvas[top:top+192,16+j*262:272+j*262]=a
                vals=[r for r in rows if r["cenario"]==nome and r["fator"]==4]
                label=nome+" | MAE: "+ " / ".join(v["modo"]+" "+str(round(v["mae"],3)) for v in vals)
                cv2.putText(canvas,label,(16,top+209),cv2.FONT_HERSHEY_SIMPLEX,.48,(30,30,30),1,cv2.LINE_AA)
                label2="Pior bloco 16 x 16: "+ " / ".join(v["modo"]+" "+str(round(v["mae_pior_bloco_16"],3)) for v in vals)
                cv2.putText(canvas,label2,(16,top+227),cv2.FONT_HERSHEY_SIMPLEX,.48,(30,30,30),1,cv2.LINE_AA)
    assert cv2.imwrite("benchmark-qualidade-foto.png",canvas)
    print(json.dumps(rows,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
