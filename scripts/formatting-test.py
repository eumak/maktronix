"""Acceptance helpers must tolerate formatting without hiding real regressions."""
from pathlib import Path
from site_validation import equivalent, Stylesheet, text
from bs4 import BeautifulSoup

html=Path('index.html')
xml=Path('sitemap.xml')
compact=b'''<!doctype html><html lang="en"><head><meta name="description" content="A short description"><script type="application/ld+json">{"a":1,"b":[2,3]}</script></head><body><main><a href="contact/" class="link">Contact us</a><pre>line 1\n  line 2</pre><script>let a = 1;</script></main></body></html>'''
pretty=b'''<!DOCTYPE html>
<html lang="en">
  <head>
    <meta content="A short description" name="description" />
    <script type="application/ld+json">
      {"b": [2, 3], "a": 1}
    </script>
  </head>
  <body>
    <main>
      <a class="link" href="contact/">Contact
        us</a>
      <pre>line 1
  line 2</pre>
      <script>let a = 1;</script>
    </main>
  </body>
</html>'''
assert equivalent(html,compact,pretty)
assert text(BeautifulSoup(pretty,'html.parser').a)=='Contact us'
for old,new in [
    (b'contact/',b'wrong/'),
    (b'Contact\n        us',b'Contact them'),
    (b'A short description',b'A changed description'),
    (b'"a": 1',b'"a": 9'),
    (b'line 1\n  line 2',b'line 1\n line 2'),
    (b'let a = 1;',b'let a = 2;'),
    (b'class="link"',b'class="wrong"'),
    (b'<main>',b'<main hidden>'),
]:
    assert old in pretty and not equivalent(html,compact,pretty.replace(old,new)),(old,new)
assert not equivalent(html,compact,pretty.replace(b'</a>',b'</a><p>Unexpected content</p>'))
assert not equivalent(html,compact,pretty.replace(b'{"b": [2, 3], "a": 1}',b'{invalid}'))
a=b'<urlset><url><loc>https://www.maktronix.ca/</loc></url></urlset>'
b=b'<?xml version="1.0"?>\n<urlset>\n  <url>\n    <loc>https://www.maktronix.ca/</loc>\n  </url>\n</urlset>'
assert equivalent(xml,a,b)
assert not equivalent(xml,a,b.replace(b'maktronix.ca/',b'maktronix.ca/test/'))
assert not equivalent(xml,a,b.replace(b'</urlset>',b'<url><loc>extra</loc></url></urlset>'))
css='''/* format sample */
.card:is(:hover, :focus-within) .symbol {
  background-color: var(--mk-blue);
  color: #fff;
}
@media (max-width: 991.98px) {
  .hero-home .hero-art { margin-inline: auto; }
}
'''
stylesheet=Stylesheet(css)
assert stylesheet.properties('.card:is(:hover,:focus-within) .symbol')=={'background-color':'var(--mk-blue)','color':'#fff'}
assert stylesheet.properties('.hero-home .hero-art','(max-width:991.98px)')=={'margin-inline':'auto'}
assert not stylesheet.properties('.card:is(:hover,:focus-within).symbol')
assert Stylesheet(css.replace('#fff','#000')).properties('.card:is(:hover,:focus-within) .symbol')['color']!='#fff'
assert not Stylesheet(css.replace('991.98px','575px')).properties('.hero-home .hero-art','(max-width:991.98px)')
assert not Stylesheet('/* .product:hover {color:red} */').has_selector('.product:hover')
print('Formatting regression acceptance: equivalent HTML, JSON-LD, XML and CSS pass; changed links, text, metadata, scripts, structure, whitespace-sensitive text and CSS rules are detected.')
