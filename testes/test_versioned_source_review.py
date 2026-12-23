"""CIS source editor actual API: CAS conflict, export, reopen and restore. Own static assets only."""
import io,json,hashlib,struct,zlib,zipfile,sys,shutil,importlib.util
from pathlib import Path
import site_fonte as sf
def sha(b):return hashlib.sha256(b).hexdigest()
def load_old(p):
    b=p.read_bytes();assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()=='da4e84b0c8f23e6c6b89dbb4ee12524f83b8b4e6'
    spec=importlib.util.spec_from_file_location('site_fonte_baseline',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def tile():
    def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b)&0xffffffff)
    raw=b''.join(b'\x00'+b''.join(bytes((20+((x+y)%2)*180,120,210)) for x in range(16)) for y in range(16))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',16,16,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
# Caller-owned fixture only; no browser or HTML/script execution.
HTML=b'<!doctype html><html lang="pt"><head><meta charset="utf-8"><link rel="stylesheet" href="style.css"></head><body><h1>DEMO AUTORAL CIS</h1><img src="assets/tile.png" alt="tabuleiro"></body></html>'
CSS=b'body { color: #123456; background: #ffffff; }\nh1 { font-size: 32px; }\n'
def fixture(root):
    orig=root/'work'/'site_original';(orig/'assets').mkdir(parents=True)
    for rel,b in {'index.html':HTML,'style.css':CSS,'assets/tile.png':tile()}.items():(orig/rel).write_bytes(b)
    return orig
def snapshot(root):
    return {str(p.relative_to(root)).replace('\\','/'):sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def rejected(fn):
    try:fn();return False
    except ValueError:return True
def run(root,baseline):
    legacy=root/'LEGACY';candidate=root/'CANDIDATE';a0=fixture(legacy);b0=fixture(candidate);orig_a=snapshot(a0);orig_b=snapshot(b0)
    common={'id':'work','arquivo':'style.css'}
    baseline.abrir(legacy,'work');sf.abrir(candidate,'work')
    a=baseline.tratar(legacy,dict(common,acao='ler'))['texto'];b=baseline.tratar(legacy,dict(common,acao='ler'))['texto']
    first=a.replace('#123456','#2255aa');stale=b.replace('32px','40px')
    baseline.tratar(legacy,dict(common,acao='salvar',texto=first));baseline.tratar(legacy,dict(common,acao='salvar',texto=stale))
    lost=baseline.tratar(legacy,dict(common,acao='ler'))['texto']
    ca=sf.tratar(candidate,dict(common,acao='ler_revisao'));cb=sf.tratar(candidate,dict(common,acao='ler_revisao'))
    r1=sf.tratar(candidate,dict(common,acao='salvar_revisao',texto=first,sha256_esperado=ca['sha256']))
    deny_stale=rejected(lambda:sf.tratar(candidate,dict(common,acao='salvar_revisao',texto=stale,sha256_esperado=cb['sha256'])))
    preserved=sf.tratar(candidate,dict(common,acao='ler_revisao'))
    merged=preserved['texto'].replace('32px','40px')
    r2=sf.tratar(candidate,dict(common,acao='salvar_revisao',texto=merged,sha256_esperado=preserved['sha256']))
    repeat=sf.tratar(candidate,dict(common,acao='salvar_revisao',texto=merged,sha256_esperado=r2['sha256']))
    opened=sf.abrir(candidate,'work');again=sf.tratar(candidate,dict(common,acao='ler_revisao'))
    with zipfile.ZipFile(io.BytesIO(sf.exportar(candidate,'work'))) as z:
        zipok=z.testzip() is None and set(z.namelist())=={'index.html','style.css','assets/tile.png'} and z.read('style.css')==merged.encode() and z.read('assets/tile.png')==tile() and z.read('index.html')==HTML
    bad_restore=rejected(lambda:sf.tratar(candidate,dict(common,acao='restaurar_revisao',sha256_esperado=r2['sha256'],sha256_original='0'*64)))
    restored=sf.tratar(candidate,dict(common,acao='restaurar_revisao',sha256_esperado=r2['sha256'],sha256_original=sha(CSS)))
    with zipfile.ZipFile(io.BytesIO(sf.exportar(candidate,'work'))) as z:roundtrip=z.read('style.css')==CSS and z.read('assets/tile.png')==tile()
    invalid_paths=all(rejected(lambda n=n:sf.tratar(candidate,{'id':'work','arquivo':n,'acao':'ler_revisao'})) for n in ('../site_original/style.css','/style.css','C:/style.css','a\\..\\style.css'))
    no_temp=all(not p.name.startswith(('.cis_edicao_','.cis_fonte_','CIS-REVISAO-')) for p in candidate.rglob('*'))
    checks={'legacy_lost_update':lost==stale and '#2255aa' not in lost,'same_initial_read':ca==cb and ca['sha256']==sha(CSS),'first_sha':r1['sha256']==sha(first.encode()),'stale_rejected':deny_stale,'first_preserved':preserved['texto']==first,'explicit_merge':again['texto']==merged and '#2255aa' in merged and '40px' in merged,'reopen':opened['entrada']=='index.html' and again['sha256']==r2['sha256'],'idempotent':repeat['inalterado'] and repeat['sha256']==r2['sha256'],'export_exact':zipok,'wrong_origin_restore_rejected':bad_restore,'rollback_exact':restored['sha256']==sha(CSS) and roundtrip,'original_unchanged':snapshot(a0)==orig_a and snapshot(b0)==orig_b,'path_regression':invalid_paths,'no_temp_retained':no_temp}
    return {'checks':checks,'gate':all(checks.values()),'legacy_lost_updates':1,'candidate_lost_updates':0,'original_sha':orig_b,'first_sha256':r1['sha256'],'merged_sha256':r2['sha256'],'restored_sha256':restored['sha256'],'scope':'actual CIS site_fonte API same dispatcher, opt-in versioned edit/reopen/export/restore, static authored HTML/CSS and valid PNG bytes. No browser/render, no image inference, no external site, no server import or scripts run.'}
def main():
    root=Path(sys.argv[1]).resolve();parent=root.parent
    if root.name!='CIS-DEMO-WORK-V1' or root.exists() or not parent.is_dir():raise ValueError('new explicit demo path')
    baseline=load_old(Path(sys.argv[2]).resolve());root.mkdir();rec=None
    try:rec=run(root,baseline)
    finally:
        if root.resolve()!=root or root.parent!=parent or root.name!='CIS-DEMO-WORK-V1' or any(p.is_symlink() for p in root.rglob('*')):raise ValueError('cleanup refused')
        shutil.rmtree(root)
    rec['temporaries_removed']=not root.exists();rec['gate']=rec['gate'] and rec['temporaries_removed'];print(json.dumps(rec))
    if not rec['gate']:raise SystemExit(1)
if __name__=='__main__':main()
