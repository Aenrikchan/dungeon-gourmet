# 决策记录

## 继承自既有讨论与 proposal

- 程序裁定世界，LLM 只用于行动理解和受限叙述。
- 隐藏规则与玩家观察隔离，研究者保留完整真值。
- 单 Agent 为核心，多 Agent 讨论为后续扩展。
- 自主记忆不规定记录格式、不自动反思；上下文使用滑动窗口。
- 三种记忆条件与独立评测分支；用记忆干预验证行为依赖。

## 2026-11-25 本轮执行决定

- 用户要求在 WSL 建项目、初始化 Git、创建 GitHub 远程仓库；本轮先做文档，之后再实现模拟器。
- 项目目录建议采用 /home/kirigiri147/projects/dungeon-gourmet；GitHub 采用 Aenrikchan/dungeon-gourmet，默认私有。
- 不添加组员、不发送消息、不发布可运行版本。

## 本轮提出 待实现前 review

- Python 3.11+、JSON 配置、pytest；先结构化接口和 CLI。
- 六类行动、三种烹饪操作、五种食材、三房间固定地图。
- 单次时长阈值、加工标记持久、焦化不可逆。
- 所有数值、资源、地图配给与限额属于初始默认值，未试运行校准。

## 未解决事项

- 是否接受上述首版机制与资源数值，以及是否需要更早加入混合配方。
- 组员 GitHub 账号、职责、分发日期与最终公开方式。
- 正式实验模型、上下文大小、预算、生成世界与评测留出方法。
- 正式跨食材迁移需要更多同机制变体及可学习线索；当前五种食材只是调试集。

## 来源

2026-10-15 聊天「梳理 Dungeon Gourmet 项目重点」与 2026-10-27 聊天「Expand Dungeon Gourmet proposal」；后者扩展稿标题为 Dungeon Gourmet Investigating Autonomous Knowledge Organization in LLM Agents。本仓库整理研究设计，不声称已有运行结果。
