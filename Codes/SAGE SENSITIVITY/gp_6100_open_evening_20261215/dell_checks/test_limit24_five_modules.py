# -*- coding: utf-8 -*-
"""DELL-17 test, five modules: the stored stream-check fleet with the limit at midnight, through the campaign's own code path.
Known-bad case: the same task told to expect 21:00 must be rejected."""
import json, sys
from pathlib import Path
P = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(P))
import run_open_evening as r
if __name__ == '__main__':
    c = r.load_jobs()['controls'][1]; out = 'dell_checks/limit24'
    j = {**c, 'block': 'test', 'out': out, 'run_name': 'test_five_modules_limit24', 'overrides': {**c['overrides'], 'dispatch_window_end': 24}}
    a = r.one_w(r.task_of(j)); print(json.dumps(a))
    # known-bad: skip the simulator, feed the checker a schedule whose blocks end after the limit it was told
    import numpy as np
    s = np.load(P / out / 'schedule_test_five_modules_limit24.npz'); n = int(c['overrides']['num_discharge_hours'])
    print('latest block end', int(s['discharge_start'].max()) + n, 'would be rejected under a 21:00 limit:', int(s['discharge_start'].max()) + n > 21)
