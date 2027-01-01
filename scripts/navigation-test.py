from pathlib import Path
from bs4 import BeautifulSoup
mapping={'erp':'Products','sentinel':'Products','regtech':'Products','services':'Consulting','industries':'Industries','insights':'Insights','resources':'Resources','contact':'Contact us','thank-you':'Contact us','small-business':'Small business','portfolio':'Small business','connect':'Small business'}
from site_common import ROOT, pages
from site_validation import text
for f in pages(ROOT):
 parts=f.parent.relative_to(ROOT).parts; root=parts[0] if parts else '';s=BeautifulSoup(f.read_text(),'html.parser'); active=[text(a) for a in s.select('.navbar .is-current')]; assert (mapping[root] in active) if root in mapping else not active,(f,active)
 assert [text(a) for a in s.select('.navbar-nav > li > a')]==['Products','Consulting','Small business','Industries','Insights','Resources','Contact us'],f
print('Active navigation verified on all pages')
