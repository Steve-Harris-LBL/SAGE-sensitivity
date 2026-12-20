"""Recount saved observations/predictions on DELL-17; no fits or simulations."""
from pathlib import Path
import csv, hashlib, json

O=Path(__file__).resolve().parent
S=O.parents[1]
F=S/'gp_6100_total_loss_20260929/fits/first_block_20261003_094347'
fleet=O.parent/'review_loop2_20261003/verify/v1_fleet_table.csv'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=list(csv.DictReader(fleet.open(encoding='utf-8-sig',newline='')))
out={'provenance':{'machine':'DELL-17','kind':'Original archived predictions; direct recount only','sources':{str(fleet):sha(fleet)}}}
for arm in ['static','evolving']:
 out[arm]={}
 for response in ['rmst','p05','frac_op','sd']:
  path=F/f'fit_{arm}_{response}_final.json'
  m=load(path)['held_pred']['m']
  assert len(m)==60
  r={'n':len(m),'below_zero':sum(x<0 for x in m),'min':min(m),'max':max(m)}
  if response!='sd':
   upper=1 if response=='frac_op' else 25
   r.update(upper_limit=upper,above_upper=sum(x>upper for x in m))
  else:r['bound_checked']='Nonnegativity only; no upper-bound assertion'
  out[arm][response]=r
  out['provenance']['sources'][str(path)]=sha(path)
 tr=[r for r in rows if r['arm']==arm and r['role']=='tr' and int(float(r['index']))<600]
 assert len(tr)==600
 out[arm]['majority_operating_training']=sum(float(r['frac_operating_at_horizon'])>0.5 for r in tr)
assert [out[a]['p05']['above_upper'] for a in ['static','evolving']]==[5,7]
assert [out[a]['sd']['below_zero'] for a in ['static','evolving']]==[6,8]
assert [out[a]['majority_operating_training'] for a in ['static','evolving']]==[204,228]
(O/'archive_counts.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('Archive counts verified: p05 above 25 = 5/7; spread below 0 = 6/8; majority operating = 204/228.')
