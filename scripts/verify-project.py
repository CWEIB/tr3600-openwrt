#!/usr/bin/env python3
"""Offline integrity, Markdown links and publication-boundary checks."""
import hashlib, json, re, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
errors=[]
manifest_names=set()
for row in (root/'configs/project-sha256.txt').read_text().splitlines():
    digest,name=row.split('  ',1)
    if name in manifest_names or Path(name).is_absolute() or '..' in Path(name).parts:
        errors.append('invalid manifest path: '+name)
        continue
    manifest_names.add(name)
    f=root/name
    if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=digest:
        errors.append('hash mismatch: '+name)
json.loads((root/'configs/sources.lock.json').read_text())
for p in [root/'README.md',* (root/'docs').glob('*.md')]:
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
        if '://' not in link and not (p.parent/link.split('#')[0]).exists():
            errors.append('broken link: '+link)
tracked=subprocess.check_output(['git','-C',str(root),'ls-files','--cached','-z']).decode().split('\0')
tracked_names=set(filter(None,tracked))
if manifest_names != tracked_names-{'configs/project-sha256.txt'}:
    errors.append('manifest/tracked file coverage differs')
for name in sorted(tracked_names):
    if name.split('/')[0] in {'work','outputs','lfs'} or Path(name).suffix in {'.bin','.apk','.pem','.gz'}:
        errors.append('private or binary tracked: '+name)
    if (root/name).is_symlink():
        errors.append('tracked symlink: '+name)
        continue
    if (root/name).is_file() and name != 'scripts/verify-project.py':
        text=(root/name).read_text(encoding='utf-8')
        if re.search(r'BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY|TR3600_SSH_PASSWORD|rollout-2026|19366',text):
            errors.append('local credential/path marker: '+name)
if errors:
    raise SystemExit('\n'.join(errors))
print('PASS: integrity, local links and tracked publication boundaries')
