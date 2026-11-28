#!/usr/bin/env python3
"""Inspect and export an integrity-v2 firmware build without contacting a device."""
import argparse,hashlib,json,re,shutil,subprocess,tarfile,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
src=a.source.resolve();out=a.output.resolve()
lock=json.loads((r/'configs/sources.lock.json').read_text())
if out.exists():raise SystemExit('Output exists; stop rather than overwrite a release')
out.mkdir(parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args):
 try:return subprocess.check_output([str(x) for x in args],stderr=subprocess.STDOUT)
 except subprocess.CalledProcessError as exc:
  print(exc.output.decode('utf-8','replace'))
  raise
images=src/'bin/targets/mediatek/filogic';image=images/'openwrt-mediatek-filogic-cudy_tr3600-v1-squashfs-sysupgrade.bin';initramfs=images/'openwrt-mediatek-filogic-cudy_tr3600-v1-initramfs-kernel.bin'
profiles=json.loads((images/'profiles.json').read_text())
candidate=profiles['linux_kernel']['version']==lock['kernel_candidate']['kernel']
if candidate:
 source_commit=subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()
 assert source_commit==lock['kernel_candidate']['base_commit'],'unexpected candidate source commit'
 for item in profiles['profiles']['cudy_tr3600-v1']['images']:
  assert Path(item['name']).name==item['name']
  path=images/item['name']
  assert path.stat().st_size==item['size'] and sha(path)==item['sha256'],path.name
meta_path=out/'firmware-metadata.json'
run(src/'staging_dir/host/bin/fwtool','-q','-i',meta_path,image)
meta=json.loads(meta_path.read_text());supported=meta.get('supported_devices',[])
assert meta['version']['board']=='cudy_tr3600-v1',meta
assert str(meta['metadata_version']) in ['1','1.1'],meta
assert supported.count('cudy,tr3600-v1-dualslot-v2')==1,supported
assert 'cudy,tr3600-v1' in supported,supported
with tempfile.TemporaryDirectory(prefix='tr3600-release-audit-') as temporary:
 tmp=Path(temporary)
 with tarfile.open(image,'r:') as tar:
  members=tar.getmembers()
  expected=['sysupgrade-cudy_tr3600-v1','sysupgrade-cudy_tr3600-v1/CONTROL','sysupgrade-cudy_tr3600-v1/kernel','sysupgrade-cudy_tr3600-v1/root']
  assert [m.name.rstrip('/') for m in members]==expected,[m.name for m in members]
  assert members[0].isdir() and all(m.isfile() for m in members[1:])
  for part in ['kernel','root']:
   (tmp/part).write_bytes(tar.extractfile('sysupgrade-cudy_tr3600-v1/'+part).read())
 assert (tmp/'kernel').read_bytes()[:4]==b'\xd0\x0d\xfe\xed'
 assert (tmp/'root').read_bytes()[:4]==b'hsqs'
 root=tmp/'rootfs'
 run('unsquashfs','-no-progress','-excludes','-d',root,tmp/'root','dev/console')
 platform=root/'lib/upgrade/platform.sh';helper=root/'lib/upgrade/tr3600-integrity.sh'
 assert sha(helper)==sha(r/'src/upgrade/tr3600-integrity.sh'),'helper mismatch'
 assert sha(platform)==sha(src/'target/linux/mediatek/filogic/base-files/lib/upgrade/platform.sh'),'platform mismatch'
 assert 'fwtool jsonfilter sha256sum head mktemp tr' in platform.read_text()
 for name in ['bin/busybox','usr/bin/fwtool','usr/bin/jsonfilter','usr/sbin/fw_printenv','usr/sbin/fw_setenv']:
  assert (root/name).exists() or (root/name).is_symlink(),name
 # Confirm required BusyBox applets are enabled in the exact build configuration.
 busyconfigs=[f for f in (src/'build_dir/target-aarch64_cortex-a53_musl').rglob('.config') if f.parent.name.startswith('busybox-')]
 assert len(busyconfigs)==1,busyconfigs
 busyconfig=busyconfigs[0].read_text()
 for symbol in ['CONFIG_SHA256SUM=y','CONFIG_HEAD=y','CONFIG_MKTEMP=y','CONFIG_TR=y']:
  assert symbol in busyconfig,symbol
 modules=list((root/'lib/modules').rglob('*.ko'))
 for name in ['tun.ko','qmi_wwan.ko','nft_tproxy.ko','inet_diag.ko','mt7996e.ko']:
  match=[f for f in modules if f.name==name];assert len(match)==1 and match[0].stat().st_size>1024,name
  binary=match[0].read_bytes();assert binary[:4]==b'\x7fELF' and int.from_bytes(binary[18:20],'little')==183,'module architecture '+name
 for name in ['root/.ssh','etc/config/wireless','etc/config/network']:
  assert not (root/name).exists(),'unexpected device data: '+name
 if (root/'etc/dropbear').exists():
  assert not list((root/'etc/dropbear').glob('*host_key'))
 rootline=next(l for l in (root/'etc/shadow').read_text().splitlines() if l.startswith('root:'))
 assert rootline.split(':')[1] in ['', '*','!'],'unexpected preconfigured root password'
 assert list((root/'usr/lib/lua/luci/i18n').glob('*.zh-cn.lmo')),'Chinese catalogs missing'
 assert sha(root/'etc/uci-defaults/99-luci-zh-cn')==sha(r/'configs/files/etc/uci-defaults/99-luci-zh-cn')
 samba=(root/'etc/config/samba4').read_text()
 assert not re.search(r'^\s*config\s+sambashare',samba,re.M),'Samba has an active preconfigured share'
 qmodem=(root/'etc/config/qmodem').read_text()
 assert not re.search(r'^\s*config\s+modem-device',qmodem,re.M),'preconfigured modem device leaked into release'
 qmi=root/'usr/bin/quectel-CM-M'
 assert b'prepare Raw-IP for 2c7c:0801' not in qmi.read_bytes(),'experimental vendor binary leaked into release'
 feed=src/'feeds/qmodem';assert sha(feed/'application/quectel_CM_5G_M/src/udhcpc.c')=='4cddae598c77cdd948c709c27cbc0691b9483dabff97803d8b2132baf8a4e02f'
 (out/'OPENWRT-RELEASE.txt').write_text((root/'etc/openwrt_release').read_text())
 manifest=(images/'openwrt-mediatek-filogic-cudy_tr3600-v1.manifest').read_text()
 if candidate:
  expected=lock['kernel_candidate']
  versions=dict(line.split(' - ',1) for line in manifest.splitlines())
  kernel_prefix=expected['kernel']+'.'
  revision='~'+expected['mt76'][:8]+'-r2'
  for name in ['kmod-mt7996e','kmod-mt76-core','kmod-mt7990-firmware']:
   assert versions[name].startswith(kernel_prefix) and versions[name].endswith(revision),name
  assert not (src/'package/kernel/mt76/patches/999-mt7996-always-fill-txwi.patch').exists()
 else:
  assert any(l.startswith('kmod-mt7996e - ') and l.endswith('-r2') for l in manifest.splitlines()),'TXWI r2 package missing'
 for pkg in ['luci-app-openclash','luci-app-qmodem-next','samba4-server','jsonfilter','fwtool']:
  assert any(l.startswith(pkg+' - ') for l in manifest.splitlines()),pkg
 assert 'option enable \'1\'' not in (root/'etc/config/openclash').read_text(),'OpenClash unexpectedly enabled'

 package_index={}
 for package in [*(src/'bin/packages').rglob('*.apk'),*(images/'packages').rglob('*.apk')]:
  package_index.setdefault(package.name,[]).append(package)
 selected=[];missing=[]
 for row in manifest.splitlines():
  name,version=row.split(' - ',1)
  filename=name+'-'+version+'.apk'
  candidates=package_index.get(filename,[])
  if not candidates:
   missing.append(filename);continue
  if len({sha(f) for f in candidates})!=1:raise AssertionError('ambiguous package '+filename)
  selected.append(candidates[0])
 # Some builtin/kernel pseudo-packages may not have standalone APKs. Record gaps.
 (out/'PACKAGE-ARCHIVE.json').write_text(json.dumps({'included':len(selected),'missing':missing},indent=2)+'\n')
 with tarfile.open(out/'same-build-packages.tar.gz','w:gz') as tar:
  for package in sorted(selected):tar.add(package,arcname=package.name)
 if not candidate:
  migration=out/'migration-v2';migration.mkdir()
  shutil.copy2(platform,migration/'platform-v2.sh');shutil.copy2(helper,migration/'tr3600-integrity.sh');shutil.copy2(r/'scripts/migrate-integrity-v2.sh',migration/'migrate-integrity-v2.sh')
  (migration/'MIGRATION-SHA256SUMS').write_text(''.join(sha(f)+'  '+f.name+'\n' for f in sorted(migration.iterdir())))
  with tarfile.open(out/'migration-v2.tar.gz','w:gz') as tar:
   for f in sorted(migration.iterdir()):tar.add(f,arcname=f.name)
  shutil.rmtree(migration)
 report={'status':'built-and-offline-verified-not-hardware-qualified','metadata':meta,'image_sha256':sha(image),'initramfs_sha256':sha(initramfs),'platform_sha256':sha(platform),'helper_sha256':sha(helper),'vendor_cm_sha256':sha(qmi),'kernel_payload_bytes':(tmp/'kernel').stat().st_size,'root_payload_bytes':(tmp/'root').stat().st_size,'module_count':len(modules),'image_bytes':image.stat().st_size,'root_password':'unset-first-login-required','hardware_tested':False,'experimental_rm520n_patch_included':False}
 if candidate:
  report.update(openwrt_commit=source_commit,kernel=expected['kernel'],mt76=expected['mt76'])
 (out/'OFFLINE-AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
shutil.copy2(image,out/'openwrt-tr3600-v1-integrity-v2-sysupgrade.bin')
shutil.copy2(initramfs,out/'openwrt-tr3600-v1-integrity-v2-initramfs-kernel.bin')
for name in ['config.buildinfo','feeds.buildinfo','version.buildinfo','profiles.json','openwrt-mediatek-filogic-cudy_tr3600-v1.manifest']:
 shutil.copy2(images/name,out/name)
shutil.copy2(src/'.config',out/'full.config')
if not candidate:
 shutil.copy2(r/'docs/FLASHING.md',out/'FLASHING.zh-CN.md')
shutil.copy2(r/'docs/THIRD-PARTY.md',out/'THIRD-PARTY.zh-CN.md')
shutil.copy2(r/'configs/sources.lock.json',out/'sources.lock.json')
shutil.copy2(r/'patches/openwrt/0006-dualslot-integrity-v2.patch',out/'0006-dualslot-integrity-v2.patch')
print('FIRMWARE_AUDIT_PASS',json.dumps(report,ensure_ascii=True))
