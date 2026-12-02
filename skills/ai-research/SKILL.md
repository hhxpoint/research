---
name: ai-research
description: AI/ML 研究专项：LLM 实验设计、评测协议、基准污染与 LLM-as-judge 偏差、统计显著性与成本核算、复现与 artifact、AI 论文精读。附带离线 eval_stats.py，做 bootstrap 置信区间、配对比较与 McNemar 检验。当用户做模型训练/评测、设计 AI 实验、比较 LLM 结果、复现论文或审阅 AI 论文时加载。
metadata:
  version: "1.0.0"
  source: "https://github.com/hhxpoint/research"
  scope: "AI/ML research rigor; general design lives in experiment-plan, thinking in research-thinking"
---

# AI Research · AI/ML 研究专项

本技能覆盖 AI 研究里最容易出错的四件事：**实验是否公平、评测是否有效、统计是否可靠、结果是否可复现**。
通用实验设计见 `experiment-plan`，因果与论证见 `research-thinking`，作图见 `scientific-visualization`。

## 0. 三个前提

1. **AI 结果对配置极度敏感**：prompt、解码、seed、数据顺序、框架版本都会改变数字；配置必须进 manifest。
2. **benchmark 是上界不是能力**：污染、饱和、协议差异会让分数虚高；结论要跨设置验证。
3. **成本是结果的一部分**：训练/推理成本、延迟、吞吐必须报告，否则"更好"不可复用。

## 1. 实验运行清单（run manifest）

每次 run 必须记录（模板 `templates/RUN_MANIFEST.json`）：

```json
{
  "run_id": "2026-12-02T13-40-00_llama3-8b_lora_r16",
  "git_commit": "abc1234",
  "config_hash": "sha256:...",
  "model": {"name": "meta-llama/Llama-3.1-8B", "revision": "main@2026-10-01", "dtype": "bf16"},
  "data": {"train": "s3://.../train.jsonl", "sha256": "...", "split": "v3"},
  "method": {"type": "lora", "r": 16, "alpha": 32, "targets": ["q_proj", "v_proj"]},
  "optim": {"lr": 2e-4, "batch": 128, "steps": 2000, "warmup": 100, "scheduler": "cosine"},
  "hardware": {"gpu": "A100-80G x4", "hours": 6.5},
  "seeds": [0, 1, 2, 3, 4],
  "eval": {"benchmarks": ["mmlu", "gsm8k"], "protocol": "EVAL_PROTOCOL.md", "decoding": {"temperature": 0.0}},
  "artifacts": {"adapter": "runs/.../adapter", "logs": "runs/.../logs", "wandb": "..."},
  "cost": {"gpu_hours": 26, "usd_estimate": 52},
  "status": "completed"
}
```

规则：
- `run_id` 唯一；失败 run 也保留（状态 `failed`/`killed`）。
- `revision`/`sha256`/`config_hash` 用于复现；API 模型记录快照日期。
- 原始日志只追加不修改；汇总表从日志生成。

## 2. 评测协议（eval protocol）

模板 `templates/EVAL_PROTOCOL.md`，至少冻结：
- 数据集与版本、划分、去污染规则；
- prompt 模板（完整文本）、few-shot 示例选择规则与顺序；
- 解码参数（temperature/top-p/max tokens/stop）、后处理与答案解析；
- 指标定义、样本量、重复次数、显著性检验；
- 基线列表与调参预算；
- 失败/超时/截断的处理规则。

原则：**所有方法同一协议、同一预算、同一 prompt 集合**；不同协议的结果不能并列排名。

## 3. 评测陷阱（详见 references/evaluation.md、llm-eval.md）

- **污染**：benchmark 进训练集；用时间切分、canary、改写题、扰动测试。
- **饱和/地板**：换更难子集或连续指标，否则无法区分方法。
- **prompt 敏感**：≥3 个模板，dev 选、test 只评一次；报告方差。
- **解码不一致**：greedy vs sampling 不能混比。
- **LLM-as-judge**：位置/长度/自我偏好；交换顺序、控制长度、与人类子集算一致性。
- **选择偏差**：只报最好 seed/数据集；用预注册主指标与多重比较校正。
- **数据泄漏**：预处理在划分前、近重复、未来信息。
- **成本隐瞒**：不报算力/延迟/美元，读者无法判断可复用性。

## 4. 统计（用 `scripts/eval_stats.py`）

```bash
# 均值与 95% bootstrap CI
python scripts/eval_stats.py summary --csv results.csv --column acc

# 配对比较（同题/同 seed）：差值 CI + 胜/负/平
python scripts/eval_stats.py paired --csv results.csv --a ours --b baseline

# 二分类结果的 McNemar 精确检验
python scripts/eval_stats.py mcnemar --csv results.csv --a ours --b baseline

# 分组汇总（多数据集/多模型）
python scripts/eval_stats.py summary --csv results.csv --column acc --group dataset
```

建议：
- ≥3 seeds；报告 mean、SD/CI、n。
- 配对比较优先（同数据/同 prompt），比独立均值更敏感。
- 多指标/多数据集 → Holm 或 BH 校正；主指标预注册。
- 不显著不等于等价；给 CI 与最小有意义效应（SME）。

## 5. 复现与 artifact（详见 references/reproducibility.md）

- 代码：固定依赖（lockfile/容器）、随机种子、确定性开关；记录 GPU/驱动/CUDA。
- 数据：版本 + 校验和 + 划分脚本；不提交受限数据。
- 模型：权重/checkpoint/commit；API 模型记录快照日期与参数。
- 一键复现：`scripts/run_all.sh` / `Makefile`；README 写清环境与预期耗时。
- Artifact 评审：匿名仓库、许可证、README、样例输出、资源需求。

## 6. 读 AI 论文（详见 references/reading-ai-papers.md）

四问：
1. **claim 是什么**：能力/机制/效率/泛化？对应哪张表？
2. **证据够吗**：数据、基线、协议、种子、预算、统计。
3. **替代解释**：更多参数/数据/算力、污染、prompt、judge、评测 artifact。
4. **能复现吗**：代码/数据/配置/成本；缺什么。

红旗：只报一个 benchmark、无种子、无预算、基线弱、test 调参、prompt 不披露、judge 即被测模型、污染未讨论、成本不报。

## 7. 交付前检查

- [ ] 每个 run 有 manifest，失败 run 也记录
- [ ] 评测协议冻结并披露，所有方法同协议同预算
- [ ] 污染检查与时间切分已做或明确说明
- [ ] ≥3 seeds，报告 CI/效应量；配对检验
- [ ] 主指标预注册；多重比较已校正
- [ ] 成本（训练/推理/延迟）已报告
- [ ] 代码/数据/模型版本可复现；artifact 匿名合规
- [ ] 能力/机制 claim 与证据强度匹配

## 8. References 索引

| 文件 | 内容 |
|---|---|
| `references/experiments.md` | 训练/微调/推理实验设计、预算、消融、失败处理 |
| `references/evaluation.md` | benchmark 效度、污染、统计、per-slice、排行榜陷阱 |
| `references/llm-eval.md` | prompt/解码敏感性、LLM-as-judge、人工评估、成本 |
| `references/reproducibility.md` | 环境/数据/模型版本、容器、artifact、复现清单 |
| `references/reading-ai-papers.md` | AI 论文精读法、红旗、复现计划 |
| `templates/RUN_MANIFEST.json` | 运行清单模板 |
| `templates/EVAL_PROTOCOL.md` | 评测协议模板 |
| `templates/MODEL_CARD.md` | 模型卡模板（用途/数据/指标/局限） |
