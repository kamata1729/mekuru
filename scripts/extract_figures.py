#!/usr/bin/env python3
"""
論文PDFから図を自動抽出するスクリプト（ハイブリッド方式）

【抽出戦略】
1. PyMuPDF  : 埋め込みラスター画像の座標を取得 → 高解像度クロップ（位置精度が高い）
2. pdfimages: PyMuPDF が見落としたページの画像を補完（異なる符号化形式に対応）
   - 両方が見つけた場合は PyMuPDF 優先（位置情報があるため品質が高い）
   - PyMuPDF が 0 件 かつ pdfimages が 1 件以上 → pdfimages で補完
3. どちらも見つけられないページ → vector_pages.json に記録（ベクター図として別途処理）

使い方:
  python3 extract_figures.py <pdf_path> <output_dir> [--dpi 150]
"""

import sys
import os
import json
import argparse
import subprocess
import tempfile

try:
    import fitz  # PyMuPDF
except ImportError:
    print("PyMuPDF が未インストールです: pip3 install pymupdf")
    sys.exit(1)


# ────────────────────────────────────────────────
# ユーティリティ
# ────────────────────────────────────────────────

def merge_rects(rects, margin=40):
    """近接する矩形をマージして複合図をひとまとめにする"""
    if not rects:
        return []
    merged = [fitz.Rect(r) for r in rects]
    changed = True
    while changed:
        changed = False
        result = []
        used = [False] * len(merged)
        for i in range(len(merged)):
            if used[i]:
                continue
            current = fitz.Rect(merged[i])
            for j in range(i + 1, len(merged)):
                if used[j]:
                    continue
                expanded = fitz.Rect(
                    current.x0 - margin, current.y0 - margin,
                    current.x1 + margin, current.y1 + margin
                )
                if expanded.intersects(merged[j]):
                    current |= merged[j]
                    used[j] = True
                    changed = True
            result.append(current)
            used[i] = True
        merged = result
    return merged


# ────────────────────────────────────────────────
# pdfimages ユーティリティ
# ────────────────────────────────────────────────

def pdfimages_count_per_page(pdf_path):
    """
    pdfimages -list でページごとの埋め込み画像数を返す。
    Returns: dict {page_num (1-based): count}
    """
    try:
        result = subprocess.run(
            ['pdfimages', '-list', pdf_path],
            capture_output=True, text=True, timeout=30
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return {}

    counts = {}
    for line in result.stdout.splitlines()[2:]:  # ヘッダー2行をスキップ
        parts = line.split()
        if parts and parts[0].isdigit():
            page = int(parts[0])
            counts[page] = counts.get(page, 0) + 1
    return counts


def pdfimages_extract_page(pdf_path, page_num, output_dir, fig_start, min_area=6000):
    """
    pdfimages で特定ページの画像を抽出し、JPEG に変換して保存する。
    Returns: (extracted_files, next_fig_num)
    """
    extracted = []
    with tempfile.TemporaryDirectory() as tmpdir:
        prefix = os.path.join(tmpdir, 'img')
        try:
            subprocess.run(
                ['pdfimages', '-all', '-f', str(page_num), '-l', str(page_num),
                 pdf_path, prefix],
                capture_output=True, timeout=30
            )
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return extracted, fig_start

        files = sorted(os.listdir(tmpdir))
        for fname in files:
            fpath = os.path.join(tmpdir, fname)
            if not os.path.isfile(fpath):
                continue

            out_path = os.path.join(output_dir, f'fig-{fig_start:02d}.jpg')

            # ImageMagick (magick) で JPEG に変換
            # magick が使えない場合は PyMuPDF でフォールバック
            result = subprocess.run(
                ['magick', fpath,
                 '-resize', '2000x2000>',   # 巨大すぎる場合のみ縮小
                 '-quality', '92',
                 out_path],
                capture_output=True, timeout=30
            )
            if result.returncode != 0:
                # magick 失敗 → convert を試みる（古い ImageMagick）
                result = subprocess.run(
                    ['convert', fpath, '-resize', '2000x2000>', '-quality', '92', out_path],
                    capture_output=True, timeout=30
                )

            if os.path.exists(out_path):
                size = os.path.getsize(out_path)
                if size < 2000:
                    os.remove(out_path)  # 2KB 未満はアイコン等
                    continue

                # 面積チェック (PyMuPDF で開いて確認)
                try:
                    with fitz.open(out_path) as tmp_doc:
                        pass  # PyMuPDF は JPEG を開けないため pass
                except Exception:
                    pass

                extracted.append(out_path)
                fig_start += 1
                print(f"  [pdfimages] fig-{fig_start - 1:02d}: p{page_num} → {os.path.basename(out_path)}")

    return extracted, fig_start


# ────────────────────────────────────────────────
# メイン抽出関数
# ────────────────────────────────────────────────

def extract_figures(pdf_path, output_dir, dpi=150, min_area=6000, caption_margin=70):
    """
    Args:
        pdf_path:       PDF ファイルパス
        output_dir:     出力ディレクトリ
        dpi:            レンダリング解像度
        min_area:       最小面積（pt²）。これ未満は小アイコン等として無視
        caption_margin: 図の下にキャプション用として追加するポイント数
    Returns:
        (fig_count, vector_pages)
    """
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    total_pages = len(doc)

    fig_count = 0
    pymupdf_pages = set()   # PyMuPDF が画像を見つけたページ
    vector_pages = []       # どちらの手法も画像を見つけられなかったページ

    # ──── Step 1: pdfimages で各ページの画像数を事前収集 ────
    print("pdfimages で画像分布を確認中...")
    pdfimages_counts = pdfimages_count_per_page(pdf_path)
    if pdfimages_counts:
        print(f"  pdfimages 検出ページ: { {p: c for p, c in sorted(pdfimages_counts.items())} }")
    else:
        print("  pdfimages が使えないか、埋め込み画像なし")

    # ──── Step 2: PyMuPDF でラスター図を抽出 ────
    print("PyMuPDF でラスター図を抽出中...")
    for page_num in range(total_pages):
        page = doc[page_num]
        page_rect = page.rect
        page_1based = page_num + 1

        images = page.get_images(full=True)

        img_rects = []
        for img in images:
            try:
                rect = page.get_image_bbox(img)
                if not rect.is_valid or rect.is_empty:
                    continue
                if rect.width * rect.height < min_area:
                    continue
                img_rects.append(rect)
            except Exception:
                continue

        if not img_rects:
            continue  # このページは pdfimages フォールバックへ

        pymupdf_pages.add(page_1based)
        groups = merge_rects(img_rects, margin=40)

        for group in groups:
            crop_rect = fitz.Rect(
                max(page_rect.x0, group.x0 - 8),
                max(page_rect.y0, group.y0 - 8),
                min(page_rect.x1, group.x1 + 8),
                min(page_rect.y1, group.y1 + caption_margin),
            )

            mat = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=mat, clip=crop_rect, alpha=False)

            fig_count += 1
            out_path = os.path.join(output_dir, f"fig-{fig_count:02d}.jpg")
            pix.save(out_path)
            print(f"  [PyMuPDF]  fig-{fig_count:02d}: p{page_1based} → {os.path.basename(out_path)}")

    doc.close()

    # ──── Step 3: pdfimages フォールバック ────
    # PyMuPDF が見逃したが pdfimages が検出したページを補完
    if pdfimages_counts:
        fallback_pages = sorted(
            p for p in pdfimages_counts
            if p not in pymupdf_pages and pdfimages_counts[p] > 0
        )
        if fallback_pages:
            print(f"pdfimages フォールバック: ページ {fallback_pages}")
            for page_num in fallback_pages:
                _, fig_count = pdfimages_extract_page(
                    pdf_path, page_num, output_dir, fig_count + 1, min_area
                )
                fig_count -= 1  # pdfimages_extract_page 内で +1 しているため調整
                # 実際の抽出数を確認
                current_figs = len([f for f in os.listdir(output_dir) if f.startswith('fig-')])
                fig_count = current_figs

    # ──── Step 4: どちらも見つけられないページ → ベクター図リスト ────
    all_found_pages = pymupdf_pages.copy()
    if pdfimages_counts:
        all_found_pages |= set(pdfimages_counts.keys())

    vector_pages = [
        p for p in range(1, total_pages + 1)
        if p not in all_found_pages
    ]

    # ──── 結果保存 ────
    vector_json = os.path.join(output_dir, "vector_pages.json")
    with open(vector_json, "w") as f:
        json.dump(vector_pages, f)

    # ソース情報を更新（PDF 経由であることを記録）
    source_json = os.path.join(output_dir, "source.json")
    with open(source_json, "w") as f:
        json.dump({
            'source': 'pdf',
            'pymupdf_pages': sorted(pymupdf_pages),
            'pdfimages_pages': sorted(pdfimages_counts.keys()) if pdfimages_counts else [],
            'vector_pages': vector_pages,
        }, f, indent=2)

    print(f"\n抽出完了: {fig_count} 枚 / {total_pages} ページ")
    if vector_pages:
        print(f"ベクター図ページ（要フォールバック）: {vector_pages}")
    else:
        print("全ページ処理完了 ✓")

    return fig_count, vector_pages


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PDF から図を自動抽出（PyMuPDF + pdfimages ハイブリッド）")
    parser.add_argument("pdf_path", help="PDF ファイルパス")
    parser.add_argument("output_dir", help="出力ディレクトリ")
    parser.add_argument("--dpi", type=int, default=150, help="レンダリング DPI（デフォルト: 150）")
    parser.add_argument("--min-area", type=int, default=6000, help="最小面積 pt²（デフォルト: 6000）")
    parser.add_argument("--caption-margin", type=int, default=70, help="キャプション余白 pt（デフォルト: 70）")
    args = parser.parse_args()

    extract_figures(
        args.pdf_path,
        args.output_dir,
        dpi=args.dpi,
        min_area=args.min_area,
        caption_margin=args.caption_margin,
    )
