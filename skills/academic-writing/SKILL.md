---
name: academic-writing
description: 顶级科研写作手册：从故事脊柱、标题摘要、引言漏斗、方法与结果、讨论与局限，到句子级清晰度、中英文风格与审稿回复。附带可离线运行的 manuscript_lint.py，检查 AI 腔、长句、未定义缩写与空泛措辞。当用户要写或改论文、摘要、引言、related work、返修信、学术邮件，或需要对中英文稿件做语言与论证层面的体检时加载。
metadata:
  version: "1.0.0"
  source: "https://github.com/hhxpoint/research"
  scope: "craft layer; pipelines live in academic-paper / scientific-writing / research-writing-skill"
---

# Academic Writing · 顶级科研写作手册

本技能只处理**写作决策**：写什么、按什么顺序写、每段承担什么功能、每句话是否让读者少猜一次。
排版交给 `paper-typesetting`，引用数据交给 `citation-management`，全流程编排交给 `academic-paper` / `academic-pipeline`。
不要在本技能里重复这些技能的内容。

## 0. 三条底线（先于任何技巧）

1. **证据先于表达**：每个数字、比较、因果句都必须指回实验记录、图表或原文；指不回就删或标"未核验"。
2. **一段一个功能**：每段只做一件事（立题、定位差距、解释设计、报告结果、排除替代解释）。说不清功能就删。
3. **强度匹配证据**：相关不写因果，单种子不写稳定，benchmark 领先不写机制更优。措辞升级必须伴随证据升级。

## 1. 写前 30 分钟（不做这一步，后面全是返工）

产出四件东西，写到 `notes/` 里：

1. **一句话研究问题**：`在 <场景> 下，<干预> 是否/如何影响 <可测量结果>，相对 <最强基线>。`
2. **主张账本**：主 claim ≤2 条；每条写 `claim / 证据文件 / 对照 / 边界`。没有证据的 claim 先标红。
3. **反 claim 清单**：最可能被审稿人用来解释你结果的 3 个替代原因（更多参数、更多数据、评测泄漏、调参预算、seed 运气、benchmark 伪影）。
4. **venue 契约**：页数、模板、匿名、引用格式、补充材料规则、AI 使用政策、可复现性要求。以官方最新页面为准，不凭记忆。

同时确定**读者画像**：该 venue 的审稿人默认知道什么、不知道什么。写作只补他们缺的，不教科书式铺陈。

## 2. 推荐写作顺序（不是从引言开始）

```
图表与结果表 → 方法 → 实验设置 → 结果叙述 → 讨论/局限
→ 引言 → related work → 摘要 → 标题 → 全文一致性 → 语言体检
```

理由：结果决定故事，故事决定引言，引言最后写才不会 overweight。先写图表还能尽早发现"证据撑不起 claim"。

## 3. 故事脊柱（全文唯一主线）

```
问题（真实空白） → 现有方法为何不够（最强 prior work，不是稻草人）
→ 我们的洞察（一句机制假设） → 方法如何实现洞察
→ 证据（主结果 + 消融/分析） → 边界（适用与失效条件）
```

- 主 claim 超过 2 条，通常意味着没想清楚；合并或降级为支撑性发现。
- 每个 section 对应脊柱上的一个环节；对应不上的段落，要么删，要么说明它服务哪个 claim。
- novelty 必须相对 **nearest prior work** 说明差异；"first to" 必须能检索验证，否则不写。

## 4. 分节蓝图（详见 references/structure.md）

| 部分 | 必须回答的问题 | 常见死法 |
|---|---|---|
| 标题 | 做了什么 + 在什么场景 + 关键限定 | "Towards/Exploring/A Study of" 无信息开头 |
| 摘要 | 背景→空白→做法→关键数字→意义/边界 | 只有背景与口号，没有数字 |
| 引言 | 领域现状→具体缺口→我们的做法→贡献与证据 | 文献清单式铺陈，缺口靠"据我们所知" |
| 方法 | 实际做了什么，别人能否复现 | 只讲直觉，隐藏数据划分/超参/预算 |
| 实验 | 每个 claim 对应哪个表/图，对照是否公平 | 弱基线、不同评测协议、只报均值 |
| 讨论 | 机制解释、替代解释、适用边界 | 把相关性写成因果，limitations 写套话 |
| 结论 | 一句话贡献 + 一句边界 | 复读摘要，加入新 claim |

**摘要公式（150–250 词）**：背景 1 句 → 空白 1 句 → 做法 1–2 句（机制级）→ 关键结果 1–2 句（带数字与基线）→ 意义/边界 1 句。摘要里的每个数字必须与正文表格完全一致。

**贡献列表 2–4 条**，每条可检验：`We show that <X> under <Y>, supported by <evidence>.` 不写"we propose a novel framework"。

## 5. 段落与句子（详见 references/sentence-craft.md）

### 段落

- **主题句先行**：第一句说本段结论/功能，后文提供证据与解释；不要把结论埋在第 5 行。
- **一段一义**：出现第二个转折（however/but/另外）时，考虑分段。
- **信息流**：旧信息在句首，新信息在句尾；下一句的主语尽量承接上一句的尾巴（given-new）。
- **长度**：英文段 90–180 词，中文段 150–300 字；超过就检查是否混入了两个功能。

### 句子

- 一个句子一个主谓结构；超过 35 个英文词或 60 个汉字，优先拆。
- 少用名词化：`perform an evaluation of` → `evaluate`；`进行对比分析` → `对比`。
- 动词承担信息：`is indicative of` → `indicates`；`has the ability to` → `can`。
-  hedging 分级：`may suggest`（弱）→ `is consistent with`（中）→ `shows`（强）→ `demonstrates causally`（需干预证据）。不要全文一律 `may`。
- 数字规范：给单位、样本量、误差类型（SD/SE/95% CI）、比较基线；百分比写清基数；小数位不超过测量精度。
- 缩写首次出现给全称；摘要与正文各自定义一次；标题尽量不用缩写。
- 术语一致：同一概念全文一个词；不要 method/framework/approach 随机轮换。

### 反 AI 腔

禁用或极度节制：`delve into`、`it is important to note`、`in today's rapidly evolving landscape`、`a testament to`、`plays a crucial role`、`pave the way`、`shed light on`、`unlock the potential`、`seamlessly`、`robustly`、`leverage`（作动词）、`utilize`、`myriad`、`realm`。
中文对应：`随着……的快速发展`、`众所周知`、`值得注意的是`（连续出现）、`综上所述`、`不仅……而且……`、`进行……的研究`、`具有一定的……意义`。
替换原则：删掉不损失信息就删；不能删就换成具体动作、对象与数字。

## 6. 中英文写作（详见 references/chinese-academic.md）

- **英文**：短句优先；主动语态优先（方法/结果）；避免堆叠介词短语；避免 `the fact that`；比较句写全 `compared with what, on what metric, under what protocol`。
- **中文**：先结论后展开；少用"被"字句与长定语；术语首次给英文原文；数字与单位用半角并加空格（`3.2 GB`）；中英文之间加空格；避免"的的不休"。
- **中译英**：不要逐句直译；先抽主干（谁做了什么→结果如何），再补逻辑连接；检查主谓一致、冠词、时态（方法用过去时，普遍结论用现在时）。
- **英译中**：保留公式、变量名、模型名、数据集名与引用键；术语按领域惯例，不硬译。

## 7. 返修与审稿回复（详见 references/revision.md）

1. 逐条编号复述 reviewer comment（不改写、不合并、不遗漏）。
2. 分类：`editorial / scientific / statistical / policy / misunderstanding`。
3. 每条给三件事：**回应**（接受/部分接受/礼貌反驳）、**证据**、**修改位置**（页码/行号/新表图）。
4. 反驳只反驳论证，不反驳人；先承认对方观察合理，再给出为何不改变结论的证据。
5. 不 scope creep：审稿人没要求的新实验，若要做，说明它如何强化原 claim。
6. 回复信本身也要过语言体检；情绪性词语（obviously、clearly、we strongly believe）删掉。

## 8. 语言体检工具

```bash
python scripts/manuscript_lint.py paper.md paper.tex --strict
python scripts/manuscript_lint.py draft.md --json > lint.json
```

检查项：AI 腔短语、超长句、超长段、未定义缩写、空泛强调（significant/novel/state-of-the-art 缺少上下文）、中文病句模式、重复句首、全角/半角混排。
规则是启发式，**只用来定位，不自动改稿**；每条命中都要人来判断是否真问题。

## 9. 交付前写作检查（任何一项不过就不要说"完成"）

- [ ] 摘要、引言、结果、结论的 claim 完全一致，没有正文外新 claim
- [ ] 每个数字能指回表格/图/实验记录；误差类型与 n 写清
- [ ] 最强 prior work 被准确引用并说明差异；没有稻草人
- [ ] 每个实验有对照、同协议、同预算；负结果与偏差照写
- [ ] 图在最终尺寸与灰度下可读；图表标题自足（不看正文也能懂）
- [ ] limitations 具体到"什么条件下不成立"，不是"未来工作很多"
- [ ] 匿名要求、页数、引用格式、AI 使用声明全部合规
- [ ] 朗读一遍：没有需要回读的句子，没有为凑字数的段落

## 10. References 索引

| 文件 | 内容 |
|---|---|
| `references/structure.md` | 标题/摘要/引言/方法/结果/讨论/结论的分节模板与顶会实例拆解 |
| `references/sentence-craft.md` | 段落信息流、动词、hedging、数字、缩写、中式英语与 de-AI-slop |
| `references/revision.md` | 反向大纲、claim-evidence 审计、逐条返修、审稿人心理 |
| `references/chinese-academic.md` | 中文期刊/学位论文写作、GB/T 7714、中英混排与翻译腔 |
| `templates/paper-outline.md` | 可直接复制的论文骨架与主张账本 |
| `templates/rebuttal.md` | 逐条回复模板（含分类与证据栏） |
