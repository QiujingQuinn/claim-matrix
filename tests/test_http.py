import unittest,threading,urllib.request,urllib.error,re,json
from claim_matrix.ui import make_server
class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server(0);cls.base=f'http://127.0.0.1:{cls.server.server_port}';cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        with urllib.request.urlopen(cls.base+'/',timeout=5) as response:cls.token=re.search(r"const token='([^']+)'",response.read().decode('utf-8')).group(1)
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def post(self,path,body,token=True,origin=True):
        r=urllib.request.Request(self.base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':self.base if origin else 'http://evil.invalid','X-CM-Token':self.token if token else 'bad'})
        with urllib.request.urlopen(r,timeout=5) as f:return json.load(f)
    def test_demo(self):self.assertEqual(len(self.post('/demo',{})['claims']),4)
    def test_audit(self):d=self.post('/demo',{});self.assertEqual(self.post('/audit',{'data':d})['block'],1)
    def test_invalid(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('/validate',{'data':{}})
        self.addCleanup(e.exception.close)
        self.assertEqual(e.exception.code,400)
    def test_token(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('/demo',{},token=False)
        self.addCleanup(e.exception.close)
        self.assertEqual(e.exception.code,403)
    def test_origin(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('/demo',{},origin=False)
        self.addCleanup(e.exception.close)
        self.assertEqual(e.exception.code,403)
    def test_bad_host(self):
        with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(urllib.request.Request(self.base+'/',headers={'Host':'evil.invalid'}))
        self.addCleanup(e.exception.close)
        self.assertEqual(e.exception.code,403)

    def test_open_duplicate(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('/open',{'raw':'{"as_of":"2026-12-08","as_of":"2026-12-09"}'})
        self.addCleanup(e.exception.close)
        self.assertEqual(e.exception.code,400)
    def test_open_valid(self):
        d=self.post('/demo',{});self.assertEqual(self.post('/open',{'raw':json.dumps(d)}),d)
