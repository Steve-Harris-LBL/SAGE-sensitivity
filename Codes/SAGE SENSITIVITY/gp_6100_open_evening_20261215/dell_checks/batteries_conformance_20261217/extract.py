"""Accepted-view extraction from the docx copies. Read-only on the copies."""
import zipfile,re,json,sys,os
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
WP='{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
SKIP={W+'del',W+'moveFrom'}
def accepted(el):
    for a in el.iterancestors():
        if a.tag in SKIP: return False
    return True
def runs(p):
    """(text, superscript, inside_field_result, size) for accepted runs"""
    out=[]; st=globals()['FSTATE']
    for el in p.iter(W+'fldChar',W+'instrText',W+'t',W+'tab',W+'noBreakHyphen',M+'t'):
        ok=accepted(el)
        if el.tag==W+'fldChar':
            ty=el.get(W+'fldCharType')
            if ty=='begin': st.append(['',False])
            elif ty=='separate' and st: st[-1][1]=True
            elif ty=='end' and st: st.pop()
            continue
        if el.tag==W+'instrText':
            if st: st[-1][0]+=el.text or ''
            continue
        if not ok: continue
        if el.tag==W+'tab': t='\t'
        elif el.tag==W+'noBreakHyphen': t='-'
        else: t=el.text or ''
        r=el.getparent(); rp=r.find(W+'rPr') if r is not None else None
        sup=rp is not None and rp.find(W+'vertAlign') is not None and rp.find(W+'vertAlign').get(W+'val')=='superscript'
        sz=rp.find(W+'sz').get(W+'val') if rp is not None and rp.find(W+'sz') is not None else None
        en=any('EN.CITE' in f[0] and f[1] for f in st)
        out.append((t,sup,en,sz,el.tag==M+'t'))
    return out
def load(path):
    global FSTATE; FSTATE=[]
    z=zipfile.ZipFile(path); root=etree.fromstring(z.read('word/document.xml'))
    rels={r.get('Id'):r.get('Target') for r in etree.fromstring(z.read('word/_rels/document.xml.rels'))}
    body=root.find(W+'body'); items=[]
    for p in body.iter(W+'p'):
        if not accepted(p): continue
        intab=any(a.tag==W+'tbl' for a in p.iterancestors())
        st=p.find(W+'pPr/'+W+'pStyle'); rs=runs(p); figs=[]
        for d in p.iter(W+'drawing'):
            if not accepted(d): continue
            ext=d.find('.//'+WP+'extent'); bl=d.find('.//'+A+'blip')
            docpr=d.find('.//'+WP+'docPr')
            figs.append((rels.get(bl.get(R+'embed')) if bl is not None else None,int(ext.get('cx'))/914400,int(ext.get('cy'))/914400,docpr.get('descr') if docpr is not None else None))
        items.append(dict(style=st.get(W+'val') if st is not None else '',table=intab,runs=rs,text=''.join(r[0] for r in rs),figs=figs,omml=len(list(p.iter(M+'oMath')))))
    return z,root,items
if __name__=='__main__':
    for tag,f in (('main','copies/SAGE sensitivity companion.docx'),('si','copies/SAGE sensitivity companion SI.docx')):
        z,root,items=load(f)
        print('=====',tag,'paragraphs',len(items))
        for k in ('ins','del','moveFrom','commentReference','vanish','lnNumType','footnoteReference','headerReference','footerReference','tbl'):
            print(' ',k,len(list(root.iter(W+k))),end=';')
        print('  oMath',len(list(root.iter(M+'oMath'))),' drawings',len(list(root.iter(W+'drawing'))), 'pict',len(list(root.iter(W+'pict'))))
        for s in root.iter(W+'sectPr'):
            g=s.find(W+'pgSz'); m=s.find(W+'pgMar'); c=s.find(W+'cols'); print('  page',dict(g.attrib) if g is not None else None, c.attrib if c is not None else None)
        app=z.read('docProps/app.xml').decode(); print('  ',re.findall(r'<(Pages|Words)>(\d+)',app))
        with open(tag+'_accepted_paragraphs.txt','w',encoding='utf-8') as h:
            for i,it in enumerate(items):
                h.write(f"{i}\t{it['style']}\t{'T' if it['table'] else 'P'}\t{it['text']}\n")
        for it in items:
            for fg in it['figs']: print('  fig',fg)
        print('  equations paras:',[it['text'][:60] for it in items if it['omml']][:20])
        media=[n for n in z.namelist() if 'media' in n]; print('  media',[(n,z.getinfo(n).file_size) for n in media])
        st={}
        for it in items: st[it['style']]=st.get(it['style'],0)+1
        print('  styles',st)
