# ASTRA — focused Hurricane Milton planner

Copy `recon_app.py`, `engine/recon.py`, and `tests/test_recon.py` into the existing repository. Keep the original app.py as a fallback. Existing dependencies and V3 report/cache files are required. No API key or live Gemini call is used by this application. Basemap tiles require internet; local model calculations do not.

```bash
python -m pytest tests/ -v
python -m streamlit run recon_app.py
```

Planner: open the four evidence expanders, review observations and geographic approximations, select the reviewed areas, set aircraft slots, explicitly acknowledge simulated suitable conditions and review, and optimize. The result is a hypothetical comparison of three analytical origins, not a verified launch site, operational route, or emergency recommendation. Open Model Report for extraction audit, alternative comparison and model limitations.

The case-specific review rules resolve Harvey Road as a broad west-side ZIP-area proxy (not a property location), split a combined NW/SE tree-damage finding into two illustrative sector samples, and refine a broad city/county flooding finding to a Lake Parker/Bonny watershed sample from the original passage. The last three are human geographic refinements, not additional AI detections. The first is also only an approximate geographic proxy. Unmapped findings remain in the report. All approved samples receive equal weight, and no Census or FEMA scores enter this narrower objective. One aircraft slot covers at most one sample. A shared abstract origin is compared under 60%, 80%, and 100% of the nominal theoretical radius. Assignments can adapt under each assumption. No actual weather, airspace, safety or launch permissions are established.
