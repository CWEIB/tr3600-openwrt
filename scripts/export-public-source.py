#!/usr/bin/env python3
"""Export explicitly tracked source to a new directory, omitting private experiments."""
import argparse,hashlib,subprocess
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args()
dst=a.destination.resolve()
if dst.exists():raise SystemExit('Destination exists; stop rather than overwrite')
files=subprocess.check_output(['git','-C',str(repo),'ls-files','-z']).decode().split('\0')
dst.mkdir(parents=True)
excluded=[]
for name in filter(None,files):
 if name.startswith('patches/experimental/') or name=='configs/project-sha256.txt':excluded.append(name);continue
 f=repo/name
 if f.is_symlink() or not f.is_file():raise SystemExit('Not a regular source file: '+name)
 target=dst/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(f.read_bytes())
p=dst/'README.md';s=p.read_text(encoding='utf-8').replace('| patches/experimental/ | RM520N Raw-IP 候选差异，未进入默认构建 |','| patches/experimental/ | 本地实验差异未公开；固件使用锁定的原版 QModem |');p.write_text(s,encoding='utf-8',newline='\n')
# Keep the optional QModem comparison honest in this public export.
p=dst/'scripts/check-patch-series.py';s=p.read_text();s=s.replace("if a.qmodem:check(a.qmodem,lock['qmodem']['commit'],[repo/'patches/experimental/qmodem-rm520n-rawip.patch'])", "if a.qmodem:\n    raise SystemExit('Private experiment is not included in this public source export')");p.write_text(s,encoding='utf-8',newline='\n')
# Provide a public integrity manifest independent of local private history.
rows=[]
for f in sorted(dst.rglob('*')):
 if f.is_file():rows.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(dst).as_posix())
(dst/'configs/project-sha256.txt').write_text('\n'.join(rows)+'\n',encoding='utf-8',newline='\n')
print('PUBLIC_SOURCE_EXPORTED',len(rows),'files; omitted local experiment')
