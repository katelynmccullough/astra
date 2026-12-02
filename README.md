# ASTRA — Aerial Reconnaissance Intelligence

**v4.0 · Competition release · Florida Polytechnic University AI Hackathon**

ASTRA is a civilian disaster reconnaissance research simulator. It combines a historical hurricane replay, live Gemini research and mixed-integer resource allocation to compare hypothetical assessment plans for a limited fleet. It does not certify safe staging sites, generate navigable flight routes or authorize emergency operations.

## What the application does

- **Plan:** select county concern tiers or replay Hurricane Milton (October 2024), configure a mixed aircraft fleet and compare hypothetical staging references and named assessment assignments. The replay uses historical track fixes; the timing of county tier reveal is illustrative.
- **Research:** inspect grounded Gemini discoveries, source-linked address resolution and failed research passes.
- **Model report:** compare a one-base fleet with distributed allocation, inspect assignments, uncertainty, staging limits and data coverage. Export PDF or JSON.

## Quick start

Python 3.12 or 3.13 recommended. From the project root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python setup_data.py
python -m unittest discover -s tests -v
python app.py
```

Open http://127.0.0.1:8502/. Use `python app.py --no-browser` to prevent automatic browser opening. `setup_data.py` refreshes the airport reference catalog; an existing expanded catalog can be retained.

For live Google Cloud Gemini research, install Google Cloud CLI and use an authorized, billing-enabled project with the Agent Platform / Vertex AI API enabled:

```bash
gcloud auth application-default login
python setup_cloud.py YOUR_PROJECT_ID
python app.py
```

Alternatively, `python setup_key.py` configures a Gemini Developer API key. Provider access, grounding and billing vary. Credentials stay server-side; never publish `.env`, credential files or tokens. No Gemini requests occur on startup or while editing a scenario. Research is bounded; unchanged successful grounded results are cached locally. If a live request fails, a previously saved grounded result for the same scenario may be reused with an explicit label. Without usable grounded research, regional planning stops. Refresh research makes new requests. See [DEPLOY.md](DEPLOY.md) for deployment; public access and budget limits must be checked separately.

## Data pipeline

1. Select counties or replay Milton. County concern tiers are scenario assumptions derived from the historical response snapshot, not measured damage.
2. Gemini uses Google Search in bounded passes to discover named hospitals, major bridges/causeways, essential public services and public staging references. The provider must return source-linked addresses or bridge identifiers; the application geocodes addresses and looks up source-linked FHWA identifiers when supplied. No automatic bulk infrastructure sampling. No model-generated coordinates are accepted.
3. Compare hypothetical resource allocations using the five aircraft profiles. Unresolved findings stay out of the optimizer, and source evidence remains visible. Saved results are labeled as such.

Sources: [NOAA historical track](https://www.nhc.noaa.gov/data/#hurdat), [FHWA 2024 bridge identifier lookup](https://www.fhwa.dot.gov/bridge/nbi/ascii2024.cfm), [Census Geocoder](https://www.census.gov/data/developers/data-sets/Geocoding-services.html), [OurAirports](https://ourairports.com/data/), [OpenStreetMap](https://www.openstreetmap.org/copyright). No hospital inventory, wind swath or water-mark import is needed. A bridge address may represent an approximate public crossing reference, not a surveyed bridge midpoint.

## Optimization

The solver uses `scipy.optimize.milp` to allocate integer aircraft counts across eligible sites and binary checks under shared fleet deployment in two scenarios (80% and 100% of assumed nominal radius). Each aircraft can perform one representative check per assumed round; it stays at its assigned site. Each named location is assigned at most once per scenario. Fleet size, staging-site cap and round count remain enforced. A fixed-wing airplane is restricted to airport-category references; no runway or other operational compatibility is certified.

The objective prioritizes healthcare and other critical services for Milton, and county priority with a hospital bonus for custom county scenarios. After reduced-range and nominal objective coverage, the model considers assessment count, base consolidation and modeled distance. Mandatory mode checks up to four rounds; if full coverage is infeasible, it reports a partial result instead of relaxing range or staging limits. The single-base comparator uses weighted matching with the same resolved references and fleet; the distributed one-round and selected-round results are reported separately. A solver timeout is an error, not a claim of an optimum.

| Illustrative profile | Endurance | Speed | Reserve | Assessment | Nominal radius |
| --- | ---: | ---: | ---: | ---: | ---: |
| Jetson ONE-inspired | 20 min | 40 km/h | 25% | 3 min | 4 km |
| Multirotor UAV | 45 min | 40 km/h | 25% | 5 min | 9.58 km |
| Fixed-wing VTOL UAV | 100 min | 80 km/h | 25% | 10 min | 43.33 km |
| Helicopter | 180 min | 180 km/h | 25% | 10 min | 187.5 km |
| Fixed-wing airplane | 180 min | 180 km/h | 25% | 10 min | 187.5 km |

These are assumed capability classes, not certified aircraft performance or operating guidance. Modeled radius = `max(0, endurance × (1 − reserve) − assessment time) × speed / 120`. Distances are great-circle estimates for independent return trips; there is no routing, charging or elapsed-time model. More rounds assume ready crews and replenished resources. The coordination reference is a user-entered reference or the busiest modeled base, not independently optimized headquarters.

## Historical screening and uncertainty

Red counties are excluded from staging by default. Historical replay excludes unknown counties as well; yellow and green are unverified. Critical-service assessment references are never staging candidates.

No county is certified safe; no model can infer flight suitability from sparse historical weather evidence alone. The system does not validate weather, airspace, obstacles, charging, crew, permissions, access, aircraft performance, actual disaster damage or repositioning logistics. All results require human review. A percentage describes only the selected assessment sample and modeled weights, not people helped, roads reopened or an area surveyed. Research completeness and assignment coverage are distinct.

## Verification

Run `python -m unittest discover -s tests -v`. Tests use synthetic fixtures for research handling, county selection, five-aircraft allocation, and export. Actual Gemini availability and address matching must be verified on the deployment account. Do not present fixture results as empirical results.

## Deployment and cost

See [DEPLOY.md](DEPLOY.md). Keep credentials out of Git, use an authorized service identity, check credits and quotas, and protect live public access. Cloud Run request budgets reset per process and are not hard account-wide spending limits. The published service may be an older version until redeployed and verified.

### Fleet adequacy comparison

The Model report and PDF include an independent count-first comparison using the entered fleet, plus a bounded integer-programming calculation that minimizes additional aircraft required to assign every resolved reference. Both preserve the same screened candidate bases, base limit, rounds and reduced-range profiles. The additional fleet may contain up to eight aircraft per type; ties minimize deployed aircraft and bases. This is a counterfactual research calculation, not a procurement or operational recommendation. The primary priority-based plan is unchanged. If the comparison cannot prove an optimum within its local time limit, it reports that explicitly. It makes no Gemini calls. Unresolved or undiscovered facilities are not included in the required fleet estimate.
