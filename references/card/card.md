# 自定义卡牌

> 参考：[杀戮尖塔2模组开发教程03 - 自定义卡牌 - 哔哩哔哩](https://www.bilibili.com/opus/1179979923167641608)（from 烟汐忆梦_YM）


## 章节导航

| 内容 | 文件 |
|------|------|
| 构造函数与基础卡牌 | [card-constructor.md](card-constructor.md) |
| 核心 API 与使用条件 | [card-api.md](card-api.md) |
| 选择器（CardSelectorPrefs） | [card-api-select.md](card-api-select.md) |
| 卡牌效果完整示例 | [card-api-effects.md](card-api-effects.md) |
| 进阶写法与资源 | [card-advanced.md](card-advanced.md) |
| 增幅（Amplify/Kicker）系统 | [card-amplify.md](card-amplify.md) |
| 增幅实战案例（Token 增幅卡 + 动态伤害） | [card-amplify-examples.md](card-amplify-examples.md) |
| 悬停提示与原版容器注入 | [card-hover-inject.md](card-hover-inject.md) |
| 肖像图尺寸规格 | [card-portrait-sizes.md](card-portrait-sizes.md) |
| 自定义动态变量 | [card-variables.md](card-variables.md) |
| 本地化占位符、条件块与富文本 | [card-localization.md](card-localization.md) |

## 概述

所有卡牌继承 `CardModel` 抽象类。卡牌通过构造函数定义基础属性，通过回调实现行为逻辑。

---

## 常见问题

| 问题 | 解决 |
|------|------|
| 卡牌不显示 | 检查 `[CardPool(typeof(池类))]` attribute 或手动 `AddModelToPool` |
| 肖像图不显示 | PNG 路径/命名与卡池和卡牌 ID 一致；检查默认占位图 `card.png` 是否存在 |
| 小图变成大图 / 双尺寸不生效 | 别覆写 BaseLib `CustomPortraitPath`（会连带拦截 `PortraitPath`），改用 `PortraitPngPath`（大图）+ `PortraitPath`（小图），见 [card-portrait-sizes.md](card-portrait-sizes.md) |
| 本地化不生效 | 必须 Publish 而非 Build |
| 卡牌无法打出 | 检查 `IsPlayable` 回调 + `TargetType` 是否匹配 |
| 升级数值不变 | 用 `UpgradeValueBy()` 而非直接改字段 |
| OnPlay 空引用 | `ArgumentNullException.ThrowIfNull(cardPlay.Target, ...)` 空值检查 |
| 特效不显示 | Spine 资源必须放在 `res://animations/` 下 |
| 音效文件 | FMOD 使用 `.bank` 文件；调试用 `res://debug_audio/` 下的路径 |

---

## 演进路线

- 当前写法：手动 `DamageCmd.Attack().FromCard(cardSource, cardPlay).Targeting().Execute()` 链式调用（0.113 起 `FromCard` 的 `cardPlay` 必填，保留为基准）
- **CardFx 链式辅助方法**（见上方章节）——`this.DealDamage(ctx, play, 6)` 一行完成攻击
- 卡池注册：v2 用**纯原生自动注册框架**（Attribute + ContentRegistry，见 [serialization.md](../serialization/serialization.md)），替代手动逐个注册
- 灵感来源：BaseLib `ConstructedCardModel` Builder，本方案零第三方依赖
