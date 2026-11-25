# 接口与复现约定

以下接口为实现目标，目前未创建对应代码。已确认由每位组员在本地运行独立 FastAPI 服务，通过 HTTP + JSON 操作；默认绑定 127.0.0.1。核心 Python 接口与 HTTP 路由分离，路由细节待接口节点确认。已确认由每位组员在本地运行独立 FastAPI 服务，通过 HTTP + JSON 操作；默认绑定 127.0.0.1。核心 Python 接口与 HTTP 路由分离，路由细节待接口节点确认。

## 目录建议

```text
src/dungeon_gourmet/
  models.py         状态、行动、结果与错误类型
  config.py         配置加载及校验
  rules.py          白名单机制与食材转换
  simulator.py      行动校验及原子结算
  observation.py    公开状态投影与反馈模板
  persistence.py    存档、恢复、事件记录
  api.py            本地 FastAPI 路由
  cli.py            可选调试命令行
configs/            研究者规则与世界配置
tests/              规则、状态机、复现和泄漏检查
docs/               开发者文档
```

## 模拟器接口

- reset(config, seed) -> Observation：开始新世界。
- step(Action) -> StepResult：返回公开 observation、公开 events、done 与 error；失败不修改状态。
- snapshot() -> Snapshot：仅研究者/受信运行器可调用。
- restore(snapshot) -> Observation：校验版本和配置指纹，再恢复。
- export_trace()：仅研究者可用，导出内部事件。

不要把 snapshot、规则文件、完整状态或 export_trace 暴露成 Agent 工具。模拟器内部可以返回独立的研究者结果，但对外适配器只能传递公开结构，禁止直接序列化内部对象。

公开行动示例：

```json
{"type":"cook","item_id":"item-003","operation":"boil","duration":10}
```

错误代码：invalid_action、unknown_item、not_accessible、inventory_full、terminal。参数错误与解析器故障分别记录，不能混作 Agent 学习错误。

## 事件与日志

每条记录包含 run_id、event_index、decision_index、行动输入、成功/错误代码、游戏时间、ruleset_version 与配置指纹。内部日志增加规则命中、状态变化和随机数相关信息；公开日志只包含 Agent 实际看见的行动和反馈。

使用有版本号的 JSON 存档和逐行 JSON 事件。第一版不依赖 pickle。配置加载时验证机制名、必需字段、数值范围与食材引用；拒绝不兼容存档，不静默迁移。

## 确定性

只使用显式传入的独立 RNG，不依赖全局随机状态。ID 使用稳定计数而非系统时间。存档保存 RNG 状态、下一个实例 ID、计数器、全部可变状态和配置指纹。墙钟时间属于日志元数据，不参与确定性比较。

验收：从初始状态直接执行 A+B，与执行 A 后保存/恢复再执行 B，最终状态和游戏事件一致。第一版世界可固定布局；种子接口仍保留，以便后续生成世界。

## 后续 LLM 边界

自然语言解析器只生成 Action，统一走现有校验。叙述器只接收公开事件，不接收 GroundTruth。稳定的机器字段和模板反馈作为事实来源。正式 Agent 应运行在独立进程/容器或严格工具代理后，不能读取本仓库的研究者文件；单纯在 prompt 中要求不看答案不构成隔离。

## 跨局文档访问边界

传承文档仅由 harness 在新 episode 开局注入一次，不作为可搜索文件提供。Agent 可主动把可见内容写入本局工作空间；历史退出上下文后，只有它自主保存的内容仍可用。研究者档案和原始运行日志与 Agent 工具隔离。新局初始化与普通 restore/reconnect 必须区分，后者不重新注入开局文档。新 episode 创建空工作空间；旧文件归档到研究者侧且不向 Agent 暴露。临时执行器、缓存与会话状态也不得将旧局内容带入新局。普通 restore 需恢复本局匹配的工作空间与上下文，不重新初始化。全历史超出窗口时的呈现策略待确认。

## 死亡后的文档提交阶段

这是 harness 的独立终局阶段，不是模拟器的新行动。保留终局观察和剩余上下文，只开放读取本局文件及提交/跳过功能，不开放游戏行动、原始档案或隐藏真值。允许完成提交所需的受限工具往返，预算待确认。提交内容必须由 Agent 生成，不自动总结或截取旧日志。记录提交/跳过、词数校验、模型和工具开销；阶段完成后归档并销毁 Agent 可访问的旧局状态，再初始化下一局。

## 传承链与单局标识

chain 绑定不可变的规则配置指纹，episode 绑定 chain_id、episode_id 与采集种子。同一 chain 的食材名称、属性、机制和参数固定；新局重置状态与工作空间，采集序列可以变化。恢复时同时验证 chain 与配置指纹。规则变更开启新 chain；首版使用一套静态规则即可。
