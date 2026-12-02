# ASTRA v1.5 — Live AI reliability

Apply over v1.4 only. Stop the server, unzip into the project directory, run `python -m unittest discover -s tests -v`, then `python app.py`. No credentials or data files are included or modified.

The primary Gemini 3.5 Flash-Lite request now uses medium thinking and a bounded 8192-token output budget for search. If the successful response lacks web sources, a simpler search prompt goes to Gemini 3.5 Flash. If both successful responses lack sources, a separate live Flash-Lite catalog-analysis request selects from supplied references only. Its accepted identifiers feed the existing optimizer. This is not web discovery, and the result is labeled accordingly. No uncited web claims or unverified facility leads enter that fallback. A failed AI fallback stops the run. The user can explicitly choose offline planning. No retries after HTTP errors, quota errors, or network failures. At most three model requests per click, with a maximum of two search-enabled calls (a provider call can generate multiple billable search queries).

Search diagnostics in Model Report > Search queries & API usage > Raw provider metadata show model, finish reason, query count, source-chunk count, and token usage for each successful response. No secrets are logged. Successful grounded research is cached separately from catalog analysis; a fallback is not saved as grounded research. New non-airport leads still require human review before entering the solver. Facility suitability is not verified. No flight guidance.

Tests use mocked provider responses, the actual local solver, and PDF smoke test; live credentials and provider availability were not tested here.
