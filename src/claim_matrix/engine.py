"""Deterministic validation and policy. Human labels are inputs, not verified truth."""
from copy import deepcopy
from datetime import date
import json, re, math
from pathlib import Path
from . import reference
MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 5000
TABLES = ('claims','evidence','claim_evidence','approved_sets','conflicts','publications')
BASE_PARTS = {'entity','predicate','value','unit','market','channel_scope','interval'}
class InvalidMatrix(ValueError): pass

def _fail(where, message): raise InvalidMatrix(f'{where}: {message}')
def _object(x, where):
    if type(x) is not dict: _fail(where,'expected object')
def _str(x, where, blank=False):
    if type(x) is not str or (not blank and not x.strip()) or len(x)>10000: _fail(where,'expected bounded string')
    if any(0xD800<=ord(c)<=0xDFFF for c in x): _fail(where,'invalid Unicode surrogate')
def _int(x, where):
    if type(x) is not int or not 1 <= x <= 2**31-1: _fail(where,'expected positive integer')
def _bool(x, where):
    if type(x) is not bool: _fail(where,'expected boolean')
def _enum(x, choices, where):
    if type(x) is not str or x not in choices: _fail(where,f'expected one of {sorted(choices)}')
def _day(x, where):
    if type(x) is not str or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',x): _fail(where,'expected YYYY-MM-DD')
    try: return date.fromisoformat(x)
    except ValueError: _fail(where,'invalid date')
def _list(x, where):
    if type(x) is not list or len(x)>MAX_ROWS: _fail(where,'expected bounded array')
def _strings(x, where, empty=True):
    _list(x,where)
    if not empty and not x: _fail(where,'empty array')
    for i,v in enumerate(x): _str(v,f'{where}[{i}]')
    if len(set(x))!=len(x): _fail(where,'duplicate values')
def _fields(x, required, optional, where):
    _object(x,where)
    if any(type(k) is not str for k in x): _fail(where,'expected string field names')
    if set(required)-x.keys(): _fail(where,f'missing {sorted(set(required)-x.keys())}')
    if x.keys()-set(required)-set(optional): _fail(where,f'unknown {sorted(x.keys()-set(required)-set(optional))}')
def _interval(r,w):
    if _day(r['valid_from'],w+'.valid_from') >= _day(r['valid_to_exclusive'],w+'.valid_to_exclusive'): _fail(w,'empty or reversed interval')
def _scalar(v,w):
    if type(v) not in (str,int,float,bool) or (type(v) is float and not math.isfinite(v)): _fail(w,'expected finite JSON scalar')
    if type(v) is str: _str(v,w)
    if type(v) is int and abs(v)>2**53-1: _fail(w,'integer exceeds portable JSON range')
def _key(row): return row['claim_id'],row['version']
def _unique(s,k,w):
    if k in s: _fail(w,f'duplicate key {k!r}')
    s.add(k)
def _json_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: _fail('JSON',f'duplicate key {k!r}')
        out[k]=v
    return out

def _finite_float(text):
    value=float(text)
    if not math.isfinite(value): _fail('JSON','non-finite number')
    return value

def loads(raw, max_bytes=MAX_BYTES):
    try:
        if isinstance(raw,str): raw=raw.encode('utf-8')
        if not isinstance(raw,bytes): _fail('input','expected UTF-8 bytes or string')
        if len(raw)>max_bytes: _fail('input','exceeds size limit')
        value=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_json_pairs,parse_float=_finite_float,parse_constant=lambda x:_fail('JSON',f'non-finite {x}'))
        stack=[(value,0)]
        while stack:
            item,depth=stack.pop()
            if depth>64: _fail('JSON','nesting exceeds limit (64)')
            if isinstance(item,dict):
                stack.extend((k,depth+1) for k in item)
                stack.extend((v,depth+1) for v in item.values())
            elif isinstance(item,list): stack.extend((v,depth+1) for v in item)
            elif isinstance(item,str) and any(0xD800<=ord(c)<=0xDFFF for c in item): _fail('JSON','invalid Unicode surrogate')
        return value
    except (UnicodeError,json.JSONDecodeError,RecursionError,ValueError) as exc: raise InvalidMatrix(str(exc)) from exc

def load(path):
    with Path(path).open('rb') as f: return loads(f.read(MAX_BYTES+1))

def migrate(data):
    """Explicit legacy fixture migration; does not infer approval or sufficiency."""
    _object(data,'legacy')
    if 'schema_version' in data: _fail('legacy','already versioned')
    out=deepcopy(data);out['schema_version']=1;out['single_value_predicates']=[]
    _list(out.get('evidence'),'legacy.evidence')
    for r in out['evidence']:
        _object(r,'legacy.evidence');r['evidence_key']=r.get('evidence_id');r['version']=1
    return out

class Matrix:
    def __init__(self,data):
        self._d=deepcopy(data)
        self._validate()
    @property
    def data(self): return deepcopy(self._d)
    def _validate(self):
        d=self._d
        _fields(d,('schema_version','nature','as_of','single_value_predicates',*TABLES),(), 'matrix')
        if type(d['schema_version']) is not int or d['schema_version']!=1: _fail('schema_version','only version 1 supported')
        _str(d['nature'],'nature');_day(d['as_of'],'as_of');_strings(d['single_value_predicates'],'single_value_predicates')
        for t in TABLES: _list(d[t],t)
        claims=set(); evidence=set(); logical_ev=set(); links=set(); groups=set(); conflicts=set(); pubs=set()
        for i,r in enumerate(d['claims']):
            w=f'claims[{i}]';_fields(r,('claim_id','version','entity_id','predicate','value','unit','qualifiers','required_parts','status','publication_status','disclosable','next_review_at','owner'),(),w)
            for f in ('claim_id','entity_id','predicate','unit','owner'): _str(r[f],w+'.'+f)
            _int(r['version'],w+'.version');_scalar(r['value'],w+'.value');_unique(claims,_key(r),w)
            q=r['qualifiers'];_object(q,w+'.qualifiers')
            for f in ('market','channel_scope','valid_from','valid_to_exclusive'):
                if f not in q: _fail(w+'.qualifiers','missing '+f)
                _str(q[f],w+'.qualifiers.'+f)
            if set(q)&{'entity','predicate','value','unit','interval'}: _fail(w+'.qualifiers','reserved qualifier name conflicts with a core field')
            for f,v in q.items(): _str(f,w+'.qualifier_name');_scalar(v,w+'.qualifiers.'+f)
            _interval(q,w+'.qualifiers');_strings(r['required_parts'],w+'.required_parts',False)
            needed=BASE_PARTS | (set(q)-{'market','channel_scope','valid_from','valid_to_exclusive'})
            if not needed <= set(r['required_parts']): _fail(w,'required_parts omits '+str(sorted(needed-set(r['required_parts']))))
            if set(r['required_parts']) - (BASE_PARTS | set(q)): _fail(w,'required_parts references unknown fields')
            _enum(r['status'],{'verified','unknown','draft','rejected','superseded'},w+'.status');_enum(r['publication_status'],{'approved','draft','blocked'},w+'.publication_status')
            _bool(r['disclosable'],w+'.disclosable');_day(r['next_review_at'],w+'.next_review_at')
        for i,r in enumerate(d['evidence']):
            w=f'evidence[{i}]';_fields(r,('evidence_id','evidence_key','version','origin_group','locator','access_scope','valid_from','valid_to_exclusive','available'),(),w)
            for f in ('evidence_id','evidence_key','origin_group'): _str(r[f],w+'.'+f)
            _int(r['version'],w+'.version');_str(r['locator'],w+'.locator',True);_enum(r['access_scope'],{'public','internal','restricted'},w+'.access_scope');_interval(r,w);_bool(r['available'],w+'.available')
            _unique(evidence,r['evidence_id'],w);_unique(logical_ev,(r['evidence_key'],r['version']),w)
        def ref(r,w):
            _str(r['claim_id'],w+'.claim_id');_int(r['version'],w+'.version')
            if _key(r) not in claims: _fail(w,'unknown claim version')
        for i,r in enumerate(d['claim_evidence']):
            w=f'claim_evidence[{i}]';_fields(r,('claim_id','version','evidence_id','support_status','reviewed','scope_match','covers'),(),w);ref(r,w)
            _str(r['evidence_id'],w+'.evidence_id')
            if r['evidence_id'] not in evidence: _fail(w,'unknown evidence occurrence')
            _enum(r['support_status'],{'supports','partial','refutes','unknown'},w+'.support_status');_bool(r['reviewed'],w+'.reviewed');_bool(r['scope_match'],w+'.scope_match');_strings(r['covers'],w+'.covers');_unique(links,(*_key(r),r['evidence_id']),w)
        for i,r in enumerate(d['approved_sets']):
            w=f'approved_sets[{i}]';_fields(r,('claim_id','version','evidence_ids','jointly_sufficient'),(),w);ref(r,w);_strings(r['evidence_ids'],w+'.evidence_ids',False);_bool(r['jointly_sufficient'],w+'.jointly_sufficient')
            for e in r['evidence_ids']:
                if (*_key(r),e) not in links: _fail(w,'unlinked evidence '+e)
            _unique(groups,(*_key(r),tuple(sorted(r['evidence_ids']))),w)
        for i,r in enumerate(d['conflicts']):
            w=f'conflicts[{i}]';_fields(r,('claim_id','version','state'),(),w);ref(r,w);_enum(r['state'],{'open','resolved'},w+'.state');_unique(conflicts,_key(r),w)
        for i,r in enumerate(d['publications']):
            w=f'publications[{i}]';_fields(r,('claim_id','version','content_id','content_version','channel_id'),(),w);ref(r,w)
            for f in ('content_id','channel_id'): _str(r[f],w+'.'+f)
            _int(r['content_version'],w+'.content_version');_unique(pubs,(*_key(r),r['content_id'],r['content_version'],r['channel_id']),w)
        self._claims={_key(r):r for r in d['claims']}
    def _find(self,cid,version):
        _str(cid,'claim_id');_int(version,'version')
        if (cid,version) not in self._claims: _fail('claim','unknown claim version')
        return self._claims[cid,version]
    @staticmethod
    def _scope(r):
        return json.dumps({k:v for k,v in r['qualifiers'].items() if k not in ('valid_from','valid_to_exclusive')},sort_keys=True,ensure_ascii=False)
    def _overlap_conflict(self,r,at):
        for s in self._d['claims']:
            if _key(s)==_key(r) or s['status']!='verified' or s['publication_status']!='approved' or not s['disclosable'] or not reference.current(s['qualifiers'],at): continue
            same_scope=(r['entity_id'],r['predicate'],self._scope(r))==(s['entity_id'],s['predicate'],self._scope(s))
            if same_scope and r['claim_id']==s['claim_id']: return 'overlapping_claim_versions'
            if same_scope and r['predicate'] in self._d['single_value_predicates'] and (json.dumps(r['value'],sort_keys=True),r['unit'])!=(json.dumps(s['value'],sort_keys=True),s['unit']): return 'scoped_value_conflict'
        return None
    def gate(self,cid,version,market,scope,at,channel_fields):
        r=self._find(cid,version);_day(at,'as_of');_strings(channel_fields,'channel_fields')
        _str(market,'market');_str(scope,'channel_scope')
        # Treat whitespace-only locators as missing without changing the saved snapshot.
        working=self._d
        if any(not e['locator'].strip() and e['locator'] for e in self._d['evidence']):
            working=deepcopy(self._d)
            for e in working['evidence']:
                if not e['locator'].strip(): e['locator']=''
        reason=reference.gate(working,r,market,scope,at,channel_fields)
        if reason=='allow': reason=self._overlap_conflict(r,at) or reason
        return {'claim_id':cid,'version':version,'as_of':at,'market':market,'channel_scope':scope,'decision':'allow' if reason=='allow' else 'block','reason':reason,'mode':'declared_fields_policy','semantic_truth_verified':False}
    def gate_values(self,cid,version,market,scope,at,actual):
        """Compare manually supplied channel values, never extract or certify text."""
        _object(actual,'actual_values');r=self._find(cid,version);q=r['qualifiers']
        expected={**q,'entity':r['entity_id'],'predicate':r['predicate'],'value':r['value'],'unit':r['unit'],'interval':{'valid_from':q['valid_from'],'valid_to_exclusive':q['valid_to_exclusive']}}
        for k,v in actual.items():
            _str(k,'actual field')
            if k=='interval':
                _fields(v,('valid_from','valid_to_exclusive'),(), 'actual interval');_interval(v,'actual interval')
            else: _scalar(v,'actual '+k)
        result=self.gate(cid,version,market,scope,at,list(actual));result['mode']='manual_value_policy'
        mismatches=[]
        for k in r['required_parts']:
            if k not in actual or k not in expected or json.dumps(actual[k],sort_keys=True,ensure_ascii=False)!=json.dumps(expected[k],sort_keys=True,ensure_ascii=False):mismatches.append(k)
        result['mismatched_or_missing_parts']=mismatches
        if result['decision']=='allow' and mismatches:result.update(decision='block',reason='declared_value_mismatch')
        return result
    def audit(self,at=None):
        at=self._d['as_of'] if at is None else at;_day(at,'as_of')
        rows=[]
        for r in self._d['claims']:
            q=r['qualifiers']; result=self.gate(*_key(r),q['market'],q['channel_scope'],at,r['required_parts']);result['mode']='registry_preflight_assumed_fields';rows.append(result)
        return {'schema_version':1,'as_of':at,'mode':'registry_preflight_assumed_fields','nature':self._d['nature'],'total':len(rows),'allow':sum(r['decision']=='allow' for r in rows),'block':sum(r['decision']=='block' for r in rows),'rows':rows}
    def impact(self,cid,version):
        self._find(cid,version)
        return [dict(content_id=c,content_version=v) for c,v in reference.affected(self._d,cid,version)]
    def evidence_impact(self,eid):
        _str(eid,'evidence_id')
        if not any(r['evidence_id']==eid for r in self._d['evidence']): _fail('evidence_id','unknown evidence occurrence')
        return [{'claim_id':r['claim_id'],'version':r['version'],'publications':self.impact(*_key(r))} for r in self._d['claim_evidence'] if r['evidence_id']==eid]

def compare(old,new):
    """Detect changed/deleted occurrence payloads across supplied snapshots, not a trusted history."""
    a,b=Matrix(old).data,Matrix(new).data;issues=[]
    for table,key in [('claims',_key),('evidence',lambda r:r['evidence_id'])]:
        later={key(r):r for r in b[table]}
        for r in a[table]:
            k=key(r)
            if k not in later: issues.append({'table':table,'key':k,'reason':'removed_occurrence'})
            elif json.dumps(r,sort_keys=True,ensure_ascii=False)!=json.dumps(later[k],sort_keys=True,ensure_ascii=False): issues.append({'table':table,'key':k,'reason':'changed_occurrence'})
    return issues
