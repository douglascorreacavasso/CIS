"""CIS candidate: conservative white semitransparent repeated-overlay inverse.
Input: observed RGB/BGR uint8 image and coarse user brush only. No clean reference.
Only for user-owned markings. New mode experimental, never automatic promotion."""
import cv2,numpy as np

def white_evidence(img):
    f=img.astype(np.float32)
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))
    bg=cv2.morphologyEx(f,cv2.MORPH_OPEN,k)
    a=np.median((f-bg)/np.maximum(255-bg,24),axis=2)
    return np.clip(a,0,0.98).astype(np.float32)

def _crop(a,x,y,h,w):
    out=np.zeros((h,w),np.float32); v=np.zeros_like(out)
    x0,y0=max(0,x),max(0,y);x1,y1=min(a.shape[1],x+w),min(a.shape[0],y+h)
    if x1>x0 and y1>y0:
        out[y0-y:y1-y,x0-x:x1-x]=a[y0:y1,x0:x1];v[y0-y:y1-y,x0-x:x1-x]=1
    return out,v

def _stamp(dest, patch,x,y):
    h,w=patch.shape;x0,y0=max(0,x),max(0,y);x1,y1=min(dest.shape[1],x+w),min(dest.shape[0],y+h)
    if x1>x0 and y1>y0:
        dest[y0:y1,x0:x1]=np.maximum(dest[y0:y1,x0:x1],patch[y0-y:y1-y,x0-x:x1-x])

def _rotate(a,ang):
    h,w=a.shape;M=cv2.getRotationMatrix2D(((w-1)/2,(h-1)/2),ang,1)
    return cv2.warpAffine(a,M,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)

def inverse_white(img,alpha,protect=None):
    """Exact physical inverse for transparent samples if alpha is known; estimates otherwise."""
    A=np.asarray(alpha,dtype=np.float32).copy()
    if A.shape!=img.shape[:2] or not np.isfinite(A).all():raise ValueError('invalid alpha')
    A=np.clip(A,0,1)
    if protect is not None:A[protect>0]=0
    mask=A>=.017
    f=img.astype(np.float32)
    opaque=mask & (A>=.92)
    J=f.copy()
    trans=mask & ~opaque
    J[trans]=np.clip((f[trans]-255*A[trans,None])/np.maximum(1-A[trans,None],.08),0,255)
    out=np.rint(J).astype(np.uint8)
    if opaque.any():out=cv2.inpaint(out,(opaque.astype(np.uint8)*255),3,cv2.INPAINT_TELEA)
    out[~mask]=img[~mask]
    return out, mask,opaque

def estimate(img,brush,protect=None):
    H,W=img.shape[:2]; E=white_evidence(img)
    if protect is not None:E[protect>0]=0
    yy,xx=np.where(brush>0)
    if not len(xx):return np.zeros((H,W),np.float32),dict(copies=0,reason='empty_brush')
    x0,x1=int(xx.min()),int(xx.max())+1;y0,y1=int(yy.min()),int(yy.max())+1
    s=E[y0:y1,x0:x1].copy(); h,w=s.shape
    if min(h,w)<8 or max(h,w)>max(H,W):return np.zeros_like(E),dict(copies=0,reason='seed_geometry')
    # Soft normalized white residual. Keep only strong seed pixels; no shape/font input.
    peak=float(np.percentile(s,96)); threshold=max(.04,peak*.28)
    T=np.where(s>=threshold,s,0).astype(np.float32)
    if peak<.075 or np.count_nonzero(T)<25 or np.count_nonzero(T)>T.size*.66:return np.zeros_like(E),dict(copies=0,reason='no_seed_support')
    # Full-window template at all locations, partial copies allowed using visible-energy normalization.
    py,px=h-1,w-1
    P=cv2.copyMakeBorder(E,py,py,px,px,cv2.BORDER_CONSTANT,value=0)
    V=cv2.copyMakeBorder(np.ones_like(E),py,py,px,px,cv2.BORDER_CONSTANT,value=0)
    P2=P*P; points=[]
    for ang in (0,-15,15,-30,30,-45,45):
        Q=_rotate(T,ang)
        if np.count_nonzero(Q)<25:continue
        Q2=Q*Q; Qmask=cv2.dilate((Q>threshold*.65).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32)
        n=cv2.matchTemplate(P,Q,cv2.TM_CCORR)
        ep=cv2.matchTemplate(P2,Qmask,cv2.TM_CCORR)
        eq=cv2.matchTemplate(V,Q2,cv2.TM_CCORR)
        full=float(Q2.sum());score=n/np.sqrt(np.maximum(ep*eq,1e-8))
        score[(eq<.35*full)|(ep<1e-5)]=0
        for _ in range(30):
            _,m,_,loc=cv2.minMaxLoc(score)
            if m<.69:break
            x,y=loc[0]-px,loc[1]-py
            points.append((float(m),x,y,ang,float(eq[loc[1],loc[0]]/max(full,1e-6))))
            sx=max(4,w//3);sy=max(4,h//3)
            score[max(0,loc[1]-sy):loc[1]+sy+1,max(0,loc[0]-sx):loc[0]+sx+1]=0
    points.sort(reverse=True); kept=[]
    for p in points:
        _,x,y,a,v=p
        if any(abs(x-k[1])<w*.45 and abs(y-k[2])<h*.50 for k in kept):continue
        kept.append(p)
        if len(kept)>=24:break
    # Require a verified seed and several independently visible matches, not a single white feature.
    if not any(abs(x-x0)<w*.25 and abs(y-y0)<h*.25 and v>.80 for _,x,y,_,v in kept) or sum(v>.70 for *_,v in kept)<3:
        return np.zeros_like(E),dict(copies=0,reason='insufficient_repetition')
    patches=[]
    for sc,x,y,ang,v in kept:
        if v<.70:continue
        z,m=_crop(E,x,y,h,w);zr=_rotate(z,-ang);mr=_rotate(m,-ang)
        patches.append(np.where(mr>.95,zr,np.nan))
    with np.errstate(invalid='ignore'):
        med=np.nan_to_num(np.nanmedian(np.stack(patches),axis=0))
    # Consensus shape is constrained to seed support, suppress unrelated natural edges.
    support=(med>=max(.022,peak*.14)) & (cv2.dilate((T>0).astype(np.uint8),np.ones((3,3),np.uint8))>0)
    med=np.where(support,med,0).astype(np.float32)
    if np.count_nonzero(med)<25:return np.zeros_like(E),dict(copies=0,reason='no_consensus')
    A=np.zeros_like(E)
    for sc,x,y,ang,v in kept:
        Q=_rotate(med,ang);z,m=_crop(E,x,y,h,w)
        valid=(Q>.06)&(m>.5)
        # Fit per-copy opacity to observed local evidence, clipped to avoid unstable extrapolation.
        ratios=z[valid]/np.maximum(Q[valid],.03)
        k=float(np.clip(np.median(ratios),.55,1.45)) if ratios.size>=12 else 1.0
        a=np.clip(Q*k,0,.97);a[(Q<.018)|(z<.015)]=0
        _stamp(A,a,x,y)
    if protect is not None:A[protect>0]=0
    return A,dict(copies=len(kept),reason='accepted_repetition',min_score=min(p[0] for p in kept))

def limpar(img,brush,protect=None):
    a,info=estimate(img,brush,protect)
    out,m,opaque=inverse_white(img,a,protect)
    return out,dict(info,mask=m,alpha=a,opaque=int(opaque.sum()))
