"""Small, dependency-free HTTP service; local learning lab, not a production server."""
from collections import Counter, deque
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
import json
import os
import threading
import time

STATIC = Path(__file__).parent / "static"
VERSION = "0.1.0"
BUCKETS = (.001, .005, .01, .025, .05, .1, .25, .5, 1, 2.5, 5)
ROUTES = {"/", "/style.css", "/app.js", "/logo.svg", "/healthz", "/readyz", "/metrics", "/api/status", "/api/probe"}
STATIC_FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/style.css": ("style.css", "text/css"), "/app.js": ("app.js", "application/javascript"), "/logo.svg": ("logo.svg", "image/svg+xml")}


class Telemetry:
    def __init__(self):
        self.started = time.monotonic()
        self.lock = threading.Lock()
        self.requests = Counter()
        self.buckets = Counter()
        self.duration = 0.0
        self.probes = deque(maxlen=40)

    def record(self, path, status, seconds):
        with self.lock:
            self.requests[(path, status)] += 1
            self.duration += seconds
            for b in BUCKETS:
                if seconds <= b:
                    self.buckets[b] += 1
            if path == "/api/probe":
                self.probes.append({"at": round(time.time(), 3), "ms": round(seconds * 1000, 3)})

    def snapshot(self):
        with self.lock:
            total = sum(self.requests.values())
            errors = sum(n for (_, code), n in self.requests.items() if code >= 400)
            return {"version": VERSION, "uptime_seconds": int(time.monotonic() - self.started),
                    "requests": total, "errors": errors, "average_ms": round(self.duration * 1000 / total, 3) if total else None,
                    "routes": [{"route": route, "status": code, "count": n} for (route, code), n in sorted(self.requests.items())],
                    "probes": list(self.probes)}

    def prometheus(self):
        with self.lock:
            out = ["# HELP zellijops_http_requests_total Completed HTTP requests.",
                   "# TYPE zellijops_http_requests_total counter"]
            out += [f'zellijops_http_requests_total{{route="{r}",status="{s}"}} {n}' for (r, s), n in sorted(self.requests.items())]
            out += ["# HELP zellijops_http_duration_seconds End-to-end handler duration.",
                    "# TYPE zellijops_http_duration_seconds histogram"]
            out += [f'zellijops_http_duration_seconds_bucket{{le="{b}"}} {self.buckets[b]}' for b in BUCKETS]
            total = sum(self.requests.values())
            out += [f'zellijops_http_duration_seconds_bucket{{le="+Inf"}} {total}',
                    f'zellijops_http_duration_seconds_count {total}', f'zellijops_http_duration_seconds_sum {self.duration}',
                    "# TYPE zellijops_uptime_seconds gauge", f'zellijops_uptime_seconds {time.monotonic() - self.started}']
            return "\n".join(out) + "\n"


class Handler(BaseHTTPRequestHandler):
    server_version = "ZellijOps"
    sys_version = ""

    def log_message(self, fmt, *args):
        # Never log arbitrary URL strings or query parameters.
        pass

    def send(self, code, payload, content_type):
        data = payload.encode() if isinstance(payload, str) else payload
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def json(self, code, value):
        self.send(code, json.dumps(value, separators=(",", ":")), "application/json")

    def do_GET(self):
        start = time.monotonic()
        path = urlsplit(self.path).path
        label = path if path in ROUTES else "/other"
        code = 200
        try:
            if path in STATIC_FILES:
                name, mime = STATIC_FILES[path]
                self.send(code, (STATIC / name).read_bytes(), mime)
            elif path in ("/healthz", "/readyz"):
                self.json(code, {"status": "ok"})
            elif path == "/api/probe":
                self.json(code, {"status": "ok", "version": VERSION})
            elif path == "/api/status":
                self.json(code, self.server.telemetry.snapshot())
            elif path == "/metrics":
                self.send(code, self.server.telemetry.prometheus(), "text/plain; version=0.0.4; charset=utf-8")
            else:
                code = 404
                self.json(code, {"error": "not found"})
        except (BrokenPipeError, ConnectionResetError):
            code = 499
        finally:
            # Dashboard polling, scrape and browser asset loads do not inflate service counters.
            if label not in {"/api/status", "/metrics", "/", "/style.css", "/app.js", "/logo.svg"}:
                self.server.telemetry.record(label, code, time.monotonic() - start)

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        self.json(405, {"error": "method not allowed"})
        self.server.telemetry.record("/other", 405, 0.0)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, address):
        self.telemetry = Telemetry()
        super().__init__(address, Handler)


if __name__ == "__main__":
    with Server((os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8080")))) as server:
        print(f"ZellijOps listening on {server.server_address}", flush=True)
        server.serve_forever()
