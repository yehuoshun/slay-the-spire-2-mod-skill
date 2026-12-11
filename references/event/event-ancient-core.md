# 先古之民事件：模板与可覆盖成员

## 基础模板

```csharp
public class MyAncient : AncientEventModel
{
    // 对话组：对象初始化器（不是多参构造）
    protected override AncientDialogueSet DefineDialogues()
    {
        return new AncientDialogueSet
        {
            FirstVisitEverDialogue = new AncientDialogue("event:/sfx/npcs/my_ancient/intro"),
            CharacterDialogues = new Dictionary<string, IReadOnlyList<AncientDialogue>>
            {
                [AncientEventModel.CharKey<Ironclad>()] = new List<AncientDialogue>
                {
                    new AncientDialogue("event:/sfx/npcs/my_ancient/talk_0") { VisitIndex = 0 },
                },
            },
            AgnosticDialogues = new List<AncientDialogue>
            {
                new AncientDialogue(""),  // 无音效的单行
            },
        };
    }

    // 所有可能选项（抽象属性）
    public override IEnumerable<EventOption> AllPossibleOptions =>
        new List<EventOption>
        {
            new EventOption(this, OnBless, "MY_ANCIENT.options.BLESS"),
        };

    // ⚠️ 必须实现（AncientEventModel 未 override 此抽象成员，wrapper 会调用它）
    protected override IReadOnlyList<EventOption> GenerateInitialOptions() =>
        AllPossibleOptions.ToList();

    private async Task OnBless()
    {
        SetEventFinished(L10NLookup("MY_ANCIENT.options.BLESS.description"));
    }
}
```

> `AncientDialogue(params string[] sfxPaths)`：每行一个 SFX 路径，无音效行传 `""`。`VisitIndex` 控制第几次拜访出现，`IsRepeating` 由本地化键 `r` 后缀自动推断。
>
> **对话文本走本地化 JSON 的 `.talk.` 键**，不写在代码里。键名形如 `<先古ID>.talk.<角色ModelId>.<序号>-<后缀>.<字段>`，实战（STS2_MarisaMod 0.4.5，`localization/{eng,zhs}/ancients.json`，先古 = THE_ARCHITECT）：
>
> ```json
> {
>   "THE_ARCHITECT.talk.MARISAMOD-MARISA_CHARACTER.0-0r.char": "...",
>   "THE_ARCHITECT.talk.MARISAMOD-MARISA_CHARACTER.0-0r.next": "...",
>   "THE_ARCHITECT.talk.MARISAMOD-MARISA_CHARACTER.0-attack": "..."
> }
> ```
>
> 片段含义：`0` = VisitIndex，`r` 后缀 = IsRepeating 那一组，`char`/`next`/`attack` 是同一行的分段（角色台词 / 下一句 / 攻击台词）。没写的键会回退到先古的默认台词，所以先古对话可以先只填占位 `"..."` 逐条补齐。

---

## 可覆盖成员（真实存在）

| 成员 | 类型 | 说明 |
|------|------|------|
| `DefineDialogues()` | `protected abstract AncientDialogueSet` | 定义对话组 |
| `AllPossibleOptions` | `public abstract IEnumerable<EventOption>` | 所有可能出现的选项 |
| `GenerateInitialOptions()` | `protected abstract IReadOnlyList<EventOption>` | **必须实现**（返回本次出现的选项，通常 `AllPossibleOptions.ToList()`） |
| `AnyCharacterDialogueBlacklist` | `public virtual IEnumerable<CharacterModel>` | 不显示特定角色对话 |
| `DialogueColor` | `public virtual Color` | 对话颜色 |
| `AmbientBgm` | `public virtual string` | 环境 BGM |

> ⚠️ 旧版写的 `OptionPools`/`IsValidForAct`/`ShouldForceSpawn` 是 **BaseLib `CustomAncientModel`** 的，原生 `AncientEventModel` 不存在。章节有效性由章节配置决定，非本类控制。

