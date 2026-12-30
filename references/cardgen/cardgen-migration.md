# 组件 API 跟随 v0.113 → v0.114 的集成变更（0.3.165 → 0.3.174）

> 来源：[mewcodex/AutoAnthony](https://github.com/mewcodex/AutoAnthony) 上游 `COMPONENT_API.md`（0.3.174 版）+ `docs/game-v0.114-migration.md` + `docs/stability-review.md` + 705dd61..6518a31 源码 diff；v113 一节沿用 `docs/game-v0.113-*.md` 与 0.3.165 版 `COMPONENT_API.md`。
> 适用：**只有**在开发 AutoAnthony 生态集成（组件包 / 随机卡池 / 卡牌编辑器 / 外部角色）时才需要读；写普通卡走 `card/`。
> 本机现状：工坊安装的是 0.3.165、游戏本体 v0.113.1（`release_info.json`），本地探针快照仍是 v113 口径；v114 结论全部来自上游 v114 源码与文档，不来自本机运行。

## 一、注册接口没变，但必须对着 v113 程序集重编

`ComponentPackageApi` / `ComponentRuntimeApi` / 关键词注册的**签名一个都没动**。变的是它们背后依赖的原生类型与枚举：

- 必须对 **STS2 v113 的 `sts2.dll` + 当前 `AutoAnthony.dll`** 一起重编，旧的已编译二进制不再兼容。
- `GeneratedCharacter.Fool` **追加在 `Colorless` 之后**（不重排旧值，枚举全文见 `ChaosCardGenerator/RandomCardGenerator.cs:157`）；角色 profile 与池子从「5 角色 6 池」变成「**6 角色 7 池**」（旧六池快照仍要能恢复：`docs/fool-integration-plan.md:19`「Preserve old six-pool snapshots」）。
- `GeneratedCardName` 新增第 4 个**可选位置成员** `IReadOnlyList<CardTag>? MelodyTags = null`：3 个参数的调用仍编译，但 record 的构造/解构签名变了 —— 所以旧二进制必须重编（这也是「注册接口没变」却不能直接复用的原因）。
- `CardTag` 追加 `Wah` / `Cho` / `Ki` / `Shoot`（`RandomCardGenerator.cs:161`：`… OstyAttack, Wah, Cho, Ki, Shoot }`）。**一律 append**，永不插值重排。

## 二、旋律标签：结构化，不是从名字解析

- 旋律是结构化标签（`Wah`/`Cho`/`Ki`），运行时**绝不从本地化卡名反推**；`FoolMelodySubset.WithMask(atom, mask)` 用 bit 1/2/4（`Wah=1`/`Cho=2`/`Ki=4`）选非空子集 —— 非空子集只有 **7 个（mask 1–7）**，越界（`<1` 或 `>7`）直接抛 `ArgumentOutOfRangeException`（`ChaosCardGenerator/FoolComponentRules.cs:134`）。
- `WithMask` 一次同步三处：隐藏值槽 `melody_mask`（`BaseValue=mask`、`Upgradable=false`、`Explicit=false`）、`CardFilter = "melody_{mask}"`、`melodies` 双语文本槽；atom 不带 `melody_subset_slot` flag 会被拒（`FoolComponentRules.cs:139`–`:153`）。
- 隐藏字段 `melody_mask` 是**语义选择器**，不是随机强度、也不是升级候选。
- 复制卡身份时要一并复制 `MelodyTags`：用 `GeneratedCardName copy = originalName with { };`（record 的 `with` 会把第 4 个成员一起带过去），再 `FoolMelodyNames.ApplyNameTags(definition with { Name = copy })`；`ApplyNameTags` 只在 `Name.MelodyTags` 存在时把 `Wah/Cho/Ki` 同步进 `card.Tags`，**其它标签原样保留**（`ChaosCardGenerator/FoolMelodyNames.cs:80`–`:82`；调用范例 `ApiContractSmoke/ExternalConsumer.cs:19`–`:23`）。`AutoAnthonyEditorApi.ApplyEditorDefinition` 也经同一个 `ApplyNameTags`（`:135` 与 `:156` 两处），保证编辑产物与生成产物同路径打标。
- `FoolComponentRules.HasValidShootAssembly(operations, allowIncomplete = false)` 校验箭矢装配：**最多 1 个 `Shoot` 修饰 + 1 个未链接的选中敌人伤害操作**，不能有额外效果 / 触发 / 修饰（普通关键词允许）。`allowIncomplete: true` 只用于生成期「装配还没收尾」的追加判定（`FoolComponentRules.cs:110`，由 `CanAppend` 传入），成卡时仍用默认 `false` 复查，并另加 `HasValidExhaustDependencies(operations, ultimateChaos)`（`:88`）。

## 三、自降费组件的计价规则（新）

- 印刷自减**不能超过固定基础能量**；含重复触发的总期望节省被基础费**封顶**。当前口径 **700 / 每点未来能量**（`ChaosCardGenerator/SelfCostReductionValuation.cs:7` `ValuePerEnergy = 700d`）：2 费卡自减 2、触发频率 2 → 最多 1400，而不是 2800。
- 多组件同时自减时，按比例**分享**这个上限：`ownSavings * Math.Min(1d, cost / totalSavings) * ValuePerEnergy`（`SelfCostReductionValuation.cs:19`），所以逐组件估值之和与整卡估值对得上。
- 星（Star）与「即时返还能量」是**另一回事**，不参与上述封顶。
- 独立的原子估值没有 shell 上下文，所以只能拿到「无封顶」的裸值 —— 封顶逻辑只在整个卡壳装完后的整卡估值里做。

## 四、持久化与模板复用

- 持久化定义存 **RuntimeSpec / 值槽 ID / 卡名 / 美术身份 / 小本地化 ID**，重做（rework）之后**组件身份必须稳定**，否则旧存档指向错的效果。
- loader 在复用旧模板前要**校验 opcode / variant**，并恢复 one-card transform 的显式计数；**保留旧存档的效果**，而不是借用改写后组件的描述（0.3.165 的 Expertise 就是范例：原生改成「抽 2 + 整手 Retain」，旧存档仍保留「抽 2 + 这 2 张 Retain」的文本与可执行规格）。

## 五、原生卡拆解目录的规模变化

| 指标 | v111（0.3.147） | v113（0.3.165） | v114（0.3.174） |
|---|---|---|---|
| 原生卡记录 | 567 | **659** | **660** |
| 覆盖原生类 | — | 651 | **652** |
| 组件契约 | 449 | **517** | **515** |
| 原生关键词 | 7 | 7 | **7** |
| `TryCreateBaseDefinition` 可物化 recipe | 481 | **566** | **567** |
| 生命周期敏感、结构化但不可执行 | 86 | 93 | **93** |

- 上表口径出处：v114 列 = `COMPONENT_API.md:57`–`:58`（660 记录 / 652 原生类 / 515 契约 / 7 关键词）、`:65`–`:66`（567 可精确物化）与 `:68`（93 lifecycle-sensitive 仅结构化），同值也写在 `docs/game-v0.114-migration.md:34`–`:35`；v113 列 = 0.3.165 版 `COMPONENT_API.md:56`–`:57` 与 `:63`–`:66`；v111 列 = `NATIVE_CARD_TINKERING_IMPLEMENTATION.md:43`–`:45`、`:51`。别把三列混着抄。
- 本机用 v114 数据文件核对：`native_reference_cards.json` 的 `Cards` 恰好 660 条、`NativeId` 652 个（`GameVersion: v0.114.0`），`SourceKind` 为 567 条 `GeneratorCatalog` + 93 条 `ReferenceExtension`；`native_reference_components.json` 是 514 个组件 + 7 个关键词（`Exhaust/Ethereal/Innate/Unplayable/Retain/Sly/Eternal`）。v113 同文件是 659 条 / 651 类 / 566 + 93。组件契约的 515 是 **v0.114 初版（0.3.170 时点，`bf5976f`）的口径**：该提交的 `NativeReferenceCatalog.cs` 断言 `Components.Count == 515`，到 0.3.174 降为 **514**（`NativeReferenceCatalog.cs:103` 现断言 `== 514`）；`bf5976f → 6518a31` 之间移除 7 条、新增 6 条（净 −1）——旋律条件 `melody_cho_or_ki` / `melody_wah_or_cho` 合并成两条 `melody_subset`，`damagepermelodycard` 改为 `damageperchokicard`，`dislodgeall` 被删除，`ki_verse` / `quietus` / `costifwahki` 是同义条目换了哈希后缀。`COMPONENT_API.md` 与 `docs/game-v0.114-migration.md:34` 写的 515 是 0.3.170 时点的值，引用时要么写「初版 515」，要么直接用 514。
- v114 的投影用原生 **`HitCount` / `CalculatedHits`** 身份，**别拿数字字面量**（伤害 × 次数）去匹配卡（`COMPONENT_API.md:68`–`:70`）。
- `UpgradeDelta = 0` 合法（Speedster 3 点伤害只因 Innate 关键词升级，`COMPONENT_API.md:71`；该卡的 2→3 修正在 `docs/game-v0.113-follow-up-audit.md:37`）。
- `NameCatalog` 的 normal / ultimate 语义已改：**Ultimate Chaos 用「六角色 + 无色」合并后的 ultimate 语料**取名（`CardIdentityAndUpgradeGenerator.cs:1698` 取 `ComponentProfileRequest(character, true).NameCatalog`、`:1702` 断言 id 集合相等、`:1717` 用 ultimate 目录生成），**普通 profile 只用自己的语料**（`ComponentAssemblyGenerator.cs:844` `_unlockComponentRoles ? "ultimate" : _character.ToString()`），**外部 profile 保留自己注册的命名权威**（`CardIdentityAndUpgradeGenerator.cs:1321` `RegisterExternalParts(packageId, entries)`）。

## 六、v0.114 迁移（0.3.170 适配 + 0.3.174 稳定化）

游戏 v0.114.0 的 assembly commit 是 `a7b9a9c0`，SHA-256 `DDCEB87905B6096DEB7BE975922E24A53992453675DF26DF545B1C46B1826C5D`（`docs/game-v0.114-migration.md:3`–`:4`）。`mod_manifest.json` 从 `0.3.165 / min 0.113.0` 改为 `0.3.174 / min 0.114.0`。快照 schema 与 API 版本号原则上不变，但运行时 API 的版本号从 1 升到 2（见下 `ComponentRuntimeApi.cs:104`）。

### 6.1 运行时迁移

| 项 | 0.113 的做法 | v114 的做法 | 依据 |
|---|---|---|---|
| 下 N 张牌 0 费 | 原生 `FreeCardPower` | 游戏移除了它；AutoAnthony 新增 `ChaosNextCardsFreePower`：保留 owner/pile 检查（`card.Owner.Creature == Owner` 且在 Hand/Play）、`TryModifyEnergyCostInCombatLate` 把费改成 0、`BeforeCardPlayed` 每张牌 `PowerCmd.Decrement` 一层；图标绑定来源卡 | `ChaosMode/ChaosNextCardsFreePower.cs:8`–`:28`；`ChaosMode/ChaosFoolExecutor.cs:122`–`:125`；`docs/game-v0.114-migration.md:10`–`:11` |
| The Shot | `TheShot` 有 `ExtraDamage` 变量 + `BuffFromFlorescence(count)` | 原生 `TheShot` 改为常规 `Damage` 变量、0 费、20(25) 伤害；旧存档的 `F:CreateTheShot` 在运行时把旧公式物化到 Damage 槽：`shot.DynamicVars.Damage.BaseValue = (amount + (upgraded ? 3 : 0)) * count`，不再调已删除的 `BuffFromFlorescence` | `ChaosMode/ChaosFoolExecutor.cs:192`–`:203`（注释 `:197`、公式 `:201`）；`docs/game-v0.114-migration.md:12`–`:14` |
| 退役源操作 | 源卡存在，操作可生成 | 6 个源操作已退役，但 run/history 快照解析仍接受它们，结构化定义仍可编译；源卡被移除 ≠ 旧存档的生成卡变未知 | `ChaosMode/ChaosPoolSnapshot.cs:1311`–`:1314`（白名单）；`docs/game-v0.114-migration.md:15`–`:16`；`COMPONENT_API.md:52`–`:53` |
| Arrow | 有「被摧毁的 Arrow」状态 | 游戏移除了该状态，测试改用剩下的 Away 状态；Arrow 命令与攻击上下文通过公共命令消费（`ArrowCmd.CreatureIsImpaledByArrow` 等） | `docs/game-v0.114-migration.md:17`–`:18`；`ChaosMode/ChaosOperationExecutor.cs`（`target_impaled` / `target_own_arrow` 分支） |
| 生成槽位 | 稳定 | 扩充源目录**不得重排已保存的生成卡 ID 或两个 Ancient 槽** | `docs/game-v0.114-migration.md:19`–`:20` |

### 6.2 原生目录（v114 的愚者源卡）

85 张非多人愚者源卡（v113 为 84）。变化点（`docs/game-v0.114-migration.md:24`–`:33`，`COMPONENT_API.md:60`）：

- 新增 **Twin Shot / Optimism**；**Rapid Shot 不再是愚者源卡**。
- **Florescence** 把手中牌变成新的 The Shot（含已升级引用）；**Growth** 获得格挡并把随机一张 Sadness 变成源卡副本；**Tune** 在第一个 Ki 旋律触发时升级随机手牌；**Recall** 把该敌人身上的所有 Arrow Dislodge（升级移除 Exhaust）；**Harmonic Shield** 区分基础格挡与每旋律额外格挡。
- **Trick Shot** 命中后抽牌、**Punch of Joy** 的转换次数、**Mythic Form** 去 Ethereal、**Quiver** 的 Innate 升级等跟随 v114 源数据。
- 显式原生变量绑定区分 Harmonic Shield 的两处计算与 Vitriol 的 Weak/次数，即使印出的数字相同。
- 旋律条件在 v114 统一走结构化掩码：`ChaosFoolMelodies.HasMelody(player, mask)`（`ChaosMode/ChaosFoolMelodies.cs:14`–`:17`），不再逐个 `MelodyCmd.PlayedXThisTurn` 手写分支；`FoolMelodySubset.Mask(operation)` 给旧模板兜底掩码（`FoolComponentRules.cs:132`–`:144`）。

### 6.3 稳定化重构（0.3.174，`docs/stability-review.md` 379 行）

- 英文注册表（`ExternalOperationTextRegistry`）原来被工作线程生成与 UI 渲染共享：现在加锁，并按模板/schema 索引数字回退短语，保留先注册的 schema 来源与精确匹配优先（`ChaosCardGenerator/EnglishCardDescriptionRenderer.cs:515` 起，`lock (Sync)` 见 `:524`/`:545`/`:603`/`:622`）。
- 设置只解析一次（大小写不敏感别名、文件内先者优先），初始化完成后才发布（`ChaosMode/ChaosModSettings.cs:433` `ParseSettings`、`:439`–`:444` 别名与先者优先）；设置与历史压缩共用同目录原子文本替换（`ChaosMode/AtomicTextFile.cs:3`–`:5`）。
- 游戏内、命令行池探针与 baseline 工具共用同一内置池布局（`ChaosCardGenerator/BuiltInPoolLayout.cs:3`–`:13`：Silent 起始 12、Rare 25、Fool Rare 24、无色 Uncommon 31/Rare 22 等），修正了 Silent 12 张起始卡、愚者 24 个 Rare 槽、无色 53 槽的探针。
- baseline schema 2 读结构化 recipe 与生产生成路径（schema 1 工具拿过时文本字段 key 断言相等，会被 99 回合状态这类有意的差异打断）。
- live restore 从同一解码快照读 7 种模式；冷恢复探针暴露「生成的手牌选择操作只在反序列化时获取本地化元数据」，现生成与恢复共用同一双语模板，序列化卡契约一致（差异槽会记录在探针失败信息里）。
- 最终 v0.114.0 Ultimate Chaos Fool 整局 **606 条定义**全部恢复（不重新生成），同进程/新进程 resume 的**池与卡组指纹一致**（`docs/stability-review.md:27`–`:33`）。

### 6.4 多人准备

- 取消/重试**不再卸载当前已安装的 run**；准备新 run 不重写正式卡（`docs/stability-review.md:37`–`:40`）。
- 单条 installed entry 存每池卡、种子、选项；随机美术标志显式持久化，旧快照仍可从保存的立绘推断（`:41`–`:43`）。
- 完整存档从同一解码文档读选项与卡；客户端校验完整严格快照后**直接安装已校验定义**，不再重复解析编码（`:44`–`:46`）。
- 本地取消就绪走 `MultiplayerPreparationLocalReadyChangePatch`，核心入口 `OnReadyChanged(StartRunLobby lobby, bool ready, ulong playerId, bool restoreLobby = true)`（`ChaosMode/Patches/RunAndPoolPatches.cs:810`、`:1028`–`:1034`）。
- 未覆盖：真实 Steam transport 的 host/client 重连与 Steam Cloud（`docs/stability-review.md:374`–`:378`）。

### 6.5 平衡调整（Balance adjustment）

- 批量在奖励生成前展示，关闭 overlay 会中断；未完成的确认可从原战斗结束检查点用原种子/卡组/池重开（`docs/stability-review.md:114`–`:117`）。
- 确认时应用卡组与池变更、记录 8 金币奖励数、在原生掷奖励前保存房间；奖励钩子在原生生成后插入固定金币，保持 resume 的 RNG 序列（`:118`–`:120`；`ChaosMode/Patches/BalanceAdjustmentRewardPatch.cs:11` 起）。
- 文件拆分：`BalanceAdjustmentModifier.cs`（原 1286 行）→ `BalanceAdjustmentModifier.cs`（现 692 行）+ `BalanceAdjustmentPlanner.cs`（620 行，`:10`）+ `BalanceAdjustmentOverlay.cs`（244 行，`:18`）+ `BalanceAdjustmentRewardPatch.cs`。

### 6.6 构建发布与开发诊断

- Release 包**省略**启动审计、嵌套动作看门狗、战斗计时补丁与三个只写日志的 Darv/Orobas/Ancient UI 钩子；纯命令后检查（transform、生成卡、战斗内升级）只在开发构建编译（`docs/stability-review.md:93`–`:96`）。
- 开 Debug 构建，或 `-p:AutoAnthonyDevelopmentDiagnostics=true`，才启用开发探针（`ChaosMode/ChaosMode.csproj:16`–`:17` 定义 `AUTOANTHONY_DEVELOPMENT_DIAGNOSTICS`）；`AUTOANTHONY_STARTUP_AUDIT` / `AUTOANTHONY_VERBOSE_RUNTIME` / `AUTOANTHONY_PERF_TRACE` 开关仍有效，但普通 Release 包会忽略它们（`docs/stability-review.md:99`–`:101`）。
- 先构建打包到独立 staging 目录，再一起发布三个产物；审计或打包失败时保留上一份包，最终移动失败则回滚（`:56`–`:64`）。部署校验 manifest 与游戏 release 元数据、在扫描目录之外 staging，然后逐个移动完整目录，第二个移动失败则逆序恢复（`:59`–`:64`）。
- 新工具：`scripts/Publish-AutoAnthonyPackage.ps1`（带 staging/事务与恢复目录）、`scripts/Test-PackageDeployment.ps1`（哈希、缺产物、版本不兼容、目标被占用、第二次发布失败、系统拒绝回滚时保留恢复文件；在 Windows PowerShell 5.1 与 PowerShell 7 上都通过）。

## 七、结论 / 迁移清单

1. 换 v114 dll + 最新 AutoAnthony.dll，整包重编（别指望二进制兼容；运行期 API 已是 v2，`ComponentRuntimeApi.cs:104`）。
2. 检查自己注册的角色枚举值是否 append、池子是否按「6 角色 7 池」来的。
3. 如果用了旋律标签：改成结构化 `CardTag`，复制身份时带上 `MelodyTags`；旋律条件用掩码而不是逐个 `PlayedXThisTurn`。
4. 如果做了自降费组件：确认总期望节省被基础能量封顶，多组件按比例分享。
5. 如果持久化了自己的定义：确认组件身份稳定、loader 复用前校验 opcode/variant。
6. **检查是否用了被移除的 `FreeCardPower`**：改用自己的 Power（参照 `ChaosNextCardsFreePower` 的 owner/pile 检查 + 0 费修正 + 每张牌消耗一层）。
7. **检查是否调用了 `TheShot` 的旧公式或 `BuffFromFlorescence`**：v114 的 The Shot 是常规 `Damage` 变量、0 费、20(25)；旧存档的计数伤害要在运行时物化到 Damage 槽（`ChaosFoolExecutor.cs:201`）。
8. **旧存档兼容**：退役的源操作仍能从 run/history 快照解析，不要因为源卡消失就丢弃已生成卡（`ChaosPoolSnapshot.cs:1311`–`:1314`）。
9. **Shoot 标签**现在只由声明 `grants_shoot_tag` 的操作授予，不再因为源卡自带 Shoot 而保留（`ChaosCardGenerator/GeneratedCardTagPolicy.cs:38`–`:42`；判定 `FoolComponentRules.IsShootModifier` 读 flag，`FoolComponentRules.cs:7`、`:10`）。
10. 跑一遍原生拆解审计（`--native-decomposition-audit`）与库激活兼容测试，确认 recipe 数与你预期的 660 / 567 一致。
11. 如果你复用或新写组件：身份按 **RuntimeSpec schema**（opcode / variant / 槽结构）对齐而不是按文本，语义相同的即时效果共用一条契约；需要捕获「选中的牌 / 目标 / 当前值 / 未来选择」的操作保持原子，普通延迟子句则「触发器（如 `C:NextTurnStart` / `C:NextTurnsStart`）+ 同一个即时 payoff」，只有节奏影响估值（wiki `Component-API-Overview.md:75`–`:88`）。

## 相关

- 运行时执行层的通用技巧与 0.3.174 运行时契约：[cardgen-runtime.md](cardgen-runtime.md)
- 愚者（Fool）词条系统：[cardgen-fool.md](cardgen-fool.md)
- 数值口径变化（自减 2800、首飞刀 200、回合内抽牌 3.2、金币阈值 200）：[cardgen-balance.md](cardgen-balance.md) §六
- 通用游戏版本迁移流程：[setup/game-version-migration.md](../setup/game-version-migration.md)

## 八、v0.115 迁移（0.3.174 → 0.3.190）

> 本节只记录当前增量；前文 v0.113→v0.114 章节仍是历史兼容依据。

1. **同一组 API 版本号不代表二进制兼容**：C# `const` 会内联，且 `GeneratedCardName` 等 record 可能改变构造/解构签名。升级到 STS2 v0.115 时必须对当前 `sts2.dll` 与 AutoAnthony 0.3.190 一起重编，不能只检查 `ApiVersion`。
2. **注册表计数语义变化**：`ChaosCardRegistry.Count` 使用属性；按池统计走 `TypesFor(pool).Count` 或 `ChaosRunDefinitions.CountFor(pool)`，按槽取定义走 `TryGetGeneratedCardSlot`。
3. **多人槽位独立审计**：角色池末尾两个槽位属于 multiplayer-only 内容，累计 43 个多人专用槽位/卡单独登记；`MultiplayerConstraint` 与 `CanBeGeneratedInCombat` 不得合并成一个过滤条件。
4. **selector 持久化**：8 个 selector operation 采用追加式 schema，保留每个 operation 的完整结构、来源组件索引与 `definition.Operations` 顺序；重做卡的 30 个 native card 只更新对应定义，不能改变普通原生池成员关系。
5. **Fool 触发边界**：删除 `FoolAllMelodiesTriggered` 的旧一次性闸门；同回合清除/重新获得旋律可以重复完成，嵌套 play 需要正常结算；replay 的旧/新回合到期与消耗分开追踪；Lullaby 不追溯，Harmonic Shield 按事件给格挡。
6. **验证基线**：v0.115 原生目录仍是 660 条记录 / 567 条可执行 / 93 条只读结构化参考；当前审计另核对 1,125 个组件来源、30 张重做原生卡、8 个 selector operation、43 个多人专用槽位/卡。
