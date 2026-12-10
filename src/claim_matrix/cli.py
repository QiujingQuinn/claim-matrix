"""Command-line entry points; 0 success, 1 policy block, 2 invalid/error."""
import argparse,csv,io,json,sys,sqlite3
from importlib.resources import files
from pathlib import Path
from . import __version__,Matrix,InvalidMatrix,load,migrate,compare
from .engine import MAX_BYTES,TABLES,loads

def dump(x): return json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
def write(path,s):
    if path: Path(path).write_text(s,encoding='utf-8')
    else: print(s,end='')
def demo(): return loads(files('claim_matrix').joinpath('demo.json').read_bytes())
def safe_csv(v):
    s=str(v)
    return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s

def audit_csv(report):
    output=io.StringIO(newline='');cols=['claim_id','version','as_of','market','channel_scope','decision','reason','mode','semantic_truth_verified'];writer=csv.DictWriter(output,fieldnames=cols);writer.writeheader()
    for r in report['rows']: writer.writerow({k:safe_csv(r[k]) for k in cols})
    return '\ufeff'+output.getvalue()

# CSV import uses JSON encoded cells for arrays, objects and typed values. The file
# is an interchange table; it does not evaluate spreadsheet formulas.
FIELDS={
 'claims': ['claim_id','version','entity_id','predicate','value','unit','qualifiers','required_parts','status','publication_status','disclosable','next_review_at','owner'],
 'evidence':['evidence_id','evidence_key','version','origin_group','locator','access_scope','valid_from','valid_to_exclusive','available'],
 'claim_evidence':['claim_id','version','evidence_id','support_status','reviewed','scope_match','covers'],
 'approved_sets':['claim_id','version','evidence_ids','jointly_sufficient'],
 'conflicts':['claim_id','version','state'],
 'publications':['claim_id','version','content_id','content_version','channel_id']}
TYPED={'version','content_version','value','qualifiers','required_parts','disclosable','available','reviewed','scope_match','covers','evidence_ids','jointly_sufficient'}
def export_table(data,table):
    Matrix(data);out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=FIELDS[table]);w.writeheader()
    # Quote all fields as JSON strings/scalars: reversible and avoids formula execution.
    for r in data[table]:w.writerow({k:json.dumps(r[k],ensure_ascii=False,allow_nan=False) for k in FIELDS[table]})
    return '\ufeff'+out.getvalue()
def import_table(data,table,raw):
    if len(raw.encode('utf-8'))>MAX_BYTES:raise InvalidMatrix('CSV too large')
    try:
        reader=csv.DictReader(io.StringIO(raw.lstrip('\ufeff'),newline=''),strict=True)
        if reader.fieldnames!=FIELDS[table]:raise InvalidMatrix('CSV header does not match table contract')
        rows=[]
        for i,r in enumerate(reader,2):
            if None in r or any(v is None for v in r.values()):raise InvalidMatrix(f'CSV row {i}: incorrect cell count')
            row={}
            for k,v in r.items():
                if k in TYPED:row[k]=loads(v)
                else:
                    if v.startswith('"'):
                        row[k]=loads(v)
                    else:row[k]=v
            rows.append(row)
            if len(rows)>5000:raise InvalidMatrix('too many CSV rows')
        data=dict(data);data[table]=rows;return Matrix(data).data
    except (csv.Error,UnicodeError,ValueError) as e:raise InvalidMatrix(str(e)) from e

def main(argv=None):
    p=argparse.ArgumentParser(prog='claim-matrix');p.add_argument('--version',action='version',version=__version__);subs=p.add_subparsers(dest='cmd',required=True)
    s=subs.add_parser('init');s.add_argument('output');s.add_argument('--empty',action='store_true')
    s=subs.add_parser('migrate');s.add_argument('input');s.add_argument('output')
    for cmd in ('validate','audit','gate','impact','evidence-impact','export-table','import-table'):
        s=subs.add_parser(cmd);s.add_argument('input')
        if cmd in ('audit','gate'):s.add_argument('--at',required=cmd=='gate');s.add_argument('--output')
        if cmd=='audit':s.add_argument('--format',choices=['json','csv'],default='json')
        if cmd in ('gate','impact'):s.add_argument('claim_id');s.add_argument('version',type=int)
        if cmd=='gate':s.add_argument('--market',required=True);s.add_argument('--scope',required=True);s.add_argument('--fields',nargs='+',required=True)
        if cmd=='evidence-impact':s.add_argument('evidence_id')
        if cmd in ('export-table','import-table'):s.add_argument('table',choices=TABLES);s.add_argument('output')
        if cmd=='import-table':s.add_argument('csv_file')
    s=subs.add_parser('compare');s.add_argument('old');s.add_argument('new')
    s=subs.add_parser('ui');s.add_argument('--port',type=int,default=8765);s.add_argument('--workspace',default='claim-matrix-workspace.sqlite3')
    for cmd in ('export-xlsx','import-xlsx'):
        s=subs.add_parser(cmd);s.add_argument('input');s.add_argument('output')
    s=subs.add_parser('gate-values');s.add_argument('input');s.add_argument('claim_id');s.add_argument('version',type=int);s.add_argument('--market',required=True);s.add_argument('--scope',required=True);s.add_argument('--at',required=True);s.add_argument('--values',required=True)
    for cmd in ('workspace-save','workspace-load','workspace-history'):
        s=subs.add_parser(cmd);s.add_argument('workspace')
        if cmd=='workspace-save':s.add_argument('input');s.add_argument('--expected',type=int,required=True);s.add_argument('--reason',required=True)
        if cmd=='workspace-load':s.add_argument('output');s.add_argument('--revision',type=int)
    a=p.parse_args(argv)
    try:
        if a.cmd=='ui':
            from .ui import serve
            serve(a.port,a.workspace);return 0
        if a.cmd in ('export-xlsx','import-xlsx'):
            from .xlsx import export_xlsx,import_xlsx
            if a.cmd=='export-xlsx':Path(a.output).write_bytes(export_xlsx(load(a.input)))
            else:
                with Path(a.input).open('rb') as f:raw=f.read(MAX_BYTES+1)
                write(a.output,dump(import_xlsx(raw)))
            return 0
        if a.cmd.startswith('workspace-'):
            from .workspace import Workspace
            w=Workspace(a.workspace)
            if a.cmd=='workspace-save':write(None,dump(w.save(load(a.input),a.expected,a.reason)))
            elif a.cmd=='workspace-history':write(None,dump(w.history()))
            else:
                r=w.get(a.revision)
                if r['data'] is None:raise InvalidMatrix('workspace empty')
                write(a.output,dump(r['data']))
            return 0
        if a.cmd=='init':
            d=demo()
            if a.empty:
                for t in TABLES:d[t]=[]
                d['nature']='User-authored snapshot; source assertions require human review';d['single_value_predicates']=[]
            write(a.output,dump(d));return 0
        if a.cmd=='compare':
            r=compare(load(a.old),load(a.new));write(None,dump(r));return int(bool(r))
        if a.cmd=='migrate':write(a.output,dump(Matrix(migrate(load(a.input))).data));return 0
        m=Matrix(load(a.input))
        if a.cmd=='validate':write(None,dump({'valid':True,'schema_version':1,'semantic_truth_verified':False}));return 0
        if a.cmd=='audit':
            r=m.audit(a.at);write(a.output,dump(r) if a.format=='json' else audit_csv(r));return int(bool(r['block']))
        if a.cmd=='gate-values':
            r=m.gate_values(a.claim_id,a.version,a.market,a.scope,a.at,load(a.values));write(None,dump(r));return int(r['decision']=='block')
        if a.cmd=='gate':
            r=m.gate(a.claim_id,a.version,a.market,a.scope,a.at,a.fields);write(a.output,dump(r));return int(r['decision']=='block')
        if a.cmd=='impact':write(None,dump(m.impact(a.claim_id,a.version)));return 0
        if a.cmd=='evidence-impact':write(None,dump(m.evidence_impact(a.evidence_id)));return 0
        if a.cmd=='export-table':write(a.output,export_table(m.data,a.table));return 0
        if a.cmd=='import-table':
            with Path(a.csv_file).open('rb') as f:raw=f.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:raise InvalidMatrix('CSV too large')
            write(a.output,dump(import_table(m.data,a.table,raw.decode('utf-8-sig'))));return 0
    except (InvalidMatrix,OSError,UnicodeError,RecursionError,sqlite3.Error) as exc:print(f'Error: {exc}',file=sys.stderr);return 2
    except KeyboardInterrupt:return 130
if __name__=='__main__':raise SystemExit(main())
