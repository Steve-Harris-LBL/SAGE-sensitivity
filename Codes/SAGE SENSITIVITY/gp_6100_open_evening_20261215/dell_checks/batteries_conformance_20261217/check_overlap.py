"""Shared word runs (10 words or more) between the two manuscripts and the model paper, read-only."""
import re
from extract import load
M='../../../../SAGE/SAGE.docx'
def words(t): return re.findall(r"[a-z0-9.%°$']+",t.lower())
def body(f):
    P=[i['text'] for i in load(f)[2]]
    k=next((n for n,t in enumerate(P) if re.fullmatch(r'\s*(S16\. )?(supplementary )?references\s*',t,re.I)),len(P)); return P[:k]
mp=body(M); print('model paper paragraphs',len(mp),'words',sum(len(words(t)) for t in mp))
N=10; sh=set()
for t in mp:
    w=words(t); sh|={tuple(w[i:i+N]) for i in range(len(w)-N+1)}
for tag,f in (('main','copies/SAGE sensitivity companion.docx'),('si','copies/si_installed_during_check/SAGE sensitivity companion SI.docx')):
    tot=hit=0
    for k,t in enumerate(body(f)):
        w=words(t); mark=[False]*len(w)
        for i in range(len(w)-N+1):
            if tuple(w[i:i+N]) in sh: mark[i:i+N]=[True]*N
        tot+=len(w); hit+=sum(mark); i=0
        while i<len(w):
            if mark[i]:
                j=i
                while j<len(w) and mark[j]: j+=1
                print(tag,k,j-i,' '.join(w[i:j])[:230]); i=j
            else: i+=1
    print(tag,'words in shared runs',hit,'of',tot,'%.2f%%'%(100*hit/tot))
