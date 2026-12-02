#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline evaluation statistics for the DSH `ai-research` skill.

Stdlib only. Deterministic bootstrap with an explicit seed.

Commands:
  summary  --csv results.csv --column acc [--group dataset]
  paired   --csv results.csv --a ours --b baseline
  mcnemar  --csv results.csv --a ours --b baseline   (binary 0/1 columns)

Examples:
  python eval_stats.py summary --csv r.csv --column accuracy --group dataset
  python eval_stats.py paired  --csv r.csv --a ours --b baseline --seed 7
  python eval_stats.py mcnemar --csv r.csv --a ours --b baseline --json

Exit codes: 0 success, 2 usage/data error.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from pathlib import Path


def read_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise ValueError(f"csv not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError(f"csv has no header: {path}")
        return list(reader)


def require_column(rows: list[dict[str, str]], column: str) -> None:
    if not rows:
        raise ValueError("csv has no data rows")
    if column not in rows[0]:
        raise ValueError(f"column not found: {column}; available: {', '.join(rows[0].keys())}")


def to_float(value: str | None) -> float | None:
    if value is None:
        return None
    value = value.strip()
    if value == "" or value.lower() in {"na", "nan", "none", "null", "-"}:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def percentile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        raise ValueError("empty sample")
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = (len(sorted_values) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_values[lo]
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def bootstrap_ci(values: list[float], n_boot: int = 5000, seed: int = 0,
                 alpha: float = 0.05) -> tuple[float, float]:
    if len(values) < 2:
        return (values[0], values[0]) if values else (float("nan"), float("nan"))
    rng = random.Random(seed)
    n = len(values)
    stats = []
    for _ in range(n_boot):
        total = 0.0
        for _ in range(n):
            total += values[rng.randrange(n)]
        stats.append(total / n)
    stats.sort()
    return percentile(stats, alpha / 2), percentile(stats, 1 - alpha / 2)


def describe(values: list[float], n_boot: int, seed: int) -> dict:
    n = len(values)
    mean = sum(values) / n
    if n > 1:
        var = sum((v - mean) ** 2 for v in values) / (n - 1)
        sd = math.sqrt(var)
        se = sd / math.sqrt(n)
    else:
        sd = 0.0
        se = 0.0
    lo, hi = bootstrap_ci(values, n_boot=n_boot, seed=seed)
    return {
        "n": n,
        "mean": mean,
        "sd": sd,
        "se": se,
        "ci95_low": lo,
        "ci95_high": hi,
        "min": min(values),
        "max": max(values),
    }


def sign_test_p(wins: int, losses: int) -> float:
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def mcnemar_p(b01: int, b10: int) -> float:
    n = b01 + b10
    if n == 0:
        return 1.0
    k = min(b01, b10)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def load_column(rows: list[dict[str, str]], column: str) -> list[tuple[int, float]]:
    out = []
    for i, row in enumerate(rows):
        value = to_float(row.get(column))
        if value is not None:
            out.append((i, value))
    return out


def cmd_summary(args) -> int:
    rows = read_rows(Path(args.csv))
    require_column(rows, args.column)
    groups: dict[str, list[float]] = {}
    if args.group:
        require_column(rows, args.group)
        for row in rows:
            value = to_float(row.get(args.column))
            if value is not None:
                groups.setdefault(row.get(args.group, "") or "(empty)", []).append(value)
    else:
        values = [v for _i, v in load_column(rows, args.column)]
        groups["(all)"] = values
    if not any(groups.values()):
        raise ValueError(f"no numeric values in column {args.column}")
    report = []
    for name in sorted(groups):
        values = groups[name]
        if not values:
            continue
        item = {"group": name}
        item.update(describe(values, args.boot, args.seed))
        report.append(item)
    if args.json:
        print(json.dumps({"metric": args.column, "groups": report}, ensure_ascii=False, indent=2))
        return 0
    print(f"metric: {args.column} | bootstrap={args.boot} seed={args.seed}")
    for item in report:
        print(f"  {item['group']:<24} n={item['n']:<5} mean={item['mean']:.4f} "
              f"sd={item['sd']:.4f} 95% CI [{item['ci95_low']:.4f}, {item['ci95_high']:.4f}]")
    return 0


def cmd_paired(args) -> int:
    rows = read_rows(Path(args.csv))
    require_column(rows, args.a)
    require_column(rows, args.b)
    a_vals = dict(load_column(rows, args.a))
    b_vals = dict(load_column(rows, args.b))
    common = sorted(set(a_vals) & set(b_vals))
    if not common:
        raise ValueError("no rows with numeric values in both columns")
    diffs = [a_vals[i] - b_vals[i] for i in common]
    mean_diff = sum(diffs) / len(diffs)
    lo, hi = bootstrap_ci(diffs, n_boot=args.boot, seed=args.seed)
    wins = sum(1 for d in diffs if d > 0)
    losses = sum(1 for d in diffs if d < 0)
    ties = len(diffs) - wins - losses
    mean_b = sum(b_vals[i] for i in common) / len(common)
    relative = (mean_diff / mean_b * 100) if mean_b != 0 else float("nan")
    p_sign = sign_test_p(wins, losses)
    result = {
        "n": len(diffs),
        "mean_a": sum(a_vals[i] for i in common) / len(common),
        "mean_b": mean_b,
        "mean_diff": mean_diff,
        "diff_ci95_low": lo,
        "diff_ci95_high": hi,
        "relative_percent": relative,
        "wins": wins,
        "losses": losses,
        "ties": ties,
        "sign_test_p": p_sign,
        "bootstrap": args.boot,
        "seed": args.seed,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"paired comparison: {args.a} vs {args.b} | n={len(diffs)}")
    print(f"  mean: {result['mean_a']:.4f} vs {result['mean_b']:.4f} | "
          f"diff={mean_diff:+.4f} ({relative:+.2f}%)")
    print(f"  diff 95% CI: [{lo:+.4f}, {hi:+.4f}] | bootstrap={args.boot} seed={args.seed}")
    print(f"  wins/losses/ties: {wins}/{losses}/{ties} | exact sign test p={p_sign:.4g}")
    return 0


def cmd_mcnemar(args) -> int:
    rows = read_rows(Path(args.csv))
    require_column(rows, args.a)
    require_column(rows, args.b)
    pairs = []
    for row in rows:
        a = to_float(row.get(args.a))
        b = to_float(row.get(args.b))
        if a is None or b is None:
            continue
        if a not in (0.0, 1.0) or b not in (0.0, 1.0):
            raise ValueError("mcnemar expects binary 0/1 columns")
        pairs.append((int(a), int(b)))
    if not pairs:
        raise ValueError("no binary pairs found")
    both1 = sum(1 for a, b in pairs if a == 1 and b == 1)
    both0 = sum(1 for a, b in pairs if a == 0 and b == 0)
    b01 = sum(1 for a, b in pairs if a == 0 and b == 1)
    b10 = sum(1 for a, b in pairs if a == 1 and b == 0)
    discordant = b01 + b10
    p = mcnemar_p(b01, b10)
    chi2 = ((abs(b01 - b10) - 1) ** 2 / discordant) if discordant else 0.0
    odds = (b01 / b10) if b10 else float("inf")
    result = {
        "n": len(pairs),
        "both_1": both1,
        "both_0": both0,
        "a0_b1": b01,
        "a1_b0": b10,
        "discordant": discordant,
        "mcnemar_exact_p": p,
        "chi2_continuity": chi2,
        "odds_ratio": odds,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"McNemar: {args.a} vs {args.b} | n={len(pairs)}")
    print(f"  both=1: {both1} | both=0: {both0} | a0/b1: {b01} | a1/b0: {b10}")
    print(f"  exact two-sided p={p:.4g} | chi2 (continuity)={chi2:.3f} | odds ratio={odds:.3g}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("summary", help="mean/SD/CI, optionally by group")
    p.add_argument("--csv", required=True)
    p.add_argument("--column", required=True)
    p.add_argument("--group")
    p.add_argument("--boot", type=int, default=5000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("paired", help="paired difference CI, wins/losses, sign test")
    p.add_argument("--csv", required=True)
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--boot", type=int, default=5000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_paired)

    p = sub.add_parser("mcnemar", help="exact McNemar test for binary paired results")
    p.add_argument("--csv", required=True)
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_mcnemar)
    return ap


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass
    args = build_parser().parse_args(argv)
    if hasattr(args, "boot") and args.boot < 100:
        print("error: --boot must be >= 100", file=sys.stderr)
        return 2
    try:
        return int(args.func(args) or 0)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
