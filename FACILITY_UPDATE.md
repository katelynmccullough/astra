# ASTRA 1.3 — Facility planning update

Install into the existing `astra-next` folder (overwrites the frontend and API modules only). Includes earlier plain-English and missing-grounding fixes. Keep your existing model.py, data/, setup_cloud.py, and .env. No new dependencies. Do not unzip in the old Streamlit repo.

```
cd ~/Desktop/astra-next
unzip -o ~/Downloads/astra-facilities-v1.3.zip
python -m unittest discover -s tests -v
python app.py
```

## Try it
1. Load the synthetic example or mark your own priority points.
2. Set a home base on the map (click, name and save) or enter coordinates using the collapsible facility form. Optional home base, up to eight staging references, optional separate coordination center.
3. Enter aircraft counts and confirm simulated suitable conditions. Research places & build plan calls the currently configured Gemini provider with search grounding.
4. New non-airport leads appear in a separate review card when returned. Review the provider's overall source list, select a lead, locate it yourself, check its name and coordinates, and save. Rebuild the plan; identical public research is reused in memory, including after custom reference changes.
5. Compare home-only and selected model results. The Model Report explains assumptions, sources, and allocation.

New leads do not become solver coordinates automatically. They are AI suggestions, not verified properties or approved facilities. The solver compares existing public catalog coordinates, the optional home reference and user-entered candidate coordinates. The home-only baseline uses the same aircraft counts. A user-entered coordination center is shown separately, not optimized. Without it, the displayed coordination reference is co-located with the modeled site assigned the most points. The model does not estimate physical aircraft relocation, storage availability, charging, access, permissions, weather, or navigable routes. All plans are simulations only.

Only public catalog names and county-level priority counts are sent to Gemini. Home base, coordination center, and manually added site details stay local. The application does not retry or switch providers automatically. If Gemini returns no search citations, its uncited content is discarded and a labeled local-reference plan is generated. No secret files included in the patch.

Tests: 16 unit tests in combined installation, plus Chromium interaction test using a mock Gemini result and actual local Python solver. Live Google Cloud requests not tested here.
