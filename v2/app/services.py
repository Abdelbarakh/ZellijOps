"""Three isolated loopback services. Fault injection is explicit and bounded."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import argparse,json,os,time,urllib.request,urllib.error,threading
from collections import Counter

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        role=self.server.role; status=200; start=time.monotonic()
        if self.path=="/healthz": body={"service":role,"status":"ok"}
        elif self.path=="/readyz":
            status=503 if self.server.fail else 200;body={"service":role,"ready":status==200}
        elif self.path=="/api/status" and role=="gateway":
            rows=[]
            for name,url in self.server.upstreams:
                t=time.monotonic()
                try:
                    with urllib.request.urlopen(url+"/readyz",timeout=1) as r: ok=r.status==200
                except (OSError,urllib.error.URLError): ok=False
                rows.append({"service":name,"ready":ok,"ms":round((time.monotonic()-t)*1000,2)})
            status=200 if all(x["ready"] for x in rows) else 503
            body={"services":rows,"ready":status==200}
        elif self.path=="/metrics":
            with self.server.lock: data="\n".join(f'zellijops_v2_requests_total{{service="{role}",status="{k}"}} {v}' for k,v in sorted(self.server.counts.items()))+"\n"
            return self.respond(200,data,"text/plain; version=0.0.4")
        else: status=404;body={"error":"not found"}
        self.respond(status,json.dumps(body),"application/json")
    def respond(self,status,data,mime):
        with self.server.lock:self.server.counts[status]+=1
        data=data.encode();self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)

def make(role,host="127.0.0.1",port=0,fail=False,upstreams=()):
    s=ThreadingHTTPServer((host,port),Handler);s.role=role;s.fail=fail;s.upstreams=upstreams;s.lock=threading.Lock();s.counts=Counter();return s
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("role",choices=["gateway","catalog","worker"]);p.add_argument("--port",type=int,required=True);p.add_argument("--host",default="127.0.0.1");p.add_argument("--fail",action="store_true");a=p.parse_args()
    ups=[("catalog",os.getenv("CATALOG_URL","http://127.0.0.1:8082")),("worker",os.getenv("WORKER_URL","http://127.0.0.1:8083"))]
    make(a.role,a.host,a.port,a.fail,ups).serve_forever()
