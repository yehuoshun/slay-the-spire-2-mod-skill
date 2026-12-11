# 多版本兼容工程化与补丁韧性（BaseLib v3.4.8/v3.4.9 提炼）

> 游戏 beta 与 main 长期并行，签名各差一个参数；一份 mod 要同时吃两套接口。BaseLib v3.4.8 的 57 个提交里约三分之一是这类工程化工作，全部可移植到纯原生。
> 转到纯原生时不需要它的任何 dll，只需要抄这套「分档 + 兜底 + 不崩」的结构。
> v3.4.9（ded1337，2026-11-29）只做增量：又加了三组兼容包装、把兼容层的「怎么拿到」放宽成工程或 DLL 二选一。

## 一、把兼容层拆成独立程序集

最容易被打穿的是「直接实现游戏接口/继承游戏 UI 基类」的那一层：接口签名一变，整个 mod 加载期就崩。BaseLib 的做法是把这层拆成独立程序集 `BaseLibCompatibilityHelper`，游戏再变只重编这一个小 dll：

```xml
<!-- v3.4.9：工程在就引用工程，否则退到现成 DLL（libs/ 或 local.props 的 CompatHelperDll） -->
<PropertyGroup>
  <CompatHelperProject>..\BaseLibCompatibilityHelper\BaseLibCompatibilityHelper.csproj</CompatHelperProject>
  <CompatHelperDll Condition="'$(CompatHelperDll)' == ''">$(MSBuildProjectDirectory)\libs\BaseLibCompatibilityHelper.dll</CompatHelperDll>
</PropertyGroup>
<ItemGroup Condition="Exists('$(CompatHelperProject)')">
  <ProjectReference Include="$(CompatHelperProject)" Private="false"/>
</ItemGroup>
<ItemGroup Condition="!Exists('$(CompatHelperProject)') and Exists('$(CompatHelperDll)')">
  <Reference Include="BaseLibCompatibilityHelper"><HintPath>$(CompatHelperDll)</HintPath><Private>false</Private></Reference>
</ItemGroup>
<Target Name="CheckCompatHelper" BeforeTargets="BeforeBuild" Condition="!Exists('$(CompatHelperProject)') and !Exists('$(CompatHelperDll)')">
  <Error Text="…Add it, or place the compiled DLL at libs/…, or set CompatHelperDll in local.props."/>
</Target>
```

`Private="false"` = 不把它的 dll 复制进输出（两个 mod 各自部署，避免同名 dll 打架）；消费方在自己 `manifest.json` 里声明依赖，只要求存在、不锁版本：`"dependencies": [{"id": "BaseLibCompatibilityHelper", "min_version": "0.0.0"}]`；`.sln` 里同时挂两个工程一起编。

- **二选一的分支写法**：`Exists()` 条件写在 `ItemGroup`/`Target` 上，缺一个就在编译前用 `<Error>` 明确报错，而不是让编译器抛一堆找不到类型的错。`libs/` 进 `.gitignore`、路径进 `local.props.template` 注释——贡献者不必拉私有子模块也能编。
- **纯原生对应物**：你自己的 mod 没有独立兼容程序集时，等价做法是把「跨版本签名差异」收敛到一个静态类里（见 §三），别把版本判断散进业务代码。

## 二、按游戏版本分档打补丁

`BetaMainCompatibility.Version` 是 `Lazy<SemanticVersion>`，取 `ReleaseInfoManager.Instance.SemVer`，异常或为空时回退 `999.999.999`（当作"太新"，走最新分支）。三段式判据：

```csharp
if (BetaMainCompatibility.Version.LessThanOrEqual(OldestVersion))     { /* 0.109.999 及更旧 */ }
else if (BetaMainCompatibility.Version.LessThanOrEqual(OldBetaVersion)) { /* 0.111.999 过渡档，标 [Obsolete] */ }
else                                                                   { /* 当前档 */ }
```

**铁律：目标方法找不到时只 `Logger.Warn($"Unable to find target method for patching … for game version {Version}")` 然后 `return`，绝不抛**——游戏小版本更新不该让玩家看到崩溃。

**何时删**：标了 `[Obsolete("No longer differs between main and beta.")]` 的兼容包装，在 beta 合入 main 后立刻删（BaseLib 这次就删掉了 `CombatStateWrapper` 整类）；按版本分档的补丁则留到 `min_game_version` 抬过那一档为止。

## 三、补丁目标的多签名兜底

显式 `TargetMethod()` 比 `nameof` 更抗改名，重载变动用 `??` 串起来：

```csharp
[HarmonyPatch]
public static class TweenPatch
{
    private static MethodBase TargetMethod() =>
        typeof(CardPileCmd).DeclaredMethod("GetTweenForCardsChangingPiles", [typeof(IEnumerable<CardPileAddResult>)])
        ?? typeof(CardPileCmd).DeclaredMethod("GetTweenForCardsChangingPiles", [typeof(IEnumerable<CardPileAddResult>), typeof(bool)]);
}
```

其它同类手法：构造器用 `typeof(NetHostGameService).GetDeclaredConstructors().Single()`；静态字段改按对象取时，用一层包装函数抹平（0.113 把 `CardSelectCmd.Selector` 改成按玩家查，包装里统一走 `CurrentCardSelector(player)`）。

**反面教材**：BaseLib 自己在 `NetClientCustomMessagePatches.TargetMethod` 里复制粘贴写成了 `NetHostGameService`，而 Postfix 首个参数是 `NetClientGameService` → 客户端那条注册静默失效、没有任何报错。目标类型与 Postfix 参数类型必须逐个对齐，抄改后一定复核。

## 四、transpiler 要「插入」不要「替换」

自定义牌堆要让「往自定义堆里加卡」也走过场动画，就得在 `CardPileCmd.Add` 的两个 transpiler 里改 `PileTypeExtensions.IsCombatPile()` 的判断结果。第一版直接替换指令的 operand：

```csharp
instruction.operand = extraCheckMethod;   // ❌ 原生调用结果被抹掉
```

后果是**别人基于该调用打的补丁全部失效**。改用 `Dup` 保留原结果再与自己的判定或起来：

```csharp
if (code[i].Calls(original))
{
    code.Insert(i++, new CodeInstruction(OpCodes.Dup));
    code.Insert(++i, new CodeInstruction(OpCodes.Call, extraCheck));
}
// [MethodImpl(MethodImplOptions.NoInlining)]
// private static bool IsCombatPileForTransition(PileType pileType, bool wasCombatPile)
//     => CustomPiles.IsCustomPile(pileType) || wasCombatPile;
```

`NoInlining` 是必须的（否则 JIT 可能内联后 IL 指纹对不上）。还要注意**安装时机**：transpiler 在 `PatchAll` 里比 prefix 先装上，原生 enum 内联检查会挡住后注册的内容，所以补丁里要显式查自己的注册表而不是依赖别人的 prefix。

## 五、反射与类型解析的回退

- `Type.GetType($"{typeName}, sts2")` 在「程序集在、类型不在」时**返回 null 而不是抛异常**，只写 `catch` 的回退分支永远进不去 → 必须 `?? AccessTools.TypeByName(typeName)`。
- 泛型互操作：`MakeGenericMethod` 之前比对泛型参数个数，`if (!target.IsGenericMethodDefinition || target.GetGenericArguments().Length != genericTypes.Length) continue;`，否则遇到同名的非泛型重载直接炸。

## 六、破坏性变更清单（v3.4.7 → v3.4.8 实测）

| 被删/被改 | 替代写法 |
|---|---|
| `CombatStateWrapper` 整类 | 直接用 `Creature.CombatState`（`ICombatState?`）；`HealthBarForecastContext.CombatState` 类型随之从 `CombatStateWrapper?` 变 `ICombatState?`，record struct 本体没变，重编即可 |
| `CommonActions.Apply<T>` / `ApplySelf<T>` 的无上下文重载 | 必须传 `PlayerChoiceContext`，手上没有就 `new ThrowingPlayerChoiceContext()`（明确暴露"这里不该有选择"） |
| `GetBaseValueForIConvertible` 不可覆写 | 自定义 var 改在 `UpdateCardPreview` 里 `BaseValue = NumericValue;` |
| `CardModifier` 没有占位模型 | 存档里已卸载 mod 的 modifier 用 `GetByIdOrNull<AbstractModel>(Id) as CardModifier` 单条丢弃，别让 `GetById<T>` 抛 `ModelNotFoundException` 毁掉整份存档读取 |

## 七、v3.4.9 的兼容包装写法（纯原生可抄）

同一件事在 v3.4.9 里被抽成了统一的「主签名 + 索引数组 + 回退签名」三段式（`Utils/BetaMainCompatibility.cs`）：

```csharp
public static void RemoveHotkeyPressedBindingCompatibility(
    this NHotkeyManager hotkeyManager, string hotkey, Node owner, Action action)
    => VariableMethod(
        (typeof(NHotkeyManager), nameof(NHotkeyManager.RemoveHotkeyPressedBinding),
            new[] { typeof(string), typeof(Node), typeof(Action) }, new[] { 0, 1, 2 }),   // 新签名
        (typeof(NHotkeyManager), nameof(NHotkeyManager.RemoveHotkeyPressedBinding),
            new[] { typeof(string), typeof(Action) }, new[] { 0, 2 }));                    // 旧签名
```

要点：

- **索引数组 `[0, 2]` 是「从新签名参数里挑哪些传给旧签名」**：`owner` 是新加的参数，旧签名没有它，所以旧调用要把它跳掉；不是简单的「去掉最后一个参数」。
- 参数只是变多、类型没变时才适用；参数类型换了要另写分支。
- 包装方法本身要有默认值（`long sequence = 0`），让调用方不用关心版本差异。
- 实战判据：本机游戏 v0.113.1 的 `NHotkeyManager` 只有 `PushHotkeyPressedBinding(String, Action, Int64)` / `RemoveHotkeyPressedBinding(String, Action)`，没有 owner `Node` 重载，也没有 `CardModel.UpgradeInternal(bool)`——这些包装是为**更新的游戏版本**准备的，在旧版上会自动走 fallback。
- 纯原生等价物：自己写一个 `static class Sts2Compat`，把「同一方法的多签名」收敛进去，业务代码只调 `Sts2Compat.Xxx(...)`；找不到任何签名时抛带方法名与期望参数列表的异常，别静默吞掉。

## 演进路线

- 当前：分档补丁 + 多签名兜底 + 找不到就 Warn 退场，已成为各模块 Harmony 文档的默认写法
- 下一致命场景：自定义枚举值（`PileType`/`CardKeyword`）跨版本存档稳定性仍未验证，涉及存档时优先用字符串 id
