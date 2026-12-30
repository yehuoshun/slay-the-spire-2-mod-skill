# 运行时执行层（归属 / 身份 / 成长 / 升级 / 历史卡）

> 来源：AutoAnthony 源码核对（`ChaosMode/ChaosCompositePower.cs`、`ChaosMode/ChaosOperationExecutor.cs`、`ChaosCardGenerator/ComponentAssemblyGenerator.cs`、`ChaosCardGenerator/OperationRuntimeSpec.cs`、`ChaosMode/ComponentRuntimeApi.cs`、`ChaosMode/ChaosCardModel.cs`、`ChaosMode/Patches/RunHistoryCardPatches.cs`，HEAD 6518a31 = 0.3.174，STS2 0.114.x；早期各节的行号在 v114 可能漂移，引用以本节标注的 v114 行号为准）。
> 这是「组件组装出来的卡真的在战斗里跑」的那一层：生成侧见 [cardgen-architecture.md](cardgen-architecture.md)，数值侧见 [cardgen-balance.md](cardgen-balance.md)，v113→v114 集成变更见 [cardgen-migration.md](cardgen-migration.md)。
> ⚠️ 定位红线同导航页：**生态参考 + 架构思想库，不是写普通卡的主路线**。

---

## 一、编译/估值入口的扩展点

内置 switch 不再垄断模板识别——**先问注册进来的组件包，再走内置映射**：

```csharp
// OperationRuntimeSpec.cs：编译入口最前面插一段
if (FoolComponentDefinitions.TryCompile(operation, out spec)) { failure = string.Empty; return true; }
spec = operation.Template switch { /* 内置模板 */ };
```

- 估值同理：`EffectBalanceModel` 里 `FoolComponentDefinitions.TryEstimate(atom.Template, spec, out v)` 排在 `ComponentValuationApi.TryEstimate` **之前**
- flag 不靠全局表，靠 spec 上的定向改写：派生引用由 `OperationRuntimeSpec.WithDerivativeReference(source, derivativeId)` 先摘掉 7 条互斥引用 flag（`shiv_reference`/`giant_rock_reference`/`soul_reference`/`fuel_reference`/`debris_reference`/`sovereign_blade_reference`/`compact_hand_token_reference`），再按 `derivativeId` 追加一条（`shiv`→`shiv_reference`、`joy`/`sadness`→`compact_hand_token_reference`，`OperationRuntimeSpec.cs:453` 起）。新增保留字 flag 必须先进 `IsIdentityNeutralFlag`（`:29` 起）——该名单只对 `ShapeSignature`/`XShapeSignature` 生效（`:114`–`:156`），`StableSignature` 是**逐条拼全部 flag 且含 BaseValue/Offset** 的严格签名（`:76`–`:105`）。`compact_hand_token_reference` 的下游用途是 `amount`/`count` 槽的压缩取样（`GenerationTuning.IsCompactHandTokenCount`，`GenerationTuning.cs:908`）
- 新增 opcode 只需一行 spec：`N:ReduceHandAttackCostUntilPlayed` → `("modify_cost","reduce_until_played","hand_cards")`；`CL:ForEachGoldThreshold` → `("template_modifier","gold_threshold")` + `RuntimeTriggerSpec("for_each_gold_threshold","immediate","threshold")`

> 教训：**扩展点要开在「数据路由」而不是「执行分支」**——组件包只负责把 opcode 编译成 RuntimeSpec，执行器仍然只认 RuntimeSpec。

## 二、多触发 Power 的操作归属（OwnsOperation）

一张卡的多条持久触发由一个 `ChaosCompositePower` 承载，而同一 slot/定义可能在场上存在两份战斗副本。做法：

- `[SavedProperty] ActivationRootIndex` 记「这个 Power 是从哪条 operation 激活的」
- `_ownedOperationMask` 沿 `triggerIndex` 父链求**最近的持久祖先**（`NearestPersistent`），首次使用构建、之后缓存；「持久」的判据是 `ChaosOperationExecutor.RequiresCompositePower(operation)`（`ChaosOperationExecutor.cs:4372`：`AbilityTrigger`，或 `AbilityRule` 且模板命中白名单），归属式本身是 `mask[i] = ActivationRootIndex >= 0 ? nearest == ActivationRootIndex : nearest < 0 || NearestPersistent(Parent(nearest)) < 0`（`ChaosCompositePower.cs:468`–`:488`）
- 描述渲染、触发判定、修正符应用、成长累加全部先 `OwnsOperation(index)` 过滤（连 `FindOperationIndex` 都带这个谓词，`ChaosCompositePower.cs:1405`）
- 延迟监听器只在父触发时才安装，但**保留原 operation 索引**——捕获值、升级增量、卡身份、多人/存档 payload 都指向同一份定义

> 教训：多条触发共用一个 Power 时，「这条触发属于谁」必须存成可序列化的索引；靠定义相等去推断，一定会在同款副本上串改。

## 三、运行时身份的硬规则（定义相等 ≠ 卡身份）

| | 旧做法 | 现在的做法 |
|---|---|---|
| 找「施加效果的那张牌」 | `Definition.Slot + RuntimeProfileId + EffectiveDefinitionPayload` 全等 | ①`TriggerSources` 弱表里的**精确实例**（且未离场）②唯一匹配的 `DeckVersion` 副本；否则 `null` |
| 效果改动目标 | 找不到就退回定义匹配 | 找不到就**放弃这次改动**（静默不发生也比改错牌好） |
| 卡来源绑定 | 每次重新推断 | `PowerCmd.Apply(choiceContext, power, card.Owner.Creature, 1m, card.Owner.Creature, parent?.SourceCombatCard ?? card)`，末位实参即施加这张牌的实例；`SourceCombatCard` 移除/转移后仍保留 |

> 教训：给「效果改动」准备一个运行时唯一句柄（实例引用 / 版本号 / 显式索引），没有就**不做**；`DeckVersion` 在多份候选时必须唯一。
> 战斗内生成的卡没有 DeckVersion——不能靠「定义完全相等」当身份。

## 四、可累积状态存「增量」，不存「当前值」

- 成长型伤害（Rolling Boulder）：`[SavedProperty] int[] RollingDamageGrowth` 存 `(index, bonus)` 交替对；旧绝对字段 `RollingDamage` 只作一次迁移（`EnsureLegacyRollingGrowth`）
- 描述渲染把 growth 临时加进 RuntimeSpec 的 damage 槽再 render（`EffectiveDescriptionOperations`），描述与执行共用同一份数
- 多人校验算 growth 数组；绝对兼容值不参与新存档语义
- 选择上下文：`CaptureCombatSelection(player)` 记 `(CombatState 引用, CurrentCombatId)`，每次 `await` 之后用 `CanContinueCombatSelection` 再判一次；战斗结束/换场就丢弃结果，**不要把空结果当「部分选择」补齐**

> 教训：任何会累积的状态（成长、层数、预算）存「基准 + 增量对」，读的时候投影；这样迁移、复制、多人校验都不会出现「两份真相」。

## 五、升级只能有一个入口

- 旧：执行期逐条 `ApplyUpgradeDelta`，还要为 schema 1-7 猜 `slotId`
- 新：唯一入口是 `ChaosOperationExecutor.EffectiveRuntimeSpec(card, operationIndex)`——已升级取 `CardUpgradeGenerator.GetUpgradedOperations(card.Generated)`，再 `RequireStructured(operations[operationIndex])`（`ChaosOperationExecutor.cs:4468` 的取值路径；`CardIdentityAndUpgradeGenerator.cs:14`）
- 描述、变量、执行三处同源，升级不再出现「描述加了、执行没加」
- 数值 cap 与负面升级取 `Math.Max(1 - negativeUpgradeDelta, randomized)` 式下限保护，避免 cap 把升级增量反向吃掉

## 六、组装器的「排他形状」要先决定再组装

稀有 Shoot 卡一度「组装不出来」：先选普通组件、再决定要不要加 Shoot 修饰符，结果多效果组装总是先占满预算。

```csharp
// 开组装前，按原生 稀有度×卡型×目标 的覆盖率抽一次要不要这个独占形状
var wantsShoot = shoot is not null && shell.Type == GeneratedCardType.Attack
    && shell.Target == TargetMode.SingleEnemy && eligibleShootShells > 0
    && _random.NextDouble() < Math.Min(1d,
        shootRecipes.Where(r => r.Atoms.Any(FoolComponentRules.IsShootModifier))
            .Sum(CharacterComponentCatalogs.NativeOccurrenceWeight) / (double)eligibleShootShells);
```

- 命中后只允许「1 个 Shoot 修饰 + 1 个未链接的选中敌人伤害操作（无额外效果/触发/修饰）」，由 `FoolComponentRules.HasValidShootAssembly` 校验
- 组装循环里第二个修饰符直接 `continue`

> 教训：**「必须有某类修饰符」的形状，要在组件选择之前决定，并且按原生覆盖率抽**；放到之后就是被概率挤掉。

## 七、v0.113 运行期契约（生成卡执行侧踩到的）

| 行为 | 旧（≤0.111） | 0.113 |
|---|---|---|
| 卡牌选择器 | `CardSelectCmd.Selector`（全局单例） | `RunManager.Instance.CardSelectorStack.GetSelector(player)`（**每玩家**） |
| 选择取消 | 无此概念 | owner 死亡 / 战斗结束时原生选择被**取消**：空结果 ≠ 部分选择 |
| 击杀 | `CreatureCmd.Kill(creature)` | `CreatureCmd.Kill(creature, card)` |
| 伤害 cap 钩子 | `ValueProp.Unpowered \| Move` 走 `ModifyDamage` | `ValueProp.Move` + 显式 `ModifyDamageHookType.Cap` |
| 战斗内洗牌 | `RunState.Rng.Shuffle` | `RunState.Rng.CombatCardSelection` |
| 动态关键词 | `CardCmd.ApplyKeyword`（永久写卡） | `PowerModel.TryModifyKeywordsInCombat(card, keywords)`：Power 在则生效、移除即失效 |
| 打出后移动 | 直接 `CardPileCmd.Add` | `card.RequestPostPlayMove(destination)` |
| 旋律 / 箭矢 | — | `CardTag.Wah/Cho/Ki`、`MelodyCmd.MelodiesThisTurn/PlayedWah/Cho/KiThisTurn`、`ArrowCmd.ShootArrowAtTarget/CreatureIsImpaledByArrow/PlayerHasAnyArrows` |

> 通用迁移流程与其它 0.113 断点（动画器、伤害钩子 6 参、`FromCard` 必带 `cardPlay` 等）见 [setup/game-version-migration.md](../setup/game-version-migration.md)。

## 八、v0.114 运行期契约（0.3.174）

### 8.1 运行时 API v2（`ComponentRuntimeApi`）

| 项 | 0.113（API v1） | 0.114（API v2） | 依据 |
|---|---|---|---|
| 版本号 | `ApiVersion = 1` | `ApiVersion = 2` | `ChaosMode/ComponentRuntimeApi.cs:104`；`COMPONENT_API.md:3` |
| 冻结时机 | 第一条生成卡操作执行时冻结 | **操作首次到达扩展 dispatcher** 时冻结（不是第一次生成卡操作，也不是注册时） | `ComponentRuntimeApi.cs:106`–`:108`；`ChaosMode/ComponentRouteRegistry.cs:85`–`:99`（`Resolve` 先 `Freeze`，`lock (_sync) _frozen = true`）；`COMPONENT_API.md:433`–`:436` |
| 注册表 | 每个 API 自己维护 `Dictionary` + 锁 | 抽成 `ComponentRouteRegistry<T>`（122 行），包注册与路由注册共用；注册失败不改状态（可重试） | `ComponentRouteRegistry.cs:40`–`:70`（先整批校验再发布） |
| 启动检查 | `HasRoute` / `RegisteredRoutes` / `RegistrationsFrozen` | 再加 `RegisteredPackages`（只读包 id 列表） | `ComponentRuntimeApi.cs:108`–`:109`；`COMPONENT_API.md:438`–`:439` |
| 路由优先级 | 精确 opcode+variant 优先于空 variant 的 opcode 宽路由 | 不变 | `ComponentRouteRegistry.cs:91`–`:93` |

### 8.2 `ComponentRuntimeContext` 的新增语义

- `Card` 改为背后字段 `_card`（`ChaosCardModel`），`CardSlots` 懒加载成只读字典（`ComponentRuntimeApi.cs:19`–`:37`）。
- `TryGetValue(slotId, out value)`：按命名槽读取**当前**数值（含升级、live 值或捕获的 X），槽不存在返回 `false`；主 payoff 仍用 `Amount`（`ComponentRuntimeApi.cs:56`–`:60`；`COMPONENT_API.md:449`–`:450`）。实现在 `ChaosOperationExecutor.TryGetRuntimeSpecValue`（`ChaosOperationExecutor.cs:4471`）：先按槽 id 找 RuntimeSpec，若该槽是该 operation 的 live `DynamicVar`，取卡实例上的升级值，否则回退结构化值。
- `ReplaceDrawnCards(cards)`：语义从「清空并追加」改为**整体替换** `_state.LastDrawnCards = cards.ToArray()`，记录本操作实际抽到的牌，供同一回合后续子句使用（`ComponentRuntimeApi.cs:65`–`:69`；`COMPONENT_API.md:451`）。

### 8.3 Append / Patch 相关的新补丁文件

| 文件 | 作用 | 关键点 |
|---|---|---|
| `ChaosMode/Patches/RunHistoryCardPatches.cs`（164 行） | 历史界面按卡绑定**历史定义**，不再安装旧卡池、不再改共享本地化表 | `HistoricalCardBinding` record（`:16`，含定义 / AncientFuel / NumericRandomMode）；`NDeckHistory` 页快照用 `ConditionalWeakTable`（`:18`–`:40`）；`CardModel.FromSerializable` 的 `Prefix`/`Finalizer` 在 clone 边界挂绑定（`:116`–`:130`），让保存的属性、附魔、升级都按同一张历史卡解释；`SaveUtil.CardOrDeprecated` 对无定义槽给占位卡（`:102`–`:114`）；`CardModel.Description` 的 Postfix 换成 `HistoricalCardDescription`，`LocString.GetRawText` 的 Prefix 再拦一次文本（`:133`–`:164`） |
| `ChaosMode/Patches/HandSelectionTeardownPatch.cs`（23 行） | 原生 `NPlayerHand._ExitTree` 移除手牌时会**同步**完成挂起的选择，导致 `SelectCards` 在还在树内时重排子节点 | Prefix 把 `____selectionCompletionSource` 摘走，用 `Callable.From(...).CallDeferred()` 延后 `TrySetResult(Array.Empty<CardModel>())`（`:8`–`:21`）；只在 mod 启用或 run 活跃时生效 |
| `ChaosMode/Patches/BalanceAdjustmentRewardPatch.cs` | 在原生掷奖励前插检查点，奖励生成后插入固定金币 | 见 [cardgen-migration.md](cardgen-migration.md) §6.5 |
| `ChaosMode/Patches/StartupDevelopmentAudit.cs`（1579 行） | 开发期启动审计 | Release 不编译；`AUTOANTHONY_STARTUP_AUDIT=1` 才跑（`:41`、`:65`） |

旧的 `ChaosRunHistoryContext`（`RunAndPoolPatches.cs` 里安装旧池、恢复旧定义的那套）已删除，历史浏览改为「每页快照 + clone 边界绑定」。卡已经物化的，导航后仍然有效；子菜单关闭时才释放快照（`docs/stability-review.md:78`–`:85`）。

### 8.4 `ChaosCardModel` 的历史卡绑定

- `private Patches.HistoricalCardBinding? _history`（`ChaosMode/ChaosCardModel.cs:62`）；`BindHistoryDefinition` 在 `AssertMutable()` 后写入（`:104`–`:107`），目前由 `ChaosMode/Patches/GeneratedCardInitialStarCostPatch.cs:14` 调用。
- `Definition => _history?.Definition ?? ResolveDefinition()`（`:97`）：历史卡优先用快照里的定义，否则按 profile/slot 现解析。`IsHistoricalCard => _history is not null`（`:99`）。
- `UsesAncientFuel => _history?.AncientFuel ?? ChaosRunDefinitions.AncientFuelActive`（`:100`）；`UsesNumericRandomValues => _history?.NumericRandomMode ?? ChaosRunDefinitions.UsesNumericRandomValues(Generated.Character)`（`:101`–`:102`）。这样历史卡用**它当年的**选项，而不是当前菜单设置：Fuel 的悬停提示与描述（`:766`、`:869`、`:879`、`:2293`）、Ancient Fuel 的独立描述缓存（`:2349`）都按它分流。
- `ApplyCapturedDefinitionSnapshot(GeneratedCard definition, string payload)`（`:465`）：Composite Power 在赋值/恢复时已经解码并校验过 payload，这里直接接收快照，跳过 `CardTinkeringApi.SerializeCard`；旧的 `ApplyCapturedDefinition` 则先 `OperationRuntimeSpecCompiler.Attach` 再转调（`:457`–`:461`）。调用方：`ChaosOperationExecutor.cs:311`。
- `AddExtraArgsToDescription` 对历史卡**不再替换定位表**（`:1015`–`:1022`）：历史卡的模板挂在自己的 `LocString` 上，避免复用的槽位覆盖运行时卡的描述；运行时卡仍把生成模板写进 `cards` 表。
- 立绘投影缓存：`EffectivePortraitDefinition` 用 `PortraitProjection(Source, Effective)` 记录上一次的源定义、生成定义、路径与来源/变体 id，命中就返回同一对象（`:63`、`:724`–`:738`）。实测 warm source lookup 48→0 字节、编辑投影 112→0 字节/次（只测分配，不测帧率；`docs/stability-review.md:105`–`:108`）。

### 8.5 开发诊断编译开关

- `ChaosMode/ChaosMode.csproj:16`–`:17`：`Configuration == Debug` 或 `-p:AutoAnthonyDevelopmentDiagnostics=true` 时定义 `AUTOANTHONY_DEVELOPMENT_DIAGNOSTICS`；`:19` 起对非诊断构建排除相关文件/引用。
- 代码里用 `#if AUTOANTHONY_DEVELOPMENT_DIAGNOSTICS` 包住纯诊断逻辑（例：`ChaosCardModel.cs` 的 `ChaosStatPreview.Audit()`，`:1732` 起；`RunHistoryCardPatches.cs` 的计时日志）。
- 普通 Release 包不输出这些日志；`AUTOANTHONY_STARTUP_AUDIT` / `AUTOANTHONY_VERBOSE_RUNTIME` / `AUTOANTHONY_PERF_TRACE` 只在开发构建里选择对应的探针（`docs/stability-review.md:99`–`:101`）。
- 同理，Release 省略启动审计、嵌套动作看门狗、战斗计时补丁与三个只写日志的 Darv/Orobas/Ancient UI 钩子（`docs/stability-review.md:93`–`:96`）。

### 8.6 其它 v114 断点

- 下 N 张牌 0 费用 `ChaosNextCardsFreePower` 取代被移除的原生 `FreeCardPower`；The Shot 的旧计数公式在运行时物化到新的 `Damage` 槽（`ChaosMode/ChaosFoolExecutor.cs:122`–`:128`、`:192`–`:204`）——详见 [cardgen-migration.md](cardgen-migration.md) §6.1。
- 旋律条件统一走 `ChaosFoolMelodies.HasMelody(player, mask)`（`ChaosMode/ChaosFoolMelodies.cs:14`–`:17`），不再逐个写 `MelodyCmd.PlayedWahThisTurn` / `PlayedChoThisTurn` / `PlayedKiThisTurn` 的分支。
- Shoot 标签只由 `grants_shoot_tag` 的操作授予（`ChaosCardGenerator/GeneratedCardTagPolicy.cs:29`–`:42`）。

## 九、v0.115 运行期契约（0.3.190 / HEAD 644a81f）

> 本节是 v0.115 增量；上面的 v0.113/v0.114 章节保留为历史迁移记录，不把旧断点改写成当前 API。

- `ChaosCardRegistry.Count` 在当前版本是**属性**，不能再把它当作普通卡池数量常量；需要卡池计数时走 `TypesFor(pool).Count`、`ChaosRunDefinitions.CountFor(pool)`，需要按槽查定义时优先 `TryGetGeneratedCardSlot`。
- 角色池末尾两个槽位属于多人专用内容，不能混入普通战斗生成审计；`MultiplayerConstraint` 描述大厅/多人约束，`CanBeGeneratedInCombat` 描述战斗内生成资格，两者必须分别判断。Healing Osty 仍属于可在战斗中生成的内容。
- selector operation 继续按 append-only 规则保存：新增操作只能追加，必须保留 `definition.Operations` 的完整结构与来源组件索引，不能只保存本地化文本或重排旧操作。
- Fool 运行期移除了旧的 `FoolAllMelodiesTriggered` 一次性闸门；同一回合清空并重新获得旋律可以完成多次，嵌套打出也要按事件边界结算。旧回合与新回合的 replay 到期、消耗必须分开记账。
- Lullaby 不会因为回合后才获得的旋律而追溯触发；Harmonic Shield 的格挡按每个事件计算。`F:NextShotVulnerable`、`F:NextShotKills`、`F:OnArrowDislodged` 需要保持结构化 trigger/condition，而不是靠描述文本推断。
