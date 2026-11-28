import streamlit as st
import folium
import pandas as pd

from streamlit_folium import st_folium
from engine.optimizer import (
    optimize,
    distance_km,
    rank_launch_sites,
    generate_candidate_grid
)
from engine.aircraft import (
    AIRCRAFT_PROFILE,
    modeled_radius
)
from engine.robust import (
    rank_robust_sites,
    COVERAGE_SCENARIOS
)
from components.regional import render_regional


# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="ASTRA | Response Intelligence",
    page_icon="✦",
    layout="wide"
)


# --------------------------------
# HEADER
# --------------------------------

st.title("A S T R A")

st.caption(
    "AERIAL SUPPORT, TRIAGE & RESPONSE ANALYTICS"
)

st.divider()


# --------------------------------
# MISSION CONFIGURATION
# --------------------------------

st.sidebar.header("Mission Configuration")

scenario = st.sidebar.selectbox(
    "Emergency Scenario",
    [
        "Campus Emergency",
        "Post-Hurricane Response",
        "Regional Resilience Planner"
    ]
)

aircraft = st.sidebar.slider(
    "Simulated Available Aircraft",
    0, 10, 1
)

ground_resources = st.sidebar.slider(
    "Ground Assessment Resources",
    0, 10, 2
)

conditions = st.sidebar.selectbox(
    "Environmental Conditions",
    [
        "Unknown",
        "Assumed Suitable (Simulation)",
        "Unsuitable"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "ASTRA v0.3 | Research Prototype"
)

st.warning(
    "Simulation only. Not an operational flight, "
    "dispatch, or emergency response system."
)

# --------------------------------
# REGIONAL RESILIENCE PLANNER
# --------------------------------

if scenario == "Regional Resilience Planner":

    render_regional(
        aircraft,
        ground_resources,
        conditions
    )

    st.stop()

# --------------------------------
# HURRICANE SCENARIO
# --------------------------------

if scenario == "Post-Hurricane Response":

    st.header("Regional Launch Site Analysis")

    st.caption(
        "Click the map to select a hypothetical "
        "aircraft staging location."
    )

    tasks = [
        {
            "name": "Assessment Zone A",
            "lat": 28.04,
            "lon": -81.73,
            "weight": 9,
            "ground": True
        },
        {
            "name": "Assessment Zone B",
            "lat": 28.07,
            "lon": -81.69,
            "weight": 8,
            "ground": False
        },
        {
            "name": "Assessment Zone C",
            "lat": 28.10,
            "lon": -81.75,
            "weight": 6,
            "ground": False
        },
        {
            "name": "Assessment Zone D",
            "lat": 28.02,
            "lon": -81.68,
            "weight": 5,
            "ground": True
        },
        {
            "name": "Assessment Zone E",
            "lat": 28.08,
            "lon": -81.77,
            "weight": 7,
            "ground": True
        }
    ]

    # --------------------------------
    # AIRCRAFT SIMULATION MODEL
    # --------------------------------

    st.sidebar.subheader("Aircraft Configuration")

    st.sidebar.caption(
        "Jetson ONE | Astro-inspired model"
    )

    with st.sidebar.expander(
        "Aircraft Model Assumptions",
        expanded=True
    ):

        endurance = st.slider(
            "Assumed Endurance (min)",
            10, 20, 20
        )

        speed = st.slider(
            "Assumed Travel Speed (km/h)",
            20, 60, 40
        )

        reserve = st.slider(
            "Simulated Reserve (%)",
            20, 50, 25
        )

        assessment_time = st.slider(
            "Assessment Duration (min)",
            1, 5, 3
        )

        coverage_radius = modeled_radius(
            endurance,
            speed,
            reserve,
            assessment_time
        )

        st.metric(
            "Theoretical Coverage Radius",
            f"{coverage_radius:.2f} km"
        )

        st.caption(
            "Hypothetical research assumptions. "
            "Not an operational flight range."
        )

        st.markdown(
            "[Manufacturer Specifications]"
            "(https://jetson.com/jetson-one)"
        )

    if coverage_radius <= 0:

        aircraft = 0

        st.sidebar.warning(
            "No modeled travel budget remaining. "
            "Aerial resources excluded."
        )


    # --------------------------------
    # AUTOMATIC SPATIAL OPTIMIZATION
    # --------------------------------

    show_grid = st.sidebar.checkbox(
        "Enable Spatial Optimization",
        value=False
    )

    grid_rankings = []

    if show_grid:

        if (
            conditions == "Assumed Suitable (Simulation)"
            and aircraft > 0
        ):

            grid_sites = generate_candidate_grid(tasks)

            grid_rankings = rank_launch_sites(
                tasks,
                grid_sites,
                ground_resources,
                aircraft,
                coverage_radius
            )

        else:

            st.sidebar.warning(
                "Spatial optimization withheld. "
                "Aerial resources are unavailable."
            )


    # --------------------------------
    # INTERACTIVE MAP
    # --------------------------------

    mission_map = folium.Map(
        location=[28.06, -81.73],
        zoom_start=12,
        tiles="OpenStreetMap",
        control_scale=True
    )


    # --------------------------------
    # ASSESSMENT ZONES
    # --------------------------------

    for task in tasks:

        folium.CircleMarker(
            location=[
                task["lat"],
                task["lon"]
            ],
            radius=8,
            color="#E8AB4D",
            fill=True,
            fill_color="#E8AB4D",
            fill_opacity=0.8,
            tooltip=(
                task["name"] + " (Simulated)"
            )
        ).add_to(mission_map)


    # --------------------------------
    # SAVED LAUNCH SITES
    # --------------------------------

    if "launch_sites" not in st.session_state:
        st.session_state.launch_sites = []

    for i, site in enumerate(
        st.session_state.launch_sites, 1
    ):

        folium.Marker(
            location=list(site),
            tooltip=f"Candidate Site {i}",
            icon=folium.Icon(color="purple")
        ).add_to(mission_map)

        folium.Circle(
            location=list(site),
            radius=coverage_radius * 1000,
            color="#854DFF",
            fill=True,
            fill_opacity=0.08,
            weight=2
        ).add_to(mission_map)

    folium.ClickForMarker(
        popup="Hypothetical Launch Site"
    ).add_to(mission_map)


    # --------------------------------
    # SPATIAL COVERAGE VISUALIZATION
    # --------------------------------

    if grid_rankings:

        grid_layer = folium.FeatureGroup(
            name="Optimization Grid",
            show=True
        )

        highest = grid_rankings[0]["coverage"]

        lowest = grid_rankings[-1]["coverage"]

        for candidate in grid_rankings:

            score = candidate["coverage"]

            if score == highest:
                color = "#39D5B5"

            elif score >= (highest + lowest) / 2:
                color = "#854DFF"

            else:
                color = "#E8AB4D"

            folium.CircleMarker(
                location=[
                    candidate["latitude"],
                    candidate["longitude"]
                ],
                radius=5,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.65,
                weight=1,
                tooltip=(
                    f"Modeled coverage: {score:.1f}%"
                )
            ).add_to(grid_layer)

        grid_layer.add_to(mission_map)

    folium.LayerControl().add_to(mission_map)


    # --------------------------------
    # MAP INTERACTION
    # --------------------------------

    map_data = st_folium(
        mission_map,
        height=450,
        use_container_width=True,
        returned_objects=["last_clicked"],
        key="mission_map"
    )

    eligible = set()

    clicked = map_data.get("last_clicked")

    if clicked:

        latitude = clicked["lat"]
        longitude = clicked["lng"]

        st.caption(
            f"Selected site: {latitude:.5f}, "
            f"{longitude:.5f}"
        )

        eligible = {
            i for i, task in enumerate(tasks)
            if distance_km(
                latitude,
                longitude,
                task["lat"],
                task["lon"]
            ) <= coverage_radius
        }

    else:

        st.info(
            "Select a hypothetical launch site."
        )

    if grid_rankings:

        st.caption(
            "Teal: highest coverage | "
            "Purple: moderate coverage | "
            "Amber: lower coverage"
        )


    # --------------------------------
    # MANUAL LAUNCH SITE OPTIMIZER
    # --------------------------------

    st.subheader("Launch Site Optimizer")

    col_add, col_clear = st.columns(2)

    with col_add:

        if st.button(
            "Add Selected Site",
            disabled=not clicked
        ):

            site = (
                round(clicked["lat"], 5),
                round(clicked["lng"], 5)
            )

            if site in st.session_state.launch_sites:

                st.warning(
                    "Site already added."
                )

            elif len(st.session_state.launch_sites) >= 8:

                st.warning(
                    "Maximum of 8 candidate sites."
                )

            else:

                st.session_state.launch_sites.append(
                    site
                )

                st.rerun()

    with col_clear:

        if st.button("Clear Candidate Sites"):

            st.session_state.launch_sites = []

            st.rerun()


    # --------------------------------
    # MANUAL CANDIDATE RANKINGS
    # --------------------------------

    rankings = []

    if st.session_state.launch_sites:

        available_aircraft = (
            aircraft
            if conditions == "Assumed Suitable (Simulation)"
            else 0
        )

        rankings = rank_launch_sites(
            tasks,
            st.session_state.launch_sites,
            ground_resources,
            available_aircraft,
            coverage_radius
        )

        st.dataframe(
            pd.DataFrame([
                {
                    "Candidate": row["site"],
                    "Latitude": row["latitude"],
                    "Longitude": row["longitude"],
                    "Coverage (%)": round(
                        row["coverage"], 2
                    )
                }
                for row in rankings
            ]),
            width="stretch",
            hide_index=True
        )

        if available_aircraft > 0:

            best = rankings[0]

            st.success(
                f"Highest modeled coverage: "
                f"{best['site']} — "
                f"{best['coverage']:.1f}%"
            )

            use_optimized = st.checkbox(
                "Use highest-ranked candidate"
            )

            if use_optimized:

                eligible = best["eligible"]

        else:

            st.warning(
                "Aerial site comparison unavailable "
                "without eligible aircraft resources."
            )

        st.caption(
            "Ranking evaluates modeled coverage only. "
            "Physical landing suitability, airspace, "
            "and permissions are not verified."
        )


    # --------------------------------
    # AUTOMATIC OPTIMIZATION RESULTS
    # --------------------------------

    if grid_rankings:

        st.divider()

        st.subheader("Spatial Intelligence")

        best_grid = grid_rankings[0]

        tied_candidates = sum(
            row["coverage"] == best_grid["coverage"]
            for row in grid_rankings
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Locations Evaluated",
            len(grid_rankings)
        )

        col2.metric(
            "Maximum Coverage",
            f"{best_grid['coverage']:.1f}%"
        )

        col3.metric(
            "Equally Scoring Locations",
            tied_candidates
        )

        if rankings:

            manual_best = rankings[0]["coverage"]

            improvement = (
                best_grid["coverage"] - manual_best
            )

            st.metric(
                "Grid vs. Best Manual Candidate",
                f"{improvement:+.1f} pp"
            )

        st.caption(
            "Grid search evaluates geographic coverage, "
            "not actual launch-site suitability."
        )

        if st.checkbox(
            "Use automatic spatial optimization result"
        ):

            eligible = best_grid["eligible"]

            st.info(
                "Response metrics now use the "
                "highest-scoring grid result."
            )

    # --------------------------------
    # ROBUST OPTIMIZATION
    # --------------------------------

    if grid_rankings:

        st.divider()

        st.subheader("Resilience Intelligence")

        st.caption(
            "Evaluate candidate performance "
            "under uncertain coverage assumptions."
        )

        enable_robust = st.checkbox(
            "Enable Robust Optimization",
            value=False
        )

        if enable_robust:

            robust_rankings = rank_robust_sites(
                tasks,
                grid_sites,
                ground_resources,
                aircraft,
                coverage_radius
            )

            robust_best = robust_rankings[0]

            nominal_best = next(
                row for row in robust_rankings
                if row["site"] == grid_rankings[0]["site"]
            )

            resilience_gain = (
                robust_best["worst"]
                - nominal_best["worst"]
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Nominal Site: Worst Case",
                f"{nominal_best['worst']:.1f}%"
            )

            col2.metric(
                "Robust Site: Worst Case",
                f"{robust_best['worst']:.1f}%"
            )

            col3.metric(
                "Resilience Advantage",
                f"{resilience_gain:+.1f} pp"
            )

            resilience_data = pd.DataFrame({
                "Scenario": list(
                    COVERAGE_SCENARIOS.keys()
                ),
                "Ordinary Optimizer":
                    nominal_best["scores"],
                "Robust Optimizer":
                    robust_best["scores"]
            })

            st.line_chart(
                resilience_data.set_index("Scenario"),
                color=["#854DFF", "#39D5B5"]
            )

            st.subheader("Robust Candidate Rankings")

            st.dataframe(
                pd.DataFrame([
                    {
                        "Candidate": row["site"],
                        "Worst Case (%)": round(
                            row["worst"], 2
                        ),
                        "Average (%)": round(
                            row["average"], 2
                        ),
                        "Nominal (%)": round(
                            row["nominal"], 2
                        )
                    }
                    for row in robust_rankings[:10]
                ]),
                width="stretch",
                hide_index=True
            )

            st.info(
                "Robust optimization prioritizes "
                "consistent modeled coverage rather "
                "than ideal-condition performance."
            )

            if st.checkbox(
                "Use robust optimization result"
            ):

                eligible = robust_best["eligible"]

                st.success(
                    "Response metrics now use the "
                    "robust candidate under nominal "
                    "simulation assumptions."
                )

            st.caption(
                "Sensitivity analysis uses synthetic "
                "coverage reductions. Results assume "
                "assessment resources can be reallocated "
                "under each scenario. No actual flight "
                "or launch-site suitability is verified."
            )

    st.caption(
        "Assessment zones, coverage radius and "
        "accessibility are synthetic assumptions. "
        "The radius is not a validated flight range."
    )


# --------------------------------
# CAMPUS SCENARIO
# --------------------------------

else:

    st.header("Campus Preparedness Simulation")

    st.caption(
        "Abstract civilian assistance exercise. "
        "No real campus security or deployment data."
    )

    tasks = [
        {
            "name": "Medical Support Assessment",
            "weight": 10,
            "ground": True
        },
        {
            "name": "Evacuation Assistance Assessment",
            "weight": 8,
            "ground": True
        },
        {
            "name": "Accessibility Assessment",
            "weight": 7,
            "ground": False
        },
        {
            "name": "Emergency Coordination Support",
            "weight": 5,
            "ground": True
        }
    ]

    # Abstract exercise assumptions only

    eligible = {2}


# --------------------------------
# FEASIBILITY CHECK
# --------------------------------

effective_aircraft = aircraft

if conditions != "Assumed Suitable (Simulation)":

    effective_aircraft = 0

    st.warning(
        "Aerial assistance withheld: "
        "environmental conditions are unsuitable "
        "or unverified."
    )


# --------------------------------
# RESOURCE ALLOCATION OPTIMIZATION
# --------------------------------

total_need = sum(
    task["weight"] for task in tasks
)

baseline = optimize(
    tasks,
    ground_resources,
    0,
    set()
)

combined = optimize(
    tasks,
    ground_resources,
    effective_aircraft,
    eligible
)

ground_coverage = (
    baseline[0] / total_need * 100
)

combined_coverage = (
    combined[0] / total_need * 100
)

advantage = (
    combined_coverage - ground_coverage
)


# --------------------------------
# RESPONSE INTELLIGENCE
# --------------------------------

st.divider()

st.header("Response Intelligence")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Ground-Only Coverage",
    f"{ground_coverage:.1f}%"
)

col2.metric(
    "Combined Coverage",
    f"{combined_coverage:.1f}%"
)

col3.metric(
    "Aerial Response Advantage",
    f"{advantage:.1f} pp"
)


# --------------------------------
# COVERAGE COMPARISON CHART
# --------------------------------

comparison = pd.DataFrame({
    "Response Strategy": [
        "Ground Only",
        "Aerial-Assisted"
    ],
    "Coverage (%)": [
        ground_coverage,
        combined_coverage
    ]
})

st.bar_chart(
    comparison,
    x="Response Strategy",
    y="Coverage (%)",
    color="#854DFF"
)


# --------------------------------
# ASSESSMENT COVERAGE TABLE
# --------------------------------

st.subheader("Modeled Assessment Coverage")

results = []

for i, task in enumerate(tasks):

    if i in combined[1]:

        status = "Ground coverage"

    elif i in combined[2]:

        status = "Aerial-assisted coverage"

    else:

        status = "Uncovered"

    results.append({
        "Assessment": task["name"],
        "Need Weight": task["weight"],
        "Modeled Status": status
    })

st.dataframe(
    pd.DataFrame(results),
    width="stretch",
    hide_index=True
)


# --------------------------------
# RESPONSIBLE AI DISCLAIMER
# --------------------------------

st.divider()

st.caption(
    "All outputs require human review. "
    "Coverage represents modeled assessment needs, "
    "not actual response times or lives saved."
)
