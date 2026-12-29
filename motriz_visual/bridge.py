"""MOTRIZ visual palette source. No file dispatch; existing native CIS transfer."""
import hashlib,json,base64,re
import numpy as np,cv2
from motriz_visual import identity,interop
def hashobj(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def referencia(P,el,W,H):
    from pathlib import Path
    root=Path(__file__).resolve().parent
    for name,meta in json.loads((root/'MANIFEST.json').read_text('utf8')).items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=meta['sha256']:raise ValueError('motor MOTRIZ diverge do manifesto')
    profile=P.get('motriz_perfil');locks=[];proof={}
    if profile is not None:
        if not isinstance(profile,dict) or set(profile)!={'profile','profile_sha256'}:raise ValueError('perfil MOTRIZ requer profile + profile_sha256')
        r=identity.executar({'dados':{'operation':'profile',**profile}})
        if 'erro' in r:raise ValueError('perfil MOTRIZ: '+r['erro'])
        r=r['resultado'];p=r['profile'];proof={'profile_sha256':r['profile_sha256'],'identity_id':p['identity_id'],'revision':p['revision']}
        if any(not k.startswith('palette.') or k.count('.')!=1 for k in p['locked_tokens']):raise ValueError('locks nao cromaticos exigem auditoria separada')
        locks=[p['palette'][k.split('.')[1]] for k in p['locked_tokens'] if k.startswith('palette.') and k.count('.')==1]
        colors=list(dict.fromkeys(p['palette'].values()))
    else:
        raw=P.get('motriz_cores','')
        if not isinstance(raw,str) or len(raw)>240:raise ValueError('informe 1 a 20 cores hex RGB')
        colors=list(dict.fromkeys(x.upper() for x in re.split('[;,\\s]+',raw.strip()) if x))
        if not 1<=len(colors)<=20 or any(not re.fullmatch(r'#[0-9A-F]{6}',x) for x in colors):raise ValueError('informe 1 a 20 cores hex RGB')
    source=hashobj({'palette':colors,'profile':proof})
    r=interop.executar({'dados':{'sourceSha256':source,'width':W,'height':H,'targets':['CIS'],'palette':colors,'cis':{'box':el.get('caixa'),'force':P.get('forca',7),'where':P.get('onde','objetos')}}})
    if 'erro' in r:raise ValueError('receita MOTRIZ: '+r['erro'])
    value=r['resultado'];a=value['recipes']['CIS']['payload']['assets'][0];raw=base64.b64decode(a['content'],validate=True)
    if hashlib.sha256(raw).hexdigest()!=a['sha256']:raise ValueError('swatch MOTRIZ diverge')
    ref=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    if ref is None:raise ValueError('swatch MOTRIZ invalido')
    return ref,locks,{'source_palette_sha256':source,'manifest_sha256':value['manifest_sha256'],**proof,'lock_scope':'exact RGB pixels, not brand authentication'}
