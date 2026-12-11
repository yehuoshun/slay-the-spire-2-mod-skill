# 设置界面：UI 生成与主菜单注入

> 纯原生方案。灵感来源：BaseLib `NModConfigSubmenu`。

## 1. 自研子菜单（继承游戏原生 NSubmenu）

反射遍历配置属性，按 [ConfigSection] 分组动态生成控件（bool→CheckButton，double→HSlider+数值）：

```csharp
using Godot;
using System.Reflection;
using MegaCrit.Sts2.Core.Nodes.Screens.MainMenu;

public partial class NModConfigSubmenu : NSubmenu
{
    private VBoxContainer _content = null!;
    protected override Control? InitialFocusedControl => _content;

    public override void _Ready()
    {
        base._Ready();
        BuildUI();
    }

    private void BuildUI()
    {
        _content = new VBoxContainer { CustomMinimumSize = new Vector2(600, 400) };
        var scroll = new ScrollContainer();
        scroll.AddChild(_content);
        AddChild(scroll);

        string? currentSection = null;
        foreach (var prop in typeof(MyModConfig).GetProperties())
        {
            var sectionAttr = prop.GetCustomAttribute<ConfigSectionAttribute>();
            if (sectionAttr != null && sectionAttr.Name != currentSection)
            {
                currentSection = sectionAttr.Name;
                _content.AddChild(new Label { Text = $"[b]{currentSection}[/b]" });
            }

            if (prop.PropertyType == typeof(bool))
            {
                var check = new CheckButton
                {
                    Text = prop.Name,
                    ButtonPressed = (bool)prop.GetValue(null)!,
                };
                check.Toggled += on => prop.SetValue(null, on);
                _content.AddChild(check);
            }
            else if (prop.PropertyType == typeof(double))
            {
                var attr = prop.GetCustomAttribute<ConfigSliderAttribute>() ?? new();
                var slider = new HSlider
                {
                    MinValue = attr.Min, MaxValue = attr.Max, Step = attr.Step,
                    Value = (double)prop.GetValue(null)!,
                };
                slider.ValueChanged += v => prop.SetValue(null, v);
                _content.AddChild(slider);
            }
        }

        var save = new Button { Text = "Save & Close" };
        save.Pressed += () => { ModConfigStorage.Save(); Visible = false; };
        _content.AddChild(save);
    }
}
```

## 2. 注册进主菜单（两个 Harmony Patch）

```csharp
using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Nodes.GodotExtensions;      // NClickableControl
using MegaCrit.Sts2.Core.Nodes.Screens.MainMenu;

[HarmonyPatch(typeof(NMainMenuSubmenuStack), nameof(NMainMenuSubmenuStack.GetSubmenuType), typeof(Type))]
public static class InjectModConfigSubmenuPatch
{
    public static bool Prefix(NMainMenuSubmenuStack __instance, Type type, ref NSubmenu __result)
    {
        if (type != typeof(NModConfigSubmenu)) return true;
        var menu = new NModConfigSubmenu { Visible = false };

        __instance.AddChild(menu);
        __result = menu;
        return false;   // 跳过原生查找
    }
}

[HarmonyPatch(typeof(NMainMenu), nameof(NMainMenu._Ready))]
public static class InjectMainMenuButtonPatch
{
    public static void Postfix(NMainMenu __instance)
    {
        var settingsButton = __instance.GetNodeOrNull<NMainMenuTextButton>(
            "MainMenuTextButtons/SettingsButton");
        if (settingsButton == null) return;

        var modButton = (NMainMenuTextButton)settingsButton.Duplicate();
        modButton.Name = "ModConfigButton";
        modButton.Connect(NClickableControl.SignalName.Released, Callable.From(
            new Action<NButton>(_ => __instance.SubmenuStack.PushSubmenuType<NModConfigSubmenu>())));
        settingsButton.AddSibling(modButton);
        modButton.SetLocalization("MYMOD-MOD_CONFIGURATION");
    }
}
```

## 3. 本地化

按钮文字：`SetLocalization(key)` 查 **main_menu_ui** 表（`LocString("main_menu_ui", key)`），mod 本地化文件加：

```json
{ "MYMOD-MOD_CONFIGURATION": "模组设置" }
```

## 4. mod 列表搜索框（BaseLib v3.4.9 增量）

mod 一多，设置里的 mod 列表就翻不动。v3.4.9 在列表上方加了一个 `NMegaLineEdit` 过滤框，整体是纯 Godot 控件逻辑，可直接移植：

```csharp
private const float FilterHeight = 64f;
private const float FilterInset = 8f;
private NMegaLineEdit _modListFilter = null!;
private readonly Dictionary<string, ModConfig?> _modEntries = new();

// 建框：宽度扣掉滚动条与两侧内边距，列表整体下移一个框高
_modListFilter = new NMegaLineEdit
{
    PlaceholderText = LocString.GetIfExists("settings_ui", "BASELIB-MOD_CONFIG_SEARCH_PLACEHOLDER") ?? "Search mods...",
    ClearButtonEnabled = true,
};
_modListFilter.TextChanged += _ => UpdateModFilter();
_modListFilter.TextSubmitted += _ => FirstModButton()?.GrabFocus();

// 重建列表：大小写不敏感包含匹配；空结果给占位 Label，别留空白
foreach (var (title, config) in _modEntries)
    if (filterText.Length == 0 || title.Contains(filterText, StringComparison.OrdinalIgnoreCase))
        AddModButton(config);

// 焦点接力：框 ↔ 列表首尾互相设 FocusNeighborTop/Bottom，键盘才走得通
```

要点：

- **重建而不是隐藏**：过滤时先 `RemoveChild` + `QueueFree` 旧按钮再按过滤结果重建，避免隐藏节点仍参与焦点遍历；重建后重新套用当前高亮项（`SetHighlightedModButton(config, instant: true)`）。
- **焦点不能丢**：重建前若焦点在列表里，先把它移到过滤框；`GetModListFocusTarget()` 统一返回「当前高亮按钮 ?? 第一个按钮 ?? 过滤框」，`InitialFocusedControl` 与返回键都走它。
- **Esc 语义**：过滤框有文字时 Esc 只清空文字并 `AcceptEvent()`，不退出子菜单；文字为空才让原生返回逻辑接管。
- **数据源**：`ModConfigRegistry.GetAll().Where(m => m.VisibleInModList)`，用显示标题做字典键，过滤与按钮一一对应。
- 本地化键照旧放 `settings_ui` 表：`BASELIB-MOD_CONFIG_MODS_TITLE`、`BASELIB-MOD_CONFIG_SEARCH_PLACEHOLDER`（`LocString.GetIfExists` 缺键时回退硬编码英文，不报错）。

## 要点

- `NSubmenu` 必须实现 `InitialFocusedControl`；按钮路径 `MainMenuTextButtons/SettingsButton`
- 复制按钮继承 Settings 样式，只改 Name + 信号 + 本地化键；`GetNodeOrNull` 判重防重复注入
- 列表类子菜单加过滤框时，焦点接力与「Esc 先清文字」是最容易被忽略的两处
