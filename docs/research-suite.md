# Research Suite v0.4：写作 / 排版 / 思考 / 文献仓库 / AI 评测

> v0.4.0 新增五个原创 DSH 技能。目标：把科研过程里最容易"靠感觉"的五个环节，
> 变成可执行、可检查、可复现的工程。全部 MIT、离线、标准库优先。

## 1. 为什么是这五个

现有技能栈已经覆盖"流水线"（ARS 论文/审稿/编排、K-Dense 写作/引用/图表、ARIS 文献/实验），
但仍有五个空白：

| 空白 | 后果 | 新技能 |
|---|---|---|
| 写作只有流程，没有句子级手艺 | 内容对但读起来费劲，审稿人先扣印象分 | `academic-writing` |
| 模板只有脚手架，没有排版工程与 preflight | 编译错误、缺图、页数超限、匿名泄露 | `paper-typesetting` |
| 实验有计划，但缺少问题/论证/因果/决策层 | 做完才发现问题不值得问 | `research-thinking` |
| 文献散落在 PDF/书签/聊天里 | 写作时找不到证据，重复读 | `literature-vault` |
| AI 实验配置不可追溯、评测不可比 | 数字不可信、不可复现 | `ai-research` |

## 2. `academic-writing`

**定位**：写作决策层。不替代 `academic-paper` 的流水线，也不替代 `scientific-writing` 的
reporting guideline；它回答"这一段为什么存在、这句话读者要不要回读"。

**核心内容**：
- 故事脊柱：问题→缺口→洞察→方法→证据→边界；
- 分节蓝图：标题/摘要/引言/方法/结果/讨论/结论/related work；
- 句子级规则：given-new、动词、hedging 阶梯、数字与缩写、反 AI 腔；
- 中英文写作与翻译腔清除；
- 返修：反向大纲、claim-evidence 审计、逐条回复。

**工具**：
```bash
python scripts/manuscript_lint.py paper.md paper.tex --strict
python scripts/manuscript_lint.py draft.md --json > lint.json
```
启发式检查 AI 腔、超长句/段、未定义缩写、空泛强调、中文病句模式、中英混排。
只定位，不自动改稿。

**典型用法**：初稿完成后先跑 lint，再按 `references/revision.md` 做结构轮与证据轮。

## 3. `paper-typesetting`

**定位**：排版工程与投稿前检查。图的设计仍归 `scientific-visualization`。

**核心内容**：
- LaTeX 目录/导言区/编译/报错/图表/交叉引用/匿名/camera-ready；
- Typst 快速草稿与迁移注意事项；
- Word 样式/域/题注/PDF 导出/返修 tracked changes；
- 中文期刊/学位论文：ctex、字体字号、GB/T 7714、双栏、标点混排；
- 表格三线表、图注四要素、分辨率与可访问性；
- 投稿前 preflight 清单。

**工具**：
```bash
python scripts/preflight.py paper/ --main main.tex --max-pages 9 --anonymous
python scripts/preflight.py paper/ --json > preflight.json
```
检查：引用键/标签/图片路径、重复键、bib 缺字段、TODO、LaTeX 日志
（undefined citation/reference、overfull、字体告警）、PDF 页数/元数据/字体嵌入（依赖
`pdfinfo`/`pdffonts`，缺失时明确报告跳过）。

**脚手架**：`assets/latex-starter/`（article + booktabs + siunitx + cleveref，可编译）、
`assets/typst-starter/`（含中文字体设置示例）。

## 4. `research-thinking`

**定位**：判断层。问题是否真、假设是否可检验、论证是否有 warrant、因果是否成立、下一步是否值得。

**核心内容**：
- 问题框架：FINER、缺口四来源、伪缺口、范围控制、选题品味；
- 假设：五要素、可证伪、辅助假设、竞争假设、预注册、效应量；
- 论证：Toulmin 六要素、warrant、反例、常见逻辑谬误、类比边界；
- 因果：DAG、混杂/选择/对撞、识别策略、ML 泄漏与 shortcut；
- 决策：EV、信息价值、预尸检、kill criteria、成本核算、决策日志；
- AI 推理：能力声明、涌现、污染、judge、机制证据、规模混淆。

**典型用法**：立项前写一页纸模板；实验前做预尸检；投稿前做红队问答。

## 5. `literature-vault`

**定位**：本地文献大仓库。不是 Zotero 替代品，而是"写作时可检索的证据库"。

**结构**：
```
vault/
├─ vault.db            SQLite（元数据/状态/标签/事件/笔记全文）
├─ vault.json
├─ papers/<key>.md     结构化精读笔记（8 问）
├─ inbox/ exports/
```

**CLI**：
```bash
python scripts/lit_vault.py init VAULT
python scripts/lit_vault.py import-bib VAULT refs.bib
python scripts/lit_vault.py add VAULT --title ... --authors ... --year 2024 --doi ...
python scripts/lit_vault.py search VAULT "query"      # 中英文子串检索
python scripts/lit_vault.py note VAULT KEY             # 创建/定位笔记
python scripts/lit_vault.py reindex VAULT              # 笔记同步进检索
python scripts/lit_vault.py status VAULT KEY read
python scripts/lit_vault.py tag VAULT KEY +baseline -todo
python scripts/lit_vault.py export VAULT --format bib|csv|md -o exports/x
python scripts/lit_vault.py stats|lint|dedupe|digest|doctor VAULT
```

**状态机**：inbox → screen → read → synthesized → archived。
`lint` 检查缺 DOI/字段、重复、模板笔记、TODO、stale inbox；`doctor` 检查 DB 完整性、
缺失/孤立笔记。

**与其它技能**：`research-lit` 找论文 → 入库；`citation-management` 校验；`deep-research`/
`sr-screener` 用导出 CSV 做筛选；`academic-writing` 从证据矩阵写 related work。

## 6. `ai-research`

**定位**：AI/LLM 实验与评测的严谨性层。通用实验设计仍在 `experiment-plan`。

**核心内容**：
- run manifest：模型 revision、数据校验和、配置 hash、硬件、成本、失败 run；
- 评测协议：数据/污染/prompt/解码/后处理/统计/切片全部冻结；
- 评测陷阱：污染、饱和、prompt 敏感、judge 偏差、选择偏差、成本隐瞒；
- 统计：≥3 seeds、CI、配对检验、多重比较、效应量；
- 复现与 artifact：环境/数据/模型/一键脚本/模型卡；
- 读 AI 论文：四问与红旗清单。

**工具**：
```bash
python scripts/eval_stats.py summary --csv results.csv --column acc --group dataset
python scripts/eval_stats.py paired  --csv results.csv --a ours --b baseline
python scripts/eval_stats.py mcnemar --csv results.csv --a ours --b baseline
```
bootstrap 置信区间（固定 seed）、配对差值 CI、胜/负/平、精确 sign test、McNemar 精确检验。

**模板**：`templates/RUN_MANIFEST.json`、`EVAL_PROTOCOL.md`、`MODEL_CARD.md`。

## 7. 组合流水线

### 从文献到论文
```
literature-vault（建库/笔记/矩阵）
→ research-thinking（缺口/假设/预尸检）
→ experiment-plan（矩阵/预算）
→ ai-research（manifest/协议/统计）
→ academic-writing（结构/句子/返修）
→ paper-typesetting（模板/preflight）
```

### 每周维护
```
lit_vault.py digest --days 7 → 清理 inbox → 推进 1–2 篇到 synthesized
→ lit_vault.py lint/dedupe → 备份 vault.db + papers/
```

## 8. 质量门禁

| 阶段 | 门禁 |
|---|---|
| 文献入库 | 有 DOI/URL 与来源；笔记 8 问；引用核验 |
| 实验 | manifest 完整；协议冻结；失败 run 保留 |
| 统计 | ≥3 seeds；CI；配对检验；多重比较校正 |
| 写作 | claim-evidence 表；lint 通过（逐条判断）；摘要数字一致 |
| 排版 | preflight 无 FAIL；字体嵌入；匿名检查 |
| 投稿 | 页数/格式/声明/补充材料齐全；人工终检 |

## 9. 维护

- 五个技能均为 `local` source（MIT），锁文件逐文件 sha256；
- 修改内容后必须 `build_lock.py --from-installed` 重建锁；
  `apply_notices.py --write` 会补齐 `NOTICE/LICENSE/DSH-PORT`；
- 脚本只依赖标准库；新增依赖需在 `docs/dsh-skill-spec.md` 与本文件说明；
- 测试覆盖 CLI 主路径与错误路径；CI 在 Linux/Windows × Python 3.10/3.12 运行。
