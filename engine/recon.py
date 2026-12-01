"""Fixed Milton retrospective planning case. No API calls or operational routing."""
from math import isfinite
from engine.optimizer import rank_launch_sites, optimize

# Human-defined analytical reference points, NOT incident coordinates or approved sites.
# The west/Harvey proxy is the ZIP 33815 area center, not a location of a home.
# NW/SE are illustrative city-sector sample points. The lake anchor is a public USGS reference.
RULES = (
    dict(id='R1', name='Harvey Road area', source='MIL-01', passage='MIL-01-P010',
         location='Harvey Road', hazard='flooding', terms=('harvey road','flood'),
         lat=28.04037, lon=-81.99609, basis='West Lakeland ZIP-area reference; not the reported property.',
         geography='https://www.zipdatamaps.com/33815', refinement=False),
    dict(id='R2', name='Northwest Lakeland', source='MIL-02', passage='MIL-02-P006',
         location='NW and SE areas of the City', hazard='tree_damage', terms=('nw and se','tree damage'),
         lat=28.075, lon=-81.98, basis='Illustrative northwest sector sample; not a measured damage location.',
         geography='', refinement=True),
    dict(id='R3', name='Southeast Lakeland', source='MIL-02', passage='MIL-02-P006',
         location='NW and SE areas of the City', hazard='tree_damage', terms=('nw and se','tree damage'),
         lat=28.01, lon=-81.925, basis='Illustrative southeast sector sample; not a measured damage location.',
         geography='', refinement=True),
    dict(id='R4', name='Lake Parker / Bonny watersheds', source='MIL-05', passage='MIL-05-P037',
         location='City and Polk County', hazard='flooding', terms=('lake parker/bonny watersheds','flooding'),
         lat=28.03334, lon=-81.92673, basis='Lake Bonny GNIS reference point used as a watershed sample, not its extent.',
         geography='https://edits.nationalmap.gov/apps/gaz-domestic/public/search/names/279245', refinement=True),
)
ORIGINS = (
    ('A', 'West sample', 28.053, -81.982),
    ('B', 'Central sample', 28.040, -81.953),
    ('C', 'East sample', 28.040, -81.923),
)
FACTORS = (0.6, 0.8, 1.0)


def _norm(text):
    return ' '.join(str(text).casefold().split())


def review_candidates(result):
    """Resolve known evidence for this one case only; never map unmatched text automatically."""
    rows=[]
    for rule in RULES:
        match=next((f for f in result['findings'] if f['source_id']==rule['source']
            and f['passage_id']==rule['passage'] and f['hazard']==rule['hazard']
            and _norm(f['location'])==_norm(rule['location'])
            and all(term in _norm(f['evidence']) for term in rule['terms'])), None)
        if match:
            rows.append({**rule, 'finding_id':match['id'], 'ai_location':match['location'],
                         'observation':match['observation'], 'evidence':match['evidence'],
                         'source_url':match['source_url'], 'source_date':match['source_date'],
                         'weight':1, 'ground':False})
    return rows


def plan_recon(tasks, aircraft, radius_km, conditions_ok):
    """Maximize count of reviewed assessment samples, robust to reduced radius.

    A single hypothetical origin; one sample per aircraft slot, reallocation allowed
    between scenarios. No verified flight paths, landing sites or aircraft suitability.
    """
    if type(aircraft) is not int or not 0 <= aircraft <= 10:
        raise ValueError('Aircraft slots must be an integer from 0 to 10.')
    if not isfinite(radius_km) or radius_km < 0:
        raise ValueError('Invalid model radius.')
    if len({t['id'] for t in tasks})!=len(tasks) or any(t['weight']!=1 or t['ground'] for t in tasks):
        raise ValueError('Only unique, equally weighted aerial assessment samples are supported.')
    if not conditions_ok or not aircraft or not radius_km or not tasks:
        return dict(rows=[], selected=None, nominal=None, assigned=[], reduced=[], total=len(tasks), radius=radius_km)
    sites=[(lat,lon) for _,_,lat,lon in ORIGINS]
    rankings=[rank_launch_sites(tasks,sites,0,aircraft,radius_km*f) for f in FACTORS]
    indexes=[{r['site']:r for r in rs} for rs in rankings]
    rows=[]
    for i,(id_,name,lat,lon) in enumerate(ORIGINS,1):
        cases=[idx[f'Site {i}'] for idx in indexes]
        allocations=[optimize(tasks,0,aircraft,r['eligible'])[2] for r in cases]
        counts=[len(a) for a in allocations]
        rows.append(dict(id=id_,name=name,lat=lat,lon=lon,counts=counts,
                         worst=min(counts),average=sum(counts)/len(counts),nominal=counts[-1],
                         assigned=[tasks[j]['id'] for j in allocations[-1]],
                         reduced=[tasks[j]['id'] for j in allocations[0]]))
    ordered=sorted(rows,key=lambda r:(-r['worst'],-r['average'],-r['nominal'],r['id']))
    nominal=sorted(rows,key=lambda r:(-r['nominal'],r['id']))[0]
    best=ordered[0]
    return dict(rows=ordered,selected=best,nominal=nominal,assigned=best['assigned'],
                reduced=best['reduced'],total=len(tasks),radius=radius_km)
