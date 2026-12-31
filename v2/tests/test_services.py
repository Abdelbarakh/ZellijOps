import unittest,json,threading,urllib.request,urllib.error
from v2.app.services import make
class Services(unittest.TestCase):
    def setUp(self):
        self.servers=[]
        self.catalog=self.start("catalog")
        self.worker=self.start("worker")
        self.gateway=self.start("gateway",upstreams=[("catalog",self.url(self.catalog)),("worker",self.url(self.worker))])
    def start(self,role,**kw):
        s=make(role,**kw);self.servers.append(s);threading.Thread(target=s.serve_forever,daemon=True).start();return s
    def url(self,s):return f"http://127.0.0.1:{s.server_port}"
    def request(self,path):
        try:return urllib.request.urlopen(self.url(self.gateway)+path,timeout=3)
        except urllib.error.HTTPError as e:return e
    def test_recovery(self):
        with self.request("/api/status") as r:self.assertEqual(r.status,200);self.assertEqual(len(json.load(r)["services"]),2)
        self.worker.fail=True
        with self.request("/api/status") as r:self.assertEqual(r.status,503);self.assertFalse(json.load(r)["ready"])
        self.worker.fail=False
        with self.request("/api/status") as r:self.assertEqual(r.status,200)
        with self.request("/metrics") as r:self.assertIn(b'status="503"',r.read())
    def test_unknown(self):
        with self.request("/not-a-route") as r:self.assertEqual(r.status,404)
    def tearDown(self):
        for s in reversed(self.servers):s.shutdown();s.server_close()
