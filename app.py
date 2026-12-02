"""ASTRA local civilian disaster reconnaissance planning exercise."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone
import argparse, json, hashlib, webbrowser, secrets, os
from cloud_runtime import hosted, allowed_origins, valid_host
from model import validate_points, shortlist, optimize, PROFILES as LOCAL_PROFILES, radius
from research import research, key_from_disk, cloud_project, MissingGrounding
from facilities import user_references, home_comparison, county_at
from fleet import distributed_plan, validate_rounds
from automatic_sites import resolve_leads, geocode
from case_study import MILTON
from priority_areas import CONTEXT
from coverage_research import public_region, gaps, merge
from concern_zones import build_zones, screen, reason, LINK_KM
import storm_replay as storm
import county_scenario as county_mode
import aircraft_library
import fleet_v4
from resource_analysis import analyze as analyze_resources
from bridge_inventory import BridgeInventory
from capacity_preview import make_preview
from research_recovery import failed_passes, recover
ROOT=Path(__file__).resolve().parent

class Workspace:
    def __init__(self, cache_path=None):
        self.cache_path=Path(cache_path) if cache_path is not None else None
        self.airports=[a for a in json.loads((ROOT/'data/airports.json').read_text()) if a['id'] != 'HST'];self.counties=json.loads((ROOT/'data/florida.json').read_text());self.cache={};self.lock=Lock();self.exports={};self.address_cache={};self.bridge_cache={};self.bridge_inventory=BridgeInventory()
        if self.cache_path:
            try:
                saved=json.loads(self.cache_path.read_text())
                if saved.get('version')==1:
                    self.cache={k:v for k,v in saved.get('research',{}).items() if isinstance(v,dict) and v.get('mode')=='live_grounded' and v.get('sources')}
                    self.address_cache=saved.get('addresses',{})
                    self.bridge_cache=saved.get('bridges',{})
            except (OSError,ValueError,AttributeError,TypeError):pass
    def save_research(self):
        # Local-only, public provider records and public address matches; no user locations or credentials.
        if not self.cache_path:return
        path=self.cache_path;temp=path.with_suffix('.json.tmp')
        try:
            payload={'version':1,'research':{k:v for k,v in list(self.cache.items())[-32:] if v.get('mode')=='live_grounded' and v.get('sources')},'addresses':dict(list(self.address_cache.items())[-512:]),'bridges':dict(list(self.bridge_cache.items())[-512:])}
            with os.fdopen(os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),'w') as f:json.dump(payload,f,ensure_ascii=False)
            os.replace(temp,path)
        except OSError:
            try:temp.unlink(missing_ok=True)
            except OSError:pass
    def info(self):return {'airports':self.airports,'counties':self.counties,'key_configured':bool(cloud_project() or key_from_disk()),'provider':'google_cloud' if cloud_project() else 'gemini_developer_api','catalog_count':len(self.airports),'hosted':hosted(),'milton_case':MILTON,'storm_replay':{k:v for k,v in storm.replay(self.counties).items() if k!='research_samples'},'priority_context':CONTEXT,'concern_link_km':LINK_KM,'version':'4.0','fleet_profiles':aircraft_library.PROFILES}
    def plan(self,body):
        replay=storm.replay(self.counties) if body.get('study_region')=='milton_replay' else None
        county_selection=body.get('county_priorities') if body.get('study_region')=='county_plan' else None
        manual=county_mode.build(county_selection,self.counties) if body.get('study_region')=='county_plan' else None
        historical=replay
        replay=replay or manual
        v4='fleet_counts' in body
        caps=aircraft_library.validate(body['fleet_counts']) if v4 else None
        profiles=aircraft_library.PROFILES if v4 else storm.PROFILES if replay else LOCAL_PROFILES
        active_profiles={k:profiles[k] for k in caps if caps[k]} if v4 else profiles
        points=list(manual['research_samples']) if manual else validate_points(replay['research_samples'] if replay else body.get('points'));jetson=body.get('jetson');uas=body.get('uas');suitable=body.get('suitable');mode=body.get('mode')
        refresh_research=body.get('refresh_research',False)
        if type(refresh_research) is not bool:raise ValueError('Invalid research refresh preference.')
        rounds=body.get('rounds',1);validate_rounds(rounds)
        if mode not in ('live','live_catalog','catalog'):raise ValueError('Invalid planning mode.')
        if suitable is not True or (not v4 and (type(jetson) is not int or type(uas) is not int or not 0<=jetson<=8 or not 0<=uas<=8 or not jetson+uas)):raise ValueError('Select resources and confirm the research-only suitable-conditions assumption.')
        max_sites=body.get('max_sites')
        if max_sites is not None and (type(max_sites) is not int or not 1<=max_sites<=8):raise ValueError('Maximum staging sites must be 1–8 or unrestricted.')
        require_all=body.get('require_all',False)
        if type(require_all) is not bool:raise ValueError('Invalid coverage requirement.')
        avoid_red=body.get('avoid_red',False)
        if type(avoid_red) is not bool:raise ValueError('Invalid staging exclusion preference.')
        case=replay or (MILTON if body.get('study_region')==MILTON['id'] else None)
        if replay:
            if mode!='live':raise ValueError('County and historical planning requires grounded Gemini research to discover named assessment references. Use Run simulation; unchanged research is reused automatically.')
            avoid_red=True
            if not manual:
                for p,q in zip(points,replay['research_samples']):p.update(label=q['label'],task_kind=q['task_kind'],study_region=replay['id'])
        for point in points:
            area=point['area'] if manual else county_at(point['lat'],point['lon'],self.counties)
            if not area:raise ValueError('A marked place is outside mapped Florida counties.')
            point['area']=area
            if case and not replay and area=='Lee County':
                point['study_region']=case['id']
                sample=next((x for x in case['points'] if abs(x['lat']-point['lat'])<1e-6 and abs(x['lon']-point['lon'])<1e-6),None)
                if sample:point['label']=sample['label']
            if body.get('study_region')=='east_polk' and area=='Polk County':point['study_region']='east_polk'
        for point in points:point['research_region']=point['area'] if replay else public_region(point,self.counties)
        zones=[] if manual else build_zones(points,self.counties)
        def regional_screen(sites):
            return county_mode.screen(sites,self.counties,county_selection) if manual else storm.screen(sites,self.counties)
        home,coordination,custom=user_references(body,self.counties)
        only_reviewed=body.get('only_reviewed',False)
        if type(only_reviewed) is not bool:raise ValueError('Invalid site comparison preference.')
        if only_reviewed and not (home or custom):raise ValueError('Add a home base or a possible staging site before limiting the comparison to your own sites.')
        pre_screen_count=0
        if replay:
            # Use only lower-concern civilian catalog references in the initial pool.
            safe_pool,screened_catalog=regional_screen(self.airports)
            pre_screen_count=len(screened_catalog)
            catalog=[{**a,'type':'airport','origin':'public_catalog'} for a in shortlist(points,safe_pool,limit=12,profiles=active_profiles)] if safe_pool else []
        else:catalog=[{**a,"type":"airport","origin":"public_catalog"} for a in shortlist(points,self.airports,profiles=active_profiles)]
        # Cache research by public candidate set + coarse priority summary, not resource count.
        cache_tail=[sorted((p['research_region'],p['priority']) for p in points),body.get('study_region'),avoid_red]
        def cache_key(items,version):return hashlib.sha256(json.dumps([cloud_project(),mode,items,*cache_tail,version],sort_keys=True).encode()).hexdigest()
        focused=v4 and bool(replay)
        cachekey=cache_key([] if focused else catalog,'facility-discovery-v4-focused' if focused else 'facility-discovery-v11-county-balanced')
        legacy_key=None
        if focused:
            old_catalog=[{**a,'type':'airport','origin':'public_catalog'} for a in shortlist(points,safe_pool,limit=12,profiles=storm.PROFILES)] if safe_pool else []
            legacy_key=cache_key(old_catalog,'facility-discovery-v11-county-balanced')
        fresh=False
        recovery_attempted=False
        previous_research=None
        if mode in ('live','live_catalog'):
            with self.lock:
                previous_research=self.cache.get(cachekey) or (self.cache.get(legacy_key) if legacy_key else None)
                if cachekey in self.cache and not refresh_research: evidence={**self.cache[cachekey],'mode':'cached_grounded' if mode=='live' else 'cached_catalog_ai','current_request_count':0}
                elif focused and mode=='live' and refresh_research and failed_passes(previous_research):
                    recovery_attempted=True
                    evidence,fresh=recover(points,catalog,previous_research,research)
                    if fresh:evidence['research_saved_at']=datetime.now(timezone.utc).isoformat()
                else:
                    try:
                        evidence=research(points,catalog,grounded=mode=='live',**({'focused':True} if focused else {}))
                    except MissingGrounding as exc:
                        if mode!='live' or replay:
                            if previous_research and mode=='live':
                                evidence={**previous_research,'mode':'cached_grounded','current_request_count':len(exc.usage.get('diagnostics',[])),'warning':'Live research returned no citations; using saved Gemini research for this exact scenario.'}
                            else:raise
                        else:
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
                    except ValueError as exc:
                        if not previous_research or mode!='live':raise
                        else:evidence={**previous_research,'mode':'cached_grounded','current_request_count':len(getattr(exc,'research_attempts',[])),'warning':'Live refresh failed; using previously saved Gemini research for this exact scenario. '+str(exc)[:350], 'refresh_diagnostics':getattr(exc,'research_attempts',[])}
                    else:
                        fresh=True
                        if focused and previous_research:
                            # Preserve source-linked identities from the exact same scenario.
                            evidence=merge(evidence,previous_research,limit=48) | {k:v for k,v in evidence.items() if k not in ('sites','suggestions','sources','queries','models')}
                            evidence['warning']=' '.join(filter(None,[evidence.get('warning'),'Previously saved source-linked findings for this scenario were also retained.']))
                        evidence={**evidence,'research_saved_at':datetime.now(timezone.utc).isoformat()}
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
        def cached_bridge(code):
            if code not in self.bridge_cache:
                match=self.bridge_inventory.lookup(code)
                if match:self.bridge_cache[code]=match
                return match
            return self.bridge_cache[code]
        # Critical assessment leads are not staging candidates, even in catalog fallback.
        base_points=list(points)
        def targets_from(items):
            if not replay:return [],[]
            return storm.critical_targets(items,[],self.counties,cached_lookup,cached_bridge,priority_for=(lambda c:county_selection.get(c.removesuffix(' County'))) if manual else None)
        def resolve(items):
            target_points,target_audit=targets_from(items)
            staging=[l for l in items if l.get('type') not in storm.CRITICAL_TYPES]
            auto,status=resolve_leads(staging,base_points,self.counties,user if only_reviewed else public+user,lookup=cached_lookup,enabled=not only_reviewed and evidence['mode'] in ('live_grounded','cached_grounded'),max_distance=250 if replay else 35)
            return auto,status+target_audit,target_points if replay else base_points+target_points
        def apply_screen(sites):
            return regional_screen(sites) if replay else screen(sites,zones,self.counties,avoid_red)
        auto,lead_status,points=resolve(leads)
        combined=user if only_reviewed else public+user+auto
        # One bounded additional public-information pass, only if the original
        # candidate set has geographic gaps. Do not weaken aircraft limits.
        # Reuse an unchanged research result within this active session.
        eligible,excluded=apply_screen(combined)
        def gap_points(ps,ss):
            return [p for p in ps if not any(n and fleet_v4.reachable(p,a,k) for k,n in caps.items() for a in ss)] if v4 else gaps(ps,ss,jetson,uas,profiles)
        missing=gap_points(points,eligible)
        target_gap=(bool(missing) and (avoid_red or require_all or sum(p['weight'] for p in missing)>.1*sum(p['weight'] for p in points))) or bool(replay)
        if (fresh and not recovery_attempted and mode=='live' and (not only_reviewed or replay) and target_gap and evidence.get('provider')
                and evidence['mode']=='live_grounded' and not evidence.get('provider_blocked') and evidence.get('request_count',1)<3):
            before=sum(p['weight'] for p in missing)
            original_names=[l['name'] for l in leads]
            details={'attempted':True,'regions':sorted({p['research_region'] for p in missing}),
                     'initial_unreachable_weight':before,'comparison_total_weight':sum(p['weight'] for p in points),'additional_sites':0}
            if replay:details.update(initial_assessment_count=len(points),final_assessment_count=len(points))
            try:
                unrepresented=sorted({p['research_region'] for p in base_points}-{p['area'] for p in points}) if replay else []
                extra=research(base_points if replay else (missing or base_points),catalog,grounded=True,gap_focus=True,prior_names=original_names,**({'unrepresented':unrepresented,**({'focused':True} if focused else {})} if replay else {}))
                merged=merge(evidence,extra,limit=48) if replay else merge(evidence,extra)
                if replay:
                    merged['research_pass_failures']=evidence.get('research_pass_failures',[])+extra.get('research_pass_failures',[])
                    merged['research_passes']=evidence.get('research_passes',[])+extra.get('research_passes',[])
                    merged['warning']='; '.join(x for x in (evidence.get('warning'),extra.get('warning')) if x)
                    merged['provider_blocked']=extra.get('provider_blocked',False)
                researched={a['id']:a for a in merged['sites']}
                public=[{**a,**researched.get(a['id'],{}),'candidate_basis':'Gemini researched' if a['id'] in researched else 'Local geographic shortlist'} for a in catalog]
                new_auto,new_status,new_points=resolve(merged['suggestions'])
                candidate_set=user if only_reviewed else public+user+new_auto
                new_eligible,new_excluded=apply_screen(candidate_set)
                after=sum(p['weight'] for p in gap_points(points,new_eligible))
                if after>before:raise ValueError('Supplemental comparison lost a previous reachable reference.')
                details.update(additional_sites=max(0,len(new_auto)-len(auto)),status='completed',final_unreachable_weight=after)
                if replay:details['final_assessment_count']=len(new_points)
                evidence=merged;auto,lead_status,combined=new_auto,new_status,candidate_set
                researched_count=len(merged['sites'])
                eligible,excluded=new_eligible,new_excluded
                points=new_points
            except ValueError as exc:
                details.update(status='unavailable',final_unreachable_weight=before)
                evidence={**evidence,'warning':'Additional Gemini research was unavailable; the original comparison was retained. No retry was made.',
                          'request_count':evidence.get('request_count',1)+max(1,len(getattr(exc,'research_attempts',[]))),
                          'diagnostics':evidence.get('diagnostics',[])+(getattr(exc,'research_attempts',[]) or [{'search_enabled':True,'status':'additional research unavailable','reason':str(exc)[:220]}]),
                          'usage_attempts':evidence.get('usage_attempts',[])+getattr(exc,'research_usage',[])}
                if '429' in str(exc):evidence['provider_blocked']=True
                if replay:evidence['warning']='Additional research incomplete: '+str(exc)[:350]+' Initial grounded references retained.'
                if isinstance(exc,MissingGrounding):
                    evidence['usage_attempts']=evidence.get('usage_attempts',[])+exc.usage.get('attempts',[])
            evidence={**evidence,'gap_research':details}
        if replay:
            if not points and focused and previous_research:
                evidence={**previous_research,'mode':'cached_grounded','warning':'Fresh research yielded no resolved assessment references; using saved Gemini research for this exact scenario.','current_request_count':evidence.get('request_count',0)}
                fresh=False
                auto,lead_status,points=resolve(evidence.get('suggestions',[]))
                combined=user if only_reviewed else public+user+auto
                eligible,excluded=apply_screen(combined)
            if not points:
                # Do not publish a plan with zero real assessment references.
                raise ValueError('No named critical-service reference could be resolved from grounded public evidence. No plan generated. Review research availability and run again.')
            if not only_reviewed:
                safe_pool,_=regional_screen(self.airports)
                # Retain the initial pool and add the nearest catalog candidates for
                # the real assessment set, bounded to 20 unique public references.
                added=shortlist(points,safe_pool,limit=12,profiles=active_profiles) if safe_pool else []
                old={a['id'] for a in public}
                public=(public+[{**a,'type':'airport','origin':'public_catalog','candidate_basis':'Local geographic shortlist'} for a in added if a['id'] not in old])[:20]
                combined=public+user+auto
                eligible,excluded=apply_screen(combined)
        raw_evidence=evidence
        excluded_by_id={x['id']:x for x in excluded}
        lead_status=[{**l,'status':'excluded','resolution_note':excluded_by_id[l['candidate_id']]['exclusion_reason']+'; not eligible in this simulation.'} if l.get('candidate_id') in excluded_by_id else l for l in lead_status]
        evidence={**evidence,'sites':eligible,'excluded_sites':excluded,'suggestions':lead_status,'auto_candidate_count':sum(s['id'] not in excluded_by_id for s in auto),'researched_catalog_count':researched_count,
                  'catalog_pre_screened_count':pre_screen_count if not only_reviewed else 0,'local_candidate_count':0 if only_reviewed else len(public),'user_candidate_count':len(user),'only_reviewed':only_reviewed}
        if not replay and evidence.get('model') and not researched_count and not auto and not only_reviewed:
            evidence['warning']='Gemini found leads, but none could be automatically located from a source-linked public address. The comparison uses the other eligible references; unresolved leads remain available for manual review.'
        if manual:
            for p in points:p['study_region']='county_plan'
        plan=fleet_v4.distributed(points,eligible,caps,rounds,require_all,max_sites) if v4 else distributed_plan(points,eligible,jetson,uas,suitable,rounds,require_all=require_all,max_sites=max_sites,profiles=profiles)
        rounds=plan['rounds']
        if v4:
            plan['resource_analysis']=analyze_resources(points,eligible,caps,rounds,max_sites,plan['selected'])
        baseline=(fleet_v4.home_comparison(points,home,caps,rounds) if v4 else home_comparison(points,home,jetson*rounds,uas*rounds,profiles)) if not home or home['id'] not in excluded_by_id else {'reduced_weight':0,'nominal_weight':0,'count':0,'assignments':[],'excluded':True}
        coordination_warning=('Coordination reference is outside eligible staging areas' if replay and coordination and not regional_screen([coordination])[0] else reason(coordination,zones,self.counties) if coordination and avoid_red and not replay else None)
        if replay and coordination_warning:coordination=None
        result={'storm_replay':{k:v for k,v in historical.items() if k not in ('points','profiles','research_samples')} if historical else None,'county_scenario':{k:v for k,v in manual.items() if k not in ('points','profiles','research_samples')} if manual else None,'concern_policy':{'enabled':avoid_red,'method':'county_manual' if manual else 'county_replay' if replay else 'point_buffers','radius_km':2.0,'link_km':LINK_KM,'hulls':[{'ring':z['hull'],'point_ids':[p['id'] for p in z['points']]} for z in zones if z['hull']],'excluded_count':len(excluded),'coordination_warning':coordination_warning},'priority_context':CONTEXT,'case_study':{k:v for k,v in case.items() if k not in ('points','research_samples','profiles')} if case else None,'home':home,'coordination':coordination,'home_comparison':baseline,'custom_facilities':custom,'points':points,'resources':{'jetson':jetson,'uas':uas,'rounds':rounds},'research':evidence,'plan':plan,'created':datetime.now(timezone.utc).isoformat()}
        if v4:
            result['resources']['fleet_counts']=caps
        if replay:
            assigned={a['point'] for a in plan['selected']['assignments']}
            selected_counties=county_selection if manual else {a['name']:a['tier'] for a in historical['areas'] if a['tier']=='red'}
            result['county_discovery']={name:{'priority':priority,'references':sum(p['area']==name+' County' for p in points),'assigned':sum(p['area']==name+' County' and p['id'] in assigned for p in points),'categories':{kind:sum(p['area']==name+' County' and p.get('task_kind')==kind for p in points) for kind in ('hospital','bridge','critical service')}} for name,priority in selected_counties.items()}
            result['critical_summary']={kind:{'total':sum(p.get('task_kind')==kind for p in points),'assigned':sum(p.get('task_kind')==kind and p['id'] in assigned for p in points)} for kind in ('hospital','bridge','critical service')}
            result['research']['warning']=result['research'].get('warning') or ''
            result['critical_summary_note']='Named public references only; incomplete discovery is not evidence of no need.'
            result['unresolved_assessment_count']=sum(l.get('status')=='target_unresolved' for l in lead_status)
            if focused:
                missing_categories=[kind for kind,v in result['critical_summary'].items() if not v['total']]
                result['missing_categories']=missing_categories
                if missing_categories:
                    result['research']['warning']=' '.join(filter(None,[result['research'].get('warning'),'No resolved '+', '.join(missing_categories)+' references; discovery is incomplete.']))
        export_id=secrets.token_urlsafe(18)
        result['export_id']=export_id
        # Reuse the resource comparison witness; no additional research or optimization.
        preview=None
        if v4:
            try:preview=make_preview(result,secrets.token_urlsafe(18))
            except (KeyError,TypeError,ValueError):pass
        with self.lock:
            if fresh and raw_evidence.get('mode') in ('live_grounded','live_catalog_ai'):
                # Preserve a broader prior result if refresh produced fewer resolved references.
                prior_count=previous_research.get('resolved_reference_count',0) if previous_research else 0
                if not replay or len(points)>=prior_count:
                    self.cache[cachekey]={**raw_evidence,'resolved_reference_count':len(points)}
                    if len(self.cache)>64:self.cache.pop(next(iter(self.cache)))
                    self.save_research()
            self.exports[export_id]=result
            if preview:self.exports[preview['export_id']]=preview
            while len(self.exports)>20:self.exports.pop(next(iter(self.exports)))
        return {**result,'full_capacity_preview':preview} if preview else result

def handler(workspace):
    static={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/app.js':('app.js','text/javascript')}
    class H(BaseHTTPRequestHandler):
        def send(self,code,body,kind):
            self.send_response(code);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','strict-origin-when-cross-origin');self.end_headers();self.wfile.write(body)
        def json(self,code,obj):self.send(code,json.dumps(obj,allow_nan=False).encode(),'application/json')
        def valid(self):return valid_host(self.headers.get('Host'),self.server.server_port)
        def do_GET(self):
            path = self.path.partition("?")[0]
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
    server=ThreadingHTTPServer(('0.0.0.0' if hosted() else '127.0.0.1',args.port),handler(Workspace(cache_path=None if hosted() else ROOT/'local_research_cache.json')));url=f'http://127.0.0.1:{server.server_port}/';print('ASTRA listening on port '+str(server.server_port)+'. No API calls on startup.',flush=True)
    if not hosted() and not args.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
