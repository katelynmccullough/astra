# ASTRA v2.2 — Assumed concern-area staging screen

Install over v2.1; no data or credentials are replaced.

- The Workspace enables **Keep staging outside high-priority areas** by default. API clients that omit `avoid_red` retain the prior behavior for compatibility.
- Red points define a conservative 2 km great-circle staging buffer. Red markers at most 4 km apart on the same mapped polygon are grouped transitively; non-collinear groups of at least three form a convex envelope. Sites inside the buffers or same-polygon envelope are excluded from the eligible staging set. Buffers are checked across narrow water gaps as a conservative assumption, even though map shading is clipped to mapped land. Yellow and green points alone do not exclude sites.
- This is a scenario policy, not triangulation of measured damage or an operational no-fly zone. No assessment points are added, removed or reweighted. Range, fleet and rounds constraints are unchanged. The policy can reduce coverage; the report shows excluded sites and infeasible coverage rather than weakening it to achieve a target.
- Public reference discovery is screened before the coverage-gap research pass and again before optimization. User-entered sites are screened as well. An excluded home base is explicitly identified; a manually entered coordination reference inside the concern area is flagged. A no-eligible-site result is supported.
- The map draws high-contrast illustrative association lines for actual reduced-range assignments, not routes. Sites reserved only for an alternate range appear hollow and have no active connection. Short or co-located assignments may still overlap at a wide zoom level. PDF includes the same distinction and exclusion audit.
- No new dependencies. All 49 unit tests pass. A Chromium browser test with a mocked research/geocoder fixture verified screening, links, report and overlay toggling. PDF generation and first-page rendering checked. No live provider calls were made.
