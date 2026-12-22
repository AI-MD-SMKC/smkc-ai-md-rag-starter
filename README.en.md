# 📄 smkc-ai-md-rag-starter

[🇯🇵 日本語版 README](README.md) ｜ **🌐 English**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](split_converted_md_for_rag.py)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib%20Only)-2EA44F)](split_converted_md_for_rag.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B)](LICENSE)

When you feed scanned PDFs or multi-column manuals straight into a RAG pipeline or NotebookLM, two things routinely break: **table numbers shift across rows, and page citations vanish**.

`smkc-ai-md-rag-starter` is a lightweight, zero-dependency Python utility that splits `[P.xxx]` citation-tagged Markdown (`.md`) into clean JSONL chunks **without slicing through Markdown tables or losing page numbers**.

---

## 🧭 Architecture & Workflow

```mermaid
flowchart LR
  A["📄 Complex / Scanned PDFs (Multi-column, Merged Tables)"] --> B["⚙️ Structured MD Preprocessing ([P.xxx] Anchors & Clean Tables)"]
  B --> C["📝 Structured Markdown (.md)"]
  C --> D["✂️ split_converted_md_for_rag.py (This Repo)"]
  D --> E["📦 chunks.jsonl (Vector DB / RAG Ingestion)"]
  C --> F["🧠 NotebookLM / Obsidian (Ready as-is)"]
```

---

## ⚡ Before vs. After: Why Fixed-Length PDF Slicing Fails

| Dimension | ❌ Raw PDF Text + Fixed-Length Slicing | ✅ Structured `.md` + Block-Aware Chunking |
| :--- | :--- | :--- |
| **Markdown Tables** | Sliced mid-table when character limits hit; trailing rows lose their column headers | Preserves every pipe table (`\| ... \|`) as an **atomic block** with headers intact |
| **Page Citations** | Page boundaries disappear, causing cross-page number hallucinations | Automatically extracts `"page": "P.002"` and `"section"` metadata into every JSONL record |
| **Multi-Column & Noise** | Left/right columns interleave on the same line; running headers pollute embeddings | Clean reading order and section boundaries preserved per chunk |
| **Runtime Dependencies** | Heavy third-party dependency chains | **Zero external packages** — runs anywhere with Python 3.9+ standard library |

---

## 🚀 30-Second Quick Start

An original synthetic operations manual ([`examples/smkc_sample_manual.md`](examples/smkc_sample_manual.md)) is included so you can test immediately:

```bash
python split_converted_md_for_rag.py examples/smkc_sample_manual.md --max-chars 600 --out chunks.jsonl
```

Sample output (`chunks.jsonl`):

```json
{"chunk_id": 2, "page": "P.001", "section": "第1章 現場の生産性と品質検査の基本方針", "text": "## [P.001] ..."}
{"chunk_id": 3, "page": "P.002", "section": "第2章 ライン別 KPI・目標推移（複合表サンプル）", "text": "## [P.002] ...\n\n| 生産ライン | 検査区分 | 2025年 実績 | 2026年 目標 |..."}
```

### CLI Options

| Argument | Default | Description |
| :--- | :--- | :--- |
| `input_md` | *(Required)* | Path to the structured `.md` file |
| `--max-chars` | `800` | Target character budget per chunk (tables stay whole even if larger) |
| `--out` | `stdout` | Output `.jsonl` path |

---

## 🛠️ Free Browser Tools & Guides

| Need | Resource | Highlights |
| :--- | :--- | :--- |
| **Inspect a PDF locally before conversion** | [🔍 Zero-Upload Browser PDF Checker](https://smkc.jp/en/ai-md/check/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter) | Runs 100% client-side (0 bytes uploaded) to check text layer vs. scanned pages |
| **Inspect real structured `.md` output** | [📄 Live Conversion Sample](https://smkc.jp/ai-md/sample.html?utm_source=github&utm_medium=referral&utm_campaign=rag_starter) | Side-by-side layout & complex table conversion example |
| **Test your own PDF (first 5 pages free)** | [✨ Free 5-Page Trial](https://smkc.jp/en/ai-md/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter) | No account signup required; zero AI training on uploaded files |
| **Deep-dive preprocessing guide** | [📘 PDF-to-Markdown for RAG Guide](https://smkc.jp/en/ai-md/guides/pdf-to-markdown-for-rag/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter) | Practical benchmarks and failure modes for technical PDFs |

> [!IMPORTANT]
> **Copyright & Data Governance**: Use this toolkit and conversion workflows only with documents you own or are authorized to process.

## 📜 License

[MIT License](LICENSE) © SMK Craftworks
