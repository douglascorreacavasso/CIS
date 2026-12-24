"""Authored fixtures + actual export return/write AST (no browser)."""
import ast, hashlib, json, os, pathlib, subprocess, sys, tempfile, time, unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from medidor_css import analyze
LOW='<html><head><style>p{color:red;margin:0}</style></head><body><form><label>Nome<input></label><select><option>Papel</option></select><textarea></textarea></form></body></html>'
HIGH='<html><head><style>.a{background:linear-gradient(red,blue);box-shadow:0 0 10px #000,0 0 20px #333;filter:blur(3px);transform:rotate(3deg)}</style></head><body><div aria-hidden="true" data-cis-decorative="true" style="pointer-events:none;background:radial-gradient(red,blue);box-shadow:0 0 8px #333"></div><button style="filter:blur(2px)">Test</button></body></html>'
PREVIOUS='e684c6e44afb37fcb764e4f666e8b8e6b1d20cc7'
def export_ast(source,pagina,threshold):
    f=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef) and x.name=='gerar_site')
    write=next(x for x in f.body if isinstance(x,ast.With) and '"index.html"' in ast.get_source_segment(source,x))
    ret=f.body[-1]
    assert isinstance(ret,ast.Return)
    nodes=[write]
    if isinstance(f.body[-2],ast.Try) and 'medidor_css' in ast.get_source_segment(source,f.body[-2]):
        nodes.append(f.body[-2])
    nodes.append(ret)
    frag=ast.FunctionDef(name='run',args=ast.arguments(posonlyargs=[],args=[],kwonlyargs=[],kw_defaults=[],defaults=[]),body=nodes,decorator_list=[])
    with tempfile.TemporaryDirectory() as d:
        env=dict(pasta=d,pagina=pagina,op={'limiar_efeitos_css':threshold},W=800,H=600,cont={},_pincel2=False,os=os,time=time,t0=time.time(),_tam=os.path.getsize)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[frag],type_ignores=[])),'gerador.py','exec'),env)
        result=env['run']()
        actual=(pathlib.Path(d)/'index.html').read_bytes()
        assert actual==pagina.encode()
        return result,actual
class Checks(unittest.TestCase):
    def test_low(self):
        d=analyze(LOW,[800,600])
        self.assertFalse(d['offer_review']); self.assertEqual(d['score'],0)
        self.assertEqual(d['protected_elements'],6)
    def test_high(self):
        d=analyze(HIGH,[800,600],20)
        self.assertEqual(d['counts'],{'gradients':2,'shadow_layers':3,'filter_functions':2,'blur':2,'transforms':1})
        self.assertEqual(d['score'],25); self.assertTrue(d['offer_review'])
        p=d['proposal'];self.assertEqual(len(p['targets']),1);self.assertFalse(p['execute']); self.assertTrue(p['approval_required']);self.assertTrue(p['browser_validation_required'])
        self.assertEqual(p['source_sha256'],hashlib.sha256(HIGH.encode()).hexdigest());self.assertEqual(p['viewport'],[800,600])
    def test_duplicate(self):
        d=analyze('<style>.a{filter:blur(2px)}.b{filter:blur(2px)}</style><i style="filter:blur(2px)"></i>',[800,600])
        self.assertEqual(d['counts']['blur'],3);self.assertEqual(d['unique_counts']['blur'],1);self.assertEqual(d['repeated_effect_declarations'],2)
        moving=analyze('<style>.a{animation:spin 2s, bounce 1s}</style>',[800,600],1)
        self.assertEqual(moving['counts']['animations'],2); self.assertIsNone(moving['proposal'])
    def test_invalid(self):
        d=analyze('<style>/* bad */ .x{filter:blur(;}</style><i style="background:linear-gradient();filter:blur();transform:unknown(1);box-shadow:nope"></i>',[800,600],1)
        self.assertEqual(d['score'],0);self.assertEqual(d['invalid_blocks'],1);self.assertFalse(d['offer_review'])
    def test_comment_and_literals(self):
        d=analyze('<style>/* filter:blur(90px); */ .x{content:"background:linear-gradient(red,blue);"; color:red}</style><script>let s="filter:blur(1px)";</script><p>filter:blur(1px)</p>',[800,600],1)
        self.assertEqual(d['score'],0);self.assertEqual(d['script_blocks_unknown'],1)
    def test_unknown_and_interactive(self):
        for extra in ['<script>let x=1;</script>','<link rel="stylesheet" href="https://invalid.example/x">','<style>.a:hover{filter:blur(9px)}</style>','<style>div{animation:spin 1s}</style>','<style>@media(min-width:800px){.a{filter:blur(9px)}}</style>']:
            d=analyze(HIGH.replace('</body>',extra+'</body>'),[800,600],1)
            self.assertTrue(d['offer_review']);self.assertIsNone(d['proposal'])
        for replace in ['<button aria-hidden="true" data-cis-decorative="true" style="pointer-events:none;filter:blur(2px)"></button>','<div aria-hidden="true" data-cis-decorative="true" style="pointer-events:none;filter:blur(2px)">Texto</div>','<div aria-hidden="true" data-cis-decorative="true" style="pointer-events:none;filter:blur(2px)"><input></div>','<div aria-hidden="true" data-cis-decorative="true" style="pointer-events:none;filter:blur(2px);animation:spin 1s"></div>']:
            start=HIGH.index('<div aria-hidden');end=HIGH.index('</div>',start)+6
            d=analyze(HIGH[:start]+replace+HIGH[end:],[800,600],1)
            self.assertIsNone(d['proposal'])
    def test_xss_and_no_src(self):
        d=analyze(HIGH.replace('aria-hidden="true"','aria-hidden="true" onclick="alert(1)"').replace('Test','SECRET_AUTHORED_SENTINEL'),[800,600],1)
        saved=json.dumps(d); self.assertNotIn('alert',saved);self.assertNotIn('SECRET_AUTHORED_SENTINEL',saved);self.assertIsNone(d['proposal'])
    def test_bounds_and_key(self):
        self.assertFalse(analyze('x'*4_000_001,[1,1])['offer_review'])
        self.assertFalse(analyze(HIGH,[800,600],100)['offer_review'])
        self.assertIsNone(analyze(HIGH,[0,600],1)['proposal'])
        a=analyze(HIGH,[800,600],1);b=analyze(HIGH,[801,600],1)
        self.assertNotEqual(a['proposal'],b['proposal'])
        c=analyze(HIGH.replace('red','green'),[800,600],1)
        self.assertNotEqual(a['css_sha256'],c['css_sha256'])
    def test_actual_export_path(self):
        old=subprocess.check_output(['git','show',PREVIOUS+':gerador.py'],cwd=ROOT,text=True)
        new=(ROOT/'gerador.py').read_text()
        for p in [LOW,HIGH]:
            a,ba=export_ast(old,p,20);b,bb=export_ast(new,p,20)
            self.assertEqual(ba,bb);self.assertNotIn('medidor_css',a)
            self.assertEqual(b['medidor_css'],analyze(p,[800,600],20))
            self.assertEqual(set(a),set(b)-{'medidor_css'})
if __name__=='__main__':unittest.main(verbosity=2)
