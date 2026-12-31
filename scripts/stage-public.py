"""Optional GitHub Pages artifact staging; not required for branch-root hosting."""
from pathlib import Path
import argparse,shutil
from site_common import ROOT,pages
p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);args=p.parse_args()
dest=args.destination.resolve()
if dest.exists() or dest==ROOT or ROOT in dest.parents:
    raise SystemExit('Destination must be a new directory outside the website root.')
dest.mkdir(parents=True)
for name in ['index.html','CNAME','.nojekyll','robots.txt','sitemap.xml','rss.xml']:
    shutil.copy2(ROOT/name,dest/name)
dirs={'assets'}|{f.relative_to(ROOT).parts[0] for f in pages(ROOT) if f.parent!=ROOT}
for name in sorted(dirs):
    shutil.copytree(ROOT/name,dest/name,ignore=shutil.ignore_patterns('.DS_Store','__pycache__'))
print(f'Staged {len(pages(dest))} public pages in temporary artifact directory')
