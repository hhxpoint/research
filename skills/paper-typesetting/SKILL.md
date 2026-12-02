---
name: paper-typesetting
description: 论文排版与投稿前检查：LaTeX/Typst/Word/PDF 模板落地、中英文排版、图表版式、页数与匿名合规、字体嵌入与 PDF 元数据。附带离线 preflight.py 检查缺失引用、未定义标签、图片路径、LaTeX 日志与 PDF 信息。当用户要排版论文、套用会议模板、处理 LaTeX 报错、做 camera-ready、检查中文期刊格式或投稿前做格式体检时加载。
metadata:
  version: "1.0.0"
  source: "https://github.com/hhxpoint/research"
  scope: "layout & preflight; figure design lives in scientific-visualization, writing in academic-writing"
---

# Paper Typesetting · 论文排版与投稿前检查

排版的目标不是"好看"，而是**合规、可读、可复现**：审稿人能顺利读，系统能正确编译，出版社能直接处理。
本技能处理格式与工程问题；图的设计规则见 `scientific-visualization` 与 `research-craft/figures.md`，
写作见 `academic-writing`。

## 0. 铁律

1. **官方模板 > 自己攒的模板**。venue 提供 LaTeX/Word 模板就用官方的；不要在官方模板上做大改。
2. **不要改模板的页边距、字体、行距、字号**来塞内容；页数超了删内容，不是缩字号。
3. **编译可复现**：一条命令能从干净目录生成最终 PDF；临时文件不进版本库。
4. **提交前跑 preflight**：缺引用、缺图、未定义引用、字体未嵌入、元数据泄露作者，都是硬伤。
5. **中英文分流**：英文顶会走 LaTeX；中文期刊按编辑部 Word/LaTeX 模板；不要用英文模板硬套中文格式。

## 1. 选型决策

| 场景 | 首选 | 理由 |
|---|---|---|
| NeurIPS/ICLR/ICML/ACL/CVPR/AAAI 等 | 官方 LaTeX | 模板与格式审查严格 |
| Nature/Science/Cell 系 | 官方 LaTeX 或 Word | 以投稿系统要求为准 |
| 中文核心期刊/学报 | 编辑部 Word 模板或 ctex | 格式条款细，按最新投稿指南 |
| 学位论文 | 学校 LaTeX/Word 模板 | 格式审查最严，勿自创 |
| 快速草稿/内部分享 | Typst 或 Markdown+Pandoc | 编译快，但投稿前确认 venue 接受 |
| 需要 tracked changes 的返修 | Word | 审稿系统要求 |

不确定时先查 venue 的 "Author Guidelines / Submission" 页面，把页数、匿名、参考文献样式、补充材料规则抄进 `notes/venue-contract.md`。

## 2. LaTeX 工程规范（详见 references/latex.md）

- 目录：`paper/main.tex`、`sections/*.tex`、`figures/`、`tables/`、`refs.bib`、`styles/`（官方模板文件）。
- 引擎：按模板要求 `pdflatex` / `xelatex` / `lualatex`；中文用 `xelatex` + `ctex`。
- 编译：`latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`；连续编译到交叉引用稳定。
- 包顺序：`hyperref` 尽量最后；`cleveref` 在 `hyperref` 之后；`microtype` 提升断行质量。
- 引用：`\citep/\citet`（natbib）或 `biblatex`；不要手写 `[12]`。
- 交叉引用：`\label/\ref/\cref`；标签命名 `sec:method`、`fig:pipeline`、`tab:main`。
- 不要用 `\\` 强制换行排版正文；不要用空行/`\vspace` 凑页数。
- 图片：PDF/SVG 优先（矢量），位图 ≥300 dpi（线条图 ≥600 dpi）；路径不含空格/中文。
- 表格：`booktabs` 三线表；数字右对齐；单位进表头；`siunitx` 对齐小数。
- 匿名：删作者、致谢、基金、`\hypersetup{pdfauthor=...}`、代码仓库链接；用官方 `review` 模式。

## 3. Typst 与 Word/PDF（详见 references/typst.md、word-pdf.md）

**Typst**：适合快速成稿与预印本；检查 venue 是否接受。中文字体需显式设置；导出 PDF 前检查字体嵌入。
**Word**：用样式（Heading/Body/Caption）而不是手动加粗；交叉引用用字段；图表题注与编号自动生成；
导出 PDF 时选"嵌入字体"；返修用 tracked changes，另存干净版。
**PDF**：提交前检查字体嵌入（`pdffonts`）、页面尺寸、页数、元数据、书签、超链接、文件大小。

## 4. 中文排版（详见 references/chinese-typesetting.md）

- 字体：正文宋体/思源宋体，标题黑体，英文 Times New Roman 或与中文协调的字体；按期刊/学校规定。
- 字号行距：中文期刊常 5 号字/1.5 倍行距；学位论文按学校规定；不要凭感觉。
- 段落：首行缩进 2 字符；标题层级统一；图表题注中文在上、英文在下（按刊物要求）。
- 标点：全角；中英文之间空格；数字与单位空格；公式变量斜体。
- 参考文献：GB/T 7714；用 CSL 样式导出，不手改编号。
- 双栏排版：图表跨栏用 `figure*`/`table*`；长公式跨栏需拆分或缩小。

## 5. 图表版式（详见 references/tables-figures.md）

- 图在正文首次提及之后出现；不放"图 1 在文末"除非模板要求。
- 每张图只讲一个结论；多面板用 (a)(b)(c) 并在 caption 解释每个面板。
- 坐标轴有单位；误差线说明类型与 n；图例不遮挡数据。
- 表格三线表；不画竖线；表头单位；显著性标记与检验方法写进 caption。
- 图内字体与正文字体协调；最终尺寸下 ≥7 pt；灰度打印仍可区分。
- 图表数据与脚本一并归档（provenance），caption 注明数据来源与处理。

## 6. 投稿前 preflight

```bash
python scripts/preflight.py paper/ --main main.tex --max-pages 9 --anonymous
python scripts/preflight.py paper/ --json > preflight.json
```

检查：
- `\cite` 键是否都在 `.bib` 中；`.bib` 是否有重复键、缺字段；
- `\ref` 是否有对应 `\label`；标签是否重复；
- `\includegraphics` 文件是否存在（自动补 `.pdf/.png/.jpg`）；
- LaTeX 日志：Overfull box、undefined references/citations、缺失字体；
- PDF：页数、页面尺寸、Author/Title 元数据、字体嵌入（依赖 `pdfinfo/pdffonts`，缺失时明确跳过）；
- TODO/FIXME 残留；匿名模式下的作者/致谢/链接检查。

preflight 只报事实，不替你决定"能不能投"；FAIL 必须修，WARN 逐条判断。

## 7. 页数与合规策略

- 页数超限：先删重复背景与弱相关 related work，再合并图，最后考虑附录；不缩字号、不改边距。
- 匿名：作者/单位/致谢/基金/许可证署名/代码链接/PDF 元数据全部检查；截图里的用户名也要遮。
- 参考文献：只引读过的；格式由 `.bst`/CSL 决定；不手写编号。
- 补充材料：单独编译、独立可读、不含隐私与密钥；主文引用附录要写清编号。
- Camera-ready：按录用通知补版权、DOI、基金、作者顺序；检查模板版本是否更新。

## 8. 交付前检查

- [ ] 干净目录一条命令编译成功，无 undefined reference/citation
- [ ] 页数、字号、边距、行距符合官方要求
- [ ] 所有图存在、清晰、矢量优先、灰度可读
- [ ] 表格三线、单位、显著性说明齐全
- [ ] 引用键与 `.bib` 一致，无重复/缺失 DOI
- [ ] 匿名检查通过（含 PDF 元数据）
- [ ] 字体嵌入、页面尺寸、PDF 元数据正确
- [ ] 补充材料独立可复现，不含密钥与隐私

## 9. References 索引

| 文件 | 内容 |
|---|---|
| `references/latex.md` | LaTeX 工程结构、宏包、编译、报错、页数与匿名 |
| `references/typst.md` | Typst 论文模板、中文、数学、引用与导出 |
| `references/word-pdf.md` | Word 样式/域/题注、PDF 导出与检查 |
| `references/chinese-typesetting.md` | 中文期刊/学位论文排版与 GB/T 7714 |
| `references/tables-figures.md` | 三线表、图注、多面板、分辨率、可访问性 |
| `references/preflight.md` | 投稿前检查清单与常见报错处置 |
| `assets/latex-starter/` | 可直接编译的英文论文脚手架（article + booktabs + siunitx + cleveref） |
| `assets/typst-starter/` | Typst 论文起步模板（含中文字体设置示例） |
