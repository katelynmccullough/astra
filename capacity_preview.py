"""Display the existing resource sizing solution; never call the MILP solver here."""
from copy import deepcopy
from collections import Counter, defaultdict
from math import ceil
from model import distance, radius, FACTORS
from aircraft_library import PROFILES, compatible


def make_preview(original, export_id):
    p=original['plan']; q=p.get('resource_analysis',{}); full=q.get('full_coverage',{})
    if full.get('status')!='optimal' or q.get('assigned',0)>=q.get('references',0) or not full.get('assignments'):
        return None
    points={x['id']:x for x in original['points']}; sites={x['id']:x for x in original['research']['sites']}
    caps={k:v+full['additional'][k] for k,v in q['available'].items()}; rounds=q['rounds']; limit=q['base_limit']
    groups=defaultdict(list)
    for a in full['assignments']:
        pid,k,sid=a['point'],a['aircraft'],a['base']
        if pid not in points or sid not in sites or k not in caps or not compatible(k,sites[sid]):raise ValueError('Invalid recommendation assignment')
        d=distance(points[pid],sites[sid])
        if d>radius(PROFILES[k])*FACTORS[0]+1e-9:raise ValueError('Recommendation exceeds modeled range')
        groups[k,sid].append(dict(point=pid,aircraft=k,base=sid,round_trip_km=round(2*d,2)))
    if Counter(a['point'] for a in full['assignments'])!=Counter({k:1 for k in points}):raise ValueError('Recommendation does not cover each reference once')
    assignments=[]; deployments=[]; used=Counter()
    for (k,sid),group in sorted(groups.items()):
        count=ceil(len(group)/rounds); used[k]+=count
        deployments.append(dict(aircraft=k,base=sid,count=count))
        for i,a in enumerate(sorted(group,key=lambda x:(-points[x['point']]['weight'],x['round_trip_km'],x['point']))):
            a.update(round=1+i//count,aircraft_number=1+i%count); assignments.append(a)
    if any(used[k]>caps[k] or caps[k]>8 for k in caps):raise ValueError('Recommendation exceeds fleet')
    bases={d['base'] for d in deployments}
    if limit is not None and len(bases)>limit:raise ValueError('Recommendation exceeds site limit')
    assignments.sort(key=lambda a:(a['round'],a['base'],a['aircraft'],a['aircraft_number']))
    counts=Counter(a['base'] for a in assignments)
    total=sum(x['weight'] for x in points.values())
    out=deepcopy(original); op=out['plan']
    out['scenario_view']='full_capacity'; out['original_export_id']=original['export_id'];out['export_id']=export_id
    out['original_assigned']=q['assigned'];out['additional_fleet']=dict(full['additional'])
    out['resources'].update(fleet_counts=caps,jetson=caps['jetson'],uas=caps['uas'])
    op.update(selected=dict(reduced_weight=total,nominal_weight=total,assignments=assignments,nominal_assignments=deepcopy(assignments),deployments=deployments,hq=max(sorted(counts),key=counts.get)),fleet_counts=caps,full_coverage_met=True,require_all=False)
    # Original baselines remain original-fleet comparisons, explicitly labeled by UI/PDF.
    op['consolidation']=None;op['site_audit']=[];op['alternatives']=[];op['evaluated']=0
    op['diagnostics'].update(capacity_weight=total,reachable_weight=total,out_of_range=[],capacity_or_distribution_gap=[])
    out['home_comparison']=None
    for v in out.get('critical_summary',{}).values():v['assigned']=v['total']
    for v in out.get('county_discovery',{}).values():v['assigned']=v['references']
    # Keep the original recommendation table, not a second optimization.
    return out
