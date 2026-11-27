#!/usr/bin/env python3
"""Refresh checksums of explicitly tracked project files (after git add)."""
import hashlib, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
manifest='configs/project-sha256.txt'
names=subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode('utf-8').split('\0')
rows=[]
for name in sorted(filter(None,names)):
    if name==manifest:continue
    p=root/name
    if p.is_symlink() or not p.is_file():raise SystemExit('Not a regular tracked file: '+name)
    rows.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name)
(root/manifest).write_text('\n'.join(rows)+'\n',encoding='utf-8',newline='\n')
print('MANIFEST_UPDATED',len(rows))
