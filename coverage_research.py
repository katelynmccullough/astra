"""Coverage-aware research helpers, for a civilian historical simulation only.
The provider sees broad public region labels, not exact user coordinates or bases.
"""
from model import distance, radius, PROFILES, FACTORS

MAX_LEADS=16

def public_region(point, counties):
    # Historical case labels are predefined, broad geographic descriptions.
    if point.get('study_region')=='milton_lee' and point.get('label'):
        return point['label']
    c=next((c for c in counties if c['name']+' County'==point['area'] or c['name']==point['area']),None)
    if not c:return point['area']
    lon,lat=c['center']; dy=point['lat']-lat; dx=point['lon']-lon
    vertical='northern' if dy>.08 else 'southern' if dy<-.08 else ''
    horizontal='western' if dx<-.08 else 'eastern' if dx>.08 else ''
    return (' '.join(x for x in (vertical,horizontal) if x) or 'central')+' '+point['area']

def gaps(points, sites, jetson, uas, profiles=PROFILES):
    reach=max([radius(profiles[t])*FACTORS[0] for t,n in [('jetson',jetson),('uas',uas)] if n] or [0])
    return [p for p in points if not any(distance(p,s)<=reach+1e-9 for s in sites)]

def unique(seq,key):
    out=[]; seen=set()
    for x in seq:
        k=key(x)
        if k not in seen:out.append(x);seen.add(k)
    return out

def merge(first,second,limit=MAX_LEADS):
    # Do not discard initial candidates. Prefer a source-linked address for a
    # previously unresolved identity, retaining the initial position/order.
    leads=[]; seen={}
    for x in first.get('suggestions',[])+second.get('suggestions',[]):
        k=x['name'].casefold().strip()
        if k not in seen:seen[k]=len(leads);leads.append(x)
        elif not leads[seen[k]].get('address_sources') and x.get('address_sources'):leads[seen[k]]=x
    return {**first,'sites':unique(first['sites']+second['sites'],lambda x:x['id']),
        'suggestions':leads[:limit],
        'sources':unique(first.get('sources',[])+second.get('sources',[]),lambda x:x['url']),
        'queries':unique(first.get('queries',[])+second.get('queries',[]),lambda x:x),
        'models':unique(first.get('models',[first.get('model')])+second.get('models',[second.get('model')]),lambda x:x),
        'request_count':first.get('request_count',1)+second.get('request_count',1),
        'usage':second.get('usage',{}),
        'usage_attempts':first.get('usage_attempts',[])+second.get('usage_attempts',[]),
        'diagnostics':first.get('diagnostics',[])+second.get('diagnostics',[])}
