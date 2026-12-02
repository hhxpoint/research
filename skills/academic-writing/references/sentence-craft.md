# 句子与段落：让读者一遍读懂

> 目标不是"高级"，而是**低歧义、低回读、可检验**。学术写作的优雅来自准确与节奏，不来自长难句。

## 1. 段落的信息结构

一个合格段落 = 主题句 + 证据 + 解释 +（可选）过渡。

```
[主题句] 声明本段要证明/解释什么。
[证据] 数据、引用、实验设置、对比。
[解释] 为什么这能支持主题句；排除显而易见的替代解释。
[过渡] 下一段要解决什么（可省略，靠主题句承接）。
```

自检：
- 遮住段落最后一句，主题句还成立吗？
- 遮住主题句，读者能自己总结出主题吗？能，说明主题句可更直接。
- 段落里有没有两个"但是"？有就拆。

## 2. given-new：旧信息在前，新信息在后

差：`A 2.1-point gain on MMLU was observed. The model uses grouped-query attention.`
好：`The model uses grouped-query attention. This design yields a 2.1-point gain on MMLU.`

规则：
- 句子主语尽量承接上一句的已知信息。
- 句尾放新信息，下一句开头再捡起它。
- 不要每句都换主语（we/this/it/the method 轮换会造成指代混乱）。

## 3. 动词承担信息

| 弱表达 | 改写 |
|---|---|
| perform an evaluation of | evaluate |
| conduct an analysis of | analyze |
| is indicative of | indicates |
| has the ability to | can |
| make a comparison between | compare |
| provide a description of | describe |
| 对……进行对比分析 | 对比…… |
| 对结果进行了讨论 | 讨论结果 |
| 具有较高的准确性 | 准确率更高（给数字） |

避免 `there is/are` 开头（中文"存在着"），直接把主语拉到句首。

## 4. 句子长度与节奏

- 英文：平均 18–25 词；>35 词强制拆；连续 3 句 >28 词就调整节奏。
- 中文：平均 25–40 字；>60 字考虑拆；避免"的"字长定语套娃。
- 长短交替：一个长句（关系/条件）后接一个短句（结论），读者有落点。
- 列表不是万能：3 项以上并列且每项有解释时，用列表；否则用句子。

拆句示例：
差：`Our method, which combines a retrieval module that is trained with contrastive objectives and a reranker that is initialized from a larger model, improves accuracy on three benchmarks under a fixed compute budget.`
好：`Our method combines a contrastively trained retriever with a reranker initialized from a larger model. Under a fixed compute budget, it improves accuracy on three benchmarks.`

## 5. Hedging 阶梯（措辞强度必须匹配证据）

| 证据 | 允许措辞 |
|---|---|
| 单次观察/个案 | `we observed`, `in our runs` |
| 多种子、同分布 | `consistently improves`, `across five seeds` |
| 多数据集、多协议 | `generalizes to`, `holds across` |
| 控制变量的关联 | `is associated with`, `predicts` |
| 干预实验 | `causes`, `leads to`（需随机化/干预设计） |
| 机制证据（探针/消融链） | `is consistent with the mechanism that`, `supports` |

禁止跳级：
- 相关性→因果：`X correlates with Y` ≠ `X improves Y`。
- 单种子→稳定：`+2.1`（一次）≠ `consistently outperforms`。
- benchmark 领先→机制更优：只能写"在该 benchmark 上更好"，机制需要额外证据。
- 不显著→等价：需要等价检验（TOST）与预设边界，不能写"no difference"。

## 6. 数字与比较

每处比较必须能回答：**和谁比、在什么数据上、用什么指标、什么协议、多少样本、误差多大**。

模板：`On <dataset> (<split>, n=<N>), <method> improves <metric> from <baseline±err> to <ours±err> (<+x.x>, 95% CI [a,b]; <k> seeds).`

规则：
- 百分比给基数（`2.1 points` vs `2.1%`）。
- 相对提升与绝对提升分开写；大基数上的小相对提升要谨慎。
- 小数位 ≤ 测量精度；不要 `73.42%` 来自 100 个样本。
- 误差类型写清：SD / SE / 95% CI / IQR；误差线在图中也要写。
- 单位统一（GB vs GiB、ms vs s）；中文数字与单位间加空格。

## 7. 缩写、符号与术语

- 缩写首次出现：`large language models (LLMs)`；摘要与正文各自定义。
- 标题不用缩写，除非是领域通用（DNA、GPU）。
- 符号表一次性给全；同一个符号不要表示两个量。
- 术语一致：`method` / `approach` / `framework` 选一个；`dataset` / `benchmark` / `corpus` 不混用。
- 模型名、数据集名、API 名保持官方大小写（GPT-4、ImageNet、PyTorch）。

## 8. 引用与叙述

- 引用是证据，不是装饰：每个引用后面说清它支持哪一句。
- 不写"many studies have shown"（哪些？几篇？结论一致吗？）。
- 不用"recent works"泛指；给具体年份与代表工作。
- 自引要克制且相关；审稿人能看出来。
- 引用格式由 venue 决定；正文用 citation key，不手写编号。

## 9. 中文写作的八个高频病

1. **的的不休**：`该方法的有效的性能提升的稳定性` → `该方法能稳定提升性能`。
2. **被字句滥用**：`结果被我们观察到` → `我们观察到`。
3. **进行/实现 + 名词**：`进行实验` → `实验`；`实现了提升` → `提升`。
4. **长定语前置**：`一个能够在低资源条件下保持稳定性能的模型` → `该模型在低资源条件下仍保持稳定`。
5. **连接词堆积**：`首先……其次……然后……最后` 连续出现，改用逻辑关系（因果/对比/递进）。
6. **空泛评价**：`具有重要的理论意义和实用价值` → 给具体影响对象与机制。
7. **英文直译**：`这允许我们能够……` → `这使得我们可以……` 或直接说结果。
8. **标点混用**：中文句用全角标点；英文词块内部用半角；中英文之间加空格；数字与单位之间加空格。

## 10. 反 AI 腔替换表

| 套话 | 处理 |
|---|---|
| delve into | examine / study / measure |
| it is important to note that | 删除，直接说事实 |
| in today's rapidly evolving landscape | 删除或写具体年份/趋势 |
| a testament to | shows / demonstrates（给证据） |
| plays a crucial role | 具体做什么（affects X by Y） |
| pave the way for | enables / is a step toward（给边界） |
| shed light on | explains / clarifies（给机制） |
| unlock the potential | improves / enables（给数字） |
| seamlessly integrate | integrate（删 seamlessly） |
| robustly | 给鲁棒性测试条件，否则删 |
| leverage (verb) | use / exploit |
| utilize | use |
| 随着……的快速发展 | 写具体变化与时间 |
| 众所周知 | 删除，给引用 |
| 值得注意的是 | 只保留真正反直觉的一点 |
| 综上所述 | 直接给结论 |
| 不仅……而且…… | 拆成两句，各给证据 |
| 具有广阔的应用前景 | 写具体场景与限制 |

## 11. 朗读与终检

- 朗读全文：每处需要回读的句子做标记，改到一遍过。
- 每段第一句连起来读：应构成全文论证大纲。
- 每段最后一句连起来读：应能看出段落间的推进关系。
- 用 `scripts/manuscript_lint.py` 定位长句、AI 腔、未定义缩写；工具只定位，不替代判断。
- 找一位不了解该工作的同领域读者读摘要与引言，5 分钟内说出"问题、做法、证据"即通过。
