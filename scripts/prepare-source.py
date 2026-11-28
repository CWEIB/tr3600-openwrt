#!/usr/bin/env python3
"""Apply the pinned local OpenWrt series; no network or router access."""
import argparse, json, subprocess
from pathlib import Path
repo = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('source', type=Path)
p.add_argument('--profile',choices=['historical','integrity-v2','kernel-6.18.64'],default='historical')
a = p.parse_args()
src = a.source.resolve()
def git(*args):
    return subprocess.check_output(['git', '-C', str(src), *args], text=True).strip()
lock = json.loads((repo/'configs/sources.lock.json').read_text())
candidate = a.profile == 'kernel-6.18.64'
base = lock['kernel_candidate' if candidate else 'openwrt']['base_commit']
if git('rev-parse', 'HEAD') != base:
    raise SystemExit('Wrong OpenWrt base commit; no files changed')
if git('status', '--porcelain'):
    raise SystemExit('Source tree is not clean; no files changed')
series = 'series-v2' if a.profile == 'integrity-v2' else 'series'
series_path = repo / (lock['kernel_candidate']['series'] if candidate else 'patches/openwrt/' + series)
for name in series_path.read_text(encoding='utf-8').splitlines():
    patch = repo/'patches/openwrt'/name
    # One additional GL.iNet board follows the insertion point on the pinned 6.18.64 base.
    context = ['-C1'] if candidate and name == '0001-device-support.patch' else []
    subprocess.run(['git','-C',str(src),'apply',*context,'--check',str(patch)],check=True)
    subprocess.run(['git','-C',str(src),'apply',*context,str(patch)],check=True)
    print('APPLIED', name)
print('Source prepared; review git diff before building. No commit created.')
