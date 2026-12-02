# ASTRA 1.4 — Final polish

Apply to the existing `astra-next` v1.3 project. Stop the local server, then run:

```sh
cd ~/Desktop/astra-next
unzip -o ~/Downloads/astra-v1.4-final-polish.zip
python -m pip install reportlab
python -m unittest discover -s tests -v
python app.py
```

The archive does not contain credentials, map data, the airport catalog, or replacement optimizer code. Existing Google Cloud ADC configuration remains unchanged.

- Click **Try Polk County** to load seven fictional priority samples across the Winter Haven / Auburndale / eastern Lakeland study region. No specific facility is preselected or seeded in the AI request. The example starts with two Jetson aircraft and three drones. Check the simulation assumption and click **Build response plan**.
- Grounded Gemini now receives a simple record-per-line request. If the initial successful API response has no source URLs, it makes at most one additional grounded request. HTTP 429, auth, network and other request errors do not trigger automatic retries. If both responses have no sources, ASTRA discards the AI research and clearly labels the catalog-only result. Google can still return no citations. Paid calls may incur charges. Successful research remains cached per public region and candidate set.
- Newly discovered facility leads are NOT launch/storage approvals. Review the original sources, then mark the location manually before comparing it. The optimizer never accepts AI coordinates. Rebuilding with unchanged public research reuses its cache.
- Download a PDF from the completion summary, result panel or Model Report. PDF export is local and uses the specific saved server-side result; it does not call Gemini. The PDF includes a vector county/coordinate map, simulated assignments, assumptions and source links. It is not operational flight guidance. The PDF is generated on demand and the latest 20 plan records are held in server memory.
- Keep the original neutral design, use a sticky map on desktop, quieter navigation, fewer decorative elements, compact counts, and secondary modes hidden behind a disclosure. Mobile layout stacks normally.

Tests: 19 automated tests passed against the previous v1.3 assembly. Chromium browser interactions were tested through a local test bridge with mock Gemini data; live requests and external map tiles were not verified in that test. No live API calls were made in the development environment.
