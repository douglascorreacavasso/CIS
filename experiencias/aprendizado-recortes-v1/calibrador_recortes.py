"""Piloto CIS: estimar risco de perda de recorte em máscaras binárias alinhadas.
Não localiza pessoas, não usa fotos e nunca aprova/faz deploy automaticamente."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
NOMES=["divergencia_total","nucleo_regional_faltando","nucleo_regional_sobrando","divergencia_regional"]
def _booleana(img):
 v=np.asarray(img.convert("L"))
 if v.ndim!=2 or min(v.shape)<32: raise ValueError("Máscara menor que 32×32 px")
 if not np.isin(v,[0,255]).all(): raise ValueError("Use imagem binária 0/255, alinhada na mesma resolução")
 return v==255
def _max_local(m):
 integral=np.pad(m.astype(np.int64).cumsum(0).cumsum(1),((1,0),(1,0)))
 s=max(5,min(m.shape)//12)
 return (integral[s:,s:]-integral[:-s,s:]-integral[s:,:-s]+integral[:-s,:-s]).max()/float(s*s)
def sinais(orig,nova):
 a,b=_booleana(orig),_booleana(nova)
 if a.shape!=b.shape: raise ValueError("Dimensões diferentes")
 if not a.any() or a.all(): raise ValueError("Referência sem contorno útil")
 delta=a^b
 er=lambda n:np.asarray(Image.fromarray(n.astype("uint8")*255).filter(ImageFilter.MinFilter(3)))!=0
 return np.array([delta.mean(),_max_local(er(a&~b)),_max_local(er(b&~a)),_max_local(delta)])
def _logistica(x):return 1/(1+np.exp(-np.clip(x,-40,40)))
def ajustar(x,y):
 centro=x.mean(axis=0); escala=np.maximum(x.std(axis=0),1e-7);xn=(x-centro)/escala
 w=np.zeros(x.shape[1]); b=0.
 for _ in range(1400):
  e=_logistica(xn@w+b)-y;w-=.06*(xn.T@e/len(y)+.003*w);b-=.06*e.mean()
 return { "schema":"cis-calibrador-recortes/1","sinais":NOMES,"media":centro.tolist(),"desvio":escala.tolist(),"pesos":w.tolist(),"bias":float(b) }
def probabilidades(modelo,x):
 if modelo.get('schema')!='cis-calibrador-recortes/1' or modelo.get('sinais')!=NOMES:raise ValueError("Modelo incompatível")
 return _logistica((x-np.array(modelo['media']))/np.array(modelo['desvio'])@np.array(modelo['pesos'])+modelo['bias'])
if __name__=="__main__":
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("modelo",type=Path);p.add_argument("original",type=Path);p.add_argument("novo",type=Path);args=p.parse_args()
 m=json.loads(args.modelo.read_text())
 with Image.open(args.original) as a,Image.open(args.novo) as b: x=sinais(a,b)
 pr=float(probabilidades(m,x)); t=m['limiar']
 print(json.dumps({"risco_estimado":pr,"encaminhar_pra_revisao":pr>=t,"sinais":dict(zip(NOMES,x.tolist())),"escopo":"piloto sintético; nunca aprova visualmente nem certifica geometria"},ensure_ascii=False))
