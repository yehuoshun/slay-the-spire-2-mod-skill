# Slay the Spire 2 Mod 开发 Skill

> 杀戮尖塔 2 纯原生 Mod 开发，零第三方依赖。

---

## 目录

- [SKILL.md](SKILL.md) — AI 工作流 + 15 条硬规则
- [LEARN.md](LEARN.md) — 学习流程
- [LEARNED.md](LEARNED.md) — 已学仓库登记（防重复学习）

### references/

> 📌 每个模块的 `xx.md` 为导航页（概述 + 常见问题 + **章节导航表**），正文按章节拆分在 `xx-*.md` 子文件中。读模块时先开导航页，再按需读子文件。

> 模块级索引见 [references/index.md](references/index.md)，子文件由各模块导航页章节导航表索引。


---

## 设计原则

1. **硬规则驱动**：所有行为由硬规则约束，不靠"建议"
2. **知识注入**：代码模板和 API 参考在 references 中持续积累
3. **Actions 通知**：提交后由 GitHub Actions 发钉钉通知；本仓库为**文档型**（无 C# 代码可编译），编译验证需在本地 Rider / 游戏环境完成，agent 负责静态检查 + push
4. **零第三方依赖**：只靠 `0Harmony.dll` + `sts2.dll`

---

## 鸣谢

### 活跃仓库

- [Alchyr/BaseLib-StS2](https://github.com/Alchyr/BaseLib-StS2) — 官方模组标准库（Custom*Model 基类、[Pool]、Builder、工具）
- [Alchyr/ModTemplate-StS2](https://github.com/Alchyr/ModTemplate-StS2) — 官方模组脚手架模板（工程化思想：骨架自动化、路径检测、目录规范）
- [YuWan886/Sts2-YuWanCard](https://github.com/YuWan886/Sts2-YuWanCard) — 实战大型 mod（真实 API 用法样本：多人、自定义稀有度、多版本 loader、生命条预测）
- [lf201014/STS2_MarisaMod](https://github.com/lf201014/STS2_MarisaMod) — 实战角色 mod（增幅卡系统：Token 增幅卡 + 动态增幅伤害、动画状态机、角色资源覆写、AsyncLocal 异步 Patch；2026-10-14 增量：崩坏流——按实际伤害叠层 + 队友全员发卡 + 增益扩散器；2026-10-31 增量（v0.4.2）：ExtraHoverTips 悬停提示 + CanonicalKeywords 关键词声明；2026-11-17 跟进 2026-11-14 增量：回合末延迟交互 Power（挂卡 → `BeforeSideTurnEnd` 选牌 → `AfterSideTurnEnd` 自移除）、增幅卡 `base.CanonicalVars.Concat` 基类变量修复与 `CalculatedDamage` 求值、战斗历史动态倍率、本地化条件块 `{InCombat:…|}`/`{IfUpgraded:…|}`/复数、Godot 元文件 `.cs.uid` 与 `*.import` 入库约定）
- [mewcodex/AutoAnthony](https://github.com/mewcodex/AutoAnthony) — 程序化卡池随机 mod「东尼算法」：组件化卡牌（ASCII 语义 ID + OperationRuntimeSpec 结构化执行，本地化只是输出）、组件 API v3（外部角色接入/自定义关键词/运行时路由）、CardTinkering 编辑器 API、平衡货币模型、快照 schema 迁移、单工程双用（2026-10-31 学习 v0.3.147；2026-11-16 跟进 v0.3.165：STS2 v0.113 + 愚者 Fool 词条系统、原生卡目录 659/566、自降费封顶计价、归属掩码与增量成长、20 个回归工程；2026-11-20 复核上游无新提交，转为拿快照校正文档：`InstallDefinitions(profileId, definitions)` 签名修正、20 个 API 面版本矩阵、安装校验清单、旋律/成长/组合身份契约；2026-12-12 跟进 v0.3.174：STS2 v0.114 迁移、原生目录 660/567/515、`ComponentRuntimeApi` v2（`TryGetValue`/冻结时机）、统一路由注册表、历史卡绑定、21 个回归工程）；2026-12-30 跟进 v0.3.190 / HEAD 644a81f：STS2 v0.115 原生审计，确认 660/567/93 目录口径、1,125 个组件来源、30 张重做卡、8 个 selector operation、43 个多人专用槽位，并补齐 Fool 旋律/replay/箭矢事件边界
- [s1f102500012/sts2mod](https://github.com/s1f102500012/sts2mod) — 多聚合 mod 合集（PRTS 动态光标 overlay、俄洛伊角色六机制、多版本兼容编译、测试护栏）

### 项目仓库

- [yehuoshun/slay-the-spire-2-mod-skill-archive](https://github.com/yehuoshun/slay-the-spire-2-mod-skill-archive) — 旧版本 references 存档（含 v1/v2 版本记录）

### 不活跃仓库

- [烟汐忆梦_YM](https://space.bilibili.com/481430814) — 9 篇教程（环境搭建、遗物、卡牌、药水、附魔、事件&先古之民、能力、角色、敌怪&遭遇）

