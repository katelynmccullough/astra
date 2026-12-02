# ASTRA v2.0 — Surrounding priority areas

Apply over v1.9. Stop the server, unzip into the ASTRA directory, run `python -m unittest discover -s tests -v`, then `python app.py`.

- Default-on Priority areas toggle shows a translucent, fixed 2 km geodesic neighborhood around each user marker; low, medium, then high priority is drawn on top. Each neighborhood is clipped to the simplified mapped polygon containing that marker, not a precise shoreline or flood extent.
- No new markers, tasks, damage predictions, site candidates, or changes to optimization, weights, aircraft assumptions, or AI requests. Mandatory coverage still applies to the original marked locations only.
- Both street and offline maps display the same overlay. It updates after adding, recoloring, deleting or clearing points, and remains visible after plan generation. Toggle affects workspace display only; PDF exports always include the shading and an explanatory legend. JSON export includes context metadata.
- Verified 40 automated tests; browser tested using local catalog-only backend with external map tiles blocked. Existing live Gemini integration is unchanged and not re-tested. PDF map page rendered and visually inspected.
