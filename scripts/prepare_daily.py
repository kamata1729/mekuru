#!/usr/bin/env python3
"""
prepare_daily.py — daily処理の前処理スクリプト

論文IDリストの取得・ライセンス確認・（オプション）abstractの一括収集を行い、
結果を JSON ファイルに出力する。LLM推論が不要な前処理をまとめて実行する。

使い方:
  python3 prepare_daily.py YYYY-MM-DD [OPTIONS]

オプション:
  --category CATEGORY    カテゴリー（デフォルト: cs.CV）
  --with-abstract        abstract も取得する（--recommend モード用）
  --output PATH          出力 JSON パス（省略時: BASE_DIR/DATE/prepare_result.json）
  --base-dir PATH        ベースディレクトリ（デフォルト: /Users/Hiromichi.Kamata/arxiv_claude）

出力 JSON フォーマット:
  {
    "date": "YYYY-MM-DD",
    "category": "cs.CV",
    "total": N,
    "free_count": N,
    "restricted_count": N,
    "with_abstract": true/false,
    "papers": [
      {
        "arxiv_id": "...",
        "title": "...",
        "authors": "...",
        "license_url": "...",
        "license_type": "...",
        "license_status": "free|restricted",
        "license_display": "...",
        "abstract": "..."   // --with-abstract 時のみ（それ以外は空文字）
      },
      ...
    ]
  }

終了コード:
  0: 成功
  1: エラー
  2: 論文なし
"""

import sys
import re
import json
import time
import argparse
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("pip3 install requests", file=sys.stderr)
    sys.exit(1)


# ---- ライセンス定義（check_license.py と同期） --------------------------------

FREE_LICENSES = {
    'creativecommons.org/licenses/by/4':       'CC BY 4.0',
    'creativecommons.org/licenses/by-sa/4':    'CC BY-SA 4.0',
    'creativecommons.org/licenses/by-nc/4':    'CC BY-NC 4.0',
    'creativecommons.org/licenses/by-nc-sa/4': 'CC BY-NC-SA 4.0',
    'creativecommons.org/publicdomain/zero/':  'CC0 (Public Domain)',
    'creativecommons.org/licenses/by/':        'CC BY',
    'creativecommons.org/licenses/by-sa/':     'CC BY-SA',
    'creativecommons.org/licenses/by-nc/':     'CC BY-NC',
    'creativecommons.org/licenses/by-nc-sa/':  'CC BY-NC-SA',
}

RESTRICTED_LICENSES = {
    'arxiv.org/licenses/nonexclusive-distrib/': 'arXiv Non-Exclusive',
    'creativecommons.org/licenses/by-nd/':       'CC BY-ND',
    'creativecommons.org/licenses/by-nc-nd/':    'CC BY-NC-ND',
}

LICENSE_DISPLAY = {
    'CC BY 4.0':           '本論文は CC BY 4.0 ライセンスのもとで公開されています（商用・改変・再配布可）。',
    'CC BY-SA 4.0':        '本論文は CC BY-SA 4.0 ライセンスのもとで公開されています（同一ライセンスでの再配布可）。',
    'CC BY-NC 4.0':        '本論文は CC BY-NC 4.0 ライセンスのもとで公開されています（非商用の再配布可）。',
    'CC BY-NC-SA 4.0':     '本論文は CC BY-NC-SA 4.0 ライセンスのもとで公開されています（非商用・同一ライセンスでの再配布可）。',
    'CC0 (Public Domain)': '本論文はパブリックドメイン（CC0）として公開されています。',
    'CC BY':               '本論文は CC BY ライセンスのもとで公開されています。',
    'CC BY-SA':            '本論文は CC BY-SA ライセンスのもとで公開されています。',
    'CC BY-NC':            '本論文は CC BY-NC ライセンスのもとで公開されています（非商用の再配布可）。',
    'CC BY-NC-SA':         '本論文は CC BY-NC-SA ライセンスのもとで公開されています。',
    'arXiv Non-Exclusive': '本論文は arXiv 非独占配布ライセンスのもとで公開されています。図の転載には著者の許諾が必要です。',
    'CC BY-ND':            '本論文は CC BY-ND ライセンスのもとで公開されています（改変物の配布不可）。',
    'CC BY-NC-ND':         '本論文は CC BY-NC-ND ライセンスのもとで公開されています（非商用・改変物の配布不可）。',
}

HEADERS = {'User-Agent': 'TansaArxivBot/1.0'}


# ---- 論文リスト取得（fetch_daily_papers.py と同じロジック） ------------------

def fetch_paper_list(category: str, date_str: str = "") -> list[dict]:
    """arXiv listing ページから全件取得。失敗時は API にフォールバック"""
    url = f"https://arxiv.org/list/{category}/recent?skip=0&show=2000"
    print(f"[fetch] {url}", file=sys.stderr)

    try:
        resp = requests.get(
            url, timeout=60,
            headers={"User-Agent": "Mozilla/5.0 (compatible; arXiv-fetcher/1.0)"}
        )
        resp.raise_for_status()
        papers = parse_listing_html(resp.text)
        if papers:
            return papers
        print("[WARN] listing から論文を取得できませんでした。API にフォールバック...", file=sys.stderr)
    except requests.RequestException as e:
        print(f"[WARN] listing 取得失敗: {e}。API にフォールバック...", file=sys.stderr)

    return fetch_from_api(category, date_str)


def fetch_from_api(category: str, date_str: str) -> list[dict]:
    """arXiv API フォールバック（日付指定）"""
    ARXIV_API = "https://export.arxiv.org/api/query"

    try:
        date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        print(f"[ERROR] 日付フォーマット不正: {date_str}", file=sys.stderr)
        return []

    date_from = date.strftime("%Y%m%d") + "000000"
    date_to   = date.strftime("%Y%m%d") + "235959"
    query = f"cat:{category} AND submittedDate:[{date_from} TO {date_to}]"
    params = {
        "search_query": query,
        "start":        0,
        "max_results":  500,
        "sortBy":       "submittedDate",
        "sortOrder":    "descending",
    }

    print(f"[fetch] arXiv API フォールバック: {category} / {date_str}", file=sys.stderr)

    try:
        resp = requests.get(ARXIV_API, params=params, timeout=60)
        if resp.status_code == 429:
            print("[WARN] arXiv API rate-limit (429)", file=sys.stderr)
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
        author_elems = entry.findall("atom:author", ns)
        authors = [
            a.find("atom:name", ns).text
            for a in author_elems
            if a.find("atom:name", ns) is not None
        ]
        title = (title_elem.text or "").strip().replace("\n", " ") if title_elem is not None else ""
        authors_str = ", ".join(authors[:3])
        if len(authors) > 3:
            authors_str += " et al."
        results.append({"arxiv_id": arxiv_id, "title": title, "authors": authors_str})

    print(f"  API 取得: {len(results)} 本", file=sys.stderr)
    return results


def parse_listing_html(html: str) -> list[dict]:
    """arXiv listing HTML から論文情報を抽出"""
    id_matches = re.findall(r'href="/abs/([\d]{4}\.[\d]+)"', html)
    seen = set()
    unique_ids = []
    for arxiv_id in id_matches:
        if arxiv_id not in seen:
            seen.add(arxiv_id)
            unique_ids.append(arxiv_id)

    dd_blocks = re.split(r'<dt>', html)
    titles = []
    authors_list = []

    for block in dd_blocks[1:]:
        title = ""
        t_m = re.search(r'class="list-title[^"]*"[^>]*>(.*?)</div>', block, re.DOTALL)
        if t_m:
            raw = t_m.group(1)
            raw = re.sub(r'<span[^>]*>Title:</span>', '', raw)
            raw = re.sub(r'Title:', '', raw)
            title = re.sub(r'<[^>]+>', '', raw).strip()
            title = re.sub(r'\s+', ' ', title)

        authors = []
        a_m = re.search(r'class="list-authors"[^>]*>(.*?)</div>', block, re.DOTALL)
        if a_m:
            raw_authors = a_m.group(1)
            authors = [
                re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', a)).strip()
                for a in re.split(r',\s*', raw_authors)
                if re.sub(r'<[^>]+>', '', a).strip()
            ]

        titles.append(title)
        authors_list.append(authors)

    results = []
    for i, arxiv_id in enumerate(unique_ids):
        title = titles[i] if i < len(titles) else ""
        authors_raw = authors_list[i] if i < len(authors_list) else []
        authors_str = ", ".join(authors_raw[:3])
        if len(authors_raw) > 3:
            authors_str += " et al."
        results.append({"arxiv_id": arxiv_id, "title": title, "authors": authors_str})

    return results


# ---- ライセンス＋abstract 取得 -----------------------------------------------

def fetch_license_and_abstract(arxiv_id: str, with_abstract: bool = False) -> dict:
    """arXiv abs ページからライセンスと（オプションで）abstract を一括取得"""
    url = f"https://arxiv.org/abs/{arxiv_id}"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as resp:
            html = resp.read().decode('utf-8', errors='replace')
    except Exception as e:
        print(f"  [WARN] {arxiv_id}: 取得エラー ({e})", file=sys.stderr)
        return {
            'license_url': '', 'license_type': 'Unknown', 'license_status': 'restricted',
            'license_display': 'ライセンス取得失敗。図の転載には著者許諾が必要です。',
            'abstract': '',
        }

    # ---- ライセンス判定 ----
    m = re.search(r'class="abs-license"[^>]*>.*?href="([^"]+)"', html, re.DOTALL)
    if not m:
        license_info = {
            'license_url': '', 'license_type': 'Unknown', 'license_status': 'restricted',
            'license_display': 'ライセンス情報が見つかりませんでした。図の転載には著者許諾が必要です。',
        }
    else:
        license_url = m.group(1)
        license_type = 'Unknown'
        license_status = 'restricted'

        for pattern, name in FREE_LICENSES.items():
            if pattern in license_url:
                license_type = name
                license_status = 'free'
                break

        if license_status == 'restricted':
            for pattern, name in RESTRICTED_LICENSES.items():
                if pattern in license_url:
                    license_type = name
                    break

        license_info = {
            'license_url': license_url,
            'license_type': license_type,
            'license_status': license_status,
            'license_display': LICENSE_DISPLAY.get(
                license_type, f'{license_type} — 転載には著者許諾が必要です。'
            ),
        }

    # ---- abstract 取得 ----
    abstract = ''
    if with_abstract:
        abs_m = re.search(
            r'<blockquote[^>]*class="abstract[^"]*"[^>]*>(.*?)</blockquote>',
            html, re.DOTALL
        )
        if abs_m:
            raw = abs_m.group(1)
            raw = re.sub(r'<span[^>]*>Abstract:</span>', '', raw)
            raw = re.sub(r'Abstract:', '', raw)
            abstract = re.sub(r'<[^>]+>', '', raw).strip()
            abstract = re.sub(r'\s+', ' ', abstract)

    return {**license_info, 'abstract': abstract}


# ---- メイン ------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description='daily処理の前処理スクリプト')
    parser.add_argument('date', help='対象日付 (YYYY-MM-DD)')
    parser.add_argument('--category', default='cs.CV', help='arXiv カテゴリー')
    parser.add_argument('--with-abstract', action='store_true',
                        help='abstract も取得する（--recommend モード用）')
    parser.add_argument('--output', help='出力 JSON パス')
    parser.add_argument('--base-dir', default='/Users/Hiromichi.Kamata/arxiv_claude',
                        help='ベースディレクトリ')
    args = parser.parse_args()

    base_dir = Path(args.base_dir)
    date_dir = base_dir / args.date
    output_path = Path(args.output) if args.output else date_dir / 'prepare_result.json'

    # 1. 論文リスト取得
    papers = fetch_paper_list(args.category, args.date)

    if not papers:
        print(f"NO_PAPERS: {args.date} の {args.category} 論文が見つかりませんでした",
              file=sys.stderr)
        sys.exit(2)

    print(f"[info] 取得: {len(papers)} 本", file=sys.stderr)

    # 2. 各論文のライセンス確認（+ abstract 取得）
    results = []
    free_count = 0
    restricted_count = 0

    for i, paper in enumerate(papers):
        arxiv_id = paper['arxiv_id']
        abstract_flag = "abstract付き" if args.with_abstract else "ライセンスのみ"
        print(f"[{i+1}/{len(papers)}] {arxiv_id}: {abstract_flag}...", file=sys.stderr)

        # ディレクトリ作成
        paper_dir = date_dir / arxiv_id
        paper_dir.mkdir(parents=True, exist_ok=True)

        info = fetch_license_and_abstract(arxiv_id, with_abstract=args.with_abstract)

        # license.json を保存（check_license.py 互換形式）
        license_json = {
            'url': info['license_url'],
            'type': info['license_type'],
            'status': info['license_status'],
            'display': info['license_display'],
        }
        with open(paper_dir / 'license.json', 'w', encoding='utf-8') as f:
            json.dump(license_json, f, ensure_ascii=False, indent=2)

        # paper_info.json を保存（タイトル・著者・abstract）
        paper_info_json = {
            'arxiv_id': arxiv_id,
            'title': paper['title'],
            'authors': paper['authors'],
            'abstract': info['abstract'],
        }
        with open(paper_dir / 'paper_info.json', 'w', encoding='utf-8') as f:
            json.dump(paper_info_json, f, ensure_ascii=False, indent=2)

        # abstract.txt を保存（abstract が取得できた場合のみ）
        if info['abstract']:
            with open(paper_dir / 'abstract.txt', 'w', encoding='utf-8') as f:
                f.write(info['abstract'])

        if info['license_status'] == 'free':
            free_count += 1
        else:
            restricted_count += 1

        results.append({**paper, **info})
        print(f"  -> {info['license_status']} ({info['license_type']})", file=sys.stderr)

        # レートリミット対策（最終論文以外）
        if i < len(papers) - 1:
            time.sleep(1.0)

    # 3. 結果を JSON に出力
    output_json = {
        'date': args.date,
        'category': args.category,
        'total': len(results),
        'free_count': free_count,
        'restricted_count': restricted_count,
        'with_abstract': args.with_abstract,
        'papers': results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_json, f, ensure_ascii=False, indent=2)

    print(f"\n[完了] {len(results)} 本 (free: {free_count}, restricted: {restricted_count})",
          file=sys.stderr)
    print(f"[出力] {output_path}", file=sys.stderr)

    # サマリーを stdout に出力
    print(f"PREPARE_RESULT: {output_path}")
    print(f"TOTAL: {len(results)}")
    print(f"FREE: {free_count}")
    print(f"RESTRICTED: {restricted_count}")


if __name__ == '__main__':
    main()
