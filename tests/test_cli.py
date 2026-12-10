import unittest,sys,tempfile,subprocess,json
from pathlib import Path
class CLI(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'d.json';self.assertEqual(self.runcli('init',str(self.p)).returncode,0)
    def tearDown(self):self.tmp.cleanup()
    def runcli(self,*a):return subprocess.run([sys.executable,'-m','claim_matrix',*a],capture_output=True,text=True)
    def test_validate(self):self.assertEqual(self.runcli('validate',str(self.p)).returncode,0)
    def test_audit_block_exit(self):r=self.runcli('audit',str(self.p));self.assertEqual(r.returncode,1);self.assertEqual(json.loads(r.stdout)['allow'],3)
    def test_empty(self):self.assertEqual(self.runcli('init',str(self.p),'--empty').returncode,0);self.assertEqual(self.runcli('audit',str(self.p)).returncode,0)
    def test_gate_allow(self):self.assertEqual(self.runcli('gate',str(self.p),'CL-01','1','--market','M1','--scope','direct','--at','2026-12-08','--fields','entity','predicate','value','unit','market','channel_scope','interval').returncode,0)
    def test_gate_block(self):self.assertEqual(self.runcli('gate',str(self.p),'CL-01','1','--market','M1','--scope','direct','--at','2026-12-08','--fields','entity').returncode,1)
    def test_missing_file(self):self.assertEqual(self.runcli('validate',str(self.p)+'bad').returncode,2)
    def test_bad_json(self):self.p.write_text('{bad',encoding='utf-8');self.assertEqual(self.runcli('validate',str(self.p)).returncode,2)
    def test_csv(self):p=str(self.p)+'.csv';self.assertEqual(self.runcli('export-table',str(self.p),'claims',p).returncode,0);self.assertEqual(self.runcli('import-table',str(self.p),'claims',str(self.p)+'.new',p).returncode,0)
if __name__=='__main__':unittest.main()
