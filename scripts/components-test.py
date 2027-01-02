"""Check single-source layout rendering, route rebasing and non-destructive sync."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import re
from bs4 import BeautifulSoup, Comment
from site_common import ROOT, pages, route, read
from site_validation import text, collapsed, require_one, append_text
from components import sync_plan, BODY_HEADER, FOOTER, HEADER_START_RE, HEADER_END_RE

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
    assert HEADER_START_RE.search(file.read_text()) and HEADER_END_RE.search(file.read_text()),file
    assert len(s.select('nav.navbar'))==1 and len(s.select('footer'))==1,file
    assert not s.select('[data-active-sections],[data-footer-variant]'),file
    for element in s.select('nav.navbar [href],nav.navbar [src],footer [href],footer [src]'):
        raw=element.get('href',element.get('src'))
        if raw.startswith(('mailto:','https:','http:','#')):continue
        assert (file.parent/raw.split('#',1)[0]).exists(),(file,raw)
    for selector, asset in [('nav.navbar .navbar-brand img','logo-tagline-light.svg'),
                            ('footer .navbar-brand img','logo-tagline-dark.svg')]:
        logo=require_one(s,selector)
        assert collapsed(logo.get('alt',''))=='Maktronix',file
        assert (file.parent/logo['src']).resolve()==ROOT/'assets'/asset,(file,asset)
    active=s.select('.navbar [aria-current="page"]')
    assert len(active)<=1,(file,active)

# Test real changes in templates, not only on synthetic markup. Everything
# outside the managed header/footer must be identical and --check sees drift.
with TemporaryDirectory(prefix='maktronix-components-') as tmp:
    root=Path(tmp)/'site'
    shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('__pycache__','.git','.venv'))
    # A CRLF-formatted page must retain all bytes outside managed regions.
    crlf=root/'small-business/index.html'
    crlf.write_bytes(crlf.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
    expected={p:unmanaged(p.read_bytes().decode('utf-8')) for p in pages(root)}
    header=root/'components/header.html'
    footer=root/'components/footer.html'
    navigation=root/'components/navigation.html'
    # Prove the real templates can be reformatted without generating page drift.
    for template_file, pattern, replacement in [
        (header,r'Skip\s+to\s+content','Skip\t to\n content'),
        (footer,r'All\s+rights\s+reserved\.','All\t rights\n reserved.'),
        (navigation,r'>\s*Consulting\s*<','>\n Consulting\t <'),
    ]:
        source=template_file.read_text(encoding='utf-8')
        # Only rewrite controlled visible fixture text, not arbitrary HTML/CSS.
        variant,count=re.subn(pattern,replacement,source)
        assert count==1,(template_file,count)
        template_file.write_text(variant,encoding='utf-8')
    formatted_header=read(header)
    markers=formatted_header.find_all(string=lambda v:isinstance(v,Comment) and v.strip()=='include:navigation')
    assert len(markers)==1
    markers[0].replace_with(Comment('\n include:navigation\t '))
    header.write_text(str(formatted_header),encoding='utf-8')
    assert not sync_plan(root), 'Formatting-only template edits must not generate pages'
    h=read(header)
    skip=require_one(h,'a.skip')
    assert text(skip)=='Skip to content'
    skip.clear()
    skip.append('Skip to main content')
    header.write_text(str(h),encoding='utf-8')
    f=read(footer)
    copyright=require_one(f,'.footer-bottom small')
    assert text(copyright).endswith('All rights reserved.')
    append_text(copyright,' TEST')
    footer.write_text(str(f),encoding='utf-8')
    n=read(navigation)
    links=[a for a in n.select('.navbar-nav > li > a') if text(a)=='Consulting']
    assert len(links)==1
    append_text(links[0],' TEST')
    navigation.write_text(str(n),encoding='utf-8')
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
    before=target.read_bytes().decode('utf-8')
    assert len(read(target).select('main h1'))==1
    changed,count=re.subn(r'</h1\s*>',' TEST BODY</h1>',before,flags=re.I)
    assert count==1
    target.write_bytes(changed.encode('utf-8'))
    assert not sync_plan(root)
    assert 'TEST BODY' in target.read_text()
print(f'Shared component acceptance: {len(all_pages)} pages, template propagation, relative paths, active navigation, idempotence and exact preservation of page content.')
