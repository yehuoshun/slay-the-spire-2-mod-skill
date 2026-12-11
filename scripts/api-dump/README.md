# scripts/api-dump

只读 PE 元数据的 API 清单导出工具（不是游戏 mod，不引用 `sts2.dll`），给文档验收门与人工核对用：

```powershell
# 全部类型/成员（给人看，可 grep）
dotnet run --project scripts/api-dump -c Release -- "<游戏目录>/data_sts2_windows_x86_64/sts2.dll"

# 只看某个类型
dotnet run --project scripts/api-dump -c Release -- "<...>/sts2.dll" CardModel

# 只看某类型里的某个成员（第三个参数是成员名过滤）
dotnet run --project scripts/api-dump -c Release -- "<...>/sts2.dll" NHotkeyManager Hotkey

# 导出 doc-api-check.py 需要的 API 名单
dotnet run --project scripts/api-dump -c Release -- "<...>/sts2.dll" --out scripts/obj/sts2-api-sets.json
```

输出格式（`doc-api` 名单生成依赖它，别随便改）：

```
TYPE Full.Namespace.TypeName
  M MethodName(ParamType, ...) : ReturnType
  F FieldName
  P PropertyName
```

- 不加载 DLL、不执行游戏代码，只用 `PEReader` + `MetadataReader` 读元数据，所以不需要游戏运行、也不需要 GodotSharp。
- 给 `--out` 时标准输出保持安静（验收门里不刷屏），只往 stderr 打一行统计。
