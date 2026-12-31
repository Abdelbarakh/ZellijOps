"""Live endpoint checks; exits nonzero if the service fails."""
import json
import sys
import urllib.request

base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"

def get(path):
    with urllib.request.urlopen(base+path, timeout=5) as res:
        assert res.status == 200
        return res.read()

for path in ("/healthz", "/readyz", "/api/probe"):
    assert json.loads(get(path))["status"] == "ok"
assert b"ZellijOps" in get("/")
assert b"zellijops_http_requests_total" in get("/metrics")
assert json.loads(get("/api/status"))["requests"] >= 3
print("Live HTTP smoke check passed")
