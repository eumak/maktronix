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

# Meaningful whitespace must not be erased by normalization.
from tempfile import TemporaryDirectory
from site_validation import (
    parse_html, require_one, append_text, svg_favicon_ok, svg_viewbox,
    robots_disallows_all, has_legacy_css_namespace,
)
assert equivalent(html,b'<p>one\t two\r\n three</p>',b'<p>one two three</p>')
assert equivalent(html,b'<p>one <b>two</b></p>',b'<p>one\n <b>two</b></p>')
assert not equivalent(html,b'<p>one <b>two</b></p>',b'<p>one<b>two</b></p>')
assert not equivalent(html,b'<p>one&nbsp;two</p>',b'<p>one two</p>')
for tag in ('pre','code','textarea','samp','kbd'):
    assert not equivalent(html,f'<{tag}>   </{tag}>'.encode(),f'<{tag}> </{tag}>'.encode())
assert not equivalent(html,b'<script>let s = "a  b";</script>',b'<script>let s = "a b";</script>')
assert not equivalent(html,b'<div style="white-space: pre">  </div>',b'<div style="white-space: pre"> </div>')
assert not equivalent(html,b'<input value="one  two">',b'<input value="one two">')
assert equivalent(html,b'<script src="x.js">\n   </script>',b'<script src="x.js"></script>')
assert not equivalent(html,b'<script src="x.js">alert(1)</script>',b'<script src="x.js"></script>')
# CSS punctuation formatting is harmless, but quoted content and selectors are exact.
rich=Stylesheet('''[data-name = "a  b"] > .x, .other {
    content: "a  b, c"; background: url("image  a.svg"); margin:0  1px;
}
@media ( max-width : 991.98px ) { .x { color: red } }''')
assert rich.properties('[data-name="a  b"]>.x')['content']=='"a  b, c"'
assert rich.properties('.other')['background']=='url("image  a.svg")'
assert rich.properties('.other')['margin']=='0 1px'
assert not rich.properties('[data-name="a b"]>.x')
assert not rich.properties('[data-name="a  b"] .x')
assert rich.properties('.x','(max-width: 991.98px)')['color']=='red'
assert rich.has_selector('.other')
assert not has_legacy_css_namespace('/* .sb-old { --sb-old: red } */ .other { color: red }')
assert has_legacy_css_namespace('.sb-old { color: red }')
assert has_legacy_css_namespace('.other { color: var(--sb-old) }')
assert svg_viewbox('0,\t18 460\n326')==(0,18,460,326)
assert svg_viewbox('0,,18 460 326') is None
assert svg_viewbox('0 18 460 327')!=(0,18,460,326)
assert robots_disallows_all('User-agent: *\n Disallow  : / # comment')
assert not robots_disallows_all('User-agent: *\n# Disallow: /\nDisallow: /private/')
fixture=parse_html('<footer><small>All\t rights\n reserved.</small></footer>')
append_text(require_one(fixture,'footer small'),' TEST')
assert text(fixture.small)=='All rights reserved. TEST'
for markup in ('<footer></footer>','<footer><small>a</small><small>b</small></footer>'):
    try:
        require_one(parse_html(markup),'footer small')
    except AssertionError:
        pass
    else:
        raise AssertionError('Missing/duplicate fixture target was accepted')
with TemporaryDirectory() as tmp:
    root=Path(tmp); (root/'assets').mkdir(); (root/'sub').mkdir()
    asset=root/'assets/favicon-light.svg'
    asset.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    good='<link\n type="image/svg+xml"\t href="../assets/favicon-light.svg" rel="icon"/>'
    page=root/'sub/index.html'
    assert svg_favicon_ok(parse_html(good),page,root)
    for bad in (good.replace('image/svg+xml','image/png'),good.replace('favicon-light.svg','favicon.png'),
                good.replace('../assets/','assets/'),good.replace('rel="icon"','rel="stylesheet"'),good+good):
        assert not svg_favicon_ok(parse_html(bad),page,root)
    asset.write_text('<not-svg/>')
    assert not svg_favicon_ok(parse_html(good),page,root)
    asset.unlink()
    assert not svg_favicon_ok(parse_html(good),page,root)
print('Hardening regression acceptance: SVG MIME/path/content, DOM fixture targets, HTML inline separators, significant whitespace, CSS tokens/selectors, viewBox and robots variants passed.')
