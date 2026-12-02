# ASTRA v2.1 — Coverage-aware research

Apply on top of v2.0. Stop server, unzip the patch into the project directory, run `python -m unittest discover -s tests -v`, then `python app.py`.

- v2.0 did not change the allocation solver. Live facility discovery varies between runs, which changes the achievable coverage.
- Initial research now includes broad subregion labels rather than county counts alone. The public research request never contains exact assessment coordinates or user-entered base locations.
- If geographic gaps prevent the coverage target on a fresh grounded response, ASTRA makes at most one supplemental request (stronger Flash model) for broad missing subregions, provided the total request budget permits it. Maximum three Gemini requests per run, including the existing no-citation fallback. No retries on HTTP errors. Additional research never removes a prior eligible reference; any failed supplemental pass retains the original result.
- Research can resolve up to 16 leads across the two passes. Existing source-linked address checks and simulation-only eligibility remain. Unchanged inputs reuse the active session's research, not a new permanent web-result cache. No guarantee of live discovery or 90% coverage.
- More visible priority shading over street and county maps, same 2 km visual context, no extra markers or changed demand. The model and PDF report the geographic coverage ceiling before/after supplemental research. PDF map shortened slightly to improve page fit.
- 45 automated tests passed; Chromium smoke test used mocked provider/geocoder responses and actual backend. Synthetic Lee County fixture improved from 30% to 100% geographic coverage, with seven of seven tasks assigned. This is not a measured live result. No provider calls during development. Live research remains unverified on the user's machine.
