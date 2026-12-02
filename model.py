"""ASTRA: exact weighted allocation over a bounded set of research references.
Not a flight planner. One abstract round trip per resource; no navigation.
"""
from math import radians, sin, cos, asin, sqrt, isfinite
from itertools import product

WEIGHTS = {'red': 5, 'yellow': 3, 'green': 1}
PROFILES = {'jetson': {'name':'Jetson ONE-inspired', 'endurance':20, 'speed':40, 'reserve':25, 'assessment':3},
            'uas': {'name':'Illustrative uncrewed aircraft', 'endurance':30, 'speed':40, 'reserve':25, 'assessment':3}}
FACTORS = (0.8, 1.0)

def radius(profile):
    return max(0, profile['endurance']*(1-profile['reserve']/100)-profile['assessment'])*profile['speed']/120

def distance(a,b):
    lat1,lon1,lat2,lon2=map(radians,(a['lat'],a['lon'],b['lat'],b['lon']))
    h=sin((lat2-lat1)/2)**2+cos(lat1)*cos(lat2)*sin((lon2-lon1)/2)**2
    return 6371*2*asin(sqrt(max(0,min(1,h))))

def validate_points(points):
    if not isinstance(points,list) or not 1<=len(points)<=24: raise ValueError('Mark 1–24 assessment points.')
    out=[]
    for i,p in enumerate(points):
        if not isinstance(p,dict) or p.get('priority') not in WEIGHTS: raise ValueError('Invalid priority.')
        lat,lon=p.get('lat'),p.get('lon')
        if type(lat) not in (float,int) or type(lon) not in (float,int) or not isfinite(lat) or not isfinite(lon) or not 24.3<=lat<=31.1 or not -87.8<=lon<=-79.8: raise ValueError('Point outside Florida study bounds.')
        out.append({'id':f'P{i+1:02}', 'lat':round(lat,6),'lon':round(lon,6),'priority':p['priority'],'weight':WEIGHTS[p['priority']], 'area':str(p.get('area','Florida'))[:80]})
    if len({(p['lat'],p['lon']) for p in out})!=len(out): raise ValueError('Duplicate assessment coordinates.')
    return out

def shortlist(points, airports, limit=8, profiles=PROFILES):
    """Bound search to geographically relevant catalog sites. Not a suitability assessment."""
    if not airports: raise ValueError('Airport reference catalog empty.')
    r=max(map(radius,profiles.values()))
    ranked=sorted(airports,key=lambda a:(-sum(p['weight'] for p in points if distance(a,p)<=r),sum(p['weight']*distance(a,p) for p in points),a['id']))
    near=[]
    for p in sorted(points,key=lambda p:-p['weight']):
        a=min(airports,key=lambda a:(distance(a,p),a['id']))
        if a not in near: near.append(a)
    return (near+[a for a in ranked if a not in near])[:limit]

def allocation(points, jetson, uas, jbase, ubase, factor, profiles=PROFILES):
    """DP: best weighted coverage, then number assigned, then shortest distance."""
    states={(0,0):((0,0,0.0),[])}
    for p in points:
        nxt=dict(states)
        for (j,u),(score,assignments) in states.items():
            for kind,base,used,cap,k in [('jetson',jbase,j,jetson,(j+1,u)),('uas',ubase,u,uas,(j,u+1))]:
                if base is None or used>=cap: continue
                d=distance(p,base)
                if d>radius(profiles[kind])*factor: continue
                s=(score[0]+p['weight'],score[1]+1,score[2]-2*d)
                if k not in nxt or s>nxt[k][0]:
                    nxt[k]=(s,assignments+[{'point':p['id'],'aircraft':kind,'base':base['id'],'round_trip_km':round(2*d,2)}])
        states=nxt
    return max(states.values(),key=lambda x:x[0])

def optimize(points, candidates, jetson, uas, suitable, profiles=PROFILES):
    if type(jetson) is not int or type(uas) is not int or not 0<=jetson<=8 or not 0<=uas<=8: raise ValueError('Aircraft counts must be 0–8.')
    if suitable is not True: raise ValueError('Confirm hypothetical suitable conditions for this research exercise.')
    if not candidates or not jetson+uas: raise ValueError('Need a reference site and at least one aircraft.')
    combos=product(candidates if jetson else [None],candidates if uas else [None]); rows=[]
    for j,u in combos:
        scores=[]; assigns=[]
        for f in FACTORS:
            score, a=allocation(points,jetson,uas,j,u,f,profiles); scores.append(score); assigns.append(a)
        # Robust primary objective, then nominal value, then distance.
        key=(scores[0][0],scores[1][0],scores[0][1],scores[0][2],scores[1][2])
        rows.append({'jetson_base':j['id'] if j else None,'uas_base':u['id'] if u else None,'reduced_weight':scores[0][0],'nominal_weight':scores[1][0],'assignments':assigns[0],'nominal_assignments':assigns[1],'_key':key})
    rows.sort(key=lambda a:a['_key'],reverse=True)
    best=rows[0].copy(); best.pop('_key');
    for r in rows:r.pop('_key')
    # Coordination reference is co-located with the staging reference serving most assignments.
    used={}
    for a in best['assignments']:used[a['base']]=used.get(a['base'],0)+1
    best['hq']=max(sorted(used),key=lambda x:used[x]) if used else None
    # Every site gets an audit, even when it never appears among the top 12 pairs.
    audit=[]
    for site in candidates:
        sid=site['id']; solo=next(r for r in rows if (not jetson or r['jetson_base']==sid) and (not uas or r['uas_base']==sid))
        included=[r for r in rows if sid in (r['jetson_base'],r['uas_base'])]
        used=[r for r in included if any(a['base']==sid for a in r['assignments'])]
        selected_count=sum(a['base']==sid for a in best['assignments'])
        candidate=used[0] if used else None
        audit.append({'id':sid,'pairs_evaluated':len(included),'selected_count':selected_count,
            'solo_count':len(solo['assignments']),'solo_weight':solo['reduced_weight'],'solo_nominal_weight':solo['nominal_weight'],
            'best_used_weight':candidate['reduced_weight'] if candidate else None,
            'best_used_count':len(candidate['assignments']) if candidate else None,
            'best_used_pair':{'jetson_base':candidate['jetson_base'],'uas_base':candidate['uas_base']} if candidate else None})
    return {'selected':best,'alternatives':rows[:12],'site_audit':audit,'evaluated':len(rows),'total_weight':sum(p['weight'] for p in points),'point_count':len(points),'radii':{k:round(radius(v),2) for k,v in profiles.items()},'factor':FACTORS[0],'profiles':profiles}
