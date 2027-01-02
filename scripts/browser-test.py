"""Isolated, real-Chromium release gate. No live submissions or GA4 hits."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, parse_qs
import json
import os
from site_common import ROOT, pages, route as page_route
r=ROOT
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(r)))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
routes=['/'+page_route(f) for f in pages(r)]
results={}; bad=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('MAKTRONIX_CHROMIUM_EXECUTABLE') or None,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for width,height in [(1440,900),(390,844)]:
  ctx=browser.new_context(viewport={'width':width,'height':height},accept_downloads=True,service_workers='block')
  page=ctx.new_page()
  errors=[]; failed=[]
  ctx.route('**/*', lambda req: req.continue_() if req.request.url.startswith(base+'/') else req.abort())
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('response',lambda response: failed.append((response.url,response.status)) if response.status>=400 else None)
  for route in routes:
   errors.clear();failed.clear()
   resp=page.goto(base+route,wait_until='load')
   assert resp.status==200,(route,resp.status)
   assert page.locator('h1').count()==1,route
   assert page.locator('footer [data-copyright-year]').count()==1,route
   data=page.evaluate('''() => ({width:document.documentElement.scrollWidth, viewport:document.documentElement.clientWidth, h1:document.querySelector('h1').textContent.trim()})''')
   if data['width']>data['viewport']+2:bad.append((width,route,'horizontal overflow',data))
   if errors or failed:bad.append((width,route,'errors',list(errors),list(failed)))
  # Check nav interaction, consent panel and contact guard
  page.goto(base+'/?preview-consent=1')
  if width == 390:
    toggler = page.locator('.navbar-toggler')

    # Open and wait for the Bootstrap transition.
    toggler.click()
    page.locator('#nav.show').wait_for(state='visible')

    # Close and wait for the transition to finish.
    toggler.click()
    page.locator('#nav').wait_for(state='hidden')

    assert toggler.get_attribute('aria-expanded') == 'false'
  assert page.locator('#analytics-preferences').is_visible()
  page.get_by_role('button',name='Decline',exact=True).click()
  assert not page.locator('#analytics-preferences').is_visible()
  page.get_by_role('button',name='Analytics settings').click()
  assert page.locator('#analytics-preferences').is_visible()
  page.get_by_role('button',name='Allow analytics').click()
  assert page.evaluate("localStorage.getItem('maktronix-analytics')") is None
  page.goto(base+'/contact/')
  assert page.get_by_role('button',name='Sending disabled in preview').is_disabled()
  page.goto(base+'/connect/')
  with page.expect_download() as download:
   page.locator('a[download]').click()
  assert download.value.suggested_filename=='taka-chidoda.vcf'
  print(f'{width}px: {len(routes)} pages rendered; navigation, preview consent, form guard and vCard passed',flush=True)
  ctx.close()
 # Serve the exact archive on an intercepted production origin, never contact live GA4 or Web3Forms.
 ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
 requests=[]; submitted=[]
 def serve(route):
  u=urlparse(route.request.url)
  if u.hostname=='www.maktronix.ca':
   p=(r/u.path.lstrip('/')).resolve()
   if p.is_dir():p=p/'index.html'
   if p.exists() and p.is_file():route.fulfill(path=str(p))
   else:route.fulfill(status=404,body='not found')
  elif u.hostname=='api.web3forms.com' and u.path=='/submit' and route.request.method=='POST':
   submitted.append(parse_qs(route.request.post_data or ''))
   target=submitted[-1].get('redirect',[])
   if target==['https://www.maktronix.ca/thank-you/']:
    # A fulfilled HTTP redirect may bypass Playwright routing on the redirected
    # request (and attempt a live network request). Use an isolated document
    # navigation instead, after validating the submitted redirect value.
    route.fulfill(status=200,content_type='text/html',
                  body='<meta http-equiv="refresh" content="0;url=https://www.maktronix.ca/thank-you/">')
   else:
    route.fulfill(status=400,body='Mock rejected invalid redirect')
  elif u.hostname=='www.googletagmanager.com':
   requests.append(route.request.url);route.fulfill(content_type='application/javascript',body='// intercepted analytics loader; no external request')
  else:
   requests.append(route.request.url);route.abort()
 ctx.route('**/*',serve)
 page=ctx.new_page()
 url='https://www.maktronix.ca/connect/?utm_source=business_card&utm_medium=print&utm_campaign=small_business&utm_content=contact_qr&private=ignored'
 page.goto(url)
 assert not requests and page.evaluate('typeof window.gtag')=='undefined'
 page.get_by_role('button',name='Decline',exact=True).click();assert not requests
 page.reload();assert not page.locator('#analytics-preferences').is_visible()
 page.get_by_role('button',name='Analytics settings').click();page.get_by_role('button',name='Allow analytics').click()
 page.wait_for_function("document.querySelector('script[src*=googletagmanager]') !== null")
 page.wait_for_timeout(300)
 assert len(requests)==1 and 'G-NXSVWPJDH9' in requests[0],requests
 calls=page.evaluate('Array.from(dataLayer, x=>Array.from(x))')
 config=next(c[2] for c in calls if c[0]=='config')
 assert config['campaign_source']=='business_card' and 'private' not in config['page_location']
 assert any(c[1]=='business_card_landing' for c in calls)
 page.goto('https://www.maktronix.ca/erp/')
 assert not page.locator('#analytics-preferences').is_visible()
 assert page.evaluate("localStorage.getItem('maktronix-analytics')")=='yes'
 page.get_by_role('button',name='Analytics settings').click();page.get_by_role('button',name='Decline',exact=True).click()
 assert page.evaluate("window['ga-disable-G-NXSVWPJDH9']") is True
 # Submit the actual form against an intercepted endpoint; nothing leaves the browser.
 page.goto('https://www.maktronix.ca/contact/')
 assert page.get_by_role('button',name='Send inquiry').is_enabled()
 access_key=page.locator('#contact-form input[name="access_key"]').get_attribute('value')
 assert access_key
 page.get_by_role('button',name='Analytics settings').click();page.get_by_role('button',name='Allow analytics').click()
 page.locator('#name').fill('Release QA')
 page.locator('#email').fill('qa@example.com')
 page.locator('#inquiry').select_option(label='General inquiry')
 page.locator('#message').fill('Isolated browser test; never sent')
 with page.expect_navigation():
  page.get_by_role('button',name='Send inquiry').click()
 page.wait_for_url('https://www.maktronix.ca/thank-you/',wait_until='load')
 assert page.url=='https://www.maktronix.ca/thank-you/'
 assert len(submitted)==1 and submitted[0]['email']==['qa@example.com']
 assert submitted[0]['redirect']==['https://www.maktronix.ca/thank-you/']
 assert submitted[0]['access_key']==[access_key]
 assert submitted[0]['subject']==['New Maktronix Contact Form Submission']
 assert submitted[0]['from_name']==['Maktronix Website']
 assert submitted[0]['inquiry_type']==['General inquiry']
 assert submitted[0]['name']==['Release QA']
 assert submitted[0]['message']==['Isolated browser test; never sent']
 assert 'botcheck' not in submitted[0]
 assert not {'_subject','_captcha','_next'}.intersection(submitted[0])
 assert page.evaluate("Array.from(dataLayer,x=>Array.from(x)).some(x=>x[1]==='generate_lead')")
 page.reload()
 assert not page.evaluate("Array.from(dataLayer,x=>Array.from(x)).some(x=>x[1]==='generate_lead')")
 # Validate marketing attribution in the browser, not only the Node harness.
 page.goto('https://www.maktronix.ca/small-business/?utm_source=linkedin&utm_medium=organic_social&utm_campaign=maktronix_launch&utm_content=post&secret=private',referer='https://www.linkedin.com/feed/?private=1')
 config=next(c[2] for c in page.evaluate('Array.from(dataLayer,x=>Array.from(x))') if c[0]=='config')
 assert config['campaign_source']=='linkedin' and config['page_referrer']=='https://www.linkedin.com/'
 assert 'secret' not in config['page_location']
 print('Intercepted production origin: opt-in, decline, persistence, withdrawal, QR attribution, one-time lead event passed; NO external requests sent.',flush=True)
 browser.close()
print('Rendering findings:',json.dumps(bad,indent=2))
server.shutdown()
assert not bad, 'Rendering or JavaScript failures: '+json.dumps(bad)
