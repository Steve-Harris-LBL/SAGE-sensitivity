import hashlib, json, platform, time
from pathlib import Path
H = Path(__file__).resolve().parent; p = H / 'FREEZE.json'; assert not p.exists(), 'already frozen'
names = ['PLAN.md', 'JOBS.json', 'FROZEN_MANIFEST.json', 'run_open_evening.py', 'write_authorization.py', 'ASUS_START_HERE.md', 'build_package.py']
p.write_text(json.dumps({'written': time.strftime('%Y-%m-%d %H:%M:%S'), 'machine': platform.node(), 'sha256': {n: hashlib.sha256((H / n).read_bytes()).hexdigest() for n in names}}, indent=1), encoding='utf-8'); print(p.read_text())
