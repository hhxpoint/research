#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline manuscript linter for the DSH `academic-writing` skill.

Heuristics only: it locates likely problems, it never rewrites the text.
Supports Markdown (.md/.markdown/.txt) and LaTeX (.tex).

Usage:
  python manuscript_lint.py paper.md [paper.tex ...]
  python manuscript_lint.py draft.md --strict --json > lint.json

Exit codes:
  0  no findings, or findings without --strict
  1  findings present with --strict (or an unreadable input)
  2  usage / configuration error
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

CJK_RE = re.compile(r"[\u3400-\u9fff]")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:[''-][A-Za-z0-9]+)*")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
ZH_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？；])|(?<=[.!?])\s+|\n+")

# (regex, severity, rule, message)
EN_PATTERNS: list[tuple[str, str, str, str]] = [
    (r"\bdelv(?:e|ing|es|ed)\s+into\b", "warn", "ai-slop",
     "AI 腔：delve into，改为 examine / measure / study"),
    (r"\bit is (?:important|worth) (?:to note|noting)\b", "warn", "ai-slop",
     "AI 腔：it is important/worth noting，直接陈述事实"),
    (r"\bin today'?s (?:rapidly )?(?:evolving|changing) (?:landscape|world)\b", "warn", "ai-slop",
     "AI 腔：宏大时代背景，删或写具体变化"),
    (r"\ba testament to\b", "warn", "ai-slop",
     "AI 腔：a testament to，改为具体证据"),
    (r"\bplays? a (?:crucial|pivotal|key) role\b", "warn", "ai-slop",
     "AI 腔：plays a crucial role，写具体作用与数字"),
    (r"\bpav(?:e|es|ed|ing) the way\b", "warn", "ai-slop",
     "AI 腔：pave the way，改为 enables / is a step toward 并给边界"),
    (r"\bshed(?:s|ding)? light on\b", "warn", "ai-slop",
     "AI 腔：shed light on，改为 explains / clarifies 并给机制"),
    (r"\bunlock(?:s|ing|ed)? the potential\b", "warn", "ai-slop",
     "AI 腔：unlock the potential，改为 improves/enables 并给数字"),
    (r"\bseamlessly\b", "info", "ai-slop",
     "AI 腔：seamlessly，通常删掉不损失信息"),
    (r"\brobustly\b", "info", "ai-slop",
     "AI 腔：robustly，除非给出鲁棒性测试条件"),
    (r"\bleverag(?:e|es|ed|ing)\b", "info", "ai-slop",
     "AI 腔：leverage 作动词，改为 use / exploit"),
    (r"\butiliz(?:e|es|ed|ing)\b", "info", "ai-slop",
     "AI 腔：utilize，改为 use"),
    (r"\bmyriad\b", "info", "ai-slop", "AI 腔：myriad，改为 many 或给数量"),
    (r"\bin the realm of\b", "info", "ai-slop", "AI 腔：in the realm of，改为 in"),
    (r"\bnot only\b[^.]{0,80}\bbut also\b", "info", "ai-slop",
     "AI 腔：not only...but also，考虑拆成两句各给证据"),
]

ZH_PATTERNS: list[tuple[str, str, str, str]] = [
    (r"随着[^。！？]{0,24}的快速(?:发展|增长|普及)", "warn", "ai-slop-zh",
     "中文套话：随着……的快速发展，写具体变化与时间"),
    (r"众所周知", "warn", "ai-slop-zh", "中文套话：众所周知，删除并给引用"),
    (r"综上所述", "info", "ai-slop-zh", "中文套话：综上所述，直接给结论"),
    (r"值得注意的是", "info", "ai-slop-zh", "中文套话：值得注意的是，只在真正反直觉处保留一次"),
    (r"具有[^。！？]{0,16}(?:重要)?(?:理论)?意义", "warn", "ai-slop-zh",
     "中文空话：具有……意义，写具体影响对象与机制"),
    (r"进行[^。！？]{0,10}(?:研究|分析|实验|对比|讨论)", "info", "nominalization-zh",
     "中文名词化：进行……研究，改为直接动词"),
    (r"对[^。！？]{0,24}进行(?:了)?[^。！？]{0,10}(?:分析|研究|对比|讨论)", "info", "nominalization-zh",
     "中文名词化：对……进行分析，改为对比/分析……"),
    (r"不仅[^。！？]{0,40}而且", "info", "ai-slop-zh",
     "中文套话：不仅……而且……，考虑拆句"),
    (r"的的", "warn", "duplicate-zh", "中文重复：的的"),
    (r"了了", "warn", "duplicate-zh", "中文重复：了了"),
    (r"在很大的程度上", "info", "ai-slop-zh", "中文冗余：在很大的程度上，改为很大程度上或删除"),
]

ACRONYM_RE = re.compile(r"\b([A-Z]{2,6}s?)\b")
ACRONYM_ALLOW = {
    "AI", "ML", "NLP", "CV", "API", "GPU", "CPU", "TPU", "RAM", "ROM", "URL", "URI",
    "DOI", "PDF", "HTML", "HTTP", "HTTPS", "JSON", "YAML", "CSV", "SQL", "MIT", "IEEE",
    "ACM", "AAAI", "ACL", "ICML", "ICLR", "CVPR", "NIPS", "LLM", "LLMS", "RAG", "SOTA",
    "SD", "SE", "CI", "IQR", "AUC", "ROC", "F1", "MAE", "MSE", "RMSE", "BLEU", "ROUGE",
    "GPT", "BERT", "CNN", "RNN", "LSTM", "GAN", "VAE", "RL", "RLHF", "DPO", "SFT",
    "FLOP", "FLOPS", "GB", "TB", "MS", "HZ", "MHZ", "GHZ", "OK", "USA", "UK", "EU",
    "ISBN", "ISSN", "ORCID", "NIH", "NSF", "PLOS", "LPPL", "CC", "BY", "NC",
}

DOUBLE_WORD_RE = re.compile(r"\b([A-Za-z]{2,})\s+\1\b", re.IGNORECASE)
CJK_LATIN_SPACE_RE = re.compile(r"(?:[\u3400-\u9fff][A-Za-z0-9]|[A-Za-z0-9][\u3400-\u9fff])")
SIGNIFICANT_RE = re.compile(r"\b(significantly|significant|substantially|novel|state-of-the-art)\b",
                            re.IGNORECASE)
STAT_CONTEXT_RE = re.compile(
    r"p\s*[<=>]|95\s*%|ci\b|confidence|test|baseline|compared|prior|relative|effect size",
    re.IGNORECASE,
)


@dataclass
class Finding:
    line: int
    column: int
    rule: str
    severity: str
    message: str
    excerpt: str


def strip_markdown(text: str) -> str:
    out = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```") or line.strip().startswith("~~~"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


def strip_latex(text: str) -> str:
    out = []
    for line in text.splitlines():
        # Remove unescaped % comments (keep \%). Good enough for linting.
        line = re.sub(r"(?<!\\)%.*$", "", line)
        out.append(line)
    return "\n".join(out)


def is_zh(segment: str) -> bool:
    cjk = len(CJK_RE.findall(segment))
    latin = len(WORD_RE.findall(segment))
    return cjk >= max(8, latin * 2)


def split_paragraphs(text: str) -> list[tuple[int, str]]:
    """Return (starting line number, paragraph text)."""
    paragraphs: list[tuple[int, str]] = []
    buf: list[str] = []
    start = 1
    for i, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            if not buf:
                start = i
            buf.append(line)
        elif buf:
            paragraphs.append((start, "\n".join(buf)))
            buf = []
    if buf:
        paragraphs.append((start, "\n".join(buf)))
    return paragraphs


def sentence_spans(text: str) -> list[tuple[int, int, str]]:
    """Split a paragraph into sentence spans; returns (start, end, text)."""
    spans = []
    pos = 0
    for m in re.finditer(r"[.!?。！？；]+|\n+", text):
        end = m.end()
        seg = text[pos:end].strip()
        if seg:
            spans.append((pos, end, seg))
        pos = end
    tail = text[pos:].strip()
    if tail:
        spans.append((pos, len(text), tail))
    return spans


def lint_text(path: Path, text: str, max_sentence: int, max_paragraph: int) -> list[Finding]:
    suffix = path.suffix.lower()
    if suffix == ".tex":
        text = strip_latex(text)
    else:
        text = strip_markdown(text)

    findings: list[Finding] = []
    lines = text.splitlines()

    def add(line_no: int, col: int, rule: str, severity: str, message: str, line: str) -> None:
        excerpt = " ".join(line.strip().split())[:160]
        findings.append(Finding(line_no, col + 1, rule, severity, message, excerpt))

    # Phrase patterns.
    for i, line in enumerate(lines, start=1):
        for pattern, severity, rule, message in EN_PATTERNS + ZH_PATTERNS:
            for m in re.finditer(pattern, line, re.IGNORECASE):
                add(i, m.start(), rule, severity, message, line)

    # Doubled English words and CJK/Latin spacing.
    for i, line in enumerate(lines, start=1):
        for m in DOUBLE_WORD_RE.finditer(line):
            add(i, m.start(), "duplicate-word", "info",
                f"重复词：{m.group(1)} {m.group(1)}", line)
        if CJK_LATIN_SPACE_RE.search(line):
            add(i, 0, "cjk-latin-spacing", "info",
                "中英文之间建议加空格（需人工确认）", line)

    # Long paragraphs and sentences.
    for start_line, para in split_paragraphs(text):
        if is_zh(para):
            length = len(CJK_RE.findall(para))
            if length > max_paragraph * 2:
                add(start_line, 0, "long-paragraph", "warn",
                    f"段落 {length} 个汉字，建议拆分（阈值 {max_paragraph * 2}）", para.splitlines()[0])
            spans = sentence_spans(para)
            for offset, (_s, _e, seg) in enumerate(spans):
                n = len(CJK_RE.findall(seg))
                if n > max_sentence * 2:
                    add(start_line + offset, 0, "long-sentence", "warn",
                        f"中文句子 {n} 个汉字，建议拆分（阈值 {max_sentence * 2}）", seg)
        else:
            words = WORD_RE.findall(para)
            if len(words) > max_paragraph:
                add(start_line, 0, "long-paragraph", "warn",
                    f"段落 {len(words)} 词，建议拆分（阈值 {max_paragraph}）", para.splitlines()[0])
            spans = sentence_spans(para)
            for offset, (_s, _e, seg) in enumerate(spans):
                n = len(WORD_RE.findall(seg))
                if n > max_sentence:
                    add(start_line + offset, 0, "long-sentence", "warn",
                        f"英文句子 {n} 词，建议拆分（阈值 {max_sentence}）", seg)

    # Acronyms: first bare occurrence is suspicious.
    defined: set[str] = set()
    for i, line in enumerate(lines, start=1):
        for m in ACRONYM_RE.finditer(line):
            token = m.group(1)
            base = token[:-1] if token.endswith("s") else token
            if base in ACRONYM_ALLOW or base in defined:
                continue
            before = line[: m.start()]
            after = line[m.end():]
            in_parens = before.rfind("(") > before.rfind(")") and ")" in after
            followed_by_def = after.lstrip().startswith("(")
            if in_parens or followed_by_def:
                defined.add(base)
                continue
            add(i, m.start(), "undefined-acronym", "info",
                f"缩写 {token} 首次出现未见全称，确认是否已定义", line)
            defined.add(base)  # report once per acronym

    # "significant/novel" without nearby statistical or comparative context.
    line_offsets = []
    offset = 0
    for line in lines:
        line_offsets.append(offset)
        offset += len(line) + 1
    for i, line in enumerate(lines):
        for m in SIGNIFICANT_RE.finditer(line):
            start = max(0, line_offsets[i] + m.start() - 120)
            end = line_offsets[i] + m.end() + 120
            window = text[start:end]
            if not STAT_CONTEXT_RE.search(window):
                add(i + 1, m.start(), "unsupported-emphasis", "info",
                    f"强调词 {m.group(1)} 附近没有统计/比较上下文，确认是否有证据", line)

    return findings


def count_by_severity(findings: list[Finding]) -> dict[str, int]:
    counts = {"error": 0, "warn": 0, "info": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--strict", action="store_true", help="exit 1 when any finding exists")
    ap.add_argument("--max-sentence", type=int, default=35, help="English words per sentence (default 35)")
    ap.add_argument("--max-paragraph", type=int, default=180, help="English words per paragraph (default 180)")
    args = ap.parse_args(argv)

    if args.max_sentence < 5 or args.max_paragraph < 20:
        print("error: thresholds too small", file=sys.stderr)
        return 2

    reports = []
    exit_code = 0
    for path in args.paths:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"error: cannot read {path}: {exc}", file=sys.stderr)
            exit_code = 1
            continue
        findings = lint_text(path, text, args.max_sentence, args.max_paragraph)
        counts = count_by_severity(findings)
        reports.append({
            "path": str(path),
            "findings": [asdict(f) for f in findings],
            "counts": counts,
        })
        if args.strict and findings:
            exit_code = 1

    if args.json:
        print(json.dumps({"files": reports}, ensure_ascii=False, indent=2))
        return exit_code

    for report in reports:
        counts = report["counts"]
        print(f"\n== {report['path']} ==")
        if not report["findings"]:
            print("  no findings (heuristics only; still read the text)")
            continue
        print(f"  warn={counts.get('warn', 0)} info={counts.get('info', 0)} error={counts.get('error', 0)}")
        for f in report["findings"]:
            print(f"  {f['line']}:{f['column']} [{f['severity']}] {f['rule']}: {f['message']}")
            if f["excerpt"]:
                print(f"      > {f['excerpt']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
