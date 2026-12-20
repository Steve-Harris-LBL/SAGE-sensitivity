# DATED COPY (oe_20261217) of SAGE SENSITIVITY/_ops/review3_response_20261003/verify_archive_counts.py
# original sha256 9af6c78411a134182683e079d4fd9be54fe82ad7bccb095729c6ad57326d4a11
# Only the path constants listed in DATED_COPIES.json were changed; every other line is the original's.
"""Recount saved observations/predictions on DELL-17; no fits or simulations."""
from pathlib import Path
import csv, hashlib, json

import os  # oe_20261217
O=Path(os.environ['OE_OUT'])  # oe_20261217: output folder
S=Path(os.environ['OE_SENS'])
F=Path(os.environ['OE_FIT'])  # oe_20261217: registered-rule fit archive
fleet=Path(os.environ['OE_FLEET_TABLE'])  # oe_20261217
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
out['october_assertions_oe_20261217']={'p05_above_upper_5_7':[out[a]['p05']['above_upper'] for a in ['static','evolving']]==[5,7],'sd_below_zero_6_8':[out[a]['sd']['below_zero'] for a in ['static','evolving']]==[6,8],'majority_204_228':[out[a]['majority_operating_training'] for a in ['static','evolving']]==[204,228]}  # oe_20261217: recorded, not asserted
(O/'archive_counts.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('Archive counts written (oe_20261217):', json.dumps({a: out[a]['majority_operating_training'] for a in ['static','evolving']}), out['october_assertions_oe_20261217'])
