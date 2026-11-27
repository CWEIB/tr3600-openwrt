#!/usr/bin/env python3
import argparse, difflib
from pathlib import Path
p=argparse.ArgumentParser(description='Generate candidate delta from historical platform/image files')
p.add_argument('base',type=Path)
p.add_argument('--check',action='store_true')
a=p.parse_args()
r=Path(__file__).resolve().parents[1]
platform=(a.base/'platform.sh').read_text(encoding='utf-8')
image=(a.base/'filogic.mk').read_text(encoding='utf-8')
new=platform.replace("RAMFS_COPY_BIN='fitblk fit_check_sign'", "RAMFS_COPY_BIN='fitblk fit_check_sign fwtool jsonfilter sha256sum head mktemp tr'")
start=new.index('cudy_tr3600_upgrade_tar() {')
end=new.index('\ncudy_tr3600_commit_slot()',start)
new=new[:start]+'''cudy_tr3600_upgrade_tar() {
	cudy_tr3600_integrity_upgrade "$1"
}
'''+new[end:]
needle='\tcmd="$(identify_if_gzip "$1")cat"\n'
replacement='''	cudy_tr3600_integrity_preflight "$1" || {
		echo "TR3600 v2 metadata/payload/capacity preflight failed."
		nand_do_upgrade_failed
		return 1
	}
	cmd="$(identify_if_gzip "$1")cat"
'''
assert needle in new
new=new.replace(needle,replacement,1)
new=new.replace('\t\tnand_do_restore_config >/dev/null 2>&1 || :\n','')
needle='\t\tcudy_tr3600_validate_upgrade_state\n\t\treturn $?\n'
assert needle in new
new=new.replace(needle,'\t\tcudy_tr3600_validate_upgrade_state || return 1\n\t\tcudy_tr3600_integrity_preflight "$1"\n\t\treturn $?\n',1)
start=image.index('define Device/cudy_tr3600-v1\n');end=image.index('\nendef',start)
block=image[start:end].replace('SUPPORTED_DEVICES += R126','SUPPORTED_DEVICES += R126 cudy,tr3600-v1-dualslot-v2')
block=block.replace('kmod-usb3 uboot-envtools','kmod-usb3 uboot-envtools fwtool jsonfilter')
newimage=image[:start]+block+image[end:]
changes=[('target/linux/mediatek/filogic/base-files/lib/upgrade/platform.sh',platform,new),('target/linux/mediatek/image/filogic.mk',image,newimage),('target/linux/mediatek/filogic/base-files/lib/upgrade/tr3600-integrity.sh','',(r/'src/upgrade/tr3600-integrity.sh').read_text(encoding='utf-8'))]
parts=[]
for name,old,newtext in changes:
    parts.append('diff --git a/'+name+' b/'+name+'\n')
    if not old:parts.append('new file mode 100644\n')
    parts.extend(difflib.unified_diff(old.splitlines(True),newtext.splitlines(True),fromfile='a/'+name if old else '/dev/null',tofile='b/'+name))
out=r/'patches/openwrt/0006-dualslot-integrity-v2.patch'
text=''.join(parts)
if a.check:
    if not out.is_file() or out.read_text(encoding='utf-8') != text:
        raise SystemExit('Generated patch differs from committed candidate')
else:
    out.write_text(text,encoding='utf-8',newline='\n')
print('GENERATION_OK',out.name)
