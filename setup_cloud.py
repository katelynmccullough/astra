"""Select the Google Cloud project without copying or storing any token."""
import os, re, sys
from pathlib import Path
if len(sys.argv)!=2 or not re.fullmatch(r'[a-z][a-z0-9-]{4,28}[a-z0-9]',sys.argv[1]):
    raise SystemExit('Usage: python setup_cloud.py PROJECT_ID')
p=Path(__file__).resolve().parent/'.env'
lines=p.read_text().splitlines() if p.exists() else []
lines=[x for x in lines if not x.startswith('ASTRA_VERTEX_PROJECT=')]
lines.append('ASTRA_VERTEX_PROJECT='+sys.argv[1])
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as f:f.write('\n'.join(lines)+'\n')
os.chmod(p,0o600)
print('Google Cloud project selected. Existing API key settings preserved. No API request made.')
