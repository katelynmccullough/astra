"""Download public source data once; no Gemini or cloud credits are used.
Existing valid snapshots survive a failed download. Run on the developer's Mac.
"""
import argparse, hashlib, io, json, urllib.request, urllib.parse, zipfile
from pathlib import Path
from datetime import datetime, timezone
import v4_data as d
from bridge_inventory import SOURCE as BRIDGE_URL
ROOT=Path(__file__).resolve().parent

def fetch(url,limit=25_000_000):
    req=urllib.request.Request(url,headers={'User-Agent':'ASTRA academic research data importer/4.0'})
    with urllib.request.urlopen(req,timeout=60) as r:raw=r.read(limit+1)
    if len(raw)>limit:raise ValueError('Source exceeded bounded download size')
    return raw

def arcgis(layer,fields,where='1=1'):
    params={'where':where,'outFields':fields,'returnGeometry':'true','outSR':'4326','f':'json','orderByFields':'OBJECTID','resultRecordCount':'2000'}
    all_rows=[];chunks=[]
    for offset in range(0,10000,2000):
        raw=fetch(layer+'/query?'+urllib.parse.urlencode({**params,'resultOffset':offset}));chunks.append(raw);obj=json.loads(raw)
        if obj.get('error') or 'features' not in obj:raise ValueError('ArcGIS returned an error or non-feature response')
        sr=obj.get('spatialReference',{});wkid=sr.get('latestWkid',sr.get('wkid'))
        if wkid not in (4326,None):raise ValueError('Expected WGS84 coordinates')
        all_rows.extend(obj['features'])
        if not obj.get('exceededTransferLimit'):return {'features':all_rows},b'\n'.join(chunks)
    raise ValueError('Pagination exceeded importer cap')

def wind_rows(raw):
    import shapefile
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();shp=next(n for n in names if n.lower().endswith('windswath.shp'));stem=shp[:-4]
        if any(z.getinfo(stem+ext).file_size>20_000_000 for ext in ('.shp','.dbf')):raise ValueError('Oversized shapefile')
        with shapefile.Reader(shp=io.BytesIO(z.read(stem+'.shp')),dbf=io.BytesIO(z.read(stem+'.dbf'))) as reader:
            rows=[]
            for sr in reader.iterShapeRecords():
                a={k.upper():v for k,v in sr.record.as_dict().items()};kt=int(a.get('RADII',0))
                if kt not in (34,50,64):continue
                geom=sr.shape.__geo_interface__
                if geom.get('type') not in ('Polygon','MultiPolygon'):continue
                if not all(-180<=x<=180 and -90<=y<=90 for x,y in sr.shape.points):raise ValueError('Unexpected projection')
                rows.append({'knots':kt,'geometry':geom})
    if not rows:raise ValueError('No supported wind swath polygons in archive')
    return rows

def write(key,records,raw,source):
    if not records:raise ValueError('No valid records; prior snapshot retained')
    path=ROOT/'data'/d.FILES[key];temp=path.with_suffix('.tmp');temp.write_text(json.dumps({'version':1,'source':source,'retrieved':datetime.now(timezone.utc).isoformat(),'sha256':hashlib.sha256(raw).hexdigest(),'records':records},separators=(',',':')));temp.replace(path)
    print(f'{key}: {len(records)} records saved to {path.name}',flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--only',choices=list(d.FILES));p.add_argument('--bridge-file',type=Path);p.add_argument('--wind-zip',type=Path);args=p.parse_args()
    counties=json.loads((ROOT/'data/florida.json').read_text());failed=[]
    for key in ([args.only] if args.only else d.FILES):
        try:
            if key=='bridges':
                raw=args.bridge_file.read_bytes() if args.bridge_file else fetch(BRIDGE_URL);rows=d.bridge_rows(raw.decode('ascii',errors='replace'),counties);source=d.SOURCE_PAGE
                if len(rows)<100:raise ValueError('Bridge data unexpectedly small; check FHWA file format')
            elif key=='hospitals':
                obj,raw=arcgis(d.HOSPITAL_SOURCE,'OBJECTID,NAME,COUNTY,FLAG,OPERATING,UPDATE_DAY');rows=d.hospital_rows(obj);source=d.HOSPITAL_SOURCE
                if len(rows)<50:raise ValueError('Hospital data unexpectedly small')
            elif key=='wind':
                raw=args.wind_zip.read_bytes() if args.wind_zip else fetch(d.WIND_ZIP);rows=wind_rows(raw);source=d.WIND_SOURCE
            else:
                obj,raw=arcgis(d.FLOOD_SOURCE,'OBJECTID',"EVENT_NAME = '2024 Oct Hurricane Milton'");rows=d.flood_rows(obj);source=d.FLOOD_SOURCE
            write(key,rows,raw,source)
        except Exception as exc:failed.append(key);print(f'{key}: unavailable ({type(exc).__name__}: {exc}); existing snapshot retained if present.',flush=True)
    print('Restart ASTRA to load public snapshots. Missing layers are explicitly labeled. No Gemini requests were made.')
    return 1 if failed else 0
if __name__=='__main__':raise SystemExit(main())
