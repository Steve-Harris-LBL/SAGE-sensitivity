import glob, json
from pathlib import Path
S = Path(__file__).resolve().parents[2]; G='gp_6100_total_loss_20260929'; L=G+'/asus_lane_sage27/'; s=set(); n=0
for p in (G+'/runs_static/summary_*.json', G+'/validation_20261003/runs_static/summary_*.json', '_ops/calendar_shape_20261003/v2/runs_static/summary_*.json', L+'cost_accuracy_20261005/runs_static/summary_*.json', L+'checks_20261005_2300/item2_fleets/*/runs_static/summary_*.json'):
    for f in glob.glob(str(S/p)): s.add(json.load(open(f,encoding='utf-8'))['overrides']['random_seed']); n+=1
print('static fleets', n, 'environments', len(s))
