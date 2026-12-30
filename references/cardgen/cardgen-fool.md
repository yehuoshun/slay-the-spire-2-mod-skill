# 愚者（Fool）词条系统：把原生新角色灌进组件化随机卡

> 来源：AutoAnthony 当前复核 v0.3.190 / commit `644a81f` / STS2 v0.115（Fool 是 v113 原生新增的**第六个可玩角色**；枚举里追加在 `Colorless` 之后、成为第七个值 —— `Ironclad, Silent, Defect, Necrobinder, Regent, Colorless, Fool`。所以「7 池」= 6 角色 + 无色，不是 7 个可玩角色；v0.3.174 / `6518a31` 的历史细节保留）。
> 定位：这是「**生态参考**」，不是写普通卡的路线 —— 但它示范了一件通用的事：**一个新角色怎么零侵入地接进既有卡池体系**。

## 一、这个系统在做什么

把 Fool 的 **85 张非多人原生卡**逐张手工拆解成 **67 个 `F:` 语义组件契约**（每个契约只给「命名槽」，不给整卡数值），再由这些组件生成 **91 个新槽位**（10 Basic / 20 Common / 35 Uncommon / 24 Rare / 2 Ancient），七池合计 **606 槽**。

- **85 张源卡**：`ChaosCardGenerator/NativeReferenceCatalog.cs:18` 的池计数 `["Fool"] = 85`（v113 同一行是 84；`docs/game-v0.114-migration.md:35` 也写 "There are 85 non-multiplayer Fool source cards"）。同一份只读目录还断言 660 条原生卡记录（`:69`）、514 个组件定义（`:103`）、7 个关键词（`:105`）、567 条可执行配方（`:108`）与 93 条 structured reference（`:110`）。
- **91 个槽位**：`ChaosCardGenerator/BuiltInPoolLayout.cs:5`–`:13`（Basic 10 / Common 20 / Uncommon 35 / FoolRare 24 / Ancient 2 = 91），池总数定义在 `ChaosMode/ChaosRunDefinitions.cs:64`（`FoolTotalCount`）。七池 606 = Ironclad 92 + Silent 94 + Defect 92 + Necrobinder 92 + Regent 92 + Colorless 53 + Fool 91。
- **67 条契约**：`ChaosCardGenerator/Data/fool_components.json` 里 67 条 `"template": "F:..."` 记录（v113 是 60 条，v114 新增 7 条，见第五节）。契约数少于卡数是设计目标 —— 多个原卡共用同一条原子契约。这 67 条只落到 5 个 opcode 上（`fool_action` 33、`trigger` 14、`apply_power` 11、`condition` 8、`modify_damage` 1），target 只有 `self`（62）与 `selected_enemy`（5）两种 —— 也就是说「模板名」才是语义身份，opcode 只是粗分类。
- 拆解是**手工**的，脚本（`tools/author_fool_catalog.py`）只负责把散文式的组件定义整理成 JSON，不做自动反编译。
- 组件之间可复用：同一条「打出一张旋律牌时抽 1 张」被多张卡共享，数值走 RuntimeSpec 的值槽，而不是复制一份卡。
- 原卡的**中文模板**留在 JSON 里（模板里的数字 token 在离线编译时被替换成值槽），所以本地化仍然只是输出。

## 二、旋律（Melody）是原生机制，不是命名约定

| 要点 | 具体 |
|---|---|
| 三种旋律 | `Wah` / `Cho` / `Ki`（哇 / 啾 / 叽），对应 `CardTag.Wah/Cho/Ki` |
| 怎么「获得」 | 打出一张带该标签的牌，即在该回合获得该旋律；**每回合每种旋律只算首次**（`MelodyCmd.IsFirstPlayThisTurn`，用在 `ChaosFoolPowerHooks.cs:31`） |
| 效果怎么写 | 卡的效果按「拥有几种 / 哪几种旋律」缩放，而不是按打出顺序 |
| 标签来源 | **显式元数据**（`CardTag`），战斗期绝不从本地化牌名反推 |
| 掩码 | `FoolMelodySubset.WithMask(atom, mask)`（`ChaosCardGenerator/FoolComponentRules.cs:155`）的 bit 1/2/4（`Wah=1`/`Cho=2`/`Ki=4`）只能拼出 **7 个非空子集，即 mask 1–7**：`Tags(mask)`（`:148`）对 `<1` 或 `>7` 直接抛 `ArgumentOutOfRangeException`（`:150`），生成器也就是 `_random.Next(1, 8)`（`ComponentAssemblyGenerator.cs:2856`） |
| 掩码从哪来 | `Mask(spec, fallback)`（`:132`）先读隐藏值槽 `melody_mask`；`Mask(operation)`（`:135`）在读不到时按模板回退（`IfWahCho`/`ReplayWahCho`=3、`IfWahKi`/`CostIfWahKi`/`PlayMelodyCards`=5、`IfChoKi`/`DamagePerChoKiCard`=6、`IfKi`=4、`MelodyReplay`/`DamagePerMelodyCard`=7） |
| 频率 | `FrequencyMultiplier(mask) => (1 + popcount(mask)) / 2`（`:146`）—— 1 种旋律 = 1.0、2 种 = 1.5、3 种 = 2.0；估值与卡面提示都用它 |
| 掩码同步 | `WithMask` 一次写三处：隐藏值槽 `melody_mask`（`BaseValue=mask`、`Upgradable=false`、`Explicit=false`）、`CardFilter = "melody_{mask}"`、`melodies` 双语文本槽；非 `melody_subset_slot` 的 atom 会被拒（`FoolComponentRules.cs:158`）。隐藏字段 `melody_mask` 是**语义选择器**，不是随机强度、也不是升级候选 |
| 文本 | `Labels(mask, referenceMelodyStatus)`（`:169`）用「或」连接三种旋律（不再是「、」）；当 spec 带条件或 `self_cost_reduction` 时每项加「旋律」二字（`WithMask` 在 `:161` 传这个开关） |

配套还有 `Shoot`（射击）与箭矢状态：`AimPower` / `StretchPower`、`ArrowCmd.GainArrowSlot`、`AfterArrowImpaled` / `AfterArrowDislodged` 等原生事件。掩码的位运算与「牌是否匹配掩码」在 v114 集中到了 `ChaosMode/ChaosFoolMelodies.cs`（`Bit:10`、`Matches:12`、`HasMelody:14`）。

## 三、四层分层（照这个切，别混）

| 层 | 职责 | 位置 |
|---|---|---|
| JSON 契约 | 内嵌资源。逐条 `F:` 模板 → Opcode / Variant / Target / Flags / Values / Condition / Trigger / TextSlots | `ChaosCardGenerator/Data/fool_components.json`，记录形状见 `ChaosCardGenerator/FoolComponentDefinitions.cs:56`–`:60` |
| Definitions | 加载、把中文模板里的数字编译成 `OperationRuntimeSpec`、给组件定价 | `ChaosCardGenerator/FoolComponentDefinitions.cs:11`（`Load:65`、`TryCompile:76`、`Localized:103`、`TryEstimate:107`） |
| Rules | 生成期合法性（射击装配、锚点、消耗依赖、能否追加）与旋律位掩码 | `ChaosCardGenerator/FoolComponentRules.cs:4`；`FoolMelodySubset:130` |
| Executor | 运行期把模板名分派到原生 `*Cmd` / `*Power`，并编排触发 | `ChaosMode/ChaosFoolExecutor.cs:19`（`ChaosOperationExecutor` 的 partial；`ExecuteFoolOperation:72`） |

## 四、API 速查（逐字签名）

```csharp
// ChaosCardGenerator/FoolComponentRules.cs:6 / :9（两个重载）
public static bool IsShootModifier(ComponentAtom atom)
public static bool IsShootModifier(GeneratorOperation operation)
// FoolComponentRules.cs:12
public static bool HasValidShootAssembly(IReadOnlyList<GeneratorOperation> operations, bool allowIncomplete = false)
// ChaosCardGenerator/FoolComponentRules.cs:30
public static bool HasValidAnchors(IReadOnlyList<GeneratorOperation> operations)
// FoolComponentRules.cs:88
public static bool HasValidExhaustDependencies(IReadOnlyList<GeneratorOperation> operations, bool ultimateChaos)
// FoolComponentRules.cs:104
internal static bool CanAppend(IReadOnlyList<GeneratorOperation> previous, ComponentAtom atom, bool ultimateChaos)
// FoolComponentRules.cs:132 / :135（读值槽 / 按模板回退）
public static int Mask(OperationRuntimeSpec spec, int fallback = 0)
public static int Mask(GeneratorOperation operation)
// FoolComponentRules.cs:146
public static double FrequencyMultiplier(int mask)
// FoolComponentRules.cs:148
public static IReadOnlyList<CardTag> Tags(int mask)
// FoolComponentRules.cs:155
public static ComponentAtom WithMask(ComponentAtom atom, int mask)
// FoolComponentRules.cs:169
public static (string Chinese, string English) Labels(int mask, bool referenceMelodyStatus = false)
// FoolComponentDefinitions.cs:76
internal static bool TryCompile(GeneratorOperation operation, out OperationRuntimeSpec? result)
// ChaosCardGenerator/FoolMelodyNames.cs:78
public static GeneratedCard ApplyNameTags(GeneratedCard card)
// ChaosMode/ChaosFoolCardState.cs:50
public override bool TryModifyEnergyCostInCombat(CardModel card, decimal originalCost, out decimal modifiedCost)
```

- `TryCompile` 是**唯一**的「模板 → RuntimeSpec」入口，编译器在 `OperationRuntimeSpec` 的对账流程里**优先**调它（Fool 原子以 `SemanticId` 前缀 `fool/` 识别，被排除在旧文本解析器的对账之外，只由 `ValidateLocalizationIndependence` 覆盖：`ChaosCardGenerator/OperationRuntimeSpec.cs:1492`，排除逻辑在 `:1601`–`:1603`）。
- `ApplyNameTags` 在 `AutoAnthonyEditorApi.ApplyEditorDefinition` 里被调用，把编辑后的名字标签归一 —— 编辑产物和生成产物走同一条旋律打标路径（`ChaosMode/AutoAnthonyEditorApi.cs:135` 与 `:156`）。
- **组合身份与原子性边界**：身份由 RuntimeSpec schema（opcode / variant / 槽结构）决定，本地化文本只是输出（wiki `Component-API-Overview.md:75`–`:88`，该 wiki 页不在本仓库，行号无法本地自证）；语义相同的即时效果共用一条组件契约，普通延迟子句则「触发器 + 同一个即时 payoff」，只有触发的**节奏**改变估值。需要捕获「选中的牌 / 目标 / 当前值 / 未来选择」的操作必须保持原子 —— Fool 侧的两道门就是这条规则的实现：`HasValidShootAssembly`（`FoolComponentRules.cs:12`–`:28`，箭矢修饰必须配**恰好一个**未链接、`selected_enemy` 的伤害 payload，且不得是 Osty 攻击）与 `CanAppend`（`:104`–`:126`，逐条检查锚点与依赖 —— 瞄准锚点、格挡锚点、悲伤消耗源、松脱箭矢、上一次伤害、消耗结果 —— 任一条不满足就拒绝追加，而不是等到运行时兜底）。
- `HasValidShootAssembly`：一张牌最多 1 个 `Shoot` 修饰 + 1 个**未链接**的选中敌人伤害操作，不能再有额外效果 / 触发 / 修饰（普通关键词允许）。第二参 `allowIncomplete` 只在**装配还没收尾**时放行「只有修饰、还没有 payload」的中间态（`FoolComponentRules.cs:19`），`CanAppend` 就是用它判断「还能不能再追加」（`:110` `HasValidShootAssembly([.. previous, candidate], allowIncomplete: true)`）；成卡时生成端用默认 `false` 复查，并另加 `HasValidExhaustDependencies(operations, ultimateChaos)`（`:88`）—— `ComponentAssemblyGenerator.cs:2776` 与 `:2778` 两个断言同时通过才算装配合法。

## 五、v114（0.3.174）的变化

### 5.1 新增的 7 条 `F:` 契约

`ChaosCardGenerator/Data/fool_components.json` 从 60 条涨到 67 条（无删除、无重命名）：

| 契约 | 作用 | 实现位置 |
|---|---|---|
| `F:OnKiGained` | 获得 Ki 旋律时触发 | `ChaosFoolPowerHooks.cs:27`（`FireFoolMelodyEvents` 认这个模板）、卡面 `ChaosFoolPresentation.cs:33` |
| `F:DamagePerChoKiCard` | 每有一张 Cho/Ki 牌就造成伤害 | `FoolComponentRules.cs:140`（掩码回退 6）、`FoolComponentDefinitions.cs:151`、`ChaosOperationExecutor.cs:3522` |
| `F:ReplayWahCho` | 重放 Wah/Cho 牌 | `ChaosFoolExecutor.cs:90`、`FoolComponentRules.cs:138` |
| `F:UpgradeRandomHand` | 升级随机手牌 | `ChaosFoolExecutor.cs:169` |
| `F:TransformHandToTheShot` | 选中手牌变成 The Shot | `ChaosFoolExecutor.cs:157` |
| `F:TransformSadnessToCopy` | 随机悲伤变成源卡的副本 | `ChaosFoolExecutor.cs:137` |
| `F:DislodgeAll` | 松脱目标身上全部箭矢 | `ChaosFoolExecutor.cs:226`（注释 `// Saved v0.3.170 Recall component.`）、定价 `FoolComponentDefinitions.cs:131` |

旧存档兼容：`F:CreateTheShot` 仍被解析，但不再调 v114 已删除的 `BuffFromFlorescence`，而是把旧公式物化到原生 `TheShot` 的 Damage 槽（`ChaosFoolExecutor.cs:192`–`:204`，详见 [cardgen-fool-runtime.md](cardgen-fool-runtime.md)）。

### 5.2 `Shoot` 标签策略：只由操作声明决定

`ChaosCardGenerator/GeneratedCardTagPolicy.cs` 的 `NormalizeOperationDerivedTags`（`:32`）不再保留源卡带来的 `Shoot`：

```csharp
var shootsArrow = operations.Any(FoolComponentRules.IsShootModifier);              // :38
var normalized = tags.Where(tag => tag != CardTag.Shoot || shootsArrow).Distinct().ToList(); // :39
if (shootsArrow && !normalized.Contains(CardTag.Shoot)) normalized.Add(CardTag.Shoot);       // :42
```

也就是：**只有当某个操作带 `grants_shoot_tag` 时**才加 `Shoot`；源卡曾经带过这个标签不再构成保留理由（注释原文在 `:29`–`:30`，v113 的旧逻辑是 `tags.Distinct()` 加一条 `grants_shoot_tag` 判断）。

### 5.3 估值常量与函数

`ChaosCardGenerator/FoolComponentDefinitions.cs`（v113 只有 `AimValue` / `StretchValue` / `ImpaledFrequency` 三个裸常量）：

| 名称 | 值 / 公式 | 位置 | 用途 |
|---|---|---|---|
| `ArrowAvailabilityValueMultiplier` | `0.55d` | `:19` | 箭矢伤害的可得性折扣 |
| `ExpectedAimForAdditionalArrowHits` | `5d` | `:20` | 每一跳额外命中的期望 Aim |
| `AdditionalArrowHitScalingValue` | `ExpectedAimForAdditionalArrowHits * 100d`（= 500） | `:21` | 上面那项的银两换算 |
| `ArrowDamageValue(printedDamageValue, hits)` | `(printed + 500 * max(0, hits - 1)) * 0.55` | `:23`–`:25` | 射击牌的箭矢伤害定价 |
| `ArrowDamageSamplingCenter(host, budget)` | 反解同一价格后再采样 | `:27`–`:49` | 普通 Attack 的印刷数值不至于全部塌到下限 |
| `MelodyConditionFrequency(mask)` | `0.4 * FrequencyMultiplier(mask)` | `:53` | 旋律条件命中率 |
| `ExpectedMatchingMelodyCards(operation)` | `4 * FrequencyMultiplier(Mask(operation))` | `:54`–`:55` | 「每张 XX 牌」的期望张数 |

`MelodyPlayValue(mask)`（按 Fool 配方覆盖率 `3500 × coverage / baseline` 定价）已被**删除**。

### 5.4 定价调整（`TryEstimate`，`:107`–`:156`）

| 模板 | v113 | v114 | 位置 |
|---|---|---|---|
| `F:ExhaustSadness` | 600 | **950** | `:124` |
| `F:Dislodge` | 1500 | **1300** | `:130` |
| `F:DislodgeAll` | — | **1900** | `:131` |
| `F:MelodyReplay` | `amount * 1400` | **`amount * 2400`** | `:134` |
| `F:ReplayWahCho` | — | `amount * 1200 * FrequencyMultiplier(Mask(spec, 3))` | `:135` |
| `F:PlayMelodyCards` | `MelodyPlayValue(melody_mask)` | **`2300 * FrequencyMultiplier(Mask(spec, 5))`** | `:137` |
| `F:TransformSadnessToCopy` | — | `amount * 1400` | `:121` |
| `F:TransformHandToTheShot` | — | `amount * 1300` | `:122` |
| `F:UpgradeRandomHand` | — | `amount * 650` | `:123` |
| `F:DamagePerChoKiCard` | — | `amount * 400 * FrequencyMultiplier(Mask(spec, 6))` | `:151` |

未变的锚点：`F:IncreaseAimRun` 仍是 `amount * 12_000`（`:146`）、`F:Aim` = `amount * 150`（`:115`）、`F:Stretch` = `amount * 100`（`:116`）、`ImpaledFrequency = 0.60d`（`:52`）。

## 六、章节导航

| 章节 | 文件 | 内容 |
|---|---|---|
| 运行期与生命周期 | [cardgen-fool-runtime.md](cardgen-fool-runtime.md) | 一张牌从 JSON 到入池到战斗的完整链路、卡钩子 vs 复合 Power 的边界、`[SavedProperty]` 状态、卡面提示、坑与可复用经验 |

## 常见问题

**Q：为什么不直接从牌名解析 `Wah/Cho/Ki`？**
A：牌名是本地化产物，玩家改语言、编辑器重命名都会让标签漂移。标签必须是卡上的显式元数据（`CardTag`）；命名语法（`FoolMelodyNames.Compose`）只负责**展示**。复制卡身份时要一并复制 `MelodyTags`，否则两个语言下行为不同 —— 写法是先 `GeneratedCardName copy = originalName with { };`，再 `FoolMelodyNames.ApplyNameTags(definition with { Name = copy })`（`ApiContractSmoke/ExternalConsumer.cs:19`–`:23`）；`ApplyNameTags` 只在 `Name.MelodyTags` 存在时把 `Wah/Cho/Ki` 同步进 `card.Tags`，**其它标签原样保留**（`ChaosCardGenerator/FoolMelodyNames.cs:80`–`:82`）。`Compose` 对生成的旋律名另有硬约束：只能是纯音节，或「音节 + 一个本体片段」，且不得与原生卡完全同名（`:43`–`:62`、`:72`）。

**Q：91 个空壳卡是什么？**
A：`ChaosFoolCards.cs` 里 91 个只覆盖 `Slot` 的壳（`ChaosFoolCard000`…`ChaosFoolCard090`，`ChaosMode/ChaosFoolCards.cs:5`–`:100`），纯粹给 91 个池槽位编址；真实行为全由组件生成的 `RuntimeSpec` 挂上去。壳存在的意义是让池子有稳定身份（旧存档不漂移），而不是承载逻辑。

**Q：组件契约只有 67 条，怎么覆盖 85 张原卡？**
A：一张原卡会被拆成多个原子（伤害 / 条件 / 触发 / 修饰），多个原卡共用的原子只留一条契约。契约数少于卡数是设计目标 —— 复制整卡等于放弃复用。

**Q：为什么 Fool 的枚举值是追加在 `Colorless` 之后？**
A：`GeneratedCharacter` 是持久化身份的一部分，插值重排会让旧存档指向别的角色。新角色一律 append；同理 `CardTag.Wah/Cho/Ki/Shoot` 也是追加（顺序见 [cardgen-architecture.md](cardgen-architecture.md)）。

## 六、v0.115 新增/复核的 Fool 契约

当前审计重点包括 `F:NextShotVulnerable`、`F:LoseAllMelodies`、`F:ReplayMelodyCards`、`F:NextShotKills` 与 `F:OnArrowDislodged`。这些契约继续以结构化 trigger/condition 和值槽表达，不能从卡名或本地化文本反推。

- 同一回合清空并重新获得旋律可以多次完成，嵌套打出也要保留事件顺序。
- Lullaby 不对后来获得的旋律追溯触发；Harmonic Shield 的格挡按事件结算。
- 旧效果/旧触发持续时间仍须能从保存的结构化定义恢复；v0.115 的 16 个 Fool pool / 100 张审计样本与 v114 旧模板兼容检查分开记录。
