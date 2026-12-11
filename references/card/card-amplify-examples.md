# 自定义卡牌：增幅实战案例（Token 增幅卡 + 动态增幅伤害）

> 实战验证（STS2_MarisaMod 2026-10-14 增量，TabooSpark）。增幅系统基类与 3 个 Patch 见 [card-amplify.md](card-amplify.md)。本节是增幅卡进阶用法：① **Token 卡池增幅卡**（不进角色卡池，由其他卡生成给队友）；② **增幅伤害动态化**——增幅态伤害 = 计算伤害（基础计算值 × 目标身上的崩坏层数乘数）。

## 案例：TabooSpark（Token 增幅卡）

```csharp
[Pool(typeof(TokenCardPool))]
public class TabooSpark : AbstractAmplifiedCard
{
    public TabooSpark() : base(0, 1, CardType.Attack, CardRarity.Token, TargetType.AnyEnemy) { }

    protected override IEnumerable<DynamicVar> CanonicalVars =>
    [
        new DamageVar(6, ValueProp.Move),
        new CalculationBaseVar(6),
        new ExtraDamageVar(1),
        new CalculatedDamageVar(ValueProp.Move).WithMultiplier((_, monster) => monster?.GetPowerAmount<HoukaiPower>() ?? 0),
    ];

    protected override void OnUpgrade()
    {
        DynamicVars.Damage.UpgradeValueBy(3);
        DynamicVars.CalculationBase.UpgradeValueBy(3);
    }

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        await base.OnPlay(choiceContext, cardPlay);
        ArgumentNullException.ThrowIfNull(cardPlay.Target);
        var damage = !AmplifiedInPlay ? DynamicVars.Damage.BaseValue : DynamicVars.CalculatedDamage.BaseValue;
        // 0.113 起 FromCard 的 cardPlay 必填
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitVfxNode(t => SparkHitVfx.Create(NCombatRoom.Instance?.GetCreatureNode(t)!, "BurstSpark"))
            .BeforeDamage(async delegate
            {
                var beam = NSweepingBeamVfx.Create(Owner.Creature, [cardPlay.Target])!;
                NCombatRoom.Instance?.CombatVfxContainer.AddChildSafely(beam);
                await Cmd.Wait(0.5f);
            }).Execute(choiceContext);
    }
}
```

> `AbstractAmplifiedCard` 为 MarisaMod 自研基类（增幅判定 + 费用结算，BaseLib 系）；纯原生等价基类 + Patch 见 [card-amplify.md](card-amplify.md) §1-§3。

## 关键点

| 要点 | 说明 |
|------|------|
| Token 卡池 | `[Pool(typeof(TokenCardPool))]` —— 白卡不进角色卡池，只由其他卡生成（本例由四重火花给队友各发一张，见 card-api-effects.md） |
| 增幅伤害动态化 | `CalculatedDamageVar(ValueProp.Move).WithMultiplier((_, monster) => monster?.GetPowerAmount<HoukaiPower>() ?? 0)` —— 增幅态伤害 = 计算伤害，lambda 从目标身上实时读 Power 层数作乘数（目标崩坏越多，增幅越痛） |
| 增幅分支取伤害 | `!AmplifiedInPlay ? DynamicVars.Damage.BaseValue : DynamicVars.CalculatedDamage.BaseValue` —— 未增幅打基础 6，增幅后改打「计算伤害」 |
| 升级双变量 | `OnUpgrade` 同时 `UpgradeValueBy(3)` Damage 和 CalculationBase，普通与增幅伤害同步成长 |
| 自定义命中 VFX | `WithHitVfxNode(t => ...)` 按目标节点创建命中特效；`BeforeDamage` 委托里播扫射光束：`NSweepingBeamVfx.Create(Owner.Creature, [target])` + `CombatVfxContainer.AddChildSafely(beam)` + `Cmd.Wait(0.5f)` |

## 自定义投射物 VFX（0.4.5 起，比光束更「有飞行时间」）

同一套链式点位上换成自研投射物节点，让伤害结算**等特效播完**再落地（`VfxTime` 由节点自身给）：

```csharp
await DamageCmd.Attack(DynamicVars.Damage.BaseValue).FromCard(this, cardPlay).Targeting(cardPlay.Target)
    .WithHitVfxNode((Creature t) => SparkHitVfx.Create(NCombatRoom.Instance?.GetCreatureNode(t)!, "BurstSpark"))
    .BeforeDamage(async delegate
    {
        var vfx = VfxSparkProjectile.Create(this, new(0.4f, 0.8f, 0.8f, 1.0f),   // 颜色 RGBA
            NCombatRoom.Instance?.GetCreatureNode(cardPlay.Target)!);
        NCombatRoom.Instance?.CombatVfxContainer.AddChildSafely(vfx);            // 必须挂到 CombatVfxContainer
        await Cmd.Wait(vfx.VfxTime);                                            // 等特效自身时长，别写死 0.5f
    })
    .Execute(choiceContext);
```

- 投射物节点 `Create(cardSource, color, targetNode)` 的参数是「来源卡 + 颜色 + 目标节点」，节点自己负责飞行动画；`VfxTime` 是它暴露的时长属性，硬编码 `Cmd.Wait(0.5f)` 会与实际动画脱节
- `AddChildSafely` 而不是 `AddChild`：容器在战斗切换/节点销毁时可能已释放，安全版带判空
- `BeforeDamage` 是「伤害数字结算之前」的钩子，播完再 `await` 就能做到「特效到位 → 才掉血」，比 `WithHitFx` 的同步帧动画更可控
