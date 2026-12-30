# references 模块级索引

> 📌 本索引按分组列文件；每个模块的 `xx.md` 导航页含**章节导航表**（正文按章节拆分在 `xx-*.md`）。读模块时先开导航页，再按需读子文件。`setup/` 无独立导航页，全文件平级列出。

## 环境与工程（setup/）

| 文件 | 内容 |
|------|------|
| [environment-setup.md](setup/environment-setup.md) | 环境搭建、创建项目、PCK 打包、调试（教程） |
| [project-skeleton.md](setup/project-skeleton.md) | 生产级项目骨架（目录规范 + 路径检测 + 自动打 PCK） |
| [skeleton-directory.md](setup/skeleton-directory.md) | 骨架目录规范（各目录职责） |
| [skeleton-paths.md](setup/skeleton-paths.md) | 游戏路径自动探测（Sts2PathDiscovery.props） |
| [skeleton-build.md](setup/skeleton-build.md) | 构建流程与自动部署 |
| [skeleton-build-targets.md](setup/skeleton-build-targets.md) | 自定义 MSBuild Target |
| [template-pack.md](setup/template-pack.md) | dotnet new 模板打包（三套官方模板、template.json、symbols） |
| [template-pack-json.md](setup/template-pack-json.md) | template.json 字段详解 |
| [rider.md](setup/rider.md) | Rider 开发环境配置（代码检查、Live Templates） |
| [rider-live-templates.md](setup/rider-live-templates.md) | Rider Live Templates 速查 |
| [mod-manifest.md](setup/mod-manifest.md) | 模组清单 JSON（字段说明、纯原生方案） |
| [export-presets.md](setup/export-presets.md) | 导出预设 export_presets.cfg（PCK 打包必需） |
| [project-godot.md](setup/project-godot.md) | Godot 项目配置（字段说明） |
| [godot-meta-files.md](setup/godot-meta-files.md) | Godot 元文件入库约定（.cs.uid 稳定脚本标识、*.import 导入设置；哪些必提交、哪些忽略） |
| [loader-variants.md](setup/loader-variants.md) | 加载器方案（BepInEx vs 原生 mods 目录） |
| [loader-multiversion.md](setup/loader-multiversion.md) | 多版本变体 Loader（一个 loader 按游戏版本选 DLL） |
| [game-version-migration.md](setup/game-version-migration.md) | 跟随游戏版本升级（0.113 断点清单 + 排查流程：dll 编译、MetadataLoadContext 查签名、上游源码对照） |
| [game-version-migration-semantics.md](setup/game-version-migration-semantics.md) | 非签名断点：编译能过但行为变了（HitCount/Repeat 身份、升级审计、downgrade、CombatCardSelection、池槽位只许追加） |
| [ci-build.md](setup/ci-build.md) | CI 构建与打包（GitHub Actions 流水线） |
| [ci-build-package.md](setup/ci-build-package.md) | CI 打包发布流程 |
| [ci-build-pck.md](setup/ci-build-pck.md) | CI 导出 PCK 资源包 |

## 内容模块（导航页入口）

| 模块 | 入口 | 内容 |
|------|------|------|
| relic | [relic.md](relic/relic.md) | 自定义遗物（代码模板、稀有度、池、图标、本地化） |
| card | [card.md](card/card.md) | 自定义卡牌（构造函数、API 速查、卡池、肖像、本地化） |
| potion | [potion.md](potion/potion.md) | 自定义药水（属性、回调、图标、池、本地化） |
| enchantment | [enchantment.md](enchantment/enchantment.md) | 自定义附魔（回调、附魔、本地化、图标） |
| event | [event.md](event/event.md) | 自定义事件（选项、多页、先古之民、Patch、本地化） |
| power | [power.md](power/power.md) | 自定义能力（Buff/Debuff、属性、回调、本地化） |
| character | [character.md](character/character.md) | 自定义角色（卡池/遗物池/药水池、场景资源、注册） |
| monster | [monster.md](monster/monster.md) | 自定义敌怪 & 遭遇（状态机、AI 行为树、注册） |
| modifier | [modifier.md](modifier/modifier.md) | 自定义 Modifier（运行规则、Alignment、注册、效果实现） |
| orb | [orb.md](orb/orb.md) | 自定义球体（被动/激发、图标、精灵、随机池） |
| act | [act.md](act/act.md) | 自定义章节（地图背景、音乐、宝箱、房间配置） |
| pet | [pet.md](pet/pet.md) | 自定义宠物（固定不行动 AI、血条、场景） |
| resource | [resource.md](resource/resource.md) | 自定义资源（法力/怒气等 + 卡牌费用 + UI） |
| badge | [badge.md](badge/badge.md) | 自定义模组徽章（Badge 继承、图标、注册） |
| rest-site | [rest-site.md](rest-site/rest-site.md) | 自定义休息点选项（OptionId + OnSelect、TryModifyRestSiteOptions 注入） |
| pile | [pile.md](pile/pile.md) | 自定义牌堆（PileType 注入、CardPile 继承、注册、Patch） |
| reward | [reward.md](reward/reward.md) | 自定义奖励（RewardType 注入、序列化、示例） |
| energy | [energy.md](energy/energy.md) | 自定义能量（图标、类型、视觉效果） |

## 横切能力

| 模块 | 入口 | 内容 |
|------|------|------|
| harmony | [harmony.md](harmony/harmony.md) | Harmony 补丁模式（PatchCategory、安全、组织规范） |
| serialization | [serialization.md](serialization/serialization.md) | 序列化与注册（ModelDb、SavedProperty、InjectTypeIntoCache（≤0.112）、自动注册框架） |
| settings | [settings.md](settings/settings.md) | 设置界面（纯原生：Attribute + ConfigFile 持久化 + NSubmenu UI + 主菜单注入） |
| settings | [modconfig.md](settings/modconfig.md) | ModConfig 源码精读：Tab 注入转译 + 反射桥（生态可选） |
| baselib | [design-patterns.md](baselib/design-patterns.md) | 纯原生设计模式总纲（从 BaseLib 提炼，零第三方依赖） |
| multiplayer | [multiplayer.md](multiplayer/multiplayer.md) | 多人模式（约束声明、身份检查、网络消息、网络行动、阶段门控） |
| overlay | [overlay.md](overlay/overlay.md) | 游戏内 Overlay 渲染（光标/UI 覆写、单 DLL 源生成器坑） |
| ui | [ui.md](ui/ui.md) | 手牌/战斗 UI 覆写（布局/边界接管/多 mod 撞车） |
| run | [run.md](run/run.md) | Run 生命周期扩展（无尽循环/确定性种子/Interop/配置） |

## 生态参考（⚠️ 非主路线，写普通卡禁止调用其 API）

| 模块 | 入口 | 内容 |
|------|------|------|
| cardgen | [cardgen.md](cardgen/cardgen.md) | 程序化卡牌生成 & 组件 API（AutoAnthony 生态契约）：架构 / API / 运行时执行层 / 编辑器 / 平衡货币 / 愚者（Fool）词条 / v113→v115 集成变更 / v115 原生审计 |
