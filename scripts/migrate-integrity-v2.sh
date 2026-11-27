#!/bin/sh
# Explicitly opt-in, one-time updater migration for the exact historical project image.
set -eu
usage() { echo "Usage: sh $0 --check|--install IMAGE.bin" >&2; exit 2; }
[ "$#" = 2 ] || usage
MODE="$1"; IMAGE="$2"
case "$MODE" in --check|--install) ;; *) usage;; esac
[ "$(id -u)" = 0 ] || { echo 'Requires root on the verified TR3600'; exit 1; }
[ "$(cat /tmp/sysinfo/board_name)" = cudy,tr3600-v1 ] || exit 1
[ "$(uname -r)" = 6.18.54 ] || { echo 'Unsupported kernel; no changes'; exit 1; }
[ -f "$IMAGE" ] && [ ! -L "$IMAGE" ] || exit 1
BASE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
[ -s "$BASE/platform-v2.sh" ] && [ -s "$BASE/tr3600-integrity.sh" ] || exit 1
cd "$BASE"
sha256sum -c MIGRATION-SHA256SUMS || exit 1
OLD=/lib/upgrade/platform.sh
HELPER=/lib/upgrade/tr3600-integrity.sh
OLD_SHA=96ca396b385a2661a8f0bf9c95450a4b4a611e533fa21abd5abab92e727713dc
[ "$(sha256sum "$OLD" | awk '{print $1}')" = "$OLD_SHA" ] || {
 echo 'Running updater does not match the historical project baseline; no changes.' >&2
 exit 1
}
[ ! -e "$HELPER" ] || { echo 'A helper is already installed; stop and inspect'; exit 1; }
[ ! -e /tmp/sysupgrade.tgz ] || { echo 'Remove stale upgrade backup only after preserving it externally'; exit 1; }
for tool in fwtool jsonfilter sha256sum head mktemp tr ubiupdatevol ubirmvol ubimkvol fw_printenv fw_setenv; do
 command -v "$tool" >/dev/null || { echo "Missing tool: $tool"; exit 1; }
done
# Load and validate candidate without installing or changing UBI/environment.
. /lib/functions.sh
. /lib/functions/system.sh
. /lib/upgrade/common.sh
. /lib/upgrade/nand.sh
. "$BASE/platform-v2.sh"
. "$BASE/tr3600-integrity.sh"
SAVE_CONFIG=0
cudy_tr3600_validate_upgrade_state
cudy_tr3600_integrity_preflight "$IMAGE"
if [ "$MODE" = --check ]; then
 echo 'MIGRATION_CHECK_OK: no updater files, UBI volumes or environment changed'
 exit 0
fi
BACKUP=/tmp/tr3600-before-updater-v2
[ ! -e "$BACKUP" ] || { echo 'Backup path exists; stop and inspect'; exit 1; }
umask 077
mkdir "$BACKUP"
cp -p "$OLD" "$BACKUP/platform.sh"
# On failure restore the original updater; never automatically flash or reboot.
installed=0
cleanup() {
 if [ "$installed" != 1 ]; then
  cp "$BACKUP/platform.sh" "$OLD"
  rm -f "$HELPER"
 fi
}
trap cleanup EXIT
cp "$BASE/tr3600-integrity.sh" "$HELPER"
cp "$BASE/platform-v2.sh" "$OLD"
chmod 0644 "$HELPER" "$OLD"
if ! sysupgrade -T -n "$IMAGE"; then
 echo 'Compatibility check failed; restoring original updater.' >&2
 exit 1
fi
installed=1
trap - EXIT
echo "UPDATER_V2_INSTALLED; backup=$BACKUP/platform.sh"
echo 'No flash or reboot performed. Recheck external backup and run sysupgrade -n manually.'
