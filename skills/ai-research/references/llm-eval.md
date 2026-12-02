# LLM 评测：prompt、judge 与人工

> LLM 评测的方差常大于方法差异。控制方差、披露协议、交叉验证，是结论可信的前提。

## 1. Prompt 协议

必须披露：
- 系统提示、用户模板的完整文本；
- few-shot 示例的内容、数量、选择规则、顺序；
- 上下文截断与拼接方式；
- 输出格式约束与答案解析规则；
- prompt 是在 dev 上如何选出的。

规则：
- 每个方法用同一组 prompt（≥3 个模板）；报告每个模板的结果与方差。
- 不在 test 上挑 prompt；dev 选完冻结。
- prompt 改写（paraphrase）测试鲁棒性；结果差异大就写进 limitations。
- 多语言/多领域时，prompt 本地化要单独验证。

## 2. 解码参数

| 参数 | 影响 | 报告 |
|---|---|---|
| temperature | 多样性/方差 | 0 或具体值 |
| top-p/top-k | 采样范围 | 值 |
| max tokens | 截断率 | 值 + 截断处理 |
| stop sequences | 答案解析 | 序列 |
| repetition penalty | 输出质量 | 值 |
| seed（如支持） | 可复现性 | 值 |

greedy 与 sampling 是不同协议，不能混比；多次采样要报告聚合规则（多数投票/平均/最佳）。

## 3. pass@k 与多次采样

- pass@k 用无偏估计：`1 - C(n-c, k)/C(n, k)`，报告 n 与 k。
- 不要只报一个 k；至少报 k=1 与目标 k。
- 采样温度与 k 一起报告；不同温度下的 pass@k 不可比。
- 成本随 k 线性增长；报告美元/延迟。

## 4. LLM-as-judge

### 偏差
- **位置**：偏好第一个/最后一个；交换顺序重测，报告一致率。
- **长度**：长答案得分高；控制长度或回归长度变量。
- **自我偏好**：同族模型给高分；用不同族 judge 交叉验证。
- **提示敏感**：rubric 措辞改变分数；多 rubric 报告方差。
- **校准**：分数与人类不一致；算 Spearman/Pearson 或 kappa。

### 协议
- 固定 judge 模型与版本/快照日期；temperature 尽量低。
- 给出评分 rubric 与示例（anchors）；要求输出结构化 JSON。
- 隐藏被评方法来源（盲评）；随机化顺序。
- 与人类标注子集（≥100 条）对照，报告一致性。
- 关键结论不只用 judge；用可验证指标或人工复核。
- 报告 judge 成本。

## 5. 人工评估

- 标注指南：任务、评分维度、边界案例、示例。
- 多人标注：≥2 人；算 inter-annotator agreement（Cohen's kappa/Fleiss）。
- 盲评与随机顺序；避免标注者知道方法。
- 公平报酬与知情同意；隐私脱敏。
- 报告标注者背景、培训、一致性、争议解决。
- 样本量与抽样规则；不要只挑典型案例。

## 6. 成本与延迟

报告：
- 训练：GPU 小时、美元、能耗（可选）。
- 推理：每千 token/每请求美元、延迟 P50/P95、吞吐。
- 评测：judge 调用成本、人工标注小时。
- "更好但贵 10 倍"要明确写；否则读者无法判断可复用性。

## 7. 安全与鲁棒性评测

- 越狱/提示注入：攻击集、成功率、防御措施。
- 数据泄露：成员推断/记忆测试（合规前提下）。
- 偏见：群体切片、刻板印象测试；报告最差群体。
- 分布外：换语言/领域/格式；报告性能下降。
- 长上下文：长度扫描；报告截断与位置偏差（lost in the middle）。

## 8. 报告模板

```
Model: <name/version/snapshot>, decoding: <params>
Prompts: <n templates>, selection: <dev procedure>, full text in appendix
Benchmark: <name/version/split>, n=<N>, contamination: <checks>
Judge: <model/version>, rubric: <link>, human agreement: kappa=<...>
Results: mean ± CI over <seeds/prompts>; per-template table
Cost: <$/1k requests, latency P50/P95>
Limitations: <prompt sensitivity, contamination, judge bias>
```

## 9. LLM 评测自检

- [ ] prompt 全文、few-shot、选择规则已披露
- [ ] 解码参数一致并报告；greedy/sampling 未混比
- [ ] ≥3 prompt 模板；报告方差
- [ ] judge 有版本/rubric/顺序交换/人类一致性
- [ ] 人工评估有指南、多人、一致性
- [ ] 成本与延迟已报告
- [ ] 安全/鲁棒性切片已报告
- [ ] 结论措辞与评测效度匹配
