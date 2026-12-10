import base64,copy,io,json,re,sqlite3,tempfile,threading,unittest,urllib.error,urllib.request,zipfile,subprocess,sys
from pathlib import Path
from claim_matrix import Matrix,InvalidMatrix
from claim_matrix.cli import demo
from claim_matrix.workspace import Workspace
from claim_matrix.xlsx import export_xlsx,import_xlsx
from claim_matrix.editor import encode,decode
from claim_matrix.ui import make_server

def replace_member(raw,member,change):
    b=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src,zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            data=src.read(name);dst.writestr(name,change(data) if name==member else data)
    return b.getvalue()

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'test.sqlite3';self.w=Workspace(self.path);self.d=demo()
    def commit(self):return self.w.save(self.d,0,'first')
    def test_empty(self):self.assertEqual(self.w.get(),{'revision':0,'data':None})
    def test_save_reopen(self):r=self.commit();self.assertEqual(r['revision'],1);self.assertEqual(Workspace(self.path).get()['data'],self.d)
    def test_history(self):self.commit();d=copy.deepcopy(self.d);d['claims'][0]['status']='superseded';self.w.save(d,1,'retire');self.assertEqual([r['revision'] for r in self.w.history()],[2,1]);self.assertEqual(self.w.get(1)['data'],self.d);self.assertEqual(self.w.get(2)['data'],d)
    def test_reject_stale_revision(self):self.commit();self.d['claims'][0]['status']='superseded';self.assertRaises(InvalidMatrix,self.w.save,self.d,0,'stale')
    def test_reject_unchanged(self):self.commit();self.assertRaises(InvalidMatrix,self.w.save,self.d,1,'same')
    def test_require_reason(self):self.assertRaises(InvalidMatrix,self.w.save,self.d,0,'  ')
    def test_immutable_claim(self):self.commit();self.d['claims'][0]['value']=88;self.assertRaises(InvalidMatrix,self.w.save,self.d,1,'edit');self.assertEqual(self.w.get()['revision'],1)
    def test_immutable_claim_type(self):self.commit();self.d['claims'][0]['value']=12.0;self.assertRaises(InvalidMatrix,self.w.save,self.d,1,'edit type')
    def test_new_claim_version(self):self.commit();r=copy.deepcopy(self.d['claims'][0]);r.update(version=2,value=24,status='draft',publication_status='draft');self.d['claims'].append(r);self.assertEqual(self.w.save(self.d,1,'new claim version')['revision'],2)
    def test_immutable_evidence(self):self.commit();self.d['evidence'][0]['locator']='replacement';self.assertRaises(InvalidMatrix,self.w.save,self.d,1,'edit')
    def test_evidence_state(self):self.commit();self.d['evidence'][0]['available']=False;self.w.save(self.d,1,'withdraw availability');self.assertEqual(Matrix(self.w.get()['data']).audit()['block'],2)
    def test_reuse_deleted_identity(self):self.commit();old=copy.deepcopy(self.d);self.d['claims'].pop();self.w.save(self.d,1,'remove');old['claims'][-1]['value']=2;self.assertRaises(InvalidMatrix,self.w.save,old,2,'reuse')
    def test_evidence_logical_version_reuse(self):self.commit();old=copy.deepcopy(self.d);self.d['evidence'].pop();self.w.save(self.d,1,'remove unlinked');old['evidence'][-1]['evidence_id']='EV-99';self.assertRaises(InvalidMatrix,self.w.save,old,2,'reuse logical version')
    def test_rollback_on_invalid(self):self.commit();self.d['claims'][0]['value']=44;self.assertRaises(InvalidMatrix,self.w.save,self.d,1,'bad');self.assertEqual(len(self.w.history()),1)
    def test_bad_hash(self):self.commit();withdb=sqlite3.connect(self.path);withdb.execute("UPDATE revisions SET sha256='bad'");withdb.commit();withdb.close();self.assertRaises(InvalidMatrix,self.w.get)
    def test_unknown_revision(self):self.assertRaises(InvalidMatrix,self.w.get,9)
    def test_snapshot_size(self):self.commit();self.assertRaises(InvalidMatrix,self.w.save,self.d,True,'bool')

class XlsxTests(unittest.TestCase):
    def setUp(self):self.d=demo();self.raw=export_xlsx(self.d)
    def test_roundtrip(self):self.assertEqual(import_xlsx(self.raw),self.d)
    def test_scalar_types(self):
        for val in ['001','中文',12,12.0,False,1e20,'=2+2']:
            with self.subTest(val=val):
                self.d['claims'][0]['value']=val;v=import_xlsx(export_xlsx(self.d))['claims'][0]['value'];self.assertEqual(type(v),type(val));self.assertEqual(v,val)
    def test_empty(self):
        for k in ('claims','evidence','claim_evidence','approved_sets','conflicts','publications'):self.d[k]=[]
        self.assertEqual(import_xlsx(export_xlsx(self.d)),self.d)
    def test_literal_formula_as_text(self):self.d['claims'][0]['value']='=2+2';raw=export_xlsx(self.d);self.assertEqual(import_xlsx(raw)['claims'][0]['value'],'=2+2');self.assertNotIn(b'<ns0:f>',zipfile.ZipFile(io.BytesIO(raw)).read('xl/worksheets/sheet2.xml'))
    def test_formula_rejected(self):
        raw=replace_member(self.raw,'xl/worksheets/sheet2.xml',lambda b:b.replace(b'<ns0:is>',b'<ns0:f>1+1</ns0:f><ns0:is>',1));self.assertRaises(InvalidMatrix,import_xlsx,raw)
    def test_header_rejected(self):self.assertRaises(InvalidMatrix,import_xlsx,replace_member(self.raw,'xl/worksheets/sheet2.xml',lambda b:b.replace(b'claim_id',b'wrong_id',1)))
    def test_dtd_rejected(self):self.assertRaises(InvalidMatrix,import_xlsx,replace_member(self.raw,'xl/workbook.xml',lambda b:b.replace(b'?>',b'?><!DOCTYPE x [<!ENTITY foo "x">]>',1)))
    def test_bad_zip(self):self.assertRaises(InvalidMatrix,import_xlsx,b'not a spreadsheet')
    def test_duplicate_part(self):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',UserWarning);b=io.BytesIO(self.raw)
            with zipfile.ZipFile(b,'a') as z:z.writestr('xl/workbook.xml',b'x')
        self.assertRaises(InvalidMatrix,import_xlsx,b.getvalue())
    def test_external_relationship_rejected(self):
        raw=replace_member(self.raw,'_rels/.rels',lambda b:b.replace(b'Target="xl/workbook.xml"',b'Target="https://example.invalid" TargetMode="External"'));self.assertRaises(InvalidMatrix,import_xlsx,raw)
    def test_macro_rejected(self):
        b=io.BytesIO(self.raw)
        with zipfile.ZipFile(b,'a') as z:z.writestr('xl/vbaProject.bin',b'x')
        self.assertRaises(InvalidMatrix,import_xlsx,b.getvalue())
    def test_expanded_limit(self):
        b=io.BytesIO(self.raw)
        with zipfile.ZipFile(b,'a',zipfile.ZIP_DEFLATED) as z:z.writestr('big.xml',b'x'*(16*1024*1024))
        self.assertRaises(InvalidMatrix,import_xlsx,b.getvalue())
    def test_control_character(self):self.d['nature']='bad\x01';self.assertRaises(InvalidMatrix,export_xlsx,self.d)
    def test_formula_like_locator(self):self.d['evidence'][0]['locator']='=HYPERLINK("bad")';self.assertEqual(import_xlsx(export_xlsx(self.d)),self.d)

class ValueTests(unittest.TestCase):
    def setUp(self):self.d=demo();self.m=Matrix(self.d);self.r=self.d['claims'][2];q=self.r['qualifiers'];self.v={**{k:v for k,v in q.items() if k not in ('valid_from','valid_to_exclusive')},'entity':self.r['entity_id'],'predicate':self.r['predicate'],'value':self.r['value'],'unit':self.r['unit'],'interval':{k:q[k] for k in ('valid_from','valid_to_exclusive')}}
    def gate(self):return self.m.gate_values('CL-03',1,'M1','direct',self.d['as_of'],self.v)
    def test_exact(self):self.assertEqual(self.gate()['decision'],'allow');self.assertFalse(self.gate()['semantic_truth_verified'])
    def test_wrong_value(self):self.v['value']=999;self.assertEqual(self.gate()['reason'],'declared_value_mismatch')
    def test_wrong_type(self):self.v['value']=10.0;self.assertEqual(self.gate()['reason'],'declared_value_mismatch')
    def test_wrong_scope_value(self):self.v['market']='M2';self.assertEqual(self.gate()['decision'],'block')
    def test_wrong_profile(self):self.v['test_profile']='T9';self.assertIn('test_profile',self.gate()['mismatched_or_missing_parts'])
    def test_missing_part(self):self.v.pop('test_profile');self.assertEqual(self.gate()['reason'],'qualifier_loss')
    def test_wrong_interval(self):self.v['interval']['valid_to_exclusive']='2029-01-01';self.assertEqual(self.gate()['reason'],'declared_value_mismatch')
    def test_editor_type_roundtrip(self):self.d['claims'][0]['value']=12.0;self.d['claims'][0]['qualifiers']['foo']=True;self.d['claims'][0]['required_parts'].append('foo');out=decode(encode(self.d));self.assertEqual(out,self.d);self.assertIs(type(out['claims'][0]['value']),float)
    def test_reserved_qualifier(self):self.d['claims'][0]['qualifiers']['value']='conflicting';self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_editor_reject_unencoded(self):self.assertRaises(InvalidMatrix,decode,self.d)

class NewHTTP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.server=make_server(0,Path(self.tmp.name)/'db.sqlite3');self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.base=f'http://127.0.0.1:{self.server.server_port}'
        with urllib.request.urlopen(self.base+'/',timeout=5) as response:self.token=re.search(r"const token='([^']+)'",response.read().decode('utf-8')).group(1)
        self.addCleanup(self.stop)
    def stop(self):self.server.shutdown();self.server.server_close();self.thread.join()
    def post(self,op,d={}):
        r=urllib.request.Request(self.base+'/editor/'+op,data=json.dumps(d).encode(),headers={'Origin':self.base,'Content-Type':'application/json','X-CM-Token':self.token})
        with urllib.request.urlopen(r,timeout=5) as response:return json.load(response)
    def test_editor_save_history(self):
        d=self.post('demo');self.assertEqual(self.post('head')['revision'],0);self.assertEqual(self.post('commit',{'data':d,'expected':0,'reason':'first'})['revision'],1);self.assertEqual(self.post('head')['data'],d);self.assertEqual(self.post('history')[0]['revision'],1);self.assertEqual(self.post('revision',{'revision':1})['data'],d)
    def test_editor_xlsx(self):
        d=self.post('demo');x=self.post('xlsx-export',{'data':d});self.assertEqual(self.post('xlsx-import',x),d)
    def test_editor_json(self):
        d=self.post('demo');d['claims'][0]['value']='12.0';x=self.post('json-export',{'data':d});self.assertEqual(self.post('open',{'raw':x['text']}),d)
    def test_editor_audit(self):self.assertEqual(self.post('audit',{'data':self.post('demo')})['allow'],3)
    def test_bad_xlsx(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('xlsx-import',{'base64':'@@!'})
        self.addCleanup(e.exception.close)
        self.assertEqual(e.exception.code,400)
    def test_editor_stale(self):
        d=self.post('demo');self.post('commit',{'data':d,'expected':0,'reason':'first'})
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('commit',{'data':d,'expected':0,'reason':'stale'})
        self.addCleanup(e.exception.close)
        self.assertEqual(e.exception.code,400)

class NewCLI(unittest.TestCase):
    def run_cli(self,*args):return subprocess.run([sys.executable,'-m','claim_matrix',*map(str,args)],capture_output=True,text=True)
    def test_xlsx_and_workspace(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'a.json';b=p/'b.json';x=p/'x.xlsx';db=p/'w.sqlite3'
            for args in [('init',a),('export-xlsx',a,x),('import-xlsx',x,b),('workspace-save',db,b,'--expected','0','--reason','test'),('workspace-load',db,b),('workspace-history',db)]:
                r=self.run_cli(*args);self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(a.read_text(encoding='utf-8')),json.loads(b.read_text(encoding='utf-8')))
