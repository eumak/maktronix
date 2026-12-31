"""Publish Markdown into the existing static website. No build/output folder.
Only Insights pages, explicitly managed related-insight sections, sitemap and RSS
may be written. --check computes the same changes without writing them.
"""
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from email.utils import format_datetime
import argparse, datetime, html, json, re, xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import mistune, yaml
from site_common import ROOT, BASE, pages, route, relative, link, read

CATS = {
 'enterprise-automation': ('Enterprise Automation','erp/procurement/'),
 'fraud-management': ('Fraud Management','sentinel/fraud-rules-engine/'),
 'regulatory-technology': ('Regulatory Technology','regtech/'),
 'software-architecture': ('Software Architecture','services/ibm-baw/'),
}
GROUPS = {'erp':'enterprise-automation','sentinel':'fraud-management',
          'regtech':'regulatory-technology','services':'software-architecture'}
esc = html.escape
md = mistune.create_markdown(escape=True, plugins=['table'])

def load_articles(root):
    articles=[]; seen=set()
    for f in sorted((root/'articles').glob('*.md')):
        parts=f.read_text(encoding='utf-8').split('---',2)
        if len(parts)!=3 or parts[0].strip(): raise ValueError(f'Invalid front matter: {f}')
        a=yaml.safe_load(parts[1])
        required=['title','description','slug','category','date','author','draft']
        if not isinstance(a,dict) or any(k not in a for k in required): raise ValueError(f'Missing metadata: {f}')
        if not isinstance(a['draft'],bool): raise ValueError(f'draft must be boolean: {f}')
        if a['draft']: continue
        for k in ['title','description','slug','category','author']:
            if not isinstance(a[k],str) or not a[k].strip(): raise ValueError(f'Invalid {k}: {f}')
        if a['category'] not in CATS or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',a['slug']):
            raise ValueError(f'Invalid category or slug: {f}')
        a['date']=datetime.date.fromisoformat(str(a['date']))
        a['path']='insights/'+a['category']+'/'+a['slug']+'/'
        if a['path'] in seen: raise ValueError(f'Duplicate article URL: {a["path"]}')
        seen.add(a['path'])
        a['body']=md(parts[2]); a['minutes']=max(1,round(len(parts[2].split())/220))
        if BeautifulSoup(a['body'],'html.parser').find('h1'): raise ValueError(f'Use H2/H3 headings: {f}')
        articles.append(a)
    return sorted(articles,key=lambda a:(a['date'],a['slug']),reverse=True)

def cards(root,path,items):
    return '<div class="row g-4">'+''.join(
      f'<div class="col-md-6 col-lg-4"><article class="product"><div class="eyebrow mb-3">{esc(CATS[a["category"]][0])}</div><p class="small muted">{a["date"]} · {a["minutes"]} min read</p><h3>{esc(a["title"])}</h3><p class="muted">{esc(a["description"])}</p><a aria-label="{esc("Read article: "+a["title"])}" href="{link(root,path,a["path"])}">Read article →</a></article></div>'
      for a in items)+'</div>'

def rebase(root,path,h):
    u=urlsplit(h)
    if not u.path and u.fragment and u.fragment!="main": return link(root,path,"")+h
    if u.scheme or u.netloc or not u.path or u.path.startswith('/'): return h
    rel=relative(root,path,u.path)
    if u.path.endswith('/'): rel='./' if rel=='.' else rel+'/'
    return urlunsplit(('', '', rel, u.query,u.fragment))

def page(root,path,title,desc,body,article=None):
    s=read(root/'index.html');s.main.clear()
    s.html['data-generated']='maktronix-insights'
    s.title.string=title+' | Maktronix'
    s.select_one('meta[name=description]')['content']=desc
    s.select_one('meta[name=robots]')['content']='index, follow'
    s.select_one('link[rel=canonical]')['href']=BASE+path
    for key,val in {'og:title':title,'og:description':desc,'og:url':BASE+path,'og:type':'article' if article else 'website'}.items():
        t=s.find('meta',property=key)
        if t:t['content']=val
    for key,val in {'twitter:title':title,'twitter:description':desc}.items():
        t=s.find('meta',attrs={'name':key})
        if t:t['content']=val
    for t in s.select('script[type="application/ld+json"]'):t.decompose()
    graph={'@context':'https://schema.org','@type':'Article' if article else 'CollectionPage',
           'url':BASE+path,'name':title,'description':desc}
    if article:graph.update(headline=title,datePublished=str(article['date']),
        author={'@type':'Organization','name':article['author']},
        publisher={'@type':'Organization','name':'Maktronix','url':BASE},mainEntityOfPage=BASE+path)
    t=s.new_tag('script',type='application/ld+json');t.string=json.dumps(graph).replace('<','\\u003c');s.head.append(t)
    # All page-shell links and assets are already real HTML in the root template.
    for t in s.select('[href],[src]'):
        for attr in ('href','src'):
            if t.has_attr(attr):t[attr]=rebase(root,path,t[attr])
    for a in s.select('.navbar a[aria-current]'):a.attrs.pop('aria-current',None)
    for a in s.select('.navbar .is-current'):a['class']=[c for c in a['class'] if c!='is-current']
    for a in s.select('.navbar-nav > li > a'):
        if a.get_text(strip=True)=='Insights':
            a['class']=a.get('class',[])+['is-current']
            a['aria-current']='page' if path=='insights/' else 'location'
    s.main.append(BeautifulSoup(body,'html.parser'))
    return str(s).encode('utf-8')

def hero(title,desc):
    return f'<section class="hero"><div class="container"><div class="eyebrow mb-3">Maktronix Insights</div><h1>{esc(title)}</h1><p>{esc(desc)}</p></div></section>'

def plan(root):
    articles=load_articles(root); result={}
    def dest(path):return root/path/'index.html'
    def generate(path,title,desc,body,article=None):
        f=dest(path)
        if f.exists() and read(f).html.get('data-generated')!='maktronix-insights':
            raise ValueError(f'Refusing to replace manually maintained page: {f}')
        result[f]=page(root,path,title,desc,body,article)
    path='insights/'
    catnav=lambda path:'<div class="d-flex flex-wrap gap-2 mb-4">'+''.join(
        f'<a class="btn btn-outline-primary" href="{link(root,path,"insights/"+k+"/")}">{esc(v[0])}</a>' for k,v in CATS.items())+'</div>'
    generate(path,'Enterprise technology insights','Practical guides on procurement, fraud screening, financial supervision and enterprise architecture.',
        hero('Enterprise technology insights','Practical guidance for technology and business leaders.')+
        f'<section class="section"><div class="container">{catnav(path)}<h2 class="mb-4">Latest articles</h2>{cards(root,path,articles)}</div></section>')
    for k,(name,product) in CATS.items():
        path='insights/'+k+'/'
        generate(path,name+' insights','Practical articles about '+name.lower()+'.',
            hero(name+' insights','Explore practical guidance and implementation considerations.')+
            f'<section class="section"><div class="container">{catnav(path)}<h2 class="mb-4">Articles</h2>{cards(root,path,[a for a in articles if a["category"]==k])}</div></section>')
    for a in articles:
        path=a['path'];name,product=CATS[a['category']]
        related=[b for b in articles if b!=a and b['category']==a['category']][:3]
        body=hero(a['title'],a['description'])+f'<section class="section"><div class="container"><div class="row justify-content-center"><div class="col-lg-8 article-body"><nav aria-label="Article breadcrumb"><a href="{link(root,path,"insights/")}">Insights</a> / <a href="{link(root,path,"insights/"+a["category"]+"/")}">{name}</a></nav><p class="muted mt-3">{esc(a["author"])} · <time datetime="{a["date"]}">{a["date"]}</time> · {a["minutes"]} min read</p>{a["body"]}<aside class="hero-panel mt-5 text-white"><h2 class="h4">Explore the Maktronix solution</h2><a class="btn btn-primary" href="{link(root,path,product)}">Explore {name} solutions →</a></aside></div></div></div></section>'
        if related:body+=f'<section class="section soft"><div class="container"><h2>Related insights</h2>{cards(root,path,related)}</div></section>'
        generate(path,a['title'],a['description'],body,a)
    current=pages(root)
    stale=[f for f in current if route(f,root).startswith('insights/') and f not in result
           and read(f).html.get('data-generated')=='maktronix-insights']
    for f in current:
        if f in result or f in stale:continue
        s=read(f);section=s.select_one('section[data-managed-insights="true"]')
        if section:
            path=route(f,root);group=GROUPS.get(path.split('/')[0])
            items=[a for a in articles if a['category']==group][:2] if group else articles[:3]
            body=f'<section class="section soft" data-managed-insights="true"><div class="container"><h2 class="mb-4">Related insights</h2>{cards(root,path,items)}<a class="btn btn-outline-primary mt-4" href="{link(root,path,"insights/")}">All insights →</a></div></section>'
            section.replace_with(BeautifulSoup(body,'html.parser'))
            result[f]=str(s).encode('utf-8')
    # Generate sitemap from actual, indexable routes, including planned article changes.
    urls=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for f in sorted((set(current)|set(result))-set(stale)):
        path=route(f,root);s=BeautifulSoup(result[f],'html.parser') if f in result else read(f)
        robots=s.select_one('meta[name=robots]')
        if robots and 'noindex' in robots.get('content','').lower():continue
        actual=s.select_one('link[rel=canonical]')
        if not actual or actual.get('href')!=BASE+path:raise ValueError(f'Canonical mismatch: {f}')
        u=ET.SubElement(urls,'url');ET.SubElement(u,'loc').text=BASE+path
        a=next((a for a in articles if a['path']==path),None)
        if a:ET.SubElement(u,'lastmod').text=str(a['date'])
    result[root/'sitemap.xml']=ET.tostring(urls,encoding='utf-8',xml_declaration=True)
    rss=ET.Element('rss',version='2.0');ch=ET.SubElement(rss,'channel')
    for k,v in {'title':'Maktronix Insights','link':BASE+'insights/','description':'Enterprise technology insights','language':'en'}.items():ET.SubElement(ch,k).text=v
    for a in articles:
        i=ET.SubElement(ch,'item')
        for k,v in {'title':a['title'],'link':BASE+a['path'],'guid':BASE+a['path'],'description':a['description'],'category':CATS[a['category']][0],'pubDate':format_datetime(datetime.datetime.combine(a['date'],datetime.time(),datetime.timezone.utc))}.items():ET.SubElement(i,k).text=v
    result[root/'rss.xml']=ET.tostring(rss,encoding='utf-8',xml_declaration=True)
    return result,stale,len(articles)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true');p.add_argument('--root',type=Path,default=ROOT)
    args=p.parse_args();root=args.root.resolve();result,stale,count=plan(root)
    changes={f:data for f,data in result.items() if not f.exists() or f.read_bytes()!=data}
    if args.check and (changes or stale):
        print('Generated content is stale. Run python scripts/publish.py')
        for f in [*changes,*stale]: print(f.relative_to(root))
        raise SystemExit(1)
    if not args.check:
        for f,data in changes.items():
            f.parent.mkdir(parents=True,exist_ok=True)
            temp=f.with_suffix(f.suffix+'.tmp');temp.write_bytes(data);temp.replace(f)
        for f in stale:f.unlink()  # only files explicitly marked as generated
    print(f'Insights publishing: {count} articles; {len(changes)} updated; {len(stale)} removed; {len(pages(root))} pages; check={args.check}')
if __name__=='__main__':main()
