"""Exercise article add/update/draft lifecycle without touching the release."""
from pathlib import Path
import shutil, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from site_common import ROOT, BASE, pages
from site_validation import text, require_one
import re
def run(root,*args,ok=True):
    p=subprocess.run([sys.executable,str(ROOT/'scripts/publish.py'),'--root',str(root),*args],
                     text=True,capture_output=True)
    assert (p.returncode==0)==ok,p.stdout+p.stderr
    return p
def entries(root,name):
    x=ET.parse(root/name)
    return {e.text for e in x.findall('.//{*}loc')} if name=='sitemap.xml' else {e.text for e in x.findall('./channel/item/link')}
with tempfile.TemporaryDirectory(prefix='maktronix-publish-test-') as tmp:
    root=Path(tmp)/'site'
    shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('.git','.github','__pycache__','.venv'))
    baseline=len(pages(root)); assert baseline>=56
    home=root/'small-business/index.html'; original=home.read_bytes()
    source=root/'articles/acceptance-fixture.md'
    url=BASE+'insights/enterprise-automation/acceptance-fixture/'
    dest=root/'insights/enterprise-automation/acceptance-fixture/index.html'
    md="""---
title: Synthetic acceptance fixture
description: Synthetic publisher validation only.
slug: acceptance-fixture
category: enterprise-automation
date: '2026-12-31'
author: Maktronix
draft: false
---
## Original text
This test article is never released.
"""
    source.write_text(md)
    run(root,'--check',ok=False)
    run(root);run(root,'--check');assert len(pages(root))==baseline+1
    assert all(url in entries(root,name) for name in ['sitemap.xml','rss.xml'])
    generated=BeautifulSoup(dest.read_text(),'html.parser')
    assert generated.select_one('footer [data-copyright-year]')
    assert generated.select_one('footer script[src="../../../assets/site.js"]')
    assert generated.select_one('.navbar .is-current[href="../../"]')
    hub=BeautifulSoup((root/'insights/index.html').read_text(),'html.parser')
    assert 'Synthetic acceptance fixture' in text(hub)
    fixture=next(c for c in hub.select('.product') if 'Synthetic acceptance fixture' in text(c))
    assert not fixture.select_one('.symbol, .card-heading') and not fixture.get('data-card-interactive'), 'New article cards must remain quiet and icon-free'
    assert home.read_bytes()==original
    original_page=dest.read_bytes()
    assert text(require_one(generated,'.article-body > h2'))=='Original text'
    formatted,count=re.subn(rb'Original[ \t\r\n\f]+text',b'Original\n    text',original_page)
    assert count==1 and formatted!=original_page
    dest.write_bytes(formatted)
    run(root,'--check');run(root)
    assert dest.read_bytes()==formatted, 'Formatting-only publisher run must not rewrite a page'
    dest.write_bytes(formatted.replace(b'Original\n    text',b'Edited outside Markdown'))
    run(root,'--check',ok=False)
    assert text(require_one(BeautifulSoup(dest.read_text(),'html.parser'),'.article-body > h2'))=='Edited outside Markdown', '--check must not rewrite'
    dest.write_bytes(formatted)
    revised=md.replace('Original text','Updated text').replace("date: '2026-12-31'", "date: '2026-12-30'\nupdated: '2026-12-31'")
    source.write_text(revised)
    run(root);assert text(require_one(BeautifulSoup(dest.read_text(),'html.parser'),'.article-body > h2'))=='Updated text'
    revision=BeautifulSoup(dest.read_text(),'html.parser')
    import json
    article=json.loads(revision.select_one('script[type="application/ld+json"]').string)
    assert article['datePublished']=='2026-12-30' and article['dateModified']=='2026-12-31'
    assert [t['datetime'] for t in revision.select('.article-body time')]==['2026-12-30','2026-12-31']
    sitemap=ET.parse(root/'sitemap.xml')
    entry=next(e for e in sitemap.findall('.//{*}url') if e.find('{*}loc').text==url)
    assert entry.find('{*}lastmod').text=='2026-12-31'
    feed=ET.parse(root/'rss.xml')
    item=next(e for e in feed.findall('./channel/item') if e.find('link').text==url)
    assert '30 Dec 2026' in item.find('pubDate').text
    run(root,'--check')
    source.write_text(revised.replace("updated: '2026-12-31'","updated: '2026-12-29'"))
    run(root,'--check',ok=False)
    source.write_text(md.replace('draft: false','draft: true'))
    run(root);run(root,'--check');assert not dest.exists() and len(pages(root))==baseline
    assert all(url not in entries(root,name) for name in ['sitemap.xml','rss.xml'])
    # An unmarked manually maintained file must never be overwritten or deleted.
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text('<html><head><meta name="robots" content="noindex"></head><body>Manual content</body></html>')
    run(root);assert dest.exists() and 'Manual content' in text(BeautifulSoup(dest.read_text(),'html.parser'))
    source.write_text(md);p=run(root,ok=False)
    assert 'Refusing to replace manually maintained page' in p.stderr
print('Markdown publishing: add, refresh, draft/remove, sitemap, RSS, idempotence and manual-page protection passed')
