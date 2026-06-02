#!/usr/bin/env python3
"""
arXiv の最新 cs.CV 論文リストを全件取得するスクリプト

使い方:
  python3 fetch_daily_papers.py YYYY-MM-DD [COUNT] [CATEGORY]

引数:
  YYYY-MM-DD  対象日付（ディレクトリ命名に使用）
  COUNT       取得本数（省略時: 0 = 全件）
  CATEGORY    arXiv カテゴリー（省略時: cs.CV）

出力 (stdout):
  arxiv_id<TAB>タイトル<TAB>著者  を1行1論文で出力

終了コード:
  0: 成功
  1: 引数エラー / 接続エラー
  2: 論文なし
"""

import sys
import re
from datetime import datetime

try:
    import requests
except ImportError:
    print("pip3 install requests", file=sys.stderr)
    sys.exit(1)


def fetch_from_listing(category: str, count: int = 0) -> list[dict]:
    """arXiv listing ページから論文を取得（全件 or count 件）"""
    show = 2000 if count == 0 else max(count, 50)
    url = f"https://arxiv.org/list/{category}/recent?skip=0&show={show}"

    print(f"[fetch] {url}", file=sys.stderr)

    try:
        resp = requests.get(
            url, timeout=60,
            headers={"User-Agent": "Mozilla/5.0 (compatible; arXiv-fetcher/1.0)"}
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"[ERROR] listing 取得失敗: {e}", file=sys.stderr)
        return []

    return parse_listing_html(resp.text, count)


def parse_listing_html(html: str, count: int = 0) -> list[dict]:
    """arXiv listing HTML から論文情報を抽出"""
    results = []

    # <dt> ブロックから arXiv ID を抽出
    # 形式: <a href="/abs/2603.19235" id="2603.19235">
    # または: [<a href="/abs/2603.19235">2603.19235</a>]
    id_matches = re.findall(r'href="/abs/([\d]{4}\.[\d]+)"', html)
    # 重複除去（順序保持）
    seen = set()
    unique_ids = []
    for arxiv_id in id_matches:
        if arxiv_id not in seen:
            seen.add(arxiv_id)
            unique_ids.append(arxiv_id)

    # <dd> ブロックからタイトル・著者を抽出
    dd_blocks = re.split(r'<dt>', html)
    # dd_blocks[0] はヘッダー部分、[1]以降が各論文エントリ

    titles = []
    authors_list = []

    for block in dd_blocks[1:]:
        # タイトル抽出: <div class="list-title ...">..Title: TITLE..</div>
        title = ""
        t_m = re.search(
            r'class="list-title[^"]*"[^>]*>(.*?)</div>',
            block, re.DOTALL
        )
        if t_m:
            raw = t_m.group(1)
            # "Title:" ラベルを除去、HTMLタグを除去
            raw = re.sub(r'<span[^>]*>Title:</span>', '', raw)
            raw = re.sub(r'Title:', '', raw)
            title = re.sub(r'<[^>]+>', '', raw).strip()
            title = re.sub(r'\s+', ' ', title)

        # 著者抽出: <div class="list-authors">著者1, 著者2, ...</div>
        authors = []
        a_m = re.search(
            r'class="list-authors"[^>]*>(.*?)</div>',
            block, re.DOTALL
        )
        if a_m:
            raw_authors = a_m.group(1)
            authors = [
                re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', a)).strip()
                for a in re.split(r',\s*', raw_authors)
                if re.sub(r'<[^>]+>', '', a).strip()
            ]

        titles.append(title)
        authors_list.append(authors)

    # ID とタイトル・著者を紐付け
    for i, arxiv_id in enumerate(unique_ids):
        title = titles[i] if i < len(titles) else ""
        authors = authors_list[i] if i < len(authors_list) else []
        results.append({
            "id": arxiv_id,
            "title": title,
            "authors": authors,
            "summary": "",
        })
        if count > 0 and len(results) >= count:
            break

    return results


def fetch_from_api(date_str: str, count: int, category: str) -> list[dict]:
    """arXiv API フォールバック（日付指定、rate-limit に注意）"""
    ARXIV_API = "https://export.arxiv.org/api/query"
    import xml.etree.ElementTree as ET

    try:
        date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        sys.exit(1)

    date_from = date.strftime("%Y%m%d") + "000000"
    date_to   = date.strftime("%Y%m%d") + "235959"
    query = f"cat:{category} AND submittedDate:[{date_from} TO {date_to}]"
    params = {
        "search_query": query,
        "start":        0,
        "max_results":  min(count if count > 0 else 500, 500),
        "sortBy":       "submittedDate",
        "sortOrder":    "descending",
    }

    print(f"[fetch] arXiv API フォールバック: {category} / {date_str}", file=sys.stderr)

    try:
        resp = requests.get(ARXIV_API, params=params, timeout=60)
        if resp.status_code == 429:
            print("[WARN] arXiv API rate-limit (429)。listing からの取得を推奨", file=sys.stderr)
            return []
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"[ERROR] arXiv API 接続失敗: {e}", file=sys.stderr)
        return []

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(resp.text)
    except ET.ParseError:
        return []

    results = []
    for entry in root.findall("atom:entry", ns):
        id_elem = entry.find("atom:id", ns)
        if id_elem is None:
            continue
        m = re.search(r"/abs/([\d.]+)", id_elem.text)
        if not m:
            continue
        arxiv_id = m.group(1)
        title_elem = entry.find("atom:title", ns)
        summary_elem = entry.find("atom:summary", ns)
        authors = [a.find("atom:name", ns).text
                   for a in entry.findall("atom:author", ns)
                   if a.find("atom:name", ns) is not None]
        title = (title_elem.text or "").strip().replace("\n", " ")
        summary = (summary_elem.text or "").strip().replace("\n", " ")
        results.append({"id": arxiv_id, "title": title, "authors": authors, "summary": summary})
        if count > 0 and len(results) >= count:
            break

    return results


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 fetch_daily_papers.py YYYY-MM-DD [COUNT] [CATEGORY]", file=sys.stderr)
        sys.exit(1)

    date_str = sys.argv[1]
    count    = int(sys.argv[2]) if len(sys.argv) > 2 else 0   # 0 = 全件
    category = sys.argv[3]      if len(sys.argv) > 3 else "cs.CV"

    # 1. listing ページから全件取得（推奨）
    papers = fetch_from_listing(category, count)

    # 2. 失敗時は API フォールバック
    if not papers:
        print("[WARN] listing 取得失敗。API にフォールバック...", file=sys.stderr)
        papers = fetch_from_api(date_str, count, category)

    if not papers:
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d")
            dow = date.strftime("%A")
            if dow in ("Saturday", "Sunday"):
                print(f"NO_PAPERS: {date_str} は{dow}（週末）のため arXiv への投稿はありません", file=sys.stderr)
            else:
                print(f"NO_PAPERS: {date_str} の {category} 論文が見つかりませんでした", file=sys.stderr)
        except ValueError:
            pass
        sys.exit(2)

    print(f"  取得: {len(papers)} 本", file=sys.stderr)

    for p in papers:
        authors_str = ", ".join(p["authors"][:3])
        if len(p["authors"]) > 3:
            authors_str += " et al."
        print(f"{p['id']}\t{p['title']}\t{authors_str}")


if __name__ == "__main__":
    main()
