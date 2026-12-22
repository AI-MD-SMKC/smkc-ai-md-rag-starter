# 📄 smkc-ai-md-rag-starter

**🇯🇵 日本語** ｜ [🌐 English README](README.en.md)

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](split_converted_md_for_rag.py)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20(標準ライブラリのみ)-2EA44F)](split_converted_md_for_rag.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B)](LICENSE)
[![Zenn Article](https://img.shields.io/badge/Zenn-技術解説記事を読む-3EA8FF?logo=zenn&logoColor=white)](https://zenn.dev/smkc/articles/74f4edae94f29d)

業務マニュアルやスキャンPDFをそのままRAGやNotebookLMに入れたとき、**「表の数字が隣の行とズレる」「何ページに書いてあるかAIが答えられない」** という事故を防ぐための Python スターターキットです。

`[P.xxx]` ページアンカー付きの構造化 Markdown（`.md`）を入力とし、**パイプ表（`| ... |`）や章見出しの境界を一切壊さずに** 検索用 JSONL チャンクへ分割します（`pip install` 不要・標準ライブラリのみで動作）。

---

## 🧭 全体フロー（PDF前処理 〜 RAG・NotebookLM投入）

```mermaid
flowchart LR
  A["📄 業務PDF・スキャン資料 (縦書き・2段組・結合表)"] --> B["⚙️ Markdown構造化前処理 ([P.xxx] 付与・表復元・ルビ除去)"]
  B --> C["📝 構造化 Markdown (.md)"]
  C --> D["✂️ split_converted_md_for_rag.py (本リポジトリ)"]
  D --> E["📦 chunks.jsonl (RAG / ベクトルDB投入)"]
  C --> F["🧠 NotebookLM / Obsidian (そのまま投入OK)"]
```

---

## ⚡ Before / After：なぜ「生PDF抽出＋文字数ぶつ切り」だと失敗するのか

一般的なPDFテキスト抽出＋固定文字数（例：500文字ごと）のチャンク分割と、本キットの構造化チャンク分割の違いです。

| 比較項目 | ❌ 生PDF抽出 ＋ 固定文字数スライス | ✅ 構造化 `.md` ＋ 本キット（ブロック分割） |
| :--- | :--- | :--- |
| **表（テーブル）の扱い** | 表の3行目で文字数上限に達して切断され、後半の行から「何の列の数字か（ヘッダー）」が消滅する | パイプ表（`\| ... \|`）全体を **1ブロックとして保護** し、列見出しと数値をセットで保持する |
| **出典ページの追跡** | 分割後のチャンクからページ番号が抜け落ち、ハルシネーション（別ページの数値混同）が起きる | `## [P.002] 見出し` から自動で `"page": "P.002"` と `"section"` を全チャンクに付与する |
| **縦書き・2段組・ルビ** | 左右の段が1行に混線し、ふりがな（`生せい産さん`）で検索キーワードが不一致になる | 読み順復元・ルビ除去済みの `.md` を章・ページ境界ごとにクリーンに切り出す |
| **追加ライブラリ** | 重い外部パッケージのバージョン依存で環境構築が詰まりやすい | **外部依存ゼロ**（Python 3.9以上の標準ライブラリのみで単一ファイル実行） |

### 出力データの違い（イメージ）

<table>
<tr>
<th width="50%">❌ 固定文字数でぶつ切りになったチャンク</th>
<th width="50%">✅ 本キットが出力する JSONL チャンク</th>
</tr>
<tr>
<td>

```text
...前ページの末尾文章。2026年 現場品質
管理マニュアル - 2 - Aライン（精密加工）
日次処理数 34件/日 48件/日 141.2%
（※どの列が実績・目標か、何ページか不明）
```

</td>
<td>

```json
{
  "chunk_id": 3,
  "page": "P.002",
  "section": "第2章 ライン別 KPI・目標推移（複合表サンプル）",
  "text": "## [P.002] 第2章 ...\n\n| 生産ライン | 検査区分 | 2025年 実績 | 2026年 目標 |..."
}
```

</td>
</tr>
</table>

---

## 🚀 30秒で試せるクイックスタート

リポジトリには、縦書き規程・2段組み・結合セル表からの変換を想定した100%自社作成サンプル（[`examples/smkc_sample_manual.md`](examples/smkc_sample_manual.md)）を同梱しています。

### 1. コマンド実行

```bash
python split_converted_md_for_rag.py examples/smkc_sample_manual.md --max-chars 600 --out chunks.jsonl
```

### 2. 生成される `chunks.jsonl`（実出力抜粋）

```json
{"chunk_id": 2, "page": "P.001", "section": "第1章 現場の生産性と品質検査の基本方針", "text": "## [P.001] 第1章 現場の生産性と品質検査の基本方針\n\n製造ラインにおける不良発生率を最小化するため..."}
{"chunk_id": 3, "page": "P.002", "section": "第2章 ライン別 KPI・目標推移（複合表サンプル）", "text": "## [P.002] 第2章 ライン別 KPI・目標推移（複合表サンプル）\n\n...\n\n| 生産ライン | 検査区分 | 2025年 実績 | 2026年 目標 | 前年比 | 備考 |\n| :--- | :--- | ---: | ---: | ---: | :--- |\n| Aライン（精密加工） | 日次処理数 | 34件/日 | 48件/日 | **141.2%** | 自動搬送導入 |..."}
{"chunk_id": 4, "page": "P.003", "section": "第3章 異常検知時のエスカレーション手順", "text": "## [P.003] 第3章 異常検知時のエスカレーション手順\n\n1. ライン停止基準（連続3ロットで許容差超過）に該当した場合..."}
```

> [!TIP]
> `--max-chars 600` を超える大きな Markdown 表が登場した場合でも、本スクリプトは**表の途中で無理に切断せず、1つの完結した表チャンクとして出力**します。

### コマンド引数一覧

| 引数 | 既定値 | 説明 |
| :--- | :--- | :--- |
| `input_md` | （必須） | 入力する構造化 Markdown ファイルのパス |
| `--max-chars` | `800` | 1チャンクあたりの目安最大文字数（同一ページ・同一章内で段落を結合） |
| `--out` | 標準出力 | 保存先 `.jsonl` ファイルパス（省略時はコンソールへそのまま出力） |

---

## 🛠️ 関連無料ツール・技術資料

手元のPDFの前処理や変換品質の確認には、以下のブラウザツール・技術記事もあわせて活用できます。

| やりたいこと | リンク | 概要 |
| :--- | :--- | :--- |
| **手持ちPDFのテキスト構造を即診断したい** | [🔍 PDF無料診断チェッカー](https://smkc.jp/ai-md/check/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter) | **サーバー送信0バイト**（ブラウザ内完結）で文字埋め込み／スキャン画像比率を判定 |
| **縦書き・段組・複合表の変換見本を見たい** | [📄 変換サンプルプレビュー](https://smkc.jp/ai-md/sample.html?utm_source=github&utm_medium=referral&utm_campaign=rag_starter) | 業務文書を構造化 `.md` ＋ HTML表へ変換した実物サンプルを公開 |
| **自分のPDFで構造化 `.md` を試したい** | [✨ 先頭5ページ無料お試し](https://smkc.jp/ai-md/?utm_source=github&utm_medium=referral&utm_campaign=rag_starter) | アカウント登録不要・アップロード資料のAI学習利用ゼロ |
| **RAGでPDFが崩れる原因を詳しく知りたい** | [📘 Zenn 技術解説記事](https://zenn.dev/smkc/articles/74f4edae94f29d) | スキャンPDFでAIが嘘をつく4つの崩壊パターンと前処理設計の解説 |

---

## 📁 ファイル構成

```text
smkc-ai-md-rag-starter/
├── split_converted_md_for_rag.py   # チャンク分割CLI本体（標準ライブラリのみ）
├── examples/
│   └── smkc_sample_manual.md       # 動作確認用の架空業務マニュアル（[P.001]〜[P.003]）
├── articles/                       # Zenn 連携技術記事アーカイブ
├── README.md                       # 日本語ドキュメント（本ページ）
├── README.en.md                    # 英語ドキュメント（English Documentation）
└── LICENSE                         # MIT License
```

> [!IMPORTANT]
> **権利・機密データの取り扱いについて**  
> PDFや各種ドキュメントのデータ化・RAG投入は、必ずご自身または自社に正当な権利・利用許諾がある資料（社内マニュアル・自社作成資料・権利処理済み文書等）を対象としてください。

## 📜 ライセンス

[MIT License](LICENSE) © SMK Craftworks
