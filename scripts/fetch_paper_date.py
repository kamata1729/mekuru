#!/usr/bin/env python3
"""
arXiv 論文の投稿日を YYYY-MM-DD 形式で取得する

使い方:
  python3 fetch_paper_date.py ARXIV_ID

出力:
  YYYY-MM-DD (stdout)

終了コード:
  0: 成功
  1: 失敗
"""

import sys
import xml.etree.ElementTree as ET

try:
    import requests
except ImportError:
    print("pip3 install requests", file=sys.stderr)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 fetch_paper_date.py ARXIV_ID", file=sys.stderr)
        sys.exit(1)

    arxiv_id = sys.argv[1]

    try:
        r = requests.get(
            "https://export.arxiv.org/api/query",
            params={"id_list": arxiv_id},
            timeout=30,
        )
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"[ERROR] arXiv API 接続失敗: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        root = ET.fromstring(r.text)
    except ET.ParseError as e:
        print(f"[ERROR] パース失敗: {e}", file=sys.stderr)
        sys.exit(1)

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    pub = root.find(".//atom:published", ns)
    if pub is None or not pub.text:
        print(f"[ERROR] 投稿日が見つかりません: {arxiv_id}", file=sys.stderr)
        sys.exit(1)

    print(pub.text[:10])


if __name__ == "__main__":
    main()
