import json,copy,io,importlib.metadata
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker
from openpyxl import load_workbook
from claim_matrix import Matrix,InvalidMatrix
from claim_matrix.cli import demo
from claim_matrix.xlsx import export_xlsx,import_xlsx
schema=json.loads(Path('schema/matrix.schema.json').read_text(encoding='utf-8'));Draft202012Validator.check_schema(schema);v=Draft202012Validator(schema,format_checker=FormatChecker());d=demo()
print('jsonschema',importlib.metadata.version('jsonschema'),'openpyxl',importlib.metadata.version('openpyxl'))
for label,mutate in [('baseline',lambda x:None),('wrong_type',lambda x:x['claims'][0].update(version='1')),('missing_owner',lambda x:x['claims'][0].pop('owner')),('dangling_link',lambda x:x['claim_evidence'][0].update(evidence_id='EV-MISSING')),('duplicate_claim',lambda x:x['claims'].append(copy.deepcopy(x['claims'][0]))),('reversed_validity',lambda x:x['claims'][0]['qualifiers'].update(valid_to_exclusive='2025-01-01'))]:
 x=copy.deepcopy(d);mutate(x);a=v.is_valid(x)
 try:Matrix(x);b=True
 except InvalidMatrix:b=False
 print(label,'schema=',a,'matrix=',b)
 assert (a,b)==((True,True) if label=='baseline' else (False,False) if label in ('wrong_type','missing_owner') else (True,False))
w=load_workbook(io.BytesIO(export_xlsx(d)));o=io.BytesIO();w.save(o);assert import_xlsx(o.getvalue())==d;print('PASS openpyxl round trip')
w['claims']['A2']='=1+1';o=io.BytesIO();w.save(o)
try:import_xlsx(o.getvalue())
except InvalidMatrix:print('PASS formula rejected')
else:raise AssertionError('formula accepted')
