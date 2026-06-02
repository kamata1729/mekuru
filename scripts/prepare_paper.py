#!/usr/bin/env python3
"""
prepare_paper.py — paper処理の前処理スクリプト（LLM不要な部分をまとめて実行）

処理フロー:
  1. 日付取得（fetch_paper_date.py）
  2. ディレクトリ作成
  3. ライセンス確認（license.json が存在しない場合のみ実行）
  4. arXiv HTML から取得（fetch_arxiv_html.py）→ 成功で手順7へ
  5. arXiv LaTeX ソースから取得（fetch_latex_source.py）→ 成功で手順7へ
  6. PDF ダウンロード + テキスト抽出（pdftotext）+ 図抽出（extract_figures.py）
  7. 図の確認（images/ の fig-*.* と captions.json）
  8. 結果を JSON に出力

使い方:
  python3 prepare_paper.py ARXIV_ID [--base-dir PATH] [--output PATH]

出力:
  $PAPER_DIR/prepare_paper_result.json を生成
  stdout にサマリーを出力（PREPARE_RESULT / SOURCE_TYPE / DATE / PAPER_DIR / IMAGES_COUNT）

終了コード:
  0: 成功
  1: 失敗
"""

import sys
import subprocess
import json
import argparse
from pathlib import Path
from typing import Optional, Tuple, List

try:
    import requests
except ImportError:
    print("pip3 install requests", file=sys.stderr)
    sys.exit(1)

SCRIPT_DIR = Path(__file__).parent


# ---- サブプロセス呼び出し ----------------------------------------------------

def run_script(args: list, timeout: int = 120) -> int:
    """スクリプトを実行して終了コードを返す（stderr はそのまま流す）"""
    result = subprocess.run([sys.executable] + args, timeout=timeout)
    return result.returncode


def run_cmd(args: list, timeout: int = 60) -> int:
    """外部コマンドを実行して終了コードを返す"""
    result = subprocess.run(args, timeout=timeout, capture_output=True)
    if result.stderr:
        sys.stderr.buffer.write(result.stderr)
    return result.returncode


# ---- 各処理 ------------------------------------------------------------------

def get_paper_date(arxiv_id: str) -> str:
    result = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / 'fetch_paper_date.py'), arxiv_id],
        capture_output=True, text=True, timeout=60
    )
    if result.returncode != 0:
        raise RuntimeError(f"日付取得失敗: {result.stderr.strip()}")
    return result.stdout.strip()


def check_license(arxiv_id: str, paper_dir: Path) -> dict:
    """license.json が存在しなければ check_license.py を実行して生成する"""
    license_path = paper_dir / 'license.json'
    if license_path.exists():
        print(f"[license] 既存 license.json を使用", file=sys.stderr)
    else:
        run_script(
            [str(SCRIPT_DIR / 'check_license.py'), arxiv_id, str(paper_dir)],
            timeout=60
        )
    if license_path.exists():
        with open(license_path) as f:
            return json.load(f)
    return {'url': '', 'type': 'Unknown', 'status': 'restricted',
            'display': 'ライセンス取得失敗。図の転載には著者許諾が必要です。'}


def fetch_html(arxiv_id: str, paper_dir: Path) -> bool:
    print(f"\n[step 4] arXiv HTML から取得を試みます...", file=sys.stderr)
    exit_code = run_script(
        [str(SCRIPT_DIR / 'fetch_arxiv_html.py'), arxiv_id, str(paper_dir)],
        timeout=120
    )
    success = exit_code == 0
    print(f"[html] {'成功' if success else '失敗（HTML版なし）'}", file=sys.stderr)
    return success


def fetch_latex(arxiv_id: str, paper_dir: Path) -> bool:
    print(f"\n[step 5] LaTeX ソースから取得を試みます...", file=sys.stderr)
    exit_code = run_script(
        [str(SCRIPT_DIR / 'fetch_latex_source.py'), arxiv_id, str(paper_dir)],
        timeout=300
    )
    success = exit_code == 0
    print(f"[latex] {'成功' if success else '失敗'}", file=sys.stderr)
    return success


def fetch_pdf(arxiv_id: str, paper_dir: Path) -> Optional[Path]:
    """PDF ダウンロード。既存ファイルがあればスキップ"""
    print(f"\n[step 6a] PDF ダウンロード...", file=sys.stderr)
    pdf_path = paper_dir / f"{arxiv_id}.pdf"

    if pdf_path.exists() and pdf_path.stat().st_size > 10_000:
        print(f"[pdf] 既存 PDF を使用: {pdf_path.name}", file=sys.stderr)
        return pdf_path

    url = f"https://arxiv.org/pdf/{arxiv_id}"
    try:
        resp = requests.get(url, timeout=120, stream=True,
                            headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        with open(pdf_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        size_kb = pdf_path.stat().st_size // 1024
        print(f"[pdf] ダウンロード完了: {size_kb} KB", file=sys.stderr)
        return pdf_path
    except Exception as e:
        print(f"[pdf] ダウンロード失敗: {e}", file=sys.stderr)
        return None


def extract_text_from_pdf(pdf_path: Path, paper_dir: Path) -> bool:
    """pdftotext でテキスト抽出"""
    print(f"\n[step 6b] pdftotext でテキスト抽出...", file=sys.stderr)
    txt_path = paper_dir / 'paper_text.txt'
    exit_code = run_cmd(
        ['pdftotext', '-layout', str(pdf_path), str(txt_path)]
    )
    if exit_code == 0 and txt_path.exists():
        size_kb = txt_path.stat().st_size // 1024
        print(f"[text] 完了: {size_kb} KB", file=sys.stderr)
        return True
    print(f"[text] pdftotext 失敗（インストール確認: poppler-utils）", file=sys.stderr)
    return False


def extract_figures_from_pdf(pdf_path: Path, images_dir: Path) -> None:
    """extract_figures.py + pdftoppm（ベクターページ対応）で図を抽出"""
    print(f"\n[step 6c] 図を抽出中...", file=sys.stderr)
    run_script(
        [str(SCRIPT_DIR / 'extract_figures.py'),
         str(pdf_path), str(images_dir), '--dpi', '150'],
        timeout=300
    )

    # ベクターページは pdftoppm でフォールバック
    vector_json = images_dir / 'vector_pages.json'
    if vector_json.exists():
        try:
            with open(vector_json) as f:
                vector_pages = json.load(f)
            if vector_pages:
                print(f"[pdftoppm] ベクターページ {vector_pages} を処理中...", file=sys.stderr)
            for p in vector_pages:
                run_cmd(
                    ['pdftoppm', '-jpeg', '-r', '150',
                     '-f', str(p), '-l', str(p),
                     str(pdf_path), str(images_dir / 'page')],
                    timeout=60
                )
        except Exception as e:
            print(f"[pdftoppm] エラー: {e}", file=sys.stderr)


def collect_image_info(images_dir: Path) -> Tuple[List[str], List[dict]]:
    """images/ の fig-*.* ファイル一覧と captions.json を収集"""
    images = sorted(
        p.name for p in images_dir.glob('fig-*.*')
        if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.gif', '.webp')
    )

    captions: List[dict] = []
    captions_path = images_dir / 'captions.json'
    if captions_path.exists():
        try:
            with open(captions_path) as f:
                captions = json.load(f)
        except Exception:
            pass

    return images, captions


# ---- メイン ------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description='paper処理の前処理スクリプト')
    parser.add_argument('arxiv_id', help='arXiv ID（例: 2504.01234）')
    parser.add_argument('--base-dir', default='/Users/Hiromichi.Kamata/arxiv_claude',
                        help='ベースディレクトリ')
    parser.add_argument('--output', help='出力 JSON パス（省略時: PAPER_DIR/prepare_paper_result.json）')
    args = parser.parse_args()

    arxiv_id = args.arxiv_id
    base_dir = Path(args.base_dir)

    # 1. 日付取得
    print(f"[step 1] {arxiv_id} の投稿日を取得中...", file=sys.stderr)
    try:
        date = get_paper_date(arxiv_id)
    except RuntimeError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)
    print(f"[date] {date}", file=sys.stderr)

    # 2. ディレクトリ作成
    paper_dir = base_dir / date / arxiv_id
    images_dir = paper_dir / 'images'
    paper_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(exist_ok=True)
    print(f"\n[step 2] ディレクトリ作成: {paper_dir}", file=sys.stderr)

    # 3. ライセンス確認
    print(f"\n[step 3] ライセンス確認...", file=sys.stderr)
    license_info = check_license(arxiv_id, paper_dir)
    print(f"[license] {license_info.get('status', '?')} ({license_info.get('type', '?')})",
          file=sys.stderr)

    # 4〜6. テキスト・図の取得（優先順位: HTML > LaTeX > PDF）
    source_type = None

    if fetch_html(arxiv_id, paper_dir):
        source_type = 'html'

    if source_type is None:
        if fetch_latex(arxiv_id, paper_dir):
            source_type = 'latex'

    if source_type is None:
        pdf_path = fetch_pdf(arxiv_id, paper_dir)
        if pdf_path:
            extract_text_from_pdf(pdf_path, paper_dir)
            extract_figures_from_pdf(pdf_path, images_dir)
            source_type = 'pdf'
        else:
            print(f"\n[ERROR] テキスト・図の取得にすべて失敗しました", file=sys.stderr)
            sys.exit(1)

    # 7. 図の確認
    images, captions = collect_image_info(images_dir)
    print(f"\n[step 7] 図: {len(images)} 枚 → {images}", file=sys.stderr)

    # 8. 結果を JSON に出力
    result = {
        'arxiv_id': arxiv_id,
        'date': date,
        'paper_dir': str(paper_dir),
        'images_dir': str(images_dir),
        'paper_text_path': str(paper_dir / 'paper_text.txt'),
        'source_type': source_type,
        'license': license_info,
        'images': images,
        'captions': captions,
    }

    output_path = Path(args.output) if args.output else paper_dir / 'prepare_paper_result.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n[完了] source_type={source_type}, images={len(images)} 枚", file=sys.stderr)
    print(f"[出力] {output_path}", file=sys.stderr)

    # stdout にサマリー（daily.md / paper.md が参照する）
    print(f"PREPARE_RESULT: {output_path}")
    print(f"SOURCE_TYPE: {source_type}")
    print(f"DATE: {date}")
    print(f"PAPER_DIR: {paper_dir}")
    print(f"IMAGES_COUNT: {len(images)}")


if __name__ == '__main__':
    main()
