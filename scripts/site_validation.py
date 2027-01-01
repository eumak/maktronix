"""Formatting-aware checks shared by release acceptance and the publisher."""
import json
import re
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag
import tinycss2

# Only browser-collapsible ASCII whitespace, not significant nonbreaking spaces.
_ASCII_SPACE = re.compile(r'[\t\n\f\r ]+')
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
    if name in {'pre','textarea','script','style','code','samp','kbd'}:
        preserve = True
    children = tuple(sig for child in node.children
                     if (sig := _html_signature(child, preserve)) is not None)
    return head + (children,)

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
            return _html_signature(BeautifulSoup(existing, 'html.parser')) == _html_signature(BeautifulSoup(expected, 'html.parser'))
        if path.suffix == '.xml':
            return _xml_signature(ET.fromstring(existing)) == _xml_signature(ET.fromstring(expected))
    except (ValueError, ET.ParseError, UnicodeError):
        return False
    return False


def _selector(tokens):
    # Preserve descendant whitespace; whitespace around selector-list commas is optional.
    value = collapsed(tinycss2.serialize(tokens))
    return re.sub(r'\s*,\s*', ',', value)

def _value(tokens):
    value = collapsed(tinycss2.serialize(tokens))
    return re.sub(r'\s*,\s*', ',', value)

def _media(tokens):
    return re.sub(r'\s*:\s*', ':', collapsed(tinycss2.serialize(tokens)))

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
        selector = re.sub(r'\s*,\s*', ',', collapsed(selector))
        for name, context, declarations in self.rules:
            if name == selector and context == media:
                for key, pair in declarations.items():
                    if key not in result or pair[1] or not result[key][1]:
                        result[key] = pair
        return {key: pair[0] for key,pair in result.items()}

    def has_selector(self, selector):
        return any(name == selector for name, _, _ in self.rules)

    def has_media(self, media):
        return any(context == media for _, context, _ in self.rules)
