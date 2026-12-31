"""Selective semantic SVG icons for primary Maktronix offering cards.

Icons are original, compact 24-unit line drawings. The stylesheet supplies the
same blue-filled hover badge used throughout the site. Cards are static HTML;
this module is only needed when authoring or regenerating article pages.
"""
from bs4 import BeautifulSoup
import re

# SVG primitives with consistent weight and view box; no web fonts or CDN.
SHAPES = {
    'layers': '<path d="m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5"/>',
    'shield': '<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z"/><path d="m8 12 3 3 5-6"/>',
    'bank': '<path d="m3 8 9-5 9 5H3ZM5 11v7m5-7v7m4-7v7m5-7v7M3 21h18"/>',
    'cart': '<path d="M3 4h2l3 12h11l3-9H6"/><circle cx="9" cy="20" r="1"/><circle cx="18" cy="20" r="1"/><path d="m11 10 2 2 4-4"/>',
    'box': '<path d="m12 3 9 5v8l-9 5-9-5V8l9-5Zm0 10 9-5m-9 5L3 8m9 5v8M7.5 5.5l9 5"/>',
    'workflow': '<rect x="3" y="3" width="7" height="6" rx="1.5"/><rect x="14" y="15" width="7" height="6" rx="1.5"/><path d="M10 6h7a2 2 0 0 1 2 2v4m-3-3 3 3 3-3M14 18H7a2 2 0 0 1-2-2v-4"/>',
    'network': '<rect x="9" y="3" width="6" height="5" rx="1"/><rect x="2" y="16" width="6" height="5" rx="1"/><rect x="16" y="16" width="6" height="5" rx="1"/><path d="M12 8v4m-7 4v-4h14v4"/>',
    'sliders': '<path d="M4 6h4m4 0h8M4 12h9m4 0h3M4 18h2m4 0h10"/><circle cx="10" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',
    'document': '<path d="M6 3h8l4 4v14H6zM14 3v5h4M9 12h6m-6 4h6"/>',
    'clipboard': '<rect x="5" y="5" width="14" height="16" rx="2"/><rect x="9" y="3" width="6" height="4" rx="1"/><path d="m8 13 2 2 5-5m-7 8h7"/>',
    'chart': '<path d="M3 3v18h18M7 17v-5m5 5V8m5 9V5"/><path d="m6 8 4-3 3 1 5-3"/>',
    'wallet': '<rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 9V6l13-3m5 8h-6a3 3 0 0 0 0 6h6"/><circle cx="16" cy="14" r=".6"/>',
    'invoice': '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2V3Zm3 5h6m-6 4h6m-6 4h3"/>',
    'calculator': '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 6h8v4H8zM9 14h.01m3-.01h.01m3-.01h.01M9 17h.01m3-.01h.01m3-.01h.01"/>',
    'truck': '<path d="M3 5h11v12H3zM14 9h4l3 4v4h-7"/><circle cx="7" cy="18" r="2"/><circle cx="18" cy="18" r="2"/>',
    'factory': '<path d="M3 21V10l5 3V7l6 5V3h4l2 18H3Z"/><path d="M6 17h2m3 0h2m3 0h2"/>',
    'building': '<path d="M4 21V6l8-3v18M12 8h8v13M2 21h20M7 9h2m-2 4h2m-2 4h2m7-5h2m-2 4h2"/>',
    'users': '<circle cx="9" cy="7" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2m1-16a3 3 0 0 1 0 6m1 4a5 5 0 0 1 4 5v1"/>',
    'code': '<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-3-12-2 14"/>',
    'browser': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M6 6.5h.01m3 0h.01m-2 6.5h6v4H7zM16 13h2m-2 4h2"/>',
    'phone': '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M10 5h4m-3 14h2"/>',
    'calendar': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 5 3 3 5-5"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 7 9-7"/>',
    'search': '<circle cx="10" cy="10" r="6"/><path d="m14.5 14.5 6 6"/>',
    'gear': '<path d="m10 3-.6 2.3-2 .9L5 5.5 3 9l1.8 1.7v2.6L3 15l2 3.5 2.4-.7 2 .9L10 21h4l.6-2.3 2-.9 2.4.7 2-3.5-1.8-1.7v-2.6L21 9l-2-3.5-2.4.7-2-.9L14 3h-4Z"/><circle cx="12" cy="12" r="3"/>',
    'wrench': '<path d="M14 6a5 5 0 0 0-6 6L3 17a2 2 0 0 0 3 3l5-5a5 5 0 0 0 6-6l-3 3-3-3 3-3Z"/>',
    'refresh': '<path d="M20 8a8 8 0 0 0-14-3L3 8m0-5v5h5m-4 8a8 8 0 0 0 14 3l3-3m0 5v-5h-5"/>',
    'pin': '<path d="M12 21s7-6 7-12a7 7 0 1 0-14 0c0 6 7 12 7 12Z"/><circle cx="12" cy="9" r="2.5"/>',
    'store': '<path d="M3 10 5 4h14l2 6M3 10h18M4 10v11h16V10M9 21v-6h6v6M8 10v-6m8 6V4"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    'history': '<path d="M3 11a9 9 0 1 1 3 7m-3-7V5m0 6h6m3-4v5l4 2"/>',
    'upload': '<path d="M12 16V3m-5 5 5-5 5 5M4 15v6h16v-6"/>',
    'download': '<path d="M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4"/>',
    'database': '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 2 4 3 8 3s8-1 8-3V5M4 12c0 2 4 3 8 3s8-1 8-3"/>',
    'check': '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    'compare': '<path d="M4 8h16m-4-4 4 4-4 4M20 16H4m4-4-4 4 4 4"/>',
    'target': '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    'flask': '<path d="M9 3h6m-5 0v7L4 19a1 1 0 0 0 1 2h14a1 1 0 0 0 1-2l-6-9V3M7 15h10m-6 3h.01"/>',
    'eye': '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    'route': '<circle cx="5" cy="5" r="2"/><circle cx="19" cy="19" r="2"/><path d="M7 5h10a4 4 0 0 1 0 8H7a3 3 0 0 0 0 6h10"/>',
    'lock': '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 1 1 8 0v3m-4 4v3"/>',
    'book': '<path d="M3 4h6a3 3 0 0 1 3 3v14a5 5 0 0 0-4-2H3V4Zm18 0h-6a3 3 0 0 0-3 3m9-3v15h-5a5 5 0 0 0-4 2"/>',
    'speed': '<path d="M3 18a9 9 0 1 1 18 0H3Zm9-6 5-4m-5 4v3"/><circle cx="12" cy="15" r="1"/>',
    'card': '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="8" cy="10" r="2"/><path d="M5 16c0-4 6-4 6 0m3-6h4m-4 4h4"/>',
    'grid': '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    'globe': '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
    'list': '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    'payment': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 9h18M6 15h5m5 0h2"/>',
}

# Intentionally selected for each existing heading (not keyword guessing).
# New editorial titles use the category fallback below.
GROUPS = {
'layers': 'Maktronix ERP|Erp|Enterprise resource planning software|Platform engineering|Enterprise operations|Requirements and architecture|Assess architecture',
'shield': 'Maktronix Sentinel|Fraud screening|Fraud detection rules engine|Configurable fraud rules engine|Transaction fraud screening software|Event screening|How rule-based fraud detection works|Fraud detection rules simulator|Fraud screening API|Outcome evidence|Consumer control',
'bank': 'Maktronix RegTech|Regtech|Banking|Banking & financial services|Banking software and workflow automation solutions|Banking supervision and SupTech software|Financial services|Financial regulators & supervisory authorities|Regulatory authorities|Software for financial regulatory authorities|What is SupTech? A guide for financial regulators|Government & public sector',
'cart': 'Procurement|Procurement automation software|ERP and procurement automation for manufacturers|Purchasing controls|E-commerce & online stores|Purchase order|Purchase Orders|Purchase order management software',
'box': 'Inventory|Inventory management software|Inventory visibility|Product catalogue|Stock visibility',
'workflow': 'Business process automation|Workflow architecture|Workflow discovery|Workflow modernization|Process discovery|Order workflow|IBM BAW & BPM consulting|IBM BAW consulting services in Canada|Enterprise automation consulting|Government workflow automation consulting|Financial supervisory workflow software|Review workflow|Operations work queue',
'network': 'Integration|Integration and automation|Integration first|Microservices & APIs|Spring Boot microservices consulting|Enterprise architecture|Enterprise architecture consulting|Solution design|Design boundaries|Service design|API integration|Web applications and integrations',
'sliders': 'Business rules|Rule conditions|Dynamic facts|Configurable by design|Event configuration|Evaluation interface|Governed rules',
'document': 'Return catalogue|Return definitions|Structured requests|Event contracts|Draft versions|Content changes|Request quotations|Supplier quotation management software',
'clipboard': 'Approval|Approval design|Approval routing|Configurable approvals|How to automate purchase requisition approvals|Purchase requisition approval software|Preparation and attestation|Submission controls|Delivery controls|Record findings|Reporting workload|Supervisory review|Regulatory return validation software|Review submissions',
'chart': 'Ledger reporting|Prudential regulatory reporting software|Reporting and handover|Reporting schedules|Results|Recurring expense candidates|Risk-based supervision software|Risk Based Supervision|Maktronix SpendIQ|What are your subscriptions really costing you?',
'wallet': 'Finance|Integrated ERP financial management software|Provisional pricing|Estimated monthly subscriptions|Estimated annual subscriptions',
'invoice': 'Journal posting|Supplier invoices',
'calculator': 'Capital adequacy ratio calculator|Procurement automation ROI calculator',
'truck': 'Goods receipt|Goods receiving|Receiving|Receiving control|Stock movement|Supplier coordination|Plan delivery',
'factory': 'Manufacturing & enterprise operations',
'building': 'Enterprise software by industry|Industries|Local service company|Serving local businesses',
'users': 'Digital business consulting|Services|Technical leadership|Supplier sourcing',
'code': 'Custom software development|Development',
'browser': 'Website design & development|Website redesign & online visibility|Redesign and modernization',
'phone': 'Mobile-first layout',
'calendar': 'Online booking systems|Calendars and confirmations|Self-service scheduling|Studio booking',
'mail': 'Business email & domain setup|Domain and business email|Inquiry and contact flow',
'search': 'SEO & online visibility|Search-ready foundation|Estate assessment|Website review|Detect|Detected candidates',
'gear': 'Technical upkeep|Website maintenance & support',
'refresh': 'Bpm Modernization|IBM BPM modernization and BAW migration consulting|IBM BPM to BAW modernization: a practical guide|Incremental modernization|Legacy modernization|Modernization',
'pin': 'Serving local businesses',
'store': 'Neighbourhood market',
'clock': 'Order lifecycle',
'history': 'Submission history|Version governance|Governance and traceability|Traceable outcomes',
'upload': 'Regulatory return submission portal|Regulatory submissions|Upload your statements|Import',
'download': 'Reporting and handover',
'database': 'Data foundation',
'check': 'Data validation|Field checks|Corrections|Testing and delivery|Review|Result handling',
'compare': 'Compare responses|Cross-checks',
'target': 'Follow-up design|Track follow-up',
'flask': 'Fraud rule simulation software|Simulation',
'eye': 'Review submissions',
'route': 'Migration planning',
'lock': 'Governed rules',
'book': 'IBM BPM to BAW modernization: a practical guide',
'speed': 'Velocity evaluation',
'card': 'Taka Chidoda',
'payment': 'Checkout integration',
}
def normalize(label): return re.sub(r'\s+',' ',label.rstrip('→').strip()).casefold()
MAP={normalize(label):name for name,labels in GROUPS.items() for label in labels.split('|')}
CATEGORY={'enterprise automation':'workflow','fraud management':'shield','regulatory technology':'bank','software architecture':'network'}
SELECTOR='main .product, main .capability, main .industry'
def label_for(card):
    h=card.find(['h1','h2','h3','h4'])
    label=h.get_text(' ',strip=True) if h else ''
    if label=='—' or not label:
        eyebrow=card.select_one('.eyebrow')
        if eyebrow:label=eyebrow.get_text(' ',strip=True)
    if not label and card.get('data-tool'):
        label={'fraud-rules-simulator':'Fraud detection rules simulator','capital-adequacy-calculator':'Capital adequacy ratio calculator','procurement-roi-calculator':'Procurement automation ROI calculator'}.get(card['data-tool'],'Results')
    return label
def select_icon(card):
    label=normalize(label_for(card))
    if label in MAP:return MAP[label]
    eyebrow=card.select_one('.eyebrow')
    if eyebrow and normalize(eyebrow.get_text(' ',strip=True)) in CATEGORY:
        return CATEGORY[normalize(eyebrow.get_text(' ',strip=True))]
    return 'book'
def markup(name):
    return '<div class="symbol" data-card-icon="'+name+'"><svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">'+SHAPES[name]+'</svg></div>'
# Explicit section policy: icons distinguish primary offerings, not every box.
OFFERING_SECTION_IDS = {'solutions','consulting','industries','capabilities'}
OFFERING_SECTION_TITLES = {
    'digital solutions for growing businesses','more than a website.',
    'what we can deliver','interactive resources',
}

def should_keep(card):
    sec=card.find_parent('section')
    if not sec: return False
    if sec.get('id') in OFFERING_SECTION_IDS: return True
    title=sec.find(['h1','h2'])
    return bool(title and normalize(title.get_text(' ',strip=True)) in OFFERING_SECTION_TITLES)

def decorate_cards(soup):
    """Apply the same selective static layout every time content is published."""
    for card in soup.select(SELECTOR):
        if not should_keep(card):
            for icon in card.select('.symbol[data-card-icon]'):
                icon.decompose()
            for group in card.select('.card-heading-copy, .card-heading'):
                group.unwrap()
            card.attrs.pop('data-card-interactive',None)
            continue
        heading=card.find(['h1','h2','h3','h4'])
        if heading is None: continue
        name=select_icon(card)
        card['data-card-interactive']='true'
        existing=card.select_one('.symbol[data-card-icon]')
        if existing:
            existing['data-card-icon']=name
        else:
            existing=BeautifulSoup(markup(name),'html.parser').div
        if card.select_one('.card-heading'):
            # idempotent: generated pages keep one heading group, never nest it.
            continue
        eyebrow=card.find(class_='eyebrow',recursive=False)
        row=soup.new_tag('div',attrs={'class':'card-heading'})
        copy=soup.new_tag('div',attrs={'class':'card-heading-copy'})
        (eyebrow or heading).insert_before(row)
        row.append(existing.extract())
        row.append(copy)
        if eyebrow: copy.append(eyebrow.extract())
        copy.append(heading.extract())
    return soup
