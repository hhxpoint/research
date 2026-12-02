---
name: research-stack
description: 科研技能栈总入口：按任务路由到文献仓库、文献综述、实验计划、结果分析、论文写作、排版、审稿返修、引用校验、图表、顶会模板、科研思考与 AI 实验评测等具体技能，并给出顶会投稿、中文期刊、系统综述、全流程自主、指标迭代、文献仓库、投稿排版七条推荐流水线。当用户要做科研（选题、读文献、做实验、写论文、排版、润色、返修、查引用、投稿）但不确定该用哪个技能时，先加载本技能。
metadata:
  version: "0.2.0"
  generated: "2026-12-02"
  source: "https://github.com/hhxpoint/research"
---

# Research Stack：科研技能路由

本机已安装一套科研技能（DSH 用户级 `~/.dsh/skills/`，安装源：`hhxpoint/research`）。
本技能只做**路由与流水线编排**，具体方法论在对应技能里；不要在本技能里重复长篇写作指导。

## 1. 技能地图（先查表，再加载具体技能）

| 任务 | 首选技能 | 备注 |
|---|---|---|
| 建本地文献库 / 导入 BibTeX / 去重 / 证据矩阵 / 周报 | `literature-vault` | SQLite + 笔记 + `lit_vault.py`，离线 |
| 找论文 / 读单篇 / related work / 文献速览 | `research-lit` | 检索与研究问题拆解 |
| 系统综述 / PRISMA / 元分析 / 事实核查 | `deep-research` | ARS 13-agent 研究团队（8 模式） |
| 系统综述的标题摘要筛选、PRISMA 计数、kappa | `sr-screener` | 需要已有 protocol / 候选文献库 |
| 判断 idea 值不值得做 / 假设 / 因果 / 决策 / 红队 | `research-thinking` | 问题框架、论证、kill criteria |
| 把 idea 变成实验计划：消融矩阵、算力预算、运行顺序 | `experiment-plan` | claim-driven |
| AI/LLM 实验设计、评测协议、统计检验、复现 | `ai-research` | 含 `eval_stats.py`（bootstrap/McNemar） |
| 实验结果统计、对比表、趋势与下一步实验 | `analyze-results` | 先有 results 文件 |
| 英文论文成稿 / 分节起草 / 修订 / 摘要 / 格式转换 | `academic-paper` | 11 模式，含 citation-check 与 rebuttal-audit |
| 论文语言/结构/摘要/引言/返修信/中英润色 | `academic-writing` | 顶刊写作手艺 + `manuscript_lint.py` |
| LaTeX/Typst/Word 排版 / 模板 / 投稿前格式检查 | `paper-typesetting` | 含 `preflight.py` 与可编译脚手架 |
| 预投稿审稿 / 模拟审稿意见 / 审稿人培训 | `academic-paper-reviewer` | 5 席位评审面板 |
| 从 0 到投稿的全流程（10 阶段 + 诚信闸门） | `academic-pipeline` | 编排前四个技能 |
| 中文写作 / 润色 / 中文返修信 | `research-writing-skill` | 保留公式、术语、数字 |
| 引用校验 / BibTeX / DOI→BibTeX / OpenAlex/PubMed | `citation-management` | 有 `validate_citations.py` |
| 期刊级图表（多面板、色盲友好、导出规格） | `scientific-visualization` | matplotlib/seaborn |
| 顶刊顶会模板：Nature/Science/Cell/NeurIPS/PLOS/NIH/NSF | `venue-templates` | LaTeX 脚手架 |
| 指标驱动的迭代循环（改一处→机械验证→keep/revert） | `autoresearch` | 适用于代码、实验、写作等可度量目标 |
| 从 0 到定稿的自主科研流程（选题→文献→实验→写作→审稿→定稿） | `auto-research` | 状态机 + 代码门禁 + 证据审计，可跨天恢复 |
| 研究手艺：作图/写作/实验设计/观察/现象理解 | `research-craft` | 质量规则与反模式，按主题读 references |
| 科研总入口（本技能） | `research-stack` | 不确定时先加载 |

## 2. 推荐流水线

### A. 英文顶会/顶刊投稿（推荐）
1. `deep-research` 立题 + 文献地图（产出 `IDEA.md` / `RELATED_WORK.md`）
2. `experiment-plan` → 产出实验矩阵与算力预算
3. 跑实验 → `analyze-results` 产出 `RESULTS.md`（含对比表与统计）
4. `venue-templates` 选模板 → `academic-paper` 成稿
5. `academic-paper-reviewer` 预审一轮 → `academic-paper` 的 revision 模式返修
6. `citation-management` 校验全部引用 → `scientific-visualization` 出图
7. 投稿后：`academic-paper` 的 `rebuttal-audit` 模式处理审稿意见

### B. 中文期刊 / 组会报告 / 学位论文
1. `research-lit` 或 `deep-research` 做文献与问题梳理
2. `research-writing-skill` 写作/润色/返修（保留术语与实测数字）
3. `scientific-visualization` 出图 → `office`/`office-docx` 落盘为 Word/PDF

### C. 系统综述 / PRISMA
1. `deep-research` 的 systematic review 模式
2. `sr-screener` 做双盲筛选、冲突裁决与 PRISMA 计数
3. `academic-paper` 的 `lit-review` 模式成稿

### D. 全流程自主科研（跨天、可审计）
`auto-research`：先 `init` 建项目 → 按阶段填产物 → `check`/`advance` 过门禁；
适合从想法到投稿的完整推进，门禁不过就补证据（详见该技能正文与 `docs/auto-research.md`）。

### E. 可度量的迭代优化（实验/代码/内容）
`autoresearch`：明确 `Metric:` 与 `Verify:` → 一次只改一处 → 先 commit 再验证 → keep/revert → TSV 记账。

### F. 文献仓库驱动的课题（从读到写）
1. `literature-vault` 建库 → `import-bib` 导入已有文献 → 设定状态与标签
2. `research-lit` 补充检索 → 新论文入库 → 筛选/精读，笔记写满 8 问
3. `research-thinking` 做缺口分析与假设 → `experiment-plan` 出实验矩阵
4. 结果回来后 `literature-vault` 更新证据矩阵 → `academic-writing` 写 related work
5. 每周 `digest` + `lint` 维护仓库；写作引用从 vault 导出 `.bib`

### G. 从草稿到投稿的写作/排版冲刺
1. `academic-writing` 反向大纲 → 结构轮 → 证据轮
2. `paper-typesetting` 套官方模板 → 编译通过 → 图表版式
3. `manuscript_lint.py` 语言体检 → 人工逐条判断修改
4. `citation-management` 校验引用 → `preflight.py` 格式体检
5. `academic-paper-reviewer` 预审 → `academic-writing` 返修 → 再次 preflight

## 3. DSH 使用注意

- 上表中的 agent 数量（13/12/7）来自上游 Claude Code 实现，在 DSH 里表现为**方法论与角色清单**，不是真正的多 agent 常驻团队。需要独立评审视角时，用 DSH 的 `subagent` 工具模拟（例如把论文交给一个"审稿人"子代理）。
- 上游的 slash commands / hooks / MCP server 未移植；遇到时按技能正文的流程用当前工具执行。
- 产出约定：中间产物放 `notes/`（如 `IDEA.md`、`EXPERIMENT_PLAN.md`、`RESULTS.md`），成稿放 `paper/`；引用校验结果与图表放 `evidence/`。
- 引用与数字必须可回溯：任何引用先过 `citation-management` 的校验脚本，任何数字注明来源文件/表格。
- 不要同时加载多个长技能正文；按流水线阶段逐个加载，避免上下文膨胀。

## 4. 交付前自检清单

- [ ] 每个 claim 有证据（实验结果文件 / 论文原文 / 数据表）
- [ ] 引用全部通过校验（无编造、作者年份一致）
- [ ] 图表有坐标轴单位、误差线说明、色盲友好
- [ ] 论文包含 limitations / ethics / data availability / AI 使用声明
- [ ] 返修回复逐条对应 reviewer comment，并给出修改位置
