"""Citation order, reference list and cross-reference checks on the accepted view."""
import re
from extract import load
for tag,f in (('main','copies/SAGE sensitivity companion.docx'),('si','copies/SAGE sensitivity companion SI.docx')):
    z,root,items=load(f); print('=======',tag)
    nref=next((i for i,it in enumerate(items) if it['text'].strip().upper() in('REFERENCES','S16. SUPPLEMENTARY REFERENCES')),len(items))
    # citations = superscript text groups in order
    order=[];nonfield=[];groups=[]
    for i,it in enumerate(items[:nref]):
        g='';en=False
        def flush():
            global g
        rs=it['runs']+[('',False,False,None,False)]
        for t,sup,enf,sz,m in rs:
            if sup and t.strip(): g+=t; en=en or enf; continue
            if g:
                if re.fullmatch(r'[\d,\s\-–]+',g.strip()): groups.append((i,g.strip(),en,it['table'],it['style'],it['text'][:40]))
                else: nonfield.append((i,g,it['text'][:30]))
                g='';en=False
    for i,g,en,tb,st,tx in groups:
        for part in re.split(r',',g.replace(' ','')):
            if not part: continue
            m=re.match(r'(\d+)[\-–](\d+)$',part)
            ns=range(int(m[1]),int(m[2])+1) if m else [int(part)] if part.isdigit() else []
            for n in ns:
                if n not in order: order.append(n)
    print('groups',len(groups)); 
    for g in groups: print('  ',g)
    print('other superscripts',nonfield[:20])
    print('first-appearance order ok:',order==sorted(order),'n',len(order),'max',max(order,default=None),'missing',[n for n in range(1,max(order,default=0)+1) if n not in order])
    # cross refs
    for kind in ('Figure','Table'):
        for pref in ('','S'):
            seen=[];first={}
            for i,it in enumerate(items[:nref]):
                for m in re.finditer(r'(main\s+|Supplementary\s+)?'+kind+r's?\s+((?:S?\d+)(?:(?:\s*(?:,|and|to|–|-)\s*)(?:S?\d+))*)',it['text']):
                    nums=re.findall(r'S?\d+',m[2])
                    if ' to ' in m[2] and len(nums)==2:
                        a,b=[int(x.strip('S')) for x in nums]; nums=[nums[0][:1].replace(nums[0][:1],'S') +str(k) if nums[0].startswith('S') else str(k) for k in range(a,b+1)]
                    for n in nums:
                        if (pref=='S')!=n.startswith('S'): continue
                        cap=it['text'].lstrip().startswith(kind+' '+n+'.')
                        lab=(m[1] or '')+kind+' '+n
                        if (n not in first) and not cap: first[n]=(i,lab,it['text'][:45])
                        if cap: first.setdefault('caption '+n,(i,'CAPTION',it['text'][:45]))
            print(kind,pref or 'main-numbered')
            for k,v in first.items(): print('    ',k,v)
    secs=[]
    for i,it in enumerate(items[:nref]):
        for m in re.finditer(r'Sections?\s+(S\d+(?:(?:,\s*| and |, and | to )S\d+)*)',it['text']): secs.append((i,m[1]))
    print('S-sections cited',secs)
