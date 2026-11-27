#!/usr/bin/env python3
"""Installer control-flow tests only; no hardware or UBI access."""
import hashlib,json,os,re,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class Migration(unittest.TestCase):
 def run_case(self,mode='--check',fault='',wrong=False):
  with tempfile.TemporaryDirectory(prefix='tr3600-migration-test-') as temporary:
   root=Path(temporary);bundle=root/'bundle';bundle.mkdir();(root/'bin').mkdir()
   for d in ['lib/upgrade','lib/functions','tmp/sysinfo']:(root/d).mkdir(parents=True,exist_ok=True)
   (root/'tmp/sysinfo/board_name').write_text('cudy,tr3600-v1\n' if not wrong else 'other\n')
   original=b'fixture original updater\n';old=root/'lib/upgrade/platform.sh';old.write_bytes(original)
   for n in ['lib/functions.sh','lib/functions/system.sh','lib/upgrade/common.sh','lib/upgrade/nand.sh']:(root/n).touch()
   candidate='cudy_tr3600_validate_upgrade_state() { [ "$FAULT" != state ]; }\ncudy_tr3600_integrity_preflight() { [ "$FAULT" != image ]; }\n'
   (bundle/'platform-v2.sh').write_text(candidate);(bundle/'tr3600-integrity.sh').write_text('# fixture helper\n')
   script=(ROOT/'scripts/migrate-integrity-v2.sh').read_text()
   known=json.loads((ROOT/'configs/historical-source-sha256.json').read_text())['target/linux/mediatek/filogic/base-files/lib/upgrade/platform.sh']
   self.assertIn('OLD_SHA='+known,script)
   script=script.replace('OLD_SHA='+known,'OLD_SHA='+hashlib.sha256(original).hexdigest())
   script=re.sub('/lib/|/tmp/',lambda m:str(root)+m.group(),script)
   (bundle/'migrate-integrity-v2.sh').write_text(script)
   names=['migrate-integrity-v2.sh','platform-v2.sh','tr3600-integrity.sh']
   (bundle/'MIGRATION-SHA256SUMS').write_text(''.join(hashlib.sha256((bundle/n).read_bytes()).hexdigest()+'  '+n+'\n' for n in names))
   image=root/'image.bin';image.write_bytes(b'fixture')
   commands={'id':'echo 0','uname':'echo 6.18.54','sysupgrade':'[ "$FAULT" != compat ]'}
   for n in ['fwtool','jsonfilter','ubiupdatevol','ubirmvol','ubimkvol','fw_printenv','fw_setenv']:commands[n]='echo unexpected hardware operation >&2; exit 91'
   for n,body in commands.items():
    q=root/'bin'/n;q.write_text('#!/bin/sh\n'+body+'\n');q.chmod(0o755)
   env=dict(os.environ,PATH=str(root/'bin')+':'+os.environ['PATH'],FAULT=fault)
   result=subprocess.run(['/bin/sh',str(bundle/'migrate-integrity-v2.sh'),mode,str(image)],env=env,text=True,capture_output=True,timeout=10)
   if mode=='--install' and fault=='' and not wrong:
    self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(old.read_text(),candidate);self.assertTrue((root/'lib/upgrade/tr3600-integrity.sh').exists());self.assertEqual((root/'tmp/tr3600-before-updater-v2/platform.sh').read_bytes(),original)
   else:
    self.assertEqual(old.read_bytes(),original);self.assertFalse((root/'lib/upgrade/tr3600-integrity.sh').exists())
    self.assertEqual(result.returncode==0,mode=='--check' and not fault and not wrong,(result.stdout,result.stderr))
 def test_check_leaves_updater_unchanged(self):self.run_case()
 def test_install_saves_original(self):self.run_case('--install')
 def test_compat_failure_restores_original(self):self.run_case('--install','compat')
 def test_state_failure_does_not_install(self):self.run_case('--install','state')
 def test_image_failure_does_not_install(self):self.run_case('--install','image')
 def test_other_board_rejected(self):self.run_case('--install',wrong=True)
if __name__=='__main__':unittest.main()
