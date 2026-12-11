# 自定义角色：纯原生一键注册

## 进阶：纯原生一键注册

> 从 BaseLib 提炼，零第三方依赖。用 `[RegisteredCharacter]` 标记 + 反射在 Patch 里统一注册角色及其关联池，替代逐个手写。

```csharp
[AttributeUsage(AttributeTargets.Class, AllowMultiple = false)]
public sealed class RegisteredCharacterAttribute : Attribute { }

[HarmonyPatch(typeof(ModelDb), nameof(ModelDb.AllCharacters), MethodType.Getter)]
public static class AllCharactersPatch
{
    private static void Postfix(ref IEnumerable<CharacterModel> __result)
    {
        var registered = Assembly.GetExecutingAssembly().GetTypes()
            .Where(t => t.GetCustomAttribute<RegisteredCharacterAttribute>() != null)
            .Select(t => (CharacterModel)Activator.CreateInstance(t)!);
        __result = __result.Concat(registered);
    }
}
```

```csharp
[RegisteredCharacter]
public class MyCharacter : CharacterModel { ... }   // 自动注册
```

> 角色的卡池/遗物池/药水池由角色类自身的 `CardPool` / `RelicPool` / `PotionPool` 属性关联，无需额外注册。

## 反向补丁：只想拿「纯原生角色」（v3.4.9）

写「以原生角色为准」的逻辑（排序、图鉴过滤、遍历原生按钮）时，上面的 Postfix 让 `ModelDb.AllCharacters` 已经含自定义角色，直接遍历就会把 mod 角色也算进去。BaseLib v3.4.9 的解法是给同一个 getter 再打一个 **ReversePatch**，把原生方法体复制出来当普通方法调用：

```csharp
[HarmonyPatch]
public static class BaseContent
{
    [HarmonyPatch(typeof(ModelDb), nameof(ModelDb.AllCharacters), MethodType.Getter)]
    [HarmonyReversePatch]
    public static IEnumerable<CharacterModel> BaseCharacters()
        => [ModelDb.Character<Ironclad>(), ModelDb.Character<Silent>(),
            ModelDb.Character<Regent>(), ModelDb.Character<Necrobinder>(),
            ModelDb.Character<Defect>()];   // 兜底实现体：ReversePatch 不会执行它，但必须能编过
}
```

- **ReversePatch 是「只打补丁不执行」**：方法体被 Harmony 替换成原生实现的副本，所以调用 `BaseContent.BaseCharacters()` 拿到的是**未被任何 Postfix 修改**的原始结果；写的方法体本身永远不会跑，但返回类型/表达式必须可编译。
- 同一个方法可以同时被正向 Postfix（加自定义）与反向 ReversePatch（拿原生）使用，两者互不干扰。
- 典型用途：图鉴过滤器排序（先按原生角色顺序排，再把自定义角色插到末尾）、需要「原生池」的成就/统计、只遍历原生角色的 UI 逻辑。
- 纯原生等价物：不想要 BaseLib 也可以自己声明 ReversePatch，只需要 `HarmonyLib` 本身。

## 角色超过 8 个：选人界面改横向滚动（BaseLib v3.4.9）

原版选人界面一行只摆得下固定数量的头像，角色一多就挤爆/溢出。BaseLib 的做法是数一遍总按钮数，超阈值就把按钮容器换成横向滚动容器：

```csharp
private const int VisibleButtons = 8;
private static readonly int ButtonCount =
    ModelDb.AllCharacters.Count(c => c is not CustomCharacterModel { HideFromVanillaCharacterSelect: true }) + 1; // +1 = 随机按钮
private static readonly bool ScrollEnabled = ButtonCount >= VisibleButtons;

// TargetMethods：NCharacterSelectScreen._Ready + Dread/Blitz 屏的 _Ready（TryGetType() 判空）
[HarmonyPrefix]
static void AdjustCharSelectButtons(Node __instance)
{
    if (!ScrollEnabled) return;
    var selectButtons = __instance.GetNode<Control>("CharSelectButtons");
    var buttonContainer = selectButtons.GetNode<Control>("ButtonContainer");
    var horizontalScroll = NHorizontalScrollContainer.Create("CharSelectButtons", buttonContainer,
        control => control.Size = control.CustomMinimumSize = new(Math.Min(116f * ButtonCount, 1800f), 200));
    selectButtons.ReplaceBy(horizontalScroll);
    horizontalScroll.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.CenterBottom, Control.LayoutPresetMode.KeepSize);
    buttonContainer.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopLeft, Control.LayoutPresetMode.KeepSize);
    selectButtons.QueueFree();
}

[HarmonyPostfix]   // 改完结构还要修鼠标/焦点行为
static void AdjustMouseBehavior(Node __instance)
{
    if (!ScrollEnabled) return;
    if (__instance.GetNode("CharSelectButtons") is not NHorizontalScrollContainer scroll) return;
    var buttonContainer = scroll.GetNode<Control>("ButtonContainer");
    scroll.CallDeferred(Node.MethodName.SetProcessInput, false);   // 关掉滚动容器自己的输入
    foreach (var b in buttonContainer.GetChildren().OfType<NCharacterSelectButton>())
        b.MouseFilter = Control.MouseFilterEnum.Pass;               // 让点击穿透到按钮
    scroll.InitFocusScrolling();                                   // 手柄/键盘焦点滚动
}
```

要点：

- **按钮数要算上随机按钮**（`+1`），否则刚好 8 个角色时不触发滚动。
- **先换节点再调锚点**：`ReplaceBy` 之后原节点已脱离树，锚点要设在新的滚动容器上；最后 `QueueFree()` 旧容器，别直接 `Free()`（可能还在信号回调里）。
- **宽度封顶**：`Math.Min(116f * ButtonCount, 1800f)`，角色再多也不会撑出屏幕，剩下的靠滚动。
- **`CallDeferred` 而不是直接调**：`_Ready` 期间节点还没完全进树，输入处理要延后一帧关。
- **多套选人屏共用同一段逻辑**：把所有 `_Ready` 收集到 `TargetMethods()` 里统一打，别复制三份补丁；`TryGetType()` 返回 null 说明该模式不存在（版本差异），跳过即可。
- 纯原生可复用：`ReplaceBy` 是 **Godot 4.2+ 原生 `Node` 方法**（`node.ReplaceBy(newNode)` 把 newNode 放进父节点同一位置、把子节点搬过去，**旧节点不会自动释放**，所以后面必须自己 `QueueFree()`）；`NHorizontalScrollContainer` 是 BaseLib 自己写的控件（`BaseLibScenes/NHorizontalScrollContainer.cs`，内部 `Create(name, contents, setupPositionAndSize)` + 鼠标拖动/滚轮/手柄焦点滚动），纯原生要么自己写一个类似的 `Control`，要么直接用 Godot 原生 `ScrollContainer`（水平滚动 + `HorizontalScrollMode`）。



