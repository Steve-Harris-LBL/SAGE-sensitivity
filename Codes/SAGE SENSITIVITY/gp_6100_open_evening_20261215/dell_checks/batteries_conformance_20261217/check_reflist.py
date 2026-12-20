import re,zipfile
from extract import load
z,root,items=load('copies/SAGE sensitivity companion.docx')
refs=[it for it in items if it['style']=='EndNoteBibliography']
print(len(refs)); nodoi=[];iss=[];seen={}
for it in refs:
    t=it['text']; n=int(re.match(r'\((\d+)\)',t)[1])
    if not re.search(r'10\.\d{4,}/',t): nodoi.append(n)
    if re.search(r'\d+\s\(\d+(-\d+)?\),',t): iss.append(n)
    key=re.sub(r'\W','',t[4:60].lower()); 
    if key in seen: print('dup',n,seen[key])
    seen[key]=n
    ys=re.findall(r'\b(19|20)\d\d\b',t)
    na=t.count(';')
print('no DOI',len(nodoi),nodoi); print('issue number shown',len(iss),iss)
print('number format sample:',repr(refs[0]['text'][:12]),repr(refs[9]['text'][:12]))
print('DOIs with odd capitals',[int(re.match(r'\((\d+)\)',it['text'])[1]) for it in refs if re.search(r'10\.1016/j\.[A-Z]',it['text'])])
for f in ('SAGE sensitivity companion','SAGE sensitivity companion SI'):
    z,root,items=load(f'copies/{f}.docx')
    print('headings:',[it['text'] for it in items if it['style'].startswith('Heading')])
    for n in z.namelist():
        if re.search(r'word/(header|footer)\d*\.xml',n): print(n,re.sub(r'<[^>]+>',' ',z.read(n).decode('utf8'))[:200].split())
# plain-text maths in SI: are subscripts applied?
