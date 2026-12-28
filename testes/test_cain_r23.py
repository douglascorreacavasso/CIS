import pathlib,tempfile,unittest,json,sys,hashlib,shutil
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import cain_cis_r23 as C
class TestCainR23(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.t.name);C.SAIDAS=str(self.root)
  self.fixture('project');self.fixture('other')
 def tearDown(self):self.t.cleanup()
 def fixture(self,id):
  p=self.root/id;p.mkdir();(p/'entrada.png').write_bytes(b'owned synthetic fixture bytes')
  items=[{'classe':'logo','caixa':[.03,.03,.1,.08]},{'classe':'menu','caixa':[.15,.05,.6,.08]},{'classe':'imagem','caixa':[.06,.25,.65,.5]},{'classe':'botao','caixa':[.72,.6,.2,.1]},{'classe':'texto','caixa':[.73,.28,.2,.15]},{'classe':'cartao','caixa':[.72,.45,.2,.12]},{'classe':'texto','caixa':[.1,.88,.7,.05]}]
  (p/'analise.json').write_text(json.dumps({'analise':{'catalogo':{'itens':items},'tamanho':[320,240]}}),'utf8')
 def explore(self,id,seed):
  return C.dispatch('/api/cain-r23/explorar',{'id':id,'authorized':True,'seed':seed})
 def test_real_creative_memory_isolation(self):
  first=self.explore('project',1);self.assertGreaterEqual(len(first['options']),2);self.assertEqual(first['guidance'],'uniform')
  a={'id':'project','authorized':True,'run_id':first['id'],'signature':first['options'][0]['signature'],'decision':'accept'}
  r=C.dispatch('/api/cain-r23/feedback',a);self.assertTrue(r['technical_memory_updated'])
  second=self.explore('project',2);self.assertEqual(second['guidance'],'memory_experimental');self.assertTrue(set(x['signature'] for x in first['options']).isdisjoint(x['signature'] for x in second['options']))
  other=self.explore('other',1);self.assertEqual(other['guidance'],'uniform')
  with self.assertRaises(ValueError):C.dispatch('/api/cain-r23/feedback',a)
 def test_source_unchanged_export(self):
  p=self.root/'project';before=[C.hash_file(p/f) for f in ('entrada.png','analise.json')];run=self.explore('project',1);a={'id':'project','authorized':True,'run_id':run['id'],'signature':run['options'][0]['signature']};r=C.dispatch('/api/cain-r23/export',a)
  self.assertFalse(r['receipt']['applied']);self.assertEqual(r['html'].count('<section '),7);self.assertNotIn('<script',r['html']);self.assertEqual(before,[C.hash_file(p/f) for f in ('entrada.png','analise.json')])
  (p/'analise.json').write_text((p/'analise.json').read_text()+' ','utf8')
  with self.assertRaises(ValueError):C.dispatch('/api/cain-r23/export',a)
 def test_auth_traversal(self):
  for d in [{'id':'project','authorized':False,'seed':1},{'id':'../bad','authorized':True,'seed':1}]:
   with self.assertRaises(ValueError):C.dispatch('/api/cain-r23/explorar',d)
if __name__=='__main__':unittest.main()

