# 本地工程检查

2026-11-27 完成历史源码对象核对和离线补丁重建：

- OpenWrt 固定基础提交、五个补丁顺序检查及应用通过。
- OpenWrt 重建的 9 个文件与历史目标提交一致。
- QModem 四文件实验差异检查及应用通过，与修改工作树一致。
- 原始源码仓库及路由器未被修改。

运行 python scripts/verify-project.py 验证工程清单、相对链接与入库边界。
SHA 清单覆盖工程配置、补丁、工具与文档；修改后需要主动重新生成清单。

本轮新增验证：历史五补丁链重建一致，0006 生成一致、应用通过；真实 fwtool/jsonfilter + BusyBox ash 的 13 个测试组通过（含组内多个失败场景）。原生工具已从固定 SHA 归档隔离构建。GitHub Actions 尚未远程运行，整机固件与硬件验收未执行。

更新文件哈希前先 git add 明确的文件，再执行 python scripts/update-manifest.py，最后暂存 configs/project-sha256.txt。验证器同时检查清单覆盖全部 tracked 文件，避免新增文件漏检。

RC1 已完成实际整机 BIN 构建和解包审计、实际 BIN 的隔离升级以及 metadata 1.1 回归：15 组升级测试和 6 组迁移测试通过。301 个对应安装包归档，无缺项。远程 GitHub CI 状态另行核对，真实设备未操作。
