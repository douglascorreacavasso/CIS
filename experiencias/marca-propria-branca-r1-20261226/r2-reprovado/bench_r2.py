from pathlib import Path
import numpy as np,cv2,json,time
from bench import scene,text_mask,stamp,metrics,H,W,holdfonts
import candidate_white as R1,candidate_shadow_r2 as R2
ROOT=Path(__file__).resolve().parent
cv2.setNumThreads(1)
def fixture(seed,i,ctrl=False):
    kind=['gradient','fractal','interface','wood','lines','highcontrast'][i%6]
    f,P=scene(seed,kind);pos=[(122,25),(7,105),(127,112),(240,180),(-36,212),(W-43,57),(150,H-17)]
    angle=[-19,7,24,-31,14,27][i%6];opacity=[.72,.89,.98,.83,.95,.78][i%6]
    font=holdfonts[(i+1)%len(holdfonts)];size=[26,29,34,25][i%4];A=np.zeros((H,W),np.float32);edge=np.zeros_like(A);brush=np.zeros((H,W),np.uint8)
    for j,(x,y) in enumerate(pos):
      x+=((seed+j*7)%5)-2;y+=((seed+j*3)%5)-2
      a=text_mask(font,size,angle+(12 if j==2 and i%3==2 else 0))*opacity
      if j==0:hh,ww=a.shape;brush[max(0,y-3):min(H,y+hh+3),max(0,x-3):min(W,x+ww+3)]=255
      if not ctrl:
       stamp(A,a,x,y)
       if j>=4:stamp(edge,a,x,y)
    A[P>0]=0;edge[P>0]=0
    has_shadow=(i%3!=0) and not ctrl
    S=np.zeros_like(A)
    if has_shadow:
      dx,dy=[(-2,3),(3,-2),(4,1),(-3,-2)][i%4];sigma=[.7,1.3,1.8][i%3];strength=[.20,.36,.48,.29][i%4]
      S=cv2.warpAffine(cv2.GaussianBlur(A,(0,0),sigma)*strength,np.float32([[1,0,dx],[0,1,dy]]),(W,H));S[P>0]=0
    o=np.rint(f.astype(np.float32)*(1-S[...,None])*(1-A[...,None])+255*A[...,None]).astype(np.uint8)
    gt=(A>=.017)|(S>=.017);shadow=(S>=.017)&(A<.017)
    return f,o,brush,P,gt,edge>=.017,shadow,dict(kind=kind,alpha=opacity,has_shadow=has_shadow,angle=angle,font=font)
def run(seed,i,ctrl=False):
    clean,img,p,prot,gt,edge,sh,meta=fixture(seed,i,ctrl)
    d=ROOT/'cases-r2'/str(seed);d.mkdir(parents=True,exist_ok=True);r={}
    for name,mod in [('r1',R1),('r2',R2)]:
      t=time.perf_counter();J,z=mod.limpar(img,p,prot);elapsed=time.perf_counter()-t;m=z.pop('mask');z.pop('alpha');q=metrics(clean,img,J,m,gt,edge,prot);q['mae_shadow']=float(np.abs(J.astype(float)-clean)[sh].mean()) if sh.any() else None
      r[name]=dict(q,seconds=elapsed,info=z);cv2.imwrite(str(d/(name+'.png')),J);cv2.imwrite(str(d/(name+'-mask.png')),m.astype(np.uint8)*255)
    for name,x in [('original',clean),('observed',img),('true-mask',gt.astype(np.uint8)*255),('shadow-mask',sh.astype(np.uint8)*255)]:cv2.imwrite(str(d/(name+'.png')),x)
    row=dict(seed=seed,control=ctrl,meta=meta,**r);(d/'metrics.json').write_text(json.dumps(row,indent=2));print(json.dumps({'seed':seed,'control':ctrl,'r1_mae':r['r1']['mae_mask'],'r2_mae':r['r2']['mae_mask'],'r1_shadow_mae':r['r1']['mae_shadow'],'r2_shadow_mae':r['r2']['mae_shadow'],'r2_shadow_px':r['r2']['info']['shadow_px'],'r2_sat':r['r2']['info']['saturation']},ensure_ascii=False),flush=True);return row
def main():
 pre=json.loads((ROOT/'prereg-r2.json').read_text());rows=[run(s,i) for i,s in enumerate(pre['holdout_seeds'])]+[run(s,i,True) for i,s in enumerate(pre['controls'])]
 q=[r for r in rows if not r['control']];c=[r for r in rows if r['control']];nosh=[r for r in q if not r['meta']['has_shadow']]
 avg=lambda m,k,a=q:float(np.mean([r[m][k] for r in a if r[m][k] is not None]))
 result={m:{k:avg(m,k) for k in ['mae_mask','mae_shadow','ssim_mask','precision','recall','mae_outside','psnr','changed_off_true','seconds']} for m in ['r1','r2']}
 g=pre['gates'];a,b=result['r1'],result['r2'];checks={'mae_gain':b['mae_mask']<=a['mae_mask']*.92,'shadow_gain':b['mae_shadow']<=a['mae_shadow']*.90,'ssim_no_regression':b['ssim_mask']>=a['ssim_mask'],'no_shadow_nonregression':avg('r2','mae_mask',nosh)<=avg('r1','mae_mask',nosh)*1.03,'precision':b['precision']>=.75,'recall':b['recall']>=.60,'protected_exact':all(r['r2']['protected_changed']==0 for r in rows),'outside_predicted_mask_exact':all(r['r2']['outside_display_mask_changed']==0 for r in rows),'clean_controls':all(r['r2']['changed']==0 for r in c)}
 result['checks']=checks;result['passed']=all(checks.values());result['no_shadow_mean']={m:avg(m,'mae_mask',nosh) for m in ['r1','r2']};result['shadow_selected_cases']=sum(r['r2']['info']['shadow_px']>0 for r in q);result['saturation_cases']=sum(r['r2']['info']['saturation']>0 for r in q);(ROOT/'results-r2.json').write_text(json.dumps(rows,indent=2));(ROOT/'summary-r2.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
