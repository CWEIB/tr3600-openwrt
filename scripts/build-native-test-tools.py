#!/usr/bin/env python3
"""Fetch pinned OpenWrt test tools and build into an empty local directory."""
import argparse, hashlib, json, subprocess, tarfile, shutil
from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--source-root',type=Path,help='Offline OpenWrt tree with matching dl archives');a=p.parse_args()
out=a.output.resolve()
if out.exists():raise SystemExit('Output must not exist; no files changed')
out.mkdir(parents=True);prefix=out/'prefix'
lock=json.loads((r/'configs/sources.lock.json').read_text(encoding='utf-8'))['native_test_tools']
def run(*args):subprocess.run([str(x) for x in args],check=True)
for name in ['fwtool','libubox','jsonfilter']:
    item=lock[name];src=out/name
    if a.source_root:
        archive=a.source_root/'dl'/item['archive']
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=item['archive_sha256']:
            raise SystemExit('Archive hash mismatch: '+name)
        expanded=out/(name+'.tar')
        with expanded.open('wb') as target:
            subprocess.run(['zstd','-d','-c',str(archive)],stdout=target,check=True)
        with tarfile.open(expanded) as tar:
            tar.extractall(out/(name+'-unpack'),filter='data')
        unpack=out/(name+'-unpack')
        children=list(unpack.iterdir())
        if len(children)!=1 or not children[0].is_dir():raise SystemExit('Unexpected source archive')
        children[0].rename(src)
    else:
        run('git','init','-q',src)
        run('git','-C',src,'fetch','--depth=1',item['url'],item['commit'])
        run('git','-C',src,'checkout','--detach','FETCH_HEAD')
        head=subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()
        if head!=item['commit']:raise SystemExit('Source revision mismatch: '+name)
    build=src if name=='jsonfilter' else out/(name+'-build')
    run('cmake','-S',src,'-B',build,'-DPKG_CONFIG_EXECUTABLE='+str(shutil.which('pkg-config')),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_INSTALL_PREFIX='+str(prefix),'-DCMAKE_INSTALL_LIBDIR=lib','-DCMAKE_PREFIX_PATH='+str(prefix),'-DCMAKE_INSTALL_RPATH='+str(prefix/'lib'),'-DCMAKE_EXE_LINKER_FLAGS=-L'+str(prefix/'lib'),'-DBUILD_LUA=OFF','-DBUILD_EXAMPLES=OFF')
    run('cmake','--build',build,'--parallel','2')
    run('cmake','--install',build)
(prefix/'bin/jsonfilter').symlink_to('jsonpath')
print('NATIVE_TEST_TOOLS_READY',prefix)
