# Cudy TR3600 V1 开发记录与固件补丁

本仓库提供 Cudy TR3600 V1 的 OpenWrt 补丁、固定构建配置和验证记录。
整理日期：2026-11-27。硬件实测记录截至 2026-10-21；本次没有连接路由器，不能把历史状态当作设备当前状态。

目标平台：MediaTek MT7987B / MT7990，OpenWrt mediatek/filogic，历史内核 6.18.54。
不适用于 TR3000 或名称相近的其他型号。

**RC1 测试预发布**　[下载固件和校验值](https://github.com/CWEIB/tr3600-openwrt/releases/tag/integrity-v2-20261127-rc1) · [中文刷机、迁移与回退教程](docs/FLASHING.md)。镜像已完成构建和离线验证，真实 NAND 双向升级和断电恢复尚待验收。升级会清空共享配置区，切回旧槽也无法恢复这些配置。

## 入口

- [构建与复现](docs/BUILD.md)：固定源码、feeds 和补丁顺序。
- [实测证据及限制](docs/VALIDATION.md)：A/B、Wi-Fi、RM520N、DNS 的不同验收阶段。
- [USB 事件与独立供电更正](docs/USB-INVESTIGATION.md)。
- [资料与代码审查](docs/REVIEW.md)：按优先级列出的修正和缺项。
- [安全升级与恢复边界](docs/RECOVERY.md)。
- [发布与隐私](docs/PUBLISHING.md)。
- [来源与许可](NOTICE.md)。

- [社区仓库与修改路线对照（2026-11-27）](docs/UPSTREAM-COMPARISON.md)。

- [双槽完整性 v2 的实现与验证](docs/INTEGRITY-V2.md)。

- [中文刷机、迁移与回退教程](docs/FLASHING.md)：对应 v2 候选；先核对适用范围再操作。

## 仓库内容

| 路径 | 内容 |
| --- | --- |
| configs/ | 固定版本的 feeds、源提交、构建配置与中文默认值 |
| patches/openwrt/ | 设备支持、零售硬件修正、双槽支持、6.18 适配、mt76 TXWI 补丁 |
| patches/experimental/ | 本地实验差异未公开；固件使用锁定的原版 QModem |
| scripts/ | 准备源码及本地资料检查工具，均不操作路由器 |
| docs/ | 经更正的文档与后续验收计划 |

`work/`、`outputs/`、`lfs/` 是历史本地资料，默认不进入 Git。
其中的固件、设备配置、分区备份、原始日志和凭据辅助脚本不应直接发布。
本仓库没有自动刷机、自动软重启或自动拨号工作流；发布由用户明确授权后执行。

## 状态

- OpenWrt 设备与双槽方案：有历史构建和刷机后核验记录，硬件兼容性需要逐机检查。
- mt76 TXWI：历史 r2 模块已验证，用户反馈短期测速正常；长期回归仍欠缺。
- RM520N Raw-IP：短时 IPv4/IPv6 实测收发成功；180 秒稳定性测试未通过。
- USB：观察到父 Hub 和多个子设备同时断连；独立供电已由用户确认，根因未确定。
- DNS：直接 DNS 曾成功，本机 dnsmasq REFUSED；修复未实施。
- 固件：[integrity-v2-20261127-rc1](docs/releases/2026-11-27-rc1.md) 已构建并离线验收，作为测试预发布；未完成真机刷写验收。

本地检查：`python scripts/verify-project.py`。
