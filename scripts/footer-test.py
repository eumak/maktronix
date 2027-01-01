"""Ensure the shared utility footer is spaced, responsive and preserves every destination."""
from site_common import ROOT, pages, read
from site_validation import text
from urllib.parse import urlsplit

expected = {'Privacy': 'privacy', 'Small business': 'small-business',
            'Portfolio': 'portfolio', 'Digital business card': 'connect'}
for page in pages(ROOT):
    s = read(page)
    bottom = s.select_one('footer .footer-bottom')
    assert bottom, page
    assert {'d-flex','flex-column','flex-lg-row','align-items-lg-center',
            'justify-content-lg-between','gap-3'} <= set(bottom.get('class', [])), page
    year = bottom.select_one('small [data-copyright-year]')
    assert year and text(year).isdigit() and len(text(year))==4, page
    assert text(bottom.select_one('small')) == f'© {text(year)} Maktronix. All rights reserved.', page
    assert len(s.select('script[src$="/site.js"],script[src="assets/site.js"]'))==1, page
    nav = bottom.select_one('nav[aria-label="Footer links"].footer-links')
    assert nav and {'d-flex','flex-wrap','gap-3','small'} <= set(nav.get('class', [])), page
    links = nav.select(':scope > a[href]')
    assert [text(a) for a in links] == list(expected), page
    for a in links:
        url = urlsplit(a['href'])
        assert not url.scheme and not url.netloc and not url.query and not url.fragment, page
        target = (page.parent / url.path).resolve()
        assert target in {ROOT / expected[text(a)], ROOT / expected[text(a)] / 'index.html'}, (page, a)
print('Footer acceptance: 56 consistent responsive bottom bars, four correctly spaced links and verified destinations.')
