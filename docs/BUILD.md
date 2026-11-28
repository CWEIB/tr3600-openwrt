# 固定版本构建

这条路线复现历史 OpenWrt 6.18 设备分支，不代表 2026-11-27 的官方支持状态。
完整构建应在 Linux/WSL2 ext4 下进行，预留足够磁盘；源码不要放在 /mnt/c 或 /mnt/d。

## 准备

取得 OpenWrt 源码，检出 configs/sources.lock.json 的 openwrt.base_commit。
在干净工作树上运行：

```sh
python3 /path/to/this-project/scripts/prepare-source.py /path/to/openwrt
```

工具先核对基础提交和干净状态，再逐个应用 patches/openwrt/series。
它不下载软件、不执行 git reset、不刷写设备；失败会保留已应用部分供审查。
这组补丁特意不携带历史 Aurora vendor 提交，需要独立获取下面的固定版本。

## 软件包

1. 将 configs/feeds.conf.pinned 复制为源码树 feeds.conf.default。
2. 在源码树执行 ./scripts/feeds update -a 与 ./scripts/feeds install -a；逐个核对 feed HEAD 与固定值。
3. 克隆 Aurora，检出 sources.lock.json 的 aurora.commit；将工作树内容（排除 .git）放入 package/luci-theme-aurora。
4. 克隆 OpenClash，检出 sources.lock.json 的 openclash.commit；将其 luci-app-openclash 子目录放入 package/luci-app-openclash。
5. 将 configs/tr3600-6.18-services.config 复制为 .config；将 configs/files 下的文件合入源码树 files/。
6. 执行 make defconfig，确认仅选择 cudy_tr3600-v1，随后 make download 和完整 make -jN。失败时对具体失败包用 -j1 V=s 取证。

configs/minimal.config 与 services.fragment.config 是补充配置片段，不应与完整配置无条件混用。
内核模块选择变动后必须重建内核及 kmod，检查包内存在真实 .ko，避免只有元数据的空包。

## 实验补丁

RM520N 补丁不包含在默认 series 中。如开展本地实验，在 QModem 固定提交工作树先执行 git apply --check，再应用 patches/experimental/qmodem-rm520n-rawip.patch。
它修改 feed，不能只用 OpenWrt 主仓库 HEAD 表示完整源码状态。该补丁的许可与长期稳定性尚待解决。

## 产物记录

保存完整 .config、diffconfig、源与 feed 提交、未提交差异、工具链版本、构建日志、profiles.json、包 manifest、二进制大小和 SHA-256。
先通过离线检查、sysupgrade 格式检查和双槽模拟，才能另行安排实机升级。
本次资料整理不重编译固件，也不宣称新源码构建产物与历史镜像逐字节一致。

## 离线补丁重建检查

已有历史 Git 对象时，在 Linux/WSL 执行：

```sh
python3 scripts/check-patch-series.py /path/to/openwrt /path/to/qmodem
```

检查器在临时目录重建原始文件，逐项检查并应用补丁，与历史目标源码比较。它不修改两个输入源码仓库，也不访问网络或路由器。

## v2 候选与自动检查

默认 prepare-source.py 保持历史序列。显式添加 --profile integrity-v2 才应用 0006 完整性补丁；新镜像带独立格式标记，要求清空共享数据，详见 [v2 约束](INTEGRITY-V2.md)。

source-check.yml 在 push/PR/手动触发时只做资料检查、固定工具构建、历史源码重建及候选失败注入。权限 contents:read，无发布步骤。GitHub 远程运行尚未发生；本地已使用同一测试入口执行成功。

## 整机编译与发布验收

在已准备好 v2、锁定 feeds、主题与插件的 Linux ext4 源码树执行：

```sh
bash /path/to/project/scripts/build-firmware.sh /path/to/openwrt 6
python3 /path/to/project/scripts/audit-firmware-release.py /path/to/openwrt /path/to/new-release-output
```

验收器读取实际 BIN 元数据并解包，检查 v2 helper、stage2 工具、真实内核模块及默认配置；只导出到不存在的新目录。它不联网访问设备、不刷写。完整源码准备依赖仍按本页上方固定版本步骤进行。

## Linux 6.18.64 与 mt76 测试分支

在干净的 OpenWrt 提交 `5fb8f35f600bd62eae98e20783343972ecfd96ed` 上运行：

```sh
python3 /path/to/this-project/scripts/prepare-source.py /path/to/openwrt --profile kernel-6.18.64
```

该组合沿用 RC1 的设备定义、双槽 v2 升级逻辑、应用与 feeds 锁定值。第一轮无线对照采用上游 mt76 `0936617dc529ff9da0385221d3fa6de732231177` 的配方，省略历史 0005 TXWI 补丁。按上文准备 feeds 和应用后使用 `scripts/build-firmware.sh` 完整编译。

候选 CI 在新基线上调用实际升级函数进行隔离测试。整机编译、真实 BIN 解包与模拟升级，以及同一硬件上的 IPv4 NAT 到无线客户端下载、持续吞吐和 Wi-Fi 重启后重连，分别记录结果。RC1 的清空配置约束和实机验收要求仍适用。
