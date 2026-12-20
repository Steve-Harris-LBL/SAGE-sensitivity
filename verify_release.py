"""Check unzipped data archives against MANIFEST_DATA.csv (size and SHA-256).

Usage: python verify_release.py PATH_TO_UNZIPPED_DATA
PATH_TO_UNZIPPED_DATA is the folder that contains Codes/. Only the files of the
archives present are checked; a missing archive is reported, not failed.
Standard library only.
"""
import csv, hashlib, sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
man = Path(__file__).with_name('MANIFEST_DATA.csv')
seen = {}; bad = []
for row in csv.DictReader(open(man, newline='', encoding='utf-8')):
    p = root / row['path']
    part = seen.setdefault(row['part'], [0, 0, 0])
    if not p.is_file():
        part[2] += 1; continue
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    if p.stat().st_size == int(row['bytes']) and h.hexdigest() == row['sha256']:
        part[0] += 1
    else:
        part[1] += 1; bad.append(row['path'])
for k, (good, wrong, absent) in seen.items():
    print(f'{k}: {good} match, {wrong} differ, {absent} absent')
for b in bad[:50]:
    print('DIFFERS', b)
sys.exit(1 if bad else 0)
