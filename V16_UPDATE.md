# ASTRA v1.6 — candidate transparency

Apply on top of v1.5 from the ASTRA project directory. Stop the local server first. Unzip the patch over the existing files, run `python -m unittest discover -s tests -v`, then `python app.py`.

- Grounded research enriches rather than replaces the local geographic shortlist. Public catalog references not researched by Gemini are explicitly labeled. Catalog-only AI fallback retains its selected subset.
- Home and marked staging sites always enter the numerical comparison. A coordination-only location is not a staging candidate.
- Each site has an audit: combinations considered, solo coverage, best evaluated result actually assigning an aircraft there, and selected assignment count.
- Optional marked-sites-only mode excludes public catalog references. At least one marked staging or home reference is required.
- Gemini discoveries are not automatically positioned. Review sources, mark a location and rebuild; cached public research is reused for unchanged inputs. Matching name/type is provenance, not verification of location or suitability.
- The PDF includes a marked-site comparison. No new dependencies or credentials.

The same one-site-per-aircraft-type model and illustrative range limits remain. No actual relocation logistics, navigable flight paths, confirmed safety or permissions are modeled. No location is selected merely to make a demo look better.

Validation: 24 automated tests, Chromium interaction test with mocked Gemini and actual optimizer, PDF generation and inspection of the revised research page. No live API calls made during patch development.
