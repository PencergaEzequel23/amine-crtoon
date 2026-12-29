import copy, json, pathlib, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from corpus import copy_text, REPO
from search_corpus import build,search,chunks
from scene_gate import validate

class CorpusTests(unittest.TestCase):
    def test_preserve_license_and_code(self):
        with tempfile.TemporaryDirectory() as d:
            src=pathlib.Path(d)/'src';src.mkdir();dest=pathlib.Path(d)/'out'
            (src/'LICENSE').write_text('license test fixture');(src/'rig.py').write_text('def foot_contact(): pass');(src/'image.png').write_bytes(b'\0PNG');(src/'pointer.txt').write_text('version https://git-lfs.github.com/spec/v1\noid...');(src/'thirdparty').mkdir();(src/'thirdparty'/'large.py').write_text('vendored')
            records,total,skipped=copy_text(src,dest,1000)
            self.assertEqual({r['path'] for r in records},{'LICENSE','rig.py'});self.assertLess(total,1000)
    def test_license_required(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/'x.py').write_text('x')
            with self.assertRaises(ValueError):copy_text(p,p/'out',1000)
    def test_budget(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);src=p/'src';src.mkdir();(src/'LICENSE').write_text('MIT test');(src/'big.py').write_text('x'*500);(src/'small.py').write_text('y')
            rows,n,_=copy_text(src,p/'out',10);self.assertLessEqual(n,10);self.assertIn('LICENSE',[r['path'] for r in rows])
    def test_url_filter(self):
        self.assertTrue(REPO.fullmatch('https://github.com/a/b'));self.assertFalse(REPO.fullmatch('file:///tmp/x'));self.assertFalse(REPO.fullmatch('https://github.com/a/b;ls'))
    def test_index_query(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);c=p/'corpus';c.mkdir();(c/'rig.md').write_text('Foot contact stabilization and retargeting.\nAnkle constraints.');(c/'copy.md').write_text((c/'rig.md').read_text());(c/'world.md').write_text('Terrain and foliage')
            db=p/'db.sqlite';self.assertEqual(build(c,db),2);hits=search(db,'ankle stabilization');self.assertEqual(len(hits),1);self.assertIn('Ankle',hits[0][3]);self.assertEqual(hits[0][1:3],(1,2))
    def test_chunk_bounds(self):
        vals=list(chunks('x'*9000+'\nline two'));self.assertTrue(all(len(v[2])<=3500 for v in vals))
class GateTests(unittest.TestCase):
    def setUp(self):self.plan=json.loads((ROOT/'examples/letter-handoff.json').read_text())
    def test_valid(self):self.assertFalse(validate(self.plan)[0])
    def test_reset(self):self.plan['shots'][1]['state_in']['location']='cemetery';self.assertTrue(validate(self.plan)[0])
    def test_bad_cut(self):self.plan['shots'][2]['start']=95;self.assertTrue(validate(self.plan)[0])
    def test_teleport(self):self.plan['shots'][1]['events']=[];self.assertTrue(validate(self.plan)[0])
    def test_unauthorized_motion(self):self.plan['tracks'][1]['keys'][-1]['value']=[0,0,1];self.assertTrue(validate(self.plan)[0])
    def test_sampled_wiggle(self):
        samples={'child.planted_foot':[[0,0,0] if i%2 else [0,0,0.01] for i in range(144)],'mother.reach':[0]*144}
        self.assertTrue(any('drift' in x for x in validate(self.plan,samples)[0]))
    def test_unclosed_cutaway(self):self.plan['shots'][1]['transition']='cutaway';self.plan['shots'][1]['transition_reason']='memory';self.assertTrue(any('not closed' in e for e in validate(self.plan)[0]))
    def test_nonfinite(self):self.plan['tracks'][0]['keys'][0]['value']=float('nan');self.assertTrue(validate(self.plan)[0])
if __name__=='__main__':unittest.main()
