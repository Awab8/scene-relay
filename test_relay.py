import json, tempfile, unittest, zipfile, os
from pathlib import Path
from relay import Relay,compare_unpacked

class RelayTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.a=self.root/'A'
        self.b=self.root/'B'
        for p in (self.a,self.b):
            (p/'AddonPackages').mkdir(parents=True)
            (p/'Saves/scene').mkdir(parents=True)
        self.app=Relay(self.root/'db')
        self.app.set_roots([str(self.a),str(self.b)])
        self.scene=self.a/'Saves/scene/study.json'
        self.scene.write_text(json.dumps(dict(atoms=[],assets=['Studio.Map.2:/Custom/Map.jpg','Studio.Shared.latest:/Custom/link.vam','SELF:/Custom/link.vam','Custom/Scripts/test.cs'])))
        self.pkg(self.a,'Studio.Map.2',['Studio.Shared.latest'])
        self.pkg(self.a,'Studio.Shared.2',['Studio.Map.2'])
        self.pkg(self.b,'Studio.Shared.2',['Studio.Map.2'])
        self.scan()
    def pkg(self,root,uid,deps):
        with zipfile.ZipFile(root/'AddonPackages'/(uid+'.var'),'w') as z:
            z.writestr('meta.json',json.dumps({'dependencies':{uid:{} for uid in deps}}))
    def scan(self):
        data=self.app.scan()
        self.sid=data['scenes'][0]['id']
        self.dest=data['libs'][1]['id']
        self.plan=self.app.plan(self.sid,self.dest)
    def test_copy_members(self):
        self.assertEqual({n['state'] for n in self.plan['nodes']},{'copy','present'})
        self.assertEqual(len(self.plan['nodes']),2)
        self.assertEqual(len(self.plan['local']),1)
        self.assertEqual(len(self.plan['contexts']),1)
        out=self.app.kit(self.sid,self.dest,self.plan['sign'],self.root)
        self.assertEqual(out['count'],2)
        self.assertEqual((Path(out['path'])/'Saves/scene/study.json').read_bytes(),self.scene.read_bytes())
        self.assertFalse((self.b/'AddonPackages/Studio.Map.2.var').exists())
        self.assertTrue((Path(out['path'])/'Transfer notes.txt').is_file())
    def test_block_install_writes(self):
        for dest in (self.a,self.b,self.b/'AddonPackages',self.a/'Saves/scene'):
            with self.assertRaisesRegex(ValueError,'outside'):self.app.kit(self.sid,self.dest,self.plan['sign'],dest)
    def test_change_detected(self):
        self.scene.write_bytes(self.scene.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'changed'):self.app.kit(self.sid,self.dest,self.plan['sign'],self.root)
    def test_missing_pin(self):
        self.scene.write_text('{"atoms":[],"asset":"Studio.Map.1:/Custom/Map.jpg"}')
        self.scan()
        self.assertEqual(self.plan['nodes'][0]['state'],'missing')
    def test_check_loose(self):
        d=self.root/'d';d.mkdir()
        z=self.root/'demo.zip'
        (d/'test').write_bytes(b'abc')
        with zipfile.ZipFile(z,'w') as f:f.writestr('test',b'abc')
        self.assertEqual(compare_unpacked(d,z)[0],'same files')
        (d/'test').write_bytes(b'xyz')
        self.assertEqual(compare_unpacked(d,z)[0],'different')
    def test_target_preference(self):
        self.pkg(self.b,'Studio.Shared.3',[])
        self.scan()
        self.assertEqual(self.plan['nodes'][1]['uid'],'Studio.Shared.3')
        self.assertTrue(self.plan['nodes'][1]['alerts'])
if __name__=='__main__':unittest.main()
