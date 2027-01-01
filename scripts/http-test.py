"""Smoke-test the static root with an ordinary local HTTP server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen, build_opener, ProxyHandler
from site_common import ROOT,pages,route
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT))) as server:
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    opener=build_opener(ProxyHandler({}))
    base=f'http://127.0.0.1:{server.server_port}/'; count=0
    try:
        for f in pages(ROOT):
            with opener.open(base+route(f),timeout=5) as r:
                assert r.status==200 and b'<html' in r.read().lower();count+=1
        query='?utm_source=business_card&utm_medium=print&utm_campaign=small_business&utm_content='
        for p in ['connect/'+query+'contact_qr','small-business/'+query+'services_qr','assets/site.css','assets/tools.js','assets/spendiq.js','assets/analytics.js','assets/local-preview.js','connect/taka-chidoda.vcf','sitemap.xml','rss.xml','robots.txt']:
            with opener.open(base+p,timeout=5) as r:assert r.status==200 and r.read()
    finally:server.shutdown();thread.join()
print(f'Plain HTTP server: {count} clean page routes, both QR query URLs, assets, vCard and SEO files passed')
