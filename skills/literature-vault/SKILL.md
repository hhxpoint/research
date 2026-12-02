---
name: literature-vault
description: 本地文献大仓库：用 SQLite + BibTeX + 结构化阅读笔记管理成百上千篇论文，支持导入、去重、检索、状态流转、标签、引用导出、证据矩阵、周报与体检。附带离线 lit_vault.py。当用户要建文献库、整理 Zotero/BibTeX、做 related work 证据表、追踪阅读进度、批量检索本地笔记或生成综述素材时加载。
metadata:
  version: "1.0.0"
  source: "https://github.com/hhxpoint/research"
  scope: "local literature repository; online retrieval lives in research-lit / citation-management"
---

# Literature Vault · 本地文献大仓库

目标：把"读过、想过、引用过"的论文沉淀成**可检索、可追溯、可复用**的本地资产，
而不是散落在浏览器书签、PDF 文件夹和聊天记录里。

```
vault/
├─ vault.db              # SQLite：元数据、状态、标签、事件、笔记全文
├─ vault.json            # 配置（名称、创建时间、模板版本）
├─ papers/<citekey>.md   # 结构化精读笔记（主知识资产）
├─ inbox/                # 待读 PDF/草稿（可选）
├─ exports/              # 导出的 .bib / .md / .csv
└─ library.bib           # 可选：全库 BibTeX 快照（export 生成）
```

## 0. 设计原则

1. **元数据与笔记分离**：DB 管检索与状态，Markdown 管思考；两者用 citekey 关联。
2. **离线优先**：不依赖网络；检索、导出、体检都在本地完成。
3. **可迁移**：DB 是 SQLite，笔记是纯 Markdown，随时可被 Zotero/Obsidian/脚本接管。
4. **证据可追溯**：每条笔记写清"哪句话支持哪个 claim"，引用前必核验。
5. **版权边界**：PDF 与出版社版本不要提交到公开仓库；公开库只放元数据、笔记与 BibTeX。

## 1. 快速开始

```bash
# 1) 建库
python scripts/lit_vault.py init D:\research\lit-vault

# 2) 导入 BibTeX（Zotero/Google Scholar/DBLP 导出）
python scripts/lit_vault.py import-bib D:\research\lit-vault refs.bib

# 3) 手动加一篇（无 BibTeX 时）
python scripts/lit_vault.py add D:\research\lit-vault \
  --title "Attention Is All You Need" --authors "Vaswani, Ashish; Shazeer, Noam" \
  --year 2017 --venue "NeurIPS" --doi "10.48550/arXiv.1706.03762" \
  --tags "transformer,attention,foundational"

# 4) 找文献（英文/中文都支持）
python scripts/lit_vault.py search D:\research\lit-vault "retrieval augmented generation"

# 5) 精读并写笔记
python scripts/lit_vault.py note D:\research\lit-vault vaswani2017attention
# 编辑 papers/vaswani2017attention.md 后：
python scripts/lit_vault.py reindex D:\research\lit-vault

# 6) 状态流转（inbox → screen → read → synthesized → archived）
python scripts/lit_vault.py status D:\research\lit-vault vaswani2017attention read

# 7) 导出引用/证据矩阵/周报
python scripts/lit_vault.py export D:\research\lit-vault --format bib --tag transformer -o exports/transformer.bib
python scripts/lit_vault.py export D:\research\lit-vault --format csv -o exports/matrix.csv
python scripts/lit_vault.py digest D:\research\lit-vault --days 7
```

所有命令的路径可以放在参数里，也可以用环境变量 `LIT_VAULT` 提供；主要查询命令支持 `--json`。
路径含空格时加引号。

## 2. 状态机

| 状态 | 含义 | 进入下一状态的条件 |
|---|---|---|
| `inbox` | 已收集，未筛 | 读标题/摘要，判断相关性 |
| `screen` | 初筛通过 | 读引言/结论，确认能回答某个问题 |
| `read` | 精读完成 | 有结构化笔记：claim/方法/证据/局限 |
| `synthesized` | 已进入综合 | 在 `SYNTHESIS.md` 或证据矩阵中被使用 |
| `archived` | 暂不使用 | 写明原因（不相关/质量不足/被替代） |

规则：
- 不要跳过 `screen` 直接 `read`；大部分论文不该精读。
- `read` 必须有笔记；`synthesized` 必须能指到综述/矩阵中的位置。
- 状态变更写入事件表，`digest` 会展示近期变化。
- 归档不是删除；保留元数据与笔记，便于回溯。

## 3. 笔记规范（详见 templates/NOTE.md）

每篇笔记回答 8 个问题：
1. 一句话结论（作者 claim，用自己的话）；
2. 问题与动机；
3. 方法与关键假设；
4. 数据/实验/评测协议；
5. 主要结果（带数字与基线）；
6. 局限与失效条件（你判断的，不只是作者写的）；
7. 与我课题的关系（支持/反驳/可复用/仅背景）；
8. 可引用片段（原文位置 + 页码/章节）。

规则：
- 只写"我理解后的话"，不整段复制摘要。
- 数字必须与原文一致；不确定写"未核验"。
- 区分作者 claim 与你的判断。
- 笔记里出现的引用也要核验；不引二手转述。

## 4. 检索与综合

- `search` 覆盖标题、作者、venue、标签、摘要与笔记全文；多关键词 AND。
- 中文查询按子串匹配；英文按词匹配（大小写不敏感）。
- `list --status inbox --sort added` 管理待读队列；`digest` 给每周节奏。
- `lint` 找缺 DOI、缺年份、重复题名、空笔记、TODO 残留。
- `dedupe` 按 DOI/规范化题名报重复组（只报告，不自动合并）。
- 综合方法见 `references/synthesis.md`：主题综合、证据矩阵、缺口分析、related work 写作。

## 5. 与其它技能的配合

| 任务 | 技能 | 衔接方式 |
|---|---|---|
| 在线找论文/读单篇 | `research-lit` | 找到后 `add`/`import-bib` 入库 |
| 引用校验/DOI→BibTeX | `citation-management` | 用其脚本核验后写入 vault |
| 系统综述/PRISMA | `deep-research` / `sr-screener` | vault 作为候选库，导出 CSV 供筛选 |
| 写作 related work | `academic-writing` | 从证据矩阵生成段落，引用键直接来自 vault |
| 自动科研流程 | `auto-research` | `literature` 阶段用 vault 产出 `LIT_REVIEW.md` |

## 6. 规模、备份与迁移

- SQLite 单库可轻松管理数万条元数据；笔记全文检索在 1 万篇内足够快。
- 备份：定期复制 `vault.db` + `papers/`；DB 与笔记要一起备份。
- 迁移：`export --format bib` 可导入 Zotero；笔记是 Markdown，可直接被 Obsidian 索引。
- 多设备：用 Git 管理笔记与 BibTeX，DB 可不入库（可由笔记+BibTeX 重建元数据？当前版本以 DB 为准，建议同时备份 DB）。
- 公开仓库：只提交笔记与 BibTeX；不要提交受版权保护的 PDF。

## 7. 体检与维护

```bash
python scripts/lit_vault.py stats  VAULT     # 状态/年份/标签/笔记覆盖率
python scripts/lit_vault.py lint   VAULT     # 缺字段、重复、空笔记、TODO
python scripts/lit_vault.py dedupe VAULT     # 重复组（DOI/题名）
python scripts/lit_vault.py doctor VAULT     # DB 完整性、孤立笔记、缺失笔记
```

建议每周：跑一次 `digest`、清理 inbox、把已读论文推进到 `synthesized` 或 `archived`。

## 8. 交付前检查

- [ ] 新入库论文有 DOI/URL 与来源（BibTeX 或数据库）
- [ ] 精读笔记包含 claim/证据/局限/与课题关系
- [ ] 引用前已核验（作者/年份/DOI/结论转述）
- [ ] 证据矩阵覆盖主 claim，每个单元格能指回笔记
- [ ] `lint` 无未处理项；重复条目已合并或标注
- [ ] 备份 `vault.db` 与 `papers/`；公开库无版权 PDF

## 9. References 索引

| 文件 | 内容 |
|---|---|
| `references/workflow.md` | 收集→筛选→精读→综合→写作的完整流程与节奏 |
| `references/retrieval.md` | arXiv/OpenAlex/Semantic Scholar 检索式、滚雪球、饱和判断 |
| `references/synthesis.md` | 主题综合、证据矩阵、缺口分析、related work 写法 |
| `references/hygiene.md` | 元数据核验、去重、撤回/版本、版权与隐私 |
| `templates/NOTE.md` | 结构化精读笔记模板 |
| `templates/SYNTHESIS.md` | 主题综合文档模板 |
| `templates/MATRIX.md` | 证据矩阵模板（claim × paper） |
