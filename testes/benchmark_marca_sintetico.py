"""Comparativo sintético, sem imagens de terceiros nem dependência do CIS."""
import cv2
import numpy as np
import json
import time


def casos():
    h, w = 180, 300
    y, x = np.mgrid[:h, :w]
    rng = np.random.default_rng(20261212)
    backgrounds = {
        'gradiente': np.stack([35+x*.55, 40+y*.75, 50+x*.3+y*.25], -1),
        'textura': rng.normal(125, 25, (h,w,3)),
        'grade': np.repeat(np.where((x%26<3)|(y%26<3), 220, 45)[...,None],3,axis=2),
        'interface': np.full((h,w,3), 55.),
    }
    cv2.rectangle(backgrounds['interface'], (10,10), (289,55), (180,110,45), -1)
    cv2.rectangle(backgrounds['interface'], (20,70), (280,160), (85,90,100), -1)
    cv2.putText(backgrounds['interface'], 'CIS UI', (50,115), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (240,240,240), 2)
    for nome, a in backgrounds.items():
        ref = np.clip(a,0,255).astype(np.uint8)
        mask = np.zeros((h,w),np.uint8)
        cv2.putText(mask,'TESTE',(38,113),cv2.FONT_HERSHEY_SIMPLEX,1.5,255,3,cv2.LINE_8)
        for opacity in (.25,.65,1.):
            im=ref.copy()
            sel=mask>0
            im[sel]=np.rint(ref[sel]*(1-opacity)+255*opacity).astype(np.uint8)
            yield nome, opacity, ref, im, mask


def executar():
    rows=[]
    for nome,opacity,ref,im,mask in casos():
        sel=mask>0
        before=im.copy()
        for motor,flag in [('telea',cv2.INPAINT_TELEA),('ns',cv2.INPAINT_NS)]:
            t=time.perf_counter()
            out=cv2.inpaint(im,mask,4,flag)
            ms=(time.perf_counter()-t)*1000
            assert out.shape==ref.shape and out.dtype==np.uint8
            assert np.array_equal(im,before), 'entrada modificada'
            assert np.array_equal(out[~sel],ref[~sel]), 'alterou fora da máscara'
            err=out[sel].astype(float)-ref[sel]
            mse=float(np.mean(err**2))
            rows.append(dict(caso=nome,opacidade=opacity,motor=motor,mae=round(float(np.mean(abs(err))),3),psnr_roi=round(10*np.log10(255**2/max(mse,1e-12)),3),ms=round(ms,3)))
    return rows


if __name__=='__main__':
    rows=executar()
    print(json.dumps(dict(opencv=cv2.__version__,numpy=np.__version__,resultados=rows),indent=2))
