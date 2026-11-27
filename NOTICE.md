# 来源与许可边界

本工程保留上游来源，不宣称拥有第三方源码、固件及补丁的全部版权。

- OpenWrt 来源：https://github.com/openwrt/openwrt ，基础提交见 configs/sources.lock.json。
- TR3600 初始设备提交 07fe2e125973938ceecea2e68b08fb0bfc5fe5b4 原作者为 soap man；来自原有 soapmancn OpenWrt 工作树的移植。
- mt76 TXWI 本地适配关联 https://github.com/openwrt/mt76/issues/1043 ，发布前需核对原始作者、具体补丁及适用许可，不能仅用 issue reporters 代替署名。
- Aurora、OpenClash、QModem 的来源与固定提交列在 sources.lock.json。

OpenWrt 及其各包有各自许可，不能给整个工程一概添加 MIT 许可。
QModem 中 Quectel-CM 源文件带有 Quectel Proprietary and Confidential 版权标头；仓库只保留本地实验差异，不收录整份供应商源码、二进制或 APK。
只提供差异并不自动取得再分发许可。公开发布该实验补丁或二进制前，必须核实对应版本授权。

尚未选择新编写文档和工具的独立开源许可。本地 Git 管理可继续，公开发布前请补齐许可决定与第三方通知。

2026-11-27 补充来源核对：mt76 issue #1043 可定位 kyoto44 于 2026-05-10 提供的补丁及 fildunsky 于 2026-07-02 给出的 link_id 适配。本工程为后续本地适配，具体授权仍待确认；不将评论者身份当作已取得再分发许可。

本轮 v2 升级 helper、生成工具和执行夹具为本工程新增代码；独立 helper 的逻辑未整份复制社区升级器。补丁上下文仍包含上游 OpenWrt 代码；测试工具使用 fwtool（GPL-2.0）、libubox/jsonfilter（ISC）固定版本，不将其二进制提交入库。自写材料的最终发布许可证仍需由项目所有者选定，本轮未擅自设置全仓库许可证。
