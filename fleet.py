"""Exact, civilian reconnaissance planning comparison. Fixed per-site aircraft counts
across hypothetical independent assessment rounds; no routing, time or charging model.
"""
from model import PROFILES, FACTORS, distance, radius, allocation, optimize
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix
from math import ceil

KINDS=('jetson','uas')

def validate_rounds(rounds):
    if type(rounds) is not int or not 1<=rounds<=4: raise ValueError('Choose 1–4 hypothetical assessment rounds.')


def solve(points, sites, jetson, uas, rounds, force_site=None, require_all=False, count_first=False, max_sites=None, profiles=PROFILES, fleet_counts=None):
    """Integer programming: shared integer site fleet in two range scenarios.
    Assignments can differ between scenarios; each aircraft stays at one modeled site.
    A round is a separate assumed assessment opportunity, not a schedule.
    """
    validate_rounds(rounds)
    caps={'jetson':jetson,'uas':uas} if fleet_counts is None else fleet_counts; kinds=tuple(caps); site_ids=[s['id'] for s in sites]; site_by_id={s['id']:s for s in sites}
    from aircraft_library import compatible
    distances={(p['id'],s['id']):distance(p,s) for p in points for s in sites}
    vars=[]; bounds=[]; idx={}; rows=[]; upper=[]; lower=[]
    def var(key,cap):
        idx[key]=len(vars);vars.append(key);bounds.append(cap);return idx[key]
    def row(terms,lo=-np.inf,hi=np.inf):rows.append(terms);lower.append(lo);upper.append(hi)
    for t in kinds:
        if not caps[t]:continue
        for sid in site_ids:var(('fleet',t,sid),caps[t] if fleet_counts is None or compatible(t,site_by_id[sid]) else 0)
        row({idx[('fleet',t,sid)]:1 for sid in site_ids},hi=caps[t])
    # One activation variable per distinct base, shared by both range scenarios.
    for sid in site_ids:
        z=var(('site',sid),1)
        for t in kinds:
            if caps[t]:row({idx[('fleet',t,sid)]:1,z:-caps[t]},hi=0)
        row({z:1,**{idx[('fleet',t,sid)]:-1 for t in kinds if caps[t]}},hi=0)
    if max_sites is not None:row({idx[('site',sid)]:1 for sid in site_ids},hi=max_sites)
    for f, factor in enumerate(FACTORS):
        for p in points:
            terms={}
            for t in kinds:
                if not caps[t]:continue
                for sid in site_ids:
                    if (fleet_counts is None or compatible(t,site_by_id[sid])) and distances[p['id'],sid]<=radius(profiles[t])*factor+1e-9:
                        j=var(('check',f,p['id'],t,sid),1);terms[j]=1
            if require_all and not terms:return None
            if terms:row(terms,lo=1 if require_all else -np.inf,hi=1)
        for t in kinds:
            if not caps[t]:continue
            for sid in site_ids:
                terms={idx[('fleet',t,sid)]:-rounds}
                terms.update({j:1 for j,k in enumerate(vars) if k[0]=='check' and k[1]==f and k[3:]==(t,sid)})
                row(terms,hi=0)
    if force_site is not None:
        terms={j:1 for j,k in enumerate(vars) if k[0]=='check' and k[1]==0 and k[4]==force_site}
        if not terms:return None
        row(terms,lo=1)
    n=len(vars); weights={p['id']:p['weight'] for p in points}
    # Exact lexicographic priorities: first reduced weighted coverage, nominal weighted
    # coverage, reduced count. Then minimize distinct bases across both scenarios,
    # then distance and aircraft count. Lower-tier objective is bounded < 1.
    N=len(points)
    # For the historical replay, healthcare comes before other critical services,
    # then regional sample count. Reporting keeps the original objective weights.
    replay=any(p.get('task_kind') for p in points)
    objective_weights={p['id']:((N+1)**2 if p.get('task_kind')=='hospital' else N+1 if p.get('task_kind') in ('critical service','bridge') else 1) for p in points} if replay else weights
    if any(p.get('study_region')=='county_plan' for p in points):
        # County tiers matter; hospital assessments receive a one-unit bonus
        # within their tier without outranking the next higher tier.
        objective_weights={p['id']:2*p['weight']+(p.get('task_kind')=='hospital') for p in points}
    total=sum(objective_weights.values()); c=np.zeros(n)
    robust_scale=(total+1)*(N+1); nominal_scale=N+1
    distance_scale=1+2*N*2*max(radius(p) for p in profiles.values())+sum(caps.values())
    site_scale=len(site_ids)+1
    for j,k in enumerate(vars):
        if k[0]=='site':c[j]=1/site_scale
        elif k[0]=='fleet':c[j]=.001/(distance_scale*site_scale)
        else:
            _,f,p,t,sid=k
            c[j]=-(objective_weights[p]*(robust_scale if f==0 else nominal_scale)+(1 if f==0 else 0))+2*distances[p,sid]/(2*distance_scale*site_scale)
    if count_first:
        # Count first in the diagnostic partial plan, then the original objective.
        count_scale=(total+1)*(robust_scale+nominal_scale+N+1)
        for j,k in enumerate(vars):
            if k[0]=='check' and k[1]==0:c[j]-=count_scale
    rr=[];cc=[];vv=[]
    for i,terms in enumerate(rows):
        for j,v in terms.items():rr.append(i);cc.append(j);vv.append(v)
    mat=coo_matrix((vv,(rr,cc)),shape=(len(rows),n)).tocsc()
    ans=milp(c,integrality=np.ones(n),bounds=Bounds(np.zeros(n),bounds),constraints=LinearConstraint(mat,lower,upper),options={'time_limit':15.,'mip_rel_gap':0.0})
    if ans.status==2 and (force_site or require_all):return None
    if not ans.success or ans.x is None:raise ValueError('Distributed model did not establish an optimum within its local solve limit. Reduce the number of points or sites and try again.')
    chosen=[[],[]]; deployed=[]
    for j,k in enumerate(vars):
        val=int(round(ans.x[j]));
        if not val:continue
        if k[0]=='site':continue
        if k[0]=='fleet':deployed.append({'aircraft':k[1],'base':k[2],'count':val})
        else:
            _,f,p,t,sid=k;chosen[f].append({'point':p,'aircraft':t,'base':sid,'round_trip_km':round(2*distances[p,sid],2)})
    # Display an illustrative check order over independent round trips. This is
    # not a flight schedule: no timing, recharge or navigable route is computed.
    for a in chosen:
        for d in deployed:
            group=sorted((x for x in a if x['aircraft']==d['aircraft'] and x['base']==d['base']),key=lambda x:(-objective_weights[x['point']],x['round_trip_km'],x['point']))
            count=max(1, max(ceil(sum(x['aircraft']==d['aircraft'] and x['base']==d['base'] for x in xs)/rounds) for xs in chosen))
            for i,x in enumerate(group):x.update(round=1+i//count,aircraft_number=1+i%count)
        a.sort(key=lambda x:(x['round'],x['base'],x['aircraft'],x['aircraft_number']))
    # Keep only fleet numbers necessary for either scenario; no unassigned aircraft
    # are spuriously described as deployed. Each site can service at most count*rounds.
    deployed=[{**d,'count':max(ceil(sum(a['aircraft']==d['aircraft'] and a['base']==d['base'] for a in xs)/rounds) for xs in chosen)} for d in deployed]
    deployed=[d for d in deployed if d['count']]
    counts={sid:sum(x['base']==sid for x in chosen[0]) for sid in site_ids}
    return {'reduced_weight':sum(weights[x['point']] for x in chosen[0]),'nominal_weight':sum(weights[x['point']] for x in chosen[1]),'assignments':chosen[0],'nominal_assignments':chosen[1],'deployments':deployed,'hq':max(sorted(counts),key=counts.get) if any(counts.values()) else None}


def distributed_plan(points, sites, jetson, uas, suitable, rounds=1, require_all=False, max_sites=None, profiles=PROFILES):
    validate_rounds(rounds)
    if max_sites is not None and (type(max_sites) is not int or not 1<=max_sites<=8):raise ValueError('Maximum staging sites must be 1–8 or unrestricted.')
    if not sites:
        total=sum(p['weight'] for p in points)
        empty={'reduced_weight':0,'nominal_weight':0,'assignments':[],'nominal_assignments':[],'deployments':[],'hq':None}
        return {'consolidation':{'max_sites':max_sites,'used_sites':0,'unrestricted_sites':0,'unrestricted_weight':0,'unrestricted_count':0},'selected':empty,'alternatives':[],'site_audit':[],'evaluated':0,'total_weight':total,'point_count':len(points),'radii':{k:round(radius(v),2) for k,v in profiles.items()},'factor':FACTORS[0],'profiles':profiles,'rounds':rounds,'requested_rounds':rounds,'require_all':require_all,'full_coverage_met':False,'model_type':'distributed_integer_program','baseline':{'single_site_pair_weight':0,'single_site_pair_count':0,'single_round_distributed_weight':0,'single_round_distributed_count':0},'diagnostics':{'capacity_weight':sum(sorted((p['weight'] for p in points),reverse=True)[:(jetson+uas)*rounds]),'reachable_weight':0,'out_of_range':[p['id'] for p in points],'capacity_or_distribution_gap':[],'target_weight':ceil(.9*total)}}
    # Legacy model for a fair one-round baseline. Existing old regression tests remain intact.
    baseline=optimize(points,sites,jetson,uas,suitable,profiles)
    requested_rounds=rounds
    if type(require_all) is not bool:raise ValueError('Invalid coverage requirement.')
    selected=None
    if require_all:
        # Explicit opt-in allows more hypothetical rounds, never more aircraft or range.
        for n in range(rounds,5):
            if n*(jetson+uas)<len(points):continue
            selected=solve(points,sites,jetson,uas,n,require_all=True,max_sites=max_sites,profiles=profiles)
            if selected is not None:rounds=n;break
        if selected is None:
            # Return a clearly labeled maximum-count diagnostic, not a compliant plan.
            for n in range(requested_rounds,5):
                attempt=solve(points,sites,jetson,uas,n,count_first=True,max_sites=max_sites,profiles=profiles)
                if selected is None or (len(attempt['assignments']),attempt['reduced_weight'])>(len(selected['assignments']),selected['reduced_weight']):
                    selected=attempt;rounds=n
    else:selected=solve(points,sites,jetson,uas,rounds,max_sites=max_sites,profiles=profiles)
    single_round=selected if rounds==1 and not require_all and max_sites is None else solve(points,sites,jetson,uas,1,profiles=profiles)
    unrestricted=selected if max_sites is None else solve(points,sites,jetson,uas,rounds,count_first=require_all,profiles=profiles)
    consolidation={"max_sites":max_sites,"used_sites":len({x["base"] for x in selected["deployments"]}),"unrestricted_sites":len({x["base"] for x in unrestricted["deployments"]}),"unrestricted_weight":unrestricted["reduced_weight"],"unrestricted_count":len(unrestricted["assignments"])}
    total=sum(p['weight'] for p in points)
    reachable={p['id'] for p in points if any(cap and distance(p,s)<=radius(profiles[t])*FACTORS[0]+1e-9 for t,cap in [('jetson',jetson),('uas',uas)] for s in sites)}
    assigned={a['point'] for a in selected['assignments']}
    reach_weight=sum(p['weight'] for p in points if p['id'] in reachable)
    capacity_weight=sum(sorted((p['weight'] for p in points),reverse=True)[:(jetson+uas)*rounds])
    audits=[]
    for site in sites:
        sid=site['id']
        score, solo=allocation(points,jetson*rounds,uas*rounds,site,site,FACTORS[0],profiles)
        reach=[p['id'] for p in points if any(cap and distance(p,site)<=radius(profiles[t])*FACTORS[0]+1e-9 for t,cap in [('jetson',jetson),('uas',uas)])]
        audits.append({'id':sid,'selected_count':sum(a['base']==sid for a in selected['assignments']),'solo_count':len(solo),'solo_weight':score[0],'reachable_count':len(reach),'reachable_points':reach})
    return {**baseline,'consolidation':consolidation,'selected':selected,'site_audit':audits,'rounds':rounds,'requested_rounds':requested_rounds,'require_all':require_all,'full_coverage_met':len(assigned)==len(points),'model_type':'distributed_integer_program','baseline':{'single_site_pair_weight':baseline['selected']['reduced_weight'],'single_site_pair_count':len(baseline['selected']['assignments']),'single_round_distributed_weight':single_round['reduced_weight'],'single_round_distributed_count':len(single_round['assignments'])},'diagnostics':{'capacity_weight':capacity_weight,'reachable_weight':reach_weight,'out_of_range':[p['id'] for p in points if p['id'] not in reachable],'capacity_or_distribution_gap':[p['id'] for p in points if p['id'] in reachable and p['id'] not in assigned],'target_weight':ceil(.9*total)},'evaluated':baseline['evaluated']}
