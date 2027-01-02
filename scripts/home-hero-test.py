"""Check the homepage banner's shared layout and compact diagram."""
from site_common import ROOT, pages, read
from site_validation import Stylesheet, svg_viewbox

home = read(ROOT / 'index.html')
hero = home.select_one('main > .hero.hero-home')
assert hero, 'Homepage must use the shared hero plus its scoped variant'
reference = read(ROOT / 'erp/index.html').select_one('main > .hero')
row = hero.select_one(':scope > .container > .row')
reference_row = reference.select_one(':scope > .container > .row')
assert set(row['class']) == set(reference_row['class'])
assert [x['class'] for x in row.find_all('div', recursive=False)] == [['col-lg-7'], ['col-lg-5']]
assert hero.select_one('.eyebrow.mb-3') and hero.select_one('h1') and hero.select_one('p.mt-4')
assert hero.select_one('a[href="#solutions"]') and hero.select_one('a[href="contact/"][data-conversion="contact_cta"]')
art = hero.select_one('svg.hero-art')
assert art and art.get('role') == 'img' and art.get('aria-labelledby') == 'art-title' and art.select_one('title#art-title')
assert svg_viewbox(art.get('viewbox', art.get('viewBox'))) == (0, 18, 460, 326)
assert len(art.select('text')) == 8 and len(art.select('rect')) == 5
css = Stylesheet((ROOT / 'assets/site.css').read_text())
rule = css.properties('.hero-home .hero-art')
assert all(rule.get(key)==value for key,value in {'max-width':'420px','height':'auto','margin':'0 0 0 auto'}.items())
assert css.properties('.hero-home .hero-art', '(max-width:991.98px)').get('margin-inline')=='auto'
assert not css.has_selector('.hero-home h1'), 'Use the common heading typography'
assert sum(bool(read(f).select_one('.hero-home')) for f in pages(ROOT)) == 1
print('Homepage banner acceptance: shared hero layout, compact responsive diagram, original calls to action, homepage-only CSS.')
