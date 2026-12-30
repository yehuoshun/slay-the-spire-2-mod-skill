# STS2 v0.115 原生目录审计摘要（AutoAnthony）

> 审计对象：`mewcodex/AutoAnthony` v0.3.190 / HEAD `644a81f`，对应 STS2 v0.115。本文是从已保留的上游源码/文档审计证据整理出的学习记录；v0.114 章节仍保留在 `references/cardgen/` 中作为历史迁移依据。

## 结论

- 原生目录保持 **660 条记录**：**567 条可执行**，**93 条只读结构化参考**。
- 普通原生池成员关系未改变；Fool 仍是独立池，不能把多人专用内容并入普通池统计。
- 本轮核对 **1,125 个组件来源**、**30 张重做 native card**、**8 个 selector operation**。
- **43 个 multiplayer-only 槽位/卡**单独登记；`MultiplayerConstraint` 与 `CanBeGeneratedInCombat` 是两个不同维度，必须分别检查。

## 结构性要求

1. selector operation 采用 append-only schema：保留完整 `definition.Operations` 顺序、结构化 RuntimeSpec 与来源组件索引。
2. `ChaosCardRegistry.Count` 按属性理解；卡池数量使用 `TypesFor(pool).Count` 或 `ChaosRunDefinitions.CountFor(pool)`，按槽获取定义使用 `TryGetGeneratedCardSlot`。
3. 版本号相同不等于二进制兼容。STS2 v0.115 与 AutoAnthony v0.3.190 必须一起重编，尤其注意 C# `const` 内联和 record 构造/解构签名变化。

## Fool 运行期检查

- 同一回合清除并重新获得旋律可以重复完成，嵌套 play 保持事件顺序。
- Lullaby 不对后续获得的旋律追溯触发。
- Harmonic Shield 按每个事件结算格挡。
- 旧/新 replay 的到期和消耗分开记账。
- `F:NextShotVulnerable`、`F:LoseAllMelodies`、`F:ReplayMelodyCards`、`F:NextShotKills`、`F:OnArrowDislodged` 通过结构化 trigger/condition 表达。

## 审计边界

这份记录用于同步 skill 文档和迁移清单，不替代真实引擎回归。真实 Steam transport、双人重连、Steam Cloud 等未覆盖项继续按上游审计的未覆盖项处理。
