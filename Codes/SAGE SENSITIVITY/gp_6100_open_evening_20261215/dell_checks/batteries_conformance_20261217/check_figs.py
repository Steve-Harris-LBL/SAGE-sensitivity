import os,io
from PIL import Image
from extract import load
os.makedirs('figs',exist_ok=True)
for tag,f in (('main','copies/SAGE sensitivity companion.docx'),('si','copies/SAGE sensitivity companion SI.docx')):
    z,root,items=load(f)
    for it in items:
        for n,cx,cy,alt in it['figs']:
            b=z.read('word/'+n); im=Image.open(io.BytesIO(b)); open(f"figs/{tag}_{os.path.basename(n)}",'wb').write(b)
            print(tag,n,im.size,im.mode,im.info.get('dpi'),'placed %.2f x %.2f in'%(cx,cy),'effective dpi %.0f'%(im.size[0]/cx))
