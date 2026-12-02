# ASTRA — Aerial Reconnaissance Intelligence

![ASTRA retro desktop competition header](docs/brand/astra-header.svg)

[`01 / PLAN`](#01--plan) · [`02 / RESEARCH`](#02--research) · [`03 / MODEL REPORT`](#03--model-report) · [`SETUP.EXE`](#setup--installation) · [`EVIDENCE.LOG`](#evidence--limitations)

**Florida Polytechnic University AI Hackathon · December 2026 · Competition release**

ASTRA is a civilian disaster reconnaissance research simulator that combines grounded generative AI, historical hurricane data and mathematical optimization to help researchers compare hypothetical infrastructure assessment plans when aircraft and staging resources are limited. It is designed for emergency-management researchers, advanced air mobility (AAM) planning teams and students exploring resource allocation, not for operational dispatch.

## 00 / Mission briefing

After a hurricane, a limited fleet may be unable to assess every critical infrastructure reference in a region. A generic chatbot can produce suggestions, but cannot reliably guarantee that those suggestions satisfy a fleet, range, staging and capacity model. ASTRA separates source-grounded discovery from deterministic constrained optimization and exposes both the evidence and the limitations of the resulting comparison.

## 01 / Plan

- **Response planner:** select Florida counties and priority tiers, or replay the historical Hurricane Milton scenario (October 2024). Configure five illustrative aircraft classes, assessment rounds, staging limits and optional reviewed references.
- **Research log:** use Gemini with Google Search grounding to discover named civilian hospitals, major crossings and essential public services; retain public evidence, address checks, research-pass status and unresolved leads. Failed passes can be retried on explicit refresh without discarding previously successful evidence.
- **Model report:** inspect current fleet assignments, single-base and distributed baselines, reduced/nominal-range coverage, candidate staging references and resource adequacy.
- **Full-capacity comparison:** when the minimum-addition calculation proves a full-coverage solution, switch between the original fleet and the recommended hypothetical fleet. The switch displays the existing assignment witness without another solve or Gemini request. Original inputs stay unchanged.
- **Export:** download a PDF of the selected plan or export its JSON report for reproducibility.

## SETUP / Installation

Python 3.12 or 3.13 is recommended. Clone the public repository and enter its root:

```bash
git clone --branch astra-next https://github.com/katelynmccullough/astra.git
cd astra
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The repository includes the reference data used by the application. If a catalog refresh is specifically needed, run `python setup_data.py`; an existing expanded catalog can be retained. Run the offline tests and start the app:

```bash
python -m unittest discover -s tests -v
python app.py
```

Open **http://127.0.0.1:8502/**. Use `python app.py --no-browser` to prevent the automatic browser launch.

### Enable live AI research

Use a billing-enabled Google Cloud project authorized to invoke Gemini through Vertex AI / Agent Platform. Install Google Cloud CLI, enable the relevant API, and authenticate locally:

```bash
gcloud auth application-default login
python setup_cloud.py YOUR_PROJECT_ID
python app.py
```

Alternatively use `python setup_key.py` to configure a Gemini Developer API key. Provider access, grounding and billing vary. Never commit `.env`, application-default credentials, service account keys or local research caches. No Gemini requests are made on startup or while editing the scenario. The regional workflow needs valid grounded research; unavailable or uncited data is not treated as verified. Unchanged research is reused when available. Refresh research makes bounded new provider requests.

### Cloud deployment

See [DEPLOY.md](DEPLOY.md) for Google Cloud Run setup, service identity, origin configuration and cost controls. The project uses a Python HTTP backend and cannot run as a static GitHub Pages site. Cloud access may require an authorized Google identity. A user can reproduce the application locally using the instructions above.

## 02 / Research

![ASTRA architecture: grounded research, validation, constrained allocation and report](docs/brand/astra-pipeline.svg)

### Architecture and AI methodology

```mermaid
flowchart TD
 A[County selection or historical replay] --> B[Gemini grounded public research]
 B --> C[Source validation and public address / bridge ID resolution]
 C --> D[Resolved assessment sample]
 A --> E[Public staging reference screening]
 D --> F[Mixed-integer optimizer]
 E --> F
 G[Fleet, rounds and site cap] --> F
 F --> H[Current fleet comparison]
 F --> I[Independent minimum-addition calculation]
 I --> J[Recommended fleet assignment witness]
 H --> K[Map, research log, model report and export]
 J --> K
```

**AI tools/models:** Gemini 3.5 Flash and Gemini 3.5 Flash-Lite with Google Search grounding (through Google Cloud or the Gemini Developer API, as configured). The exact provider and model are recorded in the research log. The generative component discovers public references and provides source-linked evidence; it does not generate aircraft assignments or invent coordinates. Public addresses are resolved through the Census geocoder, and source-linked bridge identifiers can be resolved against the 2024 FHWA inventory. Unresolved findings are excluded from optimization. A failed pass does not invalidate already accepted evidence.

## 03 / Model report

**Optimization:** Python, NumPy and SciPy (`scipy.optimize.milp`). Integer variables allocate aircraft counts to eligible sites and binary variables represent assessment assignments under reduced (80%) and nominal (100%) illustrative range scenarios with shared fleet deployment. Each aircraft remains at one modeled site and can perform one representative check per assumed round. A reference can be assigned at most once per scenario. The model enforces fleet availability, range, site compatibility, staging limit and rounds. Fixed-wing airplanes require airport-category references. No actual operating suitability is certified.

The primary objective prioritizes healthcare, then other essential-service references for Milton; custom county scenarios use county priority with a hospital bonus. The original objective considers reduced and nominal coverage, count, site consolidation and modeled distance. The independent resource comparison maximizes count with the existing fleet and minimizes additional aircraft needed for full coverage of the resolved sample, with ties minimizing deployed aircraft and bases. It does not optimize acquisition cost. An unproven comparison is labeled accordingly; it does not produce a full-capacity button.

| Illustrative profile | Endurance | Speed | Reserve | Check | Nominal radius |
| --- | ---: | ---: | ---: | ---: | ---: |
| Jetson ONE-inspired | 20 min | 40 km/h | 25% | 3 min | 4 km |
| Multirotor UAV | 45 min | 40 km/h | 25% | 5 min | 9.58 km |
| Fixed-wing VTOL UAV | 100 min | 80 km/h | 25% | 10 min | 43.33 km |
| Helicopter | 180 min | 180 km/h | 25% | 10 min | 187.5 km |
| Fixed-wing airplane | 180 min | 180 km/h | 25% | 10 min | 187.5 km |

Illustrative radius (km) = `max(0, endurance_minutes × (1 − reserve_fraction) − assessment_minutes) × speed_km_h / 120`. Great-circle distance is used for independent return-trip comparisons, not navigable routes. Rounds are hypothetical opportunities, not an elapsed-time or charging schedule.

### Results / Hurricane Milton retrospective

![Recorded local example and modeled recommended fleet](docs/brand/astra-results.svg)

Example observed in the local app on December 1, 2026 (US Eastern time; research capture December 2, 03:38 UTC). This is a historical research exercise, not a live storm response or validated disaster-impact inventory.

| Measure | Observed result |
| --- | ---: |
| Research passes returned | 4 / 4 |
| Web sources | 53 |
| Resolved assessment references | 23 |
| Counties represented | 7 / 7 |
| Eligible staging candidates | 16 |
| Current fleet assignments | 11 / 23 (48%) |
| Maximum count with current fleet | 11 / 23 |
| Minimum additional aircraft, as reported by model | 4 |
| Full-coverage recommendation, resolved sample | 23 / 23 modeled |

The input fleet was one Jetson ONE-inspired class, two multirotor UAVs, one fixed-wing VTOL UAV, two helicopters and one fixed-wing airplane; three hypothetical rounds and a three-site cap. Ten of twelve hospital references and one of eight essential-service references were assigned in the current plan. Zero of three bridges were assigned. The recommended comparison is hypothetical and does not demonstrate actual infrastructure inspection or deployment. Ten assessment leads remained unresolved. Results may vary with live research; use the research log and exports to document the run being demonstrated. The 23/23 figure is the reported resource recommendation, not a separately observed field outcome.

## EVIDENCE / Limitations

- [NOAA NHC historical hurricane track archive](https://www.nhc.noaa.gov/data/#hurdat)
- [Florida Division of Emergency Management October 12, 2024 response snapshot](https://www.floridadisaster.org/news-media/news/202410122/)
- [FHWA 2024 bridge inventory](https://www.fhwa.dot.gov/bridge/nbi/ascii2024.cfm)
- [U.S. Census Geocoder](https://www.census.gov/data/developers/data-sets/Geocoding-services.html)
- [OurAirports public data](https://ourairports.com/data/)
- [OpenStreetMap attribution](https://www.openstreetmap.org/copyright)

The historical track is retrospective; county concern tiers and animation timing are scenario assumptions, not measured wind, flooding or damage. Red counties are excluded from staging in regional exercises; yellow and green are not certified safe. Critical-service references are not staging candidates. The tool does not establish flight permissions, aircraft performance, actual damage, airspace, weather, obstacles, charging, crew availability, facility access, or repositioning logistics. No live flight guidance or operational approval is provided. All coverage figures refer to a bounded resolved sample, not geographic area surveyed or services restored. A successful research pass is not proof that every potential lead was resolved.

## PERFORMANCE / Known limitations

> **Live simulation notice:** Initial simulations may take up to five minutes depending on Gemini response times, external data resolution and optimization complexity. Cached simulations are generally significantly faster.

Occasionally, individual Gemini research passes may return incomplete or unusable results. Select **Refresh research** in the Research tab to recover missing findings. Previously successful research is retained, and unsupported findings are excluded from optimization. Research coverage may vary between live simulations.

## NEXT / Future development

- Reduce research latency through parallel processing and improved caching.
- Implement automatic recovery for incomplete Gemini research passes.
- Improve the consistency and completeness of infrastructure discovery.
- Introduce persistent cloud caching across application restarts.
- Expand validation of aircraft capabilities and historical disaster scenarios.

## VERIFY / Repository guide

Run `python -m unittest discover -s tests -v` from the repository root. Offline tests use synthetic fixtures; validate actual provider behavior separately. Main competition application files:

| File | Responsibility |
| --- | --- |
| `app.py` | HTTP application, planning pipeline, caching and export |
| `research.py`, `research_recovery.py` | Grounded discovery and targeted recovery |
| `storm_replay.py`, `county_scenario.py` | Historical and custom county scenarios |
| `fleet.py`, `fleet_v4.py`, `aircraft_library.py` | Constrained allocation and capability classes |
| `resource_analysis.py`, `capacity_preview.py` | Fleet adequacy and precomputed comparison |
| `web/` | Interactive planner, research register and model report |
| `plan_pdf.py`, `pdf_theme.py` | Server-generated reports and retro report styling |

Cloud spending controls are bounded per process, not hard account-wide budget caps. See [DEPLOY.md](DEPLOY.md).

## LICENSE / MIT

MIT — see [LICENSE](LICENSE). Source datasets retain their own terms and attribution. ASTRA is a research prototype for the Florida Polytechnic University AI Hackathon.

## LIVE / Deployment

[Launch ASTRA](https://astra-3fryna5vbq-ue.a.run.app/)
