# smkc-ai-md-rag-starter

`[P.xxx]` ページアンカーと Markdown 表を壊さずに、構造化 Markdown（`.md`）を RAG / NotebookLM / Obsidian 向けの検索チャンク（JSONL）へ分割する軽量 Python スターターキットです（標準ライブラリのみ・外部依存ゼロ）。

A zero-dependency Python starter utility that splits structured Markdown (`.md`) files containing `[P.xxx]` page anchors and tables into citation-preserving JSONL chunks for RAG, NotebookLM, and Obsidian workflows.

---

## 特徴 / Features

- **ページ出典 `[P.xxx]` を自動抽出**：各チャンクに `page`（例: `P.001`）と `section`（見出し）メタデータを付与し、LLM 回答の根拠ページを正確に追跡できます。
- **Markdown 表の途中分断を防止**：パイプ表（`| ... |`）の途中でチャンクが切れないよう、表ブロックを 1 塊として扱います。
- **100% 自社作成サンプル同梱**：`examples/smkc_sample_manual.md`（縦書き・2段組み・結合セル表を想定した架空業務マニュアルの変換サンプル）ですぐ動作確認できます。

---

## クイックスタート / Quick Start

```bash
python split_converted_md_for_rag.py examples/smkc_sample_manual.md --max-chars 600 --out chunks.jsonl
```

出力例（`chunks.jsonl`）:

```json
{"chunk_id": 1, "page": "P.001", "section": "第1章 現場の生産性と品質検査の基本方針", "text": "..."}
{"chunk_id": 2, "page": "P.002", "section": "第2章 ライン別 KPI・目標推移（複合表サンプル）", "text": "..."}
```

---

## サンプル出力プレビュー / Live Conversion Sample & Free Tools

- **変換サンプルプレビュー / Sample Output (`.md` + HTML Tables)**:
  https://smkc.jp/ai-md/sample.html?utm_source=github&utm_medium=referral&utm_campaign=rag_starter
- **PDF無料診断チェッカー（送信0バイト） / Zero-Upload Browser PDF Checker**:
  - 日本語: https://smkc.jp/ai-md/check/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter
  - English: https://smkc.jp/en/ai-md/check/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter
- **先頭 5 ページ無料お試し（登録不要・AI 学習ゼロ） / Free 5-Page Trial (No Signup, Zero AI Training)**:
  - 日本語: https://smkc.jp/ai-md/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter
  - English: https://smkc.jp/en/ai-md/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter
  - RAG Preprocessing Guide (EN): https://smkc.jp/en/ai-md/guides/pdf-to-markdown-for-rag/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter

> **Copyright & Privacy Notice**: Use this toolkit and conversion workflows only with documents you own or are authorized to process.

## License

MIT License
