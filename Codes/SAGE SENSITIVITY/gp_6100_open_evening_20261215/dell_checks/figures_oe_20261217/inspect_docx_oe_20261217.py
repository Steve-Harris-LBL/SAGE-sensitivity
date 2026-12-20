"""Extract media from the copied live docx files and list every drawing (rId, target, docPr, extent, alt text)."""
import sys, zipfile, hashlib, re, json, os
from lxml import etree
from PIL import Image
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
'a':'http://schemas.openxmlformats.org/drawingml/2006/main','pic':'http://schemas.openxmlformats.org/drawingml/2006/picture',
'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
out={}
for tag,path,dest in [('main','source/live_main_8167ec8f.docx','media_main'),('si','source/live_si_e7e58edc.docx','media_si')]:
    z=zipfile.ZipFile(path); os.makedirs(dest,exist_ok=True)
    rels=etree.fromstring(z.read('word/_rels/document.xml.rels'))
    rid2t={r.get('Id'):r.get('Target') for r in rels}
    for n in z.namelist():
        if n.startswith('word/media/'):
            open(os.path.join(dest,os.path.basename(n)),'wb').write(z.read(n))
    doc=etree.fromstring(z.read('word/document.xml'))
    rows=[]
    for d in doc.iter('{%s}drawing'%NS['w']):
        dp=d.find('.//wp:docPr',NS); ext=d.find('.//wp:extent',NS); bl=d.find('.//a:blip',NS)
        rid=bl.get('{%s}embed'%NS['r']) if bl is not None else None
        t=rid2t.get(rid); fn=os.path.join(dest,os.path.basename(t)) if t else None
        par=d.getparent()
        while par is not None and par.tag!='{%s}p'%NS['w']: par=par.getparent()
        # ancestors: ins/del?
        anc=[etree.QName(a).localname for a in d.iterancestors()]
        # next paragraph text (caption)
        nxt=par.getnext(); cap=''
        for _ in range(3):
            if nxt is None: break
            cap=''.join(nxt.itertext()).strip()
            if cap: break
            nxt=nxt.getnext()
        im=Image.open(fn) if fn else None
        rows.append(dict(rid=rid,target=t,docPr_id=dp.get('id'),name=dp.get('name'),descr=dp.get('descr'),title=dp.get('title'),
            cx=ext.get('cx'),cy=ext.get('cy'),px=im.size if im else None,sha=hashlib.sha256(open(fn,'rb').read()).hexdigest() if fn else None,
            in_ins='ins' in anc,in_del='del' in anc,inline=d.find('wp:inline',NS) is not None,caption=cap[:120]))
    out[tag]=rows
    for r in rows: print(tag,json.dumps(r,ensure_ascii=False))
json.dump(out,open('drawings_live_20261217.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
