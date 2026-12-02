# ASTRA v3.0 — historical storm replay

Unzip over the v2.4 working directory. Run `python -m unittest discover -s tests -v`, then `python app.py`. No new dependencies or credentials. Existing airport data is intentionally not overwritten. The manual planner remains available via Reset or Polk example.

Choose Milton replay. The eight historical track fixes play automatically; use the timeline to inspect them. Planning is enabled when the replay ends and the simulation assumptions checkbox is checked. In replay mode, the seven county overview samples are generated automatically. Live research can add source-linked, geocoded hospital and critical-service reference checks in red counties. Review research and model report for sources, exclusions, and unresolved leads. The PDF retains the report structure and includes the new scenario.

## Evidence and assumptions
- NOAA NHC HURDAT2 archive: https://www.nhc.noaa.gov/data/#hurdat
- Selected historical fixes transcribed from a HURDAT2-derived table: https://sysadmindoc.github.io/HurricaneMap/storms/milton-2024/
- Florida Division of Emergency Management October 12, 2024 update: https://www.floridadisaster.org/news-media/news/202410122/
- NOAA post-storm aerial imagery reference (external, not embedded): https://oceanservice.noaa.gov/news/oct24/ngs-storm-imagery-milton.html

Red is a conservative county-level proxy for seven counties with documented embedded rescue/recovery teams. Yellow indicates other counties designated for individual assistance in the cited snapshot. Green means outside those designations, not verified safe or undamaged. The animation reveals retrospective tiers near the track; this is not measured hazard timing, wind fields, or inundation. All Lee County staging is excluded, not just the previous point buffers. New researched staging categories are restricted to airport, hangar, warehouse and public works references in green counties. Actual site suitability, permissions and status are not verified.

The two replay aircraft profiles are illustrative regional crewed and long-endurance UAS capability scenarios, not performance claims for real aircraft. The reduced-range factor remains 0.8. Hospital and other service reference checks precede county overview samples in the normal objective; mandatory mode retains its all-check constraint and count-first infeasibility diagnostic. Independent illustrative returns, not navigable routes, actual flight schedules, or surveyed area. Public references do not establish a facility's actual 2024 condition or operational status. No exhaustive hospital/service inventory is implied.

Tests: 60 passed in the reconstructed source snapshot, including six new replay tests. Browser UI exercised with local HTML and mocked HTTP responses; live provider and hosted deployment not verified. No billable calls were made during development.
