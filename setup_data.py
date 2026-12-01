"""Download open airport coordinate catalog, restrict to an explicit civilian reference list."""
from pathlib import Path
import urllib.request, csv, io, json
ROOT=Path(__file__).resolve().parent
URL='https://davidmegginson.github.io/ourairports-data/airports.csv'
# Fixed sample of civilian airport identifiers, not a comprehensive public-use registry.
CODES=set('LAL PCM FMY APF TPA PIE SPG CLW SRQ PGD RSW MCO ORL ISM SFB DAB FIN TIX MLB VRB FPR SUA PBI FLL FXE HWO OPF MIA TMB HST EYW MTH JAX CRG SGJ GNV OCF LEE X04 BKV ZPH GIF BOW AVF SEF OBE TLH PNS ECP CEW DSI MAI AAF CTY LCQ'.split())
print('Downloading public-domain OurAirports data (no API key or cloud credits)...')
with urllib.request.urlopen(URL,timeout=90) as response:raw=response.read().decode('utf-8-sig')
rows=[]
for r in csv.DictReader(io.StringIO(raw)):
    code=r.get('local_code') or r.get('iata_code') or r['ident'].removeprefix('K')
    if r['iso_region']!='US-FL' or code not in CODES or r['type'] not in ('small_airport','medium_airport','large_airport'):continue
    rows.append({'id':code,'name':r['name'],'city':r['municipality'] or 'Florida','lat':float(r['latitude_deg']),'lon':float(r['longitude_deg']),'source':f'https://ourairports.com/airports/{r["ident"]}/'})
# Exclude ambiguous duplicate code records rather than choose an invented location.
rows=[r for r in rows if sum(x['id']==r['id'] for x in rows)==1]
if len(rows)<20:raise SystemExit('Incomplete reference download; existing catalog preserved.')
path=ROOT/'data'/'airports.json';tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(sorted(rows,key=lambda r:r['id']),indent=2));tmp.replace(path)
print(f'Saved {len(rows)} civilian airport reference points. Not verified operational sites.')
