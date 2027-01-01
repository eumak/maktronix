import sys,json,re,xml.etree.ElementTree as ET
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import unquote
from site_common import ROOT, pages
from site_validation import text, collapsed
root=ROOT; prod=True; base='https://www.maktronix.ca/'; urls=set(); titles=set(); descriptions=set(); errors=[]
def check(ok,msg):
 if not ok:errors.append(msg)
for f in pages(root):
 s=BeautifulSoup(f.read_text(),'html.parser'); p=f.parent.relative_to(root).as_posix(); u=base+('' if p=='.' else p+'/'); robots=s.select_one('meta[name=robots]')['content']; check(s.select_one('link[rel=canonical]')['href']==u,f'{p}: canonical');check(len(s.select('h1'))==1 and len(s.select('main'))==1 and s.html.get('lang'),f'{p}: landmarks');check(text(s.title) not in titles,f'{p}: duplicate title');titles.add(text(s.title));d=collapsed(s.select_one('meta[name=description]')['content']);check(bool(d) and d not in descriptions,f'{p}: description');descriptions.add(d);check(('noindex' in robots)==(not prod or p=='thank-you'),f'{p}: robots');
 if p!='thank-you':urls.add(u)
 icon=s.select_one('link[rel=icon]');check(bool(icon and icon.get('href','').endswith('favicon.png') and icon.get('type')=='image/png'),f'{p}: favicon MIME')
 ids=[x['id'] for x in s.select('[id]')];check(len(ids)==len(set(ids)),f'{p}: duplicate IDs')
 for x in s.select('input:not([type=hidden]),select,textarea'):check(bool(x.get('aria-label') or s.select_one('label[for="'+x.get('id','')+'"]') or x.find_parent('label')),f'{p}: unlabeled input {x.get("id")}')
 for x in s.select('img'):check(x.has_attr('alt'),f'{p}: image alt')
 for x in s.select('script[src],link[href],a[href],img[src]'):
  h=x.get('src',x.get('href','')); path,_,frag=h.partition('#');path=path.split('?')[0];
  if re.match(r'^[a-z]+:',h):continue
  target=(f.parent/unquote(path)).resolve() if path else f.resolve();check(target.exists(),f'{p}: missing {h}')
  if frag and target.exists():
   if target.is_dir():target=target/'index.html'
   if target.suffix=='.html' and target.exists():check(bool(BeautifulSoup(target.read_text(),'html.parser').find(id=frag)),f'{p}: missing anchor {h}')
 check(bool(s.select_one('script[src$="analytics.js"]'))==prod,f'{p}: analytics mode');check(bool(s.select_one('script[src$="local-preview.js"]')),f'{p}: local preview support')
 for x in s.select('script[type="application/ld+json"]'):json.loads(x.string)
actual={x.text for x in ET.parse(root/('sitemap.xml' if prod else 'sitemap.production.xml')).findall('.//{*}loc')};check(actual==urls,'sitemap mismatch');ET.parse(root/'rss.xml');check((root/'CNAME').exists()==prod,'CNAME mode');check(('Disallow: /' in (root/'robots.txt').read_text())!=prod,'robots mode')
if errors:print('\n'.join(errors));sys.exit(1)
print(f'Acceptance passed: {len(titles)} pages, {len(urls)} sitemap entries, production={prod}')
