#!/bin/sh
# Candidate v2. No top-level hardware operations.

cudy_tr3600_uint() {
	case "$1" in ''|*[!0-9]*) return 1;; 0|[1-9]*) ;; *) return 1;; esac
	[ "${#1}" -le 10 ] && [ "$1" -le 2147483647 ]
}

cudy_tr3600_file_hash() {
	local digest
	digest="$(sha256sum "$1" | awk '{print $1}')"
	[ "${#digest}" -eq 64 ] || return 1
	case "$digest" in *[!0-9a-f]*) return 1;; esac
	printf '%s\n' "$digest"
}

cudy_tr3600_integrity_payload() {
	local image="$1" dir="$2" cmd listing kinds supported marker_count
	[ -f "$image" ] && [ ! -L "$image" ] || return 1
	cp "$image" "$dir/firmware" || return 1
	image="$dir/firmware"
	fwtool -q -i "$dir/metadata.json" "$image" || return 1
	case "$(jsonfilter -i "$dir/metadata.json" -e '@.metadata_version')" in 1|1.1) ;; *) return 1;; esac
	[ "$(jsonfilter -i "$dir/metadata.json" -e '@.version.board')" = cudy_tr3600-v1 ] || return 1
	supported="$(jsonfilter -i "$dir/metadata.json" -e '@.supported_devices[*]')" || return 1
	marker_count="$(printf '%s\n' "$supported" | grep -c '^cudy,tr3600-v1-dualslot-v2$')"
	[ "$marker_count" = 1 ] || return 1
	printf '%s\n' "$supported" | grep -qx 'cudy,tr3600-v1' || return 1
	[ "${SAVE_CONFIG:-0}" != 1 ] && [ ! -e /tmp/sysupgrade.tgz ] || return 1
	cmd="$(identify_if_gzip "$image")cat"
	case "$cmd" in cat|zcat) ;; *) return 1;; esac
	$cmd < "$image" > "$dir/image.tar" || return 1
	listing="$(tar tf "$dir/image.tar")" || return 1
	[ "$listing" = 'sysupgrade-cudy_tr3600-v1/
sysupgrade-cudy_tr3600-v1/CONTROL
sysupgrade-cudy_tr3600-v1/kernel
sysupgrade-cudy_tr3600-v1/root' ] || return 1
	tar tvf "$dir/image.tar" > "$dir/types" || return 1
	kinds="$(awk '{print substr($1,1,1)}' "$dir/types")"
	[ "$kinds" = 'd
-
-
-' ] || return 1
	tar xOf "$dir/image.tar" sysupgrade-cudy_tr3600-v1/kernel > "$dir/kernel" || return 1
	tar xOf "$dir/image.tar" sysupgrade-cudy_tr3600-v1/root > "$dir/root" || return 1
	CUDY_KERNEL_BYTES="$(wc -c < "$dir/kernel" | tr -d ' ')"
	CUDY_ROOT_BYTES="$(wc -c < "$dir/root" | tr -d ' ')"
	cudy_tr3600_uint "$CUDY_KERNEL_BYTES" && [ "$CUDY_KERNEL_BYTES" -gt 0 ] || return 1
	cudy_tr3600_uint "$CUDY_ROOT_BYTES" && [ "$CUDY_ROOT_BYTES" -gt 0 ] || return 1
	[ "$(identify "$dir/root" cat)" = squashfs ] || return 1
	[ "$(identify "$dir/kernel" cat)" = fit ] || return 1
	CUDY_KERNEL_SHA="$(cudy_tr3600_file_hash "$dir/kernel")" || return 1
	CUDY_ROOT_SHA="$(cudy_tr3600_file_hash "$dir/root")" || return 1
}

cudy_tr3600_integrity_volume() {
	local ubi="$1" wanted="$2" path count=0 found=
	for path in /sys/class/ubi/"${ubi}"_*; do
		[ -f "$path/name" ] || continue
		[ "$(cat "$path/name")" = "$wanted" ] || continue
		count=$((count + 1)); found="$path"
	done
	[ "$count" = 1 ] || return 1
	[ "$(cat "$found/upd_marker")" = 0 ] && [ "$(cat "$found/corrupted")" = 0 ] || return 1
	[ "$(cat "$found/type")" = dynamic ] && [ "$(cat "$found/alignment")" = 1 ] || return 1
	printf '%s\n' "${found##*/}"
}

cudy_tr3600_integrity_attached() {
	local mtd
	mtd="$(find_mtd_index ubi)" || return 1
	cudy_tr3600_uint "$mtd" || return 1
	[ "$(cat /sys/class/ubi/"$CUDY_UBI"/mtd_num)" = "$mtd" ]
}

cudy_tr3600_integrity_layout() {
	local ubi name volume attr value available reclaim=0 need kernel_ebs root_ebs
	ubi="$(nand_find_ubi ubi)" || return 1
	case "$ubi" in ubi[0-9]*) ;; *) return 1;; esac
	cudy_tr3600_uint "${ubi#ubi}" || return 1
	CUDY_UBI="$ubi"
	cudy_tr3600_integrity_attached || return 1
	CUDY_LEB="$(cat /sys/class/ubi/"$ubi"/eraseblock_size)"
	available="$(cat /sys/class/ubi/"$ubi"/avail_eraseblocks)"
	cudy_tr3600_uint "$CUDY_LEB" && [ "$CUDY_LEB" -gt 0 ] || return 1
	cudy_tr3600_uint "$available" || return 1
	# Additional volumes such as provisioning remain untouched.
	for name in u-boot-env kernel rootfs kernel2 rootfs2 rootfs_data; do
		volume="$(cudy_tr3600_integrity_volume "$ubi" "$name")" || return 1
		for attr in usable_eb_size reserved_ebs; do
			value="$(cat /sys/class/ubi/"$volume"/"$attr")"
			cudy_tr3600_uint "$value" && [ "$value" -gt 0 ] || return 1
			[ "$attr" != usable_eb_size ] || [ "$value" = "$CUDY_LEB" ] || return 1
		done
		case "$name" in "$CI_KERNPART"|"$CI_ROOTPART"|rootfs_data) reclaim=$((reclaim + value));; esac
		[ "$name" != rootfs_data ] || CUDY_DATA_EBS="$value"
	done
	kernel_ebs=$(((CUDY_KERNEL_BYTES + CUDY_LEB - 1) / CUDY_LEB))
	root_ebs=$(((CUDY_ROOT_BYTES + CUDY_LEB - 1) / CUDY_LEB))
	need=$((kernel_ebs + root_ebs + CUDY_DATA_EBS))
	[ "$need" -le $((available + reclaim)) ] || return 1
	CUDY_DATA_BYTES=$((CUDY_DATA_EBS * CUDY_LEB))
	cudy_tr3600_uint "$CUDY_DATA_BYTES" && [ "$CUDY_DATA_BYTES" -gt 0 ]
}

cudy_tr3600_integrity_preflight() (
	local dir
	dir="$(mktemp -d /tmp/tr3600-integrity.XXXXXX)" || exit 1
	trap 'rm -rf "$dir"' EXIT
	cudy_tr3600_integrity_payload "$1" "$dir" && cudy_tr3600_integrity_layout
)

cudy_tr3600_invalidate_target() {
	local slot="$CUDY_TR3600_UPGRADE_SLOT"
	case "$slot" in 0|1) ;; *) return 1;; esac
	[ "$slot" != "$CUDY_TR3600_BOOT_SLOT" ] || return 1
	fw_setenv -c "$CUDY_TR3600_FW_ENV_CONFIG" "dual_boot.slot_${slot}_invalid" 1 || return 1
	[ "$(fw_printenv -c "$CUDY_TR3600_FW_ENV_CONFIG" -n "dual_boot.slot_${slot}_invalid")" = 1 ] &&
	[ "$(fw_printenv -c "$CUDY_TR3600_FW_ENV_CONFIG" -n dual_boot.current_slot)" = "$CUDY_TR3600_BOOT_SLOT" ]
}

cudy_tr3600_integrity_recreate() {
	local name vol
	cudy_tr3600_integrity_attached || return 1
	for name in "$CI_KERNPART" "$CI_ROOTPART" rootfs_data; do
		vol="$(cudy_tr3600_integrity_volume "$CUDY_UBI" "$name")" || return 1
		nand_remove_ubiblock "$vol" || return 1
	done
	for name in "$CI_KERNPART" "$CI_ROOTPART" rootfs_data; do
		ubirmvol "/dev/$CUDY_UBI" -N "$name" || return 1
	done
	ubimkvol "/dev/$CUDY_UBI" -N "$CI_KERNPART" -s "$CUDY_KERNEL_BYTES" || return 1
	ubimkvol "/dev/$CUDY_UBI" -N "$CI_ROOTPART" -s "$CUDY_ROOT_BYTES" || return 1
	ubimkvol "/dev/$CUDY_UBI" -N rootfs_data -s "$CUDY_DATA_BYTES"
}

cudy_tr3600_integrity_verify() {
	local name="$1" bytes="$2" expected="$3" dir="$4" vol actual capacity
	vol="$(cudy_tr3600_integrity_volume "$CUDY_UBI" "$name")" || return 1
	[ -c "/dev/$vol" ] || return 1
	capacity="$(cat /sys/class/ubi/"$vol"/reserved_ebs)"
	cudy_tr3600_uint "$capacity" || return 1
	[ "$bytes" -le $((capacity * CUDY_LEB)) ] || return 1
	head -c "$bytes" "/dev/$vol" > "$dir/readback" || return 1
	[ "$(wc -c < "$dir/readback" | tr -d ' ')" = "$bytes" ] || return 1
	actual="$(cudy_tr3600_file_hash "$dir/readback")" || return 1
	[ "$actual" = "$expected" ] || return 1
	cudy_tr3600_integrity_volume "$CUDY_UBI" "$name" >/dev/null
}

cudy_tr3600_integrity_upgrade() (
	local dir rootvol kernvol datavol actual
	dir="$(mktemp -d /tmp/tr3600-integrity.XXXXXX)" || exit 1
	trap 'rm -rf "$dir"' EXIT
	cudy_tr3600_integrity_payload "$1" "$dir" || exit 1
	cudy_tr3600_integrity_layout || exit 1
	cudy_tr3600_invalidate_target || exit 1
	cudy_tr3600_integrity_recreate || exit 1
	rootvol="$(cudy_tr3600_integrity_volume "$CUDY_UBI" "$CI_ROOTPART")" || exit 1
	kernvol="$(cudy_tr3600_integrity_volume "$CUDY_UBI" "$CI_KERNPART")" || exit 1
	ubiupdatevol "/dev/$rootvol" -s "$CUDY_ROOT_BYTES" "$dir/root" || exit 1
	ubiupdatevol "/dev/$kernvol" -s "$CUDY_KERNEL_BYTES" "$dir/kernel" || exit 1
	sync || exit 1
	cudy_tr3600_integrity_verify "$CI_KERNPART" "$CUDY_KERNEL_BYTES" "$CUDY_KERNEL_SHA" "$dir" || exit 1
	cudy_tr3600_integrity_verify "$CI_ROOTPART" "$CUDY_ROOT_BYTES" "$CUDY_ROOT_SHA" "$dir" || exit 1
	datavol="$(cudy_tr3600_integrity_volume "$CUDY_UBI" rootfs_data)" || exit 1
	actual="$(cat /sys/class/ubi/"$datavol"/reserved_ebs)"
	[ "$actual" = "$CUDY_DATA_EBS" ] || exit 1
	[ "$(fw_printenv -c "$CUDY_TR3600_FW_ENV_CONFIG" -n dual_boot.current_slot)" = "$CUDY_TR3600_BOOT_SLOT" ]
)
