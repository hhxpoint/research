# 表格与图的版式规则

> 图设计（配色、图型选择）见 `scientific-visualization` 与 `research-craft/figures.md`。
> 本册只讲**版面**：放哪、多大、题注怎么写、数字怎么对齐。

## 1. 表格

### 三线表

```latex
\begin{table}[t]
  \centering
  \caption{Main results on X. Best baseline underlined; ours in bold.
           $\pm$ is 95\% CI over 5 seeds.}
  \label{tab:main}
  \begin{tabular}{l S[table-format=2.1] S[table-format=1.1]}
    \toprule
    Method & {Accuracy (\%)} & {Latency (ms)} \\
    \midrule
    Baseline & 81.2 & 12.4 \\
    Ours     & \bfseries 83.3 & 12.9 \\
    \bottomrule
  \end{tabular}
\end{table}
```

规则：
- 只用顶线、表头线、底线；不画竖线（三线表）。
- 单位写进表头，不写在每个单元格。
- 数字右对齐或按小数点对齐（`siunitx` 的 `S` 列）。
- 小数位统一；不要 81.2 与 83.25 混排。
- 显著性标记（*、†）与检验方法写进 caption；不要只放星星不解释。
- 表格宽度不超过栏宽；宽表用 `table*` 跨栏或转置。
- 表注放在表下方、caption 之后；解释缩写与数据来源。

### 常见错误

- 把不同数据集/协议的数字放同一列比较。
- 空白单元格含义不明（缺测？不适用？）——用 `--` 或 `n/a` 并说明。
- 用底色/粗体表示"最好"却不说明规则。
- 表格重复正文已有数字且无新增信息——删表。

## 2. 图

### 尺寸与分辨率

| 类型 | 要求 |
|---|---|
| 矢量（PDF/SVG/EPS） | 优先；字体转曲或嵌入 |
| 位图（PNG/TIFF） | 照片/热图 ≥300 dpi；线条图 ≥600 dpi |
| 单栏宽 | 约 8.5 cm（双栏期刊） |
| 双栏宽 | 约 17–18 cm |
| 图内字号 | 最终尺寸下 ≥7 pt（≈2.5 mm 字高） |

- 按**最终物理尺寸**设计，不要先做大图再缩（字号会变小）。
- 导出前检查：灰度可读、色盲友好、线宽≥0.5 pt、坐标轴刻度可读。
- 位图不要用 JPEG 存线条图（伪影）；照片可用 JPEG/PNG。

### 多面板

- 面板用 `(a)(b)(c)`，左上角标注；caption 逐面板解释。
- 面板间共享坐标轴时，只保留必要的刻度标签。
- 子图尺寸一致；不要一个面板巨大一个极小。
- 面板顺序与正文叙述顺序一致。

### 题注（caption）

自足四要素：
1. **画的是什么**（变量、条件、数据集）；
2. **怎么来的**（方法/基线/误差类型/n）；
3. **想说明什么**（一句结论）；
4. **必要定义**（缩写、颜色、线型、阴影）。

示例：
`Figure 2: Accuracy vs. compute for three model sizes. Shaded bands are 95% CI over 5 seeds; dashed line is the compute-matched baseline. Our method dominates the baseline beyond 10^21 FLOPs.`

反模式：
- `Figure 2: Results.`（等于没写）
- 把讨论段落塞进 caption
- caption 里出现正文没有的数字/claim

## 3. 图与正文的配合

- 正文首次提及图后再出现图；不要先图后文。
- 正文不要逐格念数字：指出趋势、差异、异常，数字交给表。
- 每张图必须被正文引用（`见图 3`）；零引用的图删掉。
- 图回答的问题要与 claim 对应；一张图只讲一个结论。
- 图与表不要重复同一信息；需要重复时说明角度不同（如全量 vs slice）。

## 4. 可访问性

- 颜色 + 形状/线型/直接标注冗余编码；不单靠颜色区分。
- 不用彩虹色表示连续量；用感知均匀色图（viridis 等）。
- 灰度打印检查；红绿对比避免。
- 字体不小于 7 pt；避免全大写长标签。
- 提供替代文本（PDF/网页版）或数据表（附录）。

## 5. 交付前检查

- [ ] 每张图表在正文被引用，且顺序一致
- [ ] 三线表、单位、显著性说明齐全
- [ ] 图在最终尺寸与灰度下可读
- [ ] 多面板标签与 caption 对应
- [ ] 数字与源文件一致，小数位统一
- [ ] 图表文件命名规范、路径无空格/中文
- [ ] 数据与绘图脚本已归档（provenance）
