---
title: "Macから届いたZIPの「ガ→カ゛」濁点ズレと文字化けが解凍し直しても直らない理由と一括修復Python"
emoji: "🗂️"
type: "tech"
topics: ["python", "windows", "mac", "unicode", "powershell"]
published: true
---

取引先のMac環境から届いた入稿素材ZIPをWindowsで展開したら、ファイル名が `繧ｵ繝ｳ繝励Ν` に化けた。慌てて7-Zipで展開し直すと文字化けは消えたのに、今度はエクスプローラーの検索窓に `ガイドライン` と打っても、目の前にある `ガイドライン.pdf` が1件もヒットしない――。

デザインデータやEC商品画像の受け渡し現場で頻繁に起きるこのトラブルは、解凍ソフトを変えるだけでは半分しか直りません。「ZIPヘッダーの文字コード誤認」と「macOS特有のUnicode正規化形式（NFD）」という、まったく別の2層で同時に起きているためです。

外部パッケージを一切使わず、Python標準ライブラリだけで「文字化けZIPの直接展開」と「展開済みフォルダの濁点結合リネーム」の両方を安全に処理する方法を整理します。

## 解凍ソフトを変えても「検索できないファイル」が残る理由

Mac由来のZIPをWindowsで開いたときに起きる現象を分解すると、原因は次の2段階に分かれます。

### 1. ZIP仕様のBit 11（UTF-8フラグ）欠落と `cp437` / `cp932` 誤読

ZIPフォーマット仕様（APPNOTE）では、各ファイルヘッダーの汎用ビットフラグ11ビット目（`0x800`）が立っているときだけ「ファイル名はUTF-8である」と保証されます。

ところが、macOSの一部アーカイバや古いCLIツールが生成したZIPは、ファイル名自体はUTF-8バイト列なのに `0x800` フラグが `0` のまま格納されていることがあります。

- **Windowsのレガシー展開処理**: フラグがないバイト列を日本語Windows既定の `CP932`（Shift_JIS）として解釈するため、UTF-8の `サンプル` が `繧ｵ繝ｳ繝励Ν` に化ける
- **Pythonの標準 `zipfile` モジュール**: `info.flag_bits & 0x800` が偽のとき、ZIP仕様の初期既定である **`cp437`（米国DOSコードページ）** で機械的にデコードするため、`ZipInfo.filename` をそのまま使うと `πé╡πâ│πâùπâ«` のような別種の文字化けになる

Pythonで元の生バイト列を取り戻すには、`flag_bits & 0x800` が立っていないときに一度 `info.filename.encode("cp437")` でバイト列へ逆変換し、`utf-8` → `cp932` の順でデコードを試す処理が要ります。

### 2. macOSのファイルシステムが持つNFD（正準分解）

7-Zipや最新の展開ツールでUTF-8として正しく読めても、第2の罠が残ります。macOS（APFS / HFS+）上で作られた日本語ファイル名は、濁点や半濁点が分離した **NFD（Normalization Form Canonical Decomposition）** 相当の形式で保持されている点です。

| 形式 | 見た目 | 内部コードポイント | `len()` の文字数 |
| :--- | :--- | :--- | :--- |
| Windows標準（**NFC**） | `ガ` | `U+30AC` | `1` |
| Mac由来（**NFD**） | `ガ` | `U+30AB`（カ）+ `U+3099`（結合濁点） | `2` |

フォントによっては画面上で `ガ` に重なって見えるため目視では気づきにくいのですが、内部的には別文字列（`"ガ" == "カ\u3099"` は `False`）です。その結果、以下の実害が後から表面化します。

- Windowsエクスプローラー検索や社内NAS検索でヒットしない
- Excelのファイル名一覧照合（`VLOOKUP` / `XLOOKUP`）やPythonスクリプトの文字列一致がすべて不一致になる
- WebサーバーやS3へそのままアップロードすると、URLエンコード後に `%E3%82%AB%E3%82%99...` となりリンク切れやフォント崩れを招く

したがって、ファイル名をデコードした直後に `unicodedata.normalize("NFC", name)` を通し、1文字の合成済み形式（NFC）へ揃える必要があります。

## 標準ライブラリ完結：文字化け復元＋NFC正規化＋ゴミ除外スクリプト

以下のスクリプト（`fix_mac_zip.py`）は、`pip install` 不要で2つのモードを提供します。

1. **ZIPからの直接クリーン展開（`zip` サブコマンド）**: UTF-8フラグ欠落・CP932混在を自動判別してNFC正規化し、`__MACOSX/` や `._*`（AppleDoubleリソースフォーク）、`.DS_Store` を除外したうえで、Zip Slip（`../` パストラバーサル）を検証して展開します。
2. **展開済みフォルダの一括NFCリネーム（`folder` サブコマンド）**: すでに解凍して共有フォルダに置かれたNFDファイル・フォルダを検出します（既定は変更しないドライラン、`--apply` 指定時のみリネーム実行）。

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mac由来ZIPの文字化け復元・NFD濁点結合（NFC正規化）・不要メタ除外ツール"""

from __future__ import annotations

import argparse
import os
import shutil
import unicodedata
import zipfile
from pathlib import Path

SKIP_PREFIXES = ("__MACOSX/",)
SKIP_NAMES = {".DS_Store", "Thumbs.db"}


def decode_zip_filename(info: zipfile.ZipInfo) -> str:
    """ZIPヘッダーのBit 11欠落を考慮してファイル名を復元し、NFCへ正規化する。"""
    if info.flag_bits & 0x800:
        name = info.filename
    else:
        raw = info.filename.encode("cp437")
        for enc in ("utf-8", "cp932"):
            try:
                name = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            name = raw.decode("utf-8", errors="replace")
    return unicodedata.normalize("NFC", name)


def safe_extract_mac_zip(zip_path: Path, dest_dir: Path) -> list[Path]:
    """Mac由来ZIPを文字化け修復・NFC化・不要メタ除外のうえ安全に展開する。"""
    dest_root = dest_dir.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            clean_rel = decode_zip_filename(info).replace("\\", "/")
            parts = Path(clean_rel).parts
            if (
                clean_rel.startswith(SKIP_PREFIXES)
                or any(p.startswith("._") for p in parts)
                or Path(clean_rel).name in SKIP_NAMES
            ):
                continue

            target = (dest_root / clean_rel).resolve()
            if dest_root != target and dest_root not in target.parents:
                raise ValueError(f"不正な展開先パスを遮断しました: {clean_rel!r}")

            if info.is_dir() or clean_rel.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
                continue

            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(target)

    return extracted


def normalize_folder_nfc(root_dir: Path, apply: bool = False) -> list[tuple[Path, Path]]:
    """展開済みフォルダ内のNFDファイル名・フォルダ名をボトムアップでNFCへ修復する。"""
    changes: list[tuple[Path, Path]] = []
    for dirpath, dirnames, filenames in os.walk(root_dir, topdown=False):
        base = Path(dirpath)
        for name in list(filenames) + list(dirnames):
            nfc_name = unicodedata.normalize("NFC", name)
            if name == nfc_name:
                continue
            src = base / name
            dst = base / nfc_name
            if dst.exists():
                print(f"[SKIP] 同名のNFCエントリが既に存在するためスキップ: {dst}")
                continue
            if apply:
                src.rename(dst)
            changes.append((src, dst))
    return changes


def main() -> int:
    parser = argparse.ArgumentParser(description="Mac ZIP mojibake & NFD fixer")
    sub = parser.add_subparsers(dest="mode", required=True)

    p_zip = sub.add_parser("zip", help="ZIPを文字化け修復＋NFC正規化して展開")
    p_zip.add_argument("zip_file", type=Path)
    p_zip.add_argument("-o", "--out", type=Path, required=True)

    p_dir = sub.add_parser("folder", help="展開済みフォルダのNFD名をNFCへ一括リネーム")
    p_dir.add_argument("target_dir", type=Path)
    p_dir.add_argument("--apply", action="store_true", help="実際にリネームを適用する")

    args = parser.parse_args()
    if args.mode == "zip":
        files = safe_extract_mac_zip(args.zip_file, args.out)
        print(f"展開完了: {len(files)} 件 -> {args.out}")
        return 0

    changes = normalize_folder_nfc(args.target_dir, apply=args.apply)
    tag = "APPLIED" if args.apply else "DRY-RUN"
    for src, dst in changes:
        print(f"[{tag}] {src.name} -> {dst.name}")
    print(f"対象件数: {len(changes)} 件（{'適用済み' if args.apply else '--apply で本番実行'}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

使い方は以下の通りです。

```powershell
# 1) 届いたZIPをそのままクリーン展開する場合
python fix_mac_zip.py zip .\client_assets.zip -o .\client_assets_clean

# 2) すでに展開済みのフォルダを検査（ドライラン）してから一括修正する場合
python fix_mac_zip.py folder .\shared_drive\2026_campaign
python fix_mac_zip.py folder .\shared_drive\2026_campaign --apply
```

## 展開済みフォルダを一括リネームするときの2つの実装注意点

上記の `normalize_folder_nfc()` には、実運用で事故を防ぐための細かい仕掛けが2つ入っています。

1つ目は **`os.walk(..., topdown=False)` の指定** です。既定の `topdown=True`（親から子の順）で走査しながら親フォルダ `バナー素材` を `バナー素材` にリネームしてしまうと、直後に続くサブフォルダ走査が旧パスを参照してしまい、配下のファイルを取りこぼします。`topdown=False` で深い階層（ファイル → 子フォルダ → 親フォルダ）の順に下から確定させれば、パス参照が途中で壊れません。

2つ目は **Windows NTFSにおける同名衝突チェック（`dst.exists()`）** です。WindowsのNTFSはファイル名の大文字・小文字は同一視しますが、UnicodeのNFC（`U+30AC`）とNFD（`U+30AB U+3099`）は別バイト列として同じフォルダ内に共存できてしまいます。GoogleドライブやDropbox経由でMac担当者とWindows担当者が同じフォルダを触っていると、NFC版とNFD版の2ファイルが並んでいるケースがあるため、無条件の `replace()` ではなく `dst.exists()` で上書き事故を止めるのが安全です。

## Pythonが入っていないPCで即座に判別するPowerShellワンライナー

「制作部門のWindows PCにPythonが入っておらず、まずどのファイルがNFDかだけ特定したい」という場面では、Windows標準のPowerShell（.NETの `String.Normalize`）だけで検出できます。

```powershell
Get-ChildItem -Recurse | Where-Object {
  -not $_.PSIsContainer -and ($_.Name -cne $_.Name.Normalize([Text.NormalizationForm]::FormC))
} | Select-Object FullName
```

`-ne` ではなく大文字・小文字・バイナリ差を厳密比較する `-cne` を使い、`FormC`（NFC）と一致しないファイルだけを抜き出しています。

社内の非エンジニア担当者向けにコマンド不要の手順や図解を共有したい場合は、[Mac由来ZIPの濁点分離（NFD）トラブル解決メモ](https://smkc.jp/tips/tip-01-mac-nfd-zip-fix/?utm_source=zenn&utm_medium=referral&utm_campaign=zenn_mac_nfd) や [Mac→Windows間のZIP文字化け対処チェックリスト](https://smkc.jp/tips/tip-08-mac-zip-filename-mojibake/?utm_source=zenn&utm_medium=referral&utm_campaign=zenn_mac_nfd) にも実務手順をまとめています。入稿パイプラインやバッチ処理の入り口に `unicodedata.normalize("NFC", ...)` を1行入れておくだけで、月末の「ファイルはあるのに検索で出ない」調査時間をゼロにできます。
