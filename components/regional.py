"""Streamlit view for the regional planning research exercise."""
from pathlib import Path
import folium
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium
from engine.aircraft import modeled_radius
from engine.optimizer import optimize
from engine.regional import load_census, build_tasks, evaluate_region
from engine.risk import load_integrated, build_weighted_tasks, common_metrics, PRESETS, FACTORS

DATA = Path(__file__).resolve().parents[1] / 'data' / 'polk_census_2020.csv'


INTEGRATED = DATA.with_name('polk_integrated.csv')


def render_regional(aircraft, ground_resources, conditions):
    st.header('Polk County | Regional Resilience Planner')
    st.caption('2020 Census geography and population · simulated post-hurricane accessibility · research only')
    try:
        census = load_census(DATA)
    except (OSError, ValueError) as exc:
        st.error(f'Cannot load Census data: {exc}')
        return

    st.sidebar.subheader('Regional scenario assumptions')
    blocked = st.sidebar.slider('Simulated inaccessible tracts (%)', 0, 80, 35, 5)
    seed = st.sidebar.number_input('Scenario seed', min_value=0, max_value=99999, value=42, step=1)
    with st.sidebar.expander('Aircraft model assumptions', expanded=False):
        endurance = st.slider('Assumed endurance (min)', 10, 20, 20)
        speed = st.slider('Assumed travel speed (km/h)', 20, 60, 40)
        reserve = st.slider('Simulated reserve (%)', 20, 50, 25)
        assessment = st.slider('Assessment duration (min)', 1, 5, 3)
        radius = modeled_radius(endurance, speed, reserve, assessment)
        st.metric('Theoretical model radius', f'{radius:.2f} km')
        st.caption('Hypothetical sensitivity model; not a validated operating range.')
    effective_air = aircraft if conditions == 'Assumed Suitable (Simulation)' and radius > 0 else 0
    if not effective_air:
        st.warning('Aerial comparison withheld: no available simulated aerial resources or suitable assumed conditions.')

    st.sidebar.subheader('Planning priorities')
    try:
        integrated = load_integrated(INTEGRATED, DATA)
        risk_ready = True
    except (OSError, ValueError) as exc:
        risk_ready = False
        st.warning(f'Risk-aware analysis unavailable: {exc}. Population-only mode remains available.')
    strategy = st.sidebar.selectbox('Priority objective', list(PRESETS) + ['Custom'] if risk_ready else ['Population-first'], index=1 if risk_ready else 0)
    if strategy == 'Custom':
        weights = tuple(st.sidebar.slider(label, 0, 100, default, 5, key=f'risk_weight_{i}')
                        for i, (label, default) in enumerate(zip(['Population weight', 'Hurricane loss weight', 'Flood loss weight', 'Social vulnerability weight'], PRESETS['Balanced disaster risk'])))
    else:
        weights = PRESETS[strategy]
    if not sum(weights):
        st.error('At least one priority weight must be positive.')
        return
    st.sidebar.caption('Normalized weights: ' + ' / '.join(f'{100*w/sum(weights):.0f}%' for w in weights) + ' (population / hurricane / flood / vulnerability)')
    try:
        tasks = build_weighted_tasks(integrated, blocked, int(seed), weights) if risk_ready else build_tasks(census, blocked, int(seed))
    except ValueError as exc:
        st.error(f'Cannot calculate selected priority objective: {exc}')
        return
    total = sum(t['weight'] for t in tasks)
    isolated = sum(not t['ground'] for t in tasks)
    c1, c2, c3 = st.columns(3)
    c1.metric('Census population (2020)', f'{census.population.sum():,}')
    c2.metric('Census tracts', len(tasks))
    c3.metric('Simulated inaccessible tracts', isolated)
    st.caption(f'Objective: {strategy}. Historical population and FEMA scores are planning proxies, not measured emergency need. Coverage is the share of modeled objective weight assigned to representative tract assessments.')

    baseline, nominal, robust = evaluate_region(tasks, ground_resources, effective_air, radius)
    mode = st.radio('Analysis strategy', ['Nominal coverage', 'Robust coverage'], horizontal=True, index=1, disabled=not nominal)
    selected = (robust[0] if mode == 'Robust coverage' else nominal[0]) if nominal else None
    result = optimize(tasks, ground_resources, effective_air, selected['eligible'] if selected else set())
    ground_pct = 100 * baseline[0] / total
    combined_pct = 100 * result[0] / total
    a, b, c = st.columns(3)
    a.metric('Ground-only weighted coverage', f'{ground_pct:.1f}%')
    b.metric('Combined weighted coverage', f'{combined_pct:.1f}%')
    c.metric('Aerial advantage', f'{combined_pct-ground_pct:+.1f} pp')
    st.caption('All aerial slots share one abstract sample origin. One slot can satisfy one representative tract assessment task in this simplified model.')

    map_col, detail_col = st.columns([2, 1])
    with map_col:
        st.subheader('Regional assessment map')
        m = folium.Map(location=[census.lat.mean(), census.lon.mean()], zoom_start=9,
                       tiles='OpenStreetMap', control_scale=True)
        for i, task in enumerate(tasks):
            color = '#854DFF' if task['ground'] else '#E8AB4D'
            if i in result[1]:
                color = '#64748B'
            elif i in result[2]:
                color = '#39D5B5'
            folium.CircleMarker([task['lat'], task['lon']], radius=4,
                color=color, fill=True, fill_color=color, fill_opacity=.8,
                tooltip=f"{task['name']} | Census population: {task.get('population', task['weight']):,}").add_to(m)
        m.fit_bounds([[census.lat.min(), census.lon.min()], [census.lat.max(), census.lon.max()]])
        st_folium(m, height=480, use_container_width=True, returned_objects=[], key='regional_map')
        st.caption('Purple: ground-accessible assumption · Amber: inaccessible assumption · Gray: modeled ground assessment · Teal: modeled aerial assessment. Dots are Census representative points, not actual incident locations.')
    with detail_col:
        st.subheader('Analysis summary')
        st.metric('Sample origins evaluated', len(nominal))
        if selected:
            st.metric('Selected strategy: worst case', f"{selected['worst']:.1f}%")
            st.metric('Resilience advantage', f"{robust[0]['worst']-nominal[0]['worst']:+.1f} pp")
            st.caption('Compared with the first highest-scoring nominal candidate. No physical staging site is identified or approved.')
        st.metric('Ground assessments', len(result[1]))
        st.metric('Aerial assessments', len(result[2]))
        st.metric('Unassigned assessments', len(tasks)-len(result[1])-len(result[2]))

    if nominal:
        st.subheader('Performance under uncertainty')
        fig = go.Figure()
        labels = ['Reduced (60%)', 'Moderate (80%)', 'Nominal (100%)']
        for name, row, color in [('Nominal optimizer', nominal[0], '#A78BFA'), ('Robust optimizer', robust[0], '#39D5B5')]:
            fig.add_trace(go.Scatter(x=labels, y=row['scores'], name=name, mode='lines+markers', line=dict(color=color, width=3)))
        fig.update_layout(height=320, margin=dict(l=15,r=15,t=15,b=15), yaxis=dict(title='Weighted coverage (%)',range=[0,100]), legend=dict(orientation='h'), template='plotly_dark')
        st.plotly_chart(fig, width='stretch')
        st.caption('Coverage factors are hypothetical, not measured aircraft degradation. Resources can be reallocated separately under each assumption.')

    if risk_ready:
        st.subheader('Planning trade-offs')
        st.caption('Same disruption seed, resource counts, coverage assumptions and optimization method. Only the objective weights change.')
        population_tasks = build_weighted_tasks(integrated, blocked, int(seed), PRESETS['Population-first'])
        pbase, pnominal, probust = evaluate_region(population_tasks, ground_resources, effective_air, radius)
        pselected = (probust[0] if mode == 'Robust coverage' else pnominal[0]) if pnominal else None
        presult = optimize(population_tasks, ground_resources, effective_air, pselected['eligible'] if pselected else set())
        metrics = [common_metrics(population_tasks, presult), common_metrics(tasks, result)]
        names = ['Population share', 'Hurricane score share', 'Flood score share', 'Social vulnerability score share']
        comparison = pd.DataFrame({'Common metric': names,
            'Population-first (%)': [metrics[0][f] for f in FACTORS],
            'Selected objective (%)': [metrics[1][f] for f in FACTORS]})
        comparison['Difference (pp)'] = comparison['Selected objective (%)'] - comparison['Population-first (%)']
        st.dataframe(comparison.round(2), width='stretch', hide_index=True)
        fig = go.Figure()
        for label, color in [('Population-first (%)', '#A78BFA'), ('Selected objective (%)', '#39D5B5')]:
            fig.add_trace(go.Bar(name=label, x=names, y=comparison[label], marker_color=color))
        fig.update_layout(barmode='group', template='plotly_dark', height=340, yaxis=dict(title='Share of county factor total (%)', range=[0, 100]), margin=dict(l=10,r=10,t=10,b=10), legend=dict(orientation='h'))
        st.plotly_chart(fig, width='stretch')
        st.caption('These shares sum the population or FEMA scores of selected representative tracts relative to county totals. They are not percentages of actual people assisted, risk eliminated or losses prevented.')

    with st.expander('Data, assumptions and reproducibility'):
        st.write('Source: U.S. Census Bureau, 2020 Census. The population and representative geographic points are historical data. Ground accessibility is randomized using the displayed seed; there are no verified road closures, damage reports, actual emergency demand, or operational permissions in this model.')
        if risk_ready:
            st.write('FEMA National Risk Index: historical hurricane and inland flood expected annual loss scores and social vulnerability. Each factor is divided by its county total, blended using the displayed normalized weights, then rounded to integer objective units. These are experimental priorities, not official emergency triage rules.')
            if 'nri_version' in integrated:
                st.write('NRI version:', ', '.join(sorted(integrated.nri_version.dropna().astype(str).unique())))
            if 'retrieved_at_utc' in integrated:
                st.write('Retrieved UTC:', ', '.join(sorted(integrated.retrieved_at_utc.dropna().astype(str).unique())))
        st.write('Candidate samples are Census representative points used for coverage sensitivity calculations; they are not verified launch locations. The model uses one assessment per resource slot and ignores routing, charging and flight dynamics.')
        st.dataframe(census[['geoid','name','population','lat','lon']], width='stretch', hide_index=True)
    st.caption('Research simulation only. Not operational flight planning or emergency dispatch guidance.')
