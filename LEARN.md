# 学习流程

当老板说"学习"或发来教程链接时，按以下流程执行：

---

## 学习步骤

0. **查 LEARNED.md** — 目标仓库是否已学？已学只跟进增量（git fetch + diff），未学才完整学习（详见 LEARNED.md 前置步骤）

1. **读内容** — 读老板发的链接/文档/代码
2. **提炼关键知识** — 提取可复用的代码模板、API 用法、常见坑
3. **写 references** — 创建 `references/<模块>/<模块>.md`，结构：
   - 概述
   - 代码模板（标注引用来源）
   - API 速查
   - 常见问题
   - 超过 4000 字符时按章节拆分为 `xx-*.md` 子文件，主文件保留导航表（字符数按 `wc -m` 统计，含空格换行；中文 1 字 = 1 字符，勿用 `wc -c` 字节数误判）
4. **标注演进路线** — 当前方案如果还有更优方案（如硬注册 → 一键注册），在末尾用 ## 演进路线 注明，方便后期替换
5. **更新 SKILL.md** — 参考资料表加新行
6. **更新 README.md** — 状态列表勾选 + 鸣谢追加
7. **更新** — 新学内容直接写入 `references/<模块>/<模块>.md` 或对应子文件，审查通过后更新导航页为最新版
8. **commit + push**
9. **测试验证** — 测试只在测试仓库 [sts2-mod-examples](https://github.com/yehuoshun/sts2-mod-examples) 的 GitHub Actions CI 上跑（真编译 + 白名单 + 本地化校验），配合主仓 `Docs Verify` CI 验收；**禁止在本地为测试下载 .NET SDK / `sts2.dll` / NuGet 缓存跑 `VerifyDocs.proj` 或编译探针占用本机资源**（用户 2026-12-30 明确的硬约束）。**给出答复前确认云端 CI 绿，不是答复之后补**；`cardgen` 例外，CI 靠反射探针快照兜底（见下「测试与验证流程」例外段）
10. **同步备份仓库** — 主仓库 commit 后，把 `references/` 增量同步到 [slay-the-spire-2-mod-skill-archive](https://github.com/yehuoshun/slay-the-spire-2-mod-skill-archive)（见下）

---

## 测试与验证流程

> **闭环**：skill 文档（唯一创作源）→ sts2-mod-examples 可编译示例 → CI 真编译 → 报错回流修文档。
> 文档里的任何 API/签名，示例仓库编译不过 = 文档有问题（2026-10-02 起强制执行，当天靠此抓到 10+ 处编造 API）。

1. **改文档** — 新增/修改 references 模块内容
2. **同步示例** — 在 `sts2-mod-examples/Sts2ModExamplesCode/<模块>/` 补/改对应示例：
   - 新 API 必须有示例类覆盖（类型/方法逐条对照 `sts2-res/src/`）
   - 修改的 API 更新示例调用
3. **只在测试仓库 CI 跑测试（硬约束，用户 2026-12-30 定）** — 测试在测试仓库 `sts2-mod-examples` 的 GitHub Actions 上进行，**agent 禁止在本地为测试跑 `dotnet build` / `VerifyDocs.proj` / 本地编译探针，也不为测试下载 .NET SDK、游戏 `sts2.dll` 或 NuGet 缓存占用本机资源**。`scripts/verify-docs/VerifyDocs.proj` 只给云端 CI（或人类开发者自己本机验证时）使用：
   - 测试仓 `ci.yml` 触发条件：`push` 到 `main`、`pull_request` 到 `main`、`workflow_dispatch`（只推 feature 分支**不会**触发 `ci.yml`）
   - 想先过 CI 再合测试仓 `main` 就开 PR 到 `main` 触发 `pull_request`；也可推分支后合入 `main`，但必须立刻盯 `main` 上的 `CI Build` 绿
4. **push → 观察云端 CI** — push 后 GitHub Actions 在云端跑：dotnet build（真编译）+ ModAnalyzers + 白名单 + 本地化 JSON 校验；主仓 `main` 的 push/PR 自动跑 `Docs Verify`（云端 checkout 测试仓 `main` 跑同一套真编译 + 白名单 + 文档 API 自检）
5. **CI 全绿才算完** — 以 GitHub Actions 上的 `CI Build`（测试仓）与 `Docs Verify`（主仓）全绿为验收凭据，不拿本地编译输出顶替；编译报错 → 按错误修正示例（或修正文档）→ 重推，直到绿色
6. **示例里踩的坑必须回流** — 真编译暴露的文档 bug/签名差异，当天修进 references + SKILL.md/README 同步

> 覆盖矩阵见 sts2-mod-examples README「覆盖内容」表。新增模块示例时同步更新该表。

> **cardgen（生态参考模块）的双轨验证与纯原生隔离。** `Sts2ModExamples` 的产物契约是「**纯原生，只引用 `sts2.dll` + `0Harmony.dll`**」（GodotSharp 由 `Godot.NET.Sdk` 提供），主项目永远不引用 `AutoAnthony.dll`；MonoMod 对照示例默认关闭。AutoAnthony（第三方工坊 mod）的 API 签名校验**只**放在测试仓库独立工程 `CardgenCheck/CardgenCheck.csproj` 中：
>
> - `CardgenCheck/` 两个文件：`CardgenTinkeringFlow.cs`（`CardTinkeringApi` + `AutoAnthonyEditorApi`）与 `CardgenPackageRegistration.cs`（组件包注册、运行时/展示/关键词路由、外部角色、原生分解等）
> - **物理隔离**：`Sts2ModExamples.csproj` 显式 `<Compile Remove="CardgenCheck/**/*.cs" />`；校验工程不引用主项目、不被主项目引用、不 `CopyToModsFolder`、**不参与 CI**，因此主 DLL 的 AssemblyRef 不会出现 `AutoAnthony`
> - 只有显式构建 `dotnet build CardgenCheck/CardgenCheck.csproj -v m`（必要时加 `-p:AutoAnthonyDir=<工坊目录>`）时，才在该独立工程里以 `<Reference Include="AutoAnthony" Private="false">` 对本机 `AutoAnthony.dll` 做编译期签名检查；找不到 DLL 就整体跳过编译项
> - **真编译判据看日志**：出现 `[cardgen-check] 已找到 AutoAnthony.dll（…）→ 真编译校验参与构建` 才算真编译；出现 `[cardgen-check] 未找到 AutoAnthony.dll → 跳过（未装工坊 mod；这不等于验证通过）` 只是“没验”，不能报绿
> - 任何机器（含 CI）都能跑的独立探针：`scripts/cardgen-probe/`（`dotnet run -c Release -- --out dump.txt` 后与 `snapshot-<版本>.txt` diff），把 API 面与 `references/cardgen/*.md` 的签名/版本矩阵逐条对；前提仍是探针目标 DLL 版本与文档基线一致
>
> **基线诚实口径**：`CardgenCheck/README.md` 当前记录的编译基线是 **AutoAnthony 0.3.165**；而 `scripts/verify-docs/VerifyDocs.proj` 与 GitHub `Docs Verify` 只验纯原生主项目、白名单和文档 API 自检，**不会替你跑 `CardgenCheck`**。文档升到更新的 AutoAnthony 版本时，源码 diff/文档审计与 v0.3.165 DLL 编译都不能冒充新版本 DLL 真编译；要声明新版本真编译通过，必须在本机同时具备匹配的游戏 `sts2.dll` 与该版本 `AutoAnthony.dll` 跑 `CardgenCheck.csproj`。
>
> 2026-11-20 首跑探针与 0.3.165 DLL 真编译曾抓到历史文档真错：`CardTinkeringApi.AnalyzeAtX(GeneratedCard, int resolvedX, bool balancedValues = true)` 被写成第三参 `CardTinkeringEvaluationOptions? options = null`；`CardTinkeringApi.Valid` 只在源码快照存在、未进 0.3.165 包；record 位置参数在元数据里是 PascalCase 而普通类/结构参数是 camelCase（写反报 `CS1739`）；`AutoAnthonyEditorApi` 的命名空间是 `AutoAnthony`，不是所在目录名 `ChaosMode`。（这些是 0.3.165 历史基线结论，不能外推到新版本。）
>
> **教训：主项目 `dotnet build` 全绿只证明纯原生示例没坏，不证明 AutoAnthony 生态契约没坏。** 没有 `CardgenCheck.csproj` 的“已找到目标版本 AutoAnthony.dll”编译日志和匹配版本探针结果，就明确写「未做该版本 DLL 真编译」。
>
> **与「测试只在测试仓 CI」硬约束的关系**：`CardgenCheck.csproj` / `cardgen-probe` 属于**人类开发者本机已装对应 SDK 与匹配版本 `AutoAnthony.dll` 时**的验证手段；agent 不自行下载 SDK / `sts2.dll` / `AutoAnthony.dll` 在本地跑它们来补真编译。缺条件时直接按上面口径写明「未做该版本 DLL 真编译」，不硬凑本地编译。

> **本机环境实测备忘（供特殊场景/人类排查参考，不改变「agent 测试只在测试仓 CI」硬约束）**：
> - **本机无全局 `dotnet`**：默认 PATH 里没有 `dotnet`，不要假设 `dotnet build` 能直接跑，也不要为了跑测试去下载便携 SDK。
> - **Windows 原生程序路径参数**：若确需调用原生 `dotnet.exe` / 编译工具传环境变量或路径，必须用 `D:/...` Windows 形式，禁止 MSYS `/d/...`（会被原生程序拼成 `D:\d\...` 报 `UnauthorizedAccessException`）。
> - **GitHub Release 下载与查 CI**：本机代理 `http://127.0.0.1:3067` 拉 GitHub Release 大文件曾卡死无进度，`curl --noproxy '*'` 直连可秒下（STS2 官方包直连快）。本机未装 `gh` CLI，查 Actions 结果直接用公开 REST API `curl --noproxy '*' https://api.github.com/repos/<owner>/<repo>/actions/runs?branch=main` 解析 JSON 即可，不必装工具。
> - **OCR 扩展名盲区**：`ocr delegate preview` 把 `.md` 归为 `unsupported_ext`（只把 `.cs`、`.json` 等列为 reviewable），因此纯文档改动审查以文档自审 + 云端 CI 为准，并在报告「未覆盖项」写明 `.md` 未进 OCR 规则审查。

---

## 备份仓库同步流程

> 备份仓库 = 主仓库 `references/` 的只读镜像 + 旧版归档（v1/v2/v3/v4 目录）。主仓库是唯一创作源，archive 只做同步。**只同步 `references/` + `SKILL.md`，其余文件（LEARN.md/LEARNED.md/README.md 等）一律不同步**。

```bash
# 1. 克隆两个仓库（若本地没有）
git clone git@github.com:yehuoshun/slay-the-spire-2-mod-skill.git
cd slay-the-spire-2-mod-skill-archive
# 2. 整目录同步 references（缺的复制、内容变化的覆盖；⚠️ 必须排除 v*/ 归档目录，否则 --delete 会误删 v1-v4 旧版，历史教训：9dbbda8 误删）
rsync -a --delete --exclude='v*/' ../slay-the-spire-2-mod-skill/references/ references/
# 3. SKILL.md 同步（参考资料表/硬规则变化要跟上；LEARN.md/LEARNED.md 不同步）
cp ../slay-the-spire-2-mod-skill/SKILL.md .
# 4. 不动 README.md —— archive 版是定制存档说明，不能覆盖
# 5. commit + push
git add -A
git commit -m "feat: 同步主仓库 <commit> — <改动概要>"
git push origin main
```

### 注意

- archive 的 `references/<模块>/v1|v2|v3|v4/` 是旧版本归档，**保留不动**（`rsync --delete` 会删多余文件，但 v1-v4 与主仓库不重复，不受影响；主仓库无对应目录时删掉 archive 中已废弃的模块文件即可）
- **大改前先留档（硬规则）**：模块内容结构性大改（API 校正 / 方案转正 / 文件拆分）前，先把 archive 中该模块当前版复制为 `v<N+1>`（全库统一递增：当前 v4 → 下次 v5），再同步新内容；小改动靠 git 提交 diff 记录即可（“备份旧的”二选一：vX 留档 或 git diff）
- 主仓库 push 后**必须**同步 archive，两个仓库才算完事（历次都是先主仓后备份）
- README.md / CHANGELOG.md 只在 archive 维护，主仓库的版本不同，禁止互相覆盖
- 沙箱无 rsync 时用 python 脚本对比复制（缺的复制、差异覆盖）→ 已固化 `scripts/sync_archive.py`（自动跳过 v*/ 归档目录）

## 重要

- 当前学的方案可能不是最优解，后面学到更好的要在 reference 末尾加「演进路线」说明
- 不要为了追求完美跳过当前学习，先学再优化

---