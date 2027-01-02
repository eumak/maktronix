"""Formatting-aware checks shared by release acceptance and the publisher."""
import json
import re
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag
import tinycss2

# Only browser-collapsible ASCII whitespace, not significant nonbreaking spaces.
_ASCII_SPACE = re.compile(r'[\t\n\f\r ]+')
_SENSITIVE_TAGS = {'pre','textarea','script','style','code','samp','kbd'}

class _PreserveAllTags(set):
    def __contains__(self, name):
        return True


def parse_html(value):
    # Keep source text during parsing; normalize only when generating the
    # signature, so whitespace-only content under explicit white-space CSS
    # or xml:space is not lost before that policy can be applied.
    return BeautifulSoup(value, 'html.parser', preserve_whitespace_tags=_PreserveAllTags())
def collapsed(value):
    return _ASCII_SPACE.sub(' ', value).strip(' ')

def text(node):
    return collapsed(node.get_text(' ', strip=False))

def _html_signature(node, preserve=False):
    if isinstance(node, (Comment, Doctype)):
        return (type(node).__name__, collapsed(str(node)))
    if isinstance(node, NavigableString):
        value = str(node) if preserve else collapsed(str(node))
        return ('text', value) if value else None
    if not isinstance(node, Tag):
        return ('node', str(node))
    name = node.name
    attrs = []
    for key, value in node.attrs.items():
        if isinstance(value, list):
            value = tuple(value)
        elif isinstance(value, str) and (
            key in {'alt', 'title', 'aria-label'} or
            (name == 'meta' and key == 'content' and
             (node.get('name') in {'description', 'twitter:title', 'twitter:description'}
              or node.get('property') in {'og:title', 'og:description'}))
        ):
            value = collapsed(value)
        attrs.append((key, value))
    head = (name, tuple(sorted(attrs)))
    if name == 'script' and node.get('type') == 'application/ld+json':
        # Compare parsed JSON, not indentation or key order. Array order matters.
        return head + (json.loads(node.get_text()),)
    # Retain exact content in whitespace-sensitive and executable elements.
    if name in _SENSITIVE_TAGS and not (name == 'script' and node.get('src') and not collapsed(node.get_text())):
        preserve = True
    if node.get('xml:space') == 'preserve':
        preserve = True
    if node.has_attr('style'):
        declarations = tinycss2.parse_declaration_list(node['style'], skip_comments=True, skip_whitespace=True)
        if any(d.type == 'declaration' and d.lower_name == 'white-space' and collapsed(tinycss2.serialize(d.value)) in {'pre','pre-wrap','pre-line','break-spaces'} for d in declarations):
            preserve = True
    children = tuple(sig for child in node.children
                     if (sig := _html_signature(child, preserve)) is not None)
    # Compare mixed inline prose as a whole: dropping a separator around an
    # inline tag changes visible text even when individual text nodes match.
    mixed = None
    if name in {'p','h1','h2','h3','h4','h5','h6','a','label','button','small','span','li'} and not preserve:
        if any(isinstance(child, Tag) for child in node.children):
            mixed = collapsed(node.get_text(separator='', strip=False))
    return head + (children,mixed)

def _xml_signature(node):
    return (node.tag, tuple(sorted(node.attrib.items())), collapsed(node.text or ''),
            tuple((_xml_signature(child), collapsed(child.tail or '')) for child in node))

def equivalent(path, existing, expected):
    """Ignore pretty-printing, but detect content, route, attribute and structure changes.

    Applies to this site's generated HTML, sitemap and plain-text RSS fields.
    Not a general browser-rendering equivalence test.
    """
    if existing == expected:
        return True
    try:
        if path.suffix == '.html':
            return _html_signature(parse_html(existing)) == _html_signature(parse_html(expected))
        if path.suffix == '.xml':
            return _xml_signature(ET.fromstring(existing)) == _xml_signature(ET.fromstring(expected))
    except (ValueError, ET.ParseError, UnicodeError):
        return False
    return False


def require_one(node, selector):
    """Resolve a unique semantic fixture target; fail explicitly on missing/duplicate nodes."""
    matches = node.select(selector)
    assert len(matches) == 1, (selector, len(matches))
    return matches[0]


def append_text(node, marker):
    """Append a test marker without replacing nested markup or normalizing its contents."""
    node.append(NavigableString(marker))


def svg_viewbox(value):
    """A viewBox is a four-number list; whitespace and comma separators are allowed."""
    if not isinstance(value, str):
        return None
    number = r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?'
    separator = r'(?:[ \t\r\n]*,[ \t\r\n]*|[ \t\r\n]+)'
    pattern = r'[ \t\r\n]*' + separator.join(['('+number+')']*4) + r'[ \t\r\n]*'
    match = re.fullmatch(pattern, value)
    return tuple(float(n) for n in match.groups()) if match else None


def robots_disallows_all(value):
    """Inspect actual robots directives, not comments or indentation."""
    return any(re.fullmatch(r'[ \t]*disallow[ \t]*:[ \t]*/[ \t]*', line.split('#',1)[0], re.I)
               for line in value.splitlines())


def svg_favicon_ok(soup, page, root):
    """Enforce the approved local SVG favicon and verify the asset is actually SVG."""
    icons = soup.select('link[rel~="icon"]')
    if len(icons) != 1:
        return False
    icon = icons[0]
    if icon.get('type') != 'image/svg+xml':
        return False
    url = urlsplit(icon.get('href', ''))
    if url.scheme or url.netloc or url.query or url.fragment or not url.path:
        return False
    target = (page.parent / unquote(url.path)).resolve()
    if target != (root / 'assets/favicon-light.svg').resolve() or not target.is_file():
        return False
    try:
        return ET.parse(target).getroot().tag == '{http://www.w3.org/2000/svg}svg'
    except (ET.ParseError, OSError):
        return False


def _css_tokens(tokens, mode):
    """Normalize actual CSS whitespace tokens, not characters inside strings/URLs.

    Selector descendant spacing and value token separation remain significant.
    Comma spacing is optional; combinator spacing is optional in selectors.
    """
    tokens = [t for t in tokens if t.type != 'comment']
    optional = {','}
    if mode == 'selector':
        optional |= {'>', '+', '~'}
    elif mode == 'media':
        optional |= {':'}
    elif mode == 'attribute':
        optional |= {'=', '~=', '|=', '^=', '$=', '*='}
    def punctuation(token):
        return token.type == 'literal' and token.value in optional
    result = []
    for i, token in enumerate(tokens):
        if token.type == 'whitespace':
            if i and i + 1 < len(tokens) and not punctuation(tokens[i-1]) and not punctuation(tokens[i+1]):
                if not result or result[-1] != ' ':
                    result.append(' ')
        elif token.type == 'function':
            nested = 'selector' if mode == 'selector' and token.lower_name in {'is', 'where', 'not', 'has'} else 'value'
            result.append(token.name + '(' + _css_tokens(token.arguments, nested) + ')')
        elif token.type in {'() block', '[] block', '{} block'}:
            brackets = token.type[:2]
            result.append(brackets[0] + _css_tokens(token.content, 'attribute' if mode == 'selector' and token.type == '[] block' else mode) + brackets[1])
        else:
            # A removed comment can separate two otherwise merging tokens.
            if i and tokens[i-1].type != 'whitespace' and tinycss2.serialize([tokens[i-1], token]) != tinycss2.serialize([tokens[i-1]]) + tinycss2.serialize([token]):
                result.append('/**/')
            result.append(tinycss2.serialize([token]))
    return ''.join(result).strip(' ')


def _selector(tokens):
    return _css_tokens(tokens, 'selector')


def _selector_list(tokens):
    groups = [[]]
    for token in tokens:
        if token.type == 'literal' and token.value == ',':
            groups.append([])
        else:
            groups[-1].append(token)
    return [_selector(group) for group in groups]


def _value(tokens):
    return _css_tokens(tokens, 'value')


def _media(tokens):
    return _css_tokens(tokens, 'media')


def has_legacy_css_namespace(css):
    """Identify actual sb- class selectors and custom property references, ignoring comments."""
    def visit(tokens):
        previous = None
        for t in tokens:
            if t.type == 'comment':
                continue
            if t.type == 'ident' and (t.value.startswith('--sb-') or
                    (previous is not None and previous.type == 'literal' and previous.value == '.' and t.value.startswith('sb-'))):
                return True
            nested = getattr(t, 'content', None)
            if nested is None:
                nested = getattr(t, 'arguments', None)
            if nested is not None and visit(nested):
                return True
            previous = t
        return False
    return visit(tinycss2.parse_component_value_list(css))


class Stylesheet:
    """Parse actual CSS rules/declarations rather than matching source substrings."""
    def __init__(self, css):
        self.rules = []
        self._collect(tinycss2.parse_stylesheet(css, skip_comments=True, skip_whitespace=True))

    def _collect(self, rules, media=None):
        for rule in rules:
            if rule.type == 'error':
                raise ValueError(f'Invalid stylesheet: {rule.message}')
            if rule.type == 'qualified-rule':
                declarations = {}
                for dec in tinycss2.parse_declaration_list(rule.content, skip_comments=True, skip_whitespace=True):
                    if dec.type == 'error':
                        raise ValueError(f'Invalid CSS declaration: {dec.message}')
                    if dec.type == 'declaration':
                        value = _value(dec.value)
                        # An earlier important declaration wins over a later non-important one.
                        if dec.name not in declarations or dec.important or not declarations[dec.name][1]:
                            declarations[dec.name] = (value, dec.important)
                self.rules.append((_selector(rule.prelude), media, declarations))
            elif rule.type == 'at-rule' and rule.lower_at_keyword == 'media' and rule.content is not None:
                self._collect(tinycss2.parse_rule_list(rule.content, skip_comments=True, skip_whitespace=True), _media(rule.prelude))

    def properties(self, selector, media=None):
        # Exact selector, preserving combinators and scope. Merge repeated declarations
        # in source order for the same selector/context.
        result = {}
        selector = _selector(tinycss2.parse_component_value_list(selector))
        if media is not None:
            media = _media(tinycss2.parse_component_value_list(media))
        for name, context, declarations in self.rules:
            if (name == selector or selector in _selector_list(tinycss2.parse_component_value_list(name))) and context == media:
                for key, pair in declarations.items():
                    if key not in result or pair[1] or not result[key][1]:
                        result[key] = pair
        return {key: pair[0] for key,pair in result.items()}

    def has_selector(self, selector):
        selector = _selector(tinycss2.parse_component_value_list(selector))
        return any(name == selector or selector in _selector_list(tinycss2.parse_component_value_list(name)) for name, _, _ in self.rules)

    def has_media(self, media):
        media = _media(tinycss2.parse_component_value_list(media))
        return any(context == media for _, context, _ in self.rules)
