# 自定义能力：真实回调与本地化

## 真实回调

> 所有 `After*` 钩子定义在 `AbstractModel`（能力/遗物/卡牌通用），`Modify*`/`BeforeApplied` 等由 PowerModel 提供。

### 伤害 / 格挡修正（核心）

| 回调 | 签名 | 说明 |
|------|------|------|
| `ModifyDamageAdditive` | `decimal ModifyDamageAdditive(Creature? target, decimal amount, ValueProp props, Creature? dealer, CardModel? cardSource, CardPlay? cardPlay)` | 伤害加减（力量） |
| `ModifyDamageMultiplicative` | 同左 6 参 | 伤害乘除（易伤） |
| `ModifyBlockAdditive` | `decimal ModifyBlockAdditive(Creature target, decimal block, ValueProp props, CardModel? cardSource, CardPlay? cardPlay)` | 格挡加减 |
| `ModifyBlockMultiplicative` | 同左 5 参 | 格挡乘除 |

> 0.113 起伤害四钩子（`ModifyDamageAdditive` / `…Multiplicative` / `…MultiplicativeLate` / `…DamageCap`）末尾都多一个 `CardPlay? cardPlay`，旧 5 参签名编译不过；格挡系列**没有** dealer 参数。

### 生命周期 / 事件钩子（AbstractModel）

| 回调 | 签名 | 说明 |
|------|------|------|
| `AfterCardPlayed` | `Task AfterCardPlayed(PlayerChoiceContext, CardPlay)` | 持有者打出任意牌后 |
| `AfterSideTurnEnd` | `Task AfterSideTurnEnd(PlayerChoiceContext, CombatSide, IEnumerable<Creature>)` | 某方回合结束后 |
| `AfterSideTurnStart` | `Task AfterSideTurnStart(CombatSide, IReadOnlyList<Creature>, ICombatState)` | 某方回合开始后 |
| `BeforeSideTurnStart` | `Task BeforeSideTurnStart(PlayerChoiceContext, CombatSide, IReadOnlyList<Creature>, ICombatState)` | 某方回合开始前 |

### PowerModel 自带

| 回调 | 签名 | 说明 |
|------|------|------|
| `BeforeApplied` | `Task BeforeApplied(Creature target, decimal amount, Creature? applier, CardModel? cardSource)` | 施加前 |
| `AfterApplied` | `Task AfterApplied(Creature? applier, CardModel? cardSource)` | 施加后 |
| `AfterRemoved` | `Task AfterRemoved(Creature oldOwner)` | 移除后 |
| `ShouldPowerBeRemovedAfterOwnerDeath` | `bool` | 持有者死亡时是否移除 |

## 实战回调代码片段

### 回合结束递减层数（临时能力）

```csharp
public override async Task AfterSideTurnEnd(PlayerChoiceContext choiceContext, CombatSide side, IEnumerable<Creature> participants)
{
    if (participants.Contains(Owner))
    {
        await PowerCmd.Decrement(this);
    }
}
```

### 回合开始获得格挡

```csharp
public override async Task AfterSideTurnStart(CombatSide side, IReadOnlyList<Creature> participants, ICombatState combatState)
{
    if (participants.Contains(Owner))
        await CreatureCmd.GainBlock(Owner, Amount, ValueProp.Move, null);
}
```

### 同步返回 Task 的钩子：别吞异常（实战 STS2_MarisaMod 0.4.5 SwipedCardPower）

有些钩子签名是 `Task`（非 `async Task`）且意图是「同步做完就返回」——例如 `AfterDeath` 里把偷来的卡还给玩家。这类写法最怕**异常被静默吞掉**（战斗继续，但奖励丢了）。实战做法是显式 try/catch 并把异常转成失败的 Task，让上层看到：

```csharp
public override Task AfterDeath(PlayerChoiceContext choiceContext, Creature creature,
    bool wasRemovalPrevented, float deathAnimLength)
{
    try
    {
        var player = Owner.Player;
        if (player == null || _stolenCards is not { Count: > 0 }) return Task.CompletedTask;

        IRunState runState = CombatState.RunState;
        foreach (var card in _stolenCards)
        {
            if (card.DeckVersion == null) continue;
            runState.AddCard(card.DeckVersion, player);
            var reward = new SpecialCardReward(card.DeckVersion, player);
            reward.SetCustomDescriptionEncounterSource(ModelDb.Encounter<ThievingHopperWeak>().Id);   // 奖励卡描述里注明来源遭遇
            ((CombatRoom)runState.CurrentRoom!).AddExtraReward(player, reward);
        }
        _stolenCards.Clear();
        return Task.CompletedTask;
    }
    catch (Exception exception)
    {
        return Task.FromException(exception);    // 不要 return Task.CompletedTask 掩盖异常
    }
}
```

- 非 `async` 的 `Task` 钩子里不能 `await`，所以「先干活、后返回」时任何异常都得自己兜
- `Task.FromException` 让调用方（战斗结算链）收到真实失败；直接吞掉会表现为「卡莫名消失」
- `DeckVersion` 可空：卡被移除/变形后为 null，必须 `continue` 跳过
- 奖励来源用 `SetCustomDescriptionEncounterSource(ModelDb.Encounter<T>().Id)` 标注，玩家在奖励界面能看到「来自某场遭遇」

