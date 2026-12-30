# 卡牌肖像图尺寸规格（学自 ModTemplate-StS2 `CustomCardModel`）

> 来源：[Alchyr/ModTemplate-StS2](https://github.com/Alchyr/ModTemplate-StS2) `CharModCard.cs` / `ContentModCard.cs`（Alchyr.Sts2.Templates **2.5.4**，commit `09487b2`）+ BaseLib `Abstracts/CustomCardModel.cs` 肖像补丁源码。

| 用途 | 分辨率 | 路径（`images/card_portraits/` 下） | 模板属性 / 辅助方法 |
|------|--------|-----------------------------------|---------------------|
| 常规卡面图（小图） | **1000x760**（500x380 也行，会被缩放） | `<id>.png` | `PortraitPath` → `CardImagePath()` |
| 全幅卡面图（大图） | **606x852** | `big/<id>.png` | `PortraitPngPath`（2.5.4 起）→ `BigCardImagePath()` |
| 全幅小图（高效变体） | 250x350 | `big/<id>.png`（替换大图） | 同上 |
| 常规小图（高效变体） | 250x190 | `<id>.png`（替换常规图） | 同上 |
| 测试卡面（Beta） | 同常规 | `beta/<id>.png` | `BetaPortraitPath` → `CardImagePath("beta/...")` |

> `<id>` = `Id.Entry.RemovePrefix().ToLowerInvariant()`：`RemovePrefix()` 是 BaseLib 扩展（`Extensions/StringExtensions.cs`），去掉 BaseLib 模型 ID 的 `<ModId>_` 前缀（按 `PrefixSplitChar` 切），再转全小写，即纯卡牌名的 `.png` 文件名。

## 一、2.5.4 标准映射代码（CharModCard / ContentModCard 通用）

2.5.4 起官方模板**删掉了 `CustomPortraitPath`**，大图改为直接覆写原生 `CardModel` 的 `protected PortraitPngPath`：

```csharp
using BaseLib.Extensions; // RemovePrefix()

// CharModCard（角色模板）与 ContentModCard（内容模板）中的肖像覆写完全一致：
protected override string PortraitPngPath =>
    $"{Id.Entry.RemovePrefix().ToLowerInvariant()}.png".BigCardImagePath();

public override string PortraitPath =>
    $"{Id.Entry.RemovePrefix().ToLowerInvariant()}.png".CardImagePath();

public override string BetaPortraitPath =>
    $"beta/{Id.Entry.RemovePrefix().ToLowerInvariant()}.png".CardImagePath();
```

- `PortraitPngPath`（原生 `protected virtual`，已对 `sts2.dll` 0.113 元数据核实）：用于**卡牌检视界面（card inspection screen）**的大图；不提供时游戏回退用 `PortraitPath`。
- `PortraitPath`（原生 `public virtual`）：常规小图路径（手牌、牌堆等常规卡面）。注意 `BetaPortraitPngPath` 在原生 `CardModel` 上是 **private 非 virtual**，测试图要覆写的是 `BetaPortraitPath`，别覆写错。
- `CardImagePath` / `BigCardImagePath` 是**官方模板自带的** `StringExtensions`（`ContentModCode/Extensions/StringExtensions.cs`），不是 BaseLib 方法：分别查 `images/card_portraits/<...>` 和 `images/card_portraits/big/<...>`，`ResourceLoader.Exists` 为真才返回原路径（详见 design-patterns-assets.md）。
- **纯原生编译示例**：[sts2-mod-examples `Cards/ExampleDualPortraitCard.cs`](https://github.com/yehuoshun/sts2-mod-examples/blob/main/Sts2ModExamplesCode/Cards/ExampleDualPortraitCard.cs) 覆盖了上述三个原生属性的覆写签名（`RemovePrefix` 是 BaseLib 扩展、`CardImagePath`/`BigCardImagePath` 是模板扩展，测试仓为保持纯原生零第三方依赖改用显式 `res://` 路径验证原生签名）。

## 二、为什么不能用 `CustomPortraitPath` 提供大图（2.5.4 修掉的坑）

BaseLib `CustomCardModel` 给 `CardModel` 的 **三个** getter 都打了 Harmony Prefix（`CustomCardModel.cs` 的 `CustomCardPortraitPngPath` / `CustomCardPortrait` / `CustomCardPortraitPath`）：

- `CardModel.PortraitPngPath`：`CustomPortraitPath != null` 时直接返回它。
- `CardModel.Portrait`：`CustomPortrait != null` 用 `CustomPortrait`，否则 `CustomPortraitPath != null` 时加载它作为纹理。
- `CardModel.PortraitPath`：同样优先看 `CustomPortrait`，其次 `CustomPortraitPath`（加载纹理后取 `.ResourcePath`）——**完全不看你自己 override 的 `PortraitPath`**。

所以 2.5.3 旧模板「`CustomPortraitPath`（大图）+ `PortraitPath`（常规小图）」同时写的结果是：**`PortraitPath` 被 BaseLib Prefix 拦下来改成大图路径，小图属性形同虚设**。改成只覆写原生 `PortraitPngPath` 后，`CustomPortraitPath` / `CustomPortrait` 保持默认 `null`，三个 Prefix 全部 `return true` 放行原生逻辑，原生虚方法派发分别落到子类的 `PortraitPngPath` 与 `PortraitPath`，两档尺寸才真正各自生效。

> 只有想让**全游戏所有尺寸都只用大图**（或不用 BaseLib 这套属性映射）时才覆写 `CustomPortraitPath`；常规双尺寸需求一律用上面的原生覆写组合。

## 三、缺图回退与画幅比例要点

1. **缺图回退到占位图，不崩也不串目录**：
   - `BigCardImagePath()` 找不到 `big/<id>.png` → 打印 Logger 并回退 `images/card_portraits/big/card.png`。
   - `CardImagePath()` 找不到 `<id>.png` → 打印 Logger 并回退 `images/card_portraits/card.png`。
   - `BetaPortraitPath` 是把 `"beta/<id>.png"` 传给 `CardImagePath()`：存在则用 `beta/<id>.png`，**不存在时回退根目录 `card_portraits/card.png`**（不是 `beta/card.png`）。
   - 工程里务必放好 `card_portraits/card.png` 和 `card_portraits/big/card.png` 两张默认占位图，否则占位图本身也缺。
2. **只提供高分辨率大图的最省事写法**：官方注释建议把 `PortraitPath` 也改成调用 `BigCardImagePath()`（即两个属性都返回 `big/` 大图），不必再单独画小图。
3. **宽高比匹配比死磕像素更重要**：模板注释明确图片会被重新缩放以适配显示区域——常规图 1000x760（或等比 500x380）、全幅图 606x852，想省包体可用小变体 250x190 / 250x350；只要宽高比对上，缩放后不变形。
