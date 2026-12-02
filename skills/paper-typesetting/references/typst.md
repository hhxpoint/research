# Typst 论文模板速查

> Typst 编译快、语法干净，适合草稿、预印本与技术报告。
> **投稿前先确认 venue 是否接受 Typst**；不接受就导出思路，最终用官方 LaTeX/Word 模板成稿。

## 1. 最小论文骨架

```typst
#set page(paper: "a4", margin: (x: 2.5cm, y: 2.8cm))
#set text(font: ("Libertinus Serif", "Noto Serif CJK SC"), size: 10pt, lang: "en")
#set par(justify: true, leading: 0.68em)
#set heading(numbering: "1.")
#set math.equation(numbering: "(1)")

#show figure.where(kind: table): set figure.caption(position: top)

#align(center)[
  #text(size: 17pt, weight: "bold")[Paper Title]
  #v(0.4em)
  Author Name #sym.dash.em Affiliation
]

#block(inset: (x: 1.2em))[
  *Abstract.* Background sentence. Gap sentence. What we do. Key numbers. Boundary.
]

= Introduction
...
```

## 2. 中文与字体

```typst
#set text(font: ("Noto Serif CJK SC", "SimSun"), size: 10.5pt, lang: "zh")
#set par(first-line-indent: (amount: 2em, all: true), leading: 0.8em)
#set text(region: "cn")  // 中文标点与断行规则
```

- 字体必须本机存在或随项目提供；导出前检查是否嵌入。
- 中西文混排：正文用同一字体族，数字/英文可用 Times New Roman 作为 fallback。
- 标题黑体、正文宋体是中文期刊常见组合；以投稿要求为准。

## 3. 图、表与引用

```typst
#figure(
  image("figures/pipeline.pdf", width: 100%),
  caption: [Overview. (a) ... (b) ... Error bars are 95% CI over 5 seeds.],
) <fig:pipeline>

See @fig:pipeline. As shown in @smith2024.

#figure(
  table(
    columns: (auto, 1fr, 1fr),
    align: (left, center, center),
    table.header([Method], [Accuracy], [Latency (ms)]),
    [Baseline], [81.2], [12.4],
    [Ours], [*83.3*], [12.9],
  ),
  caption: [Main results. Best baseline underlined; ours in bold.],
) <tab:main>
```

- 标签 `<fig:...>` / `<tab:...>`，引用 `@fig:...`。
- 参考文献：`#bibliography("refs.bib", style: "ieee")`；CSL 样式按 venue 选择。
- 需要 `refs.bib` 与 LaTeX 共用一份，避免两套引用漂移。

## 4. 公式与算法

```typst
$ L(theta) = 1/N sum_(i=1)^N ell(f(x_i; theta), y_i) $ <eq:loss>

#figure(
  block[...pseudocode...],
  caption: [Training procedure.],
) <alg:train>
```

- 公式变量斜体、单位正体；多行公式用 `cases` 或手动换行。
- 算法用伪代码块 + 行号；不要贴截图。

## 5. 导出与检查

```bash
typst compile paper.typ paper.pdf
typst compile --font-path fonts paper.typ paper.pdf
```

- 导出后同样跑 `scripts/preflight.py`（PDF 页数/元数据/字体检查部分）。
- 检查：页数、字体嵌入、图片清晰度、引用编号、中文断行、书签。
- `typst watch` 只用于写作；最终提交用一次干净编译。
- 若 venue 只收 LaTeX：把内容迁回官方模板，不要提交 Typst 源码冒充。

## 6. 何时不用 Typst

- venue 明确要求 LaTeX/Word，或编辑部要 `.docx`。
- 模板依赖复杂宏包（如 arXiv 特定期刊样式、elsarticle）。
- 合作者只用 Word/Overleaf，转换成本高于收益。
- 需要出版社的 XML 工作流（多数期刊）。

## 7. 迁移检查

从 Typst 草稿迁到 LaTeX 时：
- [ ] 所有图替换为 PDF/PNG 源文件，尺寸按栏宽重设
- [ ] 公式逐条对照，编号连续
- [ ] 引用键与 `.bib` 一致
- [ ] 表格重排为 `booktabs`，数字对齐
- [ ] 摘要/贡献/数字与草稿一致（迁移最容易丢数字）
