# ASTRA / field intelligence

**Florida-wide civilian disaster reconnaissance planning research prototype.** Mark high, medium and low priority assessment points, research public airport references with Gemini and compare modeled allocations of a Jetson ONE-inspired crewed aircraft and an illustrative uncrewed aircraft. Two screens: Workspace and Model Report.

## Run locally

Python 3.10+; no Python packages or JavaScript dependencies are required.

```bash
python setup_data.py
python setup_key.py
python app.py
```

`setup_data.py` downloads the public-domain OurAirports CSV and selects a fixed sample of civilian reference identifiers across Florida; it makes no Gemini request. The four bundled reference points are a small starter catalog for offline testing. For statewide comparison, expand the catalog before use. The map itself contains all 67 counties and does not use external tiles.

`setup_key.py` stores the Gemini Developer API key in `.env` with owner-only permissions. `.env` is ignored by Git. Alternatively set `GEMINI_API_KEY` in your shell. Do not publish the key; use an API-restricted key and keep the server on localhost. Never copy a key to a README, client-side JavaScript, screenshot or GitHub. The local server automatically reads the key when you press **Research & build plan**; it sends one bounded `generateContent` request with Google Search grounding, no automatic retries. Identical candidate/priority summaries are cached in memory for the server session. Startup, map changes and catalog-only planning make zero Gemini calls. Grounding may incur paid usage and may require a paid API project; budget alerts are not hard spending caps.

## Workflow

1. Select a priority and mark points on the Florida map. Scroll to zoom; choose Pan to drag. Click existing points to recolor, or edit/delete from the list. **Load example** creates clearly synthetic points near two references.
2. Enter resource counts and confirm the simulated suitable-conditions assumption.
3. Press **Research & build plan**. Gemini researches bounded public catalog candidates via Google Search. Python accepts only known catalog IDs and requires provider-returned search sources. The research notes are not individually verified and cannot authorize flight or facility use. **Use catalog only** explicitly bypasses AI if the API is unavailable.
4. Review the allocation, coordination reference and remaining points. Switch to Model Report to see research notes, sources, candidate comparisons, assumptions and JSON export.

## Mathematical model

Priority weights: high = 5, medium = 3, low = 1. The model compares a bounded shortlist of up to eight airport references, then enumerates one reference per aircraft type. A dynamic program allocates at most one representative assessment per aircraft. It maximizes weighted assigned points, then assigned count, then minimizes aggregate round-trip distance. Pairs are ranked by weighted coverage under an assumed 80% nominal radius, then nominal coverage, then tie-breakers. HQ is a coordination reference co-located with the selected origin with the most reduced-range assignments. Displayed lines are straight-line round-trip distance illustrations, not flight paths. The solver is exact within this restricted mathematical model and shortlist; it does not establish global statewide optimality.

The two aircraft profiles are illustrative assumptions. No actual navigation, rescue dispatch, weather, obstacles, charging, airspace, NOTAMs, facility availability, permissions, or crew constraints are modeled. Do not use ASTRA to conduct actual flights or direct emergency responders.

## Data and credits

- Florida county geometry: simplified subset of the `UScounties.shp` file distributed with matplotlib Basemap data; geographic context only, source vintage not independently established. Basemap: https://github.com/matplotlib/basemap
- Airport coordinates: OurAirports public-domain open data, https://ourairports.com/data/. Fixed starter entries LAL and TLH use their published coordinate change records; PCM and FMY use the facility data records. Downloaded expansion is restricted to a selected identifier list, not a verified public-use/operational registry.
- Public airport facility research: Gemini with Google Search grounding; FDOT Aviation https://www.fdot.gov/aviation/ is a preferred source. The live source list is displayed in Model Report.
- Jetson ONE reference: https://jetson.com/jetson-one. All performance inputs in the model are illustrative, not flight-manual limits.
- Google Gemini grounding documentation: https://ai.google.dev/gemini-api/docs/google-search

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests cover a small exhaustive-search comparison, priority/robustness, simulation gate, catalog validation and unreachable tasks. They do not validate aviation feasibility or Gemini's factual accuracy. Live grounding requires an actual credential and network access; the shipped test uses a mocked response.
