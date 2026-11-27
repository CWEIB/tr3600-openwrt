#!/usr/bin/env python3
'''Execute exported upgrade code with real tar/hash/fwtool and fixture UBI devices.'''
import argparse, hashlib, io, json, os, re, shlex, shutil, subprocess, sys, tarfile, tempfile, unittest
from pathlib import Path
cli=argparse.ArgumentParser(add_help=False)
cli.add_argument('--platform',type=Path,required=True)
cli.add_argument('--helper',type=Path,required=True)
cli.add_argument('--fwtool',type=Path,required=True)
cli.add_argument('--shell',default='/bin/sh')
cli.add_argument('--jsonfilter',type=Path,required=True)
cli.add_argument('--busybox',type=Path)
cli.add_argument('--firmware',type=Path,help='Optional real sysupgrade BIN for a complete fixture upgrade')
ARGS,REST=cli.parse_known_args()
MOCK=r'''
import json,os,sys,shutil
from pathlib import Path
r=Path(os.environ['FIXTURE']);s=json.loads((r/'state.json').read_text());name=Path(sys.argv[0]).name;a=sys.argv[1:];fault=os.environ.get('FAULT','')
def save(): (r/'state.json').write_text(json.dumps(s))
def event(x):
 with (r/'events').open('a') as f:f.write(x+'\n')
def die(): sys.exit(1)
def volume(n):return s['volumes'][n]
if name=='fw_printenv':
 key=a[a.index('-n')+1]
 if key not in s['env']:die()
 print(s['env'][key]);sys.exit(0)
if name=='fw_setenv':
 if '-s' in a:
  event('commit')
  if fault=='commit':die()
  for line in sys.stdin.read().splitlines():
   k,v=line.split();s['env'][k]=v
 else:
  key,value=a[-2:];event('invalidate')
  if fault=='invalidate':die()
  if fault!='invalidate-no-effect':s['env'][key]=value
 save();sys.exit(0)
if name in ('ubirmvol','ubimkvol'):
 n=a[a.index('-N')+1];event(name+':'+n)
 if fault=='remove' and name=='ubirmvol':die()
 if name=='ubirmvol':
  v=volume(n);shutil.rmtree(r/'sys'/v['id']);(r/'dev'/v['id']).unlink();del s['volumes'][n]
 else:
  if fault=='create':die()
  size=int(a[a.index('-s')+1]);ebs=(size+4095)//4096
  if fault=='data-capacity' and n=='rootfs_data':ebs+=1
  i=s['next'];s['next']+=1;v={'id':'ubi3_'+str(i),'ebs':ebs};s['volumes'][n]=v
  d=r/'sys'/v['id'];d.mkdir()
  for k,val in {'name':n,'upd_marker':'0','corrupted':'0','type':'dynamic','alignment':'1','usable_eb_size':'4096','reserved_ebs':str(ebs)}.items():(d/k).write_text(val+'\n')
  (r/'dev'/v['id']).write_bytes(b'\xff'*(ebs*4096))
 save();sys.exit(0)
if name=='ubiupdatevol':
 dev=Path(a[0]);n=next(n for n,v in s['volumes'].items() if v['id']==dev.name);event('write:'+n)
 if fault=='write':die()
 data=Path(a[-1]).read_bytes()
 if fault=='short':data=data[:-1]
 if fault=='corrupt' and n.startswith('kernel'):data=b'X'+data[1:]
 dev.write_bytes(data)
 if fault=='health':(r/'sys'/dev.name/'upd_marker').write_text('1\n')
 sys.exit(0)
raise SystemExit('unexpected mock command '+name)
'''
BOOT=r'''
board_name() { echo cudy,tr3600-v1; }
nand_do_platform_check() { return 0; }
cudy_tr3600_boot_param() {
 case "$1" in
 dual_boot) echo Y;; boot_image_slot) echo "$BOOT";; upgrade_image_slot) echo "$TARGET";;
 boot_kernel_part) echo "$BOOT_KERNEL";; boot_rootfs_part) echo "$BOOT_ROOT";;
 upgrade_kernel_part) echo "$TARGET_KERNEL";; upgrade_rootfs_part) echo "$TARGET_ROOT";;
 env_part) echo u-boot-env;; rootfs_data_part) echo rootfs_data;; *) return 1;; esac
}
cmdline_get_var() { echo "$BOOT_ROOT"; }
find_mtd_index() { echo 6; }
nand_find_ubi() { echo ubi3; }
nand_find_volume() {
 for p in "$FIXTURE"/sys/"${1}"_*; do
  [ "$(cat "$p/name")" != "$2" ] || { echo "${p##*/}"; return 0; }
 done
 return 1
}
identify_if_gzip() { :; }
identify() {
 case "$(od -An -tx1 -N4 "$1" | tr -d ' \n')" in
 68737173) echo squashfs;; d00dfeed) echo fit;; *) return 1;; esac
}
nand_verify_if_gzip_file() { return 0; }
nand_verify_tar_file() { return 0; }
nand_remove_ubiblock() { printf 'unblock:%s\n' "$1" >> "$FIXTURE/events"; }
nand_do_restore_config() { printf 'restore\n' >> "$FIXTURE/events"; [ "$FAULT" != restore ]; }
nand_do_upgrade_failed() { printf 'failed\n' >> "$FIXTURE/events"; return 1; }
sync() { [ "$FAULT" != sync ]; }
umount() { :; }
reboot() { printf 'reboot\n' >> "$FIXTURE/events"; }
'''
class Upgrade(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='tr3600-integrity-test-');self.r=Path(self.temp.name)
  for d in ['sys','dev','bin','tmp','etc','lock']:(self.r/d).mkdir()
  self.state={'env':{'dual_boot.current_slot':'0','dual_boot.slot_0_invalid':'0','dual_boot.slot_1_invalid':'0'},'volumes':{},'next':100}
  names=['provisioning','rootfs2','u-boot-env','kernel','rootfs_data','kernel2','rootfs']
  for i,n in enumerate(names):
   v={'id':'ubi3_'+str(i*3+2),'ebs':4 if n=='rootfs_data' else 2};self.state['volumes'][n]=v
   d=self.r/'sys'/v['id'];d.mkdir()
   for k,val in {'name':n,'upd_marker':'0','corrupted':'0','type':'dynamic','alignment':'1','usable_eb_size':'4096','reserved_ebs':str(v['ebs'])}.items():(d/k).write_text(val+'\n')
   (self.r/'dev'/v['id']).write_bytes((n.encode()*1000)[:5000])
  (self.r/'sys/ubi3').mkdir()
  for k,v in {'mtd_num':'6','eraseblock_size':'4096','avail_eraseblocks':'4'}.items():(self.r/'sys/ubi3'/k).write_text(v+'\n')
  self.save();(self.r/'events').touch()
  for n in ['fw_printenv','fw_setenv','ubirmvol','ubimkvol','ubiupdatevol']:
   f=self.r/'bin'/n;f.write_text('#!'+sys.executable+'\n'+MOCK);f.chmod(0o755)
  shutil.copy2(ARGS.fwtool,self.r/'bin/fwtool')
  shutil.copy2(ARGS.jsonfilter,self.r/'bin/jsonfilter')
  if ARGS.busybox:
   for name in ['head','tar','sha256sum','wc','tr','awk','grep','cp','rm','mkdir','cat','od','touch']:
    (self.r/'bin'/name).symlink_to(ARGS.busybox.resolve())
  # Only fixed filesystem roots and character-device checks are redirected.
  # Upgrade control flow and integrity functions are taken from exported bytes.
  src=ARGS.platform.read_text(encoding='utf-8')+'\n'+ARGS.helper.read_text(encoding='utf-8')
  paths={'/sys/class/ubi':str(self.r/'sys'),'/dev/null':'/dev/null','/dev/':str(self.r/'dev')+'/', '/tmp/':str(self.r/'tmp')+'/', '/etc/fw_env.config':str(self.r/'etc/fw_env.config'),'/var/lock':str(self.r/'lock')}
  src=re.sub('|'.join(re.escape(k) for k in paths),lambda m:paths[m.group()],src).replace('[ -c ', '[ -f ')
  (self.r/'runtime.sh').write_text(src)
  self.image=self.r/'image.bin';self.make_image()
 def tearDown(self):self.temp.cleanup()
 def save(self):(self.r/'state.json').write_text(json.dumps(self.state))
 def make_image(self,marker=True,duplicate=False,board='cudy_tr3600-v1',extra=False,link=False,empty=False,magic=True,kernel_magic=True,root_bytes=5000,metadata_version="1.1"):
  with tarfile.open(self.image,'w',format=tarfile.USTAR_FORMAT) as t:
   directory=tarfile.TarInfo('sysupgrade-cudy_tr3600-v1/');directory.type=tarfile.DIRTYPE;t.addfile(directory)
   for name,data in [('CONTROL',b'BOARD=cudy_tr3600-v1\n'),('kernel',(b'\xd0\x0d\xfe\xed' if kernel_magic else b'BAD!')+b'K'*4092),('root',(b'hsqs' if magic else b'BAD!')+b'R'*(root_bytes-4))]:
    if empty and name=='kernel':data=b''
    item=tarfile.TarInfo('sysupgrade-cudy_tr3600-v1/'+name);item.size=len(data)
    if link and name=='kernel':item.type=tarfile.SYMTYPE;item.linkname='/etc/passwd';item.size=0;t.addfile(item)
    else:t.addfile(item,io.BytesIO(data))
   if extra:t.addfile(tarfile.TarInfo('unexpected'))
  supported=['cudy,tr3600-v1']+(['cudy,tr3600-v1-dualslot-v2'] if marker else [])
  if duplicate:supported.append('cudy,tr3600-v1-dualslot-v2')
  meta={'metadata_version':metadata_version,'version':{'board':board},'supported_devices':supported}
  f=self.r/'metadata';f.write_text(json.dumps(meta))
  subprocess.run([str(ARGS.fwtool),'-I',str(f),str(self.image)],check=True)
 def run_upgrade(self,fault='',slot=0,save='0',entry='cudy_tr3600_do_upgrade'):
  self.state=json.loads((self.r/'state.json').read_text());self.state['env']['dual_boot.current_slot']=str(slot);self.save()
  bootkernel,bootroot=('kernel','rootfs') if slot==0 else ('kernel2','rootfs2')
  tk,tr=('kernel2','rootfs2') if slot==0 else ('kernel','rootfs')
  self.protected={n:(self.r/'dev'/self.state['volumes'][n]['id']).read_bytes() for n in [bootkernel,bootroot,'provisioning','u-boot-env']}
  env=os.environ.copy();env.update(FIXTURE=str(self.r),FAULT=fault,BOOT=str(slot),TARGET=str(1-slot),BOOT_KERNEL=bootkernel,BOOT_ROOT=bootroot,TARGET_KERNEL=tk,TARGET_ROOT=tr,SAVE_CONFIG=save,PATH=str(self.r/'bin')+':'+os.environ['PATH'])
  command='. '+shlex.quote(str(self.r/'runtime.sh'))+'\n'+BOOT+'\n'+entry+' '+shlex.quote(str(self.image))+'\n'
  result=subprocess.run(shlex.split(ARGS.shell)+['-s'],input=command,text=True,capture_output=True,env=env,timeout=30)
  for n,data in self.protected.items():self.assertEqual(data,(self.r/'dev'/self.state['volumes'][n]['id']).read_bytes(),n)
  return result,(self.r/'events').read_text().splitlines(),json.loads((self.r/'state.json').read_text())
 def assert_rejected(self,**kwargs):
  result,events,state=self.run_upgrade(**kwargs);self.assertNotEqual(result.returncode,0,(events,result.stdout,result.stderr));self.assertNotIn('commit',events);self.assertNotIn('reboot',events);self.assertEqual(state['env']['dual_boot.current_slot'],'0');return events,state
 def test_real_firmware_in_fixture(self):
  if not ARGS.firmware:self.skipTest('No actual firmware supplied')
  self.image.write_bytes(ARGS.firmware.read_bytes())
  (self.r/'sys/ubi3/avail_eraseblocks').write_text('65536\n')
  result,events,state=self.run_upgrade()
  self.assertEqual(result.returncode,0,(events,result.stdout,result.stderr))
  self.assertEqual(events[-3:],['restore','commit','reboot'])
  self.assertEqual(state['env']['dual_boot.current_slot'],'1')
 def test_success_both_directions(self):
  for slot in [0,1]:
   if slot:self.tearDown();self.setUp()
   result,events,state=self.run_upgrade(slot=slot)
   self.assertEqual(result.returncode,0,(events,result.stdout,result.stderr))
   self.assertEqual(events[0],'invalidate');self.assertEqual(events[-3:],['restore','commit','reboot'])
   self.assertEqual(state['env']['dual_boot.current_slot'],str(1-slot));self.assertEqual(state['env']['dual_boot.slot_'+str(1-slot)+'_invalid'],'0')
   self.assertEqual(state['volumes']['rootfs_data']['ebs'],4)
 def test_metadata_rejects_before_mutation(self):
  for options in [dict(marker=False),dict(duplicate=True),dict(board='other'),dict(extra=True),dict(link=True),dict(empty=True),dict(magic=False),dict(kernel_magic=False),dict(metadata_version='2.0')]:
   with self.subTest(options=options):
    self.make_image(**options);(self.r/'events').write_text('');events,_=self.assert_rejected();self.assertNotIn('invalidate',events)
 def test_legacy_metadata_version(self):
  self.make_image(metadata_version=1);result,events,_=self.run_upgrade();self.assertEqual(result.returncode,0,(events,result.stdout,result.stderr))
 def test_stage1_metadata_gate(self):
  self.make_image(marker=False);result,events,_=self.run_upgrade(entry='platform_check_image');self.assertNotEqual(result.returncode,0);self.assertEqual(events,[])
 def test_missing_metadata_rejected(self):
  self.image.write_bytes(b'no metadata');events,_=self.assert_rejected();self.assertNotIn('invalidate',events)
 def test_saved_backup_rejected(self):
  (self.r/'tmp/sysupgrade.tgz').write_bytes(b'backup');events,_=self.assert_rejected();self.assertNotIn('invalidate',events)
 def test_wrong_attached_mtd_rejected(self):
  (self.r/'sys/ubi3/mtd_num').write_text('7\n');events,_=self.assert_rejected();self.assertNotIn('invalidate',events)
 def test_keep_configuration_rejected(self):
  events,_=self.assert_rejected(save='1');self.assertNotIn('invalidate',events)
 def test_capacity_rejected_before_mutation(self):
  v=self.state['volumes']['kernel2'];(self.r/'sys'/v['id']/'reserved_ebs').write_text('0\n');events,_=self.assert_rejected();self.assertNotIn('invalidate',events)
 def test_insufficient_total_capacity(self):
  (self.r/'sys/ubi3/avail_eraseblocks').write_text('0\n')
  for n in ['kernel2','rootfs2']:(self.r/'sys'/self.state['volumes'][n]['id']/'reserved_ebs').write_text('1\n')
  self.make_image(root_bytes=10000);events,_=self.assert_rejected();self.assertNotIn('invalidate',events)

 def test_duplicate_volume_rejected(self):
  src=self.r/'sys'/self.state['volumes']['rootfs']['id'];shutil.copytree(src,self.r/'sys/ubi3_999');events,_=self.assert_rejected();self.assertNotIn('invalidate',events)
 def test_invalid_health_rejected(self):
  (self.r/'sys'/self.state['volumes']['kernel2']['id']/'corrupted').write_text('1\n');events,_=self.assert_rejected();self.assertNotIn('invalidate',events)
 def test_invalidation_failures_do_not_flash(self):
  for fault in ['invalidate','invalidate-no-effect']:
   with self.subTest(fault=fault):
    (self.r/'events').write_text('');events,_=self.assert_rejected(fault=fault);self.assertFalse(any(x.startswith('ubirmvol:') for x in events))
 def test_persistent_failure_paths(self):
  for fault in ['remove','create','write','short','corrupt','health','data-capacity','sync','restore','commit']:
   with self.subTest(fault=fault):
    if fault!='remove':self.tearDown();self.setUp()
    result,events,state=self.run_upgrade(fault=fault)
    self.assertNotEqual(result.returncode,0,(fault,events,result.stdout,result.stderr));self.assertNotIn('reboot',events);self.assertEqual(state['env']['dual_boot.current_slot'],'0')
    if fault!='commit':self.assertNotIn('commit',events)
    self.assertEqual(state['env']['dual_boot.slot_1_invalid'],'1')
if __name__=='__main__':unittest.main(argv=[sys.argv[0]]+REST)
