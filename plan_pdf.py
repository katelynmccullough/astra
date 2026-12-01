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
MODES={'live_grounded':'Live Gemini / web sources returned','cached_grounded':'Saved Gemini / web sources returned','live_catalog_ai':'Live Gemini / no web search','cached_catalog_ai':'Saved Gemini / no web search','catalog_only':'Local catalog / no AI','catalog_after_unverified':'Local catalog / Gemini returned no sources'}
class StudyMap(Flowable):
    def __init__(self,plan,counties,width=516,height=204):
        Flowable.__init__(self);self.width=width;self.height=height;self.plan=plan;self.counties=counties
    def draw(self):
        c=self.canv; p=self.plan; points=p['points']; chosen=p['plan']['selected']; selected={a['base'] for a in chosen['deployments']}; sites=[s for s in p['research']['sites'] if s['id'] in selected]; ext=points+sites+([p['home']] if p.get('home') else [])+([p['coordination']] if p.get('coordination') else [])
        lat=(min(q['lat'] for q in ext)+max(q['lat'] for q in ext))/2; lon=(min(q['lon'] for q in ext)+max(q['lon'] for q in ext))/2; f=cos(radians(lat)); spanx=max(.025,max(abs((q['lon']-lon)*f) for q in ext)*2); spany=max(.025,max(abs(q['lat']-lat) for q in ext)*2); scale=min((self.width-62)/spanx,(self.height-52)/spany)
        def xy(lon0,lat0):return self.width/2+(lon0-lon)*f*scale,self.height/2+(lat0-lat)*scale
        c.saveState();clip=c.beginPath();clip.rect(0,0,self.width,self.height);c.clipPath(clip,stroke=0);c.setFillColor(colors.HexColor('#E4E9E6'));c.rect(0,0,self.width,self.height,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#E0DED2'));c.setStrokeColor(colors.HexColor('#B5B3A7'));c.setLineWidth(.45)
        for county in self.counties:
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
        for priority in ('green','yellow','red'):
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
        for zone in p.get('concern_policy',{}).get('hulls',[]):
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
    if result.get('case_study'):story.append(para(result['case_study']['title']+' | '+result['case_study']['date'],'small'))
    if p.get('consolidation'):
        z=p['consolidation'];story.append(para(f"Base limit: {z['max_sites'] or 'unrestricted'}; {z['used_sites']} sites reserved. Without the limit: {z['unrestricted_sites']} sites, {round(100*z['unrestricted_weight']/p['total_weight'])}% priority coverage (same rounds and fleet).",'small'))
    if p.get('require_all'):story.append(para(('Every location required: all checks assigned.' if p['full_coverage_met'] else 'Every location required: INFEASIBLE; partial comparison only.')+f" Entered {p['requested_rounds']} rounds, selected {p['rounds']}; same fleet and range.",'small'))
    if r.get('warning'):story.append(para(r['warning'],'small'))
    stats=Table([[para(f'{len(a)} / {len(points)}','stat'),para(f'{pct}%','stat'),para(len({d['base'] for d in s['deployments']}),'stat')],[para('Places aircraft could check','small'),para('Share of total priority covered','small'),para('Sites reserved (both ranges)','small')]],colWidths=[172]*3);stats.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PAPER),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),8),('LEFTPADDING',(0,0),(-1,-1),12)]));story += [stats,Spacer(1,12),StudyMap(result,counties),para('Map: colored dots = user priorities; solid rings = assigned; dashed rings = unchecked; filled squares = active sites; hollow squares = alternate-range reserves. Lines = illustrative assignment links, not flight paths. Shading = assumed priority context, not confirmed damage.','small'),para('Where aircraft could be positioned','h')]
    rows=[['Role','Reference']]
    for d in s['deployments']:rows.append([f"{d['count']} {('Jetson' if d['aircraft']=='jetson' else 'drone')} aircraft",name(d['base'])])
    rows.append(['Coordination',result['coordination']['name'] if result.get('coordination') else name(s.get('hq'))]);story.append(table(rows,[155,361]));story.append(para('Remaining candidate facilities are assumed eligible for simulation only. Public address matches are approximate; facility identity, access, charging, permissions and safety are not verified.','small'))
    if result.get('home_comparison') and result['home_comparison'].get('excluded'):
        story.append(para('Home base excluded by assumed red-area staging policy.','small'))
    elif result.get('home_comparison'):
        b=result['home_comparison'];story += [para('Stay or move?','h'),para(f"From {result['home']['name']}, {b['count']} of {len(points)} places could be checked. At the compared sites, {len(a)} could be checked with the same aircraft. Assumes aircraft already positioned; relocation not modeled.")]
    story += [PageBreak(),para('ASTRA / ASSIGNMENTS','eyebrow'),para('What still needs checking.','title'),para(f"Fleet: {result['resources']['jetson']} Jetson ONE-inspired aircraft and {result['resources']['uas']} illustrative drones. {p['rounds']} hypothetical assessment rounds; one check per aircraft per round." )]
    assignments={x['point']:x for x in a}; rows=[['Place','Priority','Simulated assignment','Reference']]
    for q in points:
        z=assignments.get(q['id']);rows.append([q['id']+' / '+q.get('label',q['area']),PRIORITY[q['priority']],(('Jetson' if z['aircraft']=='jetson' else 'Drone') + f" / round {z.get('round',1)}") if z else 'Still needs checking',name(z['base']) if z else '—'])
    story.append(table(rows,[128,62,146,180]));story += [para('How the model compares plans','h'),para(('Mandatory mode: require all points in both range scenarios. If infeasible, maximize check count before weight. ' if p.get('require_all') else '')+'Priority weights: high 5, medium 3, low 1. Maximize weighted coverage with 80% of assumed range, then compare nominal coverage and count, minimizing distinct staging sites before distance. Aircraft may be distributed across multiple sites. Each stays at its assigned site across rounds; the displayed fleet includes aircraft reserved for either range scenario. Rounds assume fresh batteries and ready crews; no elapsed-time or recharge model. No live flight guidance.'),table([['Aircraft','Endurance','Speed','Reserve','Nominal radius']]+[[v['name'],f"{v['endurance']} min",f"{v['speed']} km/h",f"{v['reserve']}%",f"{p['radii'][k]} km"] for k,v in p['profiles'].items()],[175,80,80,72,109]),para('Illustrative assumptions, not validated aircraft performance. The model excludes airspace, weather, obstacles, charging, actual disaster conditions and repositioning logistics.','small')]
    story += [para('Coverage target','h'),para(f"{'All locations required: ' + ('met' if p['full_coverage_met'] else 'infeasible; partial comparison only') if p.get('require_all') else 'At least 90% priority coverage: ' + ('met' if s['reduced_weight']>=p['diagnostics']['target_weight'] else 'not met')}. {len(p['diagnostics']['out_of_range'])} locations are outside the reduced range of every eligible reference; {len(p['diagnostics']['capacity_or_distribution_gap'])} reachable locations remain unassigned. Single-round legacy baseline: {round(100*p['baseline']['single_site_pair_weight']/p['total_weight'])}%. Distributed single-round result: {round(100*p['baseline']['single_round_distributed_weight']/p['total_weight'])}%." )]
    story += [PageBreak(),para('ASTRA / EVIDENCE','eyebrow'),para('Research record.','title'),para(mode),para(f"Model: {r.get('model') or 'None'} | Candidate references: {len(r['sites'])}",'small')]
    if r.get('warning'):story.append(para(r['warning']))
    if r.get('gap_research'):
        g=r['gap_research']; story.append(para('Supplemental regional research: '+g['status']+f". Additional located sites: {g['additional_sites']}. Initial geographically unreachable priority units: {g['initial_unreachable_weight']}; final: {g['final_unreachable_weight']}. No aircraft assumptions changed.",'small'))
    if result.get('concern_policy',{}).get('enabled'):
        story += [para('Assumed high-priority area screen','h'),para('Sites inside a 2 km red buffer or a connected red cluster envelope were excluded. This is a hypothetical precaution, not a verified hazard map or flight approval.','small')]
        for x in r.get('excluded_sites',[]):story.append(para(x['name']+': '+x['exclusion_reason'],'small'))
        if result['concern_policy'].get('coordination_warning'):story.append(para('User-entered coordination center also lies in an assumed concern area.','small'))
    if r.get('only_reviewed'):story.append(para('Only user-marked sites were eligible for numerical comparison.'))
    if result.get('case_study'):
        case=result['case_study'];story += [para('Historical scenario evidence','h'),para(case['summary'],'small')]
        for x in case['sources']:story.append(Paragraph('<link href='+quoteattr(x['url'])+' color="#45614C">'+escape(x['title'])+'</link>',styles['body']))
    story.append(para('Candidate references','h'))
    for x in r['sites']:
        story += [para(x['id']+' / '+x['name']+' / '+x.get('candidate_basis','Reference'),'body'),para(x.get('research_note') or 'Local catalog reference; no AI verification.','small')]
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
