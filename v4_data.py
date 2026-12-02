"""Versioned public data snapshots, for retrospective civilian research only.
No damage, access, structural condition or flight suitability is inferred.
"""
import json, math, re
from pathlib import Path
from model import distance, WEIGHTS
from facilities import ring_contains
from bridge_inventory import dms, normalize, SOURCE_PAGE
ROOT=Path(__file__).resolve().parent
HOSPITAL_SOURCE='https://taurus.at.geoplan.ufl.edu/arcgis/rest/services/FGDL/GEOPLAN_Points/FeatureServer/10'
WIND_SOURCE='https://www.nhc.noaa.gov/gis/archive_besttrack_results.php?id=al14&name=Hurricane+MILTON&year=2024'
WIND_ZIP='https://www.nhc.noaa.gov/gis/best_track/al142024_best_track.zip'
FLOOD_SOURCE='https://geoweb.sfwmd.gov/agsext2/rest/services/Flood_Documentation/Flood_Documentation_V2025_PublicViewer/FeatureServer/4'
IMAGERY_SOURCE='https://oceanservice.noaa.gov/news/oct24/ngs-storm-imagery-milton.html'
SANIBEL_SOURCE='https://www.leegov.com/dot/tolls'
FILES={'bridges':'v4_bridges.json','hospitals':'v4_hospitals.json','wind':'v4_milton_wind.json','flood':'v4_milton_flood.json'}

def coordinate(lat,lon):
    try: lat,lon=float(lat),float(lon)
    except (ValueError,TypeError):return None
    if not math.isfinite(lat) or not math.isfinite(lon) or not 24.0<=lat<=31.3 or not -88<=lon<=-79.5:return None
    return {'lat':lat,'lon':lon}

def bridge_rows(raw,counties):
    """Read identity/location only from 2024 FHWA fixed-width records.
    County FIPS, facility carried and feature crossed are standard NBI fields.
    Retain one public reference per named water crossing; no condition fields.
    """
    county_codes={c['fips'][-3:]:c['name'] for c in counties}
    rows={}
    for line in raw.splitlines():
        if len(line)<146 or line[:2]!='12':continue
        code=normalize(line[3:18]);county=county_codes.get(line[29:32].strip().zfill(3))
        if not code or not county:continue
        try:point=coordinate(dms(line[129:137],2),-dms(line[137:146],3))
        except ValueError:continue
        if not point:continue
        facility=' '.join(line[62:80].strip().split());crossing=' '.join(line[37:61].strip().split())
        if not facility or not crossing:continue
        # Water-crossing and named causeway references only, not structural attributes.
        words=(facility+' '+crossing).upper();water=bool(re.search(r'\b(BAY|RIVER|CREEK|CANAL|CAUSEWAY|INLET|WATERWAY|LAGOON|PASS|SLOUGH|HARBOR|SOUND)\b',words))
        sanibel=county=='Lee' and ('SANIBEL' in words or (re.search(r'\bCR\s*[- ]?\s*867\b',facility.upper()) and 'SAN CARLOS' in crossing.upper()))
        if not water and not sanibel:continue
        label='Sanibel Causeway (inventory crossing)' if sanibel else f'{facility} / {crossing}'
        row={**point,'inventory_id':code,'county':county,'label':label,'task_kind':'bridge','source':SOURCE_PAGE,'location_basis':'2024 FHWA inventory reference','named_causeway':bool(sanibel or 'CAUSEWAY' in words)}
        # A crossing can have multiple inventory records; choose one existing record,
        # never average coordinates or claim inspection of an entire structure.
        k=(county,label.casefold());old=rows.get(k)
        if old is None or code<old['inventory_id']:rows[k]=row
    return sorted(rows.values(),key=lambda x:(x['county'],not x['named_causeway'],x['label'].casefold(),x['inventory_id']))

def hospital_rows(payload):
    rows=[]; seen=set()
    for feat in payload.get('features',[]):
        a=feat.get('attributes',{});g=feat.get('geometry') or {};name=str(a.get('NAME') or '').strip();county=str(a.get('COUNTY') or '').strip().title().removesuffix(' County')
        point=coordinate(g.get('y'),g.get('x'))
        if not point or not name or not county:continue
        operating=str(a.get('OPERATING') or '').upper()
        if any(x in operating for x in ('CLOSED','INACTIVE','NOT OPERATING')):continue
        # Public planning inventory may be newer than Milton; provenance shown.
        key=(county,name.casefold());
        if key in seen:continue
        seen.add(key)
        rows.append({**point,'inventory_id':str(a.get('OBJECTID')),'county':county,'label':name,'task_kind':'hospital','source':HOSPITAL_SOURCE,'location_basis':'UF GeoPlan / FGDL hospital reference snapshot','record_date':a.get('UPDATE_DAY'),'verified_location_flag':str(a.get('FLAG') or '')})
    return sorted(rows,key=lambda x:(x['county'],x['label'].casefold()))

def flood_rows(payload):
    out=[]
    for f in payload.get('features',[]):
        a=f.get('attributes',{});g=f.get('geometry') or {};p=coordinate(g.get('y'),g.get('x'))
        if p:out.append({**p,'id':str(a.get('OBJECTID')),'source':FLOOD_SOURCE})
    return out

def load(root=ROOT):
    out={}
    for k,filename in FILES.items():
        try:
            x=json.loads((Path(root)/'data'/filename).read_text()); rows=x['records']
            if x.get('version')!=1 or not isinstance(rows,list) or not rows:continue
            out[k]=x
        except (OSError,ValueError,KeyError,TypeError):pass
    return out

def summary(data):
    return {k:{'available':k in data,'records':len(data.get(k,{}).get('records',[])),'source':{'bridges':SOURCE_PAGE,'hospitals':HOSPITAL_SOURCE,'wind':WIND_SOURCE,'flood':FLOOD_SOURCE}[k],'retrieved':data.get(k,{}).get('retrieved'),'sha256':data.get(k,{}).get('sha256')} for k in FILES}

def contains(geometry,lat,lon):
    polys=[geometry['coordinates']] if geometry['type']=='Polygon' else geometry['coordinates'] if geometry['type']=='MultiPolygon' else []
    return any(p and ring_contains(lon,lat,p[0]) and not any(ring_contains(lon,lat,h) for h in p[1:]) for p in polys)

def exposure(p,data):
    winds=data.get('wind',{}).get('records',[]);flood=data.get('flood',{}).get('records',[])
    kt=max((r['knots'] for r in winds if contains(r['geometry'],p['lat'],p['lon'])),default=0) if winds else None
    nearby=min((distance(p,q) for q in flood),default=None)
    return {'wind_swath_kt':kt,'nearby_high_water_mark_km':round(nearby,2) if nearby is not None else None,'interpretation':'Exposure context only; no local safety, damage or accessibility inference.'}

def sample(data,selection,limit=24):
    """A transparent bounded sample from public inventories; no inferred need.
    Round-robin by county and category before adding more records. Reserve space
    for Gemini essential-service references and prioritize named causeways.
    """
    groups={}
    for source in ('hospitals','bridges'):
        for r in data.get(source,{}).get('records',[]):
            c=r['county'];kind=r['task_kind']
            if c in selection:groups.setdefault((c,kind),[]).append(r)
    for key,rows in groups.items():rows.sort(key=lambda r:(not r['label'].startswith('Sanibel Causeway'),not r.get('named_causeway',False),r.get('verified_location_flag')!='V',r['label'].casefold()))
    order=sorted(groups,key=lambda k:({'red':0,'yellow':1,'green':2}[selection[k[0]]],k[0],k[1]!='hospital'))
    picked=[]
    # One of each type per county first. If capacity permits, second per type.
    for n in range(2):
        for k in order:
            if len(picked)>=limit:break
            if n<len(groups[k]):picked.append(groups[k][n])
    points=[];audit=[]
    for r in picked:
        priority=selection[r['county']];p={**r,'area':r['county']+' County','research_region':r['county']+' County','priority':priority,'weight':WEIGHTS[priority],'inventory_origin':True}
        points.append(p)
        audit.append({'name':r['label'],'type':r['task_kind'],'locality':r['county']+' County','note':r['location_basis']+'; identity/location only. Historical operation and damage unknown.','status':'assessment','resolution_note':'Public inventory reference; not a staging site.','address_sources':[{'url':r['source'],'title':'Public inventory'}],'inventory_origin':True})
    counts={c:{kind:len(groups.get((c,kind),[])) for kind in ('hospital','bridge')} for c in selection}
    return points,audit,counts

def merge_targets(inventory,ai,limit=24):
    # Keep county/type diversity; prefer inventory identity on a same-kind match.
    combined=[]
    for p in inventory+ai:
        if any(p['task_kind']==q['task_kind'] and (p['label'].casefold()==q['label'].casefold() or distance(p,q)<.2) for q in combined):continue
        combined.append(p)
    chosen=[];groups={}
    for p in combined:groups.setdefault((p['area'],p['task_kind']),[]).append(p)
    keys=sorted(groups,key=lambda k:({'red':0,'yellow':1,'green':2}[groups[k][0]['priority']],k[0],{'hospital':0,'bridge':1,'critical service':2}.get(k[1],3)))
    for n in range(max(map(len,groups.values()),default=0)):
        for k in keys:
            if n<len(groups[k]) and len(chosen)<limit:chosen.append(groups[k][n])
    return [{**p,'id':f'P{i+1:02}'} for i,p in enumerate(chosen)]
