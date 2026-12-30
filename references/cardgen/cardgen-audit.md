# 组件化卡牌的回归与审计工程

> 来源：AutoAnthony `tests/` 目录（历史基线 **21 个**独立工程，走 `dotnet run` 的控制台回归，不启 Godot 编辑器；v0.3.165 → v0.3.174 新增 `FutureOfPotionsCoverageRegression`），并结合 v0.3.190 / STS2 v0.115 的原生目录审计摘要。为什么值得单独学：一个生成式卡池 mod 的正确性**无法靠手测**——每次生成都是新的组合，只能靠「构建期门禁 + 结构化作弊检测 + 跨版本对账」三层兜住。

## 一、三层门禁

| 层 | 跑什么 | 失败意味着 |
|---|---|---|
| 构建期 | 结构化目录验证、RuntimeSpec 注册表验证、执行路由覆盖率、本地化边界（`scripts/Verify-LocalizedTextBoundaries.ps1`，由 `Directory.Build.targets:8` 在每次 build 里强制跑一次） | 数据自相矛盾，**根本不该发布** |
| 生成器自检 | `--self-test`、`--native-decomposition-audit`、`--semantic-equivalence-audit`、`--write/--compare-refactor-baseline`（schema 2）、`--baseline` 微基准 | 生成逻辑或性能退化 |
| 真引擎回归 | 隔离 Godot 进程加载真原生卡，比 base/首升级的费用、变量、关键词，再格式化中英双语描述 | 与游戏本体行为脱节 |

## 二、21 个回归工程（按关注点分组）

`tests/**/*.csproj` 共 21 个（0.3.165 时是 20 个），每个是一个 `net9.0`/`net10.0` 控制台 `Exe`：

| 关注点 | 工程 |
|---|---|
| 原生卡版本对账 | `NativeCardVersionRegression`、`LibraryActivationCompatibility` |
| 生成卡热路径与成本 | `GeneratedCardHotPathRegression`、`GeneratedStarCostRegression`、`CounterModifierRegression` |
| 升级 / 降级生命周期 | `UpgradeLifecycleRegression`、`UnifiedXUpgrade`、`StartingRepairRegression` |
| 卡自身状态变异 | `SelfMutationRegression`、`DrawGrowthAudit` |
| 愚者（Fool）系统 | `FoolComponentRegression`（5 个 `.cs`，新增 `ExternalRegistrationRegression.cs`）、`FoolCombatRegression` |
| 战斗内选择与随机域 | `CombatSelectionLifetimeRegression`、`OccurrenceProbe`、`TransformationPoolRegression` |
| 存档与读档 | `RunLoadRegression`、`AncientRelicBindingRegression` |
| 多人准备 / 自动出牌 / 复杂交互 | `MultiplayerPreparationRegression`、`ModifierAndAutoplayAudit`、`TeaOfDiscourtesyRegression` |
| 事件选项覆盖（**新增**） | `FutureOfPotionsCoverageRegression` |

每个工程都有一份 README，**第一件事是写清「这套测什么、不测什么」**：不启 Godot 渲染、不读写用户存档、不替代真机双人局。这条「显式声明不测什么」比多写十个断言更有价值 —— 它防止后来的人把绿灯当成「全都对」。

新增工程的写法可作模板：`FutureOfPotionsCoverageRegression` 枚举事件类型选择器的 13,182 组候选数量组合（`tests/FutureOfPotionsCoverageRegression/README.md:9`），断言「已合法的选择不变」「内置选项要求三个不同候选」「Common/Token 药水不能选 Power」「历史外部池阈值不变」。原生奖励填充仍交给隔离的 `NativeCardVersionRegression` 引擎插件，不在这个纯逻辑工程里重复。

## 三、五条可抄的断言纪律

1. **失败样本留档**：修复前先跑出失败输出，存进 `audits/`（例：`audits/hotpath-0151-before-safety.txt`，见 `tests/GeneratedCardHotPathRegression/README.md:57`），回归工程里引用它做「这个坑不许回来」的证据。
2. **固定种子 digest**：固定种子生成卡牌（枚举全部七池 × normal / Ultimate 两种模式 × Common/Uncommon/Rare 各 5 张，Colorless 用 Uncommon/Rare），跨版本比对摘要 `952C035827E0B6AD035A53BA2B166FBA5FE079EFBA2F2161BE86A8C89B3D4EA1`——数据改动一眼可见。README 记的是「200 张、七个内建池」（`tests/GeneratedCardHotPathRegression/README.md:42`–`:46`；0.3.149 / 0.3.150 / 0.3.151 三个运行时产出同一摘要）；生成循环在 `tests/GeneratedCardHotPathRegression/Program.cs:315`–`:326`，这段在本次 diff 中没有改动。⚠️ 0.3.165 的 README 写的是「170 张、六池」，但 `git diff` 显示这段生成循环没改，按源码算七个角色 × 两种模式 × 各稀有度 5 张正是 200 张。所以这更像是一次 README 数字订正，而不是行为变化；**旧数字 170 当初怎么来的，我没有核实到**（`GeneratedCharacter` 在 0.3.165 已是七个成员）。
3. **按分配字节数做微基准**（GC 分配是最容易悄悄退化的指标）：语义标记 200→40、block flag 32→0、描述缓存 504→0、portrait key 224→0、空 tooltip 2320→0、派生 tooltip 4094→1077（同一 README 的 `:50`–`:57` 表格）。`GeneratedCardHotPathRegression` 的 `--baseline` **只关掉分配断言、保留正确性断言**（README `:16`），所以能既当基准又当回归。
   0.3.174 新加的 `--benchmark-pools`（README `:9`–`:14`，`Program.cs:36`–`:65`）只测**生成**的分配与耗时：六池（不含 Fool）× normal/Ultimate 均衡模式 × 三个相同的 288 张样本，然后单独对生成结果做哈希。`docs/stability-review.md:198`–`:200` 记了一次实测：各样本卡牌摘要一致，分配从约 1.16 GB 降到 1.04 GB，并明确「不声称游戏内帧率」。多数情况下更稳的判据仍是字节数而不是耗时（README `:59`–`:60`）。
4. **零副作用判据**：读档往返后哈希一致还不够 —— 再加一条「Continue 期间禁止任何池生成」，否则白跑一次兼容生成也看不出来。实现方式是给 `GenerateDefinitions` 挂计数前缀，Continue 前后比对计数（`tests/RunLoadRegression/EngineSmoke.cs:213`，0.3.165 时在同一文件的 `:58`）。
5. **基线是结构化产物，不是文本快照**：`RefactorBaselineAudit` 从 schema 1 升到 **schema 2**（`ChaosCardGenerator/RefactorBaselineAudit.cs:16`）。schema 1 的工具用已废弃的**文本字段键**断言相等，于是「99 回合状态」这类有意区分会中断捕获；schema 2 直接读结构化 recipe 与生产生成路径（`:89` 注释、`:121` 记录 `RuntimeSpec`、`:205` 用 `CardEffectRules.FieldKey`）。验收标准是固定种子 digest 与基线**逐字节一致**（`docs/stability-review.md:74`）。显式的 legacy-equivalence 命令保留下来做迁移诊断（同文档 `:18`–`:20`）。

## 四、真引擎回归怎么跑（v113 / v114 实测口径）

- 在**隔离 Godot 进程**里加载真原生卡：1,146 个语言/卡用例 + 2,212 条 base/升级描述全过（中英双语各格式化一遍）——`docs/game-v0.113-card-audit.md:61`–`:62`。
- 482 条 exact-upgrade 重建全过；六池生成 + Colorless 52→53 快照恢复全过（BaseLib 3.4.8 / RitsuLib 0.6.11，恢复保留 514 条旧定义）——同上 `:62`–`:64`。
- 0.3.165：659 记录 / 566 精确可执行升级；8 个 start-save-continue 用例各校验 7 池 / 606 卡；最终冷 Continue 指纹一致且**零池生成**（`docs/game-v0.113-follow-up-audit.md:97`；引擎侧池完整性断言 `tests/RunLoadRegression/EngineSmoke.cs:335`，零生成断言在同文件 `:213`）。
- 0.3.174（v0.114.0）：只读目录 660 条原生记录、**514** 个组件定义（迁移文档写 515，那是 0.3.170 初版口径，见 [cardgen-migration.md](cardgen-migration.md) 第五节）、7 个关键词；567 条可执行且已审的 recipe、93 条结构化引用扩展；85 张非多人愚者原卡（`docs/game-v0.114-migration.md:34`–`:35`）。迁移文档同时说明 API 版本与快照 schema 未变（`:6`），并记录 RitsuLib 0.6.15 的 v113 分支在 v114 启动补丁失败、AutoAnthony 本身不依赖它（`:44`–`:46`）。
- 全程用隔离 profile / fixture，不读也不改用户存档；测试结束关掉测试清单，再核对产出的 DLL 哈希与发布包一致（`docs/game-v0.113-card-audit.md:98`「production DLL hash matched the uploaded package」）。

## 五、发布事务测试：构建、打包与部署（0.3.170 起）

从「产物怎么安全地送到游戏和上传器目录」这一层，v0.114 迁移引入了可回滚的发布事务，并配了专门的测试脚本。

| 脚本 | 做什么 | 关键点 |
|---|---|---|
| `ChaosMode/build.ps1` | 在可分发目录**之外**暂存构建（`:50`–`:61`，`.AutoAnthony-stage-<guid>`），打包完再一次性替换旧包 | 先给旧包加锁（`:83`），把旧包移到 `previous`（`:92`），最终移动失败时移回（`:99`–`:100`）；若 Windows 连回滚都拒绝，就保留备份并告警（`:110`–`:111`） |
| `scripts/Publish-AutoAnthonyPackage.ps1` | 把 `AutoAnthony.dll/.json/.pck` 一次性发布到多个目标 | 先校验三件产物齐全且非空（`:54`）；暂存与锁放在游戏/上传器**扫描范围之外**（`:61`、`:75`）；目标必须互不相同且不等于源包（`:73`）；按事务逆序回滚（`:114`），回滚失败则 `KeepStage = $true` 保留恢复目录（`:117`） |
| `scripts/Test-PackageDeployment.ps1` | 给上面两者做失败注入回归（121 行） | 哈希一致（`:53`–`:56`）、缺失产物（`:66`–`:68`）、不兼容游戏版本（`:72`–`:74`）、目标被占用（`:79`、`:83`）、第二次发布失败后回滚（`:99`–`:102`）、操作系统拒绝回滚时保留恢复目录（`:105`–`:109`）、重试成功（`:112`–`:115`）；**在 Windows PowerShell 5.1 与 PowerShell 7 上都通过**（`docs/stability-review.md:67`） |

- 这是跨两个目的地的**文件系统事务**：`docs/stability-review.md:62`–`:64` 明确它无法保证跨卷同时发布——如果部署进程被强制终止，仍可能一半新一半旧。
- 部署会先拿包内 manifest 与游戏 `release_info.json` 对版本（`deploy.ps1` 的 `Confirm-AutoAnthonyGameVersion`），再把三件产物暂存到各自扫描目录之外，最后整目录移入；多余本地文件与上传器的 `workshop.json` 会被保留。
- 为什么不放进 21 个 `.csproj`：它们是 PowerShell 脚本而不是 dotnet 工程，跑法也不同（不依赖 STS2 程序集，用临时目录 + 注入失败的假目标）。

## 六、开发诊断编译开关与发布产物的分工

- 开关在 `ChaosMode/ChaosMode.csproj:16`–`:21`：当 `AutoAnthonyDevelopmentDiagnostics=true` **或** `Configuration=Debug` 时定义 `AUTOANTHONY_DEVELOPMENT_DIAGNOSTICS`；否则 **Release 直接从编译中排除** `ChaosRuntimeDiagnostics.cs`、`OptionalActSelectionFrameworkCompatibility.cs`、`Patches/CombatEndTimingPatches.cs`、`Patches/DarvEventCompatibilityPatches.cs`、`Patches/StartupDevelopmentAudit.cs`。
- 启动审计 `ChaosMode/Patches/StartupDevelopmentAudit.cs`（1,579 行）只在开发构建里存在，由 `ChaosBootstrap.cs:23`–`:24` 调用；它的 `Run()`（`:58`）还要环境变量 `AUTOANTHONY_STARTUP_AUDIT=1`（`:65`）才执行更重的探针。配置自检（`CheckConfiguration`，`:43`）在开发构建启动时就会跑，失败只记日志、不阻塞启动。
- 既有的 `AUTOANTHONY_STARTUP_AUDIT`、`AUTOANTHONY_VERBOSE_RUNTIME`、`AUTOANTHONY_PERF_TRACE` 仍只在这种开发构建里生效；常规 Release 包忽略它们（`docs/stability-review.md:99`–`:101`）。
- 回归怎么验证这个分工：`GeneratedCardHotPathRegression` 在 Release 下断言这些类型**根本不存在**（`Program.cs:335`–`:341`，逐个 `runtime.GetType("AutoAnthony." + symbol) is null`）。这比「开关关了所以应该没事」更硬——它验证的是产物里没有代码。

## 七、这些测试**不**能替代什么

真机双人局、原生战斗程序的每一条分支、玩家实际手感与难度曲线。审计能保证「结构没坏、数值口径没漂」，「好不好玩」只能靠人玩。

具体到这个版本新增的东西：

- 部署事务测的是**文件系统层面**的回滚，不测跨卷同时发布（`docs/stability-review.md:62`–`:64`），也不测部署进程被强杀后的状态。
- `--benchmark-pools` 与分配微基准只测分配和生成耗时，**不测帧率**（README `:59`–`:60`，`docs/stability-review.md:108`、`:200`）。
- 开发诊断开关只验证「Release 里没有这些类型」，不验证开发构建里每个探针都跑得对。
- `FutureOfPotionsCoverageRegression` 只覆盖类型选择器的纯逻辑；原生奖励填充靠引擎插件（`tests/FutureOfPotionsCoverageRegression/README.md:11`）。

## 相关

- 门禁背后的结构约束（schema、append-only、签名缓存）：[cardgen-architecture.md](cardgen-architecture.md)
- 运行时状态为什么难测（归属掩码、活动根、读档水合）：[cardgen-runtime.md](cardgen-runtime.md)
- 跨游戏版本怎么对账：[../setup/game-version-migration-semantics.md](../setup/game-version-migration-semantics.md)

## 四、v0.115 原生目录审计摘要

本次保留的上游审计证据以 AutoAnthony v0.3.190 / HEAD `644a81f` / STS2 v0.115 为准，审计结论如下：

- 原生目录：660 条记录；567 条可执行；93 条只读结构化参考；普通原生池成员关系未改变。
- 来源与重做：1,125 个组件来源；30 张 native card 重做；8 个 selector operation 采用 append-only 结构保存。
- 多人边界：43 个 multiplayer-only 槽位/卡单独登记，不能混入普通战斗生成数量；同时分别检查 `MultiplayerConstraint` 与 `CanBeGeneratedInCombat`。
- 结构完整性：每个 selector 定义保留完整 `definition.Operations` 与来源组件索引；历史卡/旧存档按结构化定义恢复。
- Fool 运行期：验证同回合旋律清除/重获可重复完成、嵌套 play、旧/新 replay 到期与消耗分离、Lullaby 不追溯、Harmonic Shield 按事件结算，以及 next-shot / arrow-dislodged 触发。

这份摘要是文档同步用的原生目录审计记录，不替代真实引擎回归；是否覆盖 Steam transport、真实双人重连和 Steam Cloud，仍按原审计的未覆盖项处理。
