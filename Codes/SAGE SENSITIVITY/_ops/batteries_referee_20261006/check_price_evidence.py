from pathlib import Path
import csv,json,hashlib,statistics
H=Path(__file__).resolve().parent; S=H.parents[1]
P=S/'gp_6100_total_loss_20260929/asus_lane_sage27/price_summaries'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out={'scope':'Arithmetic check of archived per-seed regenerated price summaries, not rerunning the environment generator; these seeds are holdouts, not the training settings of Table 4.','arms':{}}
for arm in ('static','evolving'):
 p=P/f'price_summaries_{arm}.csv'; q=P/f'PRICE_SUMMARIES_{arm}.json'
 with p.open(newline='',encoding='utf-8-sig') as f:rows=[r for r in csv.DictReader(f) if r['source']!='bundle_reference']
 summary=json.loads(q.read_text(encoding='utf-8'))
 a=summary['arms'][arm]; c=a['campaign_seeds']
 assert all(r['source'].startswith('val_') for r in rows)
 assert len(rows)==c['n']
 assert all(r['notebook_sha256']==a['notebook_sha256'] for r in rows)
 assert summary['coordinate_check']['all_identical']
 checked={}
 for key in ('price_mean_usd_per_mwh','daily_spread_mean_usd_per_mwh'):
  value=statistics.mean(float(r[key]) for r in rows)
  assert abs(value-c[key]['mean'])<1e-10
  checked[key]=value
 out['arms'][arm]={'seed_count':len(rows),'means':checked,'csv':str(p),'csv_sha256':sha(p),'summary_sha256':sha(q),'notebook_sha256':a['notebook_sha256'],'coordinate_check_in_saved_record':True}
(H/'PRICE_EVIDENCE.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
