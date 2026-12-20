# -*- coding: utf-8 -*-
"""Writes LAUNCH_AUTHORIZED.json. Run on STEVE_ASUS only after Steve has typed his yes in the Asus chat; --words is his text, verbatim."""
import argparse, hashlib, json, platform, time
from pathlib import Path
H = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument('--words', required=True); ap.add_argument('--session', required=True, help='name of the Asus chat'); a = ap.parse_args()
if platform.node().upper() != 'STEVE_ASUS': raise SystemExit('REFUSING: the authorization is written on STEVE_ASUS, from words typed in that chat')
if len(a.words.strip()) < 3: raise SystemExit('REFUSING: no words given')
p = H / 'LAUNCH_AUTHORIZED.json'
if p.exists(): raise SystemExit('LAUNCH_AUTHORIZED.json already exists')
p.write_text(json.dumps({'steve_words_typed_in_the_asus_chat': a.words, 'asus_session': a.session, 'freeze_sha256': hashlib.sha256((H / 'FREEZE.json').read_bytes()).hexdigest(),
                         'written': time.strftime('%Y-%m-%d %H:%M:%S'), 'machine': platform.node()}, indent=1), encoding='utf-8'); print(p.read_text(encoding='utf-8'))
