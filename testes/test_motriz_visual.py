import pathlib,tempfile,copy
import cv2,numpy as np
import paleta_area as pa
from motriz_visual import bridge,identity
p={'identity_id':'qa-demo','revision':1,'source_sha256':'a'*64,'palette':{'surface':'#203040','accent':'#AA22CC'},'typography':{},'geometry':{'radius':8,'stroke_width':1,'motifs':[]},'locked_tokens':['palette.surface']}
r=identity.executar({'dados':{'operation':'profile','profile':p}})['resultado']; bundle={k:r[k] for k in ('profile','profile_sha256')}
with tempfile.TemporaryDirectory() as t:
    pathlib.Path(t,'assets').mkdir()
    for i in range(12):
        img=np.random.default_rng(i).integers(0,255,(100,120,3),dtype=np.uint8)
        img[20:28,30:38]=[64,48,32]; original=img.copy()
        el={'tipo':'paleta','caixa':[0,0,1,1],'paleta':{'fonte':'motriz','motriz_perfil':bundle,'onde':'tudo','forca':7}}
        ref,locks,_=bridge.referencia(el['paleta'],el,120,100)
        assert cv2.imwrite(str(pathlib.Path(t,'assets','swatch.png')),ref)
        bore=copy.deepcopy(el);bore['paleta']={'fonte':'imagem','img':'swatch.png','onde':'tudo','forca':7}
        a=pa.aplicar([el],img,t); b=pa.aplicar([bore],img,t)
        mask=np.all(img==[64,48,32],axis=2)
        assert np.array_equal(img,original) and np.array_equal(a[mask],original[mask])
        assert np.any(b[mask]!=original[mask]) and np.array_equal(a[~mask],b[~mask])
        assert np.any(a[~mask]!=original[~mask])
        plain=copy.deepcopy(el);plain['paleta'].pop('motriz_perfil');plain['paleta']['motriz_cores']='#AA22CC #203040'
        assert np.array_equal(pa.aplicar([plain],img,t),b)
        assert pa.previa(img,el,t)['img'].startswith('data:image/jpeg;base64,')
    bad=copy.deepcopy(el);bad['paleta']['motriz_perfil']['profile_sha256']='0'*64
    try:pa.aplicar([bad],img,t)
    except ValueError:pass
    else:raise AssertionError('tampered profile accepted')
print('12/12 exact lock, matching nonlocked, swatch equivalent, native preview; tamper rejected')
