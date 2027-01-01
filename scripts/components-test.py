"""Check single-source layout rendering, route rebasing and non-destructive sync."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from bs4 import BeautifulSoup
from site_common import ROOT, pages, route, read
from site_validation import text
from components import sync_plan, BODY_HEADER, FOOTER, HEADER_START, HEADER_END

all_pages=pages(ROOT)
assert len(all_pages)>=56
assert not sync_plan(ROOT), 'Generated shells must match source components'
def unmanaged(html):
    # Remove the two managed regions only; all other bytes must stay the same.
    m=BODY_HEADER.search(html)
    html=html[:m.end(1)]+html[m.end(2):]
    return FOOTER.sub('',html)

for file in all_pages:
    s=read(file)
    assert HEADER_START in file.read_text() and HEADER_END in file.read_text(),file
    assert len(s.select('nav.navbar'))==1 and len(s.select('footer'))==1,file
    assert not s.select('[data-active-sections],[data-footer-variant]'),file
    for element in s.select('nav.navbar [href],nav.navbar [src],footer [href],footer [src]'):
        raw=element.get('href',element.get('src'))
        if raw.startswith(('mailto:','https:','http:','#')):continue
        assert (file.parent/raw.split('#',1)[0]).exists(),(file,raw)
    active=s.select('.navbar [aria-current="page"]')
    assert len(active)<=1,(file,active)

# Test real changes in templates, not only on synthetic markup. Everything
# outside the managed header/footer must be identical and --check sees drift.
with TemporaryDirectory(prefix='maktronix-components-') as tmp:
    root=Path(tmp)/'site'
    shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('__pycache__','.git','.venv'))
    expected={p:unmanaged(p.read_text()) for p in pages(root)}
    header=root/'components/header.html'
    footer=root/'components/footer.html'
    navigation=root/'components/navigation.html'
    header.write_text(header.read_text().replace('Skip to content','Skip to main content'))
    footer.write_text(footer.read_text().replace('All rights reserved.','All rights reserved. TEST'))
    navigation.write_text(navigation.read_text().replace('>Consulting<','>Consulting TEST<'))
    changes=sync_plan(root)
    assert len(changes)==len(expected)
    for file,data in changes.items():
        updated=data.decode()
        assert unmanaged(updated)==expected[file],file
        s=BeautifulSoup(updated,'html.parser')
        assert text(s.select_one('.skip'))=='Skip to main content'
        assert 'All rights reserved. TEST' in text(s.footer)
        assert 'Consulting TEST' in text(s.select_one('.navbar'))
        file.write_bytes(data)
    assert not sync_plan(root), 'Second synchronization should be idempotent'
    # A page-body edit is not a component change and must survive a sync.
    target=root/'small-business/index.html'
    before=target.read_text()
    target.write_text(before.replace('</h1>',' TEST BODY</h1>',1))
    assert not sync_plan(root)
    assert 'TEST BODY' in target.read_text()
print(f'Shared component acceptance: {len(all_pages)} pages, template propagation, relative paths, active navigation, idempotence and exact preservation of page content.')
