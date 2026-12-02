# 修改与返修：把"写完了"变成"站得住"

> 修改不是润色。修改是不断检验：claim 是否成立、证据是否足够、结构是否服务读者。
> 建议至少三轮：结构轮 → 证据轮 → 语言轮。顺序反了会白做。

## 1. 结构轮：反向大纲（reverse outline）

1. 把每段第一句抄到一张纸/一个文件。
2. 给每段标功能：`背景 / 缺口 / 方法 / 设置 / 结果 / 解释 / 局限 / 过渡`。
3. 检查：
   - 功能序列是否构成故事脊柱？有没有两个"背景"夹一个"结果"？
   - 是否有段落没有功能，或功能重复？
   - 每个 section 是否只服务一个 claim？
4. 删/并/移，而不是先改句子。
5. 重新朗读第一句序列，应像一份论证提纲。

## 2. 证据轮：claim-evidence 审计

建表（可直接用 `templates/paper-outline.md`）：

| claim | 出处（section/句） | 证据（文件/表/图/引用） | 对照 | 边界 | 状态 |
|---|---|---|---|---|---|
| C1 | Intro §1, Abstract | results/main.csv, Table 2 | strongest baseline, same budget | English news only | verified |
| C2 | §4.2 | ablation/table3.csv | remove component | 2 seeds | weak |

规则：
- 每个 claim 至少一条证据；没有就降级措辞或删。
- "weak" 证据不允许用强动词（demonstrates/causes）。
- 数字与源文件对不上，以源文件为准，全文统一。
- 引用逐条核验（DOI/作者/年份/结论是否被准确转述）；二手引用要读原文。
- 反 claim 必须有对照；没有对照就在 limitations 明说。

## 3. 语言轮：三遍法

1. **删**：删掉不承载信息的句子、重复的过渡、空泛评价、为凑页数的 related work。
2. **改**：长句拆短、名词化还原为动词、被动改主动（方法/结果）、统一术语与大小写。
3. **读**：朗读；标记回读点；请同领域读者读摘要/引言。
4. 跑 `scripts/manuscript_lint.py`，逐条判断，不盲从。

## 4. 审稿人心理模型

审稿人通常在 1–3 小时内形成判断，先看：标题/摘要 → 图表 → 引言贡献 → 方法是否可信 → 实验是否公平 → 写作是否可读。
因此：
- 摘要在 30 秒内给出"问题、做法、数字"。
- 主图/主表在 1 分钟内能看懂"我们 vs 最强基线"。
- 贡献列表与实验一一对应，审稿人不用猜。
- 页数限制内优先保证论证完整，不把关键证据赶到附录。

## 5. 返修流程（rebuttal / response letter）

1. **逐条编号**：R1.1、R1.2……复述原意见（可精简，不可改变意思）。
2. **分类**：editorial / scientific / statistical / policy / misunderstanding。
3. **每条三件套**：
   - 回应：接受 / 部分接受 / 礼貌反驳（给理由）。
   - 证据：新实验、补充分析、原文引用、统计检验。
   - 修改位置：页码/行号/新表图编号（修订版必须真的改了）。
4. **优先级**：影响结论的意见 > 影响可信度的意见 > 写作意见。
5. **不承诺做不到的事**：不在 rebuttal 里承诺"will add"却无法在 camera-ready 完成。
6. **语气**：感谢具体意见，不泛泛感谢；不辩论动机；不写"obviously/clearly"。

回复模板：

```
**R1.2** [scientific] The reviewer notes that the gain may come from a larger parameter count.
**Response:** We agree this is the main alternative explanation. We added a parameter-matched baseline
(Table 4, line 312): at equal parameters (1.3B), our method still improves +1.8 (95% CI [1.1, 2.5]).
We also report compute in Appendix B. We have revised §4.3 to state this explicitly.
**Change:** Table 4; §4.3, lines 310–318; Appendix B.
```

## 6. 常见审稿意见与应对

| 意见 | 本质 | 应对 |
|---|---|---|
| Novelty 不足 | 与最近工作差异不清 | 机制级对比表；补 nearest prior work 实验；缩小 claim 范围 |
| 基线太弱 | 证据不公 | 加强基线、同预算调参、同协议复现；报告失败基线 |
| 缺消融 | 增益来源不明 | 删除/替换/逐步添加；一次一个变量；报成本 |
| 统计不显著 | 证据强度不足 | 多种子、CI、效应量、检验；不显著就改写措辞 |
| 数据泄漏/污染 | 评测效度 | 去污染检查、时间切分、held-out 复测 |
| 写作难读 | 信息结构差 | 反向大纲、主题句、删 20% 字数 |
| 缺 limitations/伦理 | 合规 | 具体边界、风险、数据许可、AI 使用声明 |
| 要求更多数据集 | 泛化性 | 能补则补；不能补就明确适用范围并降级 claim |

## 7. 反驳的边界

可以反驳：
- 事实性误读（附原文位置与解释）。
- 方法上不可行/超出范围的要求（说明原因与替代证据）。
- 统计方法误用（给正确检验与结果）。

不要反驳：
- 审稿人的品味（除非影响结论）。
- 指出你写作不清（那是你的问题）。
- 用"future work"挡所有要求（至少给一项可完成的补充）。

## 8. 提交前最后 30 分钟

- [ ] 修订版真的包含回复信里承诺的每一处修改
- [ ] 页码/行号/表图编号与回复信一致
- [ ] 摘要与结论同步了修改后的数字
- [ ] 所有作者读过终稿；利益冲突/AI 使用/数据可用性声明齐全
- [ ] 匿名检查（作者、致谢、基金、PDF 元数据、代码链接）
- [ ] 页数、字体、参考文献格式符合 venue 要求
- [ ] 补充材料能独立运行/阅读，不含隐私与密钥
