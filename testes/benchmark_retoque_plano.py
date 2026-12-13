"""Bancada visual reproduzível: imagens sintéticas próprias, sem fotografias de terceiros."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import retoque_marca as rt

def main():
    y,x=np.mgrid[:80,:112]
    refs={
        "Gradiente":np.stack([40+x,50+y,30+x+y],axis=-1).astype(np.uint8),
        "Iluminacao diagonal":np.stack([40+x+y,50+x,70+y],axis=-1).astype(np.uint8),
        "Textura (recusa)":np.repeat(np.where((x+y)%12<6,200,45)[...,None],3,axis=2).astype(np.uint8),
    }
    m=np.zeros((80,112),bool);m[29:43,46:60]=True
    canvas=np.full((690,960,3),247,np.uint8)
    cv2.putText(canvas,"CIS | teste sintetico de retoque localizado",(20,32),cv2.FONT_HERSHEY_SIMPLEX,.8,(30,30,30),2,cv2.LINE_AA)
    titulos=["Referencia","Entrada com defeito","Telea (existente)","Plano (novo)"]
    for i,t in enumerate(titulos):
        cv2.putText(canvas,t,(20+i*235,67),cv2.FONT_HERSHEY_SIMPLEX,.48,(30,30,30),1,cv2.LINE_AA)
    rows=[]
    for i,(nome,ref) in enumerate(refs.items()):
        im=ref.copy();im[m]=225
        velho,_=rt.retocar(im,m,"entorno")
        novo,info=rt.retocar(im,m,"plano")
        mae=lambda a:round(float(np.abs(a[m].astype(float)-ref[m]).mean()),4)
        rows.append(dict(cenario=nome,mae_entrada=mae(im),mae_telea=mae(velho),mae_plano=mae(novo),**info))
        top=90+i*196
        for j,a in enumerate((ref,im,velho,novo)):
            canvas[top:top+160,20+j*235:244+j*235]=cv2.resize(a,(224,160),interpolation=cv2.INTER_NEAREST)
        label=f"{nome} | MAE entrada {mae(im):.2f} | Telea {mae(velho):.2f} | Plano {mae(novo):.2f}"
        cv2.putText(canvas,label,(20,top+181),cv2.FONT_HERSHEY_SIMPLEX,.49,(40,40,40),1,cv2.LINE_AA)
    assert cv2.imwrite("benchmark-retoque-plano.png",canvas)
    print(json.dumps(rows,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
