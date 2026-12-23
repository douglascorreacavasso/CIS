"""Synthetic raster pages with planted edits; no live capture or data."""
import sys,os,subprocess,json,types,unittest
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parent;r=Path(os.getenv("CIS_REPO",D.parent));sys.path.insert(0,str(r))
import comparar_capturas as B
prev_path=r/'comparar_capturas_prev.py'
src=prev_path.read_bytes() if prev_path.exists() else subprocess.check_output(['git','-C',str(r),'show','fc943a718307dbd5b3095e80b896358cb12d9687:comparar_capturas.py'])
A=types.ModuleType('cis_prev');exec(compile(src,'cis-prev.py','exec'),A.__dict__)
def page(i):
 y,x=np.indices((128,128));a=np.empty((128,128,3),np.uint8)
 a[:]=[170+i*4,175+i*3,180+i*2]
 im=Image.fromarray(a);d=ImageDraw.Draw(im)
 d.rectangle((0,0,127,18+i),fill=(42,53,61))
 d.rectangle((10+i,26,115,113),outline=(90,113,130),width=2)
 for k in range(3):d.rectangle((14,31+k*24,54+i*4,36+k*24),fill=(71,85,99));d.rounded_rectangle((75,29+k*24,111,42+k*24),5,fill=(135,160,145))
 a=np.array(im)
 # Authored patterned patch only; no external photos.
 sel=(x>=18)&(x<45)&(y>=91)&(y<110)
 a[sel]=np.where(((x[sel]+y[sel])%4<2)[:,None],np.array([80,120,95]),np.array([115,90,140]))
 return a
kinds=['tiny','chroma','coherent_noise','strong','identical','q1','q2','texture_shift','block_quant','specks']
def case(i,k):
 a=page(i);b=a.astype(np.int16);t=np.zeros(a.shape[:2],bool);rng=np.random.default_rng(439+i*113+kinds.index(k))
 # Shift locations not fixed to old proof; cross tile boundary in one holdout.
 x=57+2*i;y=49+3*i
 if k=='tiny':
  x=63 if i==3 else x;t[y:y+2,x:x+2]=True;b[t]+=2
 elif k=='chroma':t[y+4:y+7,x+4:x+7]=True;b[t]+=[2,-2,2]
 elif k=='coherent_noise':
  t[y+8:y+12,x-7:x-3]=True;b[t]+=3;b+=rng.integers(-1,2,b.shape)
 elif k=='strong':t[76:84,53+i:61+i]=True;b[t]+=[30,-24,30]
 elif k=='q1':b+=rng.integers(-1,2,b.shape)
 elif k=='q2':b+=rng.integers(-2,3,b.shape)
 elif k=='texture_shift':b[91:110,18:45]=np.roll(b[91:110,18:45],1,axis=1)
 elif k=='block_quant':b+=np.repeat(np.repeat(rng.choice([-2,2],(16,16,1)),8,axis=0),8,axis=1)
 elif k=='specks':
  for xx in (20,55,87,113):
   for yy in (24,51,82,115):b[yy,xx]+=2
 return a,np.clip(b,0,255).astype(np.uint8),t
def counts(tiles,t,flag):
 v={'tp':0,'fp':0,'fn':0,'tn':0}
 for tile in tiles:
  x,y,w,h=tile['caixa_px'];truth=bool(t[y:y+h,x:x+w].any());p=bool(tile[flag])
  v['tp' if p and truth else 'fp' if p else 'fn' if truth else 'tn']+=1
 return v
fixtures=D/'fixtures';fixtures.mkdir(exist_ok=True)
rows=[];parities=0
for i in range(4):
 for k in kinds:
  a,b,t=case(i,k);f=fixtures/f'{i}-{k}-a.png';g=fixtures/f'{i}-{k}-b.png'
  Image.fromarray(a).save(f);Image.fromarray(b).save(g)
  aa=A.comparar(f,g,motriz=True);bb=B.comparar(f,g,motriz=True);assert aa==bb;parities+=1
  default=A.comparar(f,g);assert default==B.comparar(f,g);parities+=1
  c=B.comparar(f,g,motriz=True,motriz_coerencia=True,synthetic=True);extra=c.pop('motriz_coerencia');assert c==aa
  aligned=extra['estado']=='medido'
  if not aligned: tiles=[{'caixa_px':x['caixa_px'],'alerta':x['alerta'],'estado':'abster'} for x in aa['motriz']['tiles']]
  else:tiles=extra['tiles']
  old=counts(aa['motriz']['tiles'],t,'alerta');new=counts(tiles,t,'alerta')
  base=counts(aa['motriz']['tiles'],t,'alerta_rgb')
  assert all(not oldt['alerta'] or newt['alerta'] for oldt,newt in zip(aa['motriz']['tiles'],tiles))
  rows.append({'i':i,'kind':k,'split':'holdout' if i>=2 else 'calib','base_rgb':base,'old_medidor':old,'new':new,'state':extra['estado'],'added':sum(v.get('alerta_coerente',False) for v in tiles),'abstain_tiles':sum(v['estado'].startswith('abster') for v in tiles),'context_rejected':extra.get('janela_contexto_rejeitado')})
h=[v for v in rows if v['split']=='holdout']
summary={}
for n in ('base_rgb','old_medidor','new'):
 s={k:sum(v[n][k] for v in h) for k in ('tp','fp','fn','tn')};s['recall']=s['tp']/max(1,s['tp']+s['fn']);summary[n]=s
# Critical indistinguishable pair: codec patch same matrix as intended edit.
a,b,t=case(2,'tiny');f=fixtures/'2-tiny-a.png';g=fixtures/'2-tiny-b.png'
amb=B.comparar(f,g,motriz=True,motriz_coerencia=True,synthetic=True)['motriz_coerencia']['alertas_adicionais']
b=a.copy();b[53,61]=np.clip(b[53,61].astype(int)+2,0,255);one=fixtures/'counter-one.png';Image.fromarray(b).save(one)
onepix=B.comparar(f,one,motriz=True,motriz_coerencia=True,synthetic=True)['motriz_coerencia']['alertas_adicionais']
guards={}
for kw in ({'motriz_coerencia':True},{'motriz_coerencia':True,'motriz':True}):
 try:B.comparar(f,g,**kw);guards[str(kw)]='BAD'
 except ValueError as e:guards[str(kw)]=str(e)
tiny=fixtures/'counter-tiny.png';Image.new('RGB',(8,8)).save(tiny)
guards['tiny']=B.comparar(tiny,tiny,motriz=True,motriz_coerencia=True,synthetic=True)['motriz_coerencia']['estado']
assert 'BAD' not in guards.values() and guards['tiny']=='abster'
dep=str(Path(np.__file__).resolve().parent.parent)
code="""import sys,runpy
sys.path.insert(0,sys.argv.pop(1));sys.path.insert(0,sys.argv.pop(1));sys.argv=['comparar_capturas.py',*sys.argv[1:]]
runpy.run_module('comparar_capturas',run_name='__main__')
"""
q=subprocess.run([sys.executable,'-B','-I','-c',code,str(r),dep,str(f),str(g),'--motriz','--motriz-coerencia','--synthetic'],capture_output=True,text=True)
cli=q.returncode==0 and json.loads(q.stdout)==B.comparar(f,g,motriz=True,motriz_coerencia=True,synthetic=True)
suite=unittest.defaultTestLoader.discover(str(r/'testes'),pattern='test_comparar_capturas.py');reg=unittest.TextTestRunner(verbosity=1).run(suite)
checks={'gain':summary['new']['recall']-summary['old_medidor']['recall']>=.20,'recall':summary['new']['recall']>=.8,'no_extra_fp':summary['new']['fp']<=summary['old_medidor']['fp'],'no_loss_tp':summary['new']['tp']>=summary['old_medidor']['tp'],'cli':cli,'regression':reg.wasSuccessful(),'one_pixel_abstain':onepix==0}
# Actual raster test artifact, same fixed sample.
report=B.comparar(f,g,motriz=True,motriz_coerencia=True,synthetic=True)
sheet=Image.new('RGB',(384,128));sheet.paste(Image.open(f),(0,0));sheet.paste(Image.open(g),(128,0));over=Image.open(g).copy();z=ImageDraw.Draw(over)
for tile in report['motriz_coerencia']['tiles']:
 if tile['alerta_coerente']:
  xx,yy,ww,hh=tile['caixa_px'];z.rectangle((xx,yy,xx+ww-1,yy+hh-1),outline=(255,50,30),width=2)
sheet.paste(over,(256,0));sheet.save(D/'comparison.png')
receipt={'summary':summary,'checks':checks,'rows':rows,'default_parities':parities,'regression_tests':reg.testsRun,'guard_results':guards,'indistinguishable_local_quantization_extra_alerts':amb,'one_pixel_extra_alert':onepix,'holdout_abstain_tiles':sum(v['abstain_tiles'] for v in h),'holdout_context_rejected_windows':sum(v['context_rejected'] or 0 for v in h),'cli_exit':q.returncode}
(D/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps({k:v for k,v in receipt.items() if k!='rows'},indent=2))
assert all(checks.values()),checks
