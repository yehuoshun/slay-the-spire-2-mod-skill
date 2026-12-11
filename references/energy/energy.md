# 自定义能量

> 能量图标、能量类型、能量视觉效果的自定义。

## 章节导航

| 内容 | 文件 |
|------|------|
| 自定义能量图标（导航页） | [energy-custom-icon.md](energy-custom-icon.md) |
| ├ 接口、辅助类与使用 | [energy-custom-icon-core.md](energy-custom-icon-core.md) |
| ├ 大/文本图标 Patch | [energy-custom-icon-patches.md](energy-custom-icon-patches.md) |
| ├ 文本内联图标 Patch（Transpiler） | [energy-custom-icon-text-patch.md](energy-custom-icon-text-patch.md) |
| └ 资源准备与常见问题 | [energy-custom-icon-resources.md](energy-custom-icon-resources.md) |

## 概述

卡牌的左上角显示能量图标（默认是一个带颜色的圆，颜色由所属卡池的 `EnergyColorName` 决定）。需要自定义图标时（如紫球能量、元素标记等），通过 Harmony Patch 替换图标解析逻辑即可。

BaseLib 提供了 `ICustomEnergyIconPool` 接口 + 两个 Patch 实现。**纯原生完全等价实现**——自己写接口 + 自己写 Patch。

---

## 常见问题

| 问题 | 解决 |
|------|------|
| 图标不显示 | 检查 `.tres` / `.png` 路径是否正确，游戏是否读取到 |
| 大图标换了，文本图标没换 | 两个 Patch（`GetPath` + `TryEvaluateFormat`）都要写 |
| 图标颜色不对 | 自定义图标不受 `EnergyColorName` 着色影响 |
| 只影响自己的池 | 通过自定义分隔符编码 ModelId，只匹配自己的池 |

---

## 星资源（Star）与能量的区别

除了能量，还有第二种出牌资源「星」：卡牌有 `StarCost`（卡面读 `card.GetStarCostWithModifiers()`，返回 `int`，已含修正），玩家侧是 `PlayerCmd.GainStars(decimal, Player)`（与 `GainEnergy` 同层同签名）。

```csharp
await PlayerCmd.GainEnergy(1, Owner);
await PlayerCmd.GainStars(2, Owner);
```

- 实扣/实际值在 `CardPlay` 结构里：`EnergySpent` / `EnergyValue` / `StarsSpent` / `StarValue`（Spent = 实扣，Value = 卡面值；AutoPlay 实扣 0 但 Value 仍是卡面费）
- 返还类效果两个资源都要判：实战 STS2_MarisaMod 0.4.5 `BlazeAway` 先返能量、再 `var stars = card.GetStarCostWithModifiers(); if (stars > 0) await PlayerCmd.GainStars(stars, Owner);`
- 手动构造 `CardPlay` 时补 `Player = Owner`，否则按玩家结算的返还/遗物触发拿不到人