# 自定义卡牌：卡牌效果完整示例

> 接 [card-api.md](card-api.md) 主文。

---

## 攻击

```csharp
protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
{
    ArgumentNullException.ThrowIfNull(cardPlay.Target, "cardPlay.Target");

    await DamageCmd.Attack(DynamicVars.Damage.BaseValue)
        .FromCard(this, cardPlay)
        .Targeting(cardPlay.Target)
        .Execute(choiceContext);
}
```

> 0.113 起 `FromCard` 的 `cardPlay` 必填（旧单参编译不过），本文各示例统一传 `cardPlay`。

## 攻击 + 施加能力

```csharp
ArgumentNullException.ThrowIfNull(cardPlay.Target, "cardPlay.Target");
await DamageCmd.Attack(DynamicVars.Damage.BaseValue)
    .FromCard(this, cardPlay).Targeting(cardPlay.Target)
    .Execute(choiceContext);

await PowerCmd.Apply<VulnerablePower>(choiceContext, cardPlay.Target, 1, Owner.Creature, this);
```

## 格挡

```csharp
// 真实签名：CreatureCmd.GainBlock(Creature, decimal, ValueProp, CardPlay?, bool)
await CreatureCmd.GainBlock(Owner.Creature, DynamicVars.Block.BaseValue, ValueProp.Move, cardPlay);
```

## 抽牌

```csharp
// 真实签名：CardPileCmd.Draw(PlayerChoiceContext, decimal, Player, bool)
await CardPileCmd.Draw(choiceContext, 2, Owner);
```

## 返还能量 / 星资源

游戏有两种出牌资源：能量（`EnergyCost`）与星（`StarCost`）。卡面费用读 `GetStarCostWithModifiers()`（返回 `int`，已含全部修正），实扣值在 `CardPlay` 结构里（`EnergySpent` / `StarsSpent` / `StarValue` / `EnergyValue`）。

```csharp
// 真实签名：PlayerCmd.GainEnergy(decimal, Player) / PlayerCmd.GainStars(decimal, Player)
await PlayerCmd.GainEnergy(energyGain, Owner);
await PlayerCmd.GainStars(stars, Owner);      // 星资源同样用 PlayerCmd
```

> 实战 STS2_MarisaMod 0.4.5 `BlazeAway`：打出后既返能量又返星，星数取自 `card.GetStarCostWithModifiers()`（>0 才返）：
>
> ```csharp
> var stars = card.GetStarCostWithModifiers();
> if (stars > 0) await PlayerCmd.GainStars(stars, Owner);
> ```
>
> 自造的 `CardPlay` 结构（手动构造 fake play 交给 `DamageCmd`/`CreatureCmd`）时别漏 `Player = Owner`，否则内部按玩家结算的效果（能量/星返还、遗物触发）拿不到人。

## 升级

```csharp
protected override void OnUpgrade()
{
    DynamicVars.Damage.UpgradeValueBy(3m);
}
```

## 攻击 + 抽牌（常用组合）

```csharp
protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
{
    ArgumentNullException.ThrowIfNull(cardPlay.Target, "cardPlay.Target");
    await DamageCmd.Attack(DynamicVars.Damage.BaseValue).FromCard(this, cardPlay)
        .Targeting(cardPlay.Target).Execute(choiceContext);
    await CardPileCmd.Draw(choiceContext, 1, Owner);
}
```

## 攻击结果汇总（按实际造成伤害叠层）

> 实战验证（STS2_MarisaMod 2026-10-14，FourOfASpark）。`Execute()` 返回攻击命令对象，`Results` 里是**每个目标实际结算结果**——汇总未格挡伤害（`UnblockedDamage`），按真实造成伤害量给目标叠 debuff：

```csharp
var attackCommand = await DamageCmd.Attack(DynamicVars.Damage.BaseValue).FromCard(this, cardPlay)
    .Targeting(cardPlay.Target)
    .WithHitFx("vfx/vfx_attack_slash")
    .Execute(choiceContext);

// 实际造成伤害 = 所有目标未格挡伤害之和（格挡掉的、miss 的不算）
var amount = attackCommand.Results.SelectMany(r => r).Sum(r => r.UnblockedDamage);
if (amount > 0)
{
    await PowerCmd.Apply<HoukaiPower>(choiceContext, cardPlay.Target, amount, Owner.Creature, this);
}
```

- `attackCommand.Results` 结构：`IEnumerable<IEnumerable<结果条目>>`（外层按目标），`SelectMany(r => r)` 展平后 `Sum(r => r.UnblockedDamage)` 汇总
- 用途：**伤害联动类效果**（造成 X 伤害 → 叠 X 层、吸血、计数等）不依赖伤害变量，而是按实际结算值

## 队友全员发卡（生成 Token 卡入抽牌堆）

> 实战验证（STS2_MarisaMod 2026-10-14，FourOfASpark）。给每个存活玩家队友各生成一张 Token 卡，随机塞进抽牌堆（配合 [card-amplify-examples.md](card-amplify-examples.md) 的 TabooSpark）：

```csharp
var teammates = CombatState?.GetTeammatesOf(Owner.Creature)
    .Where(c => c is { IsAlive: true, IsPlayer: true });
foreach (var creature in teammates)
{
    if (creature.Player != null)
    {
        // 按玩家创建 Token 卡（CombatState.CreateCard<T> 第二参 = 卡牌归属玩家）
        var card = CombatState?.CreateCard<TabooSpark>(creature.Player);
        var result = await CardPileCmd.AddGeneratedCardToCombat(card, PileType.Draw, Owner, CardPilePosition.Random);

        // 本机玩家看到抽牌堆预览动画（非本机不播，防串扰）
        if (LocalContext.IsMe(creature))
        {
            CardCmd.PreviewCardPileAdd(result);
        }
    }
}
```

- `CombatState.CreateCard<T>(player)`：按归属玩家创建卡实例（本地化/所有权正确）
- `CardPileCmd.AddGeneratedCardToCombat(card, PileType.Draw, owner, CardPilePosition.Random)`：生成的卡随机入抽牌堆，`owner` 为发卡方
- `LocalContext.IsMe(creature)`（命名空间 `MegaCrit.Sts2.Core.Context`，非 Multiplayer）：判断该玩家是否本机——多人关键，只有本机才播 `PreviewCardPileAdd` 预览