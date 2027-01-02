"""Render one shared HTML shell into flat, deployable pages.

Templates are root-relative (within the site, without a leading slash).
Rendering does not need network access or JavaScript. Only the header and
footer regions are replaced; the page head, main content and existing scripts
are kept byte-for-byte. Footer variants are selected centrally by route.
"""
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
import json
import re
from bs4 import BeautifulSoup, Comment
from bs4.formatter import HTMLFormatter
from textwrap import indent
from site_common import relative, route, ROOT

FORMATTER = HTMLFormatter(indent=4)
HEADER_START = '<!-- shared:header:start -->'
HEADER_END = '<!-- shared:header:end -->'
HEADER_START_RE = re.compile(r'<!--\s*shared:header:start\s*-->')
HEADER_END_RE = re.compile(r'<!--\s*shared:header:end\s*-->')
BODY_HEADER = re.compile(r'(<body\b[^>]*>)(.*?)(?=<main\b)',re.S|re.I)
FOOTER = re.compile(r'<footer\b[^>]*>.*?</footer\s*>',re.S|re.I)

def template(root, name):
    return (root/'components'/name).read_text(encoding='utf-8')

def rebase(root, path, soup):
    for node in soup.select('[href], [src]'):
        for attr in ('href','src'):
            if not node.has_attr(attr):
                continue
            u = urlsplit(node[attr])
            if u.scheme or u.netloc or u.path.startswith('/'):
                continue
            if not u.path:
                if u.fragment == 'main' or not u.fragment:
                    continue
                rel = relative(root,path,'')
                rel = './' if rel == '.' else rel+'/'
                node[attr] = (rel if path else '') + '#' + u.fragment
                continue
            rel = relative(root,path,u.path)
            if u.path.endswith('/'):
                rel = './' if rel == '.' else rel+'/'
            node[attr] = urlunsplit(('', '',rel,u.query,u.fragment))

def render_header(root, path):
    raw = template(root,'header.html')
    shell=BeautifulSoup(raw,'html.parser')
    markers=shell.find_all(string=lambda v:isinstance(v,Comment) and v.strip()=='include:navigation')
    if len(markers)!=1:
        raise ValueError('header.html must contain one navigation include')
    nav=BeautifulSoup(template(root,'navigation.html'),'html.parser')
    brand=nav.select_one('.navbar-brand')
    section=path.split('/')[0]
    for node in nav.select('[aria-current], .is-current'):
        node.attrs.pop('aria-current',None)
        if node.has_attr('class'):
            node['class']=[c for c in node['class'] if c!='is-current']
    if not path:
        brand['aria-current']='page'
    for a in nav.select('[data-active-sections]'):
        sections=a['data-active-sections'].split()
        del a['data-active-sections']
        if section not in sections:
            continue
        a['class']=a.get('class',[])+['is-current']
        a['aria-current']='page' if a.get('href')==path and 'dropdown-toggle' not in a['class'] else 'location'
    # Include by parsed comment identity; comment padding is formatting only.
    markers[0].replace_with(nav)
    rebase(root,path,shell)
    return shell

def render_footer(root,path):
    s=BeautifulSoup(template(root,'footer.html'),'html.parser')
    config=json.loads(template(root,'footer-context.json'))
    section=path.split('/')[0]
    variant='compact' if section in config['compact_sections'] else 'standard'
    for div in s.select('[data-footer-variant]'):
        if div['data-footer-variant']!=variant:
            div.decompose()
        else:
            del div['data-footer-variant']
    intro=s.find(string=lambda v:isinstance(v,Comment) and v.strip()=='footer:intro')
    if intro:
        copy=('Making Technology Work for Your Business.' if section in config['small_business_sections']
              else 'Enterprise software &amp; financial technology.<br />Engineering intelligent enterprises.')
        intro.replace_with(BeautifulSoup(copy,'html.parser'))
    email=s.select_one('a[data-conversion="email_click"]')
    query=config['email_queries'].get(path)
    if email and query:
        email['href']=email['href'].split('?',1)[0]+'?'+query
    rebase(root,path,s)
    return s

def render_parts(root, path):
    return render_header(root,path),render_footer(root,path)

def replace_shell(root,path,html):
    """Replace exact page shell boundaries, not a global HTML serialization."""
    header, footer=render_parts(root,path)
    match=BODY_HEADER.search(html)
    if not match:
        raise ValueError(f'Missing body/main boundary: {path or "/"}')
    old=BeautifulSoup(match[2],'html.parser')
    if not old.select_one('a.skip') or not old.select_one('nav.navbar'):
        raise ValueError(f'Missing existing skip/navigation: {path or "/"}')
    # On first migration accept only the known legacy skip/nav. On later
    # runs, explicit boundaries protect any unmanaged content before main.
    region=match[2].strip()
    starts=list(HEADER_START_RE.finditer(region))
    ends=list(HEADER_END_RE.finditer(region))
    if starts or ends:
        if not (len(starts)==len(ends)==1 and starts[0].start()==0 and ends[0].end()==len(region) and starts[0].end()<=ends[0].start()):
            raise ValueError(f'Unexpected markup outside managed header: {path or "/"}')
    elif [tag.name for tag in old.find_all(recursive=False)]!=['a','nav']:
        raise ValueError(f'Unexpected markup before main: {path or "/"}')
    rendered=HEADER_START+'\n'+header.prettify(formatter=FORMATTER).strip()+'\n'+HEADER_END
    # Templates preserve readable indentation. Leave every other byte in place.
    result=html[:match.end(1)]+'\n'+indent(rendered,'    ')+'\n    '+html[match.end(2):]
    matches=list(FOOTER.finditer(result))
    if len(matches)!=1:
        raise ValueError(f'Expected exactly one footer: {path or "/"}')
    f=matches[0]
    return result[:f.start()]+indent(footer.prettify(formatter=FORMATTER).strip(),'    ').lstrip()+result[f.end():]

def shell_signature(html):
    # Compare complete managed regions, including any future header content.
    h=BODY_HEADER.search(html)
    f=FOOTER.findall(html)
    if h is None or len(f)!=1:
        return None
    return (h[2]+'\n'+f[0]).encode('utf-8')

def sync_plan(root):
    from site_common import pages
    from site_validation import equivalent
    changed={}
    for page in pages(root):
        original=page.read_bytes().decode('utf-8')
        updated=replace_shell(root,route(page,root),original)
        a=shell_signature(original)
        b=shell_signature(updated)
        if a is None or b is None or not equivalent(page,a,b):
            changed[page]=updated.encode('utf-8')
    return changed
