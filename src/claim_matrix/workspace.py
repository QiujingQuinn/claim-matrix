"""Local revision store, not an authenticated or tamper-proof audit service."""
import hashlib,json,sqlite3,os
from datetime import datetime,timezone
from pathlib import Path
from contextlib import closing
from .engine import Matrix,InvalidMatrix,loads,MAX_BYTES

def canonical(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(v.encode('utf-8')).hexdigest()

def identities(data):
    for r in data['claims']:
        yield 'claim',canonical([r['claim_id'],r['version']]),canonical({k:r[k] for k in ('entity_id','predicate','value','unit','qualifiers','required_parts')})
    for r in data['evidence']:
        yield 'evidence',canonical([r['evidence_id']]),canonical({k:r[k] for k in ('evidence_key','version','origin_group','locator','valid_from','valid_to_exclusive')})
        yield 'evidence-version',canonical([r['evidence_key'],r['version']]),canonical(r['evidence_id'])

class Workspace:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        if not self.path.exists():
            try:os.close(os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600))
            except FileExistsError:pass
        with closing(self._connect()) as c,c:
            c.execute('CREATE TABLE IF NOT EXISTS revisions (rev INTEGER PRIMARY KEY, saved_at TEXT NOT NULL, reason TEXT NOT NULL, payload TEXT NOT NULL, sha256 TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS identities (kind TEXT NOT NULL, key TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(kind,key))')
    def _connect(self):return sqlite3.connect(self.path,timeout=5)
    @staticmethod
    def _decode(r):
        if not r:return {'revision':0,'data':None}
        rev,ts,reason,payload,sha=r
        if digest(payload)!=sha:raise InvalidMatrix('workspace snapshot hash mismatch')
        return {'revision':rev,'saved_at':ts,'reason':reason,'sha256':sha,'data':Matrix(loads(payload)).data}
    def get(self,rev=None):
        if rev is not None and (type(rev) is not int or rev<1):raise InvalidMatrix('invalid revision')
        with closing(self._connect()) as c:
            r=c.execute('SELECT * FROM revisions ORDER BY rev DESC LIMIT 1').fetchone() if rev is None else c.execute('SELECT * FROM revisions WHERE rev=?',(rev,)).fetchone()
        if rev is not None and not r:raise InvalidMatrix('revision not found')
        return self._decode(r)
    def history(self):
        with closing(self._connect()) as c:
            return [dict(zip(('revision','saved_at','reason','sha256'),r)) for r in c.execute('SELECT rev,saved_at,reason,sha256 FROM revisions ORDER BY rev DESC')]
    def save(self,data,expected,reason):
        if type(expected) is not int or expected<0:raise InvalidMatrix('invalid expected revision')
        if type(reason) is not str or not reason.strip() or len(reason)>500 or any(0xD800<=ord(c)<=0xDFFF for c in reason):raise InvalidMatrix('change reason required (1–500 characters)')
        data=Matrix(data).data; payload=canonical(data)
        if len(payload.encode())>MAX_BYTES:raise InvalidMatrix('snapshot too large')
        with closing(self._connect()) as c,c:
            c.execute('BEGIN IMMEDIATE')
            head=c.execute('SELECT * FROM revisions ORDER BY rev DESC LIMIT 1').fetchone()
            current=self._decode(head)
            if current['revision']!=expected:raise InvalidMatrix('revision changed: reload latest before saving')
            if expected>=200:raise InvalidMatrix('workspace revision limit (200); export backup and start a new workspace')
            if current['data'] is not None and canonical(current['data'])==payload:raise InvalidMatrix('no changes to save')
            for kind,key,val in identities(data):
                old=c.execute('SELECT payload FROM identities WHERE kind=? AND key=?',(kind,key)).fetchone()
                if old and old[0]!=val:raise InvalidMatrix(f'{kind} {key}: existing version content changed; create a new version/ID')
                if not old:c.execute('INSERT INTO identities VALUES (?,?,?)',(kind,key,val))
            stamp=datetime.now(timezone.utc).isoformat(timespec='seconds'); sha=digest(payload)
            c.execute('INSERT INTO revisions VALUES (?,?,?,?,?)',(expected+1,stamp,reason.strip(),payload,sha))
        return {'revision':expected+1,'saved_at':stamp,'reason':reason.strip(),'sha256':sha}
