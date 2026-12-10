"""Single-user loopback UI; optional local revision store."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from importlib.resources import files
import secrets,base64,sqlite3,binascii
from .workspace import Workspace
from .editor import encode,decode
from .xlsx import export_xlsx,import_xlsx
from . import Matrix,InvalidMatrix
from .engine import loads,MAX_BYTES
from .cli import demo,dump,audit_csv,export_table,import_table,FIELDS

def make_server(port=8765, workspace=None):
    store=Workspace(workspace) if workspace is not None else None
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def unique(self,name):
            values=self.headers.get_all(name,[])
            return values[0] if len(values)==1 else None
        def allowed_host(self):return self.unique('Host')==f'127.0.0.1:{self.server.server_port}'
        def authorized(self):
            candidate=self.unique('X-CM-Token')
            return (self.allowed_host() and self.unique('Origin')==f'http://127.0.0.1:{self.server.server_port}'
                    and candidate is not None and candidate.isascii() and secrets.compare_digest(candidate,token))
        def send(self,status,body,ctype='application/json; charset=utf-8',nonce=None):
            b=body.encode('utf-8');self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; script-src "+(f"'nonce-{nonce}'" if nonce else "'none'")+"; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'");self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if not self.allowed_host():return self.send(403,'{}')
            if self.path not in ('/','/?lang=zh-CN','/?lang=en'):return self.send(404,'{}')
            nonce=secrets.token_urlsafe(24)
            name='ui.en.html' if self.path=='/?lang=en' else 'ui.html'
            html=files('claim_matrix').joinpath(name).read_text(encoding='utf-8').replace('__TOKEN__',token).replace('__NONCE__',nonce)
            self.send(200,html,'text/html; charset=utf-8',nonce=nonce)
        def do_POST(self):
            if not self.authorized():return self.send(403,'{}')
            if self.headers.get_all('Transfer-Encoding') or self.unique('Content-Length') is None:return self.send(400,'{}')
            if self.unique('Content-Type')!='application/json':return self.send(415,'{}')
            try:
                length=self.unique('Content-Length')
                if not length.isascii() or not length.isdecimal() or len(length)>10:return self.send(400,'{}')
                n=int(length)
                limit=6*1024*1024 if self.path=='/editor/xlsx-import' else MAX_BYTES
                if not 0<n<=limit:return self.send(413,'{}')
                raw=self.rfile.read(n)
                if len(raw)!=n:return self.send(400,'{}')
                d=loads(raw,max_bytes=limit)
                if type(d) is not dict:raise InvalidMatrix('expected request object')
                if self.path.startswith('/editor/'):
                    op=self.path.removeprefix('/editor/')
                    if op=='demo':result=encode(demo())
                    elif op=='open':result=encode(Matrix(loads(d['raw'])).data)
                    elif op=='xlsx-import':result=encode(import_xlsx(base64.b64decode(d['base64'],validate=True)))
                    elif op in ('head','history','revision','commit'):
                        if store is None:raise InvalidMatrix('workspace persistence not enabled')
                        if op=='history':result=store.history()
                        elif op=='commit':result=store.save(decode(d['data']),d['expected'],d['reason'])
                        else:
                            result=store.get(d['revision'] if op=='revision' else None);result['data']=encode(result['data'])
                    else:
                        data=decode(d['data']);m=Matrix(data)
                        if op=='validate':result={'valid':True}
                        elif op=='json-export':result={'text':dump(data)}
                        elif op=='xlsx-export':result={'base64':base64.b64encode(export_xlsx(data)).decode('ascii')}
                        elif op=='csv-export':result={'csv':export_table(data,d['table'])}
                        elif op=='csv-import':result=encode(import_table(data,d['table'],d['csv']))
                        elif op=='audit':result=m.audit(d.get('at'))
                        elif op=='csv-report':result={'csv':audit_csv(m.audit(d.get('at')))}
                        elif op=='gate-values':result=m.gate_values(d['claim_id'],d['version'],d['market'],d['scope'],d['at'],{k:loads(v) for k,v in d['actual'].items()})
                        elif op=='impact':result=m.impact(d['claim_id'],d['version'])
                        elif op=='evidence-impact':result=m.evidence_impact(d['evidence_id'])
                        else:return self.send(404,'{}')
                elif self.path=='/demo':result=demo()
                elif self.path=='/open':result=Matrix(loads(d['raw'])).data
                elif self.path=='/audit':result=Matrix(d['data']).audit(d.get('at'))
                elif self.path=='/validate':result={'valid':True};Matrix(d['data'])
                elif self.path=='/gate':result=Matrix(d['data']).gate(d['claim_id'],d['version'],d['market'],d['scope'],d['at'],d['fields'])
                elif self.path=='/impact':result=Matrix(d['data']).impact(d['claim_id'],d['version'])
                elif self.path=='/evidence-impact':result=Matrix(d['data']).evidence_impact(d['evidence_id'])
                elif self.path=='/csv-report':result={'csv':audit_csv(Matrix(d['data']).audit(d.get('at')))}
                elif self.path=='/csv-export':result={'csv':export_table(d['data'],d['table'])}
                elif self.path=='/csv-import':result=import_table(d['data'],d['table'],d['csv'])
                else:return self.send(404,'{}')
                return self.send(200,dump(result))
            except (InvalidMatrix,KeyError,TypeError,ValueError,RecursionError,AttributeError,binascii.Error,sqlite3.Error,OSError) as exc:return self.send(400,dump({'error':str(exc)}))
        def setup(self):
            super().setup();self.connection.settimeout(10)
    return HTTPServer(('127.0.0.1',port),Handler)
def serve(port,workspace):
    if not 1<=port<=65535:raise InvalidMatrix('port must be 1..65535')
    with make_server(port,workspace) as server:
        print(f'Claim Matrix: http://127.0.0.1:{server.server_port}/ (Ctrl+C to stop)',flush=True);server.serve_forever()
