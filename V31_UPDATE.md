# ASTRA v3.1 — named infrastructure discovery

Apply over v3.0 in `~/Desktop/astra-next`. Stop the server, unzip the update, run `python -m unittest discover -s tests -v`, then `python app.py`. No new packages. No credentials, data catalogs, HTML or CSS are replaced.

- Milton replay now shows the historical track and county zones with no placeholder check markers. Run simulation after the replay. Gemini first researches hospital references, then performs a bounded additional search for bridges, essential services and possible staging references. Results are cached for unchanged public inputs. Grounded discovery is required for replay; manual catalog mode remains unchanged.
- Yellow and green areas are eligible for hypothetical staging; red/unknown areas remain excluded. Yellow is affected, not confirmed safe; neither green nor yellow implies operational approval. Actual facility status, access and permissions remain unknown.
- Hospital and essential-service markers require a uniquely matched, source-linked public address in a red county. Bridge markers require a cited NBI structure ID and a match in the official 2024 FHWA Florida inventory. The bridge inventory is retrieved lazily using the fixed official URL and retains identity/location fields only. No model-supplied coordinates or invented points. Unresolved leads remain unassigned and do not inflate the denominator. If no named references resolve, no plan is generated.
- The existing report and PDF include hospital, bridge and other essential-service counts, and evidence links. The aircraft profiles, manual planner, retro design and deployment settings are unchanged. No actual damage, facility readiness, or flight path is inferred.
- Tests: 65 passed using the reconstructed development snapshot, including mocked research, geocoding and bridge inventory responses. JavaScript syntax check passed. Browser navigation was blocked by the environment; live Gemini and FHWA download need verification locally. No billable calls made here.

FHWA source: https://www.fhwa.dot.gov/bridge/nbi/ascii2024.cfm
