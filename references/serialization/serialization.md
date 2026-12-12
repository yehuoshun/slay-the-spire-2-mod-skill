# 序列化与注册

> 参考：sts2-res 源码 + SKILL.md 硬规则


## 章节导航

| 内容 | 文件 |
|------|------|
| 注册时机与方式 | [serialization-register.md](serialization-register.md) |
| 纯原生自动注册框架 | [serialization-framework.md](serialization-framework.md) |
| 序列化与兼容 | [serialization-save.md](serialization-save.md) |

## 概述

STS2 的所有模型（卡牌/遗物/能力/药水等）必须注册到 `ModelDb` 才能被识别。序列化确保自定义属性在保存/加载/多人同步时数据不丢失。

---

## 常见问题

| 问题 | 解决 |
|------|------|
| 属性没保存 | ≤0.112 检查 `[SavedProperty]` + `InjectTypeIntoCache`；0.113 起该 API 已删（游戏自动扫描 mod 类型），只需确认类型真在 mod 程序集里且 `[SavedProperty]` 没写成字段 |
| 模型不注册 | 检查注册时机 |
| `AddModelToPool` 泛型报错 | 用反射重载 `AddModelToPool(poolType, modelType)` |
| ModelDb 已初始化无法注册 | 用 `ModelDb.Inject(type)` |
| 卡池缓存不刷新 | 反射重置 `_allCards` 字段 |
| ModelId 冲突 | 类名全局唯一 |

---

## 时间线 Epoch 的网络 ID（版本敏感）

> YuWanCard 26cac1b 实战修复；字段名为私有实现，**不是稳定公开 API**，按目标版本反编译核对。

自定义 `EpochModel` 不能只注册类型↔ID 双向字典：`ModelIdSerializationCache` 还从原生私有 `EpochModel._allEpochs` 构建回放/网络 ID。需在缓存初始化前注册、去重追加该类型列表，并同步 ID 列表；main/cfc2b18 还清空 `_epochIdsHashSet` 派生缓存让其惰性重建，v0.5.13 则将 `_allEpochIds` 置空。**两套字段随版本不同，不可混抄。** 用双检锁保证只注册一次，并实测保存、回放和双端联机；静态字段访问失败必须明确报错，不要静默当作已注册。

## 演进路线

- 当前：手动注册 + 手动 `InjectTypeIntoCache`（仅 ≤0.112 的基准写法；0.113 起该类已从游戏删除，注入改为游戏自动扫描）
- **纯原生自动注册框架**（见上方章节）——自定义 Attribute + ContentRegistry 反射扫描，免手动 `AddModelToPool`
- 灵感来源：BaseLib 的 `autoAdd` + `[Pool]` 机制，但本框架零第三方依赖
