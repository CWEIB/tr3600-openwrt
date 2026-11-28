# TR3600 社区仓库对照（2026-11-27）

## 2026-11-28 更新

设备支持另有面向 main 的 [PR #25860](https://github.com/openwrt/openwrt/pull/25860/files)。核对时 #24581、#24596、#25860 均未合并。#25860 配方接受 R126；本项目 v2 仍要求专用镜像标记及对应迁移检查。

[GPL 镜像构建说明](https://github.com/cudy-gpl-mirror/cudy-gpl-mt7987-tr3600-wr5000/blob/a12dfa666471fdb1b942aaac93c37105cbf76d8f/Readme.txt) 将 TR3600 对应到 R126、WR5000 对应到 R124。[R126 配置目录](https://github.com/cudy-gpl-mirror/cudy-gpl-mt7987-tr3600-wr5000/tree/a12dfa666471fdb1b942aaac93c37105cbf76d8f/21.02/package/extra/mtk_mt7993/uboot-atf-mtk/configs/R126) 可用于核对启动配置及板级定义。

[RC1](releases/2026-11-27-rc1.md) 已实现下文列出的写前标无效及写后回读检查，已完成离线验收。下一候选基线选用 OpenWrt 5fb8f35f、Linux 6.18.64、mt76 0936617d，优先检查原 TXWI 场景、无线重启重连及 1G WAN 的 EEE。RC1 的真实 NAND 双向升级与断电恢复仍待验证。

范围：公开 GitHub 页面、API 与原始源码只读检查；与本地 main 的补丁/配置比较。未刷机、未访问路由器、未更改构建基线，也没有进行社区固件实机验收。
仓库 README 和 Release 声明均属于发布者陈述，不等于本工程验证。

## 官方支持状态

GitHub API 核对：OpenWrt PR #24581 和 #24596 均为 open、merged=false。
前者 head=6d99cc1ee93424cae10285f83f015fc8a7c31713；后者 head=046aec0dccd90f5a156cb8e9725c121c81955dd3。
检索 OpenWrt main、ImmortalWrt master 与 openwrt-25.12 的 filogic.mk，均无 tr3600 字样，且对应 DTS 精确路径返回 404。
这能证明所检查路径/配方尚无该设备定义；没有据此遍历全部官方镜像目录或断言所有分支均无支持。

- [OpenWrt main PR](https://github.com/openwrt/openwrt/pull/24581)
- [OpenWrt 25.12 PR](https://github.com/openwrt/openwrt/pull/24596)
- [ImmortalWrt master 镜像配方](https://github.com/immortalwrt/immortalwrt/blob/master/target/linux/mediatek/image/filogic.mk)

## 已核对的社区工程

| 仓库 | 本次读取的版本 | 适合参考 | 限制 |
| --- | --- | --- | --- |
| [hyqhyq3/openwrt-cudy-tr3600](https://github.com/hyqhyq3/openwrt-cudy-tr3600) | v1.0.0，58d04da；另读取 main 修正补丁 | 25.12 适配、LED/PWM/温控 | 5 GHz MAC +16 与本机历史 +2 冲突 |
| [EDBWDY/cudy-tr3600-openwrt](https://github.com/EDBWDY/cudy-tr3600-openwrt) | b80b855acf71052f86ade6a289af71b993a137b5 | 分阶段构建、候选验证、同次构建包归档、管理插件 | 硬件补丁沿用 hyqhyq3；加速实验不能视为本机已验证 |
| [ianhsu927/cudy-tr3600-openwrt](https://github.com/ianhsu927/cudy-tr3600-openwrt) | 70c3c41595b643693fc02438abbe19573486bec1 | Actions 构建、默认值测试、诊断插件与版本记录 | 声明尚未真机验证；部分来源跟随分支而非固定提交 |
| [e2720515-cloud/openwrt-cudy-tr3600](https://github.com/e2720515-cloud/openwrt-cudy-tr3600) | 7aa17aba83838955bab282e1277ce3c08f49589d | 双槽源码包、升级契约、失败注入、公开清单 | 明确 source-only；升级器存在 ubi0/环境配置/卷数约束，不能直接套用 |
| [Crostia/openwrt-Cudy-TR3600-v1](https://github.com/Crostia/openwrt-Cudy-TR3600-v1/releases) | v1.9 发布记录 | 与我们同为 31ef805、6.18.54、mt76 be5ce791，可比较集成项 | 相同版本线不是更新的驱动修复；声明关闭 WED |

hyqhyq3、EDBWDY、ianhsu927 的硬件适配存在继承关系，不能计为三个独立硬件验证样本。

## 硬件参数如何处理

我们的 0001+0002 已有 GPIO48 白灯、GPIO46 红灯、PWM0，以及 65/72/80/88 摄氏度的分级温控。
这些与 hyqhyq3 的主要零售修正一致，不需要重复叠加相同补丁。

MAC 需要独立决策：我们使用 LAN +0、WAN +1、2.4 GHz +0、5 GHz +2；hyqhyq3 与 EDBWDY 使用 5 GHz +16。
现阶段保留本机历史 +2，不以社区数量覆盖实机来源。补原厂/过渡/本工程各接口的脱敏偏移表，再选择匹配原厂还是地址唯一策略；2.4 GHz +0 与 LAN 重复必须说明。
参考 e2720515 的 GPIO0 极性、风扇 GPIO5 测速中断、PHY GPIO41 中断/复位延时只能作为待查线索；该候选仍使用 PWM1，与本机历史 PWM0 冲突，不可全量移植。

来源：
- [hyqhyq3 硬件差异](https://github.com/hyqhyq3/openwrt-cudy-tr3600/blob/main/cudy-tr3600-v1-fixes.patch)
- [EDBWDY 硬件差异](https://github.com/EDBWDY/cudy-tr3600-openwrt/blob/b80b855acf71052f86ade6a289af71b993a137b5/patches/cudy-tr3600-v1-fixes.patch)
- [e2720515 实验硬件差异](https://github.com/e2720515-cloud/openwrt-cudy-tr3600/blob/7aa17aba83838955bab282e1277ce3c08f49589d/device/patches/openwrt-25.12/0001-mediatek-filogic-cudy-tr3600-v1-hardware-corrections.patch)

## P0：双槽写入完整性

我们的 0003 已有槽位/环境交叉核对、按卷名定位及写失败处理，但目标写入前没有明确设置 invalid=1；写后主要依赖 ubiupdatevol 返回值，没有本地实现的 kernel/rootfs SHA-256 回读。
建议在下一版单独加入：

1. 升级元数据加入独立格式标记，核验 board、标记唯一性、tar 成员及格式，拒绝同名但启动/卷契约不同的镜像。
2. 在第一个持久写操作前，将未活动槽标为 invalid=1 并检查写入结果。
3. 写后按 payload 长度回读 kernel/rootfs 并核对哈希，再验证共享 rootfs_data 的预期行为。
4. 只有所有核验通过才标 target valid 并切换；任一失败保留当前槽选择。
5. 把真实编排函数纳入隔离 stub 测试，包括容量不足、环境写失败、短写、校验不符、配置恢复失败等。
6. 明确共享 overlay 的清空/保留策略和阶段：槽回退不等于数据回退。

借鉴安全约束，不直接复制参考升级器：它依赖 ubi0 和指定环境文件格式，契约描述六卷；我们的历史实机还出现 provisioning 卷及动态卷编号。必须先让新增检查支持本机实际布局。
参考源码是实验候选，模拟不能代替两方向升级与恢复的实机验收。

- [参考升级契约](https://github.com/e2720515-cloud/openwrt-cudy-tr3600/blob/7aa17aba83838955bab282e1277ce3c08f49589d/docs/dual-slot-upgrade-contract.md)
- [参考实现](https://github.com/e2720515-cloud/openwrt-cudy-tr3600/blob/7aa17aba83838955bab282e1277ce3c08f49589d/package/tr3600-dualslot-upgrade/files/zz-tr3600-dualslot.sh)
- [真实编排函数的隔离测试](https://github.com/e2720515-cloud/openwrt-cudy-tr3600/blob/7aa17aba83838955bab282e1277ce3c08f49589d/tests/test_upgrade_execution.py)

## P1：构建与发布工程

保留我们当前锁定提交的方式；不要照搬跟随 main/分支下载的部分。
借鉴 ianhsu927 和 EDBWDY，将 CI 分为资料检查、源码准备、配置核验、构建、镜像离线验收、候选归档和人工发布。
默认只检查与生成 artifact；单独的发布步骤仅在核验通过后进行。
产物应包含配置、源/feeds/主题/插件的真实提交、补丁哈希、包 manifest、profiles、构建日志、SHA-256 和同次 kmod 包。
新增插件仅作为可选 profile；不要同时安排内核温控和用户态风扇服务争夺 PWM，也不要让多个后端控制同一 LED。

- [ianhsu927 Actions](https://github.com/ianhsu927/cudy-tr3600-openwrt/blob/70c3c41595b643693fc02438abbe19573486bec1/.github/workflows/build.yml)
- [ianhsu927 源码准备](https://github.com/ianhsu927/cudy-tr3600-openwrt/blob/70c3c41595b643693fc02438abbe19573486bec1/scripts/prepare.sh)
- [EDBWDY 工作流](https://github.com/EDBWDY/cudy-tr3600-openwrt/tree/b80b855acf71052f86ade6a289af71b993a137b5/.github/workflows)

## P1：mt76 升级策略

本次读取的 OpenWrt main mt76 配方引用 2026-10-28 / 0936617dc529ff9da0385221d3fa6de732231177。
对应 mac.c 用 host_txd 条件控制填写 TXWI 和 APPLY_TXD，仍不等价于我们 0005 的无条件填写。
因此旧基线保留 0005；新增测试基线则重新审查条件、芯片型号与配套 firmware，先测试不带旧 workaround 的结果，再决定是否重写补丁。
新版本源码不一定包含当前问题的等价修复，旧补丁也不能不经检查直接叠加。

Issue #1043 中可定位 kyoto44 在 2026-05-10 给出的补丁，以及 fildunsky 在 2026-07-02 发布的 link_id 适配。归因可补齐，许可仍需单独确认。

- [OpenWrt mt76 配方](https://github.com/openwrt/openwrt/blob/main/package/kernel/mt76/Makefile)
- [固定 mt76 源码](https://github.com/openwrt/mt76/blob/0936617dc529ff9da0385221d3fa6de732231177/mt7996/mac.c)
- [原讨论与补丁](https://github.com/openwrt/mt76/issues/1043)

## 基线选择与实施顺序

先保留现有 6.18 历史分支，优先处理双槽安全、CI 和许可。需要 25.12 时另建测试路线，不将 6.12 的 DTS/升级钩子直接混进 6.18。
随后补 MAC/温控/USB 单变量验证，最后在隔离分支评估新 mt76 与配套固件。
RM520N、USB 独立供电链路与 DNS 的既有待验收项继续保留；本次没有找到可证明修复本机 Hub 断连或 RM520N 长期稳定性的直接证据。
