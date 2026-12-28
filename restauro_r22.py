# -*- coding: utf-8 -*-
"""R22: deterministic masked damage restoration, own/authorized local material only."""
import cv2,numpy as np,math,hashlib
METHODS=('r22_harmonico','r22_curvatura','r22_quadratico')
def valid(im,mask,protect=None):
 if im.dtype!=np.uint8 or im.ndim!=3 or im.shape[2]!=3:raise ValueError('RGB/BGR 8-bit obrigatório')
 if mask.shape!=im.shape[:2] or (protect is not None and protect.shape!=mask.shape):raise ValueError('máscara incompatível')
 if im.shape[0]*im.shape[1]>16_000_000:raise ValueError('limite 16 MP')
 m=mask>0
 if protect is not None:m &= ~(protect>0)
 if not m.any():raise ValueError('sem área marcada não protegida')
 if int(m.sum())>25000 or m.mean()>.15:raise ValueError('área muito extensa para restauração R22')
 # all masked components must be bounded with known pixels around
 y,x=np.nonzero(m);h,w=m.shape
 if min(x)<3 or min(y)<3 or max(x)>=w-3 or max(y)>=h-3:raise ValueError('máscara junto à borda: entorno insuficiente')
 x0=max(0,int(x.min())-16);x1=min(w,int(x.max())+17);y0=max(0,int(y.min())-16);y1=min(h,int(y.max())+17)
 if (x1-x0)*(y1-y0)>512*512:raise ValueError('região muito extensa: trabalhe por seleção menor')
 return m,(y0,y1,x0,x1)
def _pde(src,mask,curvature):
 x=cv2.inpaint(src,(mask.astype(np.uint8)*255),3,cv2.INPAINT_TELEA).astype(np.float32)
 orig=src.astype(np.float32);x[~mask]=orig[~mask]
 limit=850 if curvature else 600;step=.02 if curvature else .23
 residual=0.;k=0
 for k in range(limit):
  lap=cv2.Laplacian(x,cv2.CV_32F,ksize=1,borderType=cv2.BORDER_REFLECT_101)
  update=(-step*cv2.Laplacian(lap,cv2.CV_32F,ksize=1,borderType=cv2.BORDER_REFLECT_101)) if curvature else step*lap
  residual=float(np.max(np.abs(update[mask])))
  if not math.isfinite(residual):raise ValueError('solução instável')
  x[mask]+=update[mask]
  if residual<.035:break
 vals=x[mask]
 if np.min(vals)<-16 or np.max(vals)>271:raise ValueError('extrapolação excessiva')
 return np.clip(np.rint(x),0,255).astype(np.uint8),{'iterations':k+1,'max_step':residual,'converged':residual<.035}
def _quadratic(src,mask):
 yy,xx=np.indices(mask.shape,dtype=np.float64);s=max(mask.shape);xx=(xx-xx.mean())/s;yy=(yy-yy.mean())/s
 basis=np.stack((np.ones_like(xx),xx,yy,xx*xx,xx*yy,yy*yy),axis=-1)
 ring=cv2.dilate(mask.astype(np.uint8),np.ones((23,23),np.uint8))>0;ring &= ~mask
 X=basis[ring];Y=src[ring].astype(np.float64)
 if len(X)<30 or np.linalg.cond(X)>1e5:raise ValueError('entorno mal condicionado')
 # fit only observed pixels; robust Huber on RGB vector residual.
 w=np.ones(len(X));coef=None
 for _ in range(6):
  root=np.sqrt(w)[:,None];coef=np.linalg.lstsq(X*root,Y*root,rcond=None)[0];res=np.sqrt(np.mean((X@coef-Y)**2,axis=1));sigma=max(1.0,1.4826*np.median(np.abs(res-np.median(res))));w=np.minimum(1,2.5*sigma/np.maximum(res,1e-6))
 err=float(np.sqrt(np.mean((X@coef-Y)**2)));pred=basis[mask]@coef
 if err>10 or np.max(pred)>271 or np.min(pred)<-16:raise ValueError('superfície incompatível (textura/borda); tente outro método')
 out=src.copy();out[mask]=np.clip(np.rint(pred),0,255).astype(np.uint8)
 return out,{'ring_rmse':err,'sample_count':len(X),'iterations':6,'model':'quadratic Huber'}
def restore(im,mask,method,protect=None):
 if method not in METHODS:raise ValueError('método inválido')
 m,(y0,y1,x0,x1)=valid(im,mask,protect);roi=im[y0:y1,x0:x1].copy();mm=m[y0:y1,x0:x1]
 out,diag=_quadratic(roi,mm) if method==METHODS[2] else _pde(roi,mm,method==METHODS[1])
 result=im.copy();result[y0:y1,x0:x1][mm]=out[mm]
 if not np.array_equal(result[~m],im[~m]):raise RuntimeError('alteração fora da máscara')
 # Context metric only measures discontinuity, NOT reconstruction quality.
 ring=(cv2.dilate(mm.astype(np.uint8),np.ones((3,3),np.uint8))>0)&~mm
 dx=cv2.Laplacian(result[y0:y1,x0:x1].astype(np.float32),cv2.CV_32F,ksize=1)
 diag.update({'method':method,'pixels':int(m.sum()),'outside_mae':0.0,'boundary_laplacian_mae':float(np.abs(dx[ring]).mean()),'estimate_only':True,'not_ground_truth':True})
 return result,diag,m


