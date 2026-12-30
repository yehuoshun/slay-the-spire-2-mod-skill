# scripts/verify-docs — 文档验收门

> **给 agent 的硬约束（2026-12-30 用户定）**：agent 不在本地运行本验收门（避免下载 .NET SDK / `sts2.dll` / NuGet 包占用本机资源），测试统一在测试仓库 `sts2-mod-examples` 与主仓的 **GitHub Actions CI** 上跑，以云端 CI 绿为验收凭据。本命令供云端 CI 或人类开发者自行本机验证使用。

一条命令跑完 [LEARN.md](../../LEARN.md)「测试与验证流程」里能自动化的全部检查：

```powershell
dotnet msbuild scripts/verify-docs/VerifyDocs.proj -t:Verify
```

依次执行：

1. **真编译**：`dotnet build Sts2ModExamples.csproj -c Release`（示例仓库 `sts2-mod-examples`）
2. **API 白名单**：`python scripts/check-api.py`（示例代码用到的 API 必须都在白名单）
3. **导出 API 名单**：`scripts/api-dump` 读本机 `sts2.dll` 元数据 → `scripts/obj/sts2-api-sets.json`
4. **文档 API 自检**：`python scripts/doc-api-check.py <名单>`（扫 `references/` 代码块里的可疑调用）

全部通过时最后打印 `✅ 文档验收全部通过`，任一失败即非零退出。

## 前置与参数

- 本机装了 Slay the Spire 2（路径自动探测，见 `Sts2PathDiscovery.props`）
- 示例仓库默认在 `../sts2-mod-examples`
- 可选参数：
  - `-p:ExamplesDir=<示例仓库路径>`
  - `-p:Sts2Path=<游戏安装目录>`
  - `-p:Sts2DataDir=<含 sts2.dll 的目录>`（直接指定，CI 用这个）
  - `-p:PythonExe=<python 可执行文件>`
- Windows GBK 控制台下 `check-api.py` 打印 ✅ 会崩，验收门已强制 `PYTHONIOENCODING=utf-8`

## CI

`.github/workflows/docs-verify.yml` 在每次 push / PR 到 `main` 时跑同一条命令：checkout 本仓库 + `sts2-mod-examples`，从 `yehuoshun/STS2-ShunMod` 的 deps release 取 `sts2.dll` / `0Harmony.dll`，然后 `dotnet msbuild … -t:Verify -p:ExamplesDir=… -p:Sts2DataDir=… -p:PythonExe=python3`。`DEPS_VERSION` 需与示例仓库 `ci.yml` 保持一致。

## 注意

- 第 4 步是启发式扫描（只看代码块里的 `Class.Method(`），会有误报：目前已知 `Hook.AfterTurnEnd`（`harmony-attribute-patcher.md` 里 `#if STS2_107_1` 的版本差异注释，描述的是 0.107 的旧钩子名）。判断标准是有没有真实调用点，而不是条数是否为 0。
- `api-dump` 只做元数据 dump，不加载 sts2.dll，也不需要游戏运行。
- 这个验收门只覆盖「能自动化」的部分；BaseLib 这类第三方库的 API 无法在示例仓库里真编译验证（示例仓库刻意只依赖 `sts2.dll` + `0Harmony.dll`），仍需对照上游源码人工核对。
