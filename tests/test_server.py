import http.client
import json
import threading
import unittest
from app.server import Server, Telemetry


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.server = Server(("127.0.0.1", 0))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, path, method="GET"):
        c = http.client.HTTPConnection(*self.server.server_address, timeout=3)
        try:
            c.request(method, path)
            r = c.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        finally:
            c.close()

    def test_health_readiness(self):
        for route in ["/healthz", "/readyz"]:
            code, body, _ = self.call(route)
            self.assertEqual(code, 200)
            self.assertEqual(json.loads(body), {"status": "ok"})

    def test_dashboard_and_security_headers(self):
        code, body, headers = self.call("/")
        self.assertEqual(code, 200)
        self.assertIn(b"ZellijOps", body)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        for path in ["/app.js", "/style.css", "/logo.svg"]:
            self.assertEqual(self.call(path)[0], 200)

    def test_probe_and_counters(self):
        self.assertEqual(self.call("/api/probe")[0], 200)
        self.assertEqual(self.call("/api/probe")[0], 200)
        data = json.loads(self.call("/api/status")[1])
        self.assertEqual(data["requests"], 2)
        self.assertEqual(len(data["probes"]), 2)
        self.assertEqual(data["errors"], 0)

    def test_polling_excluded(self):
        for _ in range(3):
            self.call("/api/status")
            self.call("/metrics")
        self.assertEqual(json.loads(self.call("/api/status")[1])["requests"], 0)

    def test_metrics_format(self):
        self.call("/healthz")
        body = self.call("/metrics")[1].decode()
        self.assertIn('zellijops_http_requests_total{route="/healthz",status="200"} 1', body)
        self.assertIn('zellijops_http_duration_seconds_bucket{le="+Inf"} 1', body)

    def test_unknown_paths_not_metric_labels(self):
        self.assertEqual(self.call("/secret?private=abc")[0], 404)
        self.assertEqual(self.call("/../server.py")[0], 404)
        body = self.call("/metrics")[1]
        self.assertNotIn(b"secret", body)
        self.assertNotIn(b"private", body)
        self.assertIn(b'route="/other"', body)

    def test_post_rejected(self):
        self.assertEqual(self.call("/api/probe", "POST")[0], 405)

    def test_bounded_probe_history(self):
        t = Telemetry()
        for _ in range(200):
            t.record("/api/probe", 200, .001)
        self.assertEqual(len(t.snapshot()["probes"]), 40)
        self.assertEqual(t.snapshot()["requests"], 200)


if __name__ == "__main__":
    unittest.main()
