"""ASTRA local civilian disaster reconnaissance planning exercise."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone
import argparse, json, hashlib, webbrowser
from model import validate_points, shortlist, optimize
from research import research, key_from_disk
ROOT=Path(__file__).resolve().parent

class Workspace:
    def __init__(self):
        self.airports=json.loads((ROOT/'data/airports.json').read_text());self.counties=json.loads((ROOT/'data/florida.json').read_text());self.cache={};self.lock=Lock()
    def info(self):return {'airports':self.airports,'counties':self.counties,'key_configured':bool(key_from_disk()),'catalog_count':len(self.airports)}
    def plan(self,body):
        points=validate_points(body.get('points'));jetson=body.get('jetson');uas=body.get('uas');suitable=body.get('suitable');mode=body.get('mode')
        if mode not in ('live','catalog'):raise ValueError('Invalid planning mode.')
        if suitable is not True or type(jetson) is not int or type(uas) is not int or not 0<=jetson<=8 or not 0<=uas<=8 or not jetson+uas:raise ValueError('Select resources and confirm the research-only suitable-conditions assumption.')
        catalog=shortlist(points,self.airports)
        # Cache research by public candidate set + coarse priority summary, not resource count.
        cachekey=hashlib.sha256(json.dumps([catalog,sorted((p['area'],p['priority']) for p in points)],sort_keys=True).encode()).hexdigest()
        if mode=='live':
            with self.lock:
                if cachekey in self.cache: evidence={**self.cache[cachekey],'mode':'cached_grounded'}
                else:
                    evidence=research(points,catalog);self.cache[cachekey]=evidence
        else:evidence={'mode':'catalog_only','model':None,'sites':catalog,'sources':[],'queries':[],'usage':{}}
        plan=optimize(points,evidence['sites'],jetson,uas,suitable)
        return {'points':points,'resources':{'jetson':jetson,'uas':uas},'research':evidence,'plan':plan,'created':datetime.now(timezone.utc).isoformat()}

def handler(workspace):
    static={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/app.js':('app.js','text/javascript')}
    class H(BaseHTTPRequestHandler):
        def send(self,code,body,kind):
            self.send_response(code);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(body)
        def json(self,code,obj):self.send(code,json.dumps(obj,allow_nan=False).encode(),'application/json')
        def valid(self):return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        def do_GET(self):
            if not self.valid():return self.json(403,{'error':'Local host only.'})
            if self.path=='/api/info':return self.json(200,workspace.info())
            if self.path in static:
                p,t=static[self.path];return self.send(200,(ROOT/'web'/p).read_bytes(),t)
            return self.json(404,{'error':'Not found'})
        def do_POST(self):
            allowed=(f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}')
            if not self.valid() or self.headers.get('Origin') not in allowed or self.headers.get_content_type()!='application/json':return self.json(403,{'error':'Local application only.'})
            if self.path!='/api/plan':return self.json(404,{'error':'Not found'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<40000:raise ValueError('Invalid request size.')
                data=json.loads(self.rfile.read(n))
                if not isinstance(data,dict):raise ValueError('Invalid request.')
                return self.json(200,workspace.plan(data))
            except ValueError as exc:return self.json(400,{'error':str(exc)})
            except Exception:return self.json(500,{'error':'Unexpected local processing error. No retry was made.'})
        def log_message(self,*args):pass
    return H

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8502);p.add_argument('--no-browser',action='store_true');args=p.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),handler(Workspace()));url=f'http://127.0.0.1:{server.server_port}/';print('ASTRA: '+url+' (Ctrl+C to stop). No API calls on startup.',flush=True)
    if not args.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
