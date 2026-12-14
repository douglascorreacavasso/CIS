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
    rows=[]
    canvas=np.full((730,1064,3),247,np.uint8)
    cv2.putText(canvas,"CIS | qualidade de ampliacao 4x - referencias sinteticas",(16,30),cv2.FONT_HERSHEY_SIMPLEX,.8,(30,30,30),2,cv2.LINE_AA)
    for j,t in enumerate(("Referencia","Classico","Contornos","Somente ampliar")):
        cv2.putText(canvas,t,(16+j*262,60),cv2.FONT_HERSHEY_SIMPLEX,.55,(30,30,30),1,cv2.LINE_AA)
    for i,(nome,ref) in enumerate(refs.items()):
        for fator in (2,4):
            entrada=cv2.resize(ref,(256//fator,192//fator),interpolation=cv2.INTER_AREA)
            modos=[("bilinear",cv2.resize(entrada,(256,192),interpolation=cv2.INTER_LINEAR),{})]
            for modo in ("classico","contornos","ampliar"):
                out,info=qf.melhorar(entrada,fator,modo=modo)
                modos.append((modo,out,info))
            for modo,out,info in modos:
                d=out.astype(np.float64)-ref
                mse=float(np.mean(d*d))
                rows.append(dict(cenario=nome,fator=fator,modo=modo,mae=round(float(np.mean(np.abs(d))),6),
                                 psnr_db=round(float(10*np.log10(255**2/mse)),4) if mse else None,
                                 pixels_isolados_corrigidos=info.get("pixels_isolados_corrigidos",0)))
            if fator==4:
                top=78+i*216
                for j,a in enumerate([ref]+[v[1] for v in modos[1:]]):
                    canvas[top:top+192,16+j*262:272+j*262]=a
                vals=[r for r in rows if r["cenario"]==nome and r["fator"]==4]
                label=nome+" | MAE: "+ " / ".join(v["modo"]+" "+str(round(v["mae"],3)) for v in vals)
                cv2.putText(canvas,label,(16,top+209),cv2.FONT_HERSHEY_SIMPLEX,.48,(30,30,30),1,cv2.LINE_AA)
    assert cv2.imwrite("benchmark-qualidade-foto.png",canvas)
    print(json.dumps(rows,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
