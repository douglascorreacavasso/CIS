"""Actual frontend handler via Node DOM mock + actual backend final-return AST."""
import ast, hashlib, json, pathlib, subprocess, sys, tempfile, unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from medidor_css import analyze, revisar_index_final
BASE="3b36b23903d2bb508b913e31dd776dd9f6982035"
LOW='<html><body><form><input><button>Salvar</button></form></body></html>'
HIGH='<html><head><style>i{box-shadow:0 0 8px #000,0 0 6px #000;filter:blur(4px);background:linear-gradient(red,blue)}</style></head><body><i aria-hidden="true" data-cis-decorative="true" style="pointer-events:none;filter:blur(2px)"></i><button>OK</button></body></html>'
class Review(unittest.TestCase):
    def test_final_reuses_and_refreshes(self):
        with tempfile.TemporaryDirectory() as d:
            i=pathlib.Path(d)/'index.html'
            i.write_text(HIGH,encoding='utf8')
            original=analyze(HIGH,[800,600],10)
            with patch('medidor_css.analyze',side_effect=AssertionError('must not recompute')):
                self.assertIs(revisar_index_final(d,original,[800,600],10),original)
            i.write_text(LOW,encoding='utf8')
            before=i.read_bytes(); final=revisar_index_final(d,original,[800,600],10)
            self.assertEqual(final['source_sha256'],hashlib.sha256(LOW.encode()).hexdigest())
            self.assertFalse(final['offer_review']); self.assertIsNone(final['proposal'])
            self.assertEqual(i.read_bytes(),before)
            i.unlink();self.assertEqual(revisar_index_final(d,original)['status'],'incomplete')
    def test_actual_server_ast(self):
        src=(ROOT/'servidor.py').read_text(); tree=ast.parse(src)
        funcs={f.name:f for f in ast.walk(tree) if isinstance(f,ast.FunctionDef) and f.name in ('analisar','gerar')}
        self.assertEqual(set(funcs),{'analisar','gerar'})
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'index.html';p.write_text(LOW)
            for func in funcs.values():
                assign=next(x for x in func.body if isinstance(x,ast.Assign) and 'ger["medidor_css"]' in ast.get_source_segment(src,x))
                self.assertEqual(func.body[-2],assign)
                env=dict(ger={'medidor_css':analyze(HIGH,[800,600],10)},revisar_index_final=revisar_index_final,pasta=d,an={'tamanho':[800,600]},op={'limiar_efeitos_css':10})
                exec(compile(ast.fix_missing_locations(ast.Module(body=[assign],type_ignores=[])),'servidor.py','exec'),env)
                self.assertEqual(env['ger']['medidor_css']['score'],0)
            nochange=next(x for x in ast.walk(funcs['gerar']) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='dict' and any(k.arg=='nada_mudou' for k in x.keywords))
            r=eval(compile(ast.Expression(nochange),'servidor.py','eval'),env)
            self.assertTrue(r['nada_mudou']);self.assertEqual(r['medidor_css']['score'],0)
    def test_ui_actual_handler(self):
        old=subprocess.check_output(['git','show',BASE+':web/index.html'],text=True,cwd=ROOT)
        new=(ROOT/'web/index.html').read_text()
        def receive(s):return s[s.index('function receber(j){'):s.index("$('#btn-aba').onclick",s.index('function receber(j){'))]
        bind=new.split('// BEGIN CSS REVIEW',1)[1].split('// END CSS REVIEW',1)[0]
        self.assertIn('mostrarRevisaoCSS(j);',receive(new))
        self.assertIn('nada_mudou) { mostrarRevisaoCSS(j);',new)
        self.assertIn('atual = null; mostrarRevisaoCSS(null);',new)
        self.assertIn('CIS_resetEntrada = () => { mostrarRevisaoCSS(null);',new)
        self.assertIn('type="button" aria-haspopup="dialog" aria-controls="css-review-dialog" hidden',new)
        self.assertIn('<dialog id="css-review-dialog" aria-labelledby="css-review-title">',new)
        self.assertIn('role="status" aria-live="polite" hidden',new)
        self.assertNotIn('innerHTML',bind)
        self.assertNotIn('fetch(',bind)
        payload=dict(old=receive(old),new=receive(new),bind=bind,
                     low=analyze(LOW,[800,600],10),high=analyze(HIGH,[800,600],10),
                     unknown=analyze(HIGH.replace('</body>','<script>let x=1;</script></body>'),[800,600],10))
        self.assertTrue(payload['high']['proposal']);self.assertFalse(payload['unknown']['proposal'])
        cp=subprocess.run(['node',str(pathlib.Path(__file__).with_name('mock_handler.js'))],input=json.dumps(payload),text=True,capture_output=True,check=True)
        evidence=json.loads(cp.stdout);self.assertEqual(evidence['checks'],12);self.assertEqual(evidence['passed'],12)
        print(json.dumps(evidence,ensure_ascii=False))
if __name__=='__main__':unittest.main(verbosity=2)
