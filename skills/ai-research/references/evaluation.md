# 评测效度：benchmark、协议与统计

> 一个分数只有在"测到了你想测的东西、比较是公平的、差异不是噪声"时才可信。

## 1. 效度三层

| 层 | 问题 | 检查 |
|---|---|---|
| 构念效度 | benchmark 是否真的测了目标能力 | 任务分析、专家判断、与真实使用相关性 |
| 内部效度 | 比较是否公平 | 同协议、同预算、同数据、无泄漏 |
| 外部效度 | 结论能否外推 | 多数据集/语言/规模/分布 |

## 2. Benchmark 选择

- 选 2–4 个互补 benchmark：主能力、泛化、鲁棒性/安全。
- 避免全用同一家族（同作者/同数据源）的 benchmark。
- 检查饱和：SOTA 接近天花板时，改用更难子集/连续指标。
- 检查地板：模型接近随机时，任务可能太难或格式不匹配。
- 报告 per-dataset，不用平均分掩盖巨大差异。
- 排行榜分数是他人报告值，不是你的复现值；复现后再比。

## 3. 污染检查

- 时间切分：只用训练截止后发布的题。
- canary/扰动：改写、翻译、换选项顺序、加无关前缀，看性能是否异常稳定（记忆迹象）。
- 近重复：训练集与测试集 n-gram/embedding 相似度检查。
- 公开数据不可见时：明确写"无法排除污染"，并把结论降级。
- 不要用测试集调 prompt/超参；dev/test 严格分离。

## 4. 协议一致性

必须一致：
- 数据版本与划分；
- prompt/系统提示/few-shot；
- 解码参数与后处理；
- 评测脚本与答案解析规则；
- 预算（训练 token、调参次数、推理采样数）。

不一致时：不能并列排名；要么统一重跑，要么分开报告。

## 5. 统计

### 基本
- 样本量 n、均值、SD/SE、95% CI；报告重复单位（seed/题目/用户）。
- ≥3 seeds；方差大时增加 seeds 或配对设计。
- 配对比较：同一题/同一 seed 下比较方法，减少方差。
- 二分类：McNemar 检验；连续：配对 bootstrap 或 Wilcoxon。
- 多指标/多数据集：Holm/BH 校正；预注册主指标。

### 常见错误
- 只报最好 seed。
- 用独立均值 t 检验忽略配对。
- 不显著就宣称"相当"（需要等价检验）。
- 平均值掩盖 worst-group 崩溃。
- 多重比较不校正，挑显著结果讲故事。

## 6. per-slice 与 worst-group

- 按领域/长度/语言/难度/群体切片；报告每片 n 与指标。
- 关注 worst-group，不只看平均；平均提升可能伴随某群体下降。
- 切片要有预设（避免事后挑切片）；探索性切片标为 exploratory。
- 公平性/安全性指标单独报告，不混入平均分。

## 7. 排行榜与 SOTA

- 排行榜提交次数多 → 过拟合测试集；分数乐观。
- 不同提交使用不同外部数据/模型集成；不可直接比。
- 报告参数量、推理成本、数据来源；否则"更优"无意义。
- 复现最强基线再比较；不能复现就说明差距。

## 8. 报告模板

```
Benchmark: <name/version/split>, n=<N>
Protocol: <prompt/decoding/postprocess>, dev/test=<...>
Baseline: <name/version>, budget=<...>
Ours: <name>, budget=<...>
Results: mean ± 95% CI over <k> seeds; per-dataset table
Statistics: paired bootstrap / McNemar, correction=<...>
Contamination: <checks performed / not possible>
Cost: <GPU hours, latency, $>
```

## 9. 评测自检

- [ ] benchmark 与 claim 对应；不是"有什么测什么"
- [ ] 污染检查已做或明确说明
- [ ] 所有方法同协议同预算；不一致的分开报告
- [ ] ≥3 seeds；CI/效应量；配对检验
- [ ] 主指标预注册；多重比较校正
- [ ] per-slice/worst-group 已报告
- [ ] 成本与复现信息齐全
- [ ] 结论措辞与效度匹配
