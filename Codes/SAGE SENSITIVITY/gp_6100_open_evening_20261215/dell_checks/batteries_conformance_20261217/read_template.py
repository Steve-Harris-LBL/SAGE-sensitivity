import sys,zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z=zipfile.ZipFile(sys.argv[1])
r=etree.fromstring(z.read('word/document.xml'),etree.XMLParser(resolve_entities=False))
out=[]
for p in r.iter(W+'p'):
    s=p.find(W+'pPr/'+W+'pStyle'); t=''.join(x.text or '' for x in p.iter(W+'t'))
    if t.strip(): out.append(f"[{s.get(W+'val') if s is not None else ''}] {t}")
open(sys.argv[2],'w',encoding='utf-8').write('\n'.join(out)); print(len(out))
