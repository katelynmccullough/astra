"""Resolve source-linked public facility addresses for a hypothetical comparison.
No facility identity, property access, or aviation suitability is established by geocoding.
"""
import json, re, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from math import isfinite
from facilities import county_at
from model import distance
from coverage_research import MAX_LEADS

ENDPOINT='https://geocoding.geo.census.gov/geocoder/locations/onelineaddress'

def geocode(address, opener=None):
    if not isinstance(address,str) or not re.match(r'^\s*\d+\s+\S',address) or not re.search(r'\b(?:FL|Florida)[,\s]+\d{5}(?:-\d{4})?\s*$',address,re.I) or len(address)>200:
        return None
    url=ENDPOINT+'?'+urllib.parse.urlencode({'address':address,'benchmark':'Public_AR_Current','format':'json'})
    try:
        with (opener or urllib.request.urlopen)(url,timeout=12) as response:
            matches=json.load(response)['result']['addressMatches']
        if not isinstance(matches,list) or len(matches)!=1:return None
        match=matches[0]; comp=match['addressComponents']; coords=match['coordinates']
        if comp['state'].upper()!='FL' or comp['zip']!=re.search(r'\b(\d{5})(?:-\d{4})?\s*$',address).group(1):return None
        if match['matchedAddress'].split()[0]!=address.strip().split()[0]:return None
        lat,lon=float(coords['y']),float(coords['x'])
        if not all(map(isfinite,(lat,lon))):return None
        return {'lat':lat,'lon':lon,'matched_address':match['matchedAddress']}
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError):return None


def resolve_leads(leads,points,counties,existing,lookup=geocode,enabled=True,max_distance=35):
    """Auto-add unique, source-linked address matches as simulation-only references.
    No user-entered addresses or assessment coordinates are sent to the geocoder.
    """
    def locate(lead):
        if not enabled:return None,'Excluded by marked-sites-only setting'
        if not lead.get('address_sources') or not lead.get('address'):return None,'No source-linked street address'
        match=lookup(lead['address'])
        if not match:return None,'Address lookup did not return a unique match'
        try:
            lat,lon=match['lat'],match['lon']; county=county_at(lat,lon,counties)
            if not county or not any(distance(p,match)<=max_distance for p in points):return None,'Outside the study area'
        except (ValueError,TypeError,KeyError):return None,'Invalid location match'
        return {**match,'city':county},None
    # Bounded independent lookups. Only public research addresses are submitted.
    with ThreadPoolExecutor(max_workers=3) as pool: located=list(pool.map(locate,leads[:MAX_LEADS]))
    sites=[]; statuses=[]
    for i,(lead,(match,reason)) in enumerate(zip(leads[:MAX_LEADS],located),1):
        manual=next((s for s in existing if s['name'].casefold().strip()==lead['name'].casefold().strip()),None)
        if manual:statuses.append({**lead,'status':'already_included','candidate_id':manual['id'],'resolution_note':'Existing reference used'});continue
        if not match:statuses.append({**lead,'status':'unresolved','resolution_note':reason});continue
        overlap=next((s for s in existing+sites if distance(s,match)<.10),None)
        if overlap:statuses.append({**lead,'status':'already_included','candidate_id':overlap['id'],'resolution_note':'Nearby reference already included (within 100 m)'});continue
        code=f'AI{i:02}'
        sites.append({'id':code,'name':lead['name'],'type':lead['type'],'origin':'geocoded_research','candidate_basis':'Gemini lead / Census address match','lat':round(match['lat'],6),'lon':round(match['lon'],6),'city':match['city'],'matched_address':match['matched_address'],'source':lead['address_sources'][0]['url'],'research_note':lead['note']+' Public address matched to an approximate Census street location. Assumed eligible only for the simulation; identity, access and suitability remain unverified.'})
        statuses.append({**lead,'status':'included','candidate_id':code,'resolution_note':'Approximate public address match; assumed eligible in simulation'})
    return sites,statuses
