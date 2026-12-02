# LaTeX 工程手册

> 目标：干净目录、一条命令、可复现地产出投稿 PDF；错误能在 10 分钟内定位。

## 1. 目录结构

```
paper/
├─ main.tex              # 只放导言区、\input、参考文献
├─ sections/
│  ├─ abstract.tex
│  ├─ intro.tex
│  ├─ method.tex
│  ├─ experiments.tex
│  └─ appendix.tex
├─ figures/              # 只放最终图（PDF/SVG/PNG）
├─ tables/               # 复杂表单独文件
├─ refs.bib
├─ styles/               # 官方 .sty/.bst，不改内容
├─ latexmkrc             # 编译规则
└─ .gitignore            # *.aux *.log *.out *.bbl *.blg *.synctex.gz
```

- `main.tex` 不放正文长段落；用 `\input{sections/intro}` 组织。
- 图片文件名用 ASCII、无空格：`fig_pipeline.pdf`。
- 不把编译产物提交到仓库；需要共享 PDF 时单独放 `dist/` 并标注版本。

## 2. 最小导言区（按模板替换）

```latex
\documentclass{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{microtype}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{siunitx}
\usepackage{subcaption}
\usepackage[numbers]{natbib}
\usepackage{xcolor}
\usepackage[hidelinks]{hyperref}
\usepackage{cleveref}
\sisetup{detect-all}
```

规则：
- `hyperref` 放最后（除 `cleveref`）；`cleveref` 在 `hyperref` 之后加载。
- 会议模板已包含的包不要重复加载；冲突时以模板为准。
- 不用 `\usepackage{times}` 等强行换字体去贴格式；用模板规定的字体包。

## 3. 编译

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
latexmk -C            # 清理
```

- 中文：`xelatex` + `\usepackage[UTF8]{ctex}`（或模板自带）。
- 引用变化后至少编译两遍，或直接用 `latexmk`。
- CI/脚本中用 `-halt-on-error`，避免"编译成功但 PDF 是旧的"。
- 增量排查：先注释掉最近改动的大段，再逐段恢复。

## 4. 常见报错与处置

| 报错 | 常见原因 | 处置 |
|---|---|---|
| `Undefined control sequence` | 包未加载/命令拼错 | 查命令所属包；模板是否覆盖 |
| `Missing $ inserted` | 数学符号写在文本模式 | 补 `$...$`；检查 `_`/`^` |
| `Runaway argument` | 括号/环境不闭合 | 从报错行向上找未闭合 `{` 或 `\begin` |
| `File ... not found` | 图片路径/扩展名/大小写 | 用相对路径；Windows 大小写不敏感但 Linux 敏感 |
| `Citation ... undefined` | 未编译 bib 或键不存在 | `latexmk`；核对 `.bib` 键 |
| `There were undefined references` | 需要再编译 | 再跑一遍；检查 `\label` |
| `Overfull \hbox` | 行超宽 | 改词序/加 `\-`/调整图宽；不要全局 `\sloppy` |
| `Too many unprocessed floats` | 浮动体过多 | 合并图、用 `[t]`/`[h]`、`\clearpage` |
| `TeX capacity exceeded` | 递归/巨表 | 拆文件；检查宏递归 |

## 5. 图表

```latex
\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig_pipeline.pdf}
  \caption{...}
  \label{fig:pipeline}
\end{figure}
```

- 双栏跨栏：`figure*` / `table*`，通常只出现在页顶。
- 子图：`subcaption` 的 `subfigure`，子图标签 `(a)`，caption 里逐面板解释。
- 表格：`booktabs` 的 `\toprule/\midrule/\bottomrule`；不画竖线。
- 数字对齐：`siunitx` 的 `S` 列；单位放表头。
- 图注自足：不看正文也能懂"画的是什么、n 是多少、误差线是什么"。

## 6. 交叉引用与文献

- 标签命名：`sec:`、`fig:`、`tab:`、`eq:`、`alg:`、`app:`。
- 用 `\cref{fig:pipeline}` 自动生成 "Figure 1"；改名不手改。
- `\citep{}` 括号引用，`\citet{}` 叙述引用；不要手写 `[12]`。
- `.bib` 用 `citation-management` 生成/校验；重复键会让编译静默覆盖。
- 不用 `\nocite{*}` 把没读过的文献塞进参考文献。

## 7. 页数、匿名与 camera-ready

- 页数按官方规则（是否含参考文献/附录）；用 `pdfinfo` 确认最终 PDF 页数。
- 匿名：`\author{}` 留空或按模板；删致谢/基金/URL；`\hypersetup{pdfauthor={},pdftitle={}}`；截图遮用户名。
- 录用后：补版权块、DOI、基金、作者顺序；核对模板版本与页数限制是否变化。
- 补充材料单独编译，编号独立（`S1`、`Table S1`），主文引用写清。

## 8. 协作与版本

- Git 管理 `.tex/.bib/figures` 源文件；PDF 作为 release 附件，不频繁提交二进制。
- 多人写作：按 section 分文件减少冲突；提交前 `latexmk` 通过再 merge。
- 使用 Overleaf 时也保留本地可编译副本；不要依赖单一云端。
- 修改模板文件要在 `notes/` 记录原因；升级模板时重新 diff。

## 9. 提交前 10 条

- [ ] 干净目录一条命令编译通过
- [ ] 无 undefined citation/reference
- [ ] 图片全部存在且为最终版
- [ ] 页数符合要求
- [ ] 字号/边距/行距未被改动
- [ ] 匿名检查通过（含 PDF 元数据）
- [ ] 字体嵌入（`pdffonts` 全部 emb=yes）
- [ ] `.bib` 无重复键，引用零孤儿
- [ ] 补充材料独立可编译
- [ ] PDF 文件名规范（`paper.pdf` / `supplement.pdf`）
