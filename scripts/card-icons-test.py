"""Verify approved selective icon layout, hover scoping and publisher compatibility."""
from collections import Counter
from site_common import ROOT,pages,read
from card_icons import SELECTOR,SHAPES,select_icon,label_for,should_keep
from site_validation import Stylesheet
counts=Counter();icons=Counter()
for f in pages(ROOT):
 s=read(f)
 for c in s.select(SELECTOR):
  label=label_for(c)
  icon=c.select('.symbol[data-card-icon]')
  if should_keep(c):
   assert len(icon)==1,(f,label,'missing/duplicate icon')
   tag=icon[0];name=tag['data-card-icon']
   assert name in SHAPES and name==select_icon(c),(f,label,name)
   assert tag.svg and tag.svg.get('aria-hidden')=='true' and tag.svg.get('focusable')=='false',(f,label,'decorative icon accessibility')
   assert tag.svg.find(['path','rect','circle','ellipse']),(f,label,'empty icon')
   header=c.select_one(':scope > .card-heading')
   assert header and header.select_one(':scope > .symbol[data-card-icon]') and header.select_one(':scope > .card-heading-copy > :is(h1,h2,h3,h4)'),(f,label,'icon and title must share a row')
   assert not header.select('p, ul, ol'),(f,label,'descriptions must not be squeezed beside icon')
   assert c.get('data-card-interactive')=='true',(f,label)
   icons[name]+=1;counts['kept']+=1
  else:
   assert not icon and not c.select('.card-heading'),(f,label,'informational card must have no icon')
   assert 'data-card-interactive' not in c.attrs,(f,label,'informational card must not lift')
   counts['plain']+=1
home=read(ROOT/'index.html')
assert len(home.select('#solutions .card-heading'))==3
assert len(home.select('#consulting .card-heading'))==4
assert len(home.select('#industries .card-heading'))==4
assert not home.select('#approach .symbol, #approach [data-card-interactive]')
assert len(read(ROOT/'small-business/index.html').select('.card-heading'))==10
assert len(read(ROOT/'resources/index.html').select('.card-heading'))==4
css=Stylesheet((ROOT/'assets/site.css').read_text())
selector='[data-card-interactive="true"]:is(:hover,:focus-within) .symbol[data-card-icon]'
hover=css.properties(selector)
assert hover.get('background-color')=='var(--mk-blue)'
assert hover.get('background-image','').startswith('linear-gradient(')
assert hover.get('color')=='#fff'
assert not css.has_selector('.product:hover'), 'Unscoped card movement must not return'
assert css.properties(selector+' svg').get('transform')=='scale(1.08)'
assert css.has_media('(prefers-reduced-motion:reduce)')
assert css.properties('.card-heading').get('display')=='flex'
assert counts['kept']>=130 and counts['plain']>=216
print(f'Selective card acceptance: {counts["kept"]} aligned icon cards, {counts["plain"]} quiet cards, {len(icons)} icon types; scoped blue hover and keyboard focus verified')
