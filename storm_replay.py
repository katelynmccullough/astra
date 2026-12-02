"""Retrospective county-level Milton exercise, not a wind or inundation model.
Historical track positions transcribed from the NOAA HURDAT2-derived table;
county tiers are a deliberately conservative policy based on Oct 12 FDEM records.
"""
from model import distance, radius
from facilities import county_at

TRACK_SOURCE='https://sysadmindoc.github.io/HurricaneMap/storms/milton-2024/'
FDEM='https://www.floridadisaster.org/news-media/news/202410122/'
# UTC, latitude, longitude, maximum sustained winds (kt), selected HURDAT2 fixes.
TRACK=[{'time':f'2024-10-{day}T{hour}:00Z','lat':lat,'lon':lon,'wind_kt':wind} for day,hour,lat,lon,wind in [
 ('09','00:00',23.0,-86.9,140),('09','06:00',23.8,-85.9,140),('09','12:00',25.0,-84.8,135),('09','18:00',26.3,-84.0,115),('10','00:00',27.3,-82.7,105),('10','00:30',27.4,-82.6,100),('10','06:00',28.1,-81.3,70),('10','12:00',29.0,-79.5,65)]]
RED=set('Hillsborough Pinellas Pasco Manatee Charlotte Lee Sarasota'.split())
ASSISTED=set('Brevard Charlotte Citrus Clay Collier DeSoto Duval Flagler Glades Hardee Hendry Hernando Highlands Hillsborough Lake Lee Manatee Marion Martin Okeechobee Orange Osceola Pasco Pinellas Polk Putnam Sarasota Seminole Sumter Volusia'.split()) | {'Indian River','Palm Beach','St. Johns','St. Lucie'}
CRITICAL_TYPES={'hospital','bridge','critical service'}
# Capability scenarios, deliberately not tied to a specific aircraft or certified performance.
PROFILES={'jetson':{'name':'Regional crewed aircraft (illustrative)','endurance':180,'speed':180,'reserve':25,'assessment':10},'uas':{'name':'Long-endurance UAS (illustrative)','endurance':120,'speed':100,'reserve':25,'assessment':10}}

def tier(county):
    name=(county or '').removesuffix(' County')
    return 'red' if name in RED else 'yellow' if name in ASSISTED else 'green' if name else 'unknown'

def replay(counties):
    areas=[]; points=[]
    for c in counties:
        t=tier(c['name']); lon,lat=c['center']; center={'lat':lat,'lon':lon}
        nearest=min(range(len(TRACK)),key=lambda i:distance(center,TRACK[i]))
        areas.append({'name':c['name'],'tier':t,'frame':nearest})
        if t=='red':
            # A representative planning sample, not a facility or observed incident.
            if county_at(lat,lon,counties)!=c['name']+' County':
                g=c['geometry']; polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
                found=False
                for poly in sorted(polys,key=lambda p:len(p[0]),reverse=True):
                    ring=poly[0]; x=sum(p[0] for p in ring)/len(ring);y=sum(p[1] for p in ring)/len(ring)
                    if county_at(y,x,counties)==c['name']+' County':lon,lat=x,y;found=True;break
                if not found:continue
            points.append({'lat':lat,'lon':lon,'priority':'red','label':c['name']+' County · regional overview','area':c['name']+' County','task_kind':'regional overview'})
    return {'id':'milton_replay','title':'Hurricane Milton / Florida replay','date':'2024-10-09','summary':'Retrospective exercise: selected NOAA best-track fixes (UTC) and the October 12 state response snapshot. Red = seven counties with documented embedded rescue/recovery teams; yellow = other counties receiving individual assistance in that snapshot; green = outside those designations, not confirmed safe. Animation reveals the retrospective zones at the nearest track frame, not at measured impact times. Whole counties are coarse screening areas. No county-center markers are assessment tasks. After research, named public critical-service references are displayed; they are not verified damaged facilities. Yellow and green references may enter the staging comparison; red and unknown zones are excluded. Plan only after the replay ends; no flights during the storm.', 'sources':[{'title':'NOAA NHC HURDAT2 archive','url':'https://www.nhc.noaa.gov/data/#hurdat'},{'title':'Transcribed best-track fixes (HURDAT2-derived table)','url':TRACK_SOURCE},{'title':'Florida Division of Emergency Management — October 12, 2024','url':FDEM},{'title':'NOAA post-storm aerial imagery (separate visual evidence)','url':'https://oceanservice.noaa.gov/news/oct24/ngs-storm-imagery-milton.html'}], 'track':TRACK,'areas':areas,'points':[],'research_samples':points,'profiles':PROFILES}

def screen(sites,counties,tier_for=tier,allowed=('green','yellow')):
    ok=[]; excluded=[]
    for s in sites:
        t=tier_for(county_at(s['lat'],s['lon'],counties))
        if s.get('type') in CRITICAL_TYPES:
            excluded.append({**s,'exclusion_reason':'Critical-service assessment references cannot be staging sites.'});continue
        if s.get('origin')=='geocoded_research' and s.get('type') not in {'airport','hangar','warehouse','public works'}:
            excluded.append({**s,'exclusion_reason':'Historical replay: unverified facility category is not a staging reference.'});continue
        if t not in allowed:excluded.append({**s,'exclusion_reason':f'Historical county screen: {t} zone; red and unknown areas are excluded.'})
        else:ok.append({**s,'zone_tier':t})
    return ok,excluded

def critical_targets(leads, points, counties, lookup, bridge_lookup=None, priority_for=None):
    """Source-linked public assessment references, never staging sites.
    Resolve independently, then select a bounded geographically diverse sample.
    """
    from concurrent.futures import ThreadPoolExecutor
    relevant=[lead for lead in leads if lead.get('type') in CRITICAL_TYPES]
    def locate(lead):
        if not lead.get('address_sources'):
            return None,'No provider-linked address or inventory evidence.'
        if lead['type']=='bridge':
            if lead.get('bridge_id') and bridge_lookup:
                m=bridge_lookup(lead['bridge_id'])
                if not m:return None,'Structure ID not found uniquely in the 2024 FHWA inventory.'
            elif lead.get('address'):
                m=lookup(lead['address'])
                if not m:return None,'Public crossing address did not resolve uniquely.'
            else:return None,'No source-linked FHWA structure ID or public crossing address.'
        else:
            if not lead.get('address'):return None,'No source-linked public street address.'
            m=lookup(lead['address'])
            if not m:return None,'Public address did not resolve uniquely.'
        county=county_at(m['lat'],m['lon'],counties)
        priority=(priority_for(county) if priority_for else ('red' if tier(county)=='red' else None)) if county else None
        if not priority:return None,'Resolved location is outside the selected assessment counties.'
        return (m,county,priority),None
    with ThreadPoolExecutor(max_workers=4) as pool: located=list(pool.map(locate,relevant))
    validated=[]; audit=[]
    for lead,(match,why) in zip(relevant,located):
        if not match:
            audit.append({**lead,'status':'target_unresolved','resolution_note':'Assessment lead not added: '+why});continue
        m,county,priority=match;kind=lead['type']
        if any(distance(m,p)<.10 and p.get('task_kind',kind)==kind for p in points+[p for p,_ in validated]):
            audit.append({**lead,'status':'target_unresolved','resolution_note':'Assessment lead not added: duplicate nearby reference of the same category.'});continue
        p={'lat':round(m['lat'],6),'lon':round(m['lon'],6),'area':county,'research_region':county,'priority':priority,'weight':{'red':5,'yellow':3,'green':1}[priority],'label':lead['name'],'task_kind':kind,'source':lead['address_sources'][0]['url'],'location_basis':'2024 FHWA bridge inventory reference' if kind=='bridge' and lead.get('bridge_id') else 'Approximate Census public address match',**({'bridge_inventory_id':lead['bridge_id'],'inventory_source':'https://www.fhwa.dot.gov/bridge/nbi/ascii2024.cfm'} if kind=='bridge' and lead.get('bridge_id') else {})}
        validated.append((p,lead))
    # Preserve geographic and category diversity before filling the sample cap.
    # This affects sampling, not the subsequent optimization priority objective.
    chosen=[];cap=max(0,24-len(points));order={'red':0,'yellow':1,'green':2}
    ranked=sorted(range(len(validated)),key=lambda i:(order[validated[i][0]['priority']],validated[i][0]['task_kind']!='hospital',i))
    represented=set()
    for i in ranked:
        area=validated[i][0]['area']
        if len(chosen)>=cap:break
        if area not in represented:chosen.append(i);represented.add(area)
    for kind in ('hospital','bridge','critical service'):
        if len(chosen)>=cap:break
        if not any(validated[i][0]['task_kind']==kind for i in chosen):
            match=next((i for i in ranked if validated[i][0]['task_kind']==kind and i not in chosen),None)
            if match is not None:chosen.append(match)
    while len(chosen)<cap and len(chosen)<len(validated):
        count={}
        for i in chosen:
            a=validated[i][0]['area'];count[a]=count.get(a,0)+1
        i=min((i for i in ranked if i not in chosen),key=lambda i:(count.get(validated[i][0]['area'],0),order[validated[i][0]['priority']],i))
        chosen.append(i)
    # Stable discovery order for map IDs and cache comparisons.
    accepted=[]
    for i,(p,lead) in enumerate(validated):
        if i not in chosen:
            audit.append({**lead,'status':'target_unresolved','resolution_note':'Resolved reference omitted by the bounded 24-reference sample limit.'});continue
        p['id']=f'P{len(points)+len(accepted)+1:02}';accepted.append(p)
        audit.append({**lead,'status':'assessment','resolution_note':('2024 FHWA inventory match; public bridge assessment reference, not a staging site.' if p.get('bridge_inventory_id') else 'Public critical-service assessment reference; not a staging site.')})
    # Return audits in original discovery order even when some leads fail validation.
    positions={lead['name'].casefold():i for i,lead in enumerate(relevant)}
    audit.sort(key=lambda a:positions[a['name'].casefold()])
    return accepted,audit
