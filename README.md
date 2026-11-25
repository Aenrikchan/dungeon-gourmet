# Dungeon Gourmet

A controlled text survival environment for studying how LLM agents form, organize, revise, and use external knowledge.

## 当前状态

2026-11-25：文档与规格阶段。仓库目前没有模拟器实现，没有实验结果。文档中的数值、食材与技术选型均为待试运行验证的 v0.1 草案。

当前目标：先完成确定性的模拟器与一组可玩的食材规则，随后发布给组员使用。LLM 行动解析、自主记忆、多模型讨论与正式研究实验分阶段接入。

## 文档入口

| 文档 | 用途 |
| --- | --- |
| [项目范围](docs/01-scope.md) | 研究目标、第一版边界与架构 |
| [模拟器规格](docs/02-simulator-spec.md) | 状态、行动、时间、资源和结算 |
| [食材与隐藏规则](docs/03-ingredients-and-rules.md) | 初始食材、机制、配置形式与示例 |
| [接口与复现约定](docs/04-interfaces-and-reproducibility.md) | 模块接口、事件、存档与信息隔离 |
| [分步实现计划](docs/05-implementation-plan.md) | 按依赖排序的任务与验收标准 |
| [组员协作与分发](docs/06-team-handoff.md) | 规则扩展、review 与首版发布清单 |
| [决策记录](docs/07-decisions.md) | 已有方向、此次建议和待确认事项 |

## 推荐阅读顺序

所有成员先读项目范围和实现计划。模拟器负责人再读规格与接口；食材负责人再读隐藏规则与分发约定。隐藏规则仅供研究者和开发者使用，禁止直接暴露给参与实验的 Agent。

## 实现建议

已确认采用每人本地运行的 FastAPI 微服务：各组员在自己的机器启动服务，通过 HTTP + JSON 接入 Agent。首版不做集中部署、远程访问或多用户平台。模拟器核心保持独立于 HTTP 层。Python、Pydantic、JSON 配置及 pytest 为建议组合；存储与打包方式尚未确认，之后按最简需求选择。目前尚未安装依赖或创建应用代码。
