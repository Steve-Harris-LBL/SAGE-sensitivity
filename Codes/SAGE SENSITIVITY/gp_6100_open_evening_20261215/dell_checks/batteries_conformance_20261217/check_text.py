import re,collections
from extract import load,W
from lxml import etree
def wc(t): return len(t.split())
sa=open('../../../_ops/manuscript_review_20261214/short_abstract_20261214.txt',encoding='utf-8').read().strip()
for tag,f in (('main','copies/SAGE sensitivity companion.docx'),('si','copies/SAGE sensitivity companion SI.docx')):
    z,root,items=load(f); print('=======',tag)
    T=[it['text'] for it in items]
    if tag=='main':
        i=next(k for k,t in enumerate(T) if t.strip().upper().startswith('ABSTRACT'))
        for t in T[i:i+4]:
            if t.strip(): print('ABS para words',wc(t),t[:60])
        print('short abstract words',wc(sa),'chars',len(sa)); 
        print('numbers in short:',re.findall(r'\$?\d[\d,.]*\d%?|\b\d\b|\d+-year|\d\d:\d\d',sa))
    # table font size / borders
    sty=etree.fromstring(z.read('word/styles.xml')); d=sty.find('.//'+W+'docDefaults'); print('default sz',[e.get(W+'val') for e in d.iter(W+'sz')],[ (e.get(W+'ascii'),e.get(W+'asciiTheme')) for e in d.iter(W+'rFonts')])
    ts=collections.Counter(r[3] for it in items if it['table'] for r in it['runs'] if r[0].strip()); print('table half-point sizes',ts)
    bs=collections.Counter(r[3] for it in items if not it['table'] for r in it['runs'] if r[0].strip()); print('body half-point sizes',bs)
    # caption placement relative to table and figure
    body=root.find(W+'body'); seq=[]
    for el in body:
        if el.tag==W+'tbl': seq.append('TABLE')
        elif el.tag==W+'p':
            t=''.join(x.text or '' for x in el.iter(W+'t') if not any(a.tag==W+'del' for a in x.iterancestors()))
            if any(not any(a.tag==W+'del' for a in dr.iterancestors()) for dr in el.iter(W+'drawing')): seq.append('DRAWING')
            if re.match(r'(Table|Figure) S?\d+\.',t): seq.append('CAP '+t[:10])
            elif t.strip(): seq.append('p')
    out=[s for s in seq]; s2=[]
    for a in out:
        if a=='p' and s2 and s2[-1].startswith('p'): continue
        s2.append(a)
    print(s2)
    ref=next((k for k,t in enumerate(T) if t.strip().upper() in('REFERENCES','S16. SUPPLEMENTARY REFERENCES')),len(T))
    txt=T[:ref]
    print('words main body to references',sum(wc(t) for t in txt))
    def show(name,pat,fl=0,n=40):
        hits=[(k,t[:25],m.group(0)) for k,t in enumerate(txt) for m in re.finditer(pat,t,fl)]
        print(f'-- {name}: {len(hits)}',hits[:n])
    show('5+ digits without comma',r'(?<![\d.,/_\-])\d{5,}(?![\d_])')
    show('4 digits no comma',r'(?<![\d.,/_\-])\d{4}(?![\d_,])')
    show('4 digits with comma',r'(?<![\d,])\d,\d{3}(?![\d,])',n=15)
    show('hyphen range',r'\d\s?-\s?\d')
    show('hyphen as minus',r'(?<![\w\d])-\d')
    show('no space unit',r'\d(?:kWh|kW|MW|MWh|°C|h)\b')
    show('percent with space',r'\d\s%')
    show('e.g./i.e.',r'\b(e\.g\.|i\.e\.|et al\.)(?!,)')
    show('em dash',r'—')
    show('Fig./Tab.',r'\b(Fig|Tab|Eq)s?\.')
    show('Equation cites',r'Equations?\s+\(?S?\d+\)?')
    show('data not shown',r'not shown|unpublished|personal communication',re.I)
    show('placeholders',r'\{[^}]*\}|must be completed|TBD|XXX|not yet been')
    show('plain-text math',r'\^|sqrt')
    show('acronyms',r'\b[A-Z][A-Za-z]*[A-Z]{1,}[A-Za-z\-0-9]*\b',n=0)
    ac=collections.Counter(m for t in txt for m in re.findall(r'\b[A-Z][A-Z0-9a-z]*[A-Z][A-Za-z]*\b',t)); print('   ',ac)
    show('panels',r'left panel|right panel|upper|lower panel|panel',re.I)
    show('software versions',r'(gpCAM|Python|NumPy|SciPy|Sobol|L-BFGS-B|scikit)[^.]{0,25}?version [\d.]+|gpCAM version [\d.]+|Python|SciPy|NumPy')
    show('digits 0-9 as numerals',r'(?<![\d.,$\-−/:])\b[2-9]\b(?=\s+(?:[a-z]{3,}))')
