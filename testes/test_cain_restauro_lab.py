import sys,unittest,tempfile,sqlite3
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cain_restauro_lab as C
class Lab(unittest.TestCase):
    def test_controls(self):
        with patch.object(C,'plans',side_effect=AssertionError('must not run')):
            for seed in (17,403,719):
                for m in ('plane','bend'):
                    r=C.benchmark(seed,m)
                    self.assertEqual(r['status'],'normal_sufficient')
                    self.assertTrue(r['source_unchanged'])
    def test_difficult_abstention(self):
        for seed in (17,403,719):
            for m in ('edge','texture'):
                r=C.benchmark(seed,m)
                self.assertEqual(r['status'],'abstention')
                self.assertTrue(r['alternatives'])
                self.assertTrue(all(e['outside'] and e['mae']>r['baseline_best'] for e in r['alternatives']))
    def test_profile_reopens_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'own.cis-restauro-lab.sqlite'
            a=C.benchmark(17,'edge',p)['profile']
            b=C.benchmark(403,'texture',p)['profile']
            c=C.benchmark(403,'texture',p)['profile']
            self.assertEqual(b,c)
            self.assertGreater(b['samples'],a['samples'])
            self.assertEqual(b['positive'],0)
            self.assertTrue(b['restored'])
            self.assertEqual(a['initial_sha'],b['initial_sha'])
    def test_reject_foreign_profile(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'foreign.cis-restauro-lab.sqlite'
            with closing(sqlite3.connect(p)) as db,db:db.execute('create table sentinel(x)')
            before=p.read_bytes()
            self.assertEqual(C.benchmark(17,'edge',p)['status'],'engine_unavailable')
            self.assertEqual(before,p.read_bytes())
    def test_guard_and_unavailable(self):
        with self.assertRaises(ValueError):C.benchmark(17,'file.png')
        with patch.object(C,'plans',side_effect=OSError):
            r=C.benchmark(17,'edge')
            self.assertEqual(r['status'],'engine_unavailable')
            self.assertTrue(r['source_unchanged'])
if __name__=='__main__':unittest.main()