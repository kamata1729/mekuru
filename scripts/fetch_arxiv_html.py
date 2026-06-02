#!/usr/bin/env python3
"""
arXiv HTML 版から論文テキストと図画像を取得するスクリプト

優先度1: arXiv HTML (https://arxiv.org/html/{arxiv_id})
- 論文テキスト → paper_text.txt
- 図画像       → images/fig-01.jpg, fig-02.jpg, ...
- キャプション → images/captions.json
- ソース情報   → images/source.json

使い方:
  python3 fetch_arxiv_html.py <arxiv_id> <paper_dir>

終了コード:
  0: 成功
  1: HTML版が存在しない（PDF fallback へ）
  2: その他エラー
"""

import sys
import os
import json
import re
import argparse
from pathlib import Path
from urllib.parse import urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("pip3 install requests beautifulsoup4")
    sys.exit(2)

import subprocess
import tempfile

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
}
MIN_IMG_BYTES = 5_000   # 5KB 未満はアイコン等として除外


def fetch_html(arxiv_id):
    """arXiv HTML ページを取得。利用不可なら (None, None) を返す"""
    url = f"https://arxiv.org/html/{arxiv_id}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=40, allow_redirects=True)
    except requests.RequestException as e:
        print(f"  接続エラー: {e}")
        return None, None

    if resp.status_code != 200:
        print(f"  HTML版なし (HTTP {resp.status_code})")
        return None, None

    final_url = resp.url
    # PDF や abs ページにリダイレクトされた場合は HTML 版なし
    if re.search(r'/(pdf|abs)/', final_url):
        print(f"  HTML版なし (リダイレクト先: {final_url})")
        return None, None

    # 論文 HTML かどうか確認（latexml 特有のクラス or <article>）
    if not any(kw in resp.text for kw in ['ltx_document', '<article', 'ar5iv']):
        print(f"  HTML版なし (論文形式でない)")
        return None, None

    return resp.text, final_url


def download_image(img_url, out_path):
    """画像をダウンロードして保存。成功したら True"""
    try:
        resp = requests.get(img_url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        if len(resp.content) < MIN_IMG_BYTES:
            return False  # 小さすぎる（アイコン等）
        with open(out_path, 'wb') as f:
            f.write(resp.content)
        return True
    except Exception as e:
        print(f"    ダウンロード失敗: {img_url} → {e}")
        return False


def extract_figures(soup, base_url, images_dir):
    """
    <figure> 要素から図画像とキャプションを抽出・ダウンロードする。
    サブフィギュア（figure の中の figure）は親の一部として処理。
    Returns: list of dict {num, paper_fig_num, file, caption, url}
    """
    os.makedirs(images_dir, exist_ok=True)
    figures = []
    fig_count = 0
    seen_urls = set()

    for figure_elem in soup.find_all('figure'):
        # サブフィギュアはスキップ（親の figure で処理される）
        if figure_elem.find_parent('figure'):
            continue

        imgs = figure_elem.find_all('img')
        if not imgs:
            continue

        # キャプション取得
        caption_elem = figure_elem.find('figcaption')
        caption = caption_elem.get_text(' ', strip=True) if caption_elem else ''

        # 論文中の図番号（Figure 1, Fig. 2 など）
        num_match = re.search(r'[Ff]ig(?:ure)?\.?\s*(\d+)', caption)
        if not num_match:
            # id 属性からも試みる（例: id="S2.F3"）
            fig_id = figure_elem.get('id', '')
            num_match = re.search(r'\.F(\d+)', fig_id)
        paper_fig_num = num_match.group(1) if num_match else str(fig_count + 1)

        # 画像 URL を収集（srcset 対応・重複除去）
        img_urls = []
        for img in imgs:
            # srcset があれば最高解像度を選ぶ
            srcset = img.get('srcset', '')
            if srcset:
                candidates = [s.strip().split() for s in srcset.split(',')]
                best = sorted(candidates, key=lambda x: float(x[1].rstrip('wx')) if len(x) > 1 else 0)[-1]
                src = best[0]
            else:
                src = img.get('src', '')

            if not src or src.startswith('data:') or src.endswith('.svg'):
                continue

            # src が "{arxiv_id}v{n}/..." 形式の場合は /html/ から直接結合
            if re.match(r'\d{4}\.\d+v\d+/', src):
                img_url = urljoin('https://arxiv.org/html/', src)
            else:
                img_url = urljoin(base_url, src)
            if img_url not in seen_urls:
                img_urls.append(img_url)
                seen_urls.add(img_url)

        if not img_urls:
            continue

        # 1図につき複数サブ画像がある場合はすべてダウンロード
        downloaded = []
        for img_url in img_urls:
            ext = os.path.splitext(urlparse(img_url).path)[1].lower()
            if ext not in ('.jpg', '.jpeg', '.png', '.gif', '.webp'):
                ext = '.jpg'
            fig_count += 1
            out_fname = f"fig-{fig_count:02d}{ext}"
            out_path = os.path.join(images_dir, out_fname)
            if download_image(img_url, out_path):
                downloaded.append(out_fname)
                print(f"  [HTML] fig-{fig_count:02d}: Fig.{paper_fig_num} → {out_fname}")
            else:
                fig_count -= 1  # 失敗したので番号を戻す

        if downloaded:
            figures.append({
                'num': fig_count,
                'paper_fig_num': paper_fig_num,
                'files': downloaded,
                'caption': caption,
            })

    return figures


def extract_ltx_picture_figures(soup, arxiv_id, images_dir, fig_start):
    """
    <span class="ltx_picture"> 要素（overpic/tikzpicture 等）に含まれる図を
    arXiv e-print ソースから取得して JPEG に変換する。
    Returns: list of dict {num, paper_fig_num, files, caption}
    """
    ltx_figs = []
    spans = soup.find_all('span', class_='ltx_picture')
    if not spans:
        return ltx_figs

    # LaTeX コードから参照画像ファイル名を抽出
    file_refs = []
    for span in spans:
        ltx_code = span.get_text()
        m = re.search(
            r'\\(?:begin\{overpic\}|includegraphics)(?:\[.*?\])?\{([^}]+)\}',
            ltx_code
        )
        if m:
            ref_path = m.group(1)  # e.g. "images/teaser.pdf"
            file_refs.append((span, ref_path))

    if not file_refs:
        return ltx_figs

    print(f"  ltx_picture 図: {[r for _, r in file_refs]} → e-print ソースから取得中...")

    # e-print tarball をダウンロードして展開
    with tempfile.TemporaryDirectory() as tmpdir:
        tarball = os.path.join(tmpdir, 'source.tar.gz')
        try:
            resp = requests.get(
                f"https://arxiv.org/e-print/{arxiv_id}",
                headers=HEADERS, timeout=60, stream=True
            )
            resp.raise_for_status()
            with open(tarball, 'wb') as f:
                for chunk in resp.iter_content(65536):
                    f.write(chunk)
        except Exception as e:
            print(f"  e-print ダウンロード失敗: {e}")
            return ltx_figs

        # 展開
        src_dir = os.path.join(tmpdir, 'src')
        os.makedirs(src_dir)
        try:
            subprocess.run(['tar', 'xzf', tarball, '-C', src_dir],
                           capture_output=True, timeout=30)
        except Exception as e:
            print(f"  tarball 展開失敗: {e}")
            return ltx_figs

        # 各参照ファイルを JPEG に変換
        fig_count = fig_start
        for span, ref_path in file_refs:
            src_file = os.path.join(src_dir, ref_path)
            if not os.path.exists(src_file):
                # 拡張子なしで探す
                for ext in ('', '.pdf', '.png', '.jpg', '.eps'):
                    if os.path.exists(src_file + ext):
                        src_file = src_file + ext
                        break
                else:
                    print(f"  ファイル見つからず: {ref_path}")
                    continue

            out_fname = f"fig-{fig_count:02d}.jpg"
            out_path = os.path.join(images_dir, out_fname)

            # PDF → JPEG 変換
            converted = False
            if src_file.endswith('.pdf'):
                result = subprocess.run(
                    ['pdftoppm', '-jpeg', '-r', '200', '-singlefile',
                     src_file, out_path.replace('.jpg', '')],
                    capture_output=True, timeout=30
                )
                # pdftoppm は .jpg を付けずに保存する場合がある
                if not os.path.exists(out_path):
                    candidate = out_path.replace('.jpg', '') + '.jpg'
                    if os.path.exists(candidate):
                        os.rename(candidate, out_path)
                converted = os.path.exists(out_path)
            else:
                # PNG 等は magick で変換
                result = subprocess.run(
                    ['magick', src_file, '-quality', '92', out_path],
                    capture_output=True, timeout=30
                )
                converted = result.returncode == 0 and os.path.exists(out_path)

            if converted and os.path.getsize(out_path) > MIN_IMG_BYTES:
                # キャプションを figure 親から取得
                parent_fig = span.find_parent('figure')
                caption = ''
                if parent_fig:
                    cap_elem = parent_fig.find('figcaption')
                    if cap_elem:
                        caption = cap_elem.get_text(' ', strip=True)
                num_match = re.search(r'[Ff]ig(?:ure)?\.?\s*(\d+)', caption)
                paper_fig_num = num_match.group(1) if num_match else str(fig_count)

                ltx_figs.append({
                    'num': fig_count,
                    'paper_fig_num': paper_fig_num,
                    'files': [out_fname],
                    'caption': caption,
                    'source': f'eprint:{ref_path}',
                })
                print(f"  [e-print] fig-{fig_count:02d}: Fig.{paper_fig_num} → {out_fname}")
                fig_count += 1
            else:
                print(f"  変換失敗: {ref_path}")

    return ltx_figs


def extract_text(soup):
    """HTML から論文本文テキストを抽出（参考文献・謝辞・付録は除外）"""
    # 不要タグを除去
    for tag in soup.find_all(['script', 'style', 'nav', 'header', 'footer', 'svg']):
        tag.decompose()

    # 参考文献・謝辞・付録セクションを除去（LaTeXML 形式）
    for tag in soup.find_all(class_=['ltx_bibliography', 'ltx_acknowledgements', 'ltx_appendix']):
        tag.decompose()

    # 見出しテキストで付録を検出して以降を除去
    import re as _re
    article_root = soup.find(class_='ltx_document') or soup.find('article') or soup.body
    if article_root:
        appendix_pattern = _re.compile(r'^(Appendix|Appendices|Supplementary)', _re.IGNORECASE)
        for heading in article_root.find_all(['h1', 'h2', 'h3', 'h4']):
            if appendix_pattern.match(heading.get_text(strip=True)):
                # この見出し以降の兄弟要素をすべて除去
                for sibling in list(heading.find_all_next()):
                    sibling.decompose()
                heading.decompose()
                break

    # 論文本文要素を探す（latexml の場合は .ltx_document）
    article = (
        soup.find(class_='ltx_document')
        or soup.find('article')
        or soup.body
    )
    if not article:
        return soup.get_text('\n', strip=True)

    text = article.get_text('\n', strip=True)

    # フォールバック: テキストレベルで "References" / "Appendix" 以降を除去
    for marker in ['\nReferences\n', '\nBibliography\n', '\nAcknowledgments\n', '\nAcknowledgements\n',
                   '\nAppendix\n', '\nAppendices\n', '\nA Appendix\n', '\nSupplementary\n']:
        idx = text.find(marker)
        if idx != -1:
            text = text[:idx]
            break

    return text


def main():
    parser = argparse.ArgumentParser(description='arXiv HTML から論文テキストと図を取得')
    parser.add_argument('arxiv_id', help='arXiv ID (例: 2503.19443)')
    parser.add_argument('paper_dir', help='論文ディレクトリ（絶対パス）')
    parser.add_argument('--images-dir', default='images', help='画像保存ディレクトリ名')
    args = parser.parse_args()

    paper_dir = Path(args.paper_dir)
    images_dir = paper_dir / args.images_dir
    paper_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)

    print(f"arXiv HTML を取得中: {args.arxiv_id}")
    html_text, base_url = fetch_html(args.arxiv_id)

    if not html_text:
        sys.exit(1)  # HTML 版なし → 呼び出し元が PDF fallback

    # urljoin が相対パスを正しく解決できるよう末尾スラッシュを保証
    if not base_url.endswith('/'):
        base_url = base_url + '/'

    print(f"  取得成功: {base_url}")
    soup = BeautifulSoup(html_text, 'html.parser')

    # テキスト抽出
    text = extract_text(soup)
    text_path = paper_dir / 'paper_text.txt'
    text_path.write_text(text, encoding='utf-8')
    print(f"  テキスト: {len(text)} 文字 → {text_path.name}")

    # 図の抽出・ダウンロード（<img> タグがある図）
    figures = extract_figures(soup, base_url, str(images_dir))

    # ltx_picture (overpic/tikzpicture) 図を e-print ソースから補完
    next_fig_num = max((f['num'] for f in figures), default=0) + 1
    ltx_figures = extract_ltx_picture_figures(
        soup, args.arxiv_id, str(images_dir), next_fig_num
    )
    figures.extend(ltx_figures)

    # キャプション情報を保存
    captions_path = images_dir / 'captions.json'
    captions_path.write_text(
        json.dumps(figures, ensure_ascii=False, indent=2), encoding='utf-8'
    )

    # ソース情報を保存（後続処理が参照する）
    source_path = images_dir / 'source.json'
    source_path.write_text(
        json.dumps({'source': 'html', 'url': base_url}, ensure_ascii=False),
        encoding='utf-8'
    )

    print(f"\n完了: {len(figures)} 件の図を取得")
    sys.exit(0)


if __name__ == '__main__':
    main()
