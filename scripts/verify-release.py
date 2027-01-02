"""Validate the already complete static root. Never builds or rewrites pages."""
import subprocess,sys
from pathlib import Path
if not __debug__:
    raise SystemExit("Release verification requires assertions; remove -O/PYTHONOPTIMIZE.")
root=Path(__file__).resolve().parents[1]
def run(*args):subprocess.run(args,cwd=root,check=True)
run(sys.executable,'scripts/sync-components.py','--check')
run(sys.executable,'scripts/publish.py','--check')
for script in ['formatting-test.py','acceptance.py','navigation-test.py','v8-test.py','card-icons-test.py','home-hero-test.py','footer-test.py','components-test.py','publishing-test.py','http-test.py']:
 run(sys.executable,'scripts/'+script)
for script in ['tools-test.js','spendiq-test.js','card-analytics-test.js','preview-test.js','site-clock-test.js']:
 run('node','scripts/'+script)
print('Flat V8 release passed; no build or output directory required.')
