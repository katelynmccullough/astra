# ASTRA v1.8 — automatic simulation candidates

Install over v1.7. No new Python dependencies or credential changes.

- Grounded Gemini research can return a public facility's full street address. Addresses are retained only when Google's grounding-support metadata links the address text to a returned source. AI-generated coordinates are never used.
- Public addresses are sent to the U.S. Census Geocoder (https://www.census.gov/data/developers/data-sets/Geocoding-services.html). A unique Florida street match within 35 km of at least one assessment point can enter the simulation automatically. This is an approximate street address location, not verification of the facility's identity, actual use, suitability, or permission. Address lookups are bounded and successful matches cached in memory.
- Your manually entered sites remain eligible. Marked-sites-only excludes automatic public candidates. Unresolved leads remain visible but cannot silently become invented locations.
- The existing distributed integer optimizer selects eligible bases and aircraft assignments using the same range assumptions. Selected checks include a round and a local aircraft index, arranged high priority first within each assigned base/type group. These are independent hypothetical out-and-back checks, not navigable flight routes, multi-stop itineraries, or a timed schedule.
- The suitable-conditions checkbox is an explicit simulation assumption, not an operational approval. Real deployment requires independent site, airspace, weather, operator, and safety review.
- The report and PDF show location provenance and numbered rounds. No 90% coverage is guaranteed.

Tests: `python -m unittest discover -s tests -v`. Then `python app.py`.
