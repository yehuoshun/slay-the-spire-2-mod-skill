# 平衡模型（效果货币 / 触发频率 / 预算包络）

> AutoAnthony BALANCE_MODEL.md + 源码核对（`ChaosCardGenerator/EffectBalanceModel.cs`、`FoolComponentDefinitions.cs`、`SelfCostReductionValuation.cs`、`PercentageValueTuning.cs`，当前复核 v0.3.190 / HEAD `644a81f` / STS2 v0.115；v0.3.174 / `6518a31` 作为历史基线）。刻意近似模型，用于随机组装，不是「原版已被精确求解」的断言。**写卡/评估卡强度时可直接借用这套货币**。

---

## 一、效果货币

`1 价值点 ≈ 1 点印刷单目标伤害`。可缩放族不再按来源卡上的字面数字选值。

| 效果 | 价值 | | 效果 | 价值 |
|---|---|---|---|---|
| 1 单目标伤害 | 1.00 | | 1 Doom | 0.80 |
| 1 全敌伤害 | 1.55 | | 治疗 1 | 1.40 |
| 1 格挡 | 1.20 | | +1 最大生命 | 2.30 |
| 抽 1 | 4.50 | | 锻造 1（Forge） | 1.00 |
| +1 能量 | 6.50 | | +1 星 | 2.60 |
| +1 力量/敏捷 | 5.25 | | 充能 1 闪电球（中性参照） | 5.00 |
| +1 聚焦 | 6.50 | | 翻倍目标易伤 | 8.50 |
| +1 无实体 | 10.50 | | 力量 = 目标易伤层数 | 24.00 |
| +1 镀层（Plating） | 3.20 | | 弃牌堆加 1 张 0 费副本 | 15.00 |
| 上 1 易伤 | 3.10 | | 消耗整手（负面幅度） | 15.00 |
| 上 1 虚弱 | 2.70 | | 目标 +1 力量（负面幅度） | 9.00 |
| 上 1 毒 | 2.00 | | 打出抽牌堆顶并消耗 | 9.00 |
| 自减 1 点本卡未来能量* | 7.00 | | 整手攻击减费至打出（减 1 费） | 28.00 |
| 生成 1 张 Sadness（负面） | -1.50 | | 本卡变形为 Sadness（负面） | -1.50 |

\* 自降费**不是**按组件独立定价：见 §六，它受「印刷基础能量封顶 + 多组件按比例分享」约束，700/每点只是 cap 前的单价。

- 同费自复制：按最终卡上下文定价（可复用卡=负面≈加 1 张粘液；消耗卡=正好抵消 Exhaust 关键词溢价；免费可复用卡=6.00（Anger 参照）；Power 上=20.00 大引擎且稀有度加权降频）
- 唯一规则/修饰符/代理按来源卡的能量费、星费、稀有度、正面条款数继承原生强度先验

## 二、触发频率表（payoff 随持续性上升而下降）

| 触发/条件 | 相对频率 | 典型 payoff 规模 |
|---|---:|---:|
| 每打出一张牌 | 3.20/回合 | 25% |
| 每抽一张牌（任意时机） | 4.80/回合 | 25% |
| 回合内抽牌（`card_drawn_during_turn`） | 3.20/回合，生命期封顶 20/3≈6.7 回合 | 25% |
| 每打出攻击 | 1.55/回合 | 34% |
| 每打出技能 | 1.45/回合 | 52% |
| 每花 1 星 | 2.00/回合 | 34% |
| 每花 2 星 | 1.00/回合 | 52% |
| 每花 4 能量（Orbit） | 0.78/回合 | 60% |
| 回合开始 | 1.00/回合 | 52% |
| 一张牌被消耗 | 0.70/回合 | 60-85% |
| 目标有中毒 | 55% | 120% |
| 目标有易伤 | 62% | 120% |
| 敌人意图攻击 | 62% | 120% |
| 击杀（Fatal） | 25% | 155% |
| 手中无攻击 | 30% | 155% |
| 手牌为空 | 16% | 155% |
| 抽牌堆空（Grand Finale） | 8% | 220% + 专属高价值变体偏置 |
| 获得 1 个旋律（melody_gained） | 2.00（持续 Power 生命期封顶 6 次） | 52% |
| 获得 Wah/Cho/Ki 任一旋律 | 0.60 | 75% |
| 有 Ki 旋律 | 0.50 | 75% |
| 持有旋律子集条件（`melody_subset`） | 0.4 × `FoolMelodySubset.FrequencyMultiplier(mask)`：单旋律 0.40 / 双旋律 0.60 / 三旋律 0.80 | 75% |
| 集齐三种旋律（all_melodies_gained） | 0.40 | 155% |
| 有可用箭矢 / 本卡射出箭矢 | 0.70 | 34% |
| 目标被本卡箭矢刺穿（`target_impaled`/`target_own_arrow`） | `FoolComponentDefinitions.ImpaledFrequency` = 0.60 | 60% |
| 目标身上有箭矢（arrow_impaled） | 0.60 | 34% |
| 每回合首个被拔出的箭矢 | 0.50 | 52% |
| 本回合下一个非小怪敌人死亡 | 0.10 | 155% |
| 生成 Sadness（sadness_generated） | 0.60 | 52% |
| 本卡消耗 Sadness（sadness_exhausted_by_this_card） | 1.50 | 52% |

> 一次性门槛给受控溢价而非字面反概率乘法；持续触发器按「每普通回合期望机会数」定价。
>
> 频率源码：`ChaosCardGenerator/EffectBalanceModel.cs:716`–`:754`（条件频率表）、`:2413`（`melody_gained` 的持续生命期封顶 6）。旋律子集频率 `0.4 × (1 + popcount(mask)) / 2` 来自 `FoolComponentDefinitions.cs:53` 与 `FoolComponentRules.cs:146`，所以单旋律掩码是 0.4、双旋律（如 Wah|Ki=5、Wah|Cho=3）是 0.6、三旋律（7）是 0.8。

## 二·五、箭矢伤害与瞄准溢价（0.3.174 改法）

射箭卡的伤害估值不再「每击都补 500 点瞄准」，而是**只给印刷的第一击计价，额外击中保留瞄准溢价**：

```csharp
// ChaosCardGenerator/FoolComponentDefinitions.cs:19-25
ArrowAvailabilityValueMultiplier = 0.55      // 箭矢可用性折扣
ExpectedAimForAdditionalArrowHits = 5        // 额外击中仍按 5 点瞄准估算
AdditionalArrowHitScalingValue = ExpectedAimForAdditionalArrowHits * 100   // = 500
ArrowDamageValue(printedDamageValue, hits) =
    (printedDamageValue + AdditionalArrowHitScalingValue * Math.Max(0, hits - 1))
    * ArrowAvailabilityValueMultiplier;
```

| 项 | 旧（0.3.165） | 新（0.3.174） |
|---|---|---|
| 单次箭矢伤害估值 | `(value + 500 × hits) × 0.55` | `(value + 500 × (hits − 1)) × 0.55` |
| 第一击是否计入瞄准 | 是（每击 +500） | 否（只计印刷伤害） |
| 额外击中 | 每击 +500 | 每击仍 +500（保留 Aim 溢价） |
| 依据 | `EffectBalanceModel.cs`（旧 `value = (value + 500d * hits) * 0.55d`） | `EffectBalanceModel.cs:1751`–`:1759` |

- 理由（源码注释 `EffectBalanceModel.cs:1755`–`:1756`）：射箭卡本身**不提供**瞄准，起始遗物一场只给一次，其它终极混乱角色可能完全没有；把第一击按「免费瞄准」记账会让 Rapid Shot 的 3×3 看起来偏弱、生成器在加免费缩放前就填满伤害槽。
- 由同一价格反解抽样中心：`ArrowDamageSamplingCenter`（`FoolComponentDefinitions.cs:27`–`:49`）用 `(budget − ArrowDamageValue(rawValue, hits)) / (marginalValue × 0.55)` 反推印刷伤害，避免普通攻击数值几乎总是撞到箭矢下限、在最终预算修复时全部塌到最小值。
- 联动组件共用这套折扣：`F:ExtraHitsPerMelody` 的每次额外击中在射箭时再加 `AdditionalArrowHitScalingValue`（`EffectBalanceModel.cs:1770`–`:1772`），`F:AimMultiplier` 的额外瞄准按 `ExpectedAimForAdditionalArrowHits` 计（`:1779`），两者都再乘 `arrowFactor = 0.55`（`:1766`）。

## 三、整卡预算包络（均衡模式）

- 正面字段数**不**扩预算：伤害/格挡/抽牌共享同一预算；重复语义字段合法但不给第二份预算；触发条件不是正面字段
- 有效能量（含星）、稀有度、一次性 Power 定价、负面效果显式价决定最终包络
- 0/1 能量中心的伤害等价（Basic/Common/Uncommon/Rare/Ancient）：4.1/6、7.5/12、10/14、13.6/19、16.4/24
- 1 能量输出带：6-7 / 10-14 / 12-17 / 16-23 / 20-30；激进模式保下沿、上沿 +50%
- 原生精确重建绕过此对账——每张原版卡都可达
- 伤害+格挡灵活性、大格挡量、涌现协同在普通包络**之后**收费（印刷标量和可更低，协同调整后卡值仍在预算内）
- 虚弱/易伤用平滑时长曲线（1 层锚定，额外层按时长平方根缩放）；持续触发抽牌乘 1.18（临时重复抽 1.22），生成侧用精确倒数防估计器与采样器漂移
- 非线性负面效果各有审过的整卡乘数（无整数严重度/共享查找表）；可叠加且不阻止卡结算的用每层加值。缺失非线性定价 = 生成器自检失败（不继承 fallback 桶）

## 四、稀缺机制缩放（低频率效果管线）

| 机制 | Basic | Common | Uncommon | Rare/Ancient |
|---|---|---|---|---|
| 5 个显式稀缺机制* | 10% | 22% | 45% | 70% |
| 镀层（Plating，更高稀有层） | 5% | 12% | 28% | 45% |

\* 翻倍易伤 / 目标易伤转力量 / 弃牌堆加本卡副本 / 消耗整手 / 目标 +1 力量。权重保持非零（原生 recipe 仍可重建）。与原生稀有度校准同一管线，不是独立第二过滤器。

## 五、Occurrence 先验与反馈

- 每个组件族按 稀有度×卡型×目标模式×语义角色 记录原生出现；Pool→稀有→型→目标 用经验贝叶斯平滑（跨稀有/型/角色重组保持非零路由）
- 角色：Ironclad/Silent/Defect/Necrobinder/Regent/**Fool**/Colorless **七池**独立校准（`GeneratedCharacter.Fool` 追加在 Colorless 之后，不重排旧值）；终极混沌 = 6 个可玩角色行相加 + 无色（合并七池，角色不保留隐藏概率）
- 同一池所有组装器共享一个 tracker，只看已定稿卡，对 稀有/型/角色 族率与源率偏差做有界平方反馈（选择反馈非拒绝，不会无限重试，每组件保持正权重）
- 同族多效果同卡保留独立 20% 乘法重复惩罚；可替换 derivative/status/orb 槽单次 1.10 出现乘数

## 六、v0.113 / 0.3.158–0.3.165 增量（自降费重定价 + Fool）

- **自降费改成 shell 级共享上限**（`ChaosCardGenerator/SelfCostReductionValuation.cs`）：单价 `ValuePerEnergy = 700`/每点未来能量，但印刷自减不能超过固定基础能量；含重复触发的**总期望节省被基础费封顶**，多组件按比例分享上限（保证逐组件追踪与升级增量求和等于整卡值）。例：2 费卡自减 2、频率 2 → 最多 1 400，不是 2 800。星费与即时能量返还另算；脱离整卡上下文的原子估值（`baseEnergyCost == null`）没有这个上限。

  源码实测（`SelfCostReductionValuation.cs`）——`Value(op, index, operations, baseEnergyCost)` 三条分支就是全部规则：

  ```csharp
  if (baseEnergyCost is not { } cost) return ownSavings * 700d;   // 原子估值：不封顶
  if (cost <= 0) return 0d;                                      // 0 费卡的「自减费」无价值
  return ownSavings * Math.Min(1d, cost / Max(1e-9d, totalSavings)) * 700d;  // 整卡上下文：按比例分享上限
  ```

  `totalSavings` = 全卡所有 `IsSelfCostReduction` 组件的 `ExpectedSavings` 之和，所以 `cost/totalSavings` 就是这张卡每个自减组件瓜分到的份额——逐组件 trace 与升级增量求和后仍等于整卡值。

  `ExpectedSavings` = `amount × intrinsicCount × LinkedResolutionMultiplierForAudit`，其中 `intrinsicCount` 是**逐模板的固有次数先验**（不是触发频率表里的那个数）：

  | 模板 | intrinsicCount | 含义 |
  |---|---:|---|
  | `F:CostPerMelody` | 1.5 | 愚者按旋律数减费，平均吃到 1.5 次 |
  | `F:CostIfWahKi` | 0.6 | 只在掩码匹配的旋律齐备时生效，条件窄；0.3.174 起不再硬编码，而是 `0.4 × FrequencyMultiplier(mask)`，默认 mask 5 仍是 0.6（见 §六·五.2） |
  | `NCR:SetCostZeroIfOstyAttacked` | 0.55 | 依赖敌方行为，不确定性高 |
  | `C:whileInCombat` / `C:whileInCombatSkillCostReduction` | 2.0 | 持续型，整场稳定吃到 2 次 |
  | 其它 | 1.0 | 默认单次 |

  `amount` 取法：数值型自减（`IsNumericSelfCostReduction`）读 RuntimeSpec 的 `"amount"` 字面量（默认 1）；非数值型（如「减至 0 费」）直接取 `baseEnergyCost`（默认 1）。

  **封顶在生成侧还有一道结构性闸门**（不只是估值侧）：`ChaosCardGenerator/ComponentAssemblyGenerator.cs:6572` 的 `HasValidNumericSelfCostReductionAmounts(int energyCost, IReadOnlyList<GeneratorOperation> operations)` 要求所有数值型自减都满足 `energyCost > 0 && amount >= 1 && amount <= energyCost`；`:6578` 的 `ClampNumericSelfCostReductionAmounts(int energyCost, IList<GeneratorOperation> operations)` 直接把 `amount` 夹到 `[1, energyCost]`（用 `OperationRuntimeSpecCompiler.TryReplaceFixedValue(operation, "amount", replacement, out ...)` 替换，返回 false 表示「0 费卡却带数值型自减」，属于根本不该生成的组合）。所以「2 费卡自减 3」在生成期就被夹成 2，估值侧那 700/点再乘 `min(1, cost/totalSavings)` 是第二道。
- **回合内抽牌单独定价**：`card_drawn_during_turn` 由 4.8 降到 3.2（`MidTurnDrawFrequency`），生命期封顶 20/3 回合——原生 Speedster 伤害 2→3 后靠降频保住原 shell 价值，而不是给全池加价。
- **Expect a Fight（`N:ReduceHandAttackCostUntilPlayed`）** = 28.00/点：整手攻击「打出前」减费算若干次未来支付，不是一次能量；执行侧走新路由 `("modify_cost","reduce_until_played")`，只作用于手牌、跳过 X 费牌。
- **Phantom Blades**：原生首飞刀加成 9→8 后，`A:ruleFirstShivBonusDamage` 单价 180→200，保住整包价值。
- **Sadness（愚者负面牌）**：生成/变形 −1.50、手牌堵塞 −1.50；`F:OnlyCardsThisTurn` 乘数 `1 + 0.72/amount`、`F:ExhaustShoot` ×1.36；「变形为 Sadness」按一次性生命周期收费，卡已有 Exhaust 或本身是 Power 时不重复收。
- **手牌 token 计数**：`compact_hand_token_reference`（Joy/Sadness 等生成到手牌的 token）计数硬上限 3，抽样 1/2/3 = 80%/18%/2%（`NumericGenerationTuning.SampleCompactHandTokenCount`）。
- **`CL:ForEachGoldThreshold` 的重复次数** = 携带金币 200 ÷ 阈值（`ExpectedCarriedGold`），执行取 `card.Owner.Gold / threshold`。
- **Fool 能量先验**（印刷能量 0/1/2/3/4 的权重）：Common 3/15/2/0/0、Uncommon 6/20/8/1/0、Rare 与 Ancient 5/12/4/4/1（Coda 固定 6 费尾巴折进生成器 4 费上限）。

## 六·五、v0.3.170–0.3.174 增量（F: 定价、旋律与金币口径）

> 上游 `705dd61`（v0.3.165）→ `6518a31`（v0.3.174），用 `git diff` 与 grep 逐条核对。下表数值是**源码内部单位**（100 = 1 点单体伤害）；除以 100 就是本文货币表的读数（例如 950 → 9.50）。

### 1. F: 定价表（旧值 → 新值）

`ChaosCardGenerator/FoolComponentDefinitions.cs` 的 `BuiltInValue` 分支：

| 模板 | 旧（0.3.165） | 新（0.3.174） | 新行号 |
|---|---|---|---|
| `F:ExhaustSadness` | 600 | **950** | `:124` |
| `F:Dislodge` | 1 500 | **1 300** | `:130` |
| `F:MelodyReplay` | `amount × 1 400` | **`amount × 2 400`** | `:134` |
| `F:PlayMelodyCards` | `MelodyPlayValue(mask)` = `round(3 500 × 覆盖牌数 / Wah·Ki 基线牌数)` | **`2 300 × FrequencyMultiplier(mask)`**（mask 固定 5 → 3 450） | `:137` |
| `F:TransformSadnessToCopy` | 无 | **`amount × 1 400`** | `:121` |
| `F:TransformHandToTheShot` | 无 | **`amount × 1 300`** | `:122` |
| `F:UpgradeRandomHand` | 无 | **`amount × 650`** | `:123` |
| `F:DislodgeAll` | 无 | **`1 900`** | `:131` |
| `F:ReplayWahCho` | 无 | **`amount × 1 200 × FrequencyMultiplier(mask)`** | `:135` |
| `F:DamagePerChoKiCard` | 无 | **`amount × 400 × FrequencyMultiplier(mask)`**（mask 6 → ×0.6） | `:151` |

- `MelodyPlayValue` 被删除：旧实现按愚者配方里 Wah/Ki 的覆盖率线性插值（3 500 为满值），新实现改成固定基数乘旋律子集频率，`PlayMelodyCards` 的掩码固定为 5（`FoolComponentRules.cs:139`）。中文评审据此记「打出手牌中的指定旋律牌值 2300／3450／4600」（单/双/三旋律，`docs/fool-component-review.zh-CN.md:89`）。
- 「无」表示该模板在 0.3.165 的 `FoolComponentDefinitions.cs` 中不存在（`git show 705dd61:...` 逐个 `Select-String -SimpleMatch` 均为 0 命中）；它们是这一轮新增/重构的组件，不是调价。`F:MelodyReplay` 等仍在「仅为已有卡牌保留的契约」清单里（同文档 `:92` 起，`F:MelodyReplay` 在 `:101`）。
- 百分比值（`ChaosCardGenerator/PercentageValueTuning.cs:43`–`:44`）：`honing` 150 → **115**、`serrated_arrows` 55 → **50**。中文评审说这是「以磨砺和锯齿箭矢校准百分比价值」（`docs/fool-component-review.zh-CN.md:90`）。

### 2. 自降费口径：单价没变，次数先验改成按掩码推导

- `ValuePerEnergy` **仍是 700**（`SelfCostReductionValuation.cs:7`），`Value(...)` 的三条分支与封顶逻辑没动（`:13`、`:19`）。
- 变的只有 `F:CostIfWahKi` 的 `intrinsicCount`：旧的是硬编码 `0.6`，新的是 `FoolComponentDefinitions.MelodyConditionFrequency(FoolMelodySubset.Mask(operation))`（`SelfCostReductionValuation.cs:31`）。`F:CostIfWahKi` 的默认掩码是 5（`FoolComponentRules.cs:139`），`0.4 × 1.5 = 0.6`，**默认情况下数值恰好不变**；只有卡上带其它 `melody_mask` 结构槽时才会偏离。
- 结论：文档里「700/每点未来能量」的写法可以保留，但要补一句「次数先验现在由旋律掩码推导，mask 5 时仍是 0.6」。

### 3. 金币阈值：200 → 150

- `ExpectedCarriedGold` 200 → **150**（`EffectBalanceModel.cs:44`），`CL:ForEachGoldThreshold` 的重复次数是 `ExpectedCarriedGold / threshold`（`:810`、`:932`）。
- 同时 My Shinies 的阈值文本从「每 20 金币」改成「每 25 金币」（`Data/catalog_recipes.json:16843`–`:16846`），自检锚点从 10 次改成 6 次（`EffectBalanceModel.cs:2687`），整卡锚点 1 900 → **2 000**（`:3234`）。注释写的理由：1 费稀有牌，2 点伤害加 6 次期望额外击中，每次 25 金（`:43`）。

### 4. 频率表的其它变化（`EffectBalanceModel.cs:716`–`:736`）

| 条件键 | 旧 | 新 |
|---|---:|---:|
| `ki_melody_gained` | 无（只看 Wah/Cho） | 0.60（与 Wah/Cho 合并） |
| `melody_subset` | 无（Wah|Ki 等按固定 0.6） | `0.4 × FrequencyMultiplier(mask)` = 0.4 / 0.6 / 0.8 |
| `all_melodies_gained` | 0.20 | **0.40** |
| `arrow_impaled` | 0.90 | **0.60** |
| `sadness_exhausted_by_this_card` | 0.60（与生成 Sadness 共用一个键） | **1.50**（`sadness_generated` 仍 0.60） |

`target_impaled` / `target_own_arrow` 仍用 `ImpaledFrequency = 0.60`，数值没变。这些改动和 F: 定价是同一轮「用一个统一的旋律/箭矢频率口径」的调整，中文评审对应「按旋律牌增伤以 4／6／8 张匹配牌估算」（`docs/fool-component-review.zh-CN.md:88`）。

## 七、对我们的启示（写卡时直接用）

1. 写单卡先算总价值（货币表求和 + 触发打折），对照同稀有度预算带
2. 负面效果显式计价并走补偿管线，别当「免费代价」
3. 高价值触发（空抽牌堆/击杀）给高 payoff 但要降频；持续触发给小额 payoff
4. 升级值按「1 能量中心表」推算，避免升级前后强度跳档
5. 稀有度 = 强度预算的主要轴；费/星/稀有度/条款数共同决定机制来源强度

## 八、v0.115 Fool 平衡审计增量

- 平衡池审计覆盖 16 个 Fool pool、100 张抽样卡；在“失去全部旋律”场景下的预算约为原生的 **1.11×**，跨回合 replay 约为 **1.17×**。这两个值是审计样本的风险指标，不是全卡组强度定理。
- live 语义检查必须覆盖：同回合清除后重新获得旋律是否再次结算、Lullaby 是否错误追溯、Harmonic Shield 是否按每个事件给格挡、旧/新 replay 是否分别处理到期和消耗。
