---
name: research-thinking
description: 科研思考方法论：问题定义与选题品味、可证伪假设、论证结构、因果推断、决策与终止条件、对抗性自查，以及 AI/LLM 研究中的推理陷阱。当用户要判断一个 idea 值不值得做、把模糊想法变成可检验假设、审查论文论证、解释因果还是相关、做实验取舍或红队自己的结论时加载。
metadata:
  version: "1.0.0"
  source: "https://github.com/hhxpoint/research"
  scope: "thinking & judgment; execution lives in experiment-plan / research-craft"
---

# Research Thinking · 科研思考方法论

本技能处理**判断**：问题是否真、假设是否可检验、论证是否成立、因果是否成立、下一步是否值得做。
实验执行见 `experiment-plan`，写作见 `academic-writing`，现象解释见 `research-craft/phenomenon-understanding.md`。

## 0. 四个分离（思考不清时先做这四件事）

1. **问题 vs 方法**：先确认问题真实存在，再迷恋方法。方法找问题是最常见的空转。
2. **观察 vs 解释**：先写"看到了什么"（数字、曲线、失败），再写"为什么"（机制假设）。
3. **证据 vs 主张**：把 claim 拆到最小可检验单位，每个单位绑定一条证据。
4. **决策 vs 结果**：好决策不等于好结果；复盘决策时看当时信息与概率，不以结果倒推。

## 1. 问题值不值得做（详见 references/problem-framing.md）

用 FINER 过一遍：
- **F**easible：数据、算力、时间、技能是否够；最坏情况能否收尾。
- **I**nteresting：目标读者是否真的关心；不关心的话，是否改变他们的决策。
- **N**ovel：相对最近 3 篇最强工作，差异是否机制级；不是"没人做过"。
- **E**thical：数据许可、隐私、双重用途、作者责任。
- **R**elevant：结论会改变什么实践、理论或资源分配。

再问三个"死亡问题"：
1. 如果结果是否定的，这篇还成立吗？（不成立 → 你在赌结果，不是做研究）
2. 最强的替代解释是什么？你的设计能排除吗？
3. 六个月后，你希望别人引用你的哪一句话？说不出来 → claim 不清。

## 2. 从想法到可检验假设（详见 references/hypotheses.md）

模板：
```
在 <范围/数据/规模> 下，
<干预/机制> 相比 <最强对照>，
会使 <可测量结果> 变化 <方向/幅度>，
因为 <机制>；
若观察到 <反向/无效应>，则假设被削弱。
```

检查：
- 结果变量是否可操作化（指标、协议、样本量）。
- 机制是否给出**额外预测**（不只是复述结果）。
- 辅助假设是什么（数据干净、评测有效、实现正确）；辅助假设失败时先修它，不急着改主假设。
- 预设成功/失败/终止判据；不允许看完结果再定标准。
- 多假设竞争时，设计能区分它们的实验，而不是只验证自己喜欢的那一个。

## 3. 论证结构（详见 references/argumentation.md）

Toulmin 六要素：claim、evidence、warrant（证据为何支持 claim）、backing、qualifier、rebuttal。

- 每个 claim 找到它的 warrant；warrant 不成立，证据再多也没用。
- 反例优先：先找能推翻自己的证据，再找支持证据。
- 相关 ≠ 因果；benchmark 领先 ≠ 机制更优；消融有效 ≠ 组件必要（可能被替代）。
- 类比只在结构相似时成立；说明相似维度与不相似维度。
- 论文里的"显然/clearly"通常是论证缺口。

## 4. 因果推断（详见 references/causal-inference.md）

先画 DAG：干预、结果、混杂、对撞、中介。问：
- 有没有共同原因（混杂）？是否测量并控制？
- 有没有选择偏差（只看成功 run、只看公开 benchmark）？
- 有没有对撞偏差（按结果筛选样本）？
- 干预是否真的只动了目标变量（实现、数据、算力是否同时变化）？
- 效应是否可能是测量 artifact（评测泄漏、prompt 敏感、judge 偏差）？

ML 特有陷阱：数据泄漏、shortcut learning、benchmark 污染、超参预算不公平、seed 选择、early stopping 偏差。
没有随机化/干预时，措辞退回"相关/预测"，不要写"导致"。

## 5. 决策与取舍（详见 references/decisions.md）

- **期望价值**：`EV = P(成功) × 收益 − 成本`；先估 P，再决定是否烧算力。
- **信息价值**：这个实验能否改变决策？不能改变就砍掉。
- **预注册**：主指标、停止条件、排除标准先写死；避免 p-hacking 与 garden of forking paths。
- **预尸检（pre-mortem）**：假设六个月后项目失败，写下最可能的三个原因，提前设计对策。
- **Kill criteria**：什么条件下停止/转向；写进 `DECISIONS.md`，到期复盘。
- **组合思维**：高风险高回报与低风险保底并行；不要把所有资源压在一个未验证的假设上。

## 6. 对抗性自查（红队）

让一个"魔鬼代言人"子代理或同事回答：
1. 这个结果最平庸的解释是什么？（更多参数/更多数据/更长训练/评测容易）
2. 哪个实验一旦失败，主 claim 就崩？做了吗？
3. 如果换一个数据集/语言/规模，结论还成立吗？没测就写边界。
4. 审稿人最可能攻击哪三点？现在能补什么？
5. 代码/数据/日志能否让陌生人复现？不能，缺什么？

红队输出不是"挑刺"，而是**下一个实验清单**。

## 7. AI/LLM 研究的推理陷阱（详见 references/ai-reasoning.md）

- **能力声明**：单 benchmark、单 prompt、单解码配置不能支撑"模型具备 X 能力"；至少多 prompt/多 seed/多数据集。
- **涌现**：指标跳变可能来自评测阈值/度量选择，不一定是能力突变；换连续指标复核。
- **污染**：公开 benchmark 可能进训练集；做时间切分、canary、改写测试。
- **LLM-as-judge**：位置偏差、长度偏好、自我偏好、提示敏感；报告一致性（与人类 kappa）与交换顺序检验。
- **机制解释**：探针/注意力可视化只给相关，不自动给因果；需要干预（ablation/activation patching）。
- **规模比较**：参数量、token 数、算力、数据质量同时变化时，不能归因给单一因素。
- **成本**：报告美元/GPU 小时/延迟；不报成本的"更好"不可复用。

## 8. 一页纸思考模板

```
问题（谁在什么场景下受什么影响）：
现状与最强 prior work：
具体缺口（可引用证据）：
洞察（一句机制假设）：
可检验预测（≥3，含一个反向预测）：
最强替代解释与排除设计：
主指标 / 成功 / 失败 / 终止：
成本与信息价值：
如果失败，留下什么（数据/负结果/工具）：
```

## 9. References 索引

| 文件 | 内容 |
|---|---|
| `references/problem-framing.md` | 选题、FINER、缺口识别、范围与品味 |
| `references/hypotheses.md` | 可证伪假设、辅助假设、竞争假设、预注册 |
| `references/argumentation.md` | Toulmin、warrant、反例、类比、常见逻辑谬误 |
| `references/causal-inference.md` | DAG、混杂/对撞/中介、ML 泄漏与 shortcut |
| `references/decisions.md` | EV、信息价值、预尸检、kill criteria、组合 |
| `references/ai-reasoning.md` | LLM 能力/涌现/污染/judge/机制解释的推理规则 |
