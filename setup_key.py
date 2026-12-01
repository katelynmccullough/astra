from pathlib import Path
from getpass import getpass
import os
p=Path(__file__).resolve().parent/'.env'
key=getpass('Gemini API key (hidden; stored locally only): ').strip()
if not key or any(c.isspace() for c in key):raise SystemExit('No valid key entered.')
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as f:f.write('GEMINI_API_KEY='+key+'\n')
os.chmod(p,0o600)
print('Saved local .env with owner-only permissions. Never commit it.')
