# 学习型 Agent 项目状态表

这是一份只给人看的快速检查表，目的是让你一眼看懂：

- 这个项目现在是什么
- 已经做到哪里
- 还能验证什么
- 下一步该做什么
- 哪些事不要再做

## 一、项目一句话概括

这是一个生产级学习型 Agent 项目，核心能力是：

- 帮用户澄清学习目标
- 建立 baseline 诊断
- 接入资料并保留来源追踪
- 生成 curriculum、checkpoint、review
- 支持 target revision 和 memory
- 支持 evaluation 和 traceability

## 二、当前状态总览

| 项目 | 状态 | 说明 |
|---|---|---|
| PRD | 已完成 | 产品目标、边界、默认策略已经定下 |
| DESIGN_DRAFT | 已完成 | 已确认设计和默认决策已记录 |
| CODEBASE_DESIGN | 已完成 | 模块边界、存储边界、状态机、接口都已定下 |
| Stage 1-6 | 已完成 | 六个阶段的实现和收口审计已经过了 |
| Issues 1-11 | 已完成 | 主链路切片已经跑完 |
| 收口审计 | 已完成 | 没有 blocking gap |
| 当前阶段 | 稳定化 / 产品化准备 | 不再重开架构 |

## 三、已经做了什么

| 模块 | 已完成内容 | 你可以去哪里看 |
|---|---|---|
| 运行时壳层 | 有只读 UI，能展示当前状态 | `src/learning_agent/runtime_shell.py` |
| Target 澄清 + baseline | 能做目标澄清和 baseline 诊断 | `src/learning_agent/target_flow.py` |
| 资料接入 + provenance | 能做资料接入、来源追踪、贡献图 | `src/learning_agent/provenance.py` |
| Curriculum | 能做阶段、checkpoint、review | `src/learning_agent/curriculum.py` |
| Target revision + memory | 能做目标重塑和长期记忆治理 | `src/learning_agent/curriculum.py`、`src/learning_agent/memory_governance.py` |
| Evaluation | 能做回放、审计、trace | `src/learning_agent/evaluation.py` |

## 四、现在能验证什么

你现在最值得验证的是这些：

1. 页面上能不能看到当前 target
2. 页面上能不能看到 baseline
3. 页面上能不能看到 provenance / 来源链路
4. 页面上能不能看到 curriculum / checkpoint / review
5. 页面上能不能看到 target revision 历史
6. 页面上能不能看到 memory 状态
7. 页面上能不能看到 evaluation / audit 信息
8. runtime shell 是否仍然只读
9. provenance、curriculum、revision、memory、evaluation 的边界是否还在

## 五、下一步应该做什么

当前最合理的顺序是：

1. 做一次最小端到端 smoke
2. 做浏览器级 UI 检查
3. 只修 blocking gap
4. 如果没有 blocking gap，就进入稳定化 / 产品化准备

### 最小端到端 smoke 的顺序

- 模糊 target
- target clarification
- baseline
- source ingest
- provenance
- curriculum
- checkpoint / review
- target revision
- memory update
- evaluation trace

## 六、哪些事情不要再做

| 不要做的事 | 原因 |
|---|---|
| 不要重新设计 Stage 1-6 | 主链路已经收口 |
| 不要重开 PRD / CODEBASE_DESIGN | 只有真正的 blocking gap 才需要改 |
| 不要继续切大范围新 issue | 会打乱收口 |
| 不要把 point MD 当成设计源头 | 它们只是执行记录 |
| 不要让 runtime shell 变成业务写入层 | 它必须保持只读 |

## 七、你现在的判断标准

如果下面三条都成立，就说明可以继续往稳定化走：

- 主链路闭合
- UI 可见
- 没有 blocking gap

如果不成立，就只修最小阻塞点，不要扩新需求。

## 八、给自己看的最短结论

这个项目已经不是“还要不要做架构设计”的阶段了。  
现在是“验证、稳定、准备产品化”的阶段。

