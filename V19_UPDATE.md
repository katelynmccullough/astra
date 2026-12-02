# ASTRA v1.9 — Hurricane Milton / Lee County

Install over v1.8 in the existing astra-next folder. No new dependencies or credentials. Stop the server before replacing files. Run `python -m unittest discover -s tests -v`, then `python app.py`.

- **Try Hurricane Milton** loads seven representative coastal/mainland assessment points in Lee County, including Sanibel and the Fort Myers Beach region. NOAA and local government source links explain the historical context. Individual points and priority colors are illustrative, not an actual incident inventory. No staging facilities are predetermined.
- **Every location required** adds an all-points constraint in both modeled range scenarios. The solver tests the requested number of rounds up to four, with fixed fleet and assumed range. If infeasible, the output is explicitly a diagnostic partial comparison maximizing the number of checks first, then priority weight. It does not silently enlarge the fleet or range.
- The case study and mandatory-coverage status are included in the report and PDF. Existing Google Cloud authentication is unchanged.
- Tested: 38 automated tests, offline case-load and mandatory-infeasible browser flow via a bridge to the actual Python backend, and PDF generation. Live Gemini and the larger airport catalog on the user's Mac were not tested. The bundled small airport fixture does not cover the new coastal points under reduced-range assumptions; actual discovery results will differ.
