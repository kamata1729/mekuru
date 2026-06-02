#!/usr/bin/env python3
"""
build_index.py — meta.json を集約して papers.json を更新する

使用方法:
    python3 scripts/build_index.py

動作:
    - BASE_DIR/YYYY-MM-DD/ARXIV_ID/ 構造を走査
    - 各ディレクトリの meta.json を読み込む
    - date 降順でソートして papers.json に書き出す
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATE_RE = __import__('re').compile(r'^\d{4}-\d{2}-\d{2}$')
ARXIV_ID_RE = __import__('re').compile(r'^\d{4}\.\d+$')


def main():
    papers = []
    for date_dir in BASE_DIR.iterdir():
        if not date_dir.is_dir():
            continue
        if not DATE_RE.match(date_dir.name):
            continue
        for d in date_dir.iterdir():
            if not d.is_dir():
                continue
            if not ARXIV_ID_RE.match(d.name) and d.name != 'other':
                continue
            meta_path = d / "meta.json"
            if not meta_path.exists():
                print(f"  スキップ（meta.json なし）: {date_dir.name}/{d.name}")
                continue
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                papers.append(meta)
            except Exception as e:
                print(f"  エラー（{date_dir.name}/{d.name}/meta.json）: {e}")

    papers.sort(key=lambda p: p.get("date", ""), reverse=True)

    out_path = BASE_DIR / "papers.json"
    out_path.write_text(
        json.dumps(papers, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"完了: {len(papers)} 本（papers.json 更新）")


if __name__ == "__main__":
    main()
