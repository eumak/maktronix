"""Static growth-edition acceptance in deployment-ready mode."""
from pathlib import Path
from urllib.parse import urlsplit
import sys,json,xml.etree.ElementTree as ET
from uuid import UUID
from bs4 import BeautifulSoup
from site_common import ROOT, pages
from site_validation import text, Stylesheet, has_legacy_css_namespace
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
 assert len(s.select('h1'))==1
 assert not s.select('[class*="sb-"]')
 assert s.select_one('main .product')
 if path!='connect': assert s.select_one('main .hero .eyebrow')
 assert 'Brantford' in s.select_one('meta[name=description]')['content'] or 'Ontario' in s.select_one('meta[name=description]')['content']
 assert any(x.get('aria-current') for x in s.select('.navbar-nav > li > a') if text(x)=='Small business')
 assert s.select_one('.navbar-brand img')['alt']=='Maktronix'
 assert bool(s.select_one('script[src$="analytics.js"]'))==prod
 graph=json.loads(s.select_one('script[type="application/ld+json"]').string)['@graph']
 assert any(x['@type']=='BreadcrumbList' for x in graph)
 if path.startswith('small-business/'):
  assert 'Provisional pricing' in text(s.main) and 'not a binding quote' in text(s.main)
  assert any(x['@type']=='Service' and len(x['areaServed'])==5 for x in graph)
home=soup('small-business')
for slug in services:
 target='small-business/'+slug
 assert any((root/'small-business'/urlsplit(a['href']).path).resolve() in {(root/target).resolve(),(root/target/'index.html').resolve()} for a in home.main.select('a[href]')), slug
for name in ['SEO & online visibility','Business email & domain setup','Digital business consulting']:
 assert name in text(home.main)
card=soup('connect');assert 'Taka Chidoda' in text(card.main)
assert card.select_one('a[href="tel:+16477745740"]')
assert card.select_one('a[href="mailto:info@maktronix.ca"]')
vc=card.select_one('a[download][data-conversion="vcard_download"]')
assert vc and (root/'connect'/vc['href']).is_file()
raw=(root/'connect'/vc['href']).read_bytes()
assert raw.endswith(b'END:VCARD\r\n') and b'\n' not in raw.replace(b'\r\n',b'')
for field in ['VERSION:3.0','FN:Taka Chidoda','ORG:Maktronix','TITLE:Founder & Technology Consultant','TEL;TYPE=WORK,VOICE:+16477745740','EMAIL;TYPE=WORK,INTERNET:info@maktronix.ca','ADR;TYPE=WORK:;;;Brantford;Ontario;;Canada','URL:https://www.maktronix.ca/']:
 assert field.encode() in raw.split(b'\r\n'),field
portfolio=soup('portfolio')
assert len(portfolio.select('[data-demo-concept]'))==4 and all('Demonstration concept' in text(x) for x in portfolio.select('[data-demo-concept]'))
assert 'not commissioned client work' in text(portfolio.main)
opts=[text(x) for x in soup('contact').select('#inquiry option')]
assert all(x in opts for x in ['ERP','Sentinel','RegTech','Consulting','Small business website or redesign'])
contact_form=soup('contact').select_one('form#contact-form[action="https://api.web3forms.com/submit"]')
assert bool(contact_form)==prod
if prod:
 assert contact_form.get('method','').upper()=='POST'
 assert str(UUID(contact_form.select_one('input[name="access_key"][type="hidden"]')['value']))
 assert contact_form.select_one('input[name="subject"][type="hidden"]')['value']=='New Maktronix Contact Form Submission'
 assert contact_form.select_one('input[name="from_name"][type="hidden"]')['value']=='Maktronix Website'
 assert contact_form.select_one('input[name="redirect"][type="hidden"]')['value']==base+'thank-you/'
 assert contact_form.select_one('input[name="botcheck"][type="checkbox"][hidden]')
 assert not contact_form.select('input[name="_subject"], input[name="_captcha"], input[name="_next"]')
 contact_copy=text(soup('contact').main)
 privacy_copy=text(soup('privacy').main)
 assert 'used to respond to your inquiry' in contact_copy
 assert 'respond to your inquiry' in privacy_copy
 assert all(provider not in copy.lower() for copy in (contact_copy,privacy_copy) for provider in ('web3forms','formsubmit'))
for f in pages(root):
 s=BeautifulSoup(f.read_text(),'html.parser')
 for name in ['Small business','Portfolio','Digital business card']:
  assert any(text(a)==name for a in s.footer.select('a')), (f,name)
css=(root/'assets/site.css').read_text()
theme=Stylesheet(css).properties(':root')
for key,value in {'--mk-navy':'#071b33','--mk-blue':'#0065dc','--mk-cyan':'#00d4f5','--mk-orange':'#f58220'}.items():
 assert theme.get(key)==value,(key,theme.get(key))
assert not has_legacy_css_namespace(css)
for f in pages(root):
 s=BeautifulSoup(f.read_text(),'html.parser')
 assert not s.select('.breadcrumb, .sb-breadcrumb'), f
 assert not any('breadcrumb' in n.get('aria-label','').lower() for n in s.select('nav')), f
print('Shared Maktronix theme and absence of visible breadcrumbs verified across all pages')
manifest=json.loads(Path('scripts/v7-routes.json').read_text())
actual={(f.parent.relative_to(root).as_posix() if f.parent!=root else '') for f in pages(root)}
assert set(manifest)<=actual,sorted(set(manifest)-actual)
print(f'V8 acceptance passed: {len(paths)} new routes; {len(manifest)} baseline routes preserved; consent-gated analytics, local SEO, contact and vCard; production={prod}')
