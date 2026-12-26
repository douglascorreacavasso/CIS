import os,sys,time,json,math,hashlib
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
import carimbo as CB
import candidate_white as C
cv2.setNumThreads(1)
ROOT=Path(__file__).resolve().parent
FONTROOT=Path('/usr/share/fonts/truetype')
devfonts=['dejavu/DejaVuSans-Bold.ttf','dejavu/DejaVuSerif.ttf']
holdfonts=['liberation/LiberationMono-Bold.ttf','liberation/LiberationSerif-Italic.ttf','liberation/LiberationSans-Regular.ttf','artifacts/lato/Lato_700Bold_Italic.ttf']
H,W=280,360
def scene(seed,kind):
 r=np.random.default_rng(seed); yy,xx=np.mgrid[:H,:W]; x=xx/W;y=yy/H
 f=np.zeros((H,W,3),np.float32)
 for c in range(3):f[...,c]=40+90*x+35*y+18*np.sin(2*np.pi*(x*(2+c)+y*.8)+r.uniform(0,3))
 if kind in ('fractal','wood','highcontrast'):
  for sz,amp in [(7,28),(16,16),(48,8),(100,4)]:
   n=r.normal(0,1,(sz,sz,3)).astype(np.float32);f+=amp*cv2.resize(n,(W,H),interpolation=cv2.INTER_CUBIC)
 if kind=='wood':
  f+=18*np.sin((xx+.16*yy)*.22)[...,None]
 if kind=='highcontrast':
  f+=70*(np.sin(xx*.055)*np.cos(yy*.043))[...,None]
 f=np.clip(f,12,236).astype(np.uint8)
 if kind in ('interface','lines','highcontrast'):
  for i in range(8):
   bx=int(r.integers(8,W-70));by=int(r.integers(8,H-30));bw=int(r.integers(35,90));bh=int(r.integers(12,32))
   color=tuple(int(v) for v in r.integers(25,218,3))
   cv2.rectangle(f,(bx,by),(min(W-1,bx+bw),min(H-1,by+bh)),color,-1)
   if kind=='interface':cv2.putText(f,'UI '+str(i),(bx+3,by+10),cv2.FONT_HERSHEY_SIMPLEX,.32,(223,231,238),1,cv2.LINE_AA)
  for i in range(5):
   p1=tuple(int(v) for v in [r.integers(0,W),r.integers(0,H)]);p2=tuple(int(v) for v in [r.integers(0,W),r.integers(0,H)])
   cv2.line(f,p1,p2,tuple(int(v) for v in r.integers(20,220,3)),int(r.integers(1,3)),cv2.LINE_AA)
 protect=np.zeros((H,W),np.uint8);protect[H-23:H-3,W-114:W-4]=255
 cv2.rectangle(f,(W-114,H-23),(W-5,H-4),(28,39,50),-1);cv2.putText(f,'ORIGINAL UI',(W-110,H-10),cv2.FONT_HERSHEY_SIMPLEX,.38,(242,242,242),1,cv2.LINE_AA)
 return f,protect
def text_mask(font,size,angle):
 fo=ImageFont.truetype(str(FONTROOT/font),size);bb=fo.getbbox('Douglas')
 im=Image.new('L',(bb[2]-bb[0]+8,bb[3]-bb[1]+8));ImageDraw.Draw(im).text((4-bb[0],4-bb[1]),'Douglas',font=fo,fill=255)
 im=im.rotate(angle,Image.Resampling.BICUBIC,expand=True);a=np.asarray(im,dtype=np.float32)/255
 ys,xs=np.where(a>.006);return a[max(0,ys.min()-2):ys.max()+3,max(0,xs.min()-2):xs.max()+3]
def stamp(A,patch,x,y):
 h,w=patch.shape;x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
 if x1>x0 and y1>y0:A[y0:y1,x0:x1]=np.maximum(A[y0:y1,x0:x1],patch[y0-y:y1-y,x0-x:x1-x])
def fixture(seed,split,i):
 r=np.random.default_rng(seed);kind=['gradient','fractal','interface','wood','lines','highcontrast'][i%6];f,prot=scene(seed,kind)
 font=(devfonts if split=='development' else holdfonts)[i%(2 if split=='development' else 4)];size=[24,30,32,26][i%4];angle=[-15,0,22,-28,9,30][i%6]
 opacity=[.22,.40,.60,.80,.35,.96][i%6]
 A=np.zeros((H,W),np.float32);edge=np.zeros_like(A);brush=np.zeros((H,W),np.uint8)
 # Explicit seed rectangle, analogous to a broad user brush, not exact pixel support.
 pos=[(126,28),(8,105),(132,116),(241,176),(-40,210),(W-45,57),(150,H-18)]
 shadow=(i%7==5) and split!='control'
 for j,(x,y) in enumerate(pos):
  a=text_mask(font,size,angle+([0,0,15,-15,0,0,0][j] if i%4==3 else 0))*opacity
  if j in (4,5,6):stamp(edge,a,x,y)
  if split!='control':stamp(A,a,x,y)
  if j==0:
   h,w=a.shape;brush[max(0,y-2):min(H,y+h+2),max(0,x-2):min(W,x+w+2)]=255
 A[prot>0]=0;edge[prot>0]=0
 shadow_a=np.zeros_like(A)
 if shadow:
  shadow_a=cv2.warpAffine(cv2.GaussianBlur(A,(0,0),1.0)*.30,np.float32([[1,0,2],[0,1,2]]),(W,H));shadow_a[prot>0]=0
 observed=np.rint((f.astype(np.float32)*(1-shadow_a[...,None]))*(1-A[...,None])+255*A[...,None]).astype(np.uint8)
 gt=(A>=.017)|(shadow_a>=.017)
 return f,observed,brush,prot,A,gt,edge>=.017,dict(kind=kind,font=font,angle=angle,opacity=opacity,shadow=shadow,size=size)
def ssim(a,b,mask):
 a=a.astype(np.float64);b=b.astype(np.float64);x=cv2.GaussianBlur(a,(11,11),1.5);y=cv2.GaussianBlur(b,(11,11),1.5)
 vx=cv2.GaussianBlur(a*a,(11,11),1.5)-x*x;vy=cv2.GaussianBlur(b*b,(11,11),1.5)-y*y;xy=cv2.GaussianBlur(a*b,(11,11),1.5)-x*y
 m=((2*x*y+6.5025)*(2*xy+58.5225))/((x*x+y*y+6.5025)*(vx+vy+58.5225))
 return float(m[mask].mean()) if mask.any() else None
def metrics(clean,obs,result,mask,gt,edge,prot):
 diff=np.abs(clean.astype(np.float32)-result.astype(np.float32));changed=np.any(result!=obs,axis=2)
 tp=(mask&gt).sum();fp=(mask&~gt).sum();fn=(~mask&gt).sum();mse=float(np.mean(diff**2))
 return dict(mae_mask=float(diff[gt].mean()) if gt.any() else None,mae_outside=float(diff[~gt].mean()),mae_edge=float(diff[edge].mean()) if edge.any() else None,
  psnr=20*math.log10(255/math.sqrt(max(mse,1e-12))),ssim_mask=ssim(clean,result,gt),precision=float(tp/max(tp+fp,1)),recall=float(tp/max(tp+fn,1)),edge_recall=float((mask&edge).sum()/max(edge.sum(),1)),
  protected_changed=int((changed&(prot>0)).sum()),outside_display_mask_changed=int((changed&~mask).sum()),changed=int(changed.sum()),changed_off_true=int((changed&~gt).sum()),
  mask_pixels=int(mask.sum()))
def native(obs,brush,prot,cache):
 t=time.perf_counter()
 ac=CB.achar(obs,brush)
 if ac.get('erro'):return obs.copy(),np.zeros(obs.shape[:2],bool),dict(error=ac['erro'],seconds=time.perf_counter()-t)
 CB.guardar(ac,str(cache)); rr=CB.carregar(str(cache));out,info=CB.tirar(obs,rr,proteger=prot)
 # User-facing API also exposes all changed pixels in preview mask.
 m=np.asarray(info['mascara'])>0;m=np.where(prot>0,False,m|np.any(out!=obs,axis=2))
 return out,m,dict(copies=len(ac['ach']),native_method=info.get('metodo'),seconds=time.perf_counter()-t)
def sample(seed,split,i):
 clean,obs,brush,prot,A,gt,edge,meta=fixture(seed,split,i)
 d=ROOT/'cases'/f'{split}-{seed}';d.mkdir(parents=True,exist_ok=True)
 try:base,bmask,bi=native(obs,brush,prot,d/'native-scan.npz')
 except Exception as ex:base=obs.copy();bmask=np.zeros(gt.shape,bool);bi=dict(error=repr(ex),seconds=0)
 t=time.perf_counter();cand,ci=C.limpar(obs,brush,prot);ci['seconds']=time.perf_counter()-t
 oracle,omask,_=C.inverse_white(obs,A,prot) # Only in evaluation, explicitly not an inference input.
 cmask=ci.pop('mask');estimated=ci.pop('alpha')
 results={'seed':seed,'split':split,'meta':meta,'native_info':bi,'candidate_info':ci,'marked':metrics(clean,obs,obs,gt,gt,edge,prot),'native':metrics(clean,obs,base,bmask,gt,edge,prot),'candidate':metrics(clean,obs,cand,cmask,gt,edge,prot),'oracle':metrics(clean,obs,oracle,omask,gt,edge,prot)}
 # Compact artifact and exact ground truth separate from the algorithm.
 for n,im in [('original',clean),('observed',obs),('native',base),('candidate',cand),('oracle',oracle),('groundtruth-mask',gt.astype(np.uint8)*255),('candidate-mask',cmask.astype(np.uint8)*255),('native-mask',bmask.astype(np.uint8)*255),('estimated-alpha',np.uint8(estimated*255)),('candidate-diff',np.uint8(np.clip(np.abs(clean.astype(np.float32)-cand)*5,0,255)))]:cv2.imwrite(str(d/(n+'.png')),im)
 (d/'metrics.json').write_text(json.dumps(results,indent=2),encoding='utf8')
 print(json.dumps({'seed':seed,'split':split,'native_mae':results['native']['mae_mask'],'candidate_mae':results['candidate']['mae_mask'],'candidate_precision':results['candidate']['precision'],'candidate_recall':results['candidate']['recall'],'native_sec':bi.get('seconds'),'candidate_sec':ci['seconds'],'native_error':bi.get('error'),'candidate_reason':ci['reason']},ensure_ascii=False),flush=True)
 return results
def main():
 pre=json.loads((ROOT/'prereg.json').read_text());res=[]
 for split,key in [('development','development_seeds'),('holdout','holdout_seeds'),('control','clean_controls')]:
  for i,seed in enumerate(pre['cases'][key]):res.append(sample(seed,split,i))
 (ROOT/'results.json').write_text(json.dumps(res,indent=2),encoding='utf8')
 q=[x for x in res if x['split']=='holdout'];ctrl=[x for x in res if x['split']=='control']
 avg=lambda m,k:float(np.mean([x[m][k] for x in q if x[m][k] is not None]))
 ntime=float(np.median([x['native_info']['seconds'] for x in q]));ctime=float(np.median([x['candidate_info']['seconds'] for x in q]))
 summary={m:{k:avg(m,k) for k in ['mae_mask','mae_outside','mae_edge','psnr','ssim_mask','precision','recall','edge_recall','changed_off_true']} for m in ['marked','native','candidate','oracle']}
 summary['timing_p50']={'native':ntime,'candidate':ctime};summary['native_errors']=[x['seed'] for x in q if x['native_info'].get('error')]
 g=pre['gates'];a=summary['candidate'];b=summary['native'];gates={'mae_gain':a['mae_mask']<=b['mae_mask']*g['mean_mask_mae_relative_to_native_max'],'ssim_no_regression':a['ssim_mask']>=b['ssim_mask'],'precision':a['precision']>=g['mask_precision_min'],'recall':a['recall']>=g['mask_recall_min'],'edge_recall':a['edge_recall']>=g['edge_recall_min'],'protected_exact':all(x['candidate']['protected_changed']==0 for x in res),'clean_abstention':all(x['candidate']['changed']==0 for x in ctrl),'mask_exact_invariance':all(x['candidate']['outside_display_mask_changed']==0 for x in res),'timing':ctime<=2*ntime and ntime>0,'native_complete':not summary['native_errors']}
 summary['gates']=gates;summary['passed']=all(gates.values());summary['control_changes']=[{'seed':x['seed'],'native':x['native']['changed'],'candidate':x['candidate']['changed']} for x in ctrl];(ROOT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8');print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
