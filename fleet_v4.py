"""Exact distributed fleet model with five hypothetical capability classes.
All outputs are research allocations, not navigable routes or flight plans.
"""
from math import ceil
import numpy as np
from scipy.optimize import linear_sum_assignment
from model import distance, radius, FACTORS
from fleet import solve, validate_rounds
from aircraft_library import PROFILES, validate, compatible

def reachable(p,s,k,factor=FACTORS[0]):
    return compatible(k,s) and distance(p,s)<=radius(PROFILES[k])*factor+1e-9

def solo(points,site,caps,rounds,factor=FACTORS[0]):
    """Weighted maximum matching, all aircraft at one site, one slot per round."""
    slots=[(k,n) for k,count in caps.items() for n in range(count*rounds)]
    if not points or not slots:return 0,[]
    n=len(points); regional=any(p.get('task_kind') for p in points); custom=any(p.get('study_region')=='county_plan' for p in points)
    def weight(p):return 2*p['weight']+int(p.get('task_kind')=='hospital') if custom else ((n+1)**2 if p.get('task_kind')=='hospital' else n+1 if p.get('task_kind') in ('bridge','critical service') else 1) if regional else p['weight']
    cost=np.zeros((n,len(slots)+n));cost[:,:len(slots)]=1e6
    for i,p in enumerate(points):
        for j,(k,_) in enumerate(slots):
            if reachable(p,site,k,factor):cost[i,j]=-(weight(p)*(n+1)+1)+min(.5,distance(p,site)/10000)
    ri,ci=linear_sum_assignment(cost);assign=[]
    for i,j in zip(ri,ci):
        if j<len(slots) and cost[i,j]<0:
            p=points[i];k,idx=slots[j];assign.append({'point':p['id'],'aircraft':k,'base':site['id'],'round_trip_km':round(2*distance(p,site),2),'round':1+idx//caps[k]})
    return sum(p['weight'] for p in points if any(a['point']==p['id'] for a in assign)),assign

def home_comparison(points,home,caps,rounds):
    if not home:return None
    w,a=solo(points,home,caps,rounds);n,_=solo(points,home,caps,rounds,1.0)
    return {'reduced_weight':w,'nominal_weight':n,'count':len(a),'assignments':a}

def distributed(points,sites,caps,rounds=1,require_all=False,max_sites=None):
    caps=validate(caps);validate_rounds(rounds)
    if max_sites is not None and (type(max_sites) is not int or not 1<=max_sites<=8):raise ValueError('Invalid staging limit.')
    requested=rounds;total=sum(p['weight'] for p in points);count=len(points)
    empty={'reduced_weight':0,'nominal_weight':0,'assignments':[],'nominal_assignments':[],'deployments':[],'hq':None}
    def run(r,cap=max_sites,**kw):
        if not sites:return None if kw.get('require_all') else dict(empty)
        return solve(points,sites,0,0,r,max_sites=cap,profiles=PROFILES,fleet_counts=caps,**kw)
    selected=None
    if require_all:
        for n in range(rounds,5):
            if n*sum(caps.values())<count:continue
            selected=run(n,require_all=True)
            if selected is not None:rounds=n;break
        if selected is None:
            for n in range(requested,5):
                x=run(n,count_first=True)
                if selected is None or (len(x['assignments']),x['reduced_weight'])>(len(selected['assignments']),selected['reduced_weight']):selected=x;rounds=n
    else:selected=run(rounds)
    one=selected if rounds==1 and not require_all else run(1)
    unlimited=selected if max_sites is None else run(rounds,cap=None,count_first=require_all)
    # Fair one-round single-base comparator, not exponential one-site-per-type pairs.
    rows=[];audits=[]
    for site in sites:
        w,a=solo(points,site,caps,1);nw,na=solo(points,site,caps,1,1.)
        rows.append({'base':site['id'],'reduced_weight':w,'nominal_weight':nw,'assignments':a,'nominal_assignments':na})
        sw,sa=solo(points,site,caps,rounds)
        reach=[p['id'] for p in points if any(n and reachable(p,site,k) for k,n in caps.items())]
        audits.append({'id':site['id'],'selected_count':sum(a['base']==site['id'] for a in selected['assignments']),'solo_count':len(sa),'solo_weight':sw,'reachable_count':len(reach),'reachable_points':reach})
    rows.sort(key=lambda a:(a['reduced_weight'],a['nominal_weight'],len(a['assignments'])),reverse=True);base=rows[0] if rows else empty
    reach={p for a in audits for p in a['reachable_points']};assigned={a['point'] for a in selected['assignments']}
    used=lambda x:len({d['base'] for d in x['deployments']})
    return {'model_type':'multi_aircraft_integer_program','selected':selected,'profiles':PROFILES,'fleet_counts':caps,'radii':{k:round(radius(v),2) for k,v in PROFILES.items()},'factor':FACTORS[0],'rounds':rounds,'requested_rounds':requested,'require_all':require_all,'full_coverage_met':count>0 and len(assigned)==count,'point_count':count,'total_weight':total,'alternatives':rows[:12],'site_audit':audits,'evaluated':len(rows),'baseline_kind':'single_base','baseline':{'single_site_pair_weight':base['reduced_weight'],'single_site_pair_count':len(base['assignments']),'single_round_distributed_weight':one['reduced_weight'],'single_round_distributed_count':len(one['assignments'])},'consolidation':{'max_sites':max_sites,'used_sites':used(selected),'unrestricted_sites':used(unlimited),'unrestricted_weight':unlimited['reduced_weight'],'unrestricted_count':len(unlimited['assignments'])},'diagnostics':{'capacity_weight':sum(sorted((p['weight'] for p in points),reverse=True)[:sum(caps.values())*rounds]),'reachable_weight':sum(p['weight'] for p in points if p['id'] in reach),'out_of_range':[p['id'] for p in points if p['id'] not in reach],'capacity_or_distribution_gap':[p['id'] for p in points if p['id'] in reach and p['id'] not in assigned],'target_weight':ceil(.9*total)}}
