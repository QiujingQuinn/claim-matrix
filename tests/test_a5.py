"""Release-hardening regression tests."""
import io, tempfile, unittest, zipfile
from pathlib import Path
from claim_matrix import Matrix, InvalidMatrix
from claim_matrix.cli import demo
from claim_matrix.xlsx import export_xlsx, import_xlsx
from claim_matrix.workspace import Workspace
from test_a2 import replace_member

class ReleaseHardening(unittest.TestCase):
    def test_unknown_required_part(self):
        d=demo();d['claims'][0]['required_parts'].append('ghost')
        for r in d['claim_evidence']:
            if r['claim_id']=='CL-01':r['covers'].append('ghost')
        with self.assertRaises(InvalidMatrix):Matrix(d)
    def test_nonstring_sdk_key(self):
        d=demo();d[1]='bad'
        with self.assertRaises(InvalidMatrix):Matrix(d)
    def test_manual_invalid_scalar(self):
        m=Matrix(demo())
        with self.assertRaises(InvalidMatrix):m.gate_values('CL-01',1,'M1','direct','2026-12-08',{'value':float('inf')})
    def test_manual_invalid_interval(self):
        m=Matrix(demo())
        with self.assertRaises(InvalidMatrix):m.gate_values('CL-01',1,'M1','direct','2026-12-08',{'interval':{'valid_from':'x','valid_to_exclusive':'y'}})
    def test_manual_nonstring_key(self):
        m=Matrix(demo())
        with self.assertRaises(InvalidMatrix):m.gate_values('CL-01',1,'M1','direct','2026-12-08',{1:'bad'})
    def test_xlsx_depth(self):
        raw=replace_member(export_xlsx(demo()),'xl/workbook.xml',lambda _:b'<a>'*65+b'</a>'*65)
        with self.assertRaisesRegex(InvalidMatrix,'complexity'):import_xlsx(raw)
    def test_xlsx_nodes(self):
        raw=replace_member(export_xlsx(demo()),'xl/workbook.xml',lambda _:b'<a>'+b'<b/>'*300000+b'</a>')
        with self.assertRaisesRegex(InvalidMatrix,'complexity'):import_xlsx(raw)
    def test_xlsx_invalid_xml(self):
        for char in ('\ufffe','\uffff','\x01'):
            d=demo();d['nature']='bad'+char
            with self.subTest(char=repr(char)), self.assertRaises(InvalidMatrix):export_xlsx(d)
    def test_xlsx_cr_roundtrip(self):
        d=demo();d['nature']='a\rb\r\nc';self.assertEqual(import_xlsx(export_xlsx(d)),d)
    def test_xlsx_cell_limit(self):
        raw=replace_member(export_xlsx(demo()),'xl/worksheets/sheet2.xml',lambda b:b.replace(b'CL-01',b'x'*32768,1))
        with self.assertRaisesRegex(InvalidMatrix,'character limit'):import_xlsx(raw)
    def test_reason_surrogate(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Workspace(Path(tmp)/'w.sqlite3')
            with self.assertRaises(InvalidMatrix):w.save(demo(),0,'bad\ud800')
            self.assertEqual(w.history(),[])
