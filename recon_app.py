"""ASTRA two-screen retrospective reconnaissance demo. Run: streamlit run recon_app.py"""
from pathlib import Path
from html import escape
from math import cos, sin, pi, radians
import json
import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from engine.intelligence import load_reports, fingerprint, ExtractionError
from engine.intelligence_v3 import load_cached_v3, extract_live_v3, candidate_passages
from engine.aircraft import modeled_radius
from engine.recon import review_candidates, plan_recon, ORIGINS, FACTORS

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='ASTRA | Reconnaissance',page_icon='✦',layout='wide',initial_sidebar_state='collapsed')
st.markdown('''<style>
.stApp {background:#0b111c;color:#e8edf7;}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display:none;}
.block-container {max-width:1500px;padding:3.6rem 2.4rem 2rem;}
h1,h2,h3 {letter-spacing:-.035em;} h1 {font-size:2rem!important;} h2 {font-size:1.4rem!important;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#26344a!important;border-radius:14px!important;background:#121c2b;}
[data-testid="stMetric"] {background:#121c2b;border:1px solid #26344a;border-radius:12px;padding:12px 16px;}
[data-testid="stMetricValue"] {font-size:1.8rem;}
.stButton button,.stFormSubmitButton button {border-radius:8px;font-weight:650;min-height:42px;}
.stButton button[kind="primary"],.stFormSubmitButton button[kind="primary"] {background:#7656d6;border:0;color:white;}
[data-testid="stCaptionContainer"] {color:#a8b5ca;}
[data-testid="stExpander"] {border-color:#2c3950;}
.astra-brand {font-size:1.6rem;font-weight:800;letter-spacing:.22em;line-height:1.1;color:#f4f5ff;}
.astra-kicker {color:#a997ff;font-size:.72rem;letter-spacing:.13em;font-weight:700;}
.astra-sub {color:#9daec4;font-size:.83rem;}
.astra-tag {color:#b7a6ff;background:#251e41;border:1px solid #4b3d74;border-radius:5px;padding:3px 8px;font-size:.73rem;letter-spacing:.06em;font-weight:700;}
.astra-legend {color:#a7b5c8;font-size:.8rem;display:flex;gap:18px;flex-wrap:wrap;}
</style>''',unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def read_reports(reports_path, report_mtime):
    return load_reports(reports_path)

@st.cache_data(show_spinner=False)
def read_replay(cache_path, cache_mtime, reports):
    return load_cached_v3(cache_path,reports)


def activate_result(new_result):
    # All reviewed choices and plans belong to one extraction only.
    st.session_state['active_extraction']=new_result
    st.session_state.pop('recon_plan',None)
    st.session_state['review_generation']=st.session_state.get('review_generation',0)+1

header,nav=st.columns([2,1])
with header:
    st.markdown('<div class="astra-brand">✦ ASTRA</div><div class="astra-sub">AERIAL RECONNAISSANCE INTELLIGENCE</div>',unsafe_allow_html=True)
with nav:
    page=st.radio('Workspace',['Planner','Model Report'],horizontal=True,label_visibility='collapsed',key='astra_page')
st.markdown('<div class="astra-kicker">HURRICANE MILTON / LAKELAND, FL &nbsp; <span class="astra-tag">HISTORICAL SIMULATION</span></div>',unsafe_allow_html=True)
rp=ROOT/'data/milton_reports.json'; cp=ROOT/'data/milton_extraction_v3.json'
try:
    reports=read_reports(str(rp),rp.stat().st_mtime_ns)
    report_hash=fingerprint(reports)
    passages=candidate_passages(reports)
except (OSError,ValueError,KeyError,TypeError) as exc:
    st.error(f'Cannot load historical reports: {exc}')
    st.stop()
try:
    replay=read_replay(str(cp),cp.stat().st_mtime_ns,reports)
except (OSError,ValueError,KeyError,TypeError):
    replay=None
if st.session_state.get('case_snapshot')!=report_hash:
    st.session_state.pop('active_extraction',None)
    st.session_state.pop('recon_plan',None)
    st.session_state['case_snapshot']=report_hash
    st.session_state['review_generation']=st.session_state.get('review_generation',0)+1

if page=='Planner':
    st.title('Reconnaissance planner')
    st.caption('Read the reports → analyze with AI → review evidence → optimize assessment resources.')
    with st.container(border=True):
        st.markdown('**01 / Analyze disaster reports**')
        source_col, action_col=st.columns([1.65,1],gap='large')
        with source_col:
            names={r['id']:r for r in reports}
            chosen=st.selectbox('Explore a source report',list(names),format_func=lambda k:f"{k} · {names[k]['date']}",key='source_preview')
            source=names[chosen]
            st.markdown(f"**{source['title']}**")
            st.caption(f"{len(source['text'].split()):,} words · {sum(p['source_id']==chosen for p in passages)} retrieved evidence passages")
            with st.expander('Read original report text',expanded=not bool(st.session_state.get('active_extraction'))):
                st.text_area('Original source text',source['text'],height=210,disabled=True,key='report_text_'+chosen,label_visibility='collapsed')
                st.link_button('Open original city notice',source['url'])
        with action_col:
            st.markdown('**Gemini evidence extraction**')
            st.caption(f'Analyzes the fixed set of {len(reports)} reports ({len(passages)} retrieved passages). The source selector is for reading, not filtering the analysis.')
            mode=st.radio('Analysis mode',['Replay saved Gemini result (free)','Live Gemini request'],horizontal=False,key='analysis_mode')
            if mode.startswith('Replay'):
                st.caption('Replays the actual previously generated response. No API call or artificial processing animation.')
                if st.button('Analyze reports · replay',type='primary',width='stretch',disabled=replay is None):
                    activate_result(replay)
                    st.rerun()
                if replay is None: st.warning('No valid saved extraction matches these reports. Live analysis remains available.')
            else:
                attempted=st.session_state.get('live_attempted',False)
                st.caption('One bounded request per browser session; no automatic retries. A new session can submit another request. Google billing and credits depend on your API project.')
                with st.form('live_gemini_form',clear_on_submit=True,border=False):
                    key=st.text_input('Gemini API key (not saved to disk)',type='password',placeholder='Uses GEMINI_API_KEY if left blank',disabled=attempted)
                    consent=st.checkbox('Authorize one potentially billable API request',disabled=attempted)
                    submitted=st.form_submit_button('Analyze with Gemini · live',type='primary',width='stretch',disabled=attempted)
                if submitted:
                    api_key=key.strip() or os.getenv('GEMINI_API_KEY','').strip()
                    if not consent or not api_key:
                        st.warning('Provide an API key and authorize the single request first.')
                    elif not st.session_state.get('live_attempted',False):
                        st.session_state['live_attempted']=True
                        try:
                            with st.spinner('Gemini is classifying the historical evidence…'):
                                fresh=extract_live_v3(reports,api_key)
                            activate_result(fresh)
                            st.session_state.pop('live_error',None)
                            st.rerun()
                        except (ExtractionError,ValueError,KeyError,TypeError) as exc:
                            # Never display exceptions containing a provider request or secret.
                            st.session_state['live_error']=str(exc) if isinstance(exc,ExtractionError) else 'Input or response validation failed.'
                        finally:
                            api_key=None
                if st.session_state.get('live_attempted'): st.caption('Live request allowance used in this session. Saved replay is still available.')
                if st.session_state.get('live_error'): st.warning(st.session_state['live_error']+' Existing results were not replaced. Switch to replay if needed.')
        active=st.session_state.get('active_extraction')
        if active:
            mode_label='LIVE GEMINI' if active['mode']=='live_gemini' else 'SAVED GEMINI REPLAY'
            st.markdown(f"**{mode_label}** · {active['model']} · {len(active['findings'])} source-checked findings · {len(active['rejected'])} rejected")
            st.caption(f"Generated {active['generated_utc']} · {len(active['passage_audit'])}/{active['candidate_count']} passages accounted for")
            matching=[f for f in active['findings'] if f['source_id']==chosen]
            with st.expander(f'Inspect AI output for {chosen} ({len(matching)} findings)',expanded=True):
                if not matching:
                    st.info('No accepted findings in this source. That does not prove no damage occurred.')
                else:
                    findings_by_id={f['id']:f for f in matching}
                    fid=st.selectbox('Select an extracted finding',list(findings_by_id),
                        format_func=lambda k:f"{k} · {findings_by_id[k]['location']} · {findings_by_id[k]['hazard'].replace('_',' ')}",
                        key=f"finding_preview_{chosen}_{st.session_state.get('review_generation',0)}")
                    f=findings_by_id[fid]
                    raw_col,ai_col=st.columns(2)
                    with raw_col:
                        st.markdown('**Original evidence**')
                        st.caption(f['passage_id'])
                        st.write(f['evidence'])
                    with ai_col:
                        st.markdown('**Gemini interpretation**')
                        st.write(f['observation'])
                        st.caption(f"{f['location']} · {f['hazard'].replace('_',' ')} · pending human review")
            if active['missing_passages']: st.warning('Some passages were not classified; inspect the Model Report.')
        else:
            st.info('Select an analysis mode and press Analyze to generate or load AI findings before planning.')

result=st.session_state.get('active_extraction')
if result is None:
    if page=='Model Report':
        st.title('Model report')
        st.info('Analyze the reports in Planner first. This page reports the active extraction and its optimization results.')
    st.caption('ASTRA · Research prototype · Historical exercise only · Human review required · No operational flight or dispatch guidance')
    st.stop()
candidates=review_candidates(result)
state=st.session_state.get('recon_plan')
byid={c['id']:c for c in candidates}
generation=st.session_state.get('review_generation',0)

def build_map(candidates, approved, plan, street=True):
    """Native Plotly renderer; offline view uses local km, not web tiles."""
    center_lat, center_lon = 28.043, -81.955
    lon_scale = 111.195 * cos(radians(center_lat))
    lat_scale = 111.195
    street = street and hasattr(go, 'Scattermap')
    fig = go.Figure()
    def xy(lat, lon):
        return ((lon-center_lon)*lon_scale, (lat-center_lat)*lat_scale)
    def trace(lats, lons, **kwargs):
        if street:
            fig.add_trace(go.Scattermap(lat=lats, lon=lons, **kwargs))
        else:
            coords = [xy(a,b) for a,b in zip(lats,lons)]
            fig.add_trace(go.Scatter(x=[p[0] for p in coords], y=[p[1] for p in coords], **kwargs))
    assigned = set(plan['assigned']) if plan else set()
    selected = plan['selected'] if plan else None
    # Draw the sensitivity rings first so markers remain above them.
    if selected:
        for factor, name, color in [(1.0,'Nominal modeled radius','#9775e8'),(.6,'Reduced modeled radius','#b6a0ff')]:
            radius = plan['radius']*factor
            theta = [i*2*pi/120 for i in range(121)]
            lat = [selected['lat']+radius*sin(t)/lat_scale for t in theta]
            lon = [selected['lon']+radius*cos(t)/lon_scale for t in theta]
            trace(lat,lon,mode='lines',line=dict(color=color,width=2),name=name,hoverinfo='skip',showlegend=False)
    for label,color,rows in [
        ('Allocated','#16866f',[c for c in candidates if c['id'] in assigned]),
        ('Reviewed / unallocated','#d48a23',[c for c in candidates if c['id'] in approved and c['id'] not in assigned]),
        ('Pending review','#72839b',[c for c in candidates if c['id'] not in approved])]:
        if not rows: continue
        trace([c['lat'] for c in rows],[c['lon'] for c in rows],mode='markers+text',
              marker=dict(size=17,color=color),text=[c['id'] for c in rows],textposition='top center',
              textfont=dict(size=13,color='#182334' if street else '#e8edf7'),
              customdata=[[escape(c['name']),escape(c['basis']),escape(c['source'])] for c in rows],
              hovertemplate='<b>%{customdata[0]}</b><br>'+label+'<br>%{customdata[1]}<br>%{customdata[2]}<extra></extra>',
              name=label,showlegend=False)
    for sid,name,lat,lon in ORIGINS:
        active=bool(selected and sid==selected['id'])
        trace([lat],[lon],mode='markers+text',marker=dict(size=20 if active else 13,color='#7952d4' if active else '#9a81c3'),
              text=[sid],textposition='bottom center',textfont=dict(size=13,color='#182334' if street else '#e8edf7'),
              hovertext=[name+' · abstract origin'+(' · preferred' if active else '')],hoverinfo='text',name=name,showlegend=False)
    fig.update_layout(height=500,margin=dict(l=0,r=0,t=0,b=0),paper_bgcolor='#121c2b',plot_bgcolor='#121c2b',
                      font=dict(color='#e8edf7'),showlegend=False,uirevision='astra-street' if street else 'astra-offline')
    if street:
        fig.update_layout(map=dict(style='open-street-map',center=dict(lat=center_lat,lon=center_lon),zoom=11.5))
    else:
        fig.update_layout(template='plotly_dark',dragmode='pan',margin=dict(l=48,r=15,t=18,b=48),
                          xaxis=dict(title='East / west of reference (km)',range=[-7,7],gridcolor='#29394d',zeroline=False),
                          yaxis=dict(title='North / south of reference (km)',range=[-6,6],scaleanchor='x',scaleratio=1,gridcolor='#29394d',zeroline=False))
    return fig


def make_map(approved,plan):
    # Native chart rather than an iframe or third-party Streamlit component.
    mode=st.radio('Map view',['Street map','Offline map'],horizontal=True,key='recon_map_mode')
    street=mode=='Street map' and hasattr(go,'Scattermap')
    if mode=='Street map' and not street:
        st.caption('Street view requires Plotly 5.24 or newer. Showing offline coordinates instead.')
    if street:
        st.caption('If map tiles do not load, switch to Offline map above.')
    else:
        st.caption('Offline map: local geographic coordinates in km, no roads or external map tiles.')
    fig=build_map(candidates,approved,plan,street=street)
    st.plotly_chart(fig,width='stretch',theme=None,key='astra_native_map_'+str(street),config={'displaylogo':False,'scrollZoom':True})
    st.markdown('<div class="astra-legend"><span style="color:#4adeb7">● Allocated</span><span style="color:#f0b66a">● Reviewed / unallocated</span><span style="color:#8798b3">● Pending review</span><span style="color:#ad98ff">● Abstract origin (A/B/C)</span></div>',unsafe_allow_html=True)
    st.caption('R1–R4 are analytical assessment samples, not precise damage sites. A–C are hypothetical origins, not approved launch locations. Rings are approximate modeled radii, not flight paths. Street tiles provide geographic context, not historical flooding.')

if page=='Planner':
    st.markdown('**02 / Review and allocate**')
    left,right=st.columns([2.15,1],gap='large')
    with right:
        with st.container(border=True):
            st.markdown('**Review & resources**')
            st.caption(f"{len(reports)} official reports · {len(result['findings'])} source-checked findings · {'live Gemini' if result['mode']=='live_gemini' else 'saved Gemini replay'}")
            if not candidates: st.warning('No supported case-study samples match this extraction. Inspect the evidence; replay the validated prior result if needed.')
            st.caption('Only findings matching the four case-specific geographic review rules can become map samples. Other findings remain in the audit.')
            with st.form(f'recon_config_{generation}',border=False):
                ids=st.multiselect('Reviewed assessment areas',list(byid),default=state['ids'] if state else [],format_func=lambda x:byid[x]['name'],key=f'approved_{generation}')
                aircraft=st.number_input('Available aircraft slots',min_value=0,max_value=10,value=state['aircraft'] if state else 2,step=1,key=f'aircraft_{generation}')
                st.caption('Astro / Jetson-inspired example · 20 min endurance, 40 km/h, 25% reserve, 3 min assessment.')
                suitable=st.checkbox('Assume suitable conditions for simulation only',value=state['suitable'] if state else False,key=f'suitable_{generation}')
                reviewed=st.checkbox('I reviewed the evidence and sample locations',value=False,key=f'reviewed_{generation}')
                run=st.form_submit_button('Optimize assessment plan',type='primary',width='stretch',disabled=not candidates)
            if run:
                if not reviewed or not ids:
                    st.session_state.pop('recon_plan',None); state=None
                    st.warning('Select assessment areas and confirm evidence review first.')
                else:
                    radius=modeled_radius(20,40,25,3)
                    plan=plan_recon([byid[i] for i in ids],int(aircraft),radius,suitable)
                    state=dict(ids=ids,aircraft=int(aircraft),suitable=suitable,plan=plan)
                    st.session_state['recon_plan']=state
            st.caption('Only pressing Optimize updates the saved plan. Changes in the form are not applied until submitted.')
        with st.container(border=True):
            st.markdown('**03 / Assessment plan**')
            if state:
                p=state['plan']
                st.metric('Allocated assessment samples',f"{len(p['assigned'])} / {p['total']}")
                if p['selected'] and p['assigned']:
                    st.write(f"Preferred modeled alternative: **{p['selected']['name']} ({p['selected']['id']})**")
                    ties=[r['id'] for r in p['rows'] if (r['worst'],r['average'],r['nominal'])==(p['selected']['worst'],p['selected']['average'],p['selected']['nominal'])]
                    if len(ties)>1: st.caption('Equivalent alternatives: '+', '.join(ties)+'; alphabetical tie-break.')
                elif p['selected']: st.info('None of the reviewed samples are within the modeled coverage constraints.')
                else: st.warning('Aerial allocation withheld: conditions, resources or travel budget not available.')
                if p['selected']:
                    unused=state['aircraft']-len(p['assigned'])
                    st.caption(f"{unused} of {state['aircraft']} aircraft slots unassigned under nominal assumptions.")
                for i in state['ids']:
                    st.write(('🟢 ' if i in p['assigned'] else '🟠 ')+byid[i]['name'])
                st.caption(f"{p['total']-len(p['assigned'])} reviewed samples remain unallocated. See Model Report for uncertainty and alternatives.")
                payload={'exercise':'Historical Hurricane Milton simulation','generated_utc':result['generated_utc'],'model':result['model'],'extraction_mode':result['mode'],'reviewed':[{k:byid[i][k] for k in ('id','name','source','finding_id','passage','basis')} for i in state['ids']],**state}
                st.download_button('Export modeled plan',json.dumps(payload,indent=2),file_name='astra_milton_plan.json',mime='application/json',width="stretch")
            else: st.info('Review evidence and run the optimizer to generate a plan.')
    with left:
        make_map(set(state['ids']) if state else set(),state['plan'] if state else None)
        st.markdown('**Review assessment evidence**')
        st.caption('Case-specific human interpretation of Gemini output. A combined area can be split into separate sample zones; a watershed may be refined from the original source passage.')
        for c in candidates:
            with st.expander(f"{c['id']} · {c['name']} | {c['source']}"):
                st.write('Gemini location:',c['ai_location']); st.write('Gemini observation:',c['observation'])
                st.write('Geographic review:',c['basis'])
                if c['refinement']: st.caption('Human geographic refinement of source-supported evidence; not an additional LLM extraction.')
                st.write(c['evidence']); st.link_button('Original city notice',c['source_url'])
                if c['geography']: st.link_button('Geographic reference',c['geography'])
else:
    st.title('Model report')
    st.caption('Traceability, model behavior and limitations for the same historical case.')
    a,b,c,d=st.columns(4)
    a.metric('Reports',len(reports)); b.metric('Passages classified',f"{len(result['passage_audit'])}/{result['candidate_count']}"); c.metric('Source-checked findings',len(result['findings'])); d.metric('Rejected findings',len(result['rejected']))
    st.caption('Source/location checks are not extraction accuracy. Broad, repeated and semantically uncertain observations require human review.')
    linked={c['finding_id'] for c in candidates}
    st.write(f"**{len(linked)}** distinct source-checked findings were mapped through case-specific human interpretation into **{len(candidates)}** reviewable assessment samples. Other findings remain in the audit, not in the optimizer.")
    if state and state['plan']['selected']:
        p=state['plan']; sel=p['selected']; nom=p['nominal']
        col1,col2=st.columns(2)
        with col1:
            with st.container(border=True):
                st.markdown('**Candidate comparison**')
                frame=pd.DataFrame([{'Candidate':r['name'],'Worst case':r['worst'],'Nominal':r['nominal']} for r in p['rows']])
                fig=go.Figure()
                for name,color in [('Worst case','#43c9af'),('Nominal','#9476e8')]: fig.add_bar(x=frame['Candidate'],y=frame[name],name=name,marker_color=color)
                fig.update_layout(template='plotly_dark',paper_bgcolor='#121c2b',plot_bgcolor='#121c2b',barmode='group',height=275,margin=dict(l=12,r=12,t=10,b=15),legend=dict(orientation='h'),yaxis=dict(title='Allocated samples',range=[0,max(1,p['total'])],dtick=1))
                st.plotly_chart(fig,width="stretch")
        with col2:
            with st.container(border=True):
                st.markdown('**Sensitivity to modeled range**')
                fig=go.Figure()
                for r,name,color in [(nom,'Nominal-selected','#9476e8'),(sel,'Robust-selected','#43c9af')]: fig.add_scatter(x=['60%','80%','100%'],y=r['counts'],name=name,mode='lines+markers',line=dict(color=color,width=3))
                fig.update_layout(template='plotly_dark',paper_bgcolor='#121c2b',plot_bgcolor='#121c2b',height=275,margin=dict(l=12,r=12,t=10,b=15),legend=dict(orientation='h'),yaxis=dict(title='Allocated samples',range=[0,max(1,p['total'])],dtick=1))
                st.plotly_chart(fig,width="stretch")
        st.caption('Optimization maximizes equally weighted approved assessment count. Robust selection maximizes worst-case count, then average count, then nominal count; assignments may change under each radius. No probabilities or real flight performance are estimated.')
    else: st.info('Generate an eligible plan on the Planner screen to view its model comparisons.')
    with st.expander('AI extraction audit',expanded=True):
        st.write('Model:',result['model'],'· Mode:',result['mode'],'· Generated:',result['generated_utc'])
        usage=result.get('usage',{}); st.write('Original API tokens:',usage.get('totalTokenCount','Not reported'),'· Replay, navigation and optimization make no API requests.')
        st.dataframe(pd.DataFrame([{'Report':r['id'],'Findings':sum(f['source_id']==r['id'] for f in result['findings']),'Title':r['title']} for r in reports]),hide_index=True,width="stretch")
        st.dataframe(pd.DataFrame([{'ID':f['id'],'Location':f['location'],'Hazard':f['hazard'],'Passage':f['passage_id'],'Observation':f['observation']} for f in result['findings']]),hide_index=True,width="stretch")
        if result['mode']=='live_gemini':
            st.download_button('Export live extraction JSON',json.dumps(result,indent=2),file_name='milton_extraction_live.json',mime='application/json')
        if result['rejected']: st.write('Rejected rows:',[{k:r[k] for k in ('passage_id','reason')} for r in result['rejected']])
        if result['missing_passages']: st.warning('Unclassified passages: '+', '.join(result['missing_passages']))
    with st.expander('Sources, methods and limitations'):
        for r in reports: st.markdown(f"- [{r['title']}]({r['url']})")
        st.write('The previous Census/FEMA prototype remains available but those data are not used in this focused objective. Equal weights avoid unsupported urgency scores. All sample coordinates and origin alternatives are human-defined modeling assumptions; the LLM provides no coordinates or priorities. The watershed task is a manual refinement based on the cited evidence.')
        st.write('Historical observations do not establish ongoing damage, unassessed needs, accessibility or safety. Aircraft range is a simplified sensitivity model, not a validated operating range. No terrain, airspace, weather, flight paths, permissions or actual launch-site suitability are verified. No deployment or dispatch decisions should be based on this tool.')
        st.markdown('[Jetson manufacturer reference](https://jetson.com/jetson-one)')
st.caption('ASTRA · Research prototype · Historical exercise only · Human review required · No operational flight or dispatch guidance')
