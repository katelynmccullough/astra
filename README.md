# ASTRA — Disaster Reconnaissance Planner

A Florida-wide research prototype for planning civilian post-disaster assessments with limited advanced air mobility resources. Built for the 2026 Florida Polytechnic University AI Hackathon.

ASTRA answers a focused question: given a set of places that need checking, a limited fleet and hypothetical staging locations, which places could be assessed under explicitly stated assumptions? It is not an operational flight planner or emergency dispatch system.

## Application

- **Workspace:** mark high, medium and low priority locations on a statewide map or enter coordinates; configure aircraft, rounds, home and candidate bases, maximum distinct staging sites, and optional mandatory coverage and red-area screening.
- **Model report:** inspect live Gemini research and source links, approximate address matches, exclusions, aircraft allocations, alternative plans, coverage constraints and model assumptions. Export the modeled plan as PDF or JSON.
- **Historical exercise:** Hurricane Milton, Lee County (October 2024). The example points and priorities are illustrative; they are not a recorded damage inventory.

The hosted URL will be added after deployment and verification. See [deployment instructions](DEPLOY.md).

## Quick start (local)

Requires Python 3.12 or 3.13 and a terminal. Internet access is needed for live AI research, geocoding, optional street tiles and refreshing the catalog. County-map mode and catalog-only planning work without Gemini.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python app.py
```

Open `http://127.0.0.1:8502/`. Use `python app.py --no-browser` to prevent automatic opening. Windows users can activate with `.venv\Scripts\activate` instead. If the local catalog is missing or needs updating, run `python setup_data.py` before starting the app. The refresh downloads public OurAirports data, not Gemini results.

For live Google Cloud Gemini research, install the Google Cloud CLI, then use a billing-enabled project with the Agent Platform / Vertex AI API enabled and permission to invoke Gemini:

```bash
gcloud auth application-default login
python setup_cloud.py YOUR_PROJECT_ID
python app.py
```

Alternatively, `python setup_key.py` configures a Gemini Developer API key (search availability and billing differ by provider). The server reads credentials locally; credentials are not sent to the browser. Never publish `.env`, credential files or tokens. No API request is made on startup or while editing the map. Live research requests are made only when the user runs a live analysis. Explicit catalog-only mode makes no Gemini calls. See [deployment instructions](DEPLOY.md) for the separate Cloud Run service identity configuration.

## How it works

```mermaid
flowchart TD
    A[User priorities and fleet] --> B[Public geographic shortlist]
    B --> C[Gemini grounded facility research]
    C --> D[Source-linked public address resolution]
    D --> E[Spatial concern screening]
    E --> F{Coverage gaps?}
    F -->|Yes, bounded additional pass| C2[Supplemental research]
    C2 --> G[Retain original and new eligible references]
    F -->|No| G
    G --> H[Mixed-integer fleet allocation]
    H --> I[Map, model report, PDF and JSON]
```

Gemini discovers public facility references and describes documented general functions. It does not invent coordinates or choose aircraft assignments. Source-linked public addresses are independently resolved using the U.S. Census Geocoder. Unresolved addresses remain visible for review. The catalog and user-entered references remain separate from AI findings. One bounded supplemental research pass can expand the set when geographic coverage is insufficient. If grounding is unavailable, the app explicitly distinguishes catalog-based AI analysis from grounded research; an explicit no-AI mode is also available.

## Optimization and spatial model

The solver is a mixed-integer program using `scipy.optimize.milp`. It chooses integer aircraft counts at candidate sites, binary site activations and binary assessment assignments under two modeled range scenarios (80% and 100% of nominal radius). It shares the fleet allocation across both scenarios but permits different check assignments. Each aircraft can perform at most one representative check per assumed round at its assigned site; each point is assigned at most once per scenario. The number of aircraft, number of rounds and distinct staging-site limit are constrained.

Normal mode prioritizes reduced-range weighted coverage, then nominal coverage and reduced-range assessment count. Among equal-coverage plans it minimizes distinct sites before distance. Mandatory mode tries full coverage in both scenarios with up to four assumed rounds; when infeasible, it reports the best partial result with assessment count first. It does not relax aircraft ranges or the staging limit to manufacture success. A solver timeout is reported as a failure to establish an optimum, not an optimal result.

Priority weights are high = 5, medium = 3, low = 1. Coverage is the sum of assigned weights divided by total marked priority weight; it is not a percentage of people assisted or damage surveyed. The display also reports the number of assigned points. The 90% target is diagnostic, not guaranteed.

The map displays approximate 2 km priority buffers. Nearby red markers can form combined concern envelopes using convex hulls. With staging screening enabled, candidates in the assumed red concern zones are excluded. These are user-defined planning precautions, not measured hazards. Site screening does not establish a safe flight path.

| Illustrative profile | Endurance | Speed | Reserve | Assessment | Nominal radius |
| --- | ---: | ---: | ---: | ---: | ---: |
| Jetson ONE-inspired | 20 min | 40 km/h | 25% | 3 min | 4.0 km |
| Illustrative uncrewed aircraft | 30 min | 40 km/h | 25% | 3 min | 6.5 km |

Radius is modeled as `max(0, endurance × (1 − reserve) − assessment time) × speed / 120`. Distances are great-circle estimates; each check is an independent return trip. The display is not a multi-stop flight route or a validated aircraft performance model. Multiple rounds assume ready crews and fresh batteries. The coordination reference is either user-selected or associated with the busiest modeled site; it is not an independent location-optimization objective.

## Evaluation

The original one-site-per-aircraft-type, one-round baseline and distributed-fleet variants are compared using the same candidate set and fleet within each run. Two development runs reported the following weighted coverage:

| Recorded scenario | Baseline, one round | Distributed, one round | Distributed, entered rounds | Assigned checks |
| --- | ---: | ---: | ---: | ---: |
| Lee County / Milton, two rounds | 41% | 63% | 63% | 5/7 |
| South Florida, three rounds | 19% | 40% | 42% | 6/16 |

These are rounded results from individual live-research simulations, not averages or a controlled real-world trial. Results depend on returned research, geocoding, priorities, screening and model assumptions. The Lee County run excluded five references using the red-area rule and correctly reported full coverage infeasible. The South Florida run demonstrated that wider geographic coverage is not guaranteed by increasing rounds. A new live research run may differ. The numerical model is deterministic for fixed inputs subject to solver tie behavior; live research is not. JSON exports preserve the input, research result and modeled allocation for inspection.

Run the test suite with `python -m unittest discover -s tests -v`. Tests cover allocation, geographic screening, address matching, provider-error handling, mandatory coverage, consolidation, source handling and hosted access safeguards. The release snapshot passed 59 automated tests; the cloud-auth tests mock the provider and do not demonstrate a live deployed service. No test establishes operational aviation feasibility.

## Responsible use and limitations

Only public institutional or commercial reference information is researched; user-entered facility names and exact user assessment coordinates are not sent to Gemini. Public research is requested using region summaries and public catalog references. Do not enter personal or sensitive information. Provider-returned source lists do not establish that every statement is correct. Approximate address matches are not surveyed launch coordinates. Airports and other facilities are not approved launch or storage locations, and facility permissions, availability, storm status and access are unverified. Known military-only catalog entry HST is excluded; the remaining catalog is not an independently vetted operating registry.

The model does not represent real-time hazards, airspace, weather, obstacles, terrain clearance, charging, aircraft repositioning, staffing, insurance, legal approval or flight scheduling. A reported feasible result is only feasible within the mathematical assumptions. It is not a recommendation to operate an aircraft or direct emergency responders.

Live research is bounded per analysis and public hosting adds a process-level provider call allowance. Cloud Run is not a hard spending cap. Review billing and disable public live research when not needed. No API keys or personal cloud credential files are part of the application.

## Data and references

- Florida county geometry: simplified subset of matplotlib Basemap's `UScounties.shp` dataset. Its original vintage is not independently established; the geometry is geographic context, not a precise coastal hazard dataset. [Basemap project](https://github.com/matplotlib/basemap).
- Public aviation reference catalog: [OurAirports open data](https://ourairports.com/data/), public domain. Fixed Florida identifier sample; not a complete facility registry.
- Street-map tiles: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright); attribution is displayed. Offline county map remains available.
- Public address lookup: [U.S. Census Geocoder](https://www.census.gov/data/developers/data-sets/Geocoding-services.html). Matches are approximate.
- Historical context: [NOAA Storm Events Database](https://www.ncei.noaa.gov/access/storm-events-database/), [Lee County](https://www.leefl.gov/1049/Milton-Helene), [City of Sanibel](https://www.mysanibel.com/295/Sanibel-Island-Beach-Park-Closures). Historical context does not establish current facility or flight suitability.
- Aircraft context: [Jetson ONE](https://jetson.com/jetson-one); the model parameters are illustrative, not certified limits.
- [FDOT aviation](https://www.fdot.gov/aviation/), [Google Search grounding](https://ai.google.dev/gemini-api/docs/google-search).

The repository uses the MIT license for original code; third-party data and dependencies retain their applicable licenses and terms. AI-assisted development tools were used during implementation. Google Gemini is integrated as a runtime research service.

## Future work

Integrate timestamped, verified disaster observations and facility status; evaluate candidate identities against authoritative registries; calibrate aircraft models with measured performance; add resource relocation, charging and crew scheduling; compare methods over reproducible scenario sets; and involve emergency-management and aviation professionals before considering operational use.

## License

See [LICENSE](LICENSE).
