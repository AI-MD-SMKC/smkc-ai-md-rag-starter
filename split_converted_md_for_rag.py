#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
split_converted_md_for_rag.py

構造化 Markdown（.md）を `[P.xxx]` ページアンカー・見出し・Markdown 表の境界を
壊さずに RAG 投入用 JSONL チャンクへ分割する下流ユーティリティ（標準ライブラリのみ）。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PAGE_HEADING_RE = re.compile(r"^#{1,3}\s+\[(P\.\d+)\]\s*(.*)$")
HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$")


def parse_blocks(md_text: str) -> list[dict]:
    """Markdown を行ベースで段落・表・見出しブロックへ分解する。"""
    lines = md_text.splitlines()
    blocks: list[dict] = []
    cur_page = "P.000"
    cur_section = ""
    buf: list[str] = []
    in_table = False

    def flush() -> None:
        nonlocal buf
        text = "\n".join(buf).strip()
        if text:
            blocks.append({"page": cur_page, "section": cur_section, "text": text})
        buf = []

    for line in lines:
        m_page = PAGE_HEADING_RE.match(line.strip())
        if m_page:
            flush()
            in_table = False
            cur_page = m_page.group(1)
            cur_section = m_page.group(2).strip()
            buf.append(line)
            continue

        m_head = HEADING_RE.match(line.strip())
        if m_head and not in_table:
            flush()
            if not cur_section:
                cur_section = m_head.group(2).strip()
            buf.append(line)
            continue

        is_table_line = line.strip().startswith("|") and "|" in line.strip()[1:]
        if is_table_line:
            if not in_table and buf:
                flush()
            in_table = True
            buf.append(line)
            continue
        elif in_table:
            flush()
            in_table = False

        if not line.strip():
            flush()
        else:
            buf.append(line)

    flush()
    return blocks


def chunk_blocks(blocks: list[dict], max_chars: int = 800) -> list[dict]:
    """同一ページ・同一セクション内で表や段落を分断せずにチャンク化する。"""
    chunks: list[dict] = []
    cur_page = ""
    cur_section = ""
    cur_parts: list[str] = []
    cur_len = 0

    def emit() -> None:
        nonlocal cur_parts, cur_len
        if not cur_parts:
            return
        chunks.append(
            {
                "chunk_id": len(chunks) + 1,
                "page": cur_page,
                "section": cur_section,
                "text": "\n\n".join(cur_parts),
            }
        )
        cur_parts = []
        cur_len = 0

    for blk in blocks:
        b_len = len(blk["text"])
        same_scope = (blk["page"] == cur_page and blk["section"] == cur_section)
        if cur_parts and (not same_scope or cur_len + b_len + 2 > max_chars):
            emit()
        cur_page = blk["page"]
        cur_section = blk["section"]
        cur_parts.append(blk["text"])
        cur_len += b_len + 2

    emit()
    return chunks


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Split citation-tagged Markdown (.md) into RAG-ready JSONL chunks without breaking tables."
    )
    parser.add_argument("input_md", type=Path, help="Input Markdown file path")
    parser.add_argument("--max-chars", type=int, default=800, help="Target max characters per chunk (default: 800)")
    parser.add_argument("--out", type=Path, default=None, help="Output JSONL file path (default: stdout)")
    args = parser.parse_args()

    md_text = args.input_md.read_text(encoding="utf-8")
    blocks = parse_blocks(md_text)
    chunks = chunk_blocks(blocks, max_chars=args.max_chars)

    lines = [json.dumps(c, ensure_ascii=False) for c in chunks]
    output_text = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(output_text, encoding="utf-8")
        print(f"Wrote {len(chunks)} chunks to {args.out}")
    else:
        print(output_text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
