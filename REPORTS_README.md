# ASTRA — Hurricane Milton fixed report corpus

Historical Lakeland planning exercise, information through 2024-10-17. Five City of Lakeland public notices. Original URLs are embedded in both collected and curated records.

Run `python -m pip install requests beautifulsoup4` then `python scripts/download_milton_reports.py` from the ASTRA repository. This downloads original article paragraph/list text (tables and images omitted) into `data/milton_reports.json`. Review the output before using it. The script stops on errors and does not substitute paraphrases automatically.

`data/milton_reports_curated.json` is a separately labeled paraphrased snapshot of relevant and irrelevant material, not the original wording. It is a smoke-test fallback only. `data/milton_reference.json` is a provisional manually derived reference set of selected observations, not complete ground truth, actual reconnaissance requirements, or Gemini output. Review labels before scoring. Do not use reference labels as model input. Every extracted finding must carry source ID and evidence, and human approval is required before any modeled allocation. No inferred coordinates, road closure, aircraft feasibility or emergency dispatch.

The full article downloader was tested on synthetic HTML, not against the live site in this environment.
