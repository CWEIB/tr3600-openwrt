#!/bin/bash
# Run only on Linux/WSL ext4, in a clean pinned OpenWrt source prepared with v2.
set -euo pipefail
[ "$#" -ge 1 ] && [ "$#" -le 2 ] || { echo "Usage: $0 OPENWRT_SOURCE [JOBS]" >&2; exit 2; }
PROJECT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
SOURCE=$(CDPATH= cd -- "$1" && pwd)
JOBS=${2:-6}
case "$JOBS" in ''|*[!0-9]*) exit 2;; esac
[ "$JOBS" -gt 0 ] || exit 2
case "$SOURCE" in /mnt/[a-z]/*) echo 'Use a Linux ext4 source directory' >&2; exit 1;; esac
cd "$SOURCE"
[ -s target/linux/mediatek/filogic/base-files/lib/upgrade/tr3600-integrity.sh ] || { echo 'Apply integrity-v2 profile first'; exit 1; }
cmp "$PROJECT/src/upgrade/tr3600-integrity.sh" target/linux/mediatek/filogic/base-files/lib/upgrade/tr3600-integrity.sh
cp "$PROJECT/configs/tr3600-6.18-services.config" .config
mkdir -p files/etc/uci-defaults
cp "$PROJECT/configs/files/etc/uci-defaults/99-luci-zh-cn" files/etc/uci-defaults/
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
make defconfig
for symbol in CONFIG_TARGET_mediatek_filogic_DEVICE_cudy_tr3600-v1=y CONFIG_PACKAGE_fwtool=y CONFIG_PACKAGE_jsonfilter=y CONFIG_PACKAGE_luci-app-openclash=y CONFIG_PACKAGE_luci-app-qmodem-next=y CONFIG_PACKAGE_samba4-server=y; do
 grep -Fxq "$symbol" .config || { echo "Required configuration missing: $symbol" >&2; exit 1; }
done
make -j"$JOBS" download
make -j"$JOBS" V=s
