# 程序化卡牌生成 & 组件 API（AutoAnthony 东尼算法）

> ⚠️⚠️ **定位红线：本模块是「生态集成参考 + 架构思想库」，不是开发主路线。**
> 写普通卡牌/遗物/角色 → **一律走 `card/`、`relic/`、`character/` 等主模块**，禁止调用本模块任何 API。
> 本模块的 API（ComponentPackageApi/ComponentRuntimeApi/CardTinkeringApi 等）是 **AutoAnthony 自有生态契约**，仅在「开发 AutoAnthony 生态集成/随机卡池/卡牌编辑器」场景才可参考；其架构思想（本地化只是输出/冻结注册/概率与数值分离）可作设计借鉴，实现一律回到 sts2.dll 原生 API（硬规则 3）。
> **纯原生隔离红线**：普通 mod 与 `Sts2ModExamples` 主产物只引用 `sts2.dll` + `0Harmony.dll`（GodotSharp 由 `Godot.NET.Sdk` 提供），**永不引用 `AutoAnthony.dll`**；它只允许出现在测试仓库独立校验工程 `CardgenCheck/CardgenCheck.csproj` 中（`Private=false`、不部署、不进 CI、不编进主 DLL），仅供锁签名。

> 来源：[mewcodex/AutoAnthony](https://github.com/mewcodex/AutoAnthony) 当前复核 v0.3.190（2026-12-30 跟进 HEAD 644a81f；历史基线 v0.3.174 / 6518a31 与 v0.3.147 / 78e6c9d 均保留），STS2 **0.115.x**，**本体纯原生**（只依赖 sts2.dll + GodotSharp + 0Harmony，LangVersion 12 / net9.0）。

---

## 是什么

把原版卡牌拆成可复用的 unit operation（组件），再按出现率+数值策略重新组装成新卡池的随机 mod（灵感来自以撒 DELETE THIS）。当前 v0.115 原生审计仍覆盖 **660 条**非多人卡记录（**567 张**可精确物化执行、**93 条**只读结构化参考），普通 **6 角色 + 无色**池的成员关系保持不变；Fool 仍是七池中的独立池。v0.3.190 另核对了 **1,125 个组件来源**、**30 张重做原生卡**、**8 个 selector operation**，以及单独登记的 **43 个多人专用槽位/卡**。组件契约沿用 v0.3.174 的 514 条 + 7 个原生关键词，Fool 源卡基线为 85 张。

> 注：515 是 v0.114 初版（0.3.170，`bf5976f`）的组件契约数，也是上游 `COMPONENT_API.md:58` 与 `docs/game-v0.114-migration.md:34` 的口径；0.3.174（HEAD `6518a31`）起为 514（`ChaosCardGenerator/NativeReferenceCatalog.cs:103` 运行时断言 `NativeCardDecompositionApi.Components.Count == 514`，数据文件 `native_reference_components.json` 也是 514）。两版之间移除 7 条、新增 6 条（净 −1）：`melody_cho_or_ki` / `melody_wah_or_cho` 合并成两条 `melody_subset`，`damagepermelodycard` → `damageperchokicard`，`dislodgeall` 删除，`ki_verse` / `quietus` / `costifwahki` 是同义条目换了哈希后缀。

## 核心思想（五条，最值得抄）

1. **本地化文本只是输出，不是逻辑**——语义全在 ASCII ID + 结构化 `OperationRuntimeSpec`，描述文本随便改不影响执行
2. **出现概率与数值价值分离**——occurrence policy 管「这个效果多常见」，value policy 管「数值多大」，互不干扰
3. **冻结注册**——所有注册（组件包/执行路由/关键词）在首次使用后冻结，杜绝战斗中途/多人同步后行为漂移
4. **快照存结构化数据**——存档/多人只传 RuntimeSpec 和操作 ID，不传本地化解释；schema 迁移 append-only
5. **外部角色零侵入**——不 patch 别人的 ModelDb/卡池，只提供注册 API，外部 mod 自己管模型/存档/多人传输

## 章节导航表

| 章节 | 文件 | 内容 |
|------|------|------|
| 架构与设计原则 | [cardgen-architecture.md](cardgen-architecture.md) | ComponentAtom/RuntimeSpec/语义标记/Multiplicity/schema 迁移/单工程双用/审计文化 |
| API 速查 | [cardgen-api.md](cardgen-api.md) | 20 个 API 面的版本矩阵+最小守卫、5 大注册 API 签名+代码模板、冻结规则、`InstallDefinitions` 校验清单 |
| 运行时执行层 | [cardgen-runtime.md](cardgen-runtime.md) | 编译/估值扩展点、OwnsOperation 归属掩码、运行时身份硬规则、增量成长状态、升级单入口、v113/v114 历史契约、v115 运行期断点 |
| 编辑器 API | [cardgen-editor.md](cardgen-editor.md) | CardTinkeringApi v6 / AutoAnthonyEditorApi v2 卡牌编辑流程 |
| 平衡模型 | [cardgen-balance.md](cardgen-balance.md) | 效果货币/价值表/触发频率/预算包络/稀缺缩放/自降费封顶 |
| 愚者词条系统 | [cardgen-fool.md](cardgen-fool.md) | 旋律（Wah/Cho/Ki）机制、60 个 `F:` 契约 → 91 槽位、四层分层、API |
| 愚者运行期 | [cardgen-fool-runtime.md](cardgen-fool-runtime.md) | 一张牌的完整链路、卡钩子 vs 复合 Power、`[SavedProperty]` 状态、限流器 |
| v113→v115 集成变更 | [cardgen-migration.md](cardgen-migration.md) | 历史 v113→v114 迁移 + v0.114→v0.115 重编、多人槽位、selector 持久化与 Fool 运行期变更 |
| 回归与审计 | [cardgen-audit.md](cardgen-audit.md) | 三层门禁、21 个回归工程分工、v115 原生目录审计、digest/分配数微基准、「不测什么」的写法 |

## 常见问题

- **Q：AutoAnthony 的 API 是第三方依赖吗？** A：不是。它本体零第三方 mod 依赖（同我们 skill 路线），组件 API 是它**自己暴露**的公共契约（ApiContractSmoke 独立编译验证），接入方不要求 BaseLib/RitsuLib。
- **Q：我们写普通卡牌需要学这套吗？** A：不需要。手写单卡走 card/ 模块；这套是「程序化生成 + 生态互操作」场景（随机卡池、生成器、卡牌编辑器、外部角色集成）才需要。
- **Q：闭源枚举怎么扩？** A：`CardKeyword`/`CardTag` 是封闭枚举，AutoAnthony 用 ASCII 字符串 ID + `IComponentKeywordRuntimeAdapter` 投影，绝不硬造枚举成员（见 cardgen-api.md 自定义关键词）。
- **Q：生成的卡怎么保证平衡？** A：统一效果货币（100 单位 = 1 点单目标伤害）+ 整卡预算包络 + 原生频率先验，见 cardgen-balance.md。
