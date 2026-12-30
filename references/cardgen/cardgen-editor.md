# 卡牌编辑器 API（CardTinkering / 身份编辑 / freeform 工厂）

> 源码核对（CardTinkeringApi v6 / AutoAnthonyEditorApi v2 / AutoAnthonyFreeformCardApi v2 / ExternalComponentCharacterApi v4 / AutoAnthonySettingsApi v5 / AutoAnthonyBalanceAdjustmentApi v1），当前复核到 v0.3.190（HEAD 644a81f，STS2 v0.115；v0.3.174 / HEAD 6518a31 保留为历史基线）。编辑器生态的完整模式：**本地化无关、预算校验先行、结构化序列化、创建路径按作用域分工**。

---

## 一、定位

- `CardTinkeringApi`（`CardTinkeringApi.cs:92` 为 v6）：本地化无关的卡牌编辑集成面——序列化完整结构化卡 payload、评估整卡预算、校验替换操作列表、重建描述/升级，**全程不解析渲染文本**
- 配套衍生 mod CardTinkering：从战斗外（含奖励页）卡组页面进入工匠台，可编辑全部常规原版牌，不替换原版池、不转换未修改牌
- 数值货币：`100` 单位 = 1 点普通单目标伤害（与生成器同一货币）
- 0.3.165 → 0.3.174 之间 `ChaosCardGenerator/CardTinkeringApi.cs` **没有 diff**，下节的签名与行号在两个版本都成立

## 二、核心 API 签名

```csharp
// —— 序列化（结构化 payload，不解析渲染文本）——
CardTinkeringApi.SerializeCard(GeneratedCard card) → string        // :107 存 RuntimeSpec+命名本地化+升级槽身份
CardTinkeringApi.DeserializeCard(string payload) → GeneratedCard    // :117 编辑器自己的持久化 / 多人 payload

// —— 枚举原型（profile = 已解析的组件生成 profile，含外部注册）——
CardTinkeringApi.GetComponentPrototypes()                                            // :152 全部内置
CardTinkeringApi.GetComponentPrototypes(ComponentProfileRequest request)             // :180 指定 profile
CardTinkeringApi.GetComponentPrototypes(string profileId, bool unlockComponentRoles = false) // :199
CardTinkeringApi.GetKeywordPrototypes(ComponentProfileRequest request)               // :207 基础/增/删关键词权限
CardTinkeringApi.GetKeywordPrototypes(string profileId, bool unlockComponentRoles = false)  // :226

// —— 改数值槽 ——
CardTinkeringApi.GetEditableValues(GeneratorOperation operation) → IReadOnlyList<CardTinkeringEditableValue>  // :234
CardTinkeringApi.TrySetEditableValue(GeneratorOperation operation, string slotId, int value,
                                     out GeneratorOperation updated) → bool          // :246 改完自动重渲染中英双语描述

// —— 分析 / 判定 ——
CardTinkeringApi.Analyze(GeneratedCard card, CardTinkeringEvaluationOptions? options = null)          // :283
CardTinkeringApi.AnalyzeAtX(GeneratedCard card, int resolvedX, bool balancedValues = true)          // :329 内部转成 Analyze(card, new CardTinkeringEvaluationOptions(balancedValues, Math.Max(0, resolvedX)))
CardTinkeringApi.AnalyzeStandaloneComponent(GeneratorOperation operation,
                                            GeneratedRarity rarity = GeneratedRarity.Common)          // :333 单组件裸值
CardTinkeringApi.IsVariableX(GeneratedCard card) → bool                                              // :341
CardTinkeringApi.GetEffectiveCost(GeneratedCard card, int? resolvedX = null) → double                // :347
CardTinkeringApi.GetKeywordValue(CardTag tag) → double                                               // :356

// —— 校验 / 重建（顺序不可换）——
CardTinkeringApi.Validate(GeneratedCard shell, IReadOnlyList<GeneratorOperation> operations,
                          CardTinkeringValidationOptions? options = null) → CardTinkeringValidationResult  // :359
CardTinkeringApi.Rebuild(GeneratedCard shell, IReadOnlyList<GeneratorOperation> operations,
                         IReadOnlyList<CardUpgradeEffect>? operationUpgrades = null) → GeneratedCard       // :449
```

**流程铁律**：`Validate` 通过才 `Rebuild`（`Rebuild` 内部自己再 `Validate` 一次，失败抛）。失败结果是用户可见的非法组合，不是该安装的运行时操作。
**`Analyze` 的 X 前置**：`options.ResolvedX` 只允许给 Energy-X / Star-X 卡，其它卡传了直接抛 `ArgumentException`（`:289-291`）；实际值取 `Math.Max(0, value)`（`:293`），`GetEffectiveCost` 对非 X 卡传 `resolvedX` 也抛（`:351-352`）。
**具名实参的大小写**：`GeneratedCard` 这类 record 的位置参数在 DLL 元数据里是 PascalCase（`Cost:` / `Type:` / `Operations:`），而普通类/结构的构造参数是 camelCase（`unlockComponentRoles:`）。写错大小写编译期直接 `CS1739`「最佳重载没有名为 … 的参数」——这是最容易被反射 dump 误导的一处。
**源码快照 ≠ 已发布包**：`CardTinkeringValidationResult.Valid`（`:49` 静态只读「校验通过」结果）在源码 HEAD 有，但曾不在 shipped 包里；反射 dump 与编译验证都查不到时，以已装 DLL 为准，别照源码写。

## 三、预算评估（编辑器要精确不等式用它）

- `EvaluateBudget(...)`：正值 + 线性负面补偿 + 乘法负面容量 + 净值 + 普通 shell 上限
- `EvaluateComponent(...)`：**刻意无上下文**——移动组件不继承旧触发器的折扣
- 平衡调整监听：`AutoAnthonyBalanceAdjustmentApi` v1（`AutoAnthonyBalanceAdjustmentApi.cs:10-12`）注册定义变更回调，池级调整跳过独立编辑的单卡定义

## 四、单卡身份编辑（AutoAnthonyEditorApi v2）

> 重命名一张生成卡 / 换卡图**唯一**受支持路径；`ApplyTinkeredDefinition` 直连路径拒绝改名、不读卡图覆写。

```csharp
AutoAnthonyEditorIdentity identity =
    AutoAnthonyEditorApi.RerollEditorIdentity(card.Generated, seed);   // 确定性、无副作用
GeneratedCard rebuilt = CardTinkeringApi.Rebuild(card.Generated, proposedOperations);
AutoAnthonyEditorApi.ApplyEditorDefinition(card, rebuilt, identity);
```

- `RerollEditorIdentity` 复用生产组件相关性、费用/类型/颜色匹配、同角色名字部件、Strike/Form 后缀规则、随机卡图设置
- `ApplyEditorDefinition` 以 `identity.Name` 为权威，但**拒绝**改：费用、星费、类型、目标、稀有度、角色、标签、shell 拥有的升级行为
- 编辑后定义 + 卡图源/变体存卡实例；缺装饰 provider 的机器渲染稳定原生 fallback
- 外部角色：`IExternalEditorIdentityProvider` + ProfileId 重载；编辑能力**独立于生成能力**注册（`AutoAnthonyEditorApi.RegisterExternalCapabilities`），消费者先查 `Supports`；API 版本 `AutoAnthonyEditorApi.cs:44` 仍为 2

## 五、freeform 卡牌工厂（AutoAnthonyFreeformCardApi v2）

`AutoAnthonyFreeformCardApi`（`ApiVersion = 2`，`AutoAnthonyFreeformCardApi.cs:12`）给配套编辑器提供「直接把一份完整 `GeneratedCard` 变成卡实例」的入口。三件事按**作用域**分工，别混用：

| 工厂 | 作用域 | 注册进 run/combat？ | 用途 |
|---|---|---|---|
| `CreatePreview`（`:36-46`） | 纯展示 | **否** | UI 预览：有 owner 供渲染，但不注册进任何卡牌作用域 |
| `CreateForDeck`（`:14-24`） | 原生 run 作用域 | 是（`owner.RunState`） | 物化后交给玩家的卡 |
| `CreateForCombat`（`:26-34`） | 原生 combat 作用域 | 是（`owner.Creature.CombatState`，不在战斗直接抛） | 战斗中创建的卡 |

- **0.3.165 的语义是错的起点**：旧版 `CreatePreview` 只是转调 `CreateForDeck`，预览卡真的进了 run 注册表。0.3.174 起三者共用一个 `Create(...)`（`:59-70`），由私有枚举 `Destination { Preview, Deck, Combat }`（`:51`）决定 `run` / `combat` 传谁，Preview 两个都传 null。
- **profileId 重载要求非空**：带 profile 的重载统一经 `RequireProfileId`（`:53-57`）调用 `ArgumentException.ThrowIfNullOrWhiteSpace(profileId)`；空串与纯空白都拒绝。
- **宿主解析**（`ResolveHost`，`:72-95`）：给了 profile 就先查已注册的 profile 请求，角色不匹配抛；内置 profile 走 `ChaosCardRegistry.Canonical`，外部 profile 需要 `FreeformCardCreation` 编辑能力并取 `ExternalComponentCharacterApi.GetCanonicalCardHost(profileId)`（`:82-86`）。没给 profile 时验证角色在受支持池内且有运行时宿主（`:89-92`）。
- **统一的物化器**：`ChaosCardMaterializer.Create`（`ChaosCardMaterializer.cs:11-37`）克隆成可变实例，按原生创建顺序 `combat.AddCard` / `run.AddCard`（都没有就只设 `Owner`），再 `AfterCreated()`，最后才套 freeform 定义与立绘（`:22-27`）。任何一步失败都会把「还没进牌的卡」释放掉（战斗里 `ReleaseUnplacedCombatCard`，`run` 里 `run.RemoveCard`，`:30-36`）再重抛，不留孤儿卡。`ChaosCardModel.ApplyFreeformDefinition`（`ChaosCardModel.cs:418`）与 `FreeformPortraitPath`（`:185-191`）是它的落点。
- 校验入口 `Validate(GeneratedCard)`（`:48-49`）直接复用 `CardTinkeringApi.Validate`，编辑器和工厂用同一套规则。

## 六、外部角色运行时宿主（ExternalComponentCharacterApi v4）

- `ApiVersion = 4`（`ExternalComponentCharacterApi.cs:53`）。注册时捕获每个槽位的卡牌类型与原生 `ModelId`，存进私有 `RuntimeHost(Registration, SlotIds, SlotsById)`（`:54-57、:130`）。
- **槽间原生卡 ID 必须互不相同**：`slotsById.TryAdd(id, slot)` 失败即抛「reuses native card ID」（`:124-126`）。
- 运行/池回调保持实时（`:26` 注释）：注册只固定槽类型，不固化当时的池内容。
- 对外查询：`TryGetProfileId`（`:156`）与 `TryGetActiveProfile` 等按 profile 找宿主，`RegisteredRuntimeHosts` 是只读快照（`:146-151`）。

## 七、原生卡拆解（只读目录 + 可编辑水合）

- `NativeCardDecompositionApi`（只读，Card Tinkering 工具用）：v114 目录为 **660 条非多人参考记录（652 个原生类）/ 7 个原生关键词**（`COMPONENT_API.md:57-58`；`ChaosCardGenerator/NativeReferenceCatalog.cs:69` 断言 660）。组件契约数：**v0.114 初版（0.3.170，bf5976f）为 515，0.3.174 起为 514**（`NativeReferenceCatalog.cs:103` 断言 514；`COMPONENT_API.md:58` 与 `docs/game-v0.114-migration.md:34` 的 515 是 0.3.170 时点口径）。两提交间移除 7 条、新增 6 条（净 −1）：`melody_cho_or_ki` / `melody_wah_or_cho` 合并为两条 `melody_subset`，`damagepermelodycard` → `damageperchokicard`，`dislodgeall` 删除，`ki_verse` / `quietus` / `costifwahki` 是同义条目换哈希后缀。全部 `ReferenceOnly=true`、`GenerationEligible=false`（`NativeCardDecompositionApi.cs:108-109、:499-503`）。
- `FindByNativeId` 返回 ModelId 全部变体；`Resolve` 歧义时需显式模板绑定（`COMPONENT_API.md:64`）
- `TryCreateBaseDefinition` 物化 **567 张**已审角色/无色 recipe（`NativeReferenceCatalog.cs:108`；`COMPONENT_API.md:65-66`），可执行结构化操作；`TryCreateDefinition` 含精确原生升级动作（repeat/打出添加/全选/升级前打出）
- **93 个**生命周期敏感引用扩展保持结构化但**不可执行**（等专用适配器；`NativeReferenceCatalog.cs:110`、`COMPONENT_API.md:68`）
- v113 的投影用原生 **`HitCount` / `CalculatedHits`** 身份，别拿数字字面量（伤害 × 次数）去匹配卡；`UpgradeDelta = 0` 是合法升级（纯关键词升级，如 Speedster 3 点伤害只升 Innate）
- 编辑产物经 `FoolMelodyNames.ApplyNameTags` 归一：旋律标签（`Wah`/`Cho`/`Ki`）是**结构化 `CardTag`**，不从牌名解析，复制身份时要一并复制 `MelodyTags`（见 [cardgen-fool.md](cardgen-fool.md)）
- 游戏侧 `AutoAnthonyNativeCardApi.TryResolve(CardModel, ...)`（API v3，`AutoAnthonyNativeCardApi.cs:28`）处理原生 ModelId + Mad Science 的 saved type/rider 状态；preview **无副作用**；**不得为了检视而替换原版卡**——只有用户确认的编辑才物化 freeform `ChaosCardModel`，未触碰的原版卡与池保持不变

## 八、设置 API（v5/v2）

- `AutoAnthonySettingsApi` v5：一个不可变快照暴露全部用户设置（含可选平衡调整规则、独立 `AddGeneratedCards` 池开关、即时 `DecomposeOriginalCards` 展示开关——后者保持原生执行、仅用结构化目录投影未触碰原版卡描述）
- `ComponentRunSettingsApi` v2：池开关与主 `Enabled` 分离（关随机池插入 ≠ 关组件执行/原生卡编辑）；不暴露 mutation，生效的 run/房主权威多人设置归它管
- 设置文件只解析一次并保留历史别名：大小写不敏感匹配旧键、同一文件里先出现者优先（`ChaosModSettings.cs:433-447`），写盘走 `AtomicTextFile.Write`（`:390`）

## 九、编辑流程速查

1. 取原型：`GetComponentPrototypes` / `GetKeywordPrototypes`（按 profile）
2. 拼操作并改数值：`GetEditableValues` → `TrySetEditableValue`
3. 预判：`Analyze` / `AnalyzeAtX` / `GetEffectiveCost`
4. 校验：`Validate`（必须通过）
5. 重建：`Rebuild`
6. 落地：身份编辑走 `RerollEditorIdentity` + `ApplyEditorDefinition`；完整 freeform 定义走 `CreateForDeck` / `CreateForCombat`（预览只用 `CreatePreview`）

## 八、v0.115 编辑器与设置边界

- v0.115 继续要求编辑产物保存完整 `RuntimeSpec`、值槽、升级槽身份和 operation 顺序；selector operation 只能追加，不能以本地化文本替代结构化定义。
- `AutoAnthonySettingsApi.Current` 表示本地 ModStorage 偏好；多人宿主选项走 `ComponentRunSettingsApi.TryResolveMultiplayer(modifiers, out var settings)`。返回 `false` 时表示没有可用 carrier，应继续使用本地设置，而不是把失败当成空快照发布。
- 30 张重做 native card 仍要保持旧定义/旧存档可解释；编辑器重建描述时要优先使用结构化定义和历史绑定，不能按当前池重新推断旧卡。
