"""Synchronize shared source components directly into the static website root."""
import argparse
from pathlib import Path
from site_common import ROOT,pages
from components import sync_plan

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check',action='store_true',help='Validate only; never rewrite')
parser.add_argument('--root',type=Path,default=ROOT)
args=parser.parse_args()
root=args.root.resolve()
changes=sync_plan(root)
if args.check and changes:
    print('Shared components are stale. Run python3 scripts/sync-components.py')
    for file in changes:print(file.relative_to(root))
    raise SystemExit(1)
if not args.check:
    for file,data in changes.items():
        temp=file.with_suffix('.html.tmp')
        temp.write_bytes(data)
        temp.replace(file)
print(f'Shared components: {len(pages(root))} pages; {len(changes)} updated; check={args.check}')
