# 组件化卡牌架构与设计原则

> AutoAnthony 0.3.147 起的精读笔记（COMPONENT_API.md + 源码核对），当前复核到 v0.3.190（HEAD 644a81f，STS2 v0.115）；v0.3.174（HEAD 6518a31）的历史结论保留。这套架构的价值不在 API 本身，而在**把「卡牌语义」从「文本/代码」里彻底解放出来**的设计决策。

---

## 一、分层模型（组件 → 操作 → 运行时规格）

```text
ComponentAtom（创作期原子）
  ├─ Template      — ASCII 语义 ID（如 "N:B" 加 Block、"T:Poison" 上毒），非本地化文本
  ├─ Scope         — 目标/触发/修正角色，组装合法性用
  ├─ ChineseText   — 中文投影（创作辅助/旧存档迁移，永不当执行源）
  ├─ LocalizedText — 中英模板，占位符命名 RuntimeSpec 数值槽（[[damage]]/[[hits]]/[[amount:cardinal]]）
  ├─ RequiresSingleTarget / CardReference — 目标约束
  ├─ RuntimeSpec   — 权威执行规格（opcode/variant/target/zones/flags/命名数值槽/条件/触发）
  ├─ Category      — 编辑器分类（可选，默认从 RuntimeSpec 推导）
  └─ Multiplicity  — 出现作用域
        ↓ 组装
GeneratorOperation（生成后的操作，含数值实例）
        ↓ 编译/校验
OperationRuntimeSpec（版本化运行时规格，快照/多人传输的权威载体）
```

**核心规则：执行永远走 RuntimeSpec，绝不 recompile 本地化句子。** 游戏侧 `OperationRuntimeSpecCompiler.RequireStructured` 强制结构化（调用点如 `ChaosCardGenerator/CardTinkeringApi.cs:112`、`CardTinkering/TinkeringState.cs:404`）；`CompileLegacy` 只用于旧存档水合/启动探测（如 `ChaosCardGenerator/GenerationTuning.cs:1673` 起的旧内置定义）。

## 二、OperationRuntimeSpec 要点（源码核对）

- `sealed record OperationRuntimeSpec`，`CurrentSchemaVersion = 1`（`OperationRuntimeSpec.cs:26`），带 `Validate()`
- **签名缓存**：`StableSignature()` / `RoutingSignature()`（`BuildRoutingSignature` 的七段 join：`opcode|variant|target|sourceZone|destinationZone|cardFilter|flags(排序后逗号拼接)`，`OperationRuntimeSpec.cs:173-176`）/ `ShapeSignature()` / `XShapeSignature()`（`OperationRuntimeSpec.cs:76、:107、:114、:142`）——用签名做组件等价共享（SchemaKey）和迁移判断
- 数值槽：`RuntimeValueSlot(string Id, int BaseValue, string Source="fixed", int Offset=0, bool Upgradable=true, bool Explicit=true)`（`OperationRuntimeSpec.cs:192-193`）；X 系数不在槽里，而在本地化模板的 `:scaled_x` 格式里——`OperationLocalizedText.ScaledSummonX` 用 `[[amount:scaled_x]]`（`OperationLocalizedText.cs:23`），渲染时读 `hits` 槽：Source 为 `fixed` 就系数×数值，否则拼成 `3X+6` 形式（`OperationLocalizedText.cs:238-241`）
- 条件/触发：`RuntimeConditionSpec(string Kind, string Subject="none", string? ValueSlot=null)`、`RuntimeTriggerSpec(string Kind, string Lifetime, string? ThresholdSlot=null, string? DurationSlot=null)`（`OperationRuntimeSpec.cs:202、:212`）；`DurationSlot` 必须能在 `Values` 里有同名槽，否则 `Validate()` 失败（`OperationRuntimeSpec.cs:72-73`）
- **升级走结构化**：`CardUpgradeEffect(CardUpgradeKind Kind, int? OperationIndex = null, int? Delta = null, string? ValueSlotId = null, string? KeywordId = null)`（`RandomCardGenerator.cs:206-213`），新快照不写双语标签；`AddedKeywords` 等旧数组仅作 v2/schema 5-9 迁移输入，schema 10 以结构效果为权威（投影时 union 两者）

## 三、ComponentSemanticFlags（语义标记，组装器跨切面规则）

| Flag | 对组装器的含义 |
|---|---|
| `Beneficial` | 可满足卡的正面收益需求（注册了非负估值也隐含此标记） |
| `Negative` | 负面效果，参与补偿管线 |
| `Restricted` | 必须是 Power 上的效果；非 Power 上强制 Exhaust |
| `EnemyDamage` | 敌方伤害，可使无门槛非 Power 卡归类为 Attack |
| `PowerFoundation` | 足以支撑一张 Power 卡的持久状态 |
| `ScalableReward` | 数值可随整卡预算缩放 |
| `SelfCardMovement` | 移动/重放生成卡自身，Power 上拒绝 |

> 源码里的真实值是 ASCII 字符串（`ChaosCardGenerator/ComponentApi.cs:9-15`）：`api_beneficial` / `api_negative` / `api_restricted` / `api_enemy_damage` / `api_power_foundation` / `api_scalable_reward` / `api_self_card_movement`。外部组件包要参与组装合法性，就在 `RuntimeSpec.Flags` 里带这些字符串，别写 C# 枚举名。
>
> ⚠️ 只用于跨切面合法性事实；目标/区域/数值/条件/触发放 RuntimeSpec 专属字段；执行与估值走注册路由。外部 Template 名**永不**被检查来推断玩法。

## 四、组件共享与归属

- 归属属于**原生出现（source occurrence）**，不属于执行副本：每个原版卡上的操作有角色前缀 SemanticId（`ironclad/anger/0`）
- 等价共享按 SchemaKey：相同结构化模式共享一条执行路由，但各自保留 `AtomCounts` 频率/数值证据
- 字符前缀旧别名只在**水合旧快照**时接受；新 recipe 出现即被构建期不变量拒绝
- 原子性边界：拆分会导致运行时 payload 丢失/状态捕获时机变化的必须保持原子（Nightmare 选牌、Prolong 快照当前格挡、临时减益规则 Power 等）

## 五、Multiplicity 三作用域

| 作用域 | 语义 |
|---|---|
| `Repeatable` | 普通可叠加 |
| `SinglePerCard` | 同一语义键一张卡最多一次（原「不可叠加」） |
| `UniquePerPool` | 整池唯一，**卡通过校验+命名+查重后才消耗**，失败组装不消耗 |

## 六、快照与 schema 迁移规则（可复用铁律）

- Schema 5 是最老可原地续档版本；1-4 历史可读但活跃 run 重新生成；schema 10 为当前结构化格式（`ChaosMode/ChaosPoolSnapshot.cs:108`）
- 快照序列化存 **runtime specs + 操作 ID**，不是本地化文本的解释
- 删除/改动组件必须有当前 run 快照的迁移路由
- **加枚举必须 append，序列化数值枚举禁止重排**
- 生成侧不假设「采到组件 = 卡被接受」，失败组装可重试且不影响频率
- 本地化模板是运行时缓存不序列化：快照已含卡文本 + 权威 RuntimeSpec，load 时从字段重建命名模板

## 七、单工程双用（生成器 + 游戏运行时共享源码）

```xml
<!-- ChaosMode.csproj:32-73（42 条 Compile Include）/ :74-78（5 条 EmbeddedResource）：游戏工程链接生成器源码，同一份代码双场景编译 -->
<Compile Include="..\ChaosCardGenerator\RandomCardGenerator.cs" Link="Generator\RandomCardGenerator.cs" />
<EmbeddedResource Include="..\ChaosCardGenerator\Data\catalog_runtime_specs.json" Link="Data\catalog_runtime_specs.json" />
```

> 生成器是独立控制台程序（`--self-test` 自检），游戏侧链接同一批文件。数据用 EmbeddedResource 双端共享，避免双份维护。适合「工具链 + 运行时」一体的 mod 工程。
>
> 同一机制也用于池布局：`ChaosCardGenerator/BuiltInPoolLayout.cs` 经 `ChaosMode.csproj:41` 链接进游戏工程，游戏内（`ChaosMode/ChaosRunDefinitions.cs:52-64`）、命令行池探针（`ChaosCardGenerator/Program.cs:363-364`）与 baseline 工具（`ChaosCardGenerator/RefactorBaselineAudit.cs:134、:146`）共用一份常量（`BuiltInPoolLayout.cs:5-13`：Silent 起始卡 12、Rare 25 / 愚者 24、无色 31+22=53），不再各抄一份而漂移。

## 八、审计文化（构建即校验）

- 构建时跑：结构化目录验证、RuntimeSpec 注册表验证、执行路由覆盖率、本地化边界（`Verify-LocalizedTextBoundaries.ps1`）
- 生成器 `--self-test` + `tests/` 回归（21 个独立工程，详见 [cardgen-audit.md](cardgen-audit.md)）
- `ApiContractSmoke/`：以外部消费者身份独立编译的 API 契约测试（`ApiContractSmoke.csproj` + `ExternalConsumer.cs`）——**公开 API 有编译级护栏**
- 历史池漂移语料 `audits/structured_operation_refactor/0.3.5_pre_component_api.json.gz` 作诊断基线

## 九、注册表统一：一份泛型注册表，两个 API 复用

0.3.174 新增 `ChaosMode/ComponentRouteRegistry.cs`（122 行）：`internal sealed class ComponentRouteRegistry<T>(string routeKind, string freezeMessage) where T : class`（`:4`），把「注册 → 冻结 → 无锁读」做成可复用类型，`ComponentRuntimeApi` 与 `ComponentPresentationApi` 不再各写一套。

| 成员 | 行为 | 位置 |
|---|---|---|
| `Register(opcode, variant, impl)` | ASCII/非空校验，锁内 `TryAdd`，重复即冲突 | `ComponentRouteRegistry.cs:28-38` |
| `RegisterPackage(packageId, routes, unpack)` | 先整批校验（包内重复、空包），锁内再查包 ID 与**全部**路由冲突，全部通过才一起发布包 ID 与路由 | `:40-70` |
| `Resolve(opcode, variant)` | 先 `Freeze()`，再精确匹配；variant 非空但未命中时回退到 opcode 级（空 variant）路由 | `:85-93` |
| `HasRoute(opcode, variant)` | 只查不冻结：冻结前加锁查，冻结后无锁查 | `:72-77` |
| `Routes` / `Packages` | 排序后的只读副本，不暴露内部字典 | `:13-26` |
| `IsFrozen` | 读 `volatile bool _frozen` | `:9-11` |

- 两个消费者：`ComponentRuntimeApi.cs:105-106`（`IComponentRuntimeHandler`，routeKind 为 "runtime handler"）与 `ComponentPresentationApi.cs:30`（`IComponentHoverTipProvider`），各自的 `RegistrationsFrozen` 直接转发（`ComponentRuntimeApi.cs:108`、`ComponentPresentationApi.cs:34`）。
- 被拒的包可以改好后重试：冲突检查全部在写入之前（`ComponentRouteRegistry.cs:63-66`），不会留下半个包。

## 十、冻结时机：从「首次生成」到「首次 dispatch」

| 版本 | 什么时候冻结注册 |
|---|---|
| ≤ v0.3.165 | 第一次生成 profile 解析（`ComponentApi.Resolve` 内 `_frozen = true`） |
| v0.3.174 | 操作首次到达扩展 dispatcher（运行时处理器 `Registry.Resolve`） |

- `ComponentApi.Resolve` 仍在锁内把 `_frozen` 置真（`ComponentApi.cs:548-561`，置真在 `:553-554`），所以「第一个 profile 解析」依旧封住组件/关键词/多重性/估值/包注册。
- 同时 `ComponentRuntimeApi.TryExecute` 经 `Registry.Resolve`（`ComponentRuntimeApi.cs:122-129`）冻结 handler 表；`HasRoute` 不触发冻结（`ComponentRouteRegistry.cs:72-77`）。文档原文见 `COMPONENT_API.md:433-436` 与 `ComponentRuntimeApi.cs:97-101`。
- **统一锁**：所有注册入口先拿 `ComponentApi.RegistrationGate`（即 `ComponentApi.Sync`，`ComponentApi.cs:371`），再拿各自私有锁：`ComponentValuationApi.Register`（`ComponentValuationApi.cs:48-61`）、`ComponentPolicy.RegisterMultiplicity`（`ComponentPolicy.cs:53-68`）、`ComponentKeywordApi.Register`（`ComponentApi.cs:233-246`）、`ComponentPackageApi.Register`（`ComponentPackageApi.cs:147-186`）。
- `ComponentValuationApi.ValidateRegistration`（`ComponentValuationApi.cs:81-94`）在加锁前拒绝非 finite 的线性值/倍数，以及「线性值 > 0 且倍数 > 1」的双重定价。
- 包注册是初始化事务：先对每个子注册表 `EnsureCanRegister` 预检（关键字、本地化、多重性、估值、profile、Ultimate Chaos），任何一项冲突都不会先写进去一半（`ComponentPackageApi.cs:155-164`），包 ID 最后才加（`:184`）。

## 十一、原子文本替换：设置与历史压缩共用一个写盘原语

- `ChaosMode/AtomicTextFile.cs:5-21`：`Write(path, text)` 在目标同目录写 `<path>.<guid>.tmp`（`:7-8` 注释），再 `File.Move(..., overwrite: true)`（`:11-12`）；同卷 rename 保证读者只看到旧文件或新文件。清理临时文件的异常被吞掉，以免覆盖原始写错误（`:16-19`）。
- 两个使用者：设置保存 `ChaosModSettings.cs:390`；旧 run 历史压缩 `HistorySnapshotOptimizer.cs:96`。
- 设置只解析一次：`_loaded` 先读文件、再在 `finally` 置真（`ChaosModSettings.cs:34、:351、:358`）；`ParseSettings`（`:433-447`）保留大小写不敏感的历史别名（`:444`）与文件内先者优先（`:439`）。
- 历史压缩在改写前核对文件长度/修改时间/重解析点，变了就放弃（`HistorySnapshotOptimizer.cs:92-94`），并在扫描文件之间让出一帧（`:118-119`）。

## 十二、历史卡绑定：历史界面不再安装旧池

新增 `ChaosMode/Patches/RunHistoryCardPatches.cs`（164 行），历史界面改为「每个卡组视图一份快照 + 每张卡一份绑定」：

- `HistoricalCardBinding(ChaosCardDefinition Definition, bool AncientFuel, bool NumericRandomMode)`（`:16`）
- `Page` 在 `TryGetGeneratedSlot` 里先解析卡槽，再查该卡组的快照（`:20-30`）
- `ConditionalWeakTable<NDeckHistory, Page> Pages`（`:36`）把页面留在卡组节点上，导航替换或节点不再被引用才释放；`[ThreadStatic] CurrentPage/Pending`（`:37-38`）
- `ReadPage` 从 run history 读 payload 并 `TryRestoreForHistory`（`:46-67`，`:54`）；失败只警告并返回空页面（`:55-59`）
- `ChaosCardModel` 一侧：`_history`（`:62`）、`Definition => _history?.Definition ?? ResolveDefinition()`（`:97`）、`IsHistoricalCard`（`:99`）、`UsesAncientFuel` / `UsesNumericRandomValues` 先看历史绑定（`:100-102`）、`BindHistoryDefinition`（`:104-108`）、`ApplyCapturedDefinitionSnapshot`（`:465-475`）
- `AddExtraArgsToDescription`（`ChaosCardModel.cs:1015-1027`）：只有运行时卡才安装本地化表（`:1017-1025`）；历史卡自带模板，避免复用卡槽时覆盖运行时描述

## 十三、立绘投影缓存

`ChaosCardModel` 的定义投影（`:63-64`、`:713-740`）缓存上一次的 `(Source, Effective)`：来源定义、生成定义、立绘路径/来源/变体都相同时直接返回缓存（`:724-728`），否则重建并保存（`:738`）。命中后不再重新解析来源（含卡库祖先搜索）。上游实测（只测分配，未在本机复测）：warm source lookup 48→0 字节、编辑投影 112→0 字节/次。

## 十四、开发诊断分层：Release 包不背诊断代码

| 条件 | 编译进包的内容 |
|---|---|
| `AutoAnthonyDevelopmentDiagnostics=true` 或 `Debug` | 定义 `AUTOANTHONY_DEVELOPMENT_DIAGNOSTICS`（`ChaosMode.csproj:16-18`） |
| 其它（Release） | 排除 `ChaosRuntimeDiagnostics.cs`、`OptionalActSelectionFrameworkCompatibility.cs`、`Patches/CombatEndTimingPatches.cs`、`Patches/DarvEventCompatibilityPatches.cs`、`Patches/StartupDevelopmentAudit.cs`（`ChaosMode.csproj:19-21`） |

- 被排除的是纯命令后检查、嵌套动作看门狗、战斗计时补丁与三个只写日志的 Daru/Orobas/Ancient UI 钩子；`ChaosStatPreview.Audit()` 的调用点（`Patches/StartupDevelopmentAudit.cs:1389`）只存在于开发诊断构建。
- 运行时开关不依赖编译常量：`AUTOANTHONY_STARTUP_AUDIT`（`StartupDevelopmentAudit.cs:65`）、`AUTOANTHONY_VERBOSE_RUNTIME` 与 `AUTOANTHONY_PERF_TRACE`（`ChaosDiagnostics.cs:14、:17`）。历史界面的耗时日志也在 `#if AUTOANTHONY_DEVELOPMENT_DIAGNOSTICS` 内（`RunHistoryCardPatches.cs:50-52、:61-65`）。

## 十五、发布与部署：文件系统事务

- **构建发布**（`ChaosMode/build.ps1`，122 行）：先构建 + 审计（`:22-42`），再把 dll/json/pck 组装进 `build/.AutoAnthony-stage-<guid>/package`（`:58-80`），然后在 `.AutoAnthony-publish.lock`（`FileShare.None`，`:83-84`）内把旧包移到 `previous`、新包整体移入 `build/AutoAnthony`（`:86-104`）。失败时恢复旧包（`:98-103`）；恢复失败则保留 `previous` 并警告（`:109-112`）；成功才清理 staging（`:113-119`）。
  - 三件产物在同一个目录里，所以发布是**一次目录移动**，不是三次文件移动（`:82` 注释、`:92-95`）。
- **部署**（`deploy.ps1` + `scripts/Publish-AutoAnthonyPackage.ps1`）：
  - 目标：游戏 `mods\AutoAnthony`，可选 uploader 的 `content`（`deploy.ps1:46-50`）。
  - 每个目标先拿 `.AutoAnthony-deploy.lock`，把「旧内容 + 新三件」准备到目标根下的 `.AutoAnthony-deploy-<guid>/next`（`Publish-AutoAnthonyPackage.ps1:75-94`），**全部目标准备完**才逐个原地换目录（`:97-105`）。
  - 任一目标失败：逆序回滚（先把自己装的移回 `next`，再还原 `previous`）；无法回滚的目标保留恢复目录并警告（`:106-121`）。
  - 部署前再次校验已打包 `AutoAnthony.json` 的 `min_game_version`（`deploy.ps1:23-36、:59`）；使用默认包路径时与 `build.ps1` 共用发布锁，避免两个目标看到不同版本的包（`deploy.ps1:52-58`）。
- **边界**：这是跨两个目的地的文件系统事务，不是数据库事务；进程被强杀，或两个目标跨卷时，无法保证同时发布/回滚。

## 延伸

- 运行时执行层的具体技巧（归属掩码、`LiveCombatSourceCard`、增量成长）：[cardgen-runtime.md](cardgen-runtime.md)
- 回归工程怎么组织、怎么断言：[cardgen-audit.md](cardgen-audit.md)
- 0.3.147→0.3.165 的契约变更：[cardgen-migration.md](cardgen-migration.md)
