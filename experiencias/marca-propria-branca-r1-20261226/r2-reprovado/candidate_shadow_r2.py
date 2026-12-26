"""R2 independent conservative shadow/saturation follow-up, on user-owned fixtures only."""
import cv2,numpy as np
import candidate_white as R1

def nconv_background(img, excluded,sigma=4):
    V=(~excluded).astype(np.float32)
    den=cv2.GaussianBlur(V,(0,0),sigma)
    num=cv2.GaussianBlur(img.astype(np.float32)*V[...,None],(0,0),sigma)
    return num/np.maximum(den[...,None],1e-4),den

def limpar(img,brush,protect=None):
    A,inf=R1.estimate(img,brush,protect)
    J,M,O=R1.inverse_white(img,A,protect)
    if not M.any():return J,dict(inf,mask=M,alpha=A,saturation=0,shadow_px=0,shadow_conf=0.)
    f=img.astype(np.float32);H,W=M.shape
    P=np.zeros_like(M) if protect is None else protect>0
    # A high white saturation is an ill-conditioned inverse, not proof of actual hidden pixels.
    # Use an explicitly estimated narrow fill only when native signal is nearly white AND surrounding color is darker.
    B,den=nconv_background(img,cv2.dilate(M.astype(np.uint8),np.ones((9,9),np.uint8))>0)
    sat=(A>=.58)&(img.min(2)>=245)&(B.mean(2)<205)&(den>.05)&~P
    if sat.any():
        J=cv2.inpaint(J,(sat.astype(np.uint8)*255),3,cv2.INPAINT_TELEA);M=M|sat
    # Shadow is a separate dark layer. Fit shift/blur & opacity using only pixels outside white glyphs.
    # Require repeated structured dark evidence; independent negative controls should abstain.
    ring=cv2.dilate(M.astype(np.uint8),np.ones((13,13),np.uint8))>0
    bg,den=nconv_background(img,ring,5.5)
    R=np.median((bg-f)/np.maximum(bg,30),axis=2)
    valid=ring & ~M & (den>.10) & (bg.mean(2)>40) & ~P
    best=None
    for dx in (-4,-2,0,2,4):
      for dy in (-4,-2,0,2,4):
        if dx==0 and dy==0:continue
        for sig in (.9,1.6):
          Q=cv2.warpAffine(cv2.GaussianBlur(A,(0,0),sig),np.float32([[1,0,dx],[0,1,dy]]),(W,H))
          s=valid & (Q>.035)
          if s.sum()<160:continue
          X=Q[s];Y=R[s]
          xx=X-X.mean();yy=Y-Y.mean()
          corr=float((xx*yy).sum()/np.sqrt(max((xx*xx).sum()*(yy*yy).sum(),1e-8)))
          k=float(np.median(np.clip(Y,-.6,.6)/np.maximum(X,.035)))
          prev=float(np.median(np.abs(Y)));after=float(np.median(np.abs(Y-k*X)))
          if not (.09<=k<=.55 and corr>=.43 and after<=.82*prev):continue
          score=corr*(prev-after)
          if best is None or score>best[0]:best=(score,Q,k,corr)
    shadow=np.zeros_like(M);conf=0.
    if best is not None:
      _,Q,k,conf=best
      S=np.clip(Q*k,0,.45);shadow=(S>=.024)&~P
      # For exposed shadow, require direct sign evidence; under white glyphs keep only well-conditioned inverse.
      shadow&=((M&(A<.82))|(~M&valid&(R>0.012)))
      restored=np.rint(np.clip(J.astype(np.float32)/np.maximum(1-S[...,None],.55),0,255)).astype(np.uint8)
      J[shadow]=restored[shadow];M|=shadow
    J[~M]=img[~M];J[P]=img[P]
    return J,dict(inf,mask=M,alpha=A,saturation=int(sat.sum()),shadow_px=int(shadow.sum()),shadow_conf=float(conf))
