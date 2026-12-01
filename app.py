"""ASTRA local civilian disaster reconnaissance planning exercise."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone
import argparse, json, hashlib, webbrowser, secrets, os
from cloud_runtime import hosted, allowed_origins, valid_host
from model import validate_points, shortlist, optimize
from research import research, key_from_disk, cloud_project, MissingGrounding
from facilities import user_references, home_comparison, county_at
from fleet import distributed_plan, validate_rounds
from automatic_sites import resolve_leads, geocode
from case_study import MILTON
from priority_areas import CONTEXT
from coverage_research import public_region, gaps, merge
from concern_zones import build_zones, screen, reason, LINK_KM
ROOT=Path(__file__).resolve().parent

class Workspace:
    def __init__(self):
        self.airports=[a for a in json.loads((ROOT/'data/airports.json').read_text()) if a['id'] != 'HST'];self.counties=json.loads((ROOT/'data/florida.json').read_text());self.cache={};self.lock=Lock();self.exports={};self.address_cache={}
    def info(self):return {'airports':self.airports,'counties':self.counties,'key_configured':bool(cloud_project() or key_from_disk()),'provider':'google_cloud' if cloud_project() else 'gemini_developer_api','catalog_count':len(self.airports),'hosted':hosted(),'milton_case':MILTON,'priority_context':CONTEXT,'concern_link_km':LINK_KM}
    def plan(self,body):
        points=validate_points(body.get('points'));jetson=body.get('jetson');uas=body.get('uas');suitable=body.get('suitable');mode=body.get('mode')
        rounds=body.get('rounds',1);validate_rounds(rounds)
        if mode not in ('live','live_catalog','catalog'):raise ValueError('Invalid planning mode.')
        if suitable is not True or type(jetson) is not int or type(uas) is not int or not 0<=jetson<=8 or not 0<=uas<=8 or not jetson+uas:raise ValueError('Select resources and confirm the research-only suitable-conditions assumption.')
        max_sites=body.get('max_sites')
        if max_sites is not None and (type(max_sites) is not int or not 1<=max_sites<=8):raise ValueError('Maximum staging sites must be 1–8 or unrestricted.')
        require_all=body.get('require_all',False)
        if type(require_all) is not bool:raise ValueError('Invalid coverage requirement.')
        avoid_red=body.get('avoid_red',False)
        if type(avoid_red) is not bool:raise ValueError('Invalid staging exclusion preference.')
        case=MILTON if body.get('study_region')==MILTON['id'] else None
        for point in points:
            area=county_at(point['lat'],point['lon'],self.counties)
            if not area:raise ValueError('A marked place is outside mapped Florida counties.')
            point['area']=area
            if case and area=='Lee County':
                point['study_region']=case['id']
                sample=next((x for x in case['points'] if abs(x['lat']-point['lat'])<1e-6 and abs(x['lon']-point['lon'])<1e-6),None)
                if sample:point['label']=sample['label']
            if body.get('study_region')=='east_polk' and area=='Polk County':point['study_region']='east_polk'
        for point in points:point['research_region']=public_region(point,self.counties)
        zones=build_zones(points,self.counties)
        home,coordination,custom=user_references(body,self.counties)
        only_reviewed=body.get('only_reviewed',False)
        if type(only_reviewed) is not bool:raise ValueError('Invalid site comparison preference.')
        if only_reviewed and not (home or custom):raise ValueError('Add a home base or a possible staging site before limiting the comparison to your own sites.')
        catalog=[{**a,"type":"airport","origin":"public_catalog"} for a in shortlist(points,self.airports)]
        # Cache research by public candidate set + coarse priority summary, not resource count.
        cachekey=hashlib.sha256(json.dumps([cloud_project(),mode,catalog,sorted((p['research_region'],p['priority']) for p in points),body.get("study_region"),avoid_red,"facility-discovery-v7-concern-screen"],sort_keys=True).encode()).hexdigest()
        fresh=False
        if mode in ('live','live_catalog'):
            with self.lock:
                if cachekey in self.cache: evidence={**self.cache[cachekey],'mode':'cached_grounded' if mode=='live' else 'cached_catalog_ai'}
                else:
                    try:
                        evidence=research(points,catalog,grounded=mode=='live')
                    except MissingGrounding as exc:
                        if mode!='live':raise
                        # Web discovery failed, but Gemini is reachable. Use a separate
                        # source-bounded AI analysis. Never recycle uncited web claims.
                        # No silent local-only success; a failed AI call stops the run.
                        evidence=research(points,catalog,grounded=False)
                        previous=exc.usage.get('attempts',[])
                        evidence={**evidence,'web_research_unavailable':True,
                            'warning':'Gemini analyzed the supplied facility catalog, but web research returned no citations. No newly discovered sites were accepted.',
                            'request_count':len(previous)+evidence.get('request_count',1),
                            'usage_attempts':previous+evidence.get('usage_attempts',[evidence.get('usage',{})]),
                            'diagnostics':exc.usage.get('diagnostics',[])+evidence.get('diagnostics',[])}
                        # Do not cache this fallback as successful grounded research.
                    else:
                        fresh=True
                        self.cache[cachekey]=evidence
                        if hosted() and len(self.cache)>64:self.cache.pop(next(iter(self.cache)))
        else:evidence={'mode':'catalog_only','model':None,'sites':catalog,'sources':[],'queries':[],'usage':{}}
        # User-supplied references are never passed to the provider, nor cached with public research.
        # Grounded research enriches the geographical shortlist, never deletes it.
        # The explicit catalog-AI fallback retains its own AI-selected subset.
        researched_count=len(evidence['sites']) if evidence.get('model') else 0
        researched={a['id']:a for a in evidence['sites']}
        if evidence['mode'] in ('live_grounded','cached_grounded'):
            public=[{**a,**researched.get(a['id'],{}),
                'candidate_basis':'Gemini researched' if a['id'] in researched else 'Local geographic shortlist'} for a in catalog]
        else:
            public=[{**a,'candidate_basis':'Gemini catalog selection' if evidence.get('model') else 'Local geographic shortlist'} for a in (evidence['sites'] or catalog)]
        user=[{**a,'candidate_basis':'Your home base' if a['id']=='HOME' else 'Your reviewed staging site'} for a in ([home] if home else [])+custom]
        leads=evidence.get('suggestions',[])
        for a in user:
            lead=next((l for l in leads if l.get('name','').strip().casefold()==a['name'].casefold() and l.get('type')==a['type']),None)
            if lead:
                a['candidate_basis']='Gemini lead / user-marked location'
                a['research_note']=lead['note']+' User-marked coordinates; facility access and suitability are not independently verified.'
        # Only source-linked address matches enter automatically. User overrides are retained.
        def cached_lookup(address):
            if address not in self.address_cache:
                match=geocode(address)
                if match:
                    self.address_cache[address]=match
                    if hosted() and len(self.address_cache)>512:self.address_cache.pop(next(iter(self.address_cache)))
                return match
            return self.address_cache[address]
        auto,lead_status=resolve_leads(leads,points,self.counties,user if only_reviewed else public+user,lookup=cached_lookup,enabled=not only_reviewed and evidence['mode'] in ('live_grounded','cached_grounded'))
        combined=user if only_reviewed else public+user+auto
        # One bounded additional public-information pass, only if the original
        # candidate set has geographic gaps. Do not weaken aircraft limits.
        # Reuse an unchanged research result within this active session.
        eligible,excluded=screen(combined,zones,self.counties,avoid_red)
        missing=gaps(points,eligible,jetson,uas)
        target_gap=bool(missing) and (avoid_red or require_all or sum(p['weight'] for p in missing)>.1*sum(p['weight'] for p in points))
        if (fresh and mode=='live' and not only_reviewed and target_gap and evidence.get('provider')
                and evidence['mode']=='live_grounded' and evidence.get('request_count',1)<3):
            before=sum(p['weight'] for p in missing)
            original_names=[l['name'] for l in leads]
            details={'attempted':True,'regions':sorted({p['research_region'] for p in missing}),
                     'initial_unreachable_weight':before,'additional_sites':0}
            try:
                extra=research(missing,catalog,grounded=True,gap_focus=True,prior_names=original_names)
                merged=merge(evidence,extra)
                researched={a['id']:a for a in merged['sites']}
                public=[{**a,**researched.get(a['id'],{}),'candidate_basis':'Gemini researched' if a['id'] in researched else 'Local geographic shortlist'} for a in catalog]
                new_auto,new_status=resolve_leads(merged['suggestions'],points,self.counties,public+user,lookup=cached_lookup)
                candidate_set=public+user+new_auto
                new_eligible,new_excluded=screen(candidate_set,zones,self.counties,avoid_red)
                after=sum(p['weight'] for p in gaps(points,new_eligible,jetson,uas))
                if after>before:raise ValueError('Supplemental comparison lost a previous reachable reference.')
                details.update(additional_sites=max(0,len(new_auto)-len(auto)),status='completed',final_unreachable_weight=after)
                evidence=merged;auto,lead_status,combined=new_auto,new_status,candidate_set
                researched_count=len(merged['sites'])
                eligible,excluded=new_eligible,new_excluded
            except ValueError as exc:
                details.update(status='unavailable',final_unreachable_weight=before)
                evidence={**evidence,'warning':'Additional Gemini research was unavailable; the original comparison was retained. No retry was made.',
                          'request_count':evidence.get('request_count',1)+1,
                          'diagnostics':evidence.get('diagnostics',[])+[{'search_enabled':True,'status':'additional research unavailable'}]}
                if isinstance(exc,MissingGrounding):
                    evidence['usage_attempts']=evidence.get('usage_attempts',[])+exc.usage.get('attempts',[])
            evidence={**evidence,'gap_research':details}
            with self.lock:self.cache[cachekey]=evidence
        excluded_by_id={x['id']:x for x in excluded}
        lead_status=[{**l,'status':'excluded','resolution_note':excluded_by_id[l['candidate_id']]['exclusion_reason']+'; not eligible in this simulation.'} if l.get('candidate_id') in excluded_by_id else l for l in lead_status]
        evidence={**evidence,'sites':eligible,'excluded_sites':excluded,'suggestions':lead_status,'auto_candidate_count':sum(s['id'] not in excluded_by_id for s in auto),'researched_catalog_count':researched_count,
                  'local_candidate_count':0 if only_reviewed else len(public),'user_candidate_count':len(user),'only_reviewed':only_reviewed}
        if evidence.get('model') and not researched_count and not auto and not only_reviewed:
            evidence['warning']='Gemini found leads, but none could be automatically located from a source-linked public address. The comparison uses the other eligible references; unresolved leads remain available for manual review.'
        plan=distributed_plan(points,eligible,jetson,uas,suitable,rounds,require_all=require_all,max_sites=max_sites)
        rounds=plan['rounds']
        baseline=home_comparison(points,home,jetson*rounds,uas*rounds) if not home or home['id'] not in excluded_by_id else {'reduced_weight':0,'nominal_weight':0,'count':0,'assignments':[],'excluded':True}
        coordination_warning=reason(coordination,zones,self.counties) if coordination and avoid_red else None
        result={'concern_policy':{'enabled':avoid_red,'radius_km':2.0,'link_km':LINK_KM,'hulls':[{'ring':z['hull'],'point_ids':[p['id'] for p in z['points']]} for z in zones if z['hull']],'excluded_count':len(excluded),'coordination_warning':coordination_warning},'priority_context':CONTEXT,'case_study':{k:v for k,v in case.items() if k!='points'} if case else None,'home':home,'coordination':coordination,'home_comparison':baseline,'custom_facilities':custom,'points':points,'resources':{'jetson':jetson,'uas':uas,'rounds':rounds},'research':evidence,'plan':plan,'created':datetime.now(timezone.utc).isoformat()}
        export_id=secrets.token_urlsafe(18)
        result['export_id']=export_id
        with self.lock:
            self.exports[export_id]=result
            while len(self.exports)>20:self.exports.pop(next(iter(self.exports)))
        return result

def handler(workspace):
    static={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/app.js':('app.js','text/javascript')}
    class H(BaseHTTPRequestHandler):
        def send(self,code,body,kind):
            self.send_response(code);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','strict-origin-when-cross-origin');self.end_headers();self.wfile.write(body)
        def json(self,code,obj):self.send(code,json.dumps(obj,allow_nan=False).encode(),'application/json')
        def valid(self):return valid_host(self.headers.get('Host'),self.server.server_port)
        def do_GET(self):
            path = self.path.partition('?')[0]
            if not self.valid():return self.json(403,{'error':'Host is not configured for this ASTRA service.'})
            if path.startswith('/api/pdf/'):
                result=workspace.exports.get(path.removeprefix('/api/pdf/'))
                if result is None:return self.json(404,{'error':'Generate a fresh plan before exporting.'})
                try:
                    from plan_pdf import build_pdf
                    pdf=build_pdf(result,workspace.counties)
                except ImportError:return self.json(503,{'error':'Install PDF support: python -m pip install reportlab'})
                except Exception:return self.json(500,{'error':'PDF export failed.'})
                self.send_response(200);self.send_header('Content-Type','application/pdf');self.send_header('Content-Disposition','attachment; filename=astra-response-plan.pdf');self.send_header('Content-Length',str(len(pdf)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(pdf);return
            if path=='/api/info':return self.json(200,workspace.info())
            if path in static:
                p,t=static[path];return self.send(200,(ROOT/'web'/p).read_bytes(),t)
            return self.json(404,{'error':'Not found'})
        def do_POST(self):
            allowed=allowed_origins(self.server.server_port)
            if not self.valid() or self.headers.get('Origin') not in allowed or self.headers.get_content_type()!='application/json':return self.json(403,{'error':'Same-origin application requests only.'})
            if self.path!='/api/plan':return self.json(404,{'error':'Not found'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<40000:raise ValueError('Invalid request size.')
                data=json.loads(self.rfile.read(n))
                if not isinstance(data,dict):raise ValueError('Invalid request.')
                return self.json(200,workspace.plan(data))
            except ValueError as exc:return self.json(400,{'error':str(exc)})
            except Exception:return self.json(500,{'error':'Unexpected processing error. No retry was made.'})
        def log_message(self,*args):pass
    return H

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=int(os.environ.get('PORT','8502')) if hosted() else 8502);p.add_argument('--no-browser',action='store_true');args=p.parse_args()
    if hosted() and not cloud_project():raise SystemExit('Set ASTRA_VERTEX_PROJECT for the hosted service.')
    server=ThreadingHTTPServer(('0.0.0.0' if hosted() else '127.0.0.1',args.port),handler(Workspace()));url=f'http://127.0.0.1:{server.server_port}/';print('ASTRA listening on port '+str(server.server_port)+'. No API calls on startup.',flush=True)
    if not hosted() and not args.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
