# -*- coding: utf-8 -*-
"""CAIN R23: explicit authorized CIS catalogue exploration; non-mutating source."""
import pathlib,os,json,hashlib,math,secrets,re,threading,subprocess,shutil,html,tempfile,time
from caminhos_cis import SAIDAS
BASE=pathlib.Path(__file__).resolve().parent
TOKEN=secrets.token_urlsafe(32);LOCK=threading.Lock()
ENGINE_SHA='147f8b5c553f05b2fd550ca27a373e70b9e957eb71f8d037071b9f46ad634fdb'
ROLES=('header','nav','primary','detail','insight','action','footer')
CLASSES={'fundo','faixa','imagem','imagem_fundo','icone','logo','texto','bloco','botao','campo','cartao','painel','lista','separador','janela','esfera','menu','categoria'}
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def hash_file(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for data in iter(lambda:f.read(1024*1024),b''):h.update(data)
 return h.hexdigest()
def check(x,msg):
 if not x:raise ValueError(msg)
def atomic(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.r23-',suffix='.tmp')
 try:
  with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,allow_nan=False);f.flush();os.fsync(f.fileno())
  os.replace(tmp,p)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def load_json(p,limit=8*1024*1024):
 check(p.resolve().parent==p.parent.resolve() and p.resolve().name==p.name and p.is_file() and p.stat().st_size<=limit,'arquivo indisponível ou grande demais');return json.loads(p.read_text('utf8'))
def work(id):
 check(type(id)is str and re.fullmatch('[A-Za-z0-9_-]{1,100}',id) and not id.startswith('_'),'trabalho inválido')
 root=pathlib.Path(SAIDAS).resolve();p=(root/id).resolve();check(p.parent==root and p.is_dir(),'trabalho não encontrado')
 check((p/'analise.json').resolve().parent==p,'referência inválida');a=load_json(p/'analise.json');an=a.get('analise',{});cat=an.get('catalogo',{});it=cat.get('itens') if isinstance(cat,dict) else None
 check(isinstance(it,list) and 3<=len(it)<=512,'abstenção: catálogo analisado com elementos insuficientes ou excessivo')
 sources=[x for x in p.glob('entrada.*') if x.is_file() and x.suffix.lower() in ('.png','.jpg','.jpeg','.webp') and x.resolve().parent==p];check(len(sources)==1 and sources[0].stat().st_size<=40*1024*1024,'abstenção: entrada original única requerida (até 40 MiB)')
 items=[];ids=set()
 for i,r in enumerate(it):
  if not isinstance(r,dict):continue
  cl=r.get('classe');rect=r.get('caixa')
  if cl not in CLASSES or not isinstance(rect,list) or len(rect)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in rect):continue
  x,y,w,h=rect
  if x<0 or y<0 or w<=0 or h<=0 or x+w>1.001 or y+h>1.001:continue
  if cl in ('fundo','faixa','separador','imagem_fundo'):continue
  # generated stable local reference; no text, external URL or code ever read by CAIN
  cid='cat-'+str(i+1);ids.add(cid);items.append({'id':cid,'class':cl,'box':[round(float(v),5) for v in rect]})
 check(len(items)>=3 and len(items)<=96,'abstenção: catálogo utilizável insuficiente ou grande demais')
 # select structural anchors, never infer content/identity or assign more than once.
 prim=[r for r in items if r['class'] in ('imagem','cartao','painel','janela','bloco')]
 nav=[r for r in items if r['class'] in ('menu','lista','categoria','botao','icone') and r['box'][1]<.35]
 act=[r for r in items if r['class'] in ('botao','campo') and r['box'][1]>=.2]
 check(prim and nav and act,'abstenção: catálogo precisa de conteúdo principal, navegação e ação distinguíveis')
 primary=max(prim,key=lambda r:r['box'][2]*r['box'][3]);nav=sorted(nav,key=lambda r:r['box'][1]);action=next((r for r in sorted(act,key=lambda r:-r['box'][1]) if r['id']!=nav[0]['id']),None);check(action is not None,'abstenção: ação e navegação não podem ser a mesma referência')
 refs={r:[] for r in ROLES};assigned={}
 for r in items:
  x,y,w,h=r['box'];cid=r['id'];cl=r['class']
  if cid==primary['id']:role='primary'
  elif cid==action['id']:role='action'
  elif cid in [q['id'] for q in nav]:role='nav'
  elif cl=='logo' or y<.12:role='header'
  elif y>=.82:role='footer'
  elif cl in ('texto','bloco','campo'):role='detail'
  else:role='insight'
  refs[role].append({'id':cid,'class':cl});assigned[cid]=role
 check(len(assigned)==len(items),'referências incompletas')
 # Only derived geometry/class IDs and source hashes; original file remains untouched.
 identity={'work_key':sha(id),'original_sha256':hash_file(sources[0]),'analysis_sha256':hash_file(p/'analise.json'),'catalog_sha256':sha(items)}
 identity['key']=sha(identity)
 size=an.get('tamanho',[1200,900]);w,h=size if isinstance(size,list) and len(size)==2 and all(type(x)in(int,float) and x>0 for x in size) else (1200,900)
 brief={'domain':'layout','title':'Estrutura CIS autorizada','h':max(8,min(14,round(12*h/w))),'minPrimary':22,'preferred':max(25,min(65,round(primary['box'][2]*primary['box'][3]*100)))}
 return identity,refs,brief
def node(payload):
 p=BASE/'cain_r23'/'creative_briefs.js';check(hash_file(p)==ENGINE_SHA,'módulo CAIN divergente')
 bundled=BASE/'runtime'/'node'/'node.exe'
 if bundled.is_file():
  check(hash_file(bundled)=='c6335d08331c23d68b9f2b18adb102002d76ef150b47248e954c507e0d033664','runtime Node divergente');exe=str(bundled)
 else:exe=shutil.which('node')
 check(exe,'CAIN indisponível: Node.js local não encontrado')
 r=subprocess.run([exe,str(BASE/'cain_r23'/'bridge.cjs')],input=canonical(payload),text=True,encoding='utf8',capture_output=True,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 check(r.returncode==0 and len(r.stdout)<=262144,'CAIN não respondeu com recibo válido');return json.loads(r.stdout)
def folder(identity):
 base=pathlib.Path(SAIDAS).resolve();root=base/'_cain_r23';check(root.resolve().parent==base,'pasta memória inválida');p=root/identity['key'];check(p.resolve().parent==root.resolve(),'memória inválida');return p
def state(p):
 f=p/'memory.json';return load_json(f,1_000_000) if f.exists() else {'memory':None,'history':[]}
def option(row,refs):
 c=row['candidate'];a=row['assessment'];check(a['valid'] and c['domain']=='layout','candidato inválido')
 rect=c['rects'];check(set(x['id'] for x in rect)==set(ROLES) and len(rect)==7 and c['w']==12 and 8<=c['h']<=14,'grade inválida')
 painted=set()
 for q in rect:
  check(all(type(q[k])is int for k in ('x','y','w','h')) and q['w']>=2 and q['h']>=1 and q['x']>=0 and q['y']>=0 and q['x']+q['w']<=c['w'] and q['y']+q['h']<=c['h'],'geometria inválida')
  cells={(x,y) for x in range(q['x'],q['x']+q['w']) for y in range(q['y'],q['y']+q['h'])};check(not painted&cells,'sobreposição');painted|=cells
 # Effects are bounded author-written preview alternatives; preserve neutral schematic palette, no rebranding/logos.
 effect=('estatico','realce_foco','transicao_suave')[c['strategy']%3]
 v={'w':c['w'],'h':c['h'],'rects':rect,'strategy':c['strategy'],'score':a['score'],'descriptor':a['descriptor'],'effect':effect,'refs':refs,'schematic':True}
 v['signature']=sha({'rects':rect,'refs':refs,'effect':effect});return v
def explore(identity,refs,brief,d):
 seed=d.get('seed');check(type(seed)is int and 0<=seed<=4294967295,'semente inválida')
 p=folder(identity);st=state(p);r=node({'action':'solve','brief':brief,'seed':seed,'budget':60,'memory':st['memory']});uniform=r['uniform'];g=r['guided']
 baseline=[option(x,refs) for x in g['baseline']];portfolio=[option(x,refs) for x in g['portfolio']]
 # Novelty is structural against prior selected/previewed options; no claimed originality beyond this catalogue.
 seen={z for h in st['history'] for z in h.get('signatures',[])}
 fresh=[x for x in portfolio if x['signature'] not in seen]
 ds=[sum(abs(a-b) for a,b in zip(x['descriptor'],y['descriptor']))/len(x['descriptor']) for i,x in enumerate(fresh) for y in fresh[i+1:]]
 shown={'count':len(fresh),'mean':sum(x['score'] for x in fresh)/len(fresh) if fresh else 0,'diversity':sum(ds)/len(ds) if ds else 0}
 run_id=secrets.token_hex(16);packet={'schema':'cis-cain-r23','id':run_id,'identity':identity,'brief':brief,'run':g,'baseline':baseline,'options':fresh,'uniform_metrics':uniform['metrics'],'metrics':g['metrics'],'shown_metrics':shown,'guidance':g['guidance'],'previous_signatures':len(seen),'abstained':not fresh,'scope':'layout esquemático; score geométrico, não preferência humana; não aplica'}
 # Runs bounded; no automatic training.
 check(len(st['history'])<128,'limite de histórico desta origem')
 atomic(p/(run_id+'.json'),packet)
 st['history'].append({'id':run_id,'signatures':[x['signature'] for x in fresh],'feedback':None})
 atomic(p/'memory.json',st)
 return {k:v for k,v in packet.items() if k!='run'}
def find(p,id):
 check(type(id)is str and re.fullmatch('[a-f0-9]{32}',id),'recibo inválido');return load_json(p/(id+'.json'),2_000_000)
def export_html(o):
 # No inline user text, no network, original source references only; grid is independently executable.
 parts=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Prévia estrutural CIS CAIN</title><style>body{margin:0;background:#12182c;color:#e9e9f8;font:14px system-ui;padding:20px;}main{display:grid;gap:6px;grid-template-columns:repeat(12,minmax(0,1fr));grid-template-rows:repeat('+str(o['h'])+',minmax(54px,auto));}section{border:1px solid #7c8cff;border-radius:10px;background:#1e2643;padding:8px;min-width:0;overflow:auto;}section:focus{outline:2px solid #72e2bf}main.realce_foco section:hover{outline:2px solid #72e2bf}main.transicao_suave section{transition:background .2s}main.transicao_suave section:hover{background:#29375d}@media(max-width:650px){main{display:flex;flex-direction:column}}@media(prefers-reduced-motion:reduce){*{transition:none!important}}</style><h1>Prévia estrutural (não é site original)</h1><main class="'+o['effect']+'">']
 for q in o['rects']:
  i=q['id'];refs=o['refs'][i];parts.append('<section tabindex="0" style="grid-column:'+str(q['x']+1)+'/span '+str(q['w'])+';grid-row:'+str(q['y']+1)+'/span '+str(q['h'])+'"><b>'+html.escape(i)+'</b><p>'+html.escape(', '.join(x['id']+' '+x['class'] for x in refs) or 'sem referência catalogada')+'</p></section>')
 parts.append('</main><p>Referências preservadas por ID. Nenhum conteúdo/identidade alterado. Estrutura sugerida; efeito opcional: '+html.escape(o['effect'])+'.</p></html>');return ''.join(parts)
def dispatch(path,d):
 check(d.get('authorized') is True,'autorização explícita necessária')
 with LOCK:
  identity,refs,brief=work(d.get('id'))
  if path.endswith('/explorar'):return explore(identity,refs,brief,d)
  p=folder(identity);packet=find(p,d.get('run_id'));check(packet['identity']==identity,'referência alterada; gere nova proposta')
  opt=next((x for x in packet['options'] if x['signature']==d.get('signature')),None);check(opt is not None,'opção não encontrada')
  if path.endswith('/feedback'):
   st=state(p);r=next((x for x in st['history'] if x['id']==packet['id']),None);check(r is not None and r['feedback'] is None,'feedback já registrado')
   feedback=d.get('decision');check(feedback in ('accept','reject'),'decisão inválida')
   r['feedback']={'signature':opt['signature'],'decision':feedback,'utc':time.time()}
   learned=False
   if feedback=='accept':
    res=node({'action':'learn','memory':st['memory'],'run':packet['run']});st['memory']=res['memory'];learned=res['added']
   atomic(p/'memory.json',st)
   return {'recorded':True,'technical_memory_updated':learned,'feedback':feedback,'weights_changed':False}
  if path.endswith('/export'):return {'html':export_html(opt),'receipt':{'identity':identity,'option':opt,'run_id':packet['id'],'applied':False}}
  raise ValueError('rota desconhecida')

