# 愚者词条 · 运行期与生命周期

> 配套 [cardgen-fool.md](cardgen-fool.md)（机制与 API）与 [cardgen-runtime.md](cardgen-runtime.md)（通用运行时执行层）。本文件只讲 Fool 特有的运行期细节。
> 版本基线：当前复核 AutoAnthony v0.3.190（`644a81f`）/ STS2 v0.115；v0.3.174（`6518a31`）运行期段落保留为历史记录。

## 一、一张牌从 JSON 到战斗的完整链路

1. **定义**：`fool_components.json` → `FoolComponentDefinitions.TryCompile`（`ChaosCardGenerator/FoolComponentDefinitions.cs:76`）生成 RuntimeSpec。数字 token 只在**离线编译边界**匹配（`:63` 的正则 `X(?:\+\d+)?|\d+`、`:80`–`:91` 的逐槽替换）；`Explicit=false` 的语义选择器（例如旋律掩码）不消费数字 token（`:84`–`:85`）。运行期不再解析文本。
2. **生成**：`ChaosCardGenerator/ComponentAssemblyGenerator.cs` 调 `CanAppend`（同文件 `:3055`）、`HasValidShootAssembly`（同文件 `:2776`）+ `HasValidExhaustDependencies(operations, ultimateChaos: true)`（同文件 `:2778`）、`FoolMelodySubset.WithMask(atom, _random.Next(1, 8))`（同文件 `:2856`，所以运行时拿到的旋律掩码只会是 1–7）组卡；旋律命名走 `FoolMelodyNames.Compose`（`ChaosCardGenerator/FoolMelodyNames.cs:28`，返回可空，撞名时放弃这个名字），打标 `ApplyNameTags` 由同一个生成器收尾，调了两处：`ComponentAssemblyGenerator.cs:905` 与 `:1056`。
3. **入池**：`ChaosFoolCardPool`（`ChaosMode/ChaosCardPool.cs:71`）由 Harmony 前缀替换原生 `Fool.CardPool` / `Fool.StartingDeck`（`ChaosMode/Patches/FoolPoolPatches.cs:9`–`:21`）。同文件 `:23`–`:26` 之后还有 `UltimateChaosInitialArrowPatch`：非愚者角色没有箭槽，所以在 `PlayerCombatState` 构造时种一个槽（共享组件池要能被所有角色使用），战斗中不补发。
4. **战斗**：`ExecuteFoolOperation`（`ChaosFoolExecutor.cs:72`）分派 → `PowerCmd.Apply<AimPower/StretchPower/…>`、`ArrowCmd.GainArrowSlot`；条件子句走 `ExecuteImmediateConditionChildren`（同文件 `:47`），需要持续挂载的走 `ArmCompositePower`（同文件 `:64`）。
5. **触发边界**：见下节。
6. **存档 / 多人**：见第三节。
7. **卡面**：`FoolHoverTips`（`ChaosFoolPresentation.cs:12`）先把标签折成掩码 `Tags.Aggregate(0, (mask, tag) => mask | ChaosFoolMelodies.Bit(tag))`（`:26`），模板族命中 `F:ForEachMelody` / `F:OnMelodyGained` / `F:OnAllMelodies` / `F:CostPerMelody` / `F:ExtraHitsPerMelody` 时直接当 7（`:27`–`:28`），否则逐操作按位合并：`F:OnWahGained` → 1、`F:OnChoGained` → 2、`F:OnKiGained` → 4，其余走 `FoolMelodySubset.Mask(operation)`（`:30`–`:35`），最后按位输出 Wah / Cho / Ki 提示（`:36`–`:38`）。扎穿提示的模板集合在 v114 加了 `F:DislodgeAll`（`:19`–`:20`）。

## 二、卡钩子 vs 复合 Power：按「谁能感知事件」划边界

| 事件 | 归属 | 位置 |
|---|---|---|
| 卡自身位置相关（本牌在弃牌堆、本牌松脱、本牌一次性闸门） | **卡钩子** | `ChaosFoolCardHooks.cs:42`（`AfterArrowShot`）→ `FireFoolLifecycle:26`（`:45` 弃牌堆射箭、`:52` 本牌松脱箭矢） |
| 全局事件（箭矢扎穿 / 敌人死亡 / 旋律全局获得） | **复合 Power** | `ChaosFoolPowerHooks.cs`：`AfterArrowImpaled:44`、`AfterArrowDislodged:51`、`AfterDeath:59`、`FireFoolMelodyEvents:24` |

- executor 只做「模板 → 原生命令」的分派，**不持有生命周期状态**；状态放卡或 Power 上，否则读档必丢。
- 有次数上限的递归触发要显式建模：`ChaosAbilityTriggerLimiter.TryConsume`（`ChaosAbilityTriggerLimiter.cs:24`）按「时点纪元 + 单效果配额」限流，**每时点每效果上限 20**（`:17` `MaximumActivationsPerEffect = 20`、`:34` 超限返回 false），否则链式卡互拉会打不穿。
- 优先 **patch 原生返回值**而不是重写管线：瞄准倍率没有重写伤害计算，而是 postfix `AimPower.ModifyDamageAdditive`（`Patches/FoolAimModifierPatch.cs:9`–`:18`）—— 预览、嵌套攻击、实际命中天然对齐。

## 三、存档与多人

- 永久瞄准层数存 `[SavedProperty] ExtraAim`（`ChaosFoolCardState.cs:15`–`:16`），setter 里同步 `F:Aim` 的 `DynamicVars` 增量（`:19`–`:28`，`:22` 算 delta、`:24` 空定义或 delta 0 直接返回）—— 同一份数值既是显示值又是 `BaseValue`，用 setter 做 delta 同步，别在两处各存一份。战场实例和牌库版本是两份对象，`F:IncreaseAimRun` 会**两边都加**（`ChaosFoolExecutor.cs:324`–`:333`：写 `source.ExtraAim += amount`，若 `source.DeckVersion` 是另一个 `ChaosCardModel` 再写一次）。
- 导入原生实例时**不要用规范基值覆盖累计成长**：`AutoAnthonyNativeCardApi.CopyPermanentGrowth` 对 `ShowOff` 直接取 `showOff.IncreasedAim` 写进 `preview.ExtraAim`（`AutoAnthonyNativeCardApi.cs:200`–`:202`），`ExtraBlock` / `ExtraDamage` 则用「当前 − 规范基线」的增量（`:223`–`:233`）；升级 / 模板元数据与累计活状态分离。
- `F:TransformThisToSadness` 的「变成悲伤再回手」**不是免费回手**：它只在 `play.IsLastInSeries` 时挂一个 post-play 变换（`ChaosFoolExecutor.cs:205`–`:211` → `SetPostPlayTransformation` + `RequestPostPlayMove`），真正换牌发生在结算之后（`ChaosFoolCardState.cs:35`–`:48`，`Pile?.Type != PileType.Play` 就放弃）；它有自己的生命周期与费用口径（Sadness 的具体费用值在游戏程序集里，本仓库快照无法自证）。
- 一次性闸门状态同样 `[SavedProperty]`：`ConsumedFoolDeathTriggers` / `FoolFirstArrowDislodged` / `FoolAllMelodiesTriggered`（`ChaosFoolPowerHooks.cs:16`–`:22`）。**v114 起跨回合重置从 Power 钩子迁到了 `ChaosCompositePower`**：`FoolFirstArrowDislodged` / `FoolAllMelodiesTriggered` 在 `BeforeSideTurnStart` 清零（`ChaosCompositePower.cs:664`–`:674`，两条重置在 `:670`–`:671`），同一钩子还调 `ResetOwnerTurnCounters()`（`:688`–`:697`，清每回合攻击数 / 抽到状态 / 触发计数 / 一次性可用标志）。v113 里这段重置本来在 `ChaosFoolPowerHooks.BeforeSideTurnStart`，v114 把它删掉了（`git diff 705dd61..6518a31 -- ChaosMode/ChaosFoolPowerHooks.cs` 可见该段为删除）。
- 多人：走原生 `PlayerChoiceContext` + 命令，由权威端结算；和原生一致，别自己发网络消息。生成侧的铁律是**宿主只生成一次**、把整份有序定义表发给客户端，各端不各自再生成一套（`docs/stability-review.md:37`–`:40`，其中 `:38` 讲 detached pool definitions 经 lobby handshake 传递、只在创建 run 时发布）；客户端校验完整快照后直接安装已验证的定义，不再解析重编码（`:44`–`:46`）。槽位顺序与 `Slot` 就是 ModelDb 地址，不能重排（多人同步细节见 [multiplayer.md](../multiplayer/multiplayer.md)）。
- 冷快照水合要能**原样恢复**具名计数模板（两张「隐式单卡 Transform」的计数），否则 Continue 会判定需要重建整池 —— 判据是「Continue 期间零池生成」，比只比指纹更硬（`docs/game-v0.113-follow-up-audit.md:95`–`:97`）。完整存档从一份解码文档里同时读 options 与 cards，选择性恢复则先准备好替换定义再发布（`docs/stability-review.md:44`–`:46`）。

## 四、v114 的运行期变化

### 4.1 `ChaosNextCardsFreePower`：替代游戏删掉的原生 `FreeCardPower`

游戏 v114 删除了 `FreeCardPower`（`docs/game-v0.114-migration.md:10`–`:11`）。`ChaosMode/ChaosNextCardsFreePower.cs`（新文件，29 行）接管：

| 成员 | 内容 | 位置 |
|---|---|---|
| `AppliesTo(CardModel card)` | `card.Owner.Creature == Owner && card.Pile?.Type is PileType.Hand or PileType.Play` | `:14`–`:15` |
| `StackType` | `PowerStackType.Counter` | `:12` |
| `TryModifyEnergyCostInCombatLate(...)` | 命中即 `modifiedCost = 0`，否则原值返回 | `:17`–`:23` |
| `BeforeCardPlayed(CardPlay)` | 命中则 `PowerCmd.Decrement(this)` | `:25`–`:28` |

- 接在 `F:NextCardFree` 上：`ChaosFoolExecutor.cs:122`–`:128`，`:124` 施放 Power，`:126` 用 `Patches.ChaosPowerVisuals.Bind(free, card.Definition)` 把图标绑到来源卡（`ChaosMode/Patches/ChaosPowerVisualPatch.cs:19`–`:23`）。
- 与 v113 的区别：v113 直接施放游戏自带的 `FreeCardPower`（`git show 705dd61:ChaosMode/ChaosFoolExecutor.cs` 中旧 `:101`），零费语义由原生 Power 提供；v114 之后由本模组自己实现「只对手牌 / 出牌区生效、打一张扣一层」。

### 4.2 历史卡绑定（`HistoricalCardBinding`）

v114 新增运行历史 / 卡库预览里对**旧定义**的绑定：

| 成员 | 内容 | 位置 |
|---|---|---|
| `record HistoricalCardBinding(ChaosCardDefinition Definition, bool AncientFuel, bool NumericRandomMode)` | 一条历史卡快照 | `ChaosMode/Patches/RunHistoryCardPatches.cs:16` |
| `_history` 字段 | `private Patches.HistoricalCardBinding? _history;` | `ChaosCardModel.cs:62` |
| `Definition` | `=> _history?.Definition ?? ResolveDefinition();` | `ChaosCardModel.cs:97` |
| `IsHistoricalCard` | `=> _history is not null;` | `:99` |
| `UsesAncientFuel` | `_history?.AncientFuel ?? ChaosRunDefinitions.AncientFuelActive` | `:100` |
| `UsesNumericRandomValues` | `_history?.NumericRandomMode ?? ChaosRunDefinitions.UsesNumericRandomValues(Generated.Character)` | `:101`–`:102` |
| `BindHistoryDefinition(binding)` | 赋值入口 | `:104`–`:108` |

- 绑定点在 `CardModel.FromSerializable` 的 Prefix：从当前历史页快照取定义，连同 `snapshot.AncientFuel` / `snapshot.NumericRandomMode` 一起装进 `Pending`（`RunHistoryCardPatches.cs:119`–`:127`）。原因写在 `:114`–`:115` 注释里：原生加载在 `ToMutable` 之后才应用 saved properties、附魔与升级，所以必须在 clone 边界就给出历史定义，三者才会按同一张历史卡解释。
- **描述不再替换定位表**：`AddExtraArgsToDescription` 现在只有非历史卡才把运行时模板写进活动本地化表（`ChaosCardModel.cs:1015`–`:1027`，判断在 `:1017`；`:1021`–`:1022` 注释说明历史卡把模板挂在自己的 `LocString` 上，避免复用的槽位覆盖运行时卡的描述）。历史卡走 `HistoricalCardDescription` + 两个补丁：`CardModel.Description` 的 Postfix（`RunHistoryCardPatches.cs:143`–`:153`）与 `LocString.GetRawText` 的 Prefix（`:155`–`:162`）。
- 这套绑定的意义：**历史卡的定义来自快照，而不是当前的池定义**。池子定义一变（源卡数从 84 涨到 85、原生卡重做），旧存档里的历史卡仍然显示并按旧定义结算。

### 4.3 The Shot：旧公式物化

v114 里原生 `TheShot` 有了常规 Damage 变量、费用为 0、造成 20（25）伤害（`docs/game-v0.114-migration.md:12`–`:14`）。旧的 `F:CreateTheShot` 仍被解析，但改为把旧公式写到新原生 Damage 槽上：

```csharp
// ChaosFoolExecutor.cs:192-204
var upgraded = DerivativeIsUpgraded(card, index);
if (upgraded && shot.IsUpgradable) CardCmd.Upgrade(shot);
shot.DynamicVars.Damage.BaseValue = (amount + (upgraded ? 3 : 0)) * count;   // :201
```

不再调已被删除的 `BuffFromFlorescence`；`:197`–`:198` 的注释说明这是为了已保存的生成卡（它们持有旧的按计数缩放契约）。新的 `F:TransformHandToTheShot` 则走 `ChaosDerivativeResolver.CreateCombatCard(scope, owner, ModelDb.Card<TheShot>(), upgraded)`（`ChaosFoolExecutor.cs:157`–`:168`），选中手牌的条件是 `candidate.IsTransformable`（`:162`）。

### 4.4 冷恢复：生成与恢复共用同一套双语模板

`docs/stability-review.md:23`–`:25`：冷恢复探针发现某个生成的「手牌选择」操作**只在反序列化时**才取本地化元数据，于是「序列化卡契约」与「可见文本」可能不一致。修法是生成与恢复共用同一套双语模板，探针失败时记录第一个不同的槽位。这条教训的推广：**任何被序列化的卡面文本，其元数据必须在生成期和恢复期走同一条路径**，否则文本看起来一样、契约却不同（`docs/game-v0.114-migration.md:15`–`:16` 另提到六条退役的源操作仍被 run/history 快照解析接受，结构化定义继续供编译器使用 —— 源卡删除不等于已保存的生成卡变成未知）。

### 4.5 `ChaosStatPreview.Audit` 只在开发诊断编译下存在

`ChaosStatPreview`（静态类，`ChaosMode/ChaosCardModel.cs:1487`）里的 `Audit()` 整个方法包在 `#if AUTOANTHONY_DEVELOPMENT_DIAGNOSTICS`（`:1732`–`:1786`，方法体起于 `:1733`）里，由启动审计 `StartupDevelopmentAudit.Audit(GeneratedCharacter)`（`ChaosMode/Patches/StartupDevelopmentAudit.cs:1387`–`:1389`）调用。Release 包里既没有 `Audit()`，`StartupDevelopmentAudit.cs` 本身也被排除出编译（`ChaosMode/ChaosMode.csproj:19`–`:21`），符号只在 Debug 或 `AutoAnthonyDevelopmentDiagnostics=true` 时定义（`:16`–`:18`）。所以卡面数值预览（`ChaosStatPreview.Calculate`，`ChaosCardModel.cs:1659`）在 Release 仍然工作，但它的自检只在开发构建里跑。

## 五、为什么拆成 6 个 `ChaosFool*` 文件

它们都寄宿在既有 `partial class`（`ChaosCardModel` / `ChaosOperationExecutor` / `ChaosCompositePower`），所以按职责分文件：定义（`ChaosFoolCards.cs`）、状态（`ChaosFoolCardState.cs`）、钩子（`ChaosFoolCardHooks.cs` / `ChaosFoolPowerHooks.cs`）、执行（`ChaosFoolExecutor.cs`）、表现（`ChaosFoolPresentation.cs`）。

v114 之后还有第七个 Fool 相关文件 `ChaosMode/ChaosFoolMelodies.cs`（18 行，不是寄宿 partial，而是独立静态类）：旋律位运算与「这张牌是否匹配掩码」的单一出处（`Bit:10`、`Matches:12`、`HasMelody:14`）。执行器（`ChaosOperationExecutor.cs:3524`–`:3526`）、卡面（`ChaosFoolPresentation.cs:26`）都改用它，避免同一套位语义散落三处。

`ChaosFoolCards.cs:5`–`:100` 是 91 个只覆盖 `Slot` 的空壳 —— 给池子编址用，不承载逻辑（理由见 [cardgen-fool.md](cardgen-fool.md) 常见问题）。

## 六、坑与取舍

- **永久奖励是硬约束**：任何跨战斗收益必须 `Restricted` + 保留 `Exhaust`，禁止靠 recurring 祖先或计数乘子绕过，并且要校验**整条触发祖先链**（`docs/fool-integration-plan.md:70`–`:81`）。`F:IncreaseAimRun` 就是这个范式的样板：`flags` 里写着 `permanent_growth` + `api_restricted`（`ChaosCardGenerator/Data/fool_components.json`），估值 `amount × 12,000`（`FoolComponentDefinitions.cs:146`），并且只配一次性死亡门 —— Show Off = 1 费 Rare + Exhaust + 立即 Aim 5 + 永久 Aim +2 + `F:UntilNonMinionDies`（`one_shot` / `next_non_minion_enemy_death_this_turn`），估 0.10 命中率，`docs/fool-integration-plan.md:78`–`:79` 明确它「不许变成长期监听死亡的 Power」。旋律掩码不算可升级数值。
- **状态必须单独存**：`ExtraAim` 既是显示值又是 `F:Aim` 的 BaseValue，两边各存一份迟早不同步。
- **别让 executor 记状态**：它被所有卡共享，一旦存了「某张牌射过箭」这类事实，读档/多人就崩。
- **数量封顶写进限流器**：手写 `if (count < 20)` 会散落在各处；统一进 `ChaosAbilityTriggerLimiter` 才能保证「同效果同时点」语义。
- **历史卡不要改写共享定位表**：`AddExtraArgsToDescription` 的 `IsHistoricalCard` 判断就是这条的落地（`ChaosCardModel.cs:1017`）；历史卡的内容挂在它自己的 `LocString` 上，否则一个复用的槽位会把运行时卡的描述覆盖掉。
- **删掉的原生 API 要补等价物，而不是就地报错**：`FreeCardPower` 没了就自己写 `ChaosNextCardsFreePower`（保留 owner/pile 判断、零费修改、每张卡扣一层），`TheShot` 改了就把旧公式物化到新槽位。

## 可复用的通用经验（与 Fool 无关也成立）

1. 原卡拆成「语义组件 + 命名槽位」，数值走 RuntimeSpec，别做整卡代理；共享组件复用而非复制。
2. 关键词 / 标签必须是**显式元数据**，命名语法只负责展示；从牌名反解析行为迟早出错。
3. 生成期校验（可追加、锚点、消耗依赖）比运行时兜底便宜得多，而且错误能在自检里暴露。
4. 有次数上限的递归触发要显式建模「时点纪元 + 单效果配额」。
5. 新角色接入 = 池替换 + 起始牌组替换 + 枚举值**追加**（保证旧存档身份不漂移），三件事都要有回归。
6. 游戏删 API 时，先判断「语义能不能用现有原生拼接」，不能就写一个只保留必要契约的小 Power（像 `ChaosNextCardsFreePower` 那样只做 owner/pile 过滤 + 费用修改 + 递减）。
7. 存档兼容的第一原则是**按快照解释，而不是按当前配置解释**：`HistoricalCardBinding` 把定义、AncientFuel、数字随机模式一起冻结在历史卡上。
