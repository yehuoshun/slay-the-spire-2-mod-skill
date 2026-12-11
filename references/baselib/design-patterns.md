# 纯原生设计模式总纲（从 BaseLib 提炼）

> 模式 2「链式辅助方法」签名校正（`CardPlayState` → `CardPlay`，对齐 card）。旧版存档见 [archive](https://github.com/yehuoshun/slay-the-spire-2-mod-skill-archive/blob/main/references/baselib/v1/design-patterns.md)。

> 本 skill 主推**纯原生**开发：只靠 `0Harmony.dll` + `sts2.dll`，零第三方依赖。
> BaseLib 是优秀的设计参考，本文件把它所有便利机制**转译为纯原生实现**，作为各模块子项的通用地基。
> **基于 BaseLib v3.4.9（ded1337，2026-11-29）** 提炼。

## BaseLib 更新记录

| 版本 | 日期 | 新增内容（影响纯原生设计参考） |
|------|------|------------------------------|
| v3.4.9 | 2026-11-29 | 兼容层再加三组包装（`UpgradeInternal(bool silent)`、`NHotkeyManager` 的 owner `Node` 参数 → [design-patterns-compat.md](design-patterns-compat.md)）、`ModelDb.AllCharacters` 反向补丁取「纯原生角色」+ 图鉴过滤器按坐标排序（✅ → [design-patterns-core.md](design-patterns-core.md)）、`SelfPowerVar`（自身为目标的 Power 预览 → [card-variables.md](../card/card-variables.md)）、`TryFindStateMachineField` 与非静态 async 的 `__instance`（→ [harmony-transpiler-async.md](../harmony/harmony-transpiler-async.md)）、Blitz 模式不注入 Act 1 自定义先古（→ [event-ancient-advanced.md](../event/event-ancient-advanced.md)）、模组配置列表搜索过滤（→ [settings-attributes.md](../settings/settings-attributes.md)）、编译期兼容层改为「工程或 DLL 二选一」 |
| v3.4.8 | 2026-11-12 | 多版本兼容工程化（兼容层独立程序集 + 按 `SemanticVersion` 分档 + 目标方法多签名兜底 → [design-patterns-compat.md](design-patterns-compat.md)）、基块修改钩子真正生效（`ModifyBaseBlockAdditive/Multiplicative`）、Act 1 自定义先古（`HealFromZero` + 原生 `_sharedAncientSubset` 为 null → ✅ [event-ancient-advanced.md](../event/event-ancient-advanced.md)）、自定义战斗牌堆（→ [pile-custom-combat.md](../pile/pile-custom-combat.md)）、`GetDynamicVarSet` / `.smartTitle` / `TooltipSource` 支持球（✅ → [design-patterns-extras.md](design-patterns-extras.md)）、韧性写法清单（✅ → [design-patterns-pitfalls.md](design-patterns-pitfalls.md)）、`IHealthbarForecastContext` 破坏性变更（→ [power-healthbar-forecast.md](../power/power-healthbar-forecast.md)） |
| v3.4.7 | 2026-09-11 | `IPlayCustomPowerSfx`（✅ → [harmony-custom-power-sfx.md](../harmony/harmony-custom-power-sfx.md)）、`HealthBarForecast` 新方向（OutwardFromCurrentHp / InwardFromMaxHp）、`ConfigSection CollapsedByDefault`（✅ → [settings-attributes.md](../settings/settings-attributes.md)）、ModInterop 扩展通用类/方法补丁、自定义资源默认视觉处理 |

> ✅ 标记的项已完成纯原生转译或文档补充。其余为 BaseLib API 自身增量，**不影响本文件的纯原生转译内容**。

## 旧版存档

- 本文件旧版：[design-patterns-v1.md](https://github.com/yehuoshun/slay-the-spire-2-mod-skill-archive/blob/main/references/baselib/v1/design-patterns.md)
- 完整旧版本仓库：[yehuoshun/slay-the-spire-2-mod-skill-archive](https://github.com/yehuoshun/slay-the-spire-2-mod-skill-archive)



## 章节导航

| 内容 | 文件 |
|------|------|
| 自动注册与链式辅助 | [design-patterns-core.md](design-patterns-core.md) |
| 链式辅助方法（转译 Builder） | [design-patterns-builder.md](design-patterns-builder.md) |
| [Pool] 基类注解继承 | [design-patterns-pooling.md](design-patterns-pooling.md) |
| 便捷 override 与内联本地化 | [design-patterns-extras.md](design-patterns-extras.md) |
| 资源路径工具与卡池卡背 | [design-patterns-assets.md](design-patterns-assets.md) |
| 常见坑与映射 | [design-patterns-pitfalls.md](design-patterns-pitfalls.md) |
| 巨型 Mod 工程模式（分层/裁决/Interop/文档） | [design-patterns-mega.md](design-patterns-mega.md) |
| 多版本兼容工程化与补丁韧性 | [design-patterns-compat.md](design-patterns-compat.md) |

## 演进路线

- 当前：各子项手动注册 + 手写回调
- 本文件：提供纯原生自动注册框架 + 链式辅助 + 便捷 override，可直接落地
- 后续：如遇到 BaseLib 新版本新增便利机制，继续按"提炼 → 纯原生转译"流程补充到对应子项

