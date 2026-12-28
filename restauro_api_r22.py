# -*- coding: utf-8 -*-
"""R22 immutable authorized local-image session entries, previews and exports."""
import os,hashlib,json,uuid,re,cv2,numpy as np
import restauro_r22 as R
def sha(b):return hashlib.sha256(b).hexdigest()
def path(p,name):
 if os.path.basename(name)!=name:raise ValueError('nome inválido')
 return os.path.join(p,name)
def packet(im):
 ok,b=cv2.imencode('.png',im)
 if not ok:raise ValueError('codificação inválida')
 return b.tobytes()
def handle(A,acao,d):
 # Explicit affirmative authorization must accompany each upload, preview, export.
 if d.get('autorizado') is not True or d.get('url') is not None:raise ValueError('somente arquivo local próprio ou com autorização explícita')
 s,p=A._pasta(d.get('sessao'))
 if acao=='r22-enviar':
  import imagem_robusta as IR
  raw=A._decodificar_envio(d.get('imagem'));name=str(d.get('nome') or 'foto')[:120]
  w,h=IR.verificar_cabecalho(raw,exigir=True)
  if w*h>16_000_000:raise ValueError('limite 16 MP')
  im,rel=IR.ler(raw,name);rel.pop('defeito',None)
  with A._ENVIO_TRAVA:
   ids=A.lista(p);idx=max(ids)+1 if ids else 0
   # Reserve raw bytes first, immutable. Original normalized PNG is also immutable.
   rawname='%02d_r22_original.bin'%idx
   A._gravar_bytes(path(p,rawname),raw,novo=True)
   png=A._gravar_png(path(p,'%02d.png'%idx),im,novo=True)
   state={'nome':name,'r22_authorized_local':True,'r22_raw':rawname,'sha256_entrada':sha(raw),'sha256_original_png':png,'leitura':rel,'source_origin':'local_authorized'}
   A._gravar_estado(p,idx,state)
  return {'sessao':s,'idx':idx,'url':A._url(s,'%02d.png'%idx),'w':im.shape[1],'h':im.shape[0],'nome':name,'consertos':rel.get('consertos',[]),'avisos':rel.get('avisos',[]),'r22':True}
 idx=d.get('idx')
 if type(idx)is not int or idx<0:raise ValueError('índice inválido')
 state=A._estado(p,idx)
 if state.get('r22_authorized_local') is not True:raise ValueError('reimporte arquivo autorizado pelo botão R22')
 # Validate original exact bytes and normalized working original, never process prior output.
 raw=A._ler_versao(path(p,state['r22_raw']),state['sha256_entrada'])
 source=A._ler_versao(path(p,'%02d.png'%idx),state['sha256_original_png'])
 if acao=='r22-preview':
  im=cv2.imdecode(np.frombuffer(source,np.uint8),cv2.IMREAD_COLOR)
  import imagem_robusta as IR
  for field in ('mascara','proteger'):
   if d.get(field):
    w,h=IR.verificar_cabecalho(A._decodificar_envio(d[field]),exigir=True)
    if (h,w)!=im.shape[:2]:raise ValueError('dimensões exatas da máscara exigidas')
  m=A._mascara(d,'mascara',im.shape[:2]);prot=A._mascara(d,'proteger',im.shape[:2])
  result,diag,actual=R.restore(im,m,d.get('metodo'),prot)
  key=uuid.uuid4().hex;prefix='%02d_r22_%s'%(idx,key);png=packet(result);mask=packet(actual.astype(np.uint8)*255)
  A._gravar_bytes(path(p,prefix+'.png'),png,novo=True);A._gravar_bytes(path(p,prefix+'_mask.png'),mask,novo=True)
  info={'schema':'cis-r22-1','id':key,'idx':idx,'method':d['metodo'],'source_sha256':sha(raw),'working_source_sha256':sha(source),'result_sha256':sha(png),'mask_sha256':sha(mask),'source_filename':state['nome'],'original_metadata_preserved_in_raw':True,'derivative_metadata':'sidecar provenance; original encoded metadata retained in original raw; not copied into derivative','authority':'user affirmed own or authorized local content','quality':diag,'estimate':True}
  A._gravar_bytes(path(p,prefix+'.json'),json.dumps(info,ensure_ascii=False,indent=2,allow_nan=False).encode(),novo=True)
  return {'preview':A._url(s,prefix+'.png'),'receipt':info}
 if acao=='r22-export':
  key=d.get('id')
  if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{32}',key):raise ValueError('preview inválida')
  prefix='%02d_r22_%s'%(idx,key);info=json.load(open(path(p,prefix+'.json'),encoding='utf8'))
  if info['source_sha256']!=sha(raw) or info['working_source_sha256']!=sha(source):raise ValueError('origem divergente')
  A._ler_versao(path(p,prefix+'.png'),info['result_sha256']);A._ler_versao(path(p,prefix+'_mask.png'),info['mask_sha256'])
  return {'image':A._url(s,prefix+'.png'),'provenance':A._url(s,prefix+'.json'),'mask':A._url(s,prefix+'_mask.png'),'receipt':info}
 raise ValueError('rota R22 não existe')

