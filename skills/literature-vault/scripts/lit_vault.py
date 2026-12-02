#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline literature vault for the DSH `literature-vault` skill.

SQLite + BibTeX + structured Markdown notes. No network, no external deps.

Typical use:
  python lit_vault.py init D:/research/lit-vault
  python lit_vault.py import-bib D:/research/lit-vault refs.bib
  python lit_vault.py search D:/research/lit-vault "retrieval augmented"
  python lit_vault.py note D:/research/lit-vault lewis2020retrieval
  python lit_vault.py status D:/research/lit-vault lewis2020retrieval read
  python lit_vault.py export D:/research/lit-vault --format bib -o exported.bib

The vault can also be supplied through the LIT_VAULT environment variable.
Exit codes: 0 success, 1 lint/doctor found problems, 2 usage or vault error.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

STATUSES = ("inbox", "screen", "read", "synthesized", "archived")
SCHEMA_VERSION = 1
NOTE_REL = "papers"

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  citekey TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  authors TEXT NOT NULL DEFAULT '',
  year INTEGER,
  venue TEXT NOT NULL DEFAULT '',
  doi TEXT NOT NULL DEFAULT '',
  url TEXT NOT NULL DEFAULT '',
  abstract TEXT NOT NULL DEFAULT '',
  tags TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'inbox',
  bibtex TEXT NOT NULL DEFAULT '',
  note_path TEXT NOT NULL DEFAULT '',
  title_norm TEXT NOT NULL DEFAULT '',
  added_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
  citekey TEXT PRIMARY KEY,
  content TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  citekey TEXT NOT NULL,
  kind TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_papers_doi ON papers(doi);
CREATE INDEX IF NOT EXISTS idx_papers_status ON papers(status);
CREATE INDEX IF NOT EXISTS idx_papers_year ON papers(year);
CREATE INDEX IF NOT EXISTS idx_papers_title_norm ON papers(title_norm);
CREATE INDEX IF NOT EXISTS idx_events_at ON events(at);
"""

STOPWORDS = {
    "a", "an", "the", "on", "of", "for", "to", "in", "and", "with", "via", "from",
    "is", "are", "be", "by", "at", "as", "towards", "toward", "into", "using",
}


class VaultError(Exception):
    pass


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_dt(value: str) -> datetime:
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def vault_path(value: str | None) -> Path:
    raw = value or os.environ.get("LIT_VAULT")
    if not raw:
        raise VaultError("missing vault path (pass it as an argument or set LIT_VAULT)")
    return Path(raw).expanduser().resolve()


def connect(vault: Path, create: bool = False) -> sqlite3.Connection:
    db_path = vault / "vault.db"
    if not create and not db_path.is_file():
        raise VaultError(f"not an initialized vault (no vault.db): {vault}")
    vault.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("PRAGMA foreign_keys = ON")
    cols = {row[1] for row in conn.execute("PRAGMA table_info(papers)")}
    if "title_norm" not in cols:
        conn.execute("ALTER TABLE papers ADD COLUMN title_norm TEXT NOT NULL DEFAULT ''")
    pending = conn.execute("SELECT id, title FROM papers WHERE title_norm=''").fetchall()
    for row in pending:
        conn.execute("UPDATE papers SET title_norm=? WHERE id=?",
                     (normalize_title(row["title"]), row["id"]))
    conn.commit()
    return conn


def cmd_init(vault: Path) -> int:
    if (vault / "vault.db").exists():
        raise VaultError(f"vault already initialized: {vault}")
    vault.mkdir(parents=True, exist_ok=True)
    (vault / NOTE_REL).mkdir(exist_ok=True)
    (vault / "inbox").mkdir(exist_ok=True)
    (vault / "exports").mkdir(exist_ok=True)
    config = {
        "name": vault.name,
        "created": now_utc(),
        "schema": SCHEMA_VERSION,
        "note_template": "NOTE.md",
    }
    (vault / "vault.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    conn = connect(vault, create=True)
    conn.commit()
    conn.close()
    print(f"initialized vault: {vault}")
    print("  next: import-bib <file.bib> | add --title ... | search <query>")
    return 0


def normalize_doi(value: str) -> str:
    value = value.strip()
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value, flags=re.IGNORECASE)
    return value.strip().lower()


def normalize_title(value: str) -> str:
    return "".join(ch.lower() for ch in value if ch.isalnum())


def normalize_tag(value: str) -> str:
    value = value.strip().lower().replace(" ", "-")
    return re.sub(r"[^a-z0-9\u3400-\u9fff._-]", "", value)


def split_tags(value: str) -> list[str]:
    tags = []
    for raw in re.split(r"[,;，；]", value or ""):
        tag = normalize_tag(raw)
        if tag and tag not in tags:
            tags.append(tag)
    return tags


def join_tags(tags: list[str]) -> str:
    return ",".join(dict.fromkeys(tags))


def parse_bib_entries(text: str) -> list[dict]:
    entries = []
    entry_re = re.compile(r"@(\w+)\s*([{(])")
    i = 0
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
        entries.append({
            "type": kind,
            "key": key,
            "fields": parse_fields(body[key_end + 1:]),
            "raw": text[m.start(): j + 1].strip(),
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
        if value.startswith("{") and value.endswith("}"):
            value = value[1:-1]
        elif value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        value = value.replace("{", "").replace("}", "")
        fields[name] = " ".join(value.split())
    return fields


def make_citekey(conn: sqlite3.Connection, authors: str, year: int | None, title: str) -> str:
    first = ""
    if authors:
        first = re.split(r"[;]", authors)[0].strip()
        if "," in first:
            first = first.split(",")[0]
        else:
            first = first.split()[-1] if first.split() else ""
    surname = re.sub(r"[^a-z0-9]", "", first.lower()) or "anon"
    y = str(year) if year else "nd"
    word = ""
    for token in re.findall(r"[A-Za-z0-9\u3400-\u9fff]+", title):
        low = token.lower()
        if low not in STOPWORDS and len(token) >= 3:
            word = re.sub(r"[^a-z0-9]", "", low)
            break
    word = word or "paper"
    base = f"{surname}{y}{word}"
    candidate = base
    suffix = 1
    while conn.execute("SELECT 1 FROM papers WHERE citekey=?", (candidate,)).fetchone():
        suffix += 1
        candidate = f"{base}{suffix}"
    return candidate


def make_bibtex(key: str, fields: dict[str, str], venue: str) -> str:
    kind = "article" if venue else "misc"
    lines = [f"@{kind}{{{key},"]
    order = [("author", "author"), ("title", "title"), ("year", "year"),
             ("journal", "venue"), ("doi", "doi"), ("url", "url")]
    for bib_name, field in order:
        value = fields.get(field, "").strip()
        if value:
            lines.append(f"  {bib_name} = {{{value}}},")
    if lines[-1].endswith(","):
        lines[-1] = lines[-1][:-1]
    lines.append("}")
    return "\n".join(lines)


def note_template_path() -> Path:
    return Path(__file__).resolve().parent.parent / "templates" / "NOTE.md"


FALLBACK_NOTE = """# {{title}}

- citekey: `{{citekey}}`
- authors: {{authors}}
- year: {{year}}
- venue: {{venue}}
- doi: {{doi}}
- status: {{status}}
- tags: {{tags}}

## 1. One-sentence conclusion

## 2. Problem and gap

## 3. Method and assumptions

## 4. Data, experiments, protocol

## 5. Results (numbers and baselines)

## 6. Limitations

## 7. Relation to my project

## 8. Quotable passages (with location)
"""


def render_note(meta: dict) -> str:
    path = note_template_path()
    template = path.read_text(encoding="utf-8") if path.is_file() else FALLBACK_NOTE
    values = {
        "title": meta.get("title", ""),
        "citekey": meta.get("citekey", ""),
        "authors": meta.get("authors", ""),
        "year": str(meta.get("year") or ""),
        "venue": meta.get("venue", ""),
        "doi": meta.get("doi", ""),
        "status": meta.get("status", "inbox"),
        "tags": meta.get("tags", ""),
        "added_at": meta.get("added_at", ""),
    }
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def find_duplicate(conn: sqlite3.Connection, doi: str, title: str) -> sqlite3.Row | None:
    if doi:
        row = conn.execute(
            "SELECT citekey, title FROM papers WHERE lower(doi)=?", (normalize_doi(doi),)
        ).fetchone()
        if row:
            return row
    norm = normalize_title(title)
    if norm:
        row = conn.execute(
            "SELECT citekey, title FROM papers WHERE title_norm=?", (norm,)
        ).fetchone()
        if row:
            return row
    return None


def add_paper(conn: sqlite3.Connection, meta: dict, key: str | None = None) -> tuple[str, bool]:
    title = (meta.get("title") or "").strip()
    if not title:
        raise VaultError("add requires a title (directly or via BibTeX)")
    doi = (meta.get("doi") or "").strip()
    duplicate = find_duplicate(conn, doi, title)
    if duplicate:
        return duplicate["citekey"], False
    year = meta.get("year")
    if isinstance(year, str):
        match = re.search(r"\d{4}", year)
        year = int(match.group(0)) if match else None
    authors = (meta.get("authors") or "").strip()
    venue = (meta.get("venue") or "").strip()
    citekey = key.strip() if key else make_citekey(conn, authors, year, title)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", citekey):
        raise VaultError(f"invalid citekey: {citekey!r}")
    tags = join_tags(split_tags(meta.get("tags") or ""))
    status = meta.get("status") or "inbox"
    if status not in STATUSES:
        raise VaultError(f"invalid status: {status}")
    added = now_utc()
    fields = {
        "title": title, "authors": authors, "year": str(year or ""),
        "venue": venue, "doi": doi, "url": (meta.get("url") or "").strip(),
    }
    bibtex = (meta.get("bibtex") or "").strip() or make_bibtex(citekey, fields, venue)
    note_path = f"{NOTE_REL}/{citekey}.md"
    try:
        conn.execute(
            """INSERT INTO papers
               (citekey,title,authors,year,venue,doi,url,abstract,tags,status,bibtex,note_path,title_norm,added_at,updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                citekey, title, authors, year, venue, doi, fields["url"],
                (meta.get("abstract") or "").strip(), tags, status, bibtex, note_path,
                normalize_title(title), added, added,
            ),
        )
    except sqlite3.IntegrityError as exc:
        raise VaultError(f"citekey already exists for a different paper: {citekey}") from exc
    note_text = render_note({**meta, **fields, "citekey": citekey, "tags": tags,
                             "status": status, "added_at": added})
    conn.execute("INSERT OR REPLACE INTO notes(citekey, content) VALUES (?,?)", (citekey, note_text))
    conn.execute("INSERT INTO events(citekey, kind, detail, at) VALUES (?,?,?,?)",
                 (citekey, "added", status, added))
    return citekey, True


def write_note_file(vault: Path, citekey: str, text: str) -> Path:
    path = vault / NOTE_REL / f"{citekey}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(text, encoding="utf-8", newline="\n")
    return path


def load_meta_from_bib(entry: dict) -> dict:
    f = entry["fields"]
    return {
        "title": f.get("title", ""),
        "authors": f.get("author", ""),
        "year": f.get("year", ""),
        "venue": f.get("journal") or f.get("booktitle") or f.get("publisher") or "",
        "doi": f.get("doi", ""),
        "url": f.get("url", ""),
        "abstract": f.get("abstract", ""),
        "tags": f.get("keywords", ""),
        "bibtex": entry["raw"],
    }


def cmd_add(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        meta: dict = {}
        if args.bibtex:
            path = Path(args.bibtex)
            text = path.read_text(encoding="utf-8", errors="replace")
            entries = parse_bib_entries(text)
            if not entries:
                raise VaultError(f"no BibTeX entries in {path}")
            if len(entries) > 1:
                raise VaultError("add takes one entry; use import-bib for multiple entries")
            meta = load_meta_from_bib(entries[0])
        meta.update({
            "title": args.title or meta.get("title", ""),
            "authors": args.authors or meta.get("authors", ""),
            "year": args.year or meta.get("year", ""),
            "venue": args.venue or meta.get("venue", ""),
            "doi": args.doi or meta.get("doi", ""),
            "url": args.url or meta.get("url", ""),
            "abstract": args.abstract or meta.get("abstract", ""),
            "tags": args.tags or meta.get("tags", ""),
        })
        citekey, created = add_paper(conn, meta, key=args.key)
        row = conn.execute("SELECT * FROM papers WHERE citekey=?", (citekey,)).fetchone()
        if created:
            write_note_file(vault, citekey, render_note(dict(row)))
            conn.commit()
            print(f"added: {citekey} ({row['title']})")
            print(f"  note: {vault / row['note_path']}")
        else:
            print(f"skipped duplicate: {citekey} ({row['title']})")
        return 0
    finally:
        conn.close()


def cmd_import_bib(vault: Path, args) -> int:
    path = Path(args.bibfile)
    if not path.is_file():
        raise VaultError(f"bib file not found: {path}")
    entries = parse_bib_entries(path.read_text(encoding="utf-8", errors="replace"))
    if not entries:
        raise VaultError(f"no BibTeX entries in {path}")
    conn = connect(vault)
    added, skipped, failed = [], [], []
    try:
        for entry in entries:
            meta = load_meta_from_bib(entry)
            if not meta["title"]:
                failed.append((entry["key"], "missing title"))
                continue
            try:
                citekey, created = add_paper(conn, meta, key=entry["key"])
            except VaultError as exc:
                failed.append((entry["key"], str(exc)))
                continue
            if created:
                row = conn.execute("SELECT * FROM papers WHERE citekey=?", (citekey,)).fetchone()
                write_note_file(vault, citekey, render_note(dict(row)))
                added.append(citekey)
            else:
                skipped.append((entry["key"], citekey))
        conn.commit()
    finally:
        conn.close()
    print(f"import-bib: {path.name}")
    print(f"  added: {len(added)} | skipped duplicates: {len(skipped)} | failed: {len(failed)}")
    for key in added[:10]:
        print(f"    + {key}")
    if len(added) > 10:
        print(f"    ... {len(added) - 10} more")
    for key, reason in failed:
        print(f"    ! {key}: {reason}")
    return 1 if failed else 0


def row_summary(row: sqlite3.Row) -> dict:
    return {
        "citekey": row["citekey"],
        "title": row["title"],
        "authors": row["authors"],
        "year": row["year"],
        "venue": row["venue"],
        "doi": row["doi"],
        "url": row["url"],
        "tags": row["tags"],
        "status": row["status"],
        "note_path": row["note_path"],
        "added_at": row["added_at"],
        "updated_at": row["updated_at"],
    }


def filtered_query(args, base: str = "SELECT p.* FROM papers p") -> tuple[str, list]:
    clauses, params = [], []
    if getattr(args, "status", None):
        clauses.append("p.status = ?")
        params.append(args.status)
    if getattr(args, "tag", None):
        clauses.append("(',' || p.tags || ',') LIKE ?")
        params.append(f"%,{normalize_tag(args.tag)},%")
    if getattr(args, "year", None):
        clauses.append("p.year = ?")
        params.append(args.year)
    if clauses:
        base += " WHERE " + " AND ".join(clauses)
    return base, params


def cmd_list(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        sql, params = filtered_query(args)
        sql += " ORDER BY COALESCE(p.year, 0) DESC, p.citekey"
        rows = conn.execute(sql, params).fetchall()
        if args.json:
            print(json.dumps([row_summary(r) for r in rows], ensure_ascii=False, indent=2))
            return 0
        if not rows:
            print("(no papers)")
            return 0
        print(f"{'citekey':<30} {'year':<5} {'status':<12} {'tags':<24} title")
        for r in rows:
            print(f"{r['citekey']:<30} {str(r['year'] or ''):<5} {r['status']:<12} "
                  f"{r['tags'][:24]:<24} {r['title'][:70]}")
        print(f"\n{len(rows)} paper(s)")
        return 0
    finally:
        conn.close()


def cmd_show(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        row = conn.execute("SELECT * FROM papers WHERE citekey=?", (args.key,)).fetchone()
        if not row:
            raise VaultError(f"no such paper: {args.key}")
        data = row_summary(row)
        data["abstract"] = row["abstract"]
        data["bibtex"] = row["bibtex"]
        data["note_preview"] = note_content(conn, vault, row)[:800]
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
            return 0
        print(f"{row['citekey']}: {row['title']}")
        print(f"  authors: {row['authors']}")
        print(f"  year: {row['year']} | venue: {row['venue']}")
        print(f"  doi: {row['doi'] or '-'} | url: {row['url'] or '-'}")
        print(f"  status: {row['status']} | tags: {row['tags'] or '-'}")
        print(f"  note: {vault / row['note_path']}")
        if row["abstract"]:
            print(f"\nabstract:\n{row['abstract']}")
        if row["bibtex"]:
            print(f"\nbibtex:\n{row['bibtex']}")
        return 0
    finally:
        conn.close()


def cmd_search(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        tokens = [t for t in re.split(r"\s+", args.query.strip()) if t]
        if not tokens:
            raise VaultError("empty query")
        clauses, params = [], []
        for token in tokens:
            escaped = token.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").lower()
            like = f"%{escaped}%"
            clauses.append(
                "(lower(p.title) LIKE ? ESCAPE '\\' OR lower(p.authors) LIKE ? ESCAPE '\\' "
                "OR lower(p.venue) LIKE ? ESCAPE '\\' OR lower(p.tags) LIKE ? ESCAPE '\\' "
                "OR lower(p.abstract) LIKE ? ESCAPE '\\' OR lower(COALESCE(n.content,'')) LIKE ? ESCAPE '\\')"
            )
            params.extend([like] * 6)
        sql = ("SELECT p.* FROM papers p LEFT JOIN notes n ON n.citekey=p.citekey WHERE "
               + " AND ".join(clauses)
               + " ORDER BY COALESCE(p.year,0) DESC, p.citekey LIMIT ?")
        params.append(args.limit)
        rows = conn.execute(sql, params).fetchall()
        if args.json:
            print(json.dumps([row_summary(r) for r in rows], ensure_ascii=False, indent=2))
            return 0
        if not rows:
            print("(no matches)")
            return 0
        for r in rows:
            print(f"{r['citekey']:<30} {str(r['year'] or ''):<5} {r['status']:<12} {r['title'][:80]}")
        print(f"\n{len(rows)} match(es)")
        return 0
    finally:
        conn.close()


def cmd_note(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        row = conn.execute("SELECT * FROM papers WHERE citekey=?", (args.key,)).fetchone()
        if not row:
            raise VaultError(f"no such paper: {args.key}")
        path = vault / row["note_path"]
        if not path.is_file():
            stored = conn.execute("SELECT content FROM notes WHERE citekey=?", (args.key,)).fetchone()
            text = stored["content"] if stored else render_note(dict(row))
            path = write_note_file(vault, args.key, text)
        if args.print:
            print(path.read_text(encoding="utf-8", errors="replace"))
        else:
            print(path)
        return 0
    finally:
        conn.close()


def cmd_reindex(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        rows = conn.execute("SELECT citekey, note_path FROM papers").fetchall()
        indexed, missing = 0, 0
        for row in rows:
            path = vault / row["note_path"]
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="replace")
                conn.execute("INSERT OR REPLACE INTO notes(citekey, content) VALUES (?,?)",
                             (row["citekey"], text))
                indexed += 1
            else:
                missing += 1
        conn.commit()
        print(f"reindexed: {indexed} note(s); missing note files: {missing}")
        return 0
    finally:
        conn.close()


def cmd_status(vault: Path, args) -> int:
    if args.new_status not in STATUSES:
        raise VaultError(f"invalid status: {args.new_status}; choose from {', '.join(STATUSES)}")
    conn = connect(vault)
    try:
        row = conn.execute("SELECT * FROM papers WHERE citekey=?", (args.key,)).fetchone()
        if not row:
            raise VaultError(f"no such paper: {args.key}")
        now = now_utc()
        conn.execute("UPDATE papers SET status=?, updated_at=? WHERE citekey=?",
                     (args.new_status, now, args.key))
        conn.execute("INSERT INTO events(citekey, kind, detail, at) VALUES (?,?,?,?)",
                     (args.key, "status", f"{row['status']} -> {args.new_status}", now))
        conn.commit()
        print(f"{args.key}: {row['status']} -> {args.new_status}")
        if args.new_status in {"read", "synthesized"}:
            content = note_content(conn, vault, row)
            if len(content.strip()) < 200 or note_is_template(content):
                print("  warning: note is still the template; fill it before citing this paper")
        return 0
    finally:
        conn.close()


def cmd_tag(vault: Path, args) -> int:
    if not args.changes:
        raise VaultError("tag requires at least one +tag or -tag")
    conn = connect(vault)
    try:
        row = conn.execute("SELECT * FROM papers WHERE citekey=?", (args.key,)).fetchone()
        if not row:
            raise VaultError(f"no such paper: {args.key}")
        tags = split_tags(row["tags"])
        for change in args.changes:
            if change.startswith("+") and len(change) > 1:
                tag = normalize_tag(change[1:])
                if tag and tag not in tags:
                    tags.append(tag)
            elif change.startswith("-") and len(change) > 1:
                tag = normalize_tag(change[1:])
                tags = [t for t in tags if t != tag]
            else:
                raise VaultError(f"tag change must start with + or -: {change!r}")
        now = now_utc()
        conn.execute("UPDATE papers SET tags=?, updated_at=? WHERE citekey=?",
                     (join_tags(tags), now, args.key))
        conn.execute("INSERT INTO events(citekey, kind, detail, at) VALUES (?,?,?,?)",
                     (args.key, "tags", join_tags(tags), now))
        conn.commit()
        print(f"{args.key}: tags = {join_tags(tags) or '(none)'}")
        return 0
    finally:
        conn.close()


def cmd_cite(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        chunks = []
        for key in args.keys:
            row = conn.execute("SELECT bibtex FROM papers WHERE citekey=?", (key,)).fetchone()
            if not row:
                raise VaultError(f"no such paper: {key}")
            chunks.append(row["bibtex"].strip())
        print("\n\n".join(chunks))
        return 0
    finally:
        conn.close()


def cmd_export(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        sql, params = filtered_query(args)
        sql += " ORDER BY COALESCE(p.year,0) DESC, p.citekey"
        rows = conn.execute(sql, params).fetchall()
        fmt = args.format
        if fmt == "bib":
            content = "\n\n".join(r["bibtex"].strip() for r in rows) + ("\n" if rows else "")
        elif fmt == "md":
            lines = ["| citekey | year | status | tags | title |", "|---|---|---|---|---|"]
            for r in rows:
                title = r["title"].replace("|", "\\|")
                lines.append(f"| `{r['citekey']}` | {r['year'] or ''} | {r['status']} | "
                             f"{r['tags']} | {title} |")
            content = "\n".join(lines) + "\n"
        elif fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf, lineterminator="\n")
            writer.writerow(["citekey", "title", "authors", "year", "venue", "doi", "url",
                             "tags", "status", "note_path", "added_at"])
            for r in rows:
                writer.writerow([r["citekey"], r["title"], r["authors"], r["year"], r["venue"],
                                 r["doi"], r["url"], r["tags"], r["status"], r["note_path"],
                                 r["added_at"]])
            content = buf.getvalue()
        else:
            raise VaultError(f"unknown format: {fmt}")
        if args.out:
            out = Path(args.out)
            if not out.is_absolute():
                out = vault / out
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(content, encoding="utf-8", newline="\n")
            print(f"exported {len(rows)} paper(s) to {out}")
        else:
            sys.stdout.write(content)
        return 0
    finally:
        conn.close()


def cmd_stats(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        total = conn.execute("SELECT COUNT(*) c FROM papers").fetchone()["c"]
        by_status = {s: 0 for s in STATUSES}
        for row in conn.execute("SELECT status, COUNT(*) c FROM papers GROUP BY status"):
            by_status[row["status"]] = row["c"]
        with_doi = conn.execute("SELECT COUNT(*) c FROM papers WHERE doi <> ''").fetchone()["c"]
        notes = 0
        for row in conn.execute("SELECT citekey, note_path FROM papers"):
            content = note_content(conn, vault, row)
            if len(content.strip()) > 200 and not note_is_template(content):
                notes += 1
        tag_counter = Counter()
        for row in conn.execute("SELECT tags FROM papers WHERE tags <> ''"):
            tag_counter.update(split_tags(row["tags"]))
        years = Counter()
        for row in conn.execute("SELECT year FROM papers WHERE year IS NOT NULL"):
            years[row["year"]] += 1
        data = {
            "total": total,
            "by_status": by_status,
            "with_doi": with_doi,
            "note_coverage": notes,
            "top_tags": tag_counter.most_common(10),
            "years": sorted(years.items()),
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
            return 0
        print(f"vault: {vault}")
        print(f"  papers: {total} | with DOI: {with_doi} | filled notes: {notes}")
        print("  status: " + " | ".join(f"{s}={c}" for s, c in by_status.items()))
        if tag_counter:
            print("  top tags: " + ", ".join(f"{t}({c})" for t, c in tag_counter.most_common(10)))
        if years:
            print("  years: " + ", ".join(f"{y}:{c}" for y, c in sorted(years.items())))
        return 0
    finally:
        conn.close()


def duplicate_groups(conn: sqlite3.Connection) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for row in conn.execute("SELECT citekey, doi, title, title_norm FROM papers"):
        doi = normalize_doi(row["doi"])
        if doi:
            groups.setdefault("doi:" + doi, []).append(row["citekey"])
        norm = row["title_norm"] or normalize_title(row["title"])
        if norm:
            groups.setdefault("title:" + norm, []).append(row["citekey"])
    return {k: v for k, v in groups.items() if len(v) > 1}


TEMPLATE_HEADING_RE = re.compile(r"##\s*1\.\s*一句话结论[^\n]*\n\s*\n(?=##\s*2\.)")


def note_is_template(content: str) -> bool:
    """True when the note still looks like the fresh NOTE.md template."""
    if TEMPLATE_HEADING_RE.search(content):
        return True
    sections = re.split(r"(?m)^##\s+", content)[1:]
    if len(sections) < 5:
        return len(re.sub(r"\s+", "", content)) < 200
    empty = 0
    for section in sections:
        body = section.split("\n", 1)[1] if "\n" in section else ""
        if len(re.sub(r"\s+", "", body)) < 20:
            empty += 1
    return empty >= 5


def note_content(conn: sqlite3.Connection, vault: Path, row: sqlite3.Row) -> str:
    path = vault / row["note_path"]
    if path.is_file():
        return path.read_text(encoding="utf-8", errors="replace")
    note = conn.execute("SELECT content FROM notes WHERE citekey=?", (row["citekey"],)).fetchone()
    return note["content"] if note else ""


def collect_lint(conn: sqlite3.Connection, vault: Path) -> list[dict]:
    issues = []
    for row in conn.execute("SELECT * FROM papers ORDER BY citekey"):
        key = row["citekey"]
        if not row["doi"] and not row["url"]:
            issues.append({"key": key, "code": "missing-doi-url", "message": "no DOI and no URL"})
        for field in ("authors", "venue", "year"):
            if not row[field]:
                issues.append({"key": key, "code": f"missing-{field}", "message": f"missing {field}"})
        if row["status"] in {"read", "synthesized"}:
            content = note_content(conn, vault, row)
            if len(content.strip()) < 200:
                issues.append({"key": key, "code": "empty-note",
                               "message": f"status={row['status']} but note is empty"})
            elif note_is_template(content):
                issues.append({"key": key, "code": "template-note",
                               "message": f"status={row['status']} but note is still the template"})
            elif re.search(r"TODO|FILLME|<!--\s*AUTO-RESEARCH", content):
                issues.append({"key": key, "code": "todo-in-note",
                               "message": "note contains TODO/FILLME markers"})
        if row["status"] == "inbox" and row["added_at"]:
            age = datetime.now(timezone.utc) - parse_dt(row["added_at"])
            if age > timedelta(days=30):
                issues.append({"key": key, "code": "stale-inbox",
                               "message": f"in inbox for {age.days} days"})
    for group, keys in duplicate_groups(conn).items():
        issues.append({"key": ",".join(keys), "code": "duplicate",
                       "message": f"duplicate group ({group.split(':', 1)[0]})"})
    return issues


def cmd_lint(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        issues = collect_lint(conn, vault)
        if args.json:
            print(json.dumps({"issues": issues, "count": len(issues)}, ensure_ascii=False, indent=2))
        else:
            print(f"lint: {len(issues)} issue(s)")
            for issue in issues:
                print(f"  [{issue['code']}] {issue['key']}: {issue['message']}")
        return 1 if issues else 0
    finally:
        conn.close()


def cmd_dedupe(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        groups = duplicate_groups(conn)
        if args.json:
            print(json.dumps({"groups": groups, "count": len(groups)}, ensure_ascii=False, indent=2))
        else:
            print(f"dedupe: {len(groups)} duplicate group(s)")
            for group, keys in sorted(groups.items()):
                print(f"  {group}: {', '.join(keys)}")
        return 0
    finally:
        conn.close()


def cmd_digest(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        since = datetime.now(timezone.utc) - timedelta(days=args.days)
        new_rows = [r for r in conn.execute("SELECT * FROM papers ORDER BY added_at DESC")
                    if parse_dt(r["added_at"]) >= since]
        events = [r for r in conn.execute("SELECT * FROM events ORDER BY at DESC")
                  if parse_dt(r["at"]) >= since][:30]
        inbox = conn.execute("SELECT * FROM papers WHERE status='inbox' ORDER BY added_at").fetchall()
        lines = [f"# Literature digest · last {args.days} days", "",
                 f"- vault: `{vault}`",
                 f"- new papers: {len(new_rows)}",
                 f"- events: {len(events)}",
                 f"- inbox backlog: {len(inbox)}", ""]
        lines.append("## New papers")
        if new_rows:
            for r in new_rows:
                lines.append(f"- `{r['citekey']}` ({r['year'] or 'n.d.'}) {r['title']} — {r['status']}")
        else:
            lines.append("- (none)")
        lines.append("\n## Recent events")
        if events:
            for e in events:
                lines.append(f"- {e['at'][:10]} `{e['citekey']}` {e['kind']}: {e['detail']}")
        else:
            lines.append("- (none)")
        lines.append("\n## Inbox queue (oldest first)")
        if inbox:
            for r in inbox[:20]:
                lines.append(f"- `{r['citekey']}` ({r['added_at'][:10]}) {r['title'][:100]}")
            if len(inbox) > 20:
                lines.append(f"- ... {len(inbox) - 20} more")
        else:
            lines.append("- (empty)")
        content = "\n".join(lines) + "\n"
        if args.out:
            out = Path(args.out)
            if not out.is_absolute():
                out = vault / out
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(content, encoding="utf-8", newline="\n")
            print(f"digest written to {out}")
        else:
            sys.stdout.write(content)
        return 0
    finally:
        conn.close()


def cmd_doctor(vault: Path, args) -> int:
    conn = connect(vault)
    try:
        problems = []
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            problems.append({"code": "db-integrity", "message": integrity})
        rows = conn.execute("SELECT citekey, note_path, status FROM papers").fetchall()
        known = set()
        for row in rows:
            known.add(row["note_path"])
            path = vault / row["note_path"]
            if not path.is_file():
                problems.append({"code": "missing-note-file", "key": row["citekey"],
                                 "message": f"missing {row['note_path']}"})
            elif row["status"] in {"read", "synthesized"} and len(
                    path.read_text(encoding="utf-8", errors="replace").strip()) < 200:
                problems.append({"code": "empty-note", "key": row["citekey"],
                                 "message": "read/synthesized with a near-empty note"})
        papers_dir = vault / NOTE_REL
        if papers_dir.is_dir():
            for path in sorted(papers_dir.glob("*.md")):
                rel = path.relative_to(vault).as_posix()
                if rel not in known:
                    problems.append({"code": "orphan-note", "key": path.stem,
                                     "message": f"{rel} has no DB record"})
        if args.json:
            print(json.dumps({"problems": problems, "count": len(problems)}, ensure_ascii=False, indent=2))
        else:
            print(f"doctor: {len(problems)} problem(s)")
            for p in problems:
                print(f"  [{p['code']}] {p.get('key', '')}: {p['message']}")
        return 1 if problems else 0
    finally:
        conn.close()


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    def vault_arg(p):
        p.add_argument("vault", nargs="?", default=None,
                       help="vault directory (default: $LIT_VAULT)")

    p = sub.add_parser("init", help="create a new vault")
    vault_arg(p)
    p.set_defaults(func=lambda a: cmd_init(vault_path(a.vault)))

    p = sub.add_parser("add", help="add one paper")
    vault_arg(p)
    p.add_argument("--bibtex", help="BibTeX file with exactly one entry")
    p.add_argument("--title")
    p.add_argument("--authors", help="semicolon or 'and' separated")
    p.add_argument("--year", type=int)
    p.add_argument("--venue")
    p.add_argument("--doi")
    p.add_argument("--url")
    p.add_argument("--abstract")
    p.add_argument("--tags")
    p.add_argument("--key")
    p.set_defaults(func=lambda a: cmd_add(vault_path(a.vault), a))

    p = sub.add_parser("import-bib", help="import all entries from a .bib file")
    vault_arg(p)
    p.add_argument("bibfile")
    p.set_defaults(func=lambda a: cmd_import_bib(vault_path(a.vault), a))

    p = sub.add_parser("list", help="list papers")
    vault_arg(p)
    p.add_argument("--status", choices=STATUSES)
    p.add_argument("--tag")
    p.add_argument("--year", type=int)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=lambda a: cmd_list(vault_path(a.vault), a))

    p = sub.add_parser("show", help="show one paper")
    vault_arg(p)
    p.add_argument("key")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=lambda a: cmd_show(vault_path(a.vault), a))

    p = sub.add_parser("search", help="full-text search over metadata and notes")
    vault_arg(p)
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=lambda a: cmd_search(vault_path(a.vault), a))

    p = sub.add_parser("note", help="print or create the note file")
    vault_arg(p)
    p.add_argument("key")
    p.add_argument("--print", action="store_true", dest="print")
    p.set_defaults(func=lambda a: cmd_note(vault_path(a.vault), a))

    p = sub.add_parser("reindex", help="sync note files into the search index")
    vault_arg(p)
    p.set_defaults(func=lambda a: cmd_reindex(vault_path(a.vault), a))

    p = sub.add_parser("status", help="change reading status")
    vault_arg(p)
    p.add_argument("key")
    p.add_argument("new_status", choices=STATUSES)
    p.set_defaults(func=lambda a: cmd_status(vault_path(a.vault), a))

    p = sub.add_parser("tag", help="add/remove tags")
    vault_arg(p)
    p.add_argument("key")
    p.add_argument("changes", nargs="+", help="+tag or -tag")
    p.set_defaults(func=lambda a: cmd_tag(vault_path(a.vault), a))

    p = sub.add_parser("cite", help="print BibTeX for keys")
    vault_arg(p)
    p.add_argument("keys", nargs="+")
    p.set_defaults(func=lambda a: cmd_cite(vault_path(a.vault), a))

    p = sub.add_parser("export", help="export a subset")
    vault_arg(p)
    p.add_argument("--format", choices=("bib", "md", "csv"), default="bib")
    p.add_argument("--status", choices=STATUSES)
    p.add_argument("--tag")
    p.add_argument("--year", type=int)
    p.add_argument("-o", "--out")
    p.set_defaults(func=lambda a: cmd_export(vault_path(a.vault), a))

    p = sub.add_parser("stats", help="vault statistics")
    vault_arg(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=lambda a: cmd_stats(vault_path(a.vault), a))

    p = sub.add_parser("lint", help="data-quality checks")
    vault_arg(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=lambda a: cmd_lint(vault_path(a.vault), a))

    p = sub.add_parser("dedupe", help="report duplicate groups")
    vault_arg(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=lambda a: cmd_dedupe(vault_path(a.vault), a))

    p = sub.add_parser("digest", help="markdown digest for the last N days")
    vault_arg(p)
    p.add_argument("--days", type=int, default=7)
    p.add_argument("-o", "--out")
    p.set_defaults(func=lambda a: cmd_digest(vault_path(a.vault), a))

    p = sub.add_parser("doctor", help="integrity and orphan checks")
    vault_arg(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=lambda a: cmd_doctor(vault_path(a.vault), a))

    return ap


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except VaultError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except sqlite3.Error as exc:
        print(f"sqlite error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
