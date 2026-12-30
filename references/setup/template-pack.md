# dotnet new 模板打包（学自 ModTemplate-StS2）

> 学自 [Alchyr/ModTemplate-StS2](https://github.com/Alchyr/ModTemplate-StS2) 的 `Alchyr.Sts2.Templates` 模板仓库（NuGet 包 `Alchyr.Sts2.Templates`，版本基线 **2.5.4**，上游 `09487b2`）。
> 官方把「模组工程骨架」打包成 `dotnet new` 模板，一行命令生成新项目。纯原生路线可照搬这套机制打包自己的骨架。

## 章节导航

| 内容 | 文件 |
|------|------|
| 官方三套模板 + 纯原生落地 | 本文件 |
| template.json 详解（symbols/sourceName/打包使用） | [template-pack-json.md](template-pack-json.md) |

---

## 一、官方三套模板

三套模板默认都在 `.csproj` 引 `Alchyr.Sts2.BaseLib`（`Version="*"`），不需要 BaseLib 时按官方 README 说明从 `.csproj` 和模组清单 JSON 中移除依赖即可。

| 模板名 | 内容 | 适用 |
|--------|------|------|
| **Slay the Spire 2 Mod** | 最简空模组：MainFile + 空目录（ModAnalyzers 默认注释掉） | 最小验证 / 纯 Patch 模组 |
| **Slay the Spire 2 Content** | 内容模组：卡牌/能力/遗物基类 + 图片工具；**不绑角色** | 不加新角色、只往现有卡池加卡牌/遗物的 mod |
| **Slay the Spire 2 Character** | 角色模组：在 Content 基础上 + 角色类/三池 | 自创角色 |

### 卡牌基类与入池差异（2.5.4）

- **`CharModCard`（Character 模板）**：抽象基类自带 `[Pool(typeof(CharModCardPool))]`，子类继承即进本角色卡池，无需重复标注（原理见 [design-patterns-pooling.md](../baselib/design-patterns-pooling.md)）。
- **`ContentModCard`（Content 模板）**：基类**没有** `[Pool]`——因为它不固定属于某个角色池。2.5.4 已补 `using BaseLib.Utils;` 并在 XML 注释明确提示：新建的每张卡（或自定义子基类）要自行标 `[Pool]`（`PoolAttribute`），例如 `[Pool(typeof(IroncladCardPool))]` 进铁甲战士池，或指向自建池。
- **双尺寸卡面**：两者基类的肖像写法相同——`protected override PortraitPngPath`（大图，`big/`）+ `public override PortraitPath`（常规小图），不再覆写 `CustomPortraitPath`（避免小图被大图覆盖，详见 [card-portrait-sizes.md](../card/card-portrait-sizes.md)）。
- **新建卡牌方式**：在 Rider 里右键 `Cards` 文件夹用 `Custom Card` 文件模板新建 `.cs` 文件，会自动生成继承该基类的类；也可以手写类继承它。

### 模板目录结构（以 Content 为例）

```
content/ContentModTemplate/
├── .template.config/template.json   ← dotnet new 模板元数据（核心，见 template-pack-json.md）
├── ContentMod.csproj                 ← 生产级构建（含高级 Target，见 skeleton-build-targets.md）
├── Directory.Build.props             ← GodotPath / Sts2Path 手动覆盖
├── Sts2PathDiscovery.props           ← 跨平台自动探测游戏路径
├── export_presets.cfg                ← PCK 导出预设
├── project.godot                     ← Godot 项目标识
├── ContentMod.json                   ← 模组清单
├── ContentMod/                       ← 资源目录（只放资源，不编译）
│   ├── images/                       ← card_portraits/powers/relics/charui/...
│   └── localization/eng/             ← ancients/cards/powers/relics/card_keywords/characters/static_hover_tips.json
└── ContentModCode/                   ← 代码目录（MainFile + 各模型基类）
```

> ⚠️ 创建方案时必须勾选 **"Put solution and project in same directory"**：官方 README（2.5.4 起）给出两个原因——① Godot 按此目录布局直接识别项目；② Rider 的 `Custom Card` 等**文件模板**依赖该目录布局才能正确解析生成路径。不勾会两边都出问题。
> 注：三个模板从 NuGet 2.5.4 起随包附带并入库 `.editorconfig`（PR #23 合入，见 skeleton-directory.md）。

---

## 二、纯原生落地建议

- 先把纯原生骨架（`project-skeleton.md`）做成自己的模板仓库，`sourceName` 用项目代号，symbols 提供 `ModAuthor` + `NullableChecks` 两个参数即可
- `PublicizeSts` 参数对应纯原生方案 = 是否引 `Krafs.Publicizer`（见 skeleton-build-targets.md），默认 `false`（能不用就不用）
- 模板是**一次性脚手架**：生成后项目独立，模板仓库只负责"初版"；后续演进改项目，不改模板

---

## 演进路线

当前无模板打包（手动复制骨架）。做成 `dotnet new` 模板后，新模组一行命令生成，省掉复制 8+ 个配置文件的手工步骤。
