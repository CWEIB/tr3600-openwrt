#!/usr/bin/env python3
"""Reconstruct historical sources, apply candidate and optionally run fixture tests."""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('openwrt',type=Path)
parser.add_argument('qmodem',type=Path,nargs='?')
parser.add_argument('--fwtool',type=Path)
parser.add_argument('--historical-digests',type=Path)
parser.add_argument('--jsonfilter',type=Path)
parser.add_argument('--busybox',type=Path)
a=parser.parse_args()
lock=json.loads((repo/'configs/sources.lock.json').read_text(encoding='utf-8'))
def apply(dest,patch):
    subprocess.run(['git','-C',str(dest),'apply','--check',str(patch)],check=True)
    subprocess.run(['git','-C',str(dest),'apply',str(patch)],check=True)
    print('APPLY_OK',patch.name,flush=True)
def check(tree,base,patches,expected=None,candidate=False):
    names=set()
    for patch in patches:
        for line in patch.read_text(encoding='utf-8').splitlines():
            if line.startswith('+++ b/'):names.add(line[6:])
    with tempfile.TemporaryDirectory(prefix='tr3600-patch-check-') as temp:
        dest=Path(temp)
        subprocess.run(['git','init','-q',str(dest)],check=True)
        for name in names:
            old=subprocess.run(['git','-C',str(tree),'show',base+':'+name],capture_output=True)
            if old.returncode==0:
                f=dest/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(old.stdout)
        for patch in patches:apply(dest,patch)
        for name in names:
            if expected and (a.historical_digests or subprocess.run(['git','-C',str(tree),'cat-file','-e',expected+':'+name],capture_output=True).returncode):
                import hashlib
                digests=json.loads((a.historical_digests or repo/'configs/historical-source-sha256.json').read_text())
                if hashlib.sha256((dest/name).read_bytes()).hexdigest()!=digests[name]:
                    raise SystemExit('Historical reconstructed digest mismatch: '+name)
                continue
            want=subprocess.check_output(['git','-C',str(tree),'show',expected+':'+name]) if expected else (tree/name).read_bytes()
            if (dest/name).read_bytes().replace(b'\r\n',b'\n') != want.replace(b'\r\n',b'\n'):
                raise SystemExit('Reconstruction mismatch: '+name)
        print('RECONSTRUCTED',len(names),'historical files',flush=True)
        if candidate:
            platform='target/linux/mediatek/filogic/base-files/lib/upgrade/platform.sh'
            image='target/linux/mediatek/image/filogic.mk'
            basecopy=dest/'generation-base';basecopy.mkdir()
            (basecopy/'platform.sh').write_bytes((dest/platform).read_bytes())
            (basecopy/'filogic.mk').write_bytes((dest/image).read_bytes())
            subprocess.run([sys.executable,str(repo/'scripts/generate-integrity-patch.py'),str(basecopy),'--check'],check=True)
            apply(dest,repo/'patches/openwrt/0006-dualslot-integrity-v2.patch')
            helper=dest/'target/linux/mediatek/filogic/base-files/lib/upgrade/tr3600-integrity.sh'
            if helper.read_bytes() != (repo/'src/upgrade/tr3600-integrity.sh').read_bytes():
                raise SystemExit('Candidate helper/source mismatch')
            if a.fwtool or a.jsonfilter:
                if not (a.fwtool and a.jsonfilter):raise SystemExit('Supply both fwtool and jsonfilter')
                args=[sys.executable,str(repo/'tests/test_upgrade_integrity.py'),'--platform',str(dest/platform),'--helper',str(helper),'--fwtool',str(a.fwtool.resolve()),'--jsonfilter',str(a.jsonfilter.resolve()),'-v']
                if a.busybox:args+=['--busybox',str(a.busybox.resolve()),'--shell',str(a.busybox.resolve())+' ash']
                subprocess.run(args,check=True)
series=[repo/'patches/openwrt'/n for n in (repo/'patches/openwrt/series').read_text().splitlines()]
check(a.openwrt,lock['openwrt']['base_commit'],series,lock['openwrt']['historical_head'],True)
if a.qmodem:
    raise SystemExit('Private experiment is not included in this public source export')
print('PASS: historical reconstruction and candidate generation/application')
