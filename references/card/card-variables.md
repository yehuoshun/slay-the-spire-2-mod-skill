# 自定义卡牌动态变量

> 纯原生实现。灵感来源：BaseLib `CustomCalculatedVar`。

## 概述

卡牌描述里用 `{Damage}`、`{Block}` 显示数值，这些是 `DynamicVar`。原生有以下类型：

| 原生变量 | 说明 |
|---------|------|
| `DynamicVar` | 固定值，在构造时指定 |
| `CalculatedDamageVar` | 受力量/易伤等修正，名字固定为 `Damage` |
| `CalculatedBlockVar` | 受敏捷/脆弱等修正，名字固定为 `Block` |
| `CalculatedVar` | 自定义计算逻辑，名字可指定 |

如果你想在描述里显示自定义的动态数值（如 `{Fire}`），原生 `CalculatedVar` 直接支持——不需要任何 mod 依赖。

## 基础用法（真实 API）

在 `CanonicalVars` 中返回三个变量：Base（基础值）+ Extra（倍率）+ 主变量（自动计算）。

```csharp
protected override IEnumerable<DynamicVar> CanonicalVars
{
    get
    {
        yield return new CalculationBaseVar(6m);      // 基础值（名字固定 "CalculationBase"）
        yield return new CalculationExtraVar(1m);     // 倍率乘数（名字固定 "CalculationExtra"）
        yield return new CalculatedVar("Fire")       // 显示名 {Fire}，自动计算 = base + extra * mult
            .WithMultiplier((card, target) => GetFireMult());
    }
}
```

> ⚠️ 真实验证：`CalculatedVar` 原生只有 `CalculatedVar(string name)` 构造 + `WithMultiplier(Func<CardModel, Creature?, decimal>)`（旧版 4 参构造不存在）。计算固定为 `GetBaseVar().BaseValue + GetExtraVar().BaseValue * mult`，默认 Base/Extra 取 `DynamicVars.CalculationBase/CalculationExtra`（名字固定）。

描述中直接用 `{Fire}` 引用：

```json
{
  "FireStrike": {
    "description": "造成 {Fire} 点火焰伤害。"
  }
}
```

## 同一张卡多个自定义变量

默认 Base/Extra 只有一个（名字固定），多个计算变量需子类覆写 `GetBaseVar()`/`GetExtraVar()` 指向各自变量：

```csharp
public class FireVar : CalculatedVar
{
    public FireVar() : base("Fire") { }
    protected override DynamicVar GetBaseVar() =>
        ((CardModel)_owner).DynamicVars["FireBase"];
    protected override DynamicVar GetExtraVar() =>
        ((CardModel)_owner).DynamicVars["FireExtra"];
}

// CanonicalVars 中：
// yield return new DynamicVar("FireBase", 6);
// yield return new DynamicVar("FireExtra", 1);
// yield return new FireVar().WithMultiplier((card, target) => GetFireMult());
```

描述：`"造成 {Fire} 点火伤。"`（{Ice} 同理建 IceVar 子类）。

## 乘数取自战斗历史（动态倍率）

> 实战验证（STS2_MarisaMod 2026-11-14，`LuminesStrike` 光棱打击）。伤害倍率不来自场上的能力，而来自「本场战斗已经生成过多少张某张牌」：

```csharp
protected override IEnumerable<DynamicVar> CanonicalVars => [
    new CalculationBaseVar(6),          // 基础伤害
    new ExtraDamageVar(6),             // 每满足一次条件追加的伤害
    new CalculatedDamageVar(ValueProp.Move).WithMultiplier(
        (card, _) => CombatManager.Instance.History.Entries
            .Count(x => x is CardGeneratedEntry { Card: Burn })),   // 本场生成过几张灼伤
];

// OnPlay 里直接打这个变量对象，倍率交结算层求值
await DamageCmd.Attack(DynamicVars.CalculatedDamage).FromCard(this, cardPlay)   // 0.113 起必传 cardPlay
    .TargetingAllOpponents(CombatState!).Execute(choiceContext);
```

- `WithMultiplier` 第二个参数是 `Creature?` 目标，用不到就 `_` 丢弃
- 乘数可以读全局历史 `CombatManager.Instance.History.Entries`（按 `CardGeneratedEntry.Card` 判类型），于是「本场已生成 N 张灼伤」这类累计条件能直接变成动态伤害
- 伤害类要用 `CalculatedDamageVar(ValueProp.Move)`，不是 `CalculatedVar("名字")`：前者参与伤害结算，后者只做显示/非伤害数值
- 命名空间（编译器只报 CS0246、不告诉你该 using 哪个）：`CardGeneratedEntry` 在 `MegaCrit.Sts2.Core.Combat.History.Entries`，`Burn` 在 `MegaCrit.Sts2.Core.Models.Cards`，`CombatManager` 在 `MegaCrit.Sts2.Core.Combat`；可编译版见示例 `Cards/ExampleHistoryScaledCard.cs`（`dotnet build` 通过，CI 真编译验证）
- 历史只增不减，卡面上的 `{CalculatedDamage:diff()}` 会随历史变大，通常配合 `{InCombat:…|}` 只在战斗内显示（见 [card-localization.md](card-localization.md)）

## 自身为目标的 Power 变量（v3.4.9）

卡「目标是敌人、但实际把 Power 加到自己身上」时，`PowerVar` 的预览默认拿的是**敌人**当目标，数值会算错。v3.4.9 起 BaseLib 加了 `SelfPowerVar<T>`（`where T : PowerModel`），只在预览时把目标换成出牌者：

```csharp
// BaseLib 的写法（源码 Cards/Variables/SelfPowerVar.cs）
public class SelfPowerVar<T> : PowerVar<T> where T : PowerModel
{
    public SelfPowerVar(decimal powerAmount) : base(typeof(T).Name, powerAmount) { }
    public SelfPowerVar(string name, decimal powerAmount) : base(name, powerAmount) { }

    public override void UpdateCardPreview(CardModel card, CardPreviewMode previewMode,
        Creature? target, bool runGlobalHooks)
        => base.UpdateCardPreview(card, previewMode, card.Owner.Creature, runGlobalHooks);
}
```

纯原生没有 `PowerVar`，等价做法是自己写 `CalculatedVar` 子类，在 `WithMultiplier` 里忽略传入的 `target`、改用 `card.Owner.Creature`：

```csharp
new CalculatedVar("Strength").WithMultiplier((card, _) => CalcStrength(card.Owner.Creature));
```

要点：只有**预览**受影响，实际结算仍由 `OnPlay` 里的 `PowerCmd.Apply` 决定目标；别把「预览对吗」和「真的加给谁」混为一谈。

## 参见

- [card-advanced.md](card-advanced.md) — 链式辅助方法、注册、肖像、本地化
- [card-constructor.md](card-constructor.md) — 卡牌构造函数基础

## 运行期改 `BaseValue`（多段伤害的重算技巧）

`BaseValue` 不是只读的：在 `BeforeDamage` 等结算钩子里改它，可以让同一张卡的后续段用新数值。实战 STS2_MarisaMod 0.4.5 `UnstableBomb`（随机多段）：

```csharp
await DamageCmd.Attack(DynamicVars.CalculatedDamage).FromCard(this, cardPlay).WithHitCount(hit)
    .BeforeDamage(() =>
    {
        DynamicVars.CalculationBase.BaseValue = 0;                   // 关掉「基础 + 追加」里的基础项
        DynamicVars["DamageOnPlay"].BaseValue = RunState!.Rng.CombatCardSelection
            .NextInt(DynamicVars.Damage.IntValue, DynamicVars["DamageAmplified"].IntValue + 1);   // 每段重掷
        return Task.CompletedTask;
    })
    .TargetingRandomOpponents(CombatState!)
    .Execute(choiceContext);
```

- `WithHitCount(n)` + `BeforeDamage` = 每次结算前重掷数值，同一张卡打出 n 段互不相同的伤害
- 改完的 `BaseValue` 是**持久**的：这张卡之后（含本场战斗后续再打出）都用最后写入的值，需要还原就在 `OnPlay` 开头重置
- `DynamicVars.X.IntValue` 取整型（已含四舍五入），`BaseValue` 是 decimal；RNG 用 `RunState.Rng.CombatCardSelection` 保证联机/回放一致，别用 `System.Random`


### `GetBaseValueForIConvertible` 已不可覆写（v3.4.8）

自定义 `DynamicVar`（`DisplayVar<T>`、自定义 Calculated 变量等）原先靠覆写 `GetBaseValueForIConvertible()` 把「显示值」喂给基类。v3.4.8 起基类不再调用它——覆写还留着也能编过，但**完全不生效**，卡面显示的永远是基类算出来的值。

改成在预览更新时直接赋 `BaseValue`：

```csharp
protected override void UpdateCardPreview()
{
    BaseValue = NumericValue;   // 不是 PreviewValue
}

// NumericValue = 文本能 parse 就用 parse 值，否则回退 BaseValue
public decimal NumericValue => _owner != null && decimal.TryParse(_displayText(_owner), out var v) ? v : BaseValue;
```

判断「这个 override 还有没有用」的通用手法：升级游戏/库之后，凡是「删掉还能编过」的 `override`，多半是该抽象层已经换了实现，留着就是死代码——直接删，别留「以防万一」。
