"""User-selected county planning tiers; no measured hazard inference."""
from model import WEIGHTS
from facilities import county_at
import storm_replay as storm

def build(selection, counties):
    known={c['name']:c for c in counties}
    if not isinstance(selection,dict) or not selection or len(selection)>len(known):
        raise ValueError('Select at least one Florida county.')
    if any(k not in known or v not in ('red','yellow','green') for k,v in selection.items()):
        raise ValueError('Invalid county or priority.')
    samples=[]
    for name,priority in sorted(selection.items()):
        c=known[name]; lon,lat=c['center']
        # Internal county reference only, never an assessment task or exported marker.
        samples.append({'id':f'R{len(samples)+1:02}','lat':lat,'lon':lon,'area':name+' County','research_region':name+' County','priority':priority,'weight':WEIGHTS[priority],'study_region':'county_plan'})
    return {'id':'county_plan','title':'Custom county scenario','date':'User-defined', 'summary':'County priorities are user assumptions, not observed damage. Named public infrastructure discovered in selected counties becomes the assessment sample. Red counties are excluded from staging; yellow, green and unclassified counties may be compared as hypothetical references only. Unclassified does not mean safe. Discovery is bounded and incomplete; no county area is claimed surveyed.', 'sources':[], 'areas':[{'name':k,'tier':v} for k,v in sorted(selection.items())], 'research_samples':samples,'points':[],'profiles':storm.PROFILES}

def screen(sites,counties,selection):
    eligible,excluded=storm.screen(sites,counties,lambda c:selection.get((c or '').removesuffix(' County'),'unclassified') if c else 'unknown', allowed=('yellow','green','unclassified'))
    for s in excluded:s['exclusion_reason']=s['exclusion_reason'].replace('Historical county screen','Selected county screen').replace('Historical replay:','County scenario:')
    return eligible,excluded
