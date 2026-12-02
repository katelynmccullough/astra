"""Downloadable, server-generated planning report. No external requests."""
from io import BytesIO
from xml.sax.saxutils import escape, quoteattr
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Flowable, PageBreak, KeepTogether
from reportlab.lib.pagesizes import letter
from math import cos, radians
from priority_areas import buffer_ring, containing_polygon, RADIUS_KM

INK=colors.HexColor('#292923'); PAPER=colors.HexColor('#F4F2EE'); LINE=colors.HexColor('#D9D6CC'); MUTED=colors.HexColor('#65635A'); GREEN=colors.HexColor('#66846C')
PRIORITY={'red':'High','yellow':'Medium','green':'Low'}
PC={k:colors.HexColor(v) for k,v in {'red':'#AC493E','yellow':'#C69D38','green':'#66846C'}.items()}
MODES={'inventory_only':'Public inventories / no AI results','live_grounded':'Live Gemini / web sources returned','cached_grounded':'Saved Gemini / web sources returned','live_catalog_ai':'Live Gemini / no web search','cached_catalog_ai':'Saved Gemini / no web search','catalog_only':'Local catalog / no AI','catalog_after_unverified':'Local catalog / Gemini returned no sources'}
class StudyMap(Flowable):
    def __init__(self,plan,counties,width=516,height=204):
        Flowable.__init__(self);self.width=width;self.height=height;self.plan=plan;self.counties=counties
    def draw(self):
        c=self.canv; p=self.plan; points=p['points']; chosen=p['plan']['selected']; selected={a['base'] for a in chosen['deployments']}; sites=[s for s in p['research']['sites'] if s['id'] in selected]; ext=points+sites+([p['home']] if p.get('home') else [])+([p['coordination']] if p.get('coordination') else [])
        if p.get('storm_replay'):ext=ext+p['storm_replay']['track']
        if p.get('county_scenario'):
            selected={a['name'] for a in p['county_scenario']['areas']}
            for county in self.counties:
                if county['name'] not in selected:continue
                g=county['geometry'];polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
                for poly in polys:
                    ext=ext+[{'lon':x,'lat':y} for x,y in poly[0]]
        lat=(min(q['lat'] for q in ext)+max(q['lat'] for q in ext))/2; lon=(min(q['lon'] for q in ext)+max(q['lon'] for q in ext))/2; f=cos(radians(lat)); spanx=max(.025,max(abs((q['lon']-lon)*f) for q in ext)*2); spany=max(.025,max(abs(q['lat']-lat) for q in ext)*2); scale=min((self.width-62)/spanx,(self.height-52)/spany)
        def xy(lon0,lat0):return self.width/2+(lon0-lon)*f*scale,self.height/2+(lat0-lat)*scale
        c.saveState();clip=c.beginPath();clip.rect(0,0,self.width,self.height);c.clipPath(clip,stroke=0);c.setFillColor(colors.HexColor('#E4E9E6'));c.rect(0,0,self.width,self.height,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#E0DED2'));c.setStrokeColor(colors.HexColor('#B5B3A7'));c.setLineWidth(.45)
        zone_lookup={a['name']:a['tier'] for a in (p.get('storm_replay') or p.get('county_scenario') or {}).get('areas',[])}
        for county in self.counties:
            c.setFillColor(colors.HexColor({'red':'#D8AAA1','yellow':'#E6D4A5','green':'#BFCDBB'}.get(zone_lookup.get(county['name']),'#E0DED2')))
            g=county['geometry']; polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
            for poly in polys:
                path=c.beginPath()
                for ring in poly:
                    if not ring:continue
                    path.moveTo(*xy(*ring[0]))
                    for coord in ring[1:]:path.lineTo(*xy(*coord))
                    path.close()
                c.drawPath(path,fill=1,stroke=1,fillMode=0)
        # Visual context only: no new assessment points or change to the model.
        shades={'green':'#BFCDBB','yellow':'#E6D4A5','red':'#D8AAA1'}
        for priority in (() if (p.get('storm_replay') or p.get('county_scenario')) else ('green','yellow','red')):
            for q in points:
                if q['priority']!=priority:continue
                poly=containing_polygon(q,self.counties)
                if not poly:continue
                c.saveState(); boundary=c.beginPath()
                for ring in poly:
                    boundary.moveTo(*xy(*ring[0]))
                    for coord in ring[1:]:boundary.lineTo(*xy(*coord))
                    boundary.close()
                c.clipPath(boundary,stroke=0,fillMode=0)
                ring=buffer_ring(q);path=c.beginPath();path.moveTo(*xy(*ring[0]))
                for coord in ring[1:]:path.lineTo(*xy(*coord))
                path.close();c.setFillColor(colors.HexColor(shades[priority]));c.drawPath(path,fill=1,stroke=0);c.restoreState()
        for zone in ([] if (p.get('storm_replay') or p.get('county_scenario')) else p.get('concern_policy',{}).get('hulls',[])):
            ring=zone['ring']; member=next((q for q in points if q['id'] in zone['point_ids']),None)
            poly=containing_polygon(member,self.counties) if member else None
            if not poly:continue
            c.saveState(); boundary=c.beginPath()
            for edge in poly:
                boundary.moveTo(*xy(*edge[0]))
                for coord in edge[1:]:boundary.lineTo(*xy(*coord))
                boundary.close()
            c.clipPath(boundary,stroke=0,fillMode=0)
            path=c.beginPath();path.moveTo(*xy(*ring[0]))
            for coord in ring[1:]:path.lineTo(*xy(*coord))
            path.close();c.setFillColor(colors.HexColor('#D8AAA1'));c.setStrokeColor(PC['red']);c.setLineWidth(.7);c.drawPath(path,fill=1,stroke=1);c.restoreState()
        # A light geographic grid keeps local county-only maps readable.
        c.setStrokeColor(colors.HexColor('#C5C3B9'));c.setLineWidth(.35);c.setDash([2,3]);c.setFont('Helvetica',7);c.setFillColor(MUTED)
        from math import ceil, floor
        latspan=self.height/scale; lonspan=self.width/(f*scale)
        step=next((v for v in (.01,.02,.05,.1,.2,.5,1,2,5) if v>=max(latspan,lonspan)/6),5)
        for i in range(ceil((lon-lonspan/2)/step),floor((lon+lonspan/2)/step)+1):
            x,_=xy(i*step,lat);c.line(x,0,x,self.height);c.drawString(x+2,4,f'{i*step:.2f}')
        for i in range(ceil((lat-latspan/2)/step),floor((lat+latspan/2)/step)+1):
            _,y=xy(lon,i*step);c.line(0,y,self.width,y);c.drawString(4,y+2,f'{i*step:.2f}')
        c.setDash([]);c.setFillColor(INK);c.setFont('Helvetica-Bold',8);c.drawRightString(self.width-8,self.height-13,'NORTH UP / COORDINATE GRID')
        if p.get('storm_replay'):
            fixes=p['storm_replay']['track'];c.setStrokeColor(colors.HexColor('#24258C'));c.setLineWidth(1.5);c.setDash([5,3]);path=c.beginPath();path.moveTo(*xy(fixes[0]['lon'],fixes[0]['lat']))
            for fix in fixes[1:]:path.lineTo(*xy(fix['lon'],fix['lat']))
            c.drawPath(path,stroke=1,fill=0);c.setDash([]);c.setFillColor(colors.HexColor('#24258C'))
            for fix in fixes:c.circle(*xy(fix['lon'],fix['lat']),2,fill=1,stroke=0)
        # Display assignment associations, not navigable routes.
        assigned={a['point'] for a in chosen['assignments']};active={a['base'] for a in chosen['assignments']}
        for a in chosen['assignments']:
            q=next(q for q in points if q['id']==a['point']);s=next(s for s in sites if s['id']==a['base']);x,y=xy(q['lon'],q['lat']);bx,by=xy(s['lon'],s['lat']);c.setStrokeColor(colors.white);c.setLineWidth(3);c.setDash([]);c.line(bx,by,x,y);c.setStrokeColor(INK if a['aircraft']=='jetson' else GREEN);c.setLineWidth(1.4);c.setDash([] if a['aircraft']=='jetson' else [3,2]);c.line(bx,by,x,y)
        c.setDash([])
        for s in sites:
            x,y=xy(s['lon'],s['lat']);c.setFillColor(INK if s['id'] in active else colors.white);c.setStrokeColor(INK);c.rect(x-4,y-4,8,8,fill=1,stroke=1);c.setFillColor(INK);c.setFont('Helvetica-Bold',8);c.drawString(x+6,y+7,s['id'])
        for s,label in [(p.get('home'),'HOME'),(p.get('coordination'),'COORD')]:
            if s:
                x,y=xy(s['lon'],s['lat']);c.setFillColor(colors.white);c.setStrokeColor(INK);c.rect(x-4,y-4,8,8,fill=1,stroke=1);c.setFillColor(INK);c.setFont('Helvetica-Bold',7);c.drawString(x+6,y-11,label)
        for q in points:
            x,y=xy(q['lon'],q['lat']);c.setStrokeColor(INK);c.setLineWidth(1.2);c.setDash([] if q['id'] in assigned else [2,2]);c.circle(x,y,7,stroke=1,fill=0);c.setDash([]);c.setFillColor(PC[q['priority']]);c.circle(x,y,4.6,stroke=0,fill=1);c.setFillColor(INK);c.setFont('Helvetica-Bold',7);c.drawString(x+8,y+2,q['id'])
        c.restoreState();c.setStrokeColor(LINE);c.rect(0,0,self.width,self.height,stroke=1,fill=0)

def build_pdf(result,counties):
    buf=BytesIO();doc=SimpleDocTemplate(buf,pagesize=letter,rightMargin=48,leftMargin=48,topMargin=46,bottomMargin=48,title='ASTRA | Response plan',author='ASTRA research prototype');base=getSampleStyleSheet()
    styles={
        'title':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=32,leading=34,textColor=INK,spaceAfter=10),
        'eyebrow':ParagraphStyle('eyebrow',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=MUTED,spaceAfter=8),
        'h':ParagraphStyle('h',fontName='Helvetica-Bold',fontSize=17,leading=21,textColor=INK,spaceBefore=14,spaceAfter=7),
        'body':ParagraphStyle('body',fontName='Helvetica',fontSize=10,leading=14,textColor=INK,spaceAfter=6),
        'small':ParagraphStyle('small',fontName='Helvetica',fontSize=8.5,leading=12,textColor=MUTED,spaceAfter=5),
        'cell':ParagraphStyle('cell',fontName='Helvetica',fontSize=9,leading=12,textColor=INK),
        'th':ParagraphStyle('th',fontName='Helvetica-Bold',fontSize=8,leading=11,textColor=MUTED),
        'stat':ParagraphStyle('stat',fontName='Helvetica-Bold',fontSize=26,leading=30,textColor=INK)}
    def para(t,k='body'):return Paragraph(escape(str(t)),styles[k])
    def table(rows,widths):
        t=Table([[para(x,'th' if i==0 else 'cell') for x in row] for i,row in enumerate(rows)],colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PAPER),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.45,LINE),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]));return t
    p=result['plan'];s=p['selected'];r=result['research'];points=result['points'];a=s['assignments'];byid={x['id']:x for x in r['sites']};name=lambda i:byid.get(i,{}).get('name',i or 'Not selected');pct=round(s['reduced_weight']/p['total_weight']*100);mode=('SYNTHETIC TEST FIXTURE / not a live research result' if r.get('model')=='gemini-test' else MODES.get(r['mode'],r['mode']));story=[para('ASTRA / FIELD INTELLIGENCE     •     FLORIDA','eyebrow'),para('Response plan.','title'),para('Civilian disaster reconnaissance simulation | '+str(result['created'])[:10]),para(mode,'small')]
    replay=bool(result.get('storm_replay') or result.get('county_scenario')); aircraft_label=lambda k:p['profiles'].get(k,{}).get('label') or (('Crewed aircraft' if k=='jetson' else 'Long-endurance UAS') if replay else ('Jetson' if k=='jetson' else 'Drone'))
    if result.get('case_study'):story.append(para(result['case_study']['title']+' | '+result['case_study']['date'],'small'))
    if replay:
        story.append(para('User-selected county concern tiers; no verified damage or safe staging.' if result.get('county_scenario') else 'Historical track and county concern tiers; green means outside the selected response designation, not verified safe. No flights during the storm.','small'))
        if result.get('county_discovery'):
            rows=result['county_discovery'];story.append(para(f"Counties represented by resolved assessment references: {sum(bool(v['references']) for v in rows.values())} / {len(rows)}. This is not area coverage.",'small'))
            story.append(table([['Selected county','Assigned / resolved']]+[[k,f"{v['assigned']} / {v['references']}" if v['references'] else 'No resolved references'] for k,v in result['county_discovery'].items()],[320,196]))
        if result.get('critical_summary'):
            story.append(table([['Assessment reference type','Assigned / total']]+[[{'hospital':'Hospital','critical service':'Other essential service','bridge':'Bridge'}[k],f"{v['assigned']} / {v['total']}"] for k,v in result['critical_summary'].items()],[320,196]))
    if p.get('consolidation'):
        z=p['consolidation'];story.append(para(f"Base limit: {z['max_sites'] or 'unrestricted'}; {z['used_sites']} sites reserved. Without the limit: {z['unrestricted_sites']} sites, {round(100*z['unrestricted_weight']/p['total_weight'])}% priority coverage (same rounds and fleet).",'small'))
    if p.get('require_all'):story.append(para(('Every location required: all checks assigned.' if p['full_coverage_met'] else 'Every location required: INFEASIBLE; partial comparison only.')+f" Entered {p['requested_rounds']} rounds, selected {p['rounds']}; same fleet and range.",'small'))
    if r.get('research_saved_at'):story.append(para('Research captured: '+r['research_saved_at']+(' | Saved research; new provider attempts: '+str(r.get('current_request_count',0)) if r['mode']=='cached_grounded' else ''),'small'))
    if r.get('warning'):story.append(para(r['warning'],'small'))
    if r.get('catalog_pre_screened_count'):story.append(para(f"{r['catalog_pre_screened_count']} catalog references screened out before shortlisting.",'small'))
    for x in r.get('diagnostics',[]):
        if x.get('research_pass'):story.append(para(f"{x['research_pass']}: {x.get('status','unknown')} — {x.get('records',0)} records, {x.get('source_linked',0)} source-linked. {x.get('reason','')}",'small'))
    stats=Table([[para(f'{len(a)} / {len(points)}','stat'),para(f'{len(s["nominal_assignments"])} / {len(points)}' if replay else f'{pct}%','stat'),para(len({d['base'] for d in s['deployments']}),'stat')],[para('Places aircraft could check','small'),para('Nominal-range checks' if replay else 'Share of total priority covered','small'),para('Sites reserved (both ranges)','small')]],colWidths=[172]*3);stats.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PAPER),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),8),('LEFTPADDING',(0,0),(-1,-1),12)]));story += [stats,Spacer(1,12),StudyMap(result,counties),para((('Map: user-selected county concern tiers. ' if result.get('county_scenario') else 'Map: county colors = retrospective concern tiers; blue dashed track = selected historical storm fixes. ') if replay else 'Map: colored dots = user priorities; ')+'Solid rings = assigned; dashed rings = unchecked; filled squares = active sites; hollow squares = alternate-range reserves. Lines = illustrative assignment links, not flight paths. Shading is not confirmed damage.','small'),para('Where aircraft could be positioned','h')]
    rows=[['Role','Reference']]
    for d in s['deployments']:rows.append([f"{d['count']} {aircraft_label(d['aircraft'])}",name(d['base'])])
    rows.append(['Coordination',result['coordination']['name'] if result.get('coordination') else name(s.get('hq'))]);story.append(table(rows,[155,361]));story.append(para('Remaining candidate facilities are assumed eligible for simulation only. Public address matches are approximate; facility identity, access, charging, permissions and safety are not verified.','small'))
    if result.get('home_comparison') and result['home_comparison'].get('excluded'):
        story.append(para('Home base excluded by assumed red-area staging policy.','small'))
    elif result.get('home_comparison'):
        b=result['home_comparison'];story += [para('Stay or move?','h'),para(f"From {result['home']['name']}, {b['count']} of {len(points)} places could be checked. At the compared sites, {len(a)} could be checked with the same aircraft. Assumes aircraft already positioned; relocation not modeled.")]
    fleet_desc=', '.join(f'{n} {aircraft_label(k)}' for k,n in result['resources'].get('fleet_counts',{'jetson':result['resources']['jetson'],'uas':result['resources']['uas']}).items() if n)
    story += [PageBreak(),para('ASTRA / ASSIGNMENTS','eyebrow'),para('What still needs checking.','title'),para(f"Fleet: {fleet_desc}. {p['rounds']} hypothetical assessment rounds; one check per aircraft per round." )]
    assignments={x['point']:x for x in a}; rows=[['Place','Priority','Simulated assignment','Reference']]
    for q in points:
        z=assignments.get(q['id']);rows.append([q['id']+' / '+q.get('label',q['area']),PRIORITY[q['priority']],(aircraft_label(z['aircraft']) + f" / round {z.get('round',1)}") if z else 'Still needs checking',name(z['base']) if z else '—'])
    story.append(table(rows,[128,62,146,180]));story += [para('How the model compares plans','h'),para(('Mandatory mode: require all points in both range scenarios. If infeasible, maximize check count before weight. ' if p.get('require_all') else '')+(('Custom county objective: twice the county priority weight (5/3/1), plus one for hospitals; compare nominal performance and minimize distinct bases among equally scoring alternatives. ' if result.get('county_scenario') else 'Normal replay objective: prioritize hospital references, then bridges and other essential-service references under reduced-range assumptions; compare nominal performance and minimize distinct bases among equally scoring alternatives. ') if replay else 'Priority weights: high 5, medium 3, low 1. Maximize weighted coverage with 80% of assumed range, then compare nominal coverage and count, minimizing distinct staging sites before distance. ')+'Aircraft may be distributed across multiple sites. Each stays at its assigned site across rounds; the displayed fleet includes aircraft reserved for either range scenario. Rounds assume fresh batteries and ready crews; no elapsed-time or recharge model. No live flight guidance.'),table([['Aircraft','Endurance','Speed','Reserve','Nominal radius']]+[[v['name'],f"{v['endurance']} min",f"{v['speed']} km/h",f"{v['reserve']}%",f"{p['radii'][k]} km"] for k,v in p['profiles'].items()],[175,80,80,72,109]),para('Illustrative assumptions, not validated aircraft performance. The model excludes airspace, weather, obstacles, charging, actual disaster conditions and repositioning logistics.','small')]
    story += [para('Coverage target','h'),para(f"{'All locations required: ' + ('met' if p['full_coverage_met'] else 'infeasible; partial comparison only') if p.get('require_all') else 'Assessment gaps (counts, not area surveyed)' if replay else 'At least 90% priority coverage: ' + ('met' if s['reduced_weight']>=p['diagnostics']['target_weight'] else 'not met')}. {len(p['diagnostics']['out_of_range'])} locations are outside the reduced range of every eligible reference; {len(p['diagnostics']['capacity_or_distribution_gap'])} reachable locations remain unassigned. Single-round {'single-base' if p.get('baseline_kind')=='single_base' else 'legacy'} baseline: {round(100*p['baseline']['single_site_pair_weight']/p['total_weight'])}%. Distributed single-round result: {round(100*p['baseline']['single_round_distributed_weight']/p['total_weight'])}%." )]
    q=p.get('resource_analysis')
    if q:
        full=q['full_coverage'];best=q['max_count'];ok=full['status']=='optimal';n=q['references']
        story += [PageBreak(),para('ASTRA / RESOURCE COMPARISON','eyebrow'),para('Fleet adequacy.','title'),para(f"Selected priority plan: {q['assigned']}/{n}. Maximum count with the same fleet: {str(best['count'])+'/'+str(n) if best['status']=='optimal' else 'not established'}. Theoretical slot ceiling before geography: {q['slot_ceiling']}/{n}. Minimum extra aircraft by slots alone: {q['slot_lower_bound']}.",'small')]
        if ok:
            story.append(para(f"Minimum additional aircraft: {sum(full['additional'].values())}. One solution covers all {n} resolved references with {sum(full['deployed'].values())} deployed aircraft at {full['bases']} modeled base(s)."))
        else:story.append(para('Full coverage infeasible within the bounded fleet and site assumptions.' if full['status']=='infeasible' else 'Minimum additional fleet not established within the solve limit.'))
        story.append(table([['Aircraft','Available','Reserved','Checks','Add','After']]+[[aircraft_label(k),q['available'][k],q['reserved'][k],q['checks_by_type'][k],full['additional'][k] if ok else '—',q['available'][k]+full['additional'][k] if ok else '—'] for k in q['available']],[166,70,70,70,70,70]))
        story.append(para(f"Counterfactual only. Same {q['rounds']} rounds, screened sites, reduced range and base limit ({q['base_limit'] or 'unrestricted'}). Maximum eight per type. Count-first comparison does not prioritize hospitals. Added aircraft minimize quantity, not cost. Incomplete discovery may underestimate need; no changes to the saved plan.",'small'))
    story += [PageBreak(),para('ASTRA / EVIDENCE','eyebrow'),para('Research record.','title'),para(mode),para(f"Model: {r.get('model') or 'None'} | Candidate references: {len(r['sites'])}",'small')]
    if r.get('warning'):story.append(para(r['warning']))
    if r.get('gap_research'):
        g=r['gap_research']; story.append(para('Supplemental regional research: '+g['status']+(f". Named references before / after: {g.get('initial_assessment_count',0)} / {g.get('final_assessment_count',0)}." if replay else f". Additional located sites: {g['additional_sites']}. Initial geographically unreachable priority units: {g['initial_unreachable_weight']}; final: {g['final_unreachable_weight']}.")+' No aircraft assumptions changed.','small'))
    if result.get('concern_policy',{}).get('enabled'):
        story += [para('Assumed high-priority area screen','h'),para(('Red counties excluded; yellow, green and unclassified references may be compared. No zone is verified safe.' if result.get('county_scenario') else 'Yellow and green county references are eligible in the historical replay; red and unknown counties are excluded. No zone is verified safe.') if replay else 'Sites inside a 2 km red buffer or a connected red cluster envelope were excluded. This is a hypothetical precaution, not a verified hazard map or flight approval.','small')]
        for x in r.get('excluded_sites',[]):story.append(para(x['name']+': '+x['exclusion_reason'],'small'))
        if result['concern_policy'].get('coordination_warning'):story.append(para('User-entered coordination center also lies in an assumed concern area.','small'))
    if r.get('only_reviewed'):story.append(para('Only user-marked sites were eligible for numerical comparison.'))
    if result.get('case_study'):
        case=result['case_study'];story += [para('Historical scenario evidence','h'),para(case['summary'],'small')]
        for x in case['sources']:story.append(Paragraph('<link href='+quoteattr(x['url'])+' color="#45614C">'+escape(x['title'])+'</link>',styles['body']))
    story.append(para('Candidate references','h'))
    for x in r['sites']:
        story += [para(x['id']+' / '+x['name']+' / '+x.get('candidate_basis','Reference'),'body'),para(x.get('research_note') or 'Local catalog reference; no AI verification.','small')]
    if replay:
        story.append(para('Named assessment references','h'))
        for x in points:
            story.append(para(x['label']+' / '+x['task_kind']+' / '+x['location_basis'],'small'))
            story.append(Paragraph('<link href='+quoteattr(x['source'])+' color="#45614C">Public research evidence</link>',styles['small']))
            if x.get('inventory_source'):story.append(Paragraph('<link href='+quoteattr(x['inventory_source'])+' color="#45614C">2024 FHWA inventory</link>',styles['small']))
        story.append(para(f"Unresolved assessment leads: {result.get('unresolved_assessment_count',0)}. Not included in the assignment denominator. No complete inventory or actual storm damage is established.",'small'))
    if r.get('suggestions'):
        story.append(para('Gemini facility discovery','h'))
        for x in r['suggestions']:story += [para(x['name']+' / '+x['locality']),para(x['note']+' '+x.get('resolution_note',''),'small')]
    user_audit=[x for x in p.get('site_audit',[]) if byid[x['id']].get('origin')=='user_entered']
    if user_audit:
        rows=[['Your marked site','Within reach','From site alone','Selected checks']]
        for x in user_audit:rows.append([name(x['id']),x['reachable_count'],f"{x['solo_count']}/{len(points)} · {round(100*x['solo_weight']/p['total_weight'])}%",x['selected_count']])
        story += [para('Your marked sites','h'),table(rows,[200,92,112,112]),para('Every marked staging site was compared. From site alone assumes the entire fleet at that location.','small')]
    story.append(para('Sources returned by the provider','h'))
    if not r.get('sources'):story.append(para('No web sources returned. Do not treat this as verified facility research.'))
    for x in r.get('sources',[]):
        if x['url'].startswith(('https://','http://')):story.append(Paragraph('<link href='+quoteattr(x['url'])+' color="#45614C">'+escape(x['title'])+'</link>',styles['body']))
    story.append(para('Source links refer to the overall model response; claims require independent verification. Public coordinate catalog: OurAirports. Automatically located public facility addresses use approximate U.S. Census Geocoder street matches.','small'))
    def footer(c,d):
        c.saveState();c.setStrokeColor(LINE);c.line(48,35,564,35);c.setFont('Helvetica',8);c.setFillColor(MUTED);c.drawString(48,23,'ASTRA / RESEARCH PROTOTYPE / NOT FLIGHT APPROVAL');c.drawRightString(564,23,f'{d.page:02d}');c.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer);return buf.getvalue()
