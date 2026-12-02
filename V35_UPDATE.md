# ASTRA v3.5 — report polish

Install on top of v3.4 in `~/Desktop/astra-next`. This patch changes only the browser's `web/app.js` and `web/style.css`. No new dependencies, no changes to Python optimization, Gemini prompts, cache, credentials, PDF generation, or the deployed service.

- Research: separate the provider research-pass results, assessment register, staging references, unresolved/excluded records and source links. Filter records by text; expand technical diagnostics as needed. Distinguish catalog candidates from AI discoveries. A successful but incomplete run keeps its research limitations visible.
- Model Report: compact overview, category and county tables, model comparison bars (weighted priority coverage), selected bases, named assessment assignments including unassigned references, collapsed candidate and baseline comparisons, and model constraints. PDF and JSON exports remain available. Results describe resolved samples, not county-wide coverage or actual damage.
- Tests: 84 Python tests passed on a reconstructed local package; JavaScript syntax check and Chromium DOM smoke tests with synthetic provider data passed. No live Gemini requests were made. Test the installed version with a saved scenario before committing or redeploying.

Install:

```bash
cd ~/Desktop/astra-next
unzip -o ~/Downloads/astra-v3.5-final-reports.zip
python -m unittest discover -s tests -v
python app.py
```

Hard-refresh the browser. On Milton replay, run a previously successful scenario to reuse the cache. Review Research, Model Report, and PDF export before making the release commit. The PDF itself is unchanged.
