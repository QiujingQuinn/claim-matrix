import unittest,copy,subprocess,sys,json,tempfile
from pathlib import Path
from claim_matrix import Matrix,InvalidMatrix,compare,migrate
from claim_matrix.cli import demo,export_table,import_table,audit_csv
from claim_matrix.engine import loads

class Engine(unittest.TestCase):
    def setUp(self):self.d=demo();self.a=self.d['claims'][0];self.c=self.d['claims'][2]
    def gate(self,n=0,**kw):
        r=self.d['claims'][n];q=r['qualifiers'];return Matrix(self.d).gate(r['claim_id'],r['version'],kw.get('market',q['market']),kw.get('scope',q['channel_scope']),kw.get('at',self.d['as_of']),kw.get('fields',r['required_parts']))['reason']
    def test_baseline_preflight(self):
        r=Matrix(self.d).audit();self.assertEqual((r['total'],r['allow'],r['block']),(4,3,1));self.assertEqual(r['mode'],'registry_preflight_assumed_fields')
    def test_m1(self):self.assertEqual(self.gate(),'allow')
    def test_m2(self):self.assertEqual(self.gate(1),'allow')
    def test_wrong_market(self):self.assertEqual(self.gate(market='M2'),'scope_mismatch')
    def test_unknown_market(self):
        with self.assertRaises(InvalidMatrix):self.gate(market=None)
    def test_wrong_channel(self):self.assertEqual(self.gate(scope='reseller'),'scope_mismatch')
    def test_joint(self):self.assertEqual(self.gate(2),'allow')
    def test_unsupported(self):self.assertEqual(self.gate(3),'not_approved')
    def test_lost_part(self):
        for part in self.c['required_parts']:
            with self.subTest(part=part):self.assertEqual(self.gate(2,fields=[x for x in self.c['required_parts'] if x!=part]),'qualifier_loss')
    def test_unapproved_joint(self):self.d['approved_sets'][-1]['jointly_sufficient']=False;self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_private(self):self.d['evidence'][3]['access_scope']='internal';self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_unavailable(self):self.d['evidence'][3]['available']=False;self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_open_conflict(self):self.d['conflicts'].append(dict(claim_id='CL-01',version=1,state='open'));self.assertEqual(self.gate(),'conflict')
    def test_refutes(self):self.d['claim_evidence'].append(dict(claim_id='CL-01',version=1,evidence_id='EV-06',scope_match=True,reviewed=True,support_status='refutes',covers=[]));self.assertEqual(self.gate(),'review_required')
    def test_unreviewed(self):self.d['claim_evidence'][0]['reviewed']=False;self.assertEqual(self.gate(),'review_required')
    def test_review_due(self):self.assertEqual(self.gate(at='2026-12-20'),'review_due')
    def test_end_exclusive(self):self.assertEqual(self.gate(at='2027-01-01'),'not_current')
    def test_start_inclusive(self):self.assertEqual(self.gate(at='2026-01-01'),'allow')
    def test_future(self):self.assertEqual(self.gate(at='2025-12-31'),'not_current')
    def test_no_inherited_evidence(self):r=copy.deepcopy(self.a);r['version']=2;self.d['claims'].append(r);self.assertEqual(self.gate(4),'insufficient_public_evidence')
    def test_impact(self):self.assertEqual(Matrix(self.d).impact('CL-01',1),[{'content_id':'FAQ-M1','content_version':1},{'content_id':'WEB-M1','content_version':1}])
    def test_evidence_impact(self):self.assertEqual(len(Matrix(self.d).evidence_impact('EV-04')),1)
    def test_unreferenced_version(self):r=copy.deepcopy(self.a);r['version']=2;self.d['claims'].append(r);self.assertEqual(Matrix(self.d).impact('CL-01',2),[])
    def test_expired(self):self.d['evidence'][3]['valid_to_exclusive']=self.d['as_of'];self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_wrong_scope(self):self.d['claim_evidence'][-1]['scope_match']=False;self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_unknown_version(self):
        with self.assertRaises(InvalidMatrix):Matrix(self.d).gate('CL-01',999,'M1','direct',self.d['as_of'],[])
    def test_dup_claim(self):self.d['claims'].append(copy.deepcopy(self.a));self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_revoke(self):self.a['disclosable']=False;self.assertEqual(self.gate(),'not_approved')
    def test_coverage(self):self.d['claim_evidence'][-1]['covers'].remove('test_profile');self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_locator(self):self.d['evidence'][3]['locator']='';self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_blank_locator(self):self.d['evidence'][3]['locator']='  ';self.assertEqual(self.gate(2),'insufficient_public_evidence')
    def test_required_invariant(self):self.a['required_parts'].remove('value');self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_bad_bool(self):self.a['disclosable']='true';self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_bad_version(self):self.a['version']=True;self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_bad_date(self):self.a['next_review_at']='2026-02-30';self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_bad_interval(self):self.a['qualifiers']['valid_to_exclusive']='2026-01-01';self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_unknown_evidence(self):self.d['claim_evidence'][0]['evidence_id']='no';self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_dup_evidence(self):self.d['evidence'].append(copy.deepcopy(self.d['evidence'][0]));self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_dup_link(self):self.d['claim_evidence'].append(copy.deepcopy(self.d['claim_evidence'][0]));self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_unlinked_set(self):self.d['approved_sets'][0]['evidence_ids']=['EV-06'];self.assertRaises(InvalidMatrix,Matrix,self.d)
    def test_compare_changed(self):new=copy.deepcopy(self.d);new['claims'][0]['value']=999;self.assertEqual(compare(self.d,new)[0]['reason'],'changed_occurrence')
    def test_compare_same(self):self.assertEqual(compare(self.d,copy.deepcopy(self.d)),[])
    def test_compare_type_change(self):new=copy.deepcopy(self.d);new['claims'][0]['value']=12.0;self.assertEqual(compare(self.d,new)[0]['reason'],'changed_occurrence')
    def test_copy(self):m=Matrix(self.d);self.a['value']=999;m.data['claims'][0]['value']=999;self.assertEqual(m.data['claims'][0]['value'],12)
    def test_scoped_conflict(self):self.d['claims'][1]['qualifiers']['market']='M1';self.assertEqual(self.gate(),'scoped_value_conflict')
    def test_not_single_value(self):self.d['claims'][1]['qualifiers']['market']='M1';self.d['single_value_predicates']=[];self.assertEqual(self.gate(),'allow')
    def test_nonoverlapping(self):self.d['claims'][1]['qualifiers']['market']='M1';self.d['claims'][1]['qualifiers']['valid_to_exclusive']='2026-12-01';self.assertEqual(self.gate(),'allow')
    def test_duplicate_json(self):self.assertRaises(InvalidMatrix,loads,'{"a":1,"a":2}')
    def test_nan(self):self.assertRaises(InvalidMatrix,loads,'{"x":NaN}')
    def test_csv_roundtrip(self):
        for t in ('claims','evidence','claim_evidence','approved_sets','conflicts','publications'):
            with self.subTest(t=t):self.assertEqual(import_table(self.d,t,export_table(self.d,t)),self.d)
    def test_csv_malformed(self):self.assertRaises(InvalidMatrix,import_table,self.d,'claims','wrong\nvalue\n')
    def test_csv_formula(self):r=Matrix(self.d).audit();r['rows'][0]['claim_id']='=1+1';self.assertIn("'=1+1",audit_csv(r))
    def test_empty(self):
        for k in ('claims','evidence','claim_evidence','approved_sets','conflicts','publications'):self.d[k]=[]
        self.assertEqual(Matrix(self.d).audit()['total'],0)
    def test_bad_top_level(self):self.assertRaises(InvalidMatrix,Matrix,[])
if __name__=='__main__':unittest.main()
