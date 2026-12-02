# 投稿前 Preflight 清单

> 先跑 `scripts/preflight.py`，再人工过一遍本清单。脚本抓机械错误，人抓语义错误。

## 1. 一键检查

```bash
python scripts/preflight.py paper/ --main main.tex --max-pages 9 --anonymous
```

输出分三级：
- **FAIL**：缺失引用/图/标签、页数超限等硬错误，必须修。
- **WARN**：日志告警、元数据、TODO、bib 字段不全，逐条判断。
- **INFO**：环境缺失（如未安装 `pdfinfo`）或提示性信息。

脚本不联网、不改文件；`--json` 供 CI 或后续处理。

## 2. 引用与标签

- [ ] 每个 `\cite` 键在 `.bib` 中存在；无重复键
- [ ] 每个 `\ref` 有对应 `\label`；无重复标签
- [ ] 编译器日志无 `Citation ... undefined` / `Reference ... undefined`
- [ ] 引用的结论与原文一致（语义检查，脚本不能替代）
- [ ] 没有引用未读文献、没有凑数自引
- [ ] 参考文献格式符合 venue；DOI/URL 可访问

## 3. 图与表

- [ ] `\includegraphics` 路径全部存在，扩展名/Linux 大小写正确
- [ ] 图表在正文被引用，编号顺序正确
- [ ] 三线表、单位、误差类型、n、显著性说明齐全
- [ ] 最终尺寸下字体 ≥7 pt；灰度可读
- [ ] 图表数据与脚本归档；没有截图冒充矢量图

## 4. 编译与日志

- [ ] 干净目录一条命令编译成功（`latexmk`）
- [ ] 无 Overfull box（或已评估影响）
- [ ] 无缺失字体警告
- [ ] 无 `??` 占位符
- [ ] 无重复编译后仍存在的警告

## 5. PDF

- [ ] 页数符合要求（含/不含参考文献按规则）
- [ ] 页面尺寸正确（A4/Letter 按模板）
- [ ] 字体全部嵌入（`pdffonts` emb=yes）
- [ ] 元数据 Author/Title/Creator 合规；匿名时已清空
- [ ] 书签/目录正确；超链接可点
- [ ] 文件大小合理；无空白页

## 6. 匿名与合规

- [ ] 作者、单位、邮箱、致谢、基金全部移除或替换
- [ ] 代码/数据链接不暴露身份（用匿名仓库或补充材料）
- [ ] 截图、PDF 属性、文件路径不含用户名
- [ ] 利益冲突、AI 使用、数据可用性、伦理声明齐全
- [ ] 版权与许可证允许提交/开源

## 7. 内容层最后检查（人工）

- [ ] 摘要/引言/结论 claim 一致
- [ ] 主表/主图能在 1 分钟内看懂"我们 vs 最强基线"
- [ ] limitations 具体；没有"future work"挡箭牌
- [ ] 所有 TODO/FIXME 已处理或明确标为不影响 submission
- [ ] 合作者已读终稿；作者顺序与贡献一致
- [ ] 补充材料独立可读、可运行，不含密钥

## 8. 常见 FAIL 处置

| 报错 | 处置 |
|---|---|
| missing citation key | 补 `.bib` 条目或修正键；不要用 `\nocite` 掩盖 |
| missing figure | 修正路径/扩展名/大小写；确认图已提交 |
| undefined reference | 再编译；补 `\label`；检查标签拼写 |
| page limit exceeded | 删内容/合并图/移附录；不缩字号 |
| author metadata present | `\hypersetup{pdfauthor={}}`；Word 清文档属性 |
| font not embedded | 换兼容字体或导出时勾选嵌入；检查 `pdffonts` |
