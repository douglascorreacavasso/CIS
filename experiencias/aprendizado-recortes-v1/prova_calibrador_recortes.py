"""Gerador sintético determinístico e prova por famílias de formas independentes."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from calibrador_recortes import ajustar,probabilidades,sinais
N=144
def exemplo(tipo,seed,rotulo):
 rng=np.random.default_rng(seed)
 a=Image.new('L',(N,N)); dr=ImageDraw.Draw(a)
 j=int(rng.integers(-5,6)); k=int(rng.integers(-4,5))
 def xy(q): return [(x+j,y+k) for x,y in q]
 polys={
 'elipse':[(26,38),(42,25),(103,24),(120,48),(112,103),(88,119),(50,112),(28,98)],
 'raposa':[(25,61),(33,29),(60,46),(85,46),(110,25),(119,61),(111,98),(73,119),(43,104)],
 'capacete':[(26,45),(40,29),(106,29),(118,44),(115,111),(29,111)],
 'borboleta':[(23,50),(31,33),(59,40),(72,53),(92,39),(114,33),(121,52),(112,78),(116,100),(101,113),(82,98),(72,87),(59,105),(35,112),(27,97),(31,75)],
 'coroa':[(23,36),(48,51),(73,23),(99,49),(123,34),(116,108),(99,117),(40,117),(30,104)],
 'besouro':[(30,49),(44,31),(102,32),(117,50),(122,83),(111,108),(93,120),(53,120),(31,107),(23,82)],
 }
 dr.polygon(xy(polys[tipo]),fill=255)
 olhos=[(49+j,69+k),(94+j,69+k)]
 for x,y in olhos:dr.ellipse((x-11,y-5,x+11,y+5),fill=0)
 dr.polygon(xy([(57,91),(89,91),(81,101),(65,101)]),fill=0)
 b=a.copy();draw=ImageDraw.Draw(b)
 if not rotulo:
  modo=seed%3
  if modo==0:b=Image.fromarray(np.roll(np.asarray(b),shift=(int(rng.integers(-1,2)),int(rng.integers(-1,2))),axis=(0,1)))
  elif modo==1:
   ref=np.asarray(a); out=ref.copy()
   for _ in range(int(rng.integers(2,12))):
    u,v=rng.integers(18,126,2);out[u,v]=255-out[u,v]
   b=Image.fromarray(out)
 else:
  modo=seed%4
  if modo==0:
   x,y=olhos[seed%2];r=int(rng.integers(3,7));draw.ellipse((x-r,y-r,x+r,y+r),fill=255)
  elif modo==1:
   x,y=68+j,84+k;r=int(rng.integers(3,7));draw.ellipse((x-r,y-r,x+r,y+r),fill=0)
  elif modo==2:
   x,y=72+j,95+k;r=int(rng.integers(3,6));draw.rectangle((x-2*r,y-r,x+2*r,y+r),fill=255)
  else:b=Image.fromarray(np.roll(np.asarray(b),shift=(0,int(rng.integers(3,8))),axis=(0,1)))
 return a,b
def met(y,p):
 tp=int(np.sum((y==1)&p)); fp=int(np.sum((y==0)&p)); tn=int(np.sum((y==0)&~p)); fn=int(np.sum((y==1)&~p))
 tpr=tp/(tp+fn); tnr=tn/(tn+fp)
 return dict(tp=tp,fp=fp,tn=tn,fn=fn,acuracia_balanceada=(tpr+tnr)/2,recall_defeito=tpr,especificidade=tnr)
def thresholds(y,v):
 return max(sorted(set(np.round(v,12))|{0.,1.}),key=lambda t:(met(y,v>=t)['acuracia_balanceada'],met(y,v>=t)['recall_defeito'],t))
def dados(gr, seed):
 x=[];y=[];nomes=[]
 for i,g in enumerate(gr):
  for r in [0,1]:
   for k in range(60):
    a,b=exemplo(g,seed+i*1000+r*300+k,r); x.append(sinais(a,b));y.append(r);nomes.append(g)
 return np.array(x),np.array(y),np.array(nomes)
def main(out):
 out.mkdir(parents=True,exist_ok=True)
 grupos={'treino':['elipse','raposa','capacete'],'calibracao':['borboleta'],'teste':['coroa','besouro']}
 T,t,_=dados(grupos['treino'],202601);V,v,_=dados(grupos['calibracao'],402602); X,y,g=dados(grupos['teste'],602603)
 m=ajustar(T,t);mv=probabilidades(m,V);m['limiar']=float(thresholds(v,mv))
 base=thresholds(v,V[:,0]); pred=probabilidades(m,X)>=m['limiar']; simples=X[:,0]>=base
 new,old=met(y,pred),met(y,simples)
 i,lt=max(((i,thresholds(v,V[:,i])) for i in (1,2,3)),key=lambda it:met(v,V[:,it[0]]>=it[1])['acuracia_balanceada'])
 local=met(y,X[:,i]>=lt)
 validado=bool(new['acuracia_balanceada']>old['acuracia_balanceada'] and new['recall_defeito']>=old['recall_defeito'])
 log=dict(grupos=grupos,contagens={'treino':len(T),'calibracao':len(V),'teste':len(X)},controle='mesma divergência global binária do CIS, limiar escolhido somente na calibração',limiar_controle=float(base),modelo_logistico=new,controle_global=old,melhora_frente_ao_controle_global=validado,controle_regra_local=local,controle_regra_local_sinal=i,controle_regra_local_limiar=float(lt),ganho_sintetico_frente_regra_local=(new['acuracia_balanceada']>local['acuracia_balanceada'] and new['recall_defeito']>=local['recall_defeito']),por_familia={i:{'modelo':met(y[g==i],pred[g==i]),'controle':met(y[g==i],simples[g==i])} for i in grupos['teste']},aviso='Somente dados sintéticos. Não autoriza uso de produção.')
 assert all(set(grupos[a]).isdisjoint(grupos[b]) for a,b in [('treino','teste'),('calibracao','teste'),('treino','calibracao')])
 assert log['contagens']=={'treino':360,'calibracao':120,'teste':240}
 (out/'modelo.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 (out/'prova.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(log,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('saida',type=Path);main(p.parse_args().saida)
