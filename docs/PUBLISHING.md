# GitHub 发布准备

当前只建立本地 Git 仓库，不创建远程、不推送、不发布 Releases。

## 纳入范围

根 .gitignore 使用明确允许清单。work、outputs、lfs 默认全部忽略，保留本地原件。
只有 configs、patches、scripts、docs、.github 和根说明进入版本管理。
检查实际 staged/tracked 清单比仅依赖 ignore 更重要；git add -f 可绕过规则。

在公开托管前完成 docs/REVIEW.md 中 P0 事项。尤其应先解决实验 QModem 差异的授权问题；可以先在私有仓库协作，私有托管也不替代许可。
新建 GitHub 空仓库后按服务提示设置 remote，先检查 git remote -v 和 git ls-files，再推送 main。
不要将用户名、token、密码写进 remote URL。将来固件使用 Releases 交付，并附对应源提交、配置、差异、notice 和哈希，避免大文件进入 Git 历史。

## 本地原件

历史一键刷机、重启、修复脚本仍留在 work，仅作为事件记录。
其中有从 Codex 会话查找旧凭据的包装代码，不可复制到公开项目，也不应成为可复用工具。
历史输出 README 是当时快照；更正后的结论以本仓库 docs 为准。

## 本次公开发布方式

用户已明确授权创建公开 CWEIB/tr3600-openwrt。公开导出采用新的受检源码快照，不携带历史设备资料；本地完整实验历史仍保留。实验 QModem 差异在明确许可前不纳入公开快照。构建 BIN 以测试预发布附件发布，不写入 Git 历史；对应迁移教程与第三方说明同时发布。
