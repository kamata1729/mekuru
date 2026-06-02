#!/usr/bin/env python3
"""
migrate_to_dated_folders.py — フラット構造を日付フォルダ構造に移行する

変更前: BASE_DIR/ARXIV_ID/
変更後: BASE_DIR/YYYY-MM-DD/ARXIV_ID/

動作:
  1. BASE_DIR 直下の ARXIV_ID フォルダを検出
  2. 各フォルダの meta.json から date を読む
  3. BASE_DIR/YYYY-MM-DD/ARXIV_ID/ に移動
  4. HTML 内の ../assets/ を ../../assets/ に書き換え

使い方:
  python3 scripts/migrate_to_dated_folders.py [--dry-run]
"""

import re
import sys
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
ARXIV_ID_RE = re.compile(r"^\d{4}\.\d+$")


def migrate(dry_run: bool = False):
    candidates = [
        d for d in BASE_DIR.iterdir()
        if d.is_dir() and ARXIV_ID_RE.match(d.name)
    ]

    if not candidates:
        print("移行対象のフォルダが見つかりませんでした。")
        return

    print(f"移行対象: {len(candidates)} 件{'（ドライラン）' if dry_run else ''}")

    errors = []
    for src in sorted(candidates):
        arxiv_id = src.name
        meta_path = src / "meta.json"

        if not meta_path.exists():
            print(f"  スキップ（meta.json なし）: {arxiv_id}")
            errors.append(arxiv_id)
            continue

        try:
            import json
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            date = meta.get("date", "")
        except Exception as e:
            print(f"  スキップ（meta.json 読み込みエラー）: {arxiv_id} — {e}")
            errors.append(arxiv_id)
            continue

        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            print(f"  スキップ（date フォーマット不正）: {arxiv_id} — date={date!r}")
            errors.append(arxiv_id)
            continue

        dst_dir = BASE_DIR / date
        dst = dst_dir / arxiv_id

        if dst.exists():
            print(f"  スキップ（移行先が既に存在）: {date}/{arxiv_id}")
            continue

        print(f"  {arxiv_id}  →  {date}/{arxiv_id}")

        if not dry_run:
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))

            # HTML 内のアセットパスを修正
            html_path = dst / f"{arxiv_id}.html"
            if html_path.exists():
                html = html_path.read_text(encoding="utf-8")
                html_new = html.replace("../assets/", "../../assets/")
                if html_new != html:
                    html_path.write_text(html_new, encoding="utf-8")
                    print(f"    → HTML パス修正済み")

    if errors:
        print(f"\n警告: {len(errors)} 件をスキップしました: {', '.join(errors)}")
    else:
        print("\n全件の移行が完了しました。")


if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv
    migrate(dry_run=dry_run)
