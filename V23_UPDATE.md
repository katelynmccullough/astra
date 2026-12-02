# ASTRA 2.3 — Consolidated staging / operations layout

Apply over v2.2. No new dependencies or credentials. Stop the server, unzip the patch in the existing project, run `python -m unittest discover -s tests -v`, then `python app.py`.

- Default UI staging limit: three distinct facility references across the shared nominal/reduced-range fleet. Select 1–8 or no limit. The solver preserves its priority and coverage ordering, then minimizes the number of active sites, then distance. A hard cap is never relaxed, including mandatory mode. The comparison without the cap uses the same candidate set, fleet and selected rounds. A central site can replace multiple sites when equally effective; no imaginary facility locations are introduced.
- Compact command bar and status strip, collapsible controls, independent scrolling sidebar, search by point label/ID/coordinate, map study-region heading, toggles for assignment rings, unassigned rings, candidate base symbols, and assignment links. Original markers are preserved. Results are available before the research leads; PDF and report remain accessible.
- PDF and model report record cap and unrestricted comparison. Research and hazard screening unchanged. No live provider or external map tile verification was performed in development. Model remains a civilian planning simulation, not a flight plan or site approval.
