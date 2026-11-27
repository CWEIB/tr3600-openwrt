# TR3600 V1：v2 测试固件升级与回退

本教程对应本仓库 integrity-v2 候选固件。仅适用于 Cudy TR3600 V1 / R126；它经过构建、镜像与隔离执行检查，尚未完成真实 NAND 双向升级和断电恢复验收。

**本版本要求清空配置。共享 rootfs_data 会被重建；安装插件、配置、overlay 中的数据都会丢失。两套 kernel/rootfs 不代表两套独立配置。**

## 先确认自己属于哪条路线

| 当前系统 | 操作 |
| --- | --- |
| 已运行本项目旧 6.18.54 双槽版本，updater 哈希与迁移工具要求一致 | 使用下方受限迁移包检查并临时安装 v2 updater，再升级 |
| 已运行本项目 v2，镜像格式标记一致 | 兼容性测试通过后使用 sysupgrade -n |
| Cudy 原厂、过渡固件、其他社区 OpenWrt、ImmortalWrt 或版本不明 | 不直接使用本迁移包；先单独核对 boot_param、UBI、环境与恢复方案 |

Cudy 官方资料描述原厂 Web → 官方过渡固件 → OpenWrt 的通用路径，但它不证明任意来源的双槽 updater 与本固件兼容。本发布不携带原厂/过渡镜像，也不自动改写 bootloader。

## 1. 下载、校验与设备外备份

从同一个 GitHub 预发布下载 sysupgrade BIN、SHA256SUMS、迁移包（如适用）、构建记录。
initramfs-kernel.bin 用于内存启动/调试，不是日常升级文件；不能把它上传到 sysupgrade 页面。

Windows：

```powershell
Get-FileHash -Algorithm SHA256 .\openwrt-tr3600-v1-integrity-v2-sysupgrade.bin
```

将输出与发布 SHA256SUMS 中对应文件逐字比较。哈希文件只校验传输一致性，不能代替确认仓库来源。

通过网线连接 LAN，先备份并下载到电脑：

```sh
sysupgrade -b /tmp/tr3600-config-backup.tar.gz
ubus call system board
cat /proc/cmdline
cat /proc/mtd
cat /etc/fw_env.config
fw_printenv dual_boot.current_slot dual_boot.slot_0_invalid dual_boot.slot_1_invalid
```

配置归档包含秘密信息，禁止上传公开仓库。关键 boot/calibration/env/当前和目标 kernel/rootfs 分区或卷备份应另行核对并校验，已有旧备份也应检查是否仍对应当前状态；不要照抄固定 mtd 或 UBI 编号。

升级前停止会影响网络/存储的应用，断开不需要的 USB 数据设备，并确认设备外备份可读取、恢复入口可用。升级过程不要断电或主动重启。

## 2. 将镜像放到 /tmp

将 sysupgrade BIN 上传到路由器 /tmp；如适用，把 migration-v2.tar.gz 同时上传。重新在路由器校验 BIN 哈希：

```sh
sha256sum /tmp/openwrt-tr3600-v1-integrity-v2-sysupgrade.bin
```

保持空闲 RAM 充足。v2 updater 在 /tmp 暂存镜像、tar、载荷和回读数据，内存不足将拒绝或中止；不要并行运行大内存任务。

## 3. 旧项目版本的受限迁移（首次进入 v2 才需要）

迁移工具只接受 board=cudy,tr3600-v1、内核 6.18.54、原 updater SHA-256=96ca396b385a2661a8f0bf9c95450a4b4a611e533fa21abd5abab92e727713dc。
它先核对迁移包哈希、当前槽/环境、卷健康、容量与 v2 镜像元数据；不匹配即退出。不要修改脚本绕过这些门槛。

```sh
mkdir -p /tmp/tr3600-migration-v2
tar -xzf /tmp/migration-v2.tar.gz -C /tmp/tr3600-migration-v2
sh /tmp/tr3600-migration-v2/migrate-integrity-v2.sh --check /tmp/openwrt-tr3600-v1-integrity-v2-sysupgrade.bin
```

看到 MIGRATION_CHECK_OK 后，确认设备外备份和清空配置的决定，再临时替换升级脚本：

```sh
sh /tmp/tr3600-migration-v2/migrate-integrity-v2.sh --install /tmp/openwrt-tr3600-v1-integrity-v2-sysupgrade.bin
```

该步骤只安装 updater 并运行兼容性检查，不刷写或重启；兼容性失败会恢复原 updater。成功后原 updater 备份在 /tmp/tr3600-before-updater-v2/platform.sh。
若决定取消且还没开始升级，恢复原 updater 并删除新 helper：

```sh
cp /tmp/tr3600-before-updater-v2/platform.sh /lib/upgrade/platform.sh
rm /lib/upgrade/tr3600-integrity.sh
```

临时 updater 安装在 overlay 中，成功清空升级后由新固件提供的版本接管。

## 4. 兼容性测试与正式升级

```sh
sysupgrade -T -n /tmp/openwrt-tr3600-v1-integrity-v2-sysupgrade.bin
```

必须通过；不要用 -F 强制。若缺 v2 标记、当前槽不一致、卷健康/容量异常、存在旧配置备份，先停止取证。

确认无需保留配置后，由你手动执行：

```sh
sysupgrade -n /tmp/openwrt-tr3600-v1-integrity-v2-sysupgrade.bin
```

SSH 会在升级阶段退出。不要因断线或返回不确定而重发命令。预计等待数分钟，再检查 DHCP/邻居表；若 5 分钟仍未恢复，保持供电并通过既定恢复方案排查。

## 5. 升级后验收

清空配置后管理地址以固件默认值/实际 DHCP 情况为准（默认 OpenWrt 通常是 192.168.1.1）。首次登录立即设置自己的密码，不沿用公开固定密码。

检查：

```sh
ubus call system board
cat /proc/cmdline
cat /sys/module/boot_param/parameters/boot_image_slot
cat /sys/module/boot_param/parameters/upgrade_image_slot
fw_printenv dual_boot.current_slot dual_boot.slot_0_invalid dual_boot.slot_1_invalid
```

应进入原先未活动槽，rootfs 卷名与槽一致；LAN/WAN、DNS、两频 Wi-Fi、风扇/温度、LED、USB 和 UBI 卷健康均需验收。
本发布没有用户网络配置、OpenClash 订阅/Mihomo 内核、Samba 共享或蜂窝自动拨号配置，按实际需求重新设置。RM520N 本地实验修复未集成。

## 6. 回退边界

备用槽保留 kernel/rootfs，不能恢复已被清空的共享数据。不要假设任意备用槽均健康可启动。
如新系统可登录，应先按卷名和环境检查备用槽、启动契约与恢复条件，再单独执行经核对的切槽操作。本教程不提供不核对状态就修改环境/强制重启的一键命令。
如无法登录，使用事先确认的恢复入口（串口/厂商恢复）处理；不要向 BL2、Factory、bdinfo、FIP 写入其他设备的数据。

## 发布状态

BIN 可供具备恢复条件的用户进行受控升级测试；构建和离线检查通过不等于真实刷机验收通过。迁移脚本同样需要在实际系统中完成受限检查，不承诺对其他固件通用。
