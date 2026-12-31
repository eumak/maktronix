"""Static growth-edition acceptance in deployment-ready mode."""
from pathlib import Path
from urllib.parse import urlsplit
import sys,json,xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from site_common import ROOT, pages
root=ROOT; prod=True
base='https://www.maktronix.ca/'
services=['website-design','ecommerce','online-booking','automation','custom-software','website-maintenance','website-redesign']
paths=['small-business','portfolio','connect']+['small-business/'+s for s in services]
sitemap={x.text for x in ET.parse(root/('sitemap.xml' if prod else 'sitemap.production.xml')).findall('.//{*}loc')}
def soup(path):return BeautifulSoup((root/path/'index.html').read_text(),'html.parser')
for path in paths:
 s=soup(path)
 assert s.select_one('link[rel=canonical]')['href']==base+path+'/'
 assert base+path+'/' in sitemap,(path,'sitemap')
 assert len(s.select('h1'))==1 and 'sb-page' in s.body['class']
 assert 'Brantford' in s.select_one('meta[name=description]')['content'] or 'Ontario' in s.select_one('meta[name=description]')['content']
 assert any(x.get('aria-current') for x in s.select('.navbar-nav > li > a') if x.get_text(strip=True)=='Small business')
 assert s.select_one('.navbar-brand img')['alt']=='Maktronix'
 assert bool(s.select_one('script[src$="analytics.js"]'))==prod
 graph=json.loads(s.select_one('script[type="application/ld+json"]').string)['@graph']
 assert any(x['@type']=='BreadcrumbList' for x in graph)
 if path.startswith('small-business/'):
  assert 'Provisional pricing' in s.main.get_text() and 'not a binding quote' in s.main.get_text()
  assert any(x['@type']=='Service' and len(x['areaServed'])==5 for x in graph)
home=soup('small-business')
for slug in services:
 target='small-business/'+slug
 assert any((root/'small-business'/urlsplit(a['href']).path).resolve() in {(root/target).resolve(),(root/target/'index.html').resolve()} for a in home.main.select('a[href]')), slug
for name in ['SEO & online visibility','Business email & domain setup','Digital business consulting']:
 assert name in home.main.get_text()
card=soup('connect');assert 'Taka Chidoda' in card.main.get_text()
assert card.select_one('a[href="tel:+16477745740"]')
assert card.select_one('a[href="mailto:info@maktronix.ca"]')
vc=card.select_one('a[download][data-conversion="vcard_download"]')
assert vc and (root/'connect'/vc['href']).is_file()
raw=(root/'connect'/vc['href']).read_bytes()
assert raw.endswith(b'END:VCARD\r\n') and b'\n' not in raw.replace(b'\r\n',b'')
for field in ['VERSION:3.0','FN:Taka Chidoda','ORG:Maktronix','TITLE:Founder & Technology Consultant','TEL;TYPE=WORK,VOICE:+16477745740','EMAIL;TYPE=WORK,INTERNET:info@maktronix.ca','ADR;TYPE=WORK:;;;Brantford;Ontario;;Canada','URL:https://www.maktronix.ca/']:
 assert field.encode() in raw,field
portfolio=soup('portfolio')
assert len(portfolio.select('.sb-tag'))==4 and all('Demonstration concept' in x.get_text() for x in portfolio.select('.sb-tag'))
assert 'not commissioned client work' in portfolio.main.get_text()
opts=[x.get_text(strip=True) for x in soup('contact').select('#inquiry option')]
assert all(x in opts for x in ['ERP','Sentinel','RegTech','Consulting','Small business website or redesign'])
assert bool(soup('contact').select_one('form[action="https://formsubmit.co/info@maktronix.ca"]'))==prod
for f in pages(root):
 s=BeautifulSoup(f.read_text(),'html.parser')
 for name in ['Small business','Portfolio','Digital business card']:
  assert any(a.get_text(strip=True)==name for a in s.footer.select('a')), (f,name)
css=(root/'assets/site.css').read_text()
for color in ['#17212B','#E87932','#64748B','#FFFFFF']:assert color in css
manifest=json.loads(Path('scripts/v7-routes.json').read_text())
actual={(f.parent.relative_to(root).as_posix() if f.parent!=root else '') for f in pages(root)}
assert set(manifest)<=actual,sorted(set(manifest)-actual)
print(f'V8 acceptance passed: {len(paths)} new routes; {len(manifest)} baseline routes preserved; consent-gated analytics, local SEO, contact and vCard; production={prod}')
