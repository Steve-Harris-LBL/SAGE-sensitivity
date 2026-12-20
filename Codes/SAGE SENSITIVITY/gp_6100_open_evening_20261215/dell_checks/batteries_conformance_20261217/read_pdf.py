import sys,fitz
d=fitz.open(sys.argv[1]); open(sys.argv[2],'w',encoding='utf-8').write('\n'.join(f'=== p{i+1}\n'+p.get_text() for i,p in enumerate(d))); print(len(d))
