# 自定义卡牌：增幅（Amplify/Kicker）系统

> 实战验证（STS2_MarisaMod 2026-10-05 / 2026-10-14 增量）。增幅 = 多付额外费用换更强效果（如 Master Spark：1 费打 8，增幅共 2 费打 15）。纯原生：基类 + 3 个 Harmony Patch。

## 章节导航

| 内容 | 文件 |
|------|------|
| 基类设计（费用结算 + 状态） | §1 |
| 三个必需 Patch（费用 → 标签 → 高亮） | §2 |
| 悬停刷新（切换悬停时重算费用） | §3 |
| 超脱卡（Transcendence） | §4 |
| 常见坑 | [card-amplify-pitfalls.md](card-amplify-pitfalls.md) |
| 实战案例（Token 增幅卡 + 动态增幅伤害） | [card-amplify-examples.md](card-amplify-examples.md) |

## 1. 基类设计（费用结算 + 状态）
```csharp
public abstract class AmplifiedCard(int baseCost, int kickerCost, CardType type, CardRarity rarity, TargetType target)
    : CardModel(baseCost, type, rarity, target)
{
    public int KickerCost { get; } = kickerCost;          // 增幅额外费用
    public bool AmplifiedInPlay { get; protected set; }   // 本次打出是否增幅

    protected override IEnumerable<DynamicVar> CanonicalVars =>
        base.CanonicalVars.Concat([new EnergyVar(KickerCost)]);  // 费用标签显示

    // 费用结算：增幅则把基础费 + KickerCost（被 Entry 的 Patch 调用）
    public bool CalculateAmplifiedCost(ref int cost)
    {
        if (Owner.Creature.HasPower<OneTimeOffPower>()) return false;      // 门控 1：禁用增幅
        var costWithAmp = cost + KickerCost;
        if (Owner.PlayerCombatState?.Energy < costWithAmp) return false;   // 门控 2：能量不足
        cost = costWithAmp;
        return true;
    }

    protected override async Task OnPlay(PlayerChoiceContext ctx, CardPlay cardPlay)
    {
        AmplifiedInPlay = cardPlay.IsAutoPlay || /* 费用 Patch 置位标记 */;
        // 效果里用 AmplifiedInPlay 分支选伤害/数值
    }
}
```

> ⚠️ 关键：**不改 `EnergyCost` 字段**，只改 `GetAmountToSpend` 返回值。`AddThisCombat` 改模型状态，多人/重进战斗会残留；返回值方案打完即清零（`AfterCardPlayed` 重置 `PaidAmplifiedCost`）。

## 2. 三个必需 Patch（费用 → 标签 → 高亮）

```csharp
// ① 费用计算：卡牌打出时按增幅价扣费（____card = CardEnergyCost 私有字段注入）
[HarmonyPatch(typeof(CardEnergyCost), "GetAmountToSpend")]
static class CostPatch
{
    static void Postfix(CardEnergyCost __instance, CardModel ____card, ref int __result)
    {
        if (____card is not AmplifiedCard amp) return;
        amp.CalculateAmplifiedCost(ref __result);
    }
}

// ② 手牌费用标签：悬停预览时显示增幅后的总费用（含变色提示；____energyLabel = 私有字段注入）
[HarmonyPatch(typeof(NCard), "UpdateEnergyCostVisuals")]
static class CostVisualPatch
{
    static void Postfix(NCard __instance, PileType pileType, MegaLabel ____energyLabel)
    {
        if (pileType != PileType.Hand) return;
        if (__instance.Model is AmplifiedCard amp && 悬停中(amp))
        {
            var cost = amp.EnergyCost.GetWithModifiers(CostModifiers.All) + amp.KickerCost;
            ____energyLabel.SetTextAutoSize(cost.ToString());
        }
    }
}

// ③ 可打高亮：增幅态用专属辉光色（如 0x5244ff）
[HarmonyPatch(typeof(NHandCardHolder), "UpdateCard")]
static class HighlightPatch
{
    static void Postfix(NHandCardHolder __instance)
    {
        // 先判节点就绪与战斗进行中：UpdateCard 在手牌初始化早期也会跑，此时 CardNode/高亮可能为空
        if (!__instance.IsNodeReady()) return;
        if (!CombatManager.Instance.IsInProgress) return;
        if (__instance.CardNode?.Model is not AmplifiedCard amp) return;
        __instance.CardNode.CardHighlight.Modulate =
            amp.CanPlay() && amp.AmplifiedInPreview ? AmplifiedCard.AmplifiedGlowColor : NCardHighlight.playableColor;
    }
}
```

> 守卫顺序是踩出来的（STS2_MarisaMod 2026-12-12）：`IsNodeReady()` 挡掉节点未就绪的早期调用，`CombatManager.Instance.IsInProgress` 挡掉战斗外（牌库浏览等）的重入，最后才判模型类型。少了前两个守卫会在打开牌库/战斗结算瞬间抛空引用。

`AmplifiedInPreview` 是**只读判定属性**（不进战斗状态）：在手牌 + 能量 ≥ 基础费+Kicker → true；抽牌堆/弃牌堆/消耗堆 → false；被免费增幅 Power 覆盖（MillisecondPulsarsPower/PulseMagicPower → 强制 true，OneTimeOffPower → 强制 false）。

## 3. 悬停刷新（切换悬停时重算费用显示）

```csharp
[HarmonyPatch(typeof(RunManager), "InitializeShared")]
static class HoverRefreshPatch
{
    static void Postfix(RunManager __instance)
    {
        __instance.HoveredModelTracker.HoverChanged += OnHoverChanged;
    }
}
// OnHoverChanged 里：旧悬停卡是 AmplifiedCard → NCard.FindOnTable(卡)?.UpdateVisuals(PileType.Hand, None)；
// 新悬停卡同样刷新。事件签名 Action<ulong>（玩家 NetId）。
```

> `HoveredModelTracker` 在 `MegaCrit.Sts2.Core.Multiplayer.Game.PeerInput`。

## 4. 超脱卡（Transcendence）

BaseLib 有 `ITranscendenceCard`（`GetTranscendenceTransformedCard()`，配合原版遗物 ArchaicTooth 把基础卡进化）。**纯原生无此接口**，等价 = Patch `ArchaicTooth.GetTranscendenceStarterCard` / `GetTranscendenceTransformedCard`（Prefix 返回自定义卡时 return false）。
