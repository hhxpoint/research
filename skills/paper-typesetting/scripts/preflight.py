#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline submission preflight for the DSH `paper-typesetting` skill.

Checks a LaTeX project (or a directory containing one) for mechanical problems:
missing citations, undefined references, missing figures, duplicate labels,
TODO markers, LaTeX log warnings, PDF page count / metadata / embedded fonts,
and optional anonymity leaks.

No network, no writes. External `pdfinfo` / `pdffonts` are used when available;
missing tools are reported as INFO, never silently assumed to pass.

Usage:
  python preflight.py paper/ --main main.tex --max-pages 9 --anonymous
  python preflight.py paper/ --json > preflight.json

Exit codes:
  0  no FAIL findings (WARN allowed unless --strict)
  1  FAIL findings (or WARN with --strict)
  2  usage / configuration error
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "build", "dist", "out", "node_modules"}

GRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")
CITE_RE = re.compile(
    r"\\(?:cite|citep|citet|citeauthor|citeyear|parencite|textcite|autocite|supercite|nocite)"
    r"\*?(?:\[[^\]]*\])*\{([^}]+)\}"
)
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:ref|eqref|cref|Cref|autoref|pageref)\{([^}]+)\}")
BIBLIOGRAPHY_RE = re.compile(r"\\bibliography\{([^}]+)\}")
ADDBIB_RE = re.compile(r"\\addbibresource(?:\[[^\]]*\])?\{([^}]+)\}")
AUTHOR_RE = re.compile(r"\\author\{")
THANKS_RE = re.compile(r"\\(?:thanks|footnote)\{[^}]*(?:grant|fund|award|fellowship)", re.IGNORECASE)
ACK_RE = re.compile(r"\\(?:section|subsection)\*?\{[^}]*(?:acknowledg|致谢)", re.IGNORECASE)
TODO_RE = re.compile(r"\b(TODO|FIXME|XXX)\b")


@dataclass
class Finding:
    level: str  # FAIL / WARN / INFO
    code: str
    message: str
    file: str = ""
    line: int = 0


def rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def iter_tex_files(root: Path) -> list[Path]:
    files = []
    for p in sorted(root.rglob("*.tex")):
        if any(part in SKIP_DIRS or part.startswith(".") for part in p.relative_to(root).parts):
            continue
        files.append(p)
    return files


def strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def extract_braced(text: str, start: int) -> str:
    """Return the content inside the brace starting at text[start] == '{'."""
    depth = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1: i]
        i += 1
    return text[start + 1:]


def parse_bib_entries(text: str) -> list[dict]:
    """Very small BibTeX reader: returns [{type, key, fields, raw, line}]."""
    entries = []
    i = 0
    entry_re = re.compile(r"@(\w+)\s*([{(])")
    while True:
        m = entry_re.search(text, i)
        if not m:
            break
        kind = m.group(1).lower()
        open_ch = m.group(2)
        close_ch = "}" if open_ch == "{" else ")"
        start = m.end() - 1
        depth = 0
        j = start
        in_quote = False
        while j < len(text):
            ch = text[j]
            if ch == "\\":
                j += 2
                continue
            if ch == '"':
                in_quote = not in_quote
            elif not in_quote:
                if ch == open_ch:
                    depth += 1
                elif ch == close_ch:
                    depth -= 1
                    if depth == 0:
                        break
            j += 1
        body = text[start + 1: j]
        i = j + 1
        if kind in {"comment", "preamble", "string"}:
            continue
        # key = text before the first top-level comma
        depth = 0
        in_quote = False
        key_end = None
        for k, ch in enumerate(body):
            if ch == '"':
                in_quote = not in_quote
            elif not in_quote:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                elif ch == "," and depth == 0:
                    key_end = k
                    break
        if key_end is None:
            continue
        key = body[:key_end].strip()
        if not key:
            continue
        fields = parse_fields(body[key_end + 1:])
        entries.append({
            "type": kind,
            "key": key,
            "fields": fields,
            "raw": text[m.start(): j + 1],
            "line": line_of(text, m.start()),
        })
    return entries


def split_top_level(body: str) -> list[str]:
    parts = []
    depth = 0
    in_quote = False
    start = 0
    for k, ch in enumerate(body):
        if ch == '"':
            in_quote = not in_quote
        elif not in_quote:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append(body[start:k])
                start = k + 1
    parts.append(body[start:])
    return parts


def parse_fields(body: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for part in split_top_level(body):
        if "=" not in part:
            continue
        name, value = part.split("=", 1)
        name = name.strip().lower()
        value = value.strip()
        if not name:
            continue
        if value.startswith("{") and value.endswith("}"):
            value = value[1:-1]
        elif value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        value = value.replace("{", "").replace("}", "")
        value = " ".join(value.split())
        fields[name] = value
    return fields


def run_tool(args: list[str]) -> str | None:
    try:
        proc = subprocess.run(
            args, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def check_pdf(pdf: Path, max_pages: int | None, anonymous: bool) -> tuple[list[Finding], dict]:
    findings: list[Finding] = []
    info: dict = {}
    pdfinfo = shutil.which("pdfinfo")
    if not pdf:
        findings.append(Finding("INFO", "pdf-missing", "No compiled PDF found; compile before final submission."))
        return findings, info
    if not pdfinfo:
        findings.append(Finding("INFO", "pdfinfo-missing",
                                "pdfinfo not installed; page count and metadata were not checked."))
        return findings, info
    out = run_tool([pdfinfo, str(pdf)])
    if out is None:
        findings.append(Finding("WARN", "pdfinfo-failed", f"pdfinfo could not read {pdf}"))
        return findings, info
    pages = re.search(r"^Pages:\s+(\d+)", out, re.M)
    size = re.search(r"^Page size:\s+(.+)$", out, re.M)
    author = re.search(r"^Author:\s*(.*)$", out, re.M)
    title = re.search(r"^Title:\s*(.*)$", out, re.M)
    creator = re.search(r"^Creator:\s*(.*)$", out, re.M)
    info["pages"] = int(pages.group(1)) if pages else None
    info["page_size"] = size.group(1).strip() if size else None
    info["author"] = author.group(1).strip() if author else ""
    info["title"] = title.group(1).strip() if title else ""
    info["creator"] = creator.group(1).strip() if creator else ""
    if max_pages is not None and info["pages"] is not None and info["pages"] > max_pages:
        findings.append(Finding("FAIL", "page-limit",
                                f"PDF has {info['pages']} pages; limit is {max_pages}."))
    if anonymous and info["author"]:
        findings.append(Finding("WARN", "pdf-author-metadata",
                                f"PDF Author metadata is not empty: {info['author']!r}"))
    if anonymous and any(word in info["title"].lower() for word in ("university", "lab", "inc.")):
        findings.append(Finding("WARN", "pdf-title-metadata",
                                f"PDF Title may identify the authors: {info['title']!r}"))
    pdffonts = shutil.which("pdffonts")
    if pdffonts:
        fonts = run_tool([pdffonts, str(pdf)])
        if fonts:
            rows = [ln for ln in fonts.splitlines()[2:] if ln.strip()]
            unembedded = []
            for row in rows:
                parts = [p for p in re.split(r"\s{2,}", row.strip()) if p]
                if len(parts) >= 4 and parts[3].lower() == "no":
                    unembedded.append(parts[0])
            if unembedded:
                findings.append(Finding("WARN", "fonts-not-embedded",
                                        f"{len(unembedded)} font(s) not embedded, e.g. {unembedded[0]}"))
            info["fonts"] = len(rows)
    else:
        findings.append(Finding("INFO", "pdffonts-missing",
                                "pdffonts not installed; font embedding was not checked."))
    return findings, info


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path, help=".tex file or project directory")
    ap.add_argument("--main", help="main .tex filename (default: first file with \\documentclass)")
    ap.add_argument("--max-pages", type=int, default=None)
    ap.add_argument("--anonymous", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="treat WARN as failure")
    args = ap.parse_args(argv)

    target = args.path
    if not target.exists():
        print(f"error: path not found: {target}", file=sys.stderr)
        return 2

    root = target if target.is_dir() else target.parent
    tex_files = iter_tex_files(root)

    main_tex: Path | None = None
    if args.main:
        candidate = root / args.main
        if not candidate.is_file():
            print(f"error: main file not found: {candidate}", file=sys.stderr)
            return 2
        main_tex = candidate
    elif target.is_file() and target.suffix.lower() == ".tex":
        main_tex = target
    else:
        for p in tex_files:
            try:
                if "\\documentclass" in p.read_text(encoding="utf-8", errors="replace"):
                    main_tex = p
                    break
            except OSError:
                continue

    if not tex_files:
        print(f"error: no .tex files under {root}", file=sys.stderr)
        return 2
    if main_tex is None:
        main_tex = tex_files[0]

    findings: list[Finding] = []

    # Collect raw and comment-stripped sources.
    sources: dict[Path, tuple[str, str]] = {}
    for p in tex_files:
        raw = p.read_text(encoding="utf-8", errors="replace")
        sources[p] = (raw, strip_comments(raw))

    # Graphics.
    for p in tex_files:
        _raw, text = sources[p]
        for m in GRAPHICS_RE.finditer(text):
            value = m.group(1).strip()
            if "#" in value or "\\" in value:
                continue
            candidates = [value]
            if not Path(value).suffix:
                candidates = [value + ext for ext in (".pdf", ".png", ".jpg", ".jpeg", ".eps")]
            found = False
            for cand in candidates:
                for base in (p.parent, root):
                    if (base / cand).is_file():
                        found = True
                        break
                if found:
                    break
            if not found:
                findings.append(Finding("FAIL", "missing-figure",
                                        f"\\includegraphics file not found: {value}",
                                        rel(p, root), line_of(text, m.start())))

    # \input / \include files.
    for p in tex_files:
        _raw, text = sources[p]
        for m in INPUT_RE.finditer(text):
            value = m.group(1).strip()
            if "\\" in value or "#" in value:
                continue
            candidates = [value] if Path(value).suffix else [value, value + ".tex"]
            found = any((p.parent / cand).is_file() for cand in candidates)
            if not found:
                findings.append(Finding("FAIL", "missing-input",
                                        f"\input/\include file not found: {value}",
                                        rel(p, root), line_of(text, m.start())))

    # Citations and labels across all files.
    cites: dict[str, tuple[Path, int]] = {}
    labels: dict[str, list[tuple[Path, int]]] = {}
    refs: dict[str, tuple[Path, int]] = {}
    for p in tex_files:
        _raw, text = sources[p]
        for m in CITE_RE.finditer(text):
            for key in m.group(1).split(","):
                key = key.strip()
                if key and key != "*":
                    cites.setdefault(key, (p, line_of(text, m.start())))
        for m in LABEL_RE.finditer(text):
            labels.setdefault(m.group(1).strip(), []).append((p, line_of(text, m.start())))
        for m in REF_RE.finditer(text):
            refs.setdefault(m.group(1).strip(), (p, line_of(text, m.start())))

    # Bib files.
    bib_paths: list[Path] = []
    for p in tex_files:
        _raw, text = sources[p]
        for m in BIBLIOGRAPHY_RE.finditer(text):
            for name in m.group(1).split(","):
                name = name.strip()
                if not name:
                    continue
                cand = p.parent / (name if name.endswith(".bib") else name + ".bib")
                if cand.is_file():
                    bib_paths.append(cand)
                else:
                    findings.append(Finding("FAIL", "missing-bib",
                                            f"Bibliography file not found: {cand}",
                                            rel(p, root), line_of(text, m.start())))
        for m in ADDBIB_RE.finditer(text):
            cand = p.parent / m.group(1).strip()
            if cand.is_file():
                bib_paths.append(cand)
            else:
                findings.append(Finding("FAIL", "missing-bib",
                                        f"Bib resource not found: {cand}",
                                        rel(p, root), line_of(text, m.start())))
    if not bib_paths:
        bib_paths = [p for p in sorted(root.rglob("*.bib")) if not any(
            part in SKIP_DIRS or part.startswith(".") for part in p.relative_to(root).parts)]

    bib_entries = []
    for bib in dict.fromkeys(bib_paths):
        try:
            text = bib.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        bib_entries.extend((bib, e) for e in parse_bib_entries(text))

    bib_keys = {e["key"] for _bib, e in bib_entries}
    key_counts: dict[str, int] = {}
    for _bib, entry in bib_entries:
        key_counts[entry["key"]] = key_counts.get(entry["key"], 0) + 1
    for key, count in key_counts.items():
        if count > 1:
            findings.append(Finding("WARN", "duplicate-bib-key", f"Duplicate BibTeX key: {key} ({count}x)"))
    for bib, entry in bib_entries:
        missing = [f for f in ("title", "author", "year") if not entry["fields"].get(f)]
        if missing:
            findings.append(Finding("WARN", "incomplete-bib-entry",
                                    f"{entry['key']}: missing {', '.join(missing)}",
                                    rel(bib, root), entry["line"]))

    for key, (p, line) in cites.items():
        if key not in bib_keys:
            findings.append(Finding("FAIL", "missing-citation",
                                    f"Citation key not found in .bib: {key}", rel(p, root), line))
    for label, places in labels.items():
        if len(places) > 1:
            findings.append(Finding("WARN", "duplicate-label",
                                    f"Label defined {len(places)} times: {label}",
                                    rel(places[1][0], root), places[1][1]))
    for ref, (p, line) in refs.items():
        if ref not in labels:
            findings.append(Finding("FAIL", "undefined-reference",
                                    f"Reference has no matching label: {ref}", rel(p, root), line))

    # TODOs in raw sources (comments included).
    for p in tex_files:
        raw, _text = sources[p]
        for m in TODO_RE.finditer(raw):
            findings.append(Finding("WARN", "todo-marker",
                                    f"{m.group(1)} left in source", rel(p, root),
                                    line_of(raw, m.start())))

    # Anonymity checks in source.
    if args.anonymous:
        for p in tex_files:
            _raw, text = sources[p]
            for m in AUTHOR_RE.finditer(text):
                content = extract_braced(text, m.end() - 1).strip()
                if content and not re.fullmatch(r"(anonymous|anon)\s*", content, re.IGNORECASE):
                    findings.append(Finding("WARN", "author-in-source",
                                            f"\\author{{...}} is not empty: {content[:60]!r}",
                                            rel(p, root), line_of(text, m.start())))
            for m in ACK_RE.finditer(text):
                findings.append(Finding("WARN", "acknowledgment-in-source",
                                        "Acknowledgments section found in anonymous mode",
                                        rel(p, root), line_of(text, m.start())))
            for m in THANKS_RE.finditer(text):
                findings.append(Finding("WARN", "funding-in-source",
                                        "Grant/funding text found in anonymous mode",
                                        rel(p, root), line_of(text, m.start())))

    # LaTeX log.
    log_path = main_tex.with_suffix(".log")
    log_info = {}
    if log_path.is_file():
        log = log_path.read_text(encoding="utf-8", errors="replace")
        log_info["overfull"] = len(re.findall(r"Overfull \\hbox", log))
        log_info["underfull"] = len(re.findall(r"Underfull \\hbox", log))
        log_info["undefined_citations"] = sorted(set(re.findall(
            r"Citation [`']([^']+)' (?:on page \d+ )?undefined", log)))
        log_info["undefined_references"] = sorted(set(re.findall(
            r"Reference [`']([^']+)' (?:on page \d+ )?undefined", log)))
        log_info["missing_fonts"] = len(re.findall(r"Font .* not found|Font shape .* undefined", log))
        if log_info["undefined_citations"]:
            findings.append(Finding("FAIL", "log-undefined-citation",
                                    "Undefined citations in log: " + ", ".join(log_info["undefined_citations"][:5])))
        if log_info["undefined_references"]:
            findings.append(Finding("FAIL", "log-undefined-reference",
                                    "Undefined references in log: " + ", ".join(log_info["undefined_references"][:5])))
        if log_info["overfull"]:
            findings.append(Finding("WARN", "log-overfull",
                                    f"{log_info['overfull']} overfull hbox warning(s) in {log_path.name}"))
        if log_info["missing_fonts"]:
            findings.append(Finding("WARN", "log-font-problem",
                                    f"{log_info['missing_fonts']} font warning(s) in {log_path.name}"))
    else:
        findings.append(Finding("INFO", "log-missing",
                                f"No LaTeX log at {rel(log_path, root)}; compile with latexmk before preflight."))

    pdf_findings, pdf_info = check_pdf(main_tex.with_suffix(".pdf"), args.max_pages, args.anonymous)
    findings.extend(pdf_findings)

    fails = sum(1 for f in findings if f.level == "FAIL")
    warns = sum(1 for f in findings if f.level == "WARN")
    infos = sum(1 for f in findings if f.level == "INFO")

    if args.json:
        print(json.dumps({
            "root": str(root),
            "main": rel(main_tex, root),
            "tex_files": [rel(p, root) for p in tex_files],
            "bib_files": [rel(p, root) for p in dict.fromkeys(bib_paths)],
            "bib_entries": len(bib_entries),
            "cite_keys": len(cites),
            "labels": len(labels),
            "findings": [asdict(f) for f in findings],
            "pdf": pdf_info,
            "log": log_info,
            "counts": {"fail": fails, "warn": warns, "info": infos},
        }, ensure_ascii=False, indent=2))
    else:
        print(f"preflight: {root}")
        print(f"  main: {rel(main_tex, root)} | tex files: {len(tex_files)} | "
              f"bib files: {len(dict.fromkeys(bib_paths))} | bib entries: {len(bib_entries)} | "
              f"cite keys: {len(cites)} | labels: {len(labels)}")
        if pdf_info.get("pages") is not None:
            print(f"  pdf: {pdf_info['pages']} pages | {pdf_info.get('page_size', '')}")
        if not findings:
            print("  no findings")
        for f in findings:
            location = f" ({f.file}:{f.line})" if f.file and f.line else (f" ({f.file})" if f.file else "")
            print(f"  [{f.level}] {f.code}: {f.message}{location}")
        print(f"summary: FAIL={fails} WARN={warns} INFO={infos}")

    if fails:
        return 1
    if args.strict and warns:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
