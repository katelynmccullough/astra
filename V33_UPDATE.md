# ASTRA v3.3 — County coloring and research reliability

Install over v3.2 in `~/Desktop/astra-next`. No changes to CSS, solver, aircraft profiles, county geometry, public airport catalog, deployment, or credentials.

## Map
- Selected county fills are always visible on the offline county map. Painting a county or changing its priority also restores the street-map shading layer if hidden. Reset returns to the red selection tool. County edits clear stale research from the previous selection.
- Custom county and Milton cases retain their respective red-county staging exclusion rules. Yellow or green concern does not establish actual safety.

## Grounded research
- Regional runs use the existing Flash model that previously returned grounded results. A fresh run makes at most four attempted Gemini calls: two geographically balanced batches for hospitals and essential services, then a transport/missing-county pass and a separate staging-reference pass. Small selections may need fewer. No automatic retries on HTTP/auth/quota/network failures. Ordinary reruns reuse cached public research; the explicit **Refresh research** button in the Research tab starts new requests and may incur charges. A failed refresh keeps the previous plan visible.
- Results from independent successful passes are merged; failed/truncated passes are disclosed. The audit shows parsed and source-linked record counts per pass, plus reasons for unresolved addresses or bridge IDs. Source-linked public addresses still require independent geocoding; no AI coordinates are accepted. Up to 24 resolved named assessment references are retained, favoring county and category diversity. This is a bounded sample, not a complete infrastructure inventory. No arbitrary county-center tasks are added.
- The header and PDF distinguish assigned references from county representation. A partial discovery is not presented as a complete regional survey. The entire selected county polygons remain visible. User-defined or historical concern tiers are not observed damage or flight approval.

## Test
`python -m unittest discover -s tests -v` (76 tests passed in the development fixture). `node --check web/app.js` passed. Chromium frontend smoke checks used the actual HTML/CSS/JS with mocked HTTP responses: red/yellow painting, deletion, partial research status, research log, and failed refresh preserving previous plan. Live Gemini and external address resolution were not exercised during development; no paid Gemini requests were made. Real provider search results may still be incomplete or unavailable. The user's airport data is not overwritten by this patch.
