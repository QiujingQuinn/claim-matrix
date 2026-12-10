"""Local HTTP hardening and bilingual parity checks."""
import http.client,json,re,threading,unittest,urllib.request
from html.parser import HTMLParser
from importlib.resources import files
from claim_matrix.ui import make_server
from claim_matrix import __version__

class Structure(HTMLParser):
    def __init__(self):super().__init__();self.elements=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.elements.append((tag,a.get('id'),a.get('type'),a.get('class')))

class A4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=make_server(0);cls.port=cls.s.server_port;cls.base=f'http://127.0.0.1:{cls.port}'
        cls.t=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.t.start()
        with urllib.request.urlopen(cls.base+'/') as r:cls.token=re.search(r"const token='([^']+)'",r.read().decode()).group(1)
    @classmethod
    def tearDownClass(cls):cls.s.shutdown();cls.s.server_close();cls.t.join()
    def req(self,extra=(),omit=(),body=b'{}',method='POST',path='/demo'):
        c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=3)
        try:
            c.putrequest(method,path,skip_host=True)
            for k,v in [('Host',f'127.0.0.1:{self.port}'),('Origin',self.base),('X-CM-Token',self.token),('Content-Type','application/json'),('Content-Length',str(len(body)))]:
                if k not in omit:c.putheader(k,v)
            for k,v in extra:c.putheader(k,v)
            c.endheaders(body);r=c.getresponse();return r.status,r.read()
        finally:c.close()
    def test_english_route(self):
        with urllib.request.urlopen(self.base+'/?lang=en') as r:s=r.read().decode();self.assertIn('lang="en"',s);self.assertIn('Run all preflight checks',s);self.assertIn(__version__,s)
    def test_chinese_route(self):
        with urllib.request.urlopen(self.base+'/?lang=zh-CN') as r:s=r.read().decode();self.assertIn('lang="zh-CN"',s);self.assertIn('执行全部预检',s);self.assertIn(__version__,s)
    def test_nonce(self):
        ns=[]
        for path in ('/','/?lang=en'):
            with urllib.request.urlopen(self.base+path) as r:
                h=r.headers['Content-Security-Policy'];s=r.read().decode();n=re.search(r'<script nonce="([^"]+)"',s).group(1);self.assertIn(f"script-src 'nonce-{n}'",h);self.assertNotIn("script-src 'unsafe-inline'",h);self.assertNotEqual(n,self.token);ns.append(n)
        self.assertNotEqual(*ns)
    def test_structure_parity(self):
        a,b=Structure(),Structure();a.feed(files('claim_matrix').joinpath('ui.html').read_text(encoding='utf-8'));b.feed(files('claim_matrix').joinpath('ui.en.html').read_text(encoding='utf-8'));self.assertEqual(a.elements,b.elements)
    def test_structure_parity_non_utf8_default(self):
        from unittest.mock import patch
        from pathlib import Path
        original = Path.read_text
        def legacy_default(path, encoding=None, *args, **kwargs):
            return original(path, encoding or 'gbk', *args, **kwargs)
        with patch.object(Path, 'read_text', legacy_default):
            self.test_structure_parity()
    def test_duplicate_host(self):self.assertEqual(self.req([('Host','evil.invalid')])[0],403)
    def test_duplicate_origin(self):self.assertEqual(self.req([('Origin',self.base)])[0],403)
    def test_duplicate_token(self):self.assertEqual(self.req([('X-CM-Token',self.token)])[0],403)
    def test_nonascii_token(self):self.assertEqual(self.req([('X-CM-Token','é')],['X-CM-Token'])[0],403)
    def test_duplicate_length(self):self.assertEqual(self.req([('Content-Length','2')])[0],400)
    def test_missing_length(self):self.assertEqual(self.req(omit=['Content-Length'])[0],400)
    def test_transfer_encoding(self):self.assertEqual(self.req([('Transfer-Encoding','chunked')])[0],400)
    def test_invalid_length(self):self.assertEqual(self.req([('Content-Length','+2')],['Content-Length'])[0],400)
    def test_large_length(self):self.assertEqual(self.req([('Content-Length','99999999')],['Content-Length'])[0],413)
    def test_duplicate_type(self):self.assertEqual(self.req([('Content-Type','application/json')])[0],415)
    def test_normal_after_invalid(self):
        self.req([('X-CM-Token','é')],['X-CM-Token']);status,body=self.req();self.assertEqual(status,200);self.assertEqual(len(json.loads(body)['claims']),4)

class JSONSafety(unittest.TestCase):
    def test_exponent_overflow(self):
        from claim_matrix.engine import loads,InvalidMatrix
        with self.assertRaises(InvalidMatrix):loads('{"n":1e999}')
    def test_surrogate_key(self):
        from claim_matrix.engine import loads,InvalidMatrix
        with self.assertRaises(InvalidMatrix):loads(b'{"\\ud800":1}')
    def test_surrogate_value(self):
        from claim_matrix.engine import loads,InvalidMatrix
        with self.assertRaises(InvalidMatrix):loads(b'{"n":"\\udfff"}')
    def test_surrogate_sdk(self):
        from claim_matrix import Matrix,InvalidMatrix
        from claim_matrix.cli import demo
        d=demo();d['claims'][0]['owner']='\ud800'
        with self.assertRaises(InvalidMatrix):Matrix(d)
    def test_nesting_limit(self):
        from claim_matrix.engine import loads,InvalidMatrix
        with self.assertRaises(InvalidMatrix):loads('['*65+'0'+']'*65)
    def test_unicode_valid(self):
        from claim_matrix.engine import loads
        self.assertEqual(loads(b'"\\ud83d\\ude00"'),'😀')
    def test_non_string_input(self):
        from claim_matrix.engine import loads,InvalidMatrix
        with self.assertRaises(InvalidMatrix):loads(42)
