"""Conservative, hypothetical site-screening policy derived from user priorities.
Not a damage prediction, verified hazard map, or navigable flight exclusion zone.
"""
from model import distance
from priority_areas import RADIUS_KM, containing_polygon
from facilities import ring_contains

LINK_KM = 2 * RADIUS_KM


def hull(coords):
    pts = sorted(set(map(tuple, coords)))
    def cross(o,a,b):
        return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lower=[]; upper=[]
    for p in pts:
        while len(lower)>1 and cross(lower[-2],lower[-1],p)<=0: lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper)>1 and cross(upper[-2],upper[-1],p)<=0: upper.pop()
        upper.append(p)
    ring=lower[:-1]+upper[:-1]
    return [list(p) for p in ring+[ring[0]]] if len(ring)>=3 else []


def build_zones(points,counties):
    # No joining separate mapped land polygons or remote red observations.
    red=[p for p in points if p['priority']=='red']
    polys=[containing_polygon(p,counties) for p in red]
    remaining=set(range(len(red))); zones=[]
    while remaining:
        seed=min(remaining);remaining.remove(seed);group=[seed]
        for i in group:
            adjacent=[j for j in sorted(remaining) if polys[i] is not None and polys[i] is polys[j] and distance(red[i],red[j])<=LINK_KM+1e-9]
            for j in adjacent: remaining.remove(j);group.append(j)
        members=[red[i] for i in group]
        zones.append({'points':members,'hull':hull([(p['lon'],p['lat']) for p in members]),'polygon':polys[seed]})
    return zones


def reason(site,zones,counties):
    # Buffer is conservatively applied without clipping: a nearby site across
    # a narrow waterway is also flagged, regardless of display land clipping.
    for z in zones:
        near=[p['id'] for p in z['points'] if distance(p,site)<=RADIUS_KM+1e-9]
        if near:return 'Inside the assumed high-priority buffer ('+', '.join(near)+')'
        if z['hull'] and containing_polygon(site,counties) is z['polygon'] and ring_contains(site['lon'],site['lat'],z['hull']):
            return 'Inside the assumed high-priority cluster envelope ('+', '.join(p['id'] for p in z['points'])+')'
    return None


def screen(sites,zones,counties,enabled):
    eligible=[]; excluded=[]
    for s in sites:
        why=reason(s,zones,counties) if enabled else None
        if why:excluded.append({**s,'exclusion_reason':why})
        else:eligible.append(s)
    return eligible,excluded
