#!/usr/bin/env python3
"""
sync_index.py — index.html から存在しないフォルダの論文カードを削除する

使用方法:
    python3 sync_index.py

動作:
    - index.html の paper-card を走査
    - href から arXiv ID を抽出し、対応ディレクトリの存在を確認
    - ディレクトリが存在しないカードを削除
    - 空になった date-group を削除
    - total-count と date-count を更新
    - index.html を上書き保存
"""

import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
INDEX_PATH = BASE_DIR / "index.html"


def main():
    html = INDEX_PATH.read_text(encoding="utf-8")

    # --- 1. paper-card を抽出して存在チェック ---
    # <a class="paper-card" href="ARXIV_ID/...html" ...>...</a>
    card_pattern = re.compile(
        r'(<a\s+class="paper-card"[^>]+href="([^"/]+)/[^"]*"[^>]*>.*?</a>)',
        re.DOTALL,
    )

    removed = []
    def remove_missing(m):
        full_tag, arxiv_id = m.group(1), m.group(2)
        paper_dir = BASE_DIR / arxiv_id
        if not paper_dir.is_dir():
            removed.append(arxiv_id)
            return ""          # カードを削除
        return full_tag        # 存在するなら残す

    html = card_pattern.sub(remove_missing, html)

    if not removed:
        print("削除対象の論文カードはありませんでした。")
        return

    print(f"削除: {', '.join(removed)}")

    # --- 2. 空になった paper-cards div を削除 ---
    # <div class="paper-cards">\s*</div> を除去
    html = re.sub(r'<div class="paper-cards">\s*</div>\s*', "", html)

    # --- 3. 空になった date-group を削除 ---
    # paper-cards が消えて中身が header だけになった date-group を除去
    def remove_empty_group(m):
        content = m.group(0)
        if '<a class="paper-card"' in content:
            return content
        return ""

    html = re.sub(
        r'<div class="date-group"[^>]*>.*?</div>\s*(?=<div class="date-group"|</div>)',
        remove_empty_group,
        html,
        flags=re.DOTALL,
    )

    # --- 4. date-count を再計算 ---
    def recount_date(m):
        group_html = m.group(0)
        count = len(re.findall(r'class="paper-card"', group_html))
        ja = f"{count}本"
        en = f"{count} paper" + ("s" if count != 1 else "")
        updated = re.sub(
            r'(<span class="date-count"><span class="ja-only">)\d+本(</span><span class="en-only">)\d+ papers?(</span></span>)',
            rf'\g<1>{ja}\g<2>{en}\g<3>',
            group_html,
        )
        return updated

    html = re.sub(
        r'<div class="date-group"[^>]*>.*?</div>\s*(?=<div class="date-group"|<script|</div>)',
        recount_date,
        html,
        flags=re.DOTALL,
    )

    # --- 5. total-count を再計算 ---
    total = len(re.findall(r'class="paper-card"', html))
    html = re.sub(
        r'(<div class="site-stat-num" id="total-count">)\d+(</div>)',
        rf'\g<1>{total}\g<2>',
        html,
    )

    # --- 6. 保存 ---
    INDEX_PATH.write_text(html, encoding="utf-8")
    print(f"index.html を更新しました（残り {total} 本）")


if __name__ == "__main__":
    main()
