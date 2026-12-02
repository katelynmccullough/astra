# ASTRA v1.7 — Distributed fleet model

Apply on top of v1.6, preserving data, credentials, and research configuration.

```bash
cd ~/Desktop/astra-next
unzip -o ~/Downloads/astra-v1.7-distributed-fleet.zip
python -m pip install scipy
python -m unittest discover -s tests -v
python app.py
```

The previous pair-based optimizer remains as a one-round baseline. The new SciPy/HiGHS mixed-integer model optimizes integer numbers of aircraft of each type per eligible site across two range scenarios, with shared fleet placement and scenario-dependent checks. Each round is an independent hypothetical assessment opportunity with fresh batteries and ready crews; no mission timing, repositioning, actual routes, authorization or charging is modeled. Range assumptions are unchanged. The UI defaults to two rounds, selectable 1–4. Each assessment is counted at most once per scenario. The optimizer targets maximum reduced-range weighted coverage, then nominal weight, reduced count and distance. A 90% metric is not forced. If the solver cannot establish an optimum within its solve limit, no plan is reported.

Every marked home/staging site and the accepted catalog is eligible, unless marked-sites-only is selected. Gemini-discovered names still require reviewed coordinates; they are not automatically included. A map-search link assists manual review; the user is responsible for verifying any chosen reference. Research and API authentication are unchanged.

The report shows the capacity and geographic ceilings, gaps, distributed deployment counts, legacy single-round comparison, and updated PDF. No new paid services. This patch adds SciPy as a local dependency. Tests use synthetic scenarios or mocked research, not live API calls. The local bundled catalog has four references; the user's expanded catalog is preserved. The user's exact current plan has not been rerun here.
