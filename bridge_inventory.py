"""Public 2024 FHWA bridge identity/location reference only.
No inspection scores, structural details, or operational guidance are ingested.
"""
import re
import urllib.request
from threading import Lock

SOURCE='https://www.fhwa.dot.gov/bridge/nbi/2024/FL24.txt'
SOURCE_PAGE='https://www.fhwa.dot.gov/bridge/nbi/ascii2024.cfm'

def normalize(value):
    return re.sub(r'\s+', '', str(value)).upper()

def dms(value, degree_digits):
    value=value.strip()
    if len(value)!=degree_digits+6 or not value.isdigit():raise ValueError('Invalid DMS')
    deg=int(value[:degree_digits]); minutes=int(value[degree_digits:degree_digits+2]); seconds=int(value[degree_digits+2:])/100
    if minutes>=60 or seconds>=60:raise ValueError('Invalid DMS')
    return deg+minutes/60+seconds/3600

def parse_inventory(text):
    rows={}; ambiguous=set()
    for line in text.splitlines():
        if len(line)<146 or line[:2]!='12':continue
        code=normalize(line[3:18])
        if not code:continue
        try:lat,lon=dms(line[129:137],2),-dms(line[137:146],3)
        except ValueError:continue
        if not 24.3<=lat<=31.1 or not -87.8<=lon<=-79.8:continue
        point={'lat':lat,'lon':lon,'inventory_id':code,'inventory_source':SOURCE_PAGE}
        if code in rows and rows[code]!=point:ambiguous.add(code)
        rows[code]=point
    return {k:v for k,v in rows.items() if k not in ambiguous}

class BridgeInventory:
    def __init__(self):self.rows=None;self.lock=Lock()
    def lookup(self,code):
        with self.lock:
            if self.rows is None:
                try:
                    with urllib.request.urlopen(SOURCE,timeout=15) as response:data=response.read(12_000_001)
                    self.rows=parse_inventory(data.decode('ascii',errors='replace')) if len(data)<=12_000_000 else {}
                except (OSError,ValueError):self.rows={}
            return self.rows.get(normalize(code))
