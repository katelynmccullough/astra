"""User-reviewed reference inputs, never site approval or flight guidance."""
from math import isfinite
from model import allocation, FACTORS, PROFILES

TYPES=('hangar','emergency management','public works','warehouse','open area','airport','other','hospital','bridge','critical service')

def ring_contains(lon,lat,ring):
    hit=False
    for (x,y),(a,b) in zip(ring,ring[-1:]+ring[:-1]):
        if (y>lat)!=(b>lat) and lon<(a-x)*(lat-y)/(b-y)+x:hit=not hit
    return hit

def county_at(lat,lon,counties):
    for c in counties:
        g=c['geometry']; polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
        if any(ring_contains(lon,lat,p[0]) and not any(ring_contains(lon,lat,h) for h in p[1:]) for p in polys):return c['name']+' County'
    return None

def validate_reference(raw,code,role,counties):
    if not isinstance(raw,dict):raise ValueError('Invalid facility reference.')
    lat,lon=raw.get('lat'),raw.get('lon'); name=raw.get('name');kind=raw.get('type','other')
    if type(lat) not in (float,int) or type(lon) not in (float,int) or not isfinite(lat) or not isfinite(lon) or not 24.3<=lat<=31.1 or not -87.8<=lon<=-79.8:raise ValueError('Facility coordinates must be in Florida.')
    area=county_at(lat,lon,counties)
    if not area:raise ValueError('Facility is outside mapped Florida counties.')
    if not isinstance(name,str) or not 1<=len(name.strip())<=100 or kind not in TYPES:raise ValueError('Enter a facility name and valid type.')
    return {'id':code,'name':name.strip(),'type':kind,'lat':round(lat,6),'lon':round(lon,6),'city':area,'origin':'user_entered','role':role,'research_note':'User-entered reference. Coordinates, suitability, access, permissions and storm status are not independently verified.'}

def user_references(body,counties):
    home=validate_reference(body['home'],'HOME','home',counties) if body.get('home') is not None else None
    hq=validate_reference(body['coordination'],'COORD','coordination',counties) if body.get('coordination') is not None else None
    raw=body.get('facilities',[])
    if not isinstance(raw,list) or len(raw)>8:raise ValueError('Add up to 8 custom staging references.')
    sites=[validate_reference(x,f'USER{i+1:02}','staging',counties) for i,x in enumerate(raw)]
    if len({(s['lat'],s['lon']) for s in sites})!=len(sites):raise ValueError('Duplicate staging references.')
    return home,hq,sites

def home_comparison(points,home,jetson,uas,profiles=PROFILES):
    if not home:return None
    scores=[allocation(points,jetson,uas,home,home,f,profiles) for f in FACTORS]
    return {'reduced_weight':scores[0][0][0],'nominal_weight':scores[1][0][0],'count':len(scores[0][1]),'assignments':scores[0][1]}
