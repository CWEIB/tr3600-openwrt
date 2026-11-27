# 双槽完整性 v2 候选

状态：BUILT_OFFLINE_VERIFIED__NOT_HARDWARE_QUALIFIED。2026-11-27 已生成整机 BIN 并完成离线验收，未访问/刷写设备。

## 选择方式

历史五补丁序列继续使用 patches/openwrt/series。新候选使用 series-v2，增加独立的 0006 补丁。

```sh
python3 scripts/prepare-source.py /path/to/clean-openwrt --profile integrity-v2
```

OpenWrt 必须处于 sources.lock.json 的 base_commit，且工作树干净。生成工具以历史 6248ab7d 的 platform.sh/filogic.mk 为输入；check-patch-series.py 会重建并确认生成结果。
候选的 src/upgrade/tr3600-integrity.sh 是维护源，0006 中的同一文件是部署副本，测试会检查二者完全一致。

## 新增约束

- fwtool 成功读取版本 1 或 1.1 的元数据，board 为 cudy_tr3600-v1；supported_devices 同时含真实 board 与唯一的 cudy,tr3600-v1-dualslot-v2 标记。
- tar 只包含设备目录、CONTROL、kernel、root；拒绝额外、重复、符号/硬链接等异常成员，内核 FIT/root SquashFS，载荷非空。
- 同一临时镜像副本用于元数据与载荷提取，临时文件创建/提取失败即停止。
- 使用实际附着的 ubi MTD 对应 UBI 设备，按名称精确识别必需卷，拒绝重复、损坏、未完成更新或异常 geometry。
- 不固定 ubi0、卷 ID 或总卷数；额外 provisioning 卷保留。
- 按现有可用 LEB 加目标槽和共享数据可回收 LEB 计算容量，不将活动槽或额外卷计为可回收空间。
- 首次持久写操作是将未活动槽 invalid=1 并回读确认；随后才移除/重建目标槽和共享数据卷。
- rootfs_data 按已观察容量精确重建，没有最大剩余空间 fallback；目标 kernel/rootfs 写入后回读精确载荷字节，校验长度、SHA-256 和卷健康。
- 全部通过才执行原有单次 fw_setenv 批量提交：target valid + current_slot。提交返回或回读不确定时停止，不自动重发环境写入或重启。

独立元数据标记表达升级格式契约，不是数字签名或来源认证。仍需按发布策略验证签名和可信下载来源。
共享 rootfs_data 会清空；容量保留不等于数据保留，更不等于回退能恢复原 overlay。
拒绝 SAVE_CONFIG=1 和已存在 /tmp/sysupgrade.tgz，调用前必须有设备外备份。
历史原厂/过渡/旧项目镜像没有 v2 标记，会被 v2 拒绝；首次迁移需单独设计验证，不能用 -F 绕过。

## 验证方法

tests/test_upgrade_integrity.py 执行从补丁链导出的实际 platform/helper 函数，仅把 sysfs、/dev 和固定临时路径映射到夹具；UBI 与 U-Boot 环境命令由隔离 stub 实现。
真实 fwtool 读写测试镜像元数据，真实 jsonfilter 解析，BusyBox ash/head/tar/hash 处理实际字节。

已通过 15 个测试组（包含实际发布 BIN 的完整隔离升级流程），含两方向成功、缺失/重复标记、错误 board、异常/空载荷、错误 FIT/SquashFS、保留配置拒绝、已存在配置备份、错误 MTD、重复/损坏卷、容量不足、invalid 写失败或无效、删除/创建失败、短写/损坏写、卷更新标记、数据容量不符、sync/restore/环境提交失败。
所有用例检查活动 kernel/rootfs、u-boot-env 对应夹具内容和 provisioning 未被卷操作改写。环境自身的逻辑状态通过独立 stub 检查。
模拟成功不证明物理 NAND、UBI 字符设备读取或断电恢复成功。环境提交部分成功后的实际状态无法由 shell 返回值完全保证；必须通过真机恢复计划和断电测试验证。

## 本地执行

```sh
python3 scripts/build-native-test-tools.py /path/to/empty-tools-dir
python3 scripts/check-patch-series.py /path/to/openwrt \
  --fwtool /path/to/empty-tools-dir/prefix/bin/fwtool \
  --jsonfilter /path/to/empty-tools-dir/prefix/bin/jsonfilter \
  --busybox /usr/bin/busybox
```

工具构建依赖 C 编译器、CMake、Git、pkg-config、json-c 开发包。可加 --source-root /path/to/openwrt，从已有 dl 固定归档离线构建（需要 zstd），每份归档校验锁定哈希。
本地实际使用 Debian BusyBox 1.37.0、GCC 14.2、固定 fwtool/jsonfilter/libubox 源码完成测试。它不是目标固件 BusyBox 1.38.0 的逐字节等价测试。

## 进入固件前还需要

1. 干净环境构建 v2，检查 fwtool 元数据、打包 helper、stage2 复制的 sha256sum/head/mktemp/jsonfilter 等工具及依赖。
2. 检查可用 RAM；候选会暂存镜像、tar、提取载荷与单组件回读。任何分配失败应在切槽前停止。
3. 在真实 UBI 字符设备验证 head 有限读取与 NAND ECC/短读行为。
4. 安排两个方向升级、保持活动槽、额外卷、配置清空和环境故障/恢复实机验收。
5. 补独立发布授权与来源署名；源码候选不能命名为稳定刷机发行版。

## 本次发布

已完成真实 BIN 解包检查及 15 组升级测试、6 组迁移安装器测试；301 个安装包均已归档，无缺项。发现并修复了实际 OpenWrt metadata_version=1.1 的兼容问题。候选状态不等于真机验收通过，详见 [RC1 记录](releases/2026-11-27-rc1.md)。
