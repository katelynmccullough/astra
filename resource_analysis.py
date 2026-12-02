"""Bounded counterfactual fleet sizing for ASTRA's historical planning simulation.
Same resolved references, screened sites, reduced range, and rounds; no live dispatch.
"""
from math import ceil
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix
from aircraft_library import PROFILES, compatible
from model import radius, distance, FACTORS


def _comparison(points, sites, available, rounds, max_sites, augment):
    # Reduced-range assignments are also feasible at nominal range with the same fleet.
    # The model does not invent bases or extend aircraft performance.
    n=len(points); kinds=list(available); cap={k:8 if augment else available[k] for k in kinds}
    keys=[]; ub=[]; idx={}; rows=[]; lo=[]; hi=[]
    def var(key,upper):
        j=len(keys);keys.append(key);ub.append(upper);idx[key]=j;return j
    def row(terms,lower=-np.inf,upper=np.inf):
        rows.append(terms);lo.append(lower);hi.append(upper)
    for s in sites:
        sid=s['id'];z=var(('base',sid),1);active={z:1}
        for k in kinds:
            if cap[k] and compatible(k,s):
                j=var(('fleet',k,sid),min(cap[k],ceil(n/rounds)));active[j]=-1
                row({j:1,z:-cap[k]},upper=0)
        row(active,upper=0)
    if max_sites is not None:row({j:1 for key,j in idx.items() if key[0]=='base'},upper=max_sites)
    for k in kinds:
        terms={j:1 for key,j in idx.items() if key[:2]==('fleet',k)}
        if augment:
            e=var(('extra',k),cap[k]-available[k]);terms[e]=-1
        row(terms,upper=available[k])
        if augment:row({j:1 for key,j in idx.items() if key[:2]==('fleet',k)},upper=cap[k])
    for p in points:
        terms={}
        for s in sites:
            sid=s['id'];d=distance(p,s)
            for k in kinds:
                if ('fleet',k,sid) in idx and d<=radius(PROFILES[k])*FACTORS[0]+1e-9:
                    terms[var(('check',p['id'],k,sid),1)]=1
        if augment and not terms:return {'status':'infeasible'}
        if terms:row(terms,lower=1 if augment else 0,upper=1)
    for key,j in list(idx.items()):
        if key[0]=='fleet':row({j:-rounds,**{i:1 for key2,i in idx.items() if key2[0]=='check' and key2[2:]==key[1:]}},upper=0)
    if not keys:return {'status':'infeasible' if augment else 'optimal','count':0}
    # Exact integer priorities: minimum additions, then fewer deployed aircraft,
    # then fewer bases. Count-first comparator maximizes count, not hospital weight.
    c=np.zeros(len(keys));base_scale=len(sites)+1
    for j,key in enumerate(keys):
        if key[0]=='extra':c[j]=(sum(cap.values())+1)*base_scale
        elif key[0]=='fleet' and augment:c[j]=base_scale
        elif key[0]=='base' and augment:c[j]=1
        elif key[0]=='check' and not augment:c[j]=-1
    rr=[];cc=[];vv=[]
    for i,terms in enumerate(rows):
        for j,v in terms.items():rr.append(i);cc.append(j);vv.append(v)
    matrix=coo_matrix((vv,(rr,cc)),shape=(len(rows),len(keys))).tocsc()
    ans=milp(c,integrality=np.ones(len(keys)),bounds=Bounds(np.zeros(len(keys)),ub),constraints=LinearConstraint(matrix,lo,hi),options={'time_limit':5.,'mip_rel_gap':0.0})
    if ans.status==2:return {'status':'infeasible'}
    if not ans.success or ans.x is None:return {'status':'not_proven'}
    x=[int(round(v)) for v in ans.x]
    # Do not report a solution unless the rounded integer vector satisfies every constraint.
    if any(v<0 or v>u for v,u in zip(x,ub)) or any(not l-1e-6<=v<=h+1e-6 for v,l,h in zip(matrix@np.array(x),lo,hi)):
        return {'status':'not_proven'}
    out={'status':'optimal','count':sum(x[j] for j,key in enumerate(keys) if key[0]=='check')}
    if augment:
        out['assignments']=[{'point':key[1],'aircraft':key[2],'base':key[3]} for j,key in enumerate(keys) if key[0]=='check' and x[j]]
        out['additional']={k:x[idx[('extra',k)]] for k in kinds}
        out['deployed']={k:sum(x[j] for j,key in enumerate(keys) if key[:2]==('fleet',k)) for k in kinds}
        out['bases']=sum(x[j] for j,key in enumerate(keys) if key[0]=='base')
    return out


def analyze(points,sites,available,rounds,max_sites,selected):
    n=len(points); assigned=len(selected['assignments']); reserved={k:sum(d['count'] for d in selected['deployments'] if d['aircraft']==k) for k in available}
    used={k:len([a for a in selected['assignments'] if a['aircraft']==k]) for k in available}
    out={'references':n,'rounds':rounds,'base_limit':max_sites,'available':available,'reserved':reserved,'checks_by_type':used,'assigned':assigned,'slot_ceiling':min(n,sum(available.values())*rounds),'slot_lower_bound':max(0,ceil(n/rounds)-sum(available.values())), 'max_count':{'status':'optimal','count':n} if assigned==n else {'status':'not_proven'},'full_coverage':{'status':'not_proven'}}
    if not n:return out
    if not sites:
        out['max_count']={'status':'optimal','count':0};out['full_coverage']={'status':'infeasible'};return out
    # Separate from primary solver: failure here must not invalidate a valid plan.
    if assigned<n:
        try:out['max_count']=_comparison(points,sites,available,rounds,max_sites,False)
        except (ValueError,RuntimeError):pass
        try:out['full_coverage']=_comparison(points,sites,available,rounds,max_sites,True)
        except (ValueError,RuntimeError):pass
    else:out['full_coverage']={'status':'optimal','count':n,'additional':{k:0 for k in available},'deployed':reserved,'bases':len({d['base'] for d in selected['deployments']})}
    return out
