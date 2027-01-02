# 已学仓库登记（LEARNED）

> 防止重复 clone 上游仓库扫代码。**学习/增量扫描前先查这两个表**：`学习登记表` = 活跃仓库（只跟进增量 git fetch + diff，不重扫）；`非活跃来源` = 不扫描（直接跳过，防浪费时间）。

---

## 学习登记表

| 上游仓库 | 首次学习 | 最后跟进 | 学到版本/commit | 项目介绍 |
|---------|---------|---------|----------------|---------|
| [Alchyr/BaseLib-StS2](https://github.com/Alchyr/BaseLib-StS2) | 2026-08-28 | 2026-12-12 | v3.4.9（ded1337，2026-11-29） | 杀戮尖塔 2 底层模组库：模型注册、设置界面、公共 API 框架，大量 mod 的依赖基础。v3.4.8 增量（57 提交 / 56 文件 +1273−459）：Act 1 自定义先古（`CustomAncientModel.HealFromZero` + 原生 `_sharedAncientSubset` 为 null 必须自建表回写）、基块修改钩子（Prefix 改 `Hook.ModifyBlock` 值 + Transpiler 插乘法并同步 `DynamicVar` 卡面预览）、`GetDynamicVarSet` 六类模型统一取 var、`BaseLibCardSelectCmd.FromCombatPileInOrder` 按牌堆原顺序选牌、自定义战斗牌堆 transpiler 由替换改 dup 插入、兼容层独立成 `BaseLibCompatibilityHelper` 程序集 + 按 `SemanticVersion` 分档打补丁 + 目标方法多签名兜底、hook 监听器异常隔离（选择上下文必须 finally pop）、struct 版 `FirstOrNullStruct` 修 SavedProperty 缺值、CardModifier 存档缺模型时丢弃而非崩、`IHealthbarForecastContext` 破坏性变更。v3.4.9 增量（6fc4adb→ded1337，19 文件）：兼容层三组包装（`UpgradeInternal(bool silent)`、`NHotkeyManager` 热键绑定的 owner `Node` 参数、`Push` 的 sequence）、`SelfPowerVar`（目标是敌人但 Power 加给自己的卡，预览改用出牌者算值）、`ModelDb.AllCharacters` 的 `[HarmonyReversePatch]` 取纯原生角色 + 图鉴过滤器改按坐标排序（`IComparableExtensions.GreaterThan` + `AddSibling(forceReadableName)`）、`TryFindStateMachineField` 与非静态 async 的 `__instance` 参数约定、`CustomActModel` 非原生 Act 编号时 AllAncients 自动生成明确报错、Blitz 模式不注入 Act 1 自定义先古（`(GameMode)5` 避免引用具体枚举值）、mod 配置列表搜索过滤（`NMegaLineEdit` + 焦点接力 + Esc 先清文字）、兼容层改为「工程或 DLL 二选一」（`CompatHelperDll` 兜底 + 编译前 `<Error>`）；`WithDamage` 构造辅助方法 |
| [Alchyr/ModTemplate-StS2](https://github.com/Alchyr/ModTemplate-StS2) | 2026-09-19 | 2026-12-30 | 09487b2（2026-12-22，NuGet Alchyr.Sts2.Templates 2.5.4） | 官方模组模板仓库：项目骨架、导出预设、构建配置的标准参考；48151e0 增量：三个模板（Mod/Content/Character）新增 `.editorconfig`（关 IDE0009/IDE0003 `this.` 提示）并入库 + `.gitignore` 重构（分组注释、去 `.git/`/`publish/`/`/android/`，加 `.nomedia`/`bin/`/`Properties/`/`packages/`/`*.sln.DotSettings.user`）；09487b2 增量（48151e0→09487b2，包版本 2.5.3→2.5.4，4 文件 +17−8）：`CharModCard`/`ContentModCard` 删除 `CustomPortraitPath`、改覆写原生 `protected override PortraitPngPath`（大图走 `BigCardImagePath()` 进 `card_portraits/big/`）+ `PortraitPath`（常规小图走 `CardImagePath()`）——修掉 BaseLib `CustomPortraitPath` 非空时同时拦截 `PortraitPngPath`/`Portrait`/`PortraitPath` 三个 getter 导致小图被大图盖掉的坑；`ContentModCard` 基类本身无 `[Pool]`，补 `using BaseLib.Utils;` 与 XML 注释要求自建卡牌标 `PoolAttribute`（区别于 `CharModCard` 基类自带 `[Pool(typeof(CharModCardPool))]`）；README 明确 Content 定位「不加角色只加卡牌/遗物」，same directory 原因补 Rider `Custom Card` 文件模板依赖（另三模板 csproj 默认引 `Alchyr.Sts2.BaseLib`） |
| [YuWan886/Sts2-YuWanCard](https://github.com/YuWan886/Sts2-YuWanCard) | 2026-10-02 | 2026-12-12 | cfc2b186（main，2026-12-08）；兼学发布版 v0.5.13/a2c4f6c8 | 实战卡牌扩展 mod：卡牌/能力/遗物/自定义稀有度/多人/loader 全流程示例。08165915 后增量（发布线 43 个非合并提交 + main 独有 5 提交）：0.109–0.113 适配；手工加载内容 DLL 后须 `ModManager.AssociateAssemblyWithMod(modId, assembly)`，避免多人模型 ID 排序不确定；跨池奖励保留原生池并以 `HashSet<ModelId>` 过滤，白色围巾改 `ForRoom(...).WithCardPools(...).WithFlags(NoCardPoolModifications)`；时间线 Epoch 除双向字典外须注册 `_allEpochs` 并清派生缓存（字段随版本变化）；恶意词条目录/JSON/主机快照/生效查询闭环及反序列化安全边界；多人卡 `MultiplayerConstraint.MultiplayerOnly`；0.113 `GenerateRooms` 重载、商店 blacklist 与 `%FormVfx` 兼容。 |
| [lf201014/STS2_MarisaMod](https://github.com/lf201014/STS2_MarisaMod) | 2026-10-05 | 2026-12-12 | ccc134c（main，2026-12-12，0.4.5 beta） | 东方魔理沙角色 mod：实战角色（170 cs/9.7k 行，BaseLib 依赖），增幅卡（Token 增幅/动态增幅伤害）/动画状态机/角色覆写点/崩坏流（按实际伤害叠层+队友全员发卡）/增益扩散器示例；0.4.2 增量：ExtraHoverTips 悬停提示（HoverTipFactory.FromPower/FromCard 引用自定义卡）+ CanonicalKeywords 关键词声明（Exhaust/Retain）。**2026-11-14 增量**（000c33f→7d04b1b，3 提交/33 文件 +401−40）：宇宙热寂改「回合末延迟交互」——卡只挂 `HeatDeathOfUniversePower`（每名队友各挂一份 + 用返回值回填 `PowerTarget`），Power 在 `BeforeSideTurnEnd` 里 `CardSelectCmd.FromHand(choiceContext, Owner.Player, new CardSelectorPrefs(SelectionScreenPrompt, 0, 99), null, this)` 逐张 `CardCmd.Exhaust` 计数后转 `ChargeUpPower`、`AfterSideTurnEnd` 自 `PowerCmd.Remove`；增幅卡 `CanonicalVars` 改 `base.CanonicalVars.Concat(...)` 修掉基类 `EnergyVar(KickerCost)` 被裸数组吞掉；增幅伤害改传 `DynamicVars.CalculatedDamage`（var 对象）让倍率在结算层求值；`LuminesStrike` 用战斗历史 `CombatManager.Instance.History.Entries.Count(x => x is CardGeneratedEntry { Card: Burn })` 做动态倍率；`ExtraHoverTips` 按卡增删；本地化新增 `{InCombat:(…)|}` 战斗内条件块、`{IfUpgraded:show:…|}` 与 `{Var:plural:单|复}` 复数；增益扩散器补 `target == Owner` 守卫（原语义写反）；BaseLib 依赖回退 v3.4.8；补齐 168 个 `.cs.uid`、新增图 `*.png.import` 一并入库。**2026-12-12 增量**（7d04b1b→ccc134c，31 提交 / 73 文件 +262−185，适配 STS2 0.113 + mod 0.4.5）：全仓 `DamageCmd.Attack(...).FromCard(this)` → `FromCard(this, cardPlay)`（0.113 起 cardPlay 必填）；`ModifyDamageMultiplicative(..., CardModel? cardSource, CardPlay? cardPlay)` 能力钩子多末参；`GenerateAnimator(MegaSprite, Creature)` 两参后角色动画改「低血量分支」状态机（`AddAnyState("Idle", state, Func<bool>)` 条件 + `AnimState.AddNextState(state, Func<bool>)`）；`NHandCardHolder.UpdateCard` 高亮补丁加 `IsNodeReady()` / `CombatManager.Instance.IsInProgress` 守卫；`CardCmd.Exhaust(ctx, card, causedByEthereal: true)` 让「灼伤被消耗」触发超新星（`SuperNovaPower`）；星资源 `PlayerCmd.GainStars(decimal, Player)` + `card.GetStarCostWithModifiers()`（`BlazeAway` 能量与星双返还，`CardPlay` 结构补 `Player = Owner`）；`DarkMatter` 的 `BlockVar` 改 `ValueProp.Unpowered` + `GainsBlock => false`（格挡不吃力量、不触发生成格挡的联动）；`CardTag` 打法（`CanonicalTags => [MarisaCardTags.Spark]` 标记所有火花系卡）；自定义投射物 VFX（`VfxSparkProjectile.Create` + `CombatVfxContainer.AddChildSafely` + `await Cmd.Wait(vfx.VfxTime)` 放 `BeforeDamage`）；`global.json` SDK 钉 10.0.104、`min_game_version` 0.113.0 |
| [xhyrzldf/ModConfig-STS2](https://github.com/xhyrzldf/ModConfig-STS2) | 2026-10-07 | 2026-10-07 | v0.2.2（639eb97，2026-10-07） | 通用模组配置框架（MIT）：设置页注入「Mods」标签页，9 种控件自动渲染，反射零依赖接入 |
| [s1f102500012/sts2mod](https://github.com/s1f102500012/sts2mod) | 2026-10-07 | 2026-10-07 | main（2026-10-07） | 多聚合 mod 仓库：PRTSCursor/俄洛伊/海克斯符文/心之钢等。已学 PRTS动态光标（overlay）、俄洛伊（手动注册/资源总闸/占位双基类/宠物进阶/临时力量装饰层）、可重复附魔（复合容器/Enchant 接管）、基石符文（开局选择/计数器遗物/图鉴注入）、奖励附魔（奖励卡修改/Rng 派生）、寰宇支配之剑（属性式 Patch 框架/涅奥选项/实时材质）、心之钢（共享事件注入/战斗标记追踪）、我路过（全事件离开选项）、手牌上限解除（async transpiler/手牌 UI 覆写）、无尽模式（Run 生命周期/确定性种子/Interop/配置）、更多进阶挑战（MonoMod detour/进阶 11-15）、更好的角色遗物（Patch 框架 v2/IL 指纹守卫/观者兼容）、海克斯符文（迁移独立仓库 HextechRunes：Patch v3/巨型 mod 工程/Interop 双轨）、自定义难度（怪物缩放/递进计数/联机同步）、集成战略（内容事件组织/facade/多版本 loader/树洞） |
| [yehuoshun/STS2-ShunMod](https://github.com/yehuoshun/STS2-ShunMod) | 2026-09-19 | — | main 分支 | 自研 ShunMod：多项目结构，GitHub Actions CI 流水线参考 |
| [mewcodex/AutoAnthony](https://github.com/mewcodex/AutoAnthony) | 2026-10-31 | 2026-12-30 | 644a81f（main，v0.3.190） | 程序化卡池随机 mod「东尼算法」：组件化卡牌（ComponentAtom→RuntimeSpec，本地化只是输出）、出现率/数值分离、冻结注册、组件 API v3（外部角色接入/自定义关键词/运行时路由）、CardTinkering 编辑器 v6、平衡货币模型（100 单位=1 伤害）、快照 schema 迁移、单工程双用、审计文化（ApiContractSmoke）。**v0.3.165 增量**（78e6c9d→705dd61，140 文件 +37673−2224）：支持 STS2 **v0.113** + 新角色**愚者 Fool**（84 张原卡拆 60 个 `F:` 契约 → 91 槽位，旋律 Wah/Cho/Ki 为结构化 `CardTag` 标签 + `melody_mask` 位掩码，卡钩子与复合 Power 按「谁能感知事件」分工，`TryModifyEnergyCostInCombat` 在卡上改费，限流器每时点每效果上限 20）；原生卡目录 v111 567/449/86/481 → v113 **659/517/93/566**；`GeneratedCharacter.Fool` 与 `CardTag.Wah/Cho/Ki/Shoot` **append** 在末尾；`GeneratedCardName` 加第 4 个可选 `MelodyTags`；自降费改成「基础能量封顶 + 700/每点未来能量 + 多组件按比例分享」（`SelfCostReductionValuation`）；重定价整手攻击减费 2800、首飞刀 200、回合内抽牌 3.2（上限 20/3）、金币阈值 200；`OperationRuntimeSpec` 新增 `N:LowestHpD`/`N:ReduceHandAttackCostUntilPlayed`/`CL:ForEachGoldThreshold` 与 `compact_hand_token_reference` flag；运行时新增 `_ownedOperationMask` 归属掩码（`ActivationRootIndex` + `NearestPersistent` 父链）、`LiveCombatSourceCard` 严格身份、`RollingDamageGrowth` 增量成长、`CardUpgradeGenerator.GetUpgradedOperations` 单一升级入口；测试从 12 个工程扩到 **20 个**（含 NativeCardVersionRegression 隔离引擎 1146 用例、死路径分配数微基准、冷 Continue 零池生成断言）。**2026-11-20 复核：上游无新提交**——GitHub `compare/705dd61...main` 返回 identical（ahead 0 / behind 0）、`git ls-remote` 独立确认 `refs/heads/main` 仍 = 705dd61ba82470e351f0c1a2243122023129a8d3；Steam 创意工坊包 2026-11-15 重传过但包内 `AutoAnthony.json` 的 version 仍是 0.3.165（只是重新打包）。故本轮不产出新知识，改为**拿既有快照校正文档**：修正 `InstallDefinitions(profileId, definitions)` / `ClearDefinitions(profileId)` 漏 `profileId` 的签名错误、补 20 个 API 面的版本矩阵与最小版本守卫、补 `InstallDefinitions` 逐槽校验清单、补旋律 `WithMask` 三处同步与 `MelodyTags` 复制语义、补永久成长拆分/Sadness 计费、补组件组合身份与原子性边界。**2026-12-12 增量**（705dd61→6518a31，2 提交 / 140 文件 +14660−8358）：0.3.170 适配 STS2 **v0.114.0**（游戏移除 `FreeCardPower` → 自建 `ChaosNextCardsFreePower`；原生 `TheShot` 改常规 Damage 变量，旧存档 `F:CreateTheShot` 运行时物化旧公式；六个退役源操作仍被快照解析接受；愚者新/重做卡 Twin Shot/Optimism/Florescence/Growth/Tune/Recall，Rapid Shot 退出愚者池）；原生目录 v114 **660/652/515/7**、可物化 **567**、仅结构化 93、愚者源卡 **85**；`Shoot` 标签改为只由声明 `grants_shoot_tag` 的操作授予；0.3.174 稳定化：`ComponentRouteRegistry` 统一路由注册表、**`ComponentRuntimeApi` v1→v2**（新增 `TryGetValue(slotId, out value)`、`ReplaceDrawnCards` 记录本次实际抽牌、冻结时机改为首次到达扩展 dispatcher）、`ComponentValuationApi.ValidateRegistration`、历史卡 `HistoricalCardBinding` 绑定、原子文本替换、开发诊断编译开关、发布/部署事务脚本与测试、回归工程 20→**21**。**2026-12-30 增量**（0.3.174→644a81f，STS2 v0.115）：保留 v0.114 历史章节并补当前契约；原生目录审计确认 **660/567/93**，核对 **1,125 个组件来源、30 张重做 native card、8 个 selector operation、43 个 multiplayer-only 槽位/卡**；`ChaosCardRegistry.Count` 改按属性理解，普通池计数改走 `TypesFor(pool).Count` / `ChaosRunDefinitions.CountFor(pool)`，并区分 `MultiplayerConstraint` 与 `CanBeGeneratedInCombat`；Fool 运行期移除 `FoolAllMelodiesTriggered` 一次性闸门，补同回合旋律清除/重获、嵌套 play、replay 到期/消耗、Lullaby 不追溯、Harmonic Shield 按事件结算与 next-shot/arrow-dislodged 触发边界。 |
<!-- learn-watch:start -->

## 需学习

> 暂无。上游有新提交时，本表由 CI 自动刷新（见 `.github/workflows/learn-watch.yml`）。

<!-- learn-watch:end -->



---

## 非活跃来源（不参与增量扫描）

> 仅作历史来源登记，**一律不做 git fetch / 增量扫描**（无跟进价值 / 非仓库形式）。查表时看到它们 = 已学，直接跳过，别再花时间扫。

| 来源 | 首次学习 | 学到版本 | 学习产出 |
|------|---------|---------|---------|
| [godotengine/godot](https://github.com/godotengine/godot) | 2026-08-28 | 4.5.x 文档 | 环境搭建参考（Megadot 分支，非直接学习） |
| [烟汐忆梦_YM 教程（B站）-setup](https://www.bilibili.com/opus/1179300682687053826) | 2026-08-28 | 01 | 环境搭建（setup 引用） |
| [烟汐忆梦_YM 教程（B站）-relic](https://www.bilibili.com/opus/1179604439936270359) | 2026-08-28 | 02 | 自定义遗物（relic 引用） |
| [烟汐忆梦_YM 教程（B站）-card](https://www.bilibili.com/opus/1179979923167641608) | 2026-08-28 | 03 | 自定义卡牌（card 引用） |
| [烟汐忆梦_YM 教程（B站）-potion](https://www.bilibili.com/opus/1180032536494997541) | 2026-08-28 | 04 | 自定义药水（potion 引用） |
| [烟汐忆梦_YM 教程（B站）-enchantment](https://www.bilibili.com/opus/1180713881530531843) | 2026-08-28 | 05 | 自定义附魔（enchantment 引用） |
| [烟汐忆梦_YM 教程（B站）-event](https://www.bilibili.com/opus/1180714323922649110) | 2026-08-28 | 06 | 自定义事件（event 引用） |
| [烟汐忆梦_YM 教程（B站）-power](https://www.bilibili.com/opus/1181126133981118470) | 2026-08-28 | 07 | 自定义能力（power 引用） |
| [烟汐忆梦_YM 教程（B站）-character](https://www.bilibili.com/opus/1182961747166756931) | 2026-08-28 | 08 | 自定义角色（character 引用） |
| [烟汐忆梦_YM 教程（B站）-monster](https://www.bilibili.com/opus/1183380755590414377) | 2026-08-28 | 09 | 自定义敌怪（monster 引用） |

---

## 学习流程（前置步骤）

在「读内容」之前，先：

1. **查表** — 目标仓库/教程是否已登记：
   - 命中「非活跃来源」→ 已学，直接跳过（不扫）
   - 命中「学习登记表」→ 走第 2 步
   - 都没命中 → 走第 3 步
2. **已登记（活跃）** → 只跟进增量：
   - `git fetch` 上游，对比上次学到版本 → 只学新增 commit
   - 参考上次产出文件，判断哪些 references 需要更新
3. **未登记** → 完整学习 + 学完登记本表（仓库名 + 日期 + 版本 + 产出）

> ⚠️ 增量扫描只针对「学习登记表」里的活跃仓库。「非活跃来源」列在这里就是为了**防止扫描扫到它们浪费时间**。

---

## 登记规范

- 每次新学一个上游仓库/教程，学完必须在表中加一行
- 「学到版本」写上游仓库的 tag 或 commit hash（下次对比用）
- 「项目介绍」写上游项目是什么、解决什么问题（一句话概括）
- 跟进增量后更新「最后跟进」日期和「学到版本」
