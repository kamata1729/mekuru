#!/usr/bin/env python3
"""
arXiv LaTeX ソースから図とテキストを取得するスクリプト

使い方:
  python3 fetch_latex_source.py ARXIV_ID PAPER_DIR

終了コード:
  0: 成功
  1: ソース取得失敗 / パース失敗
"""

import sys
import os
import re
import json
import tarfile
import shutil
import subprocess
from pathlib import Path
from typing import Optional, List, Dict

try:
    import requests
except ImportError:
    print("pip3 install requests", file=sys.stderr)
    sys.exit(1)


def download_source(arxiv_id: str, dest_path: Path) -> bool:
    url = f"https://arxiv.org/src/{arxiv_id}"
    print(f"LaTeX ソースを取得中: {url}", file=sys.stderr)
    try:
        resp = requests.get(url, timeout=120, stream=True,
                            headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code == 404:
            print("  ソースなし (HTTP 404)", file=sys.stderr)
            return False
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        size_kb = dest_path.stat().st_size // 1024
        print(f"  ダウンロード完了: {size_kb} KB", file=sys.stderr)
        return True
    except requests.RequestException as e:
        print(f"  ダウンロード失敗: {e}", file=sys.stderr)
        return False


def extract_source(tar_path: Path, extract_dir: Path) -> bool:
    extract_dir.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(tar_path) as tar:
            tar.extractall(extract_dir)
        return True
    except tarfile.TarError as e:
        # tar でない場合（単一ファイルの .tex など）
        print(f"  tar 展開失敗 ({e})、単一ファイルとして扱います", file=sys.stderr)
        # gz の場合は gunzip して .tex として保存
        try:
            import gzip
            with gzip.open(tar_path, "rb") as gz:
                content = gz.read()
            (extract_dir / "main.tex").write_bytes(content)
            return True
        except Exception:
            return False
    except Exception as e:
        print(f"  展開失敗: {e}", file=sys.stderr)
        return False


def find_main_tex(source_dir: Path) -> Optional[Path]:
    tex_files = list(source_dir.rglob("*.tex"))
    if not tex_files:
        return None

    # 優先名: main.tex, paper.tex, article.tex などをルート直下で探す
    for preferred in ("main.tex", "paper.tex", "article.tex", "manuscript.tex"):
        p = source_dir / preferred
        if p.exists():
            return p

    # コメントでない \documentclass を含むファイルがメインファイル
    documentclass_re = re.compile(r"^\s*\\documentclass", re.MULTILINE)
    candidates = []
    for tex in tex_files:
        try:
            content = tex.read_text(errors="replace")
            if documentclass_re.search(content):
                candidates.append(tex)
        except Exception:
            pass

    if candidates:
        # 最もサイズが大きいものをメインとみなす
        return max(candidates, key=lambda p: p.stat().st_size)

    # フォールバック: 最大サイズの .tex
    return max(tex_files, key=lambda p: p.stat().st_size)


def collect_tex_content(main_tex: Path, source_dir: Path) -> str:
    """メイン .tex とインクルードされたファイルのテキストを収集"""
    visited = set()  # type: ignore

    def read_tex(path: Path) -> str:
        path = path.resolve()
        if path in visited:
            return ""
        visited.add(path)
        try:
            content = path.read_text(errors="replace")
        except Exception:
            return ""

        result = []
        for line in content.split("\n"):
            m = re.match(r"\\(?:input|include)\{([^}]+)\}", line.strip())
            if m:
                inc_name = m.group(1).strip()
                if not inc_name.endswith(".tex"):
                    inc_name += ".tex"
                for base in (path.parent, source_dir):
                    inc_path = base / inc_name
                    if inc_path.exists():
                        result.append(read_tex(inc_path))
                        break
                else:
                    result.append(line)
            else:
                result.append(line)
        return "\n".join(result)

    return read_tex(main_tex)


def find_figures(tex_content: str) -> list[dict]:
    """figure / figure* 環境からファイル名とキャプションを抽出"""
    figures = []

    fig_re = re.compile(
        r"\\begin\{figure[*]?\}(.*?)\\end\{figure[*]?\}", re.DOTALL
    )
    img_re = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
    cap_re = re.compile(
        r"\\caption(?:\s*\[[^\]]*\])?\s*\{((?:[^{}]|\{[^{}]*\})*)\}", re.DOTALL
    )

    for m in fig_re.finditer(tex_content):
        body = m.group(1)
        img_names = [n.strip() for n in img_re.findall(body)]
        cap_m = cap_re.search(body)
        caption = ""
        if cap_m:
            raw = cap_m.group(1)
            # LaTeX コマンドを簡易除去
            raw = re.sub(r"\\[a-zA-Z]+(?:\*?)(?:\[[^\]]*\])?(?:\{[^{}]*\})?", " ", raw)
            raw = re.sub(r"[{}]", "", raw)
            caption = re.sub(r"\s+", " ", raw).strip()
        if img_names:
            figures.append({"img_names": img_names, "caption": caption})

    return figures


def resolve_image_path(name: str, source_dir: Path) -> Optional[Path]:
    """画像ファイルのパスを解決（拡張子なし対応）"""
    exts = [".pdf", ".eps", ".png", ".jpg", ".jpeg",
            ".PNG", ".JPG", ".JPEG", ".EPS", ".PDF"]

    # まずそのままのパスで検索（相対パス含む）
    for base in (source_dir, source_dir.parent):
        p = base / name
        if p.exists():
            return p
        for ext in exts:
            p = base / (name + ext)
            if p.exists():
                return p

    # rglob でファイル名のみで検索
    name_only = Path(name).name
    for ext in [""] + exts:
        found = list(source_dir.rglob(name_only + ext))
        if found:
            return found[0]

    return None


def to_jpg(src: Path, dst: Path) -> bool:
    """PDF / EPS / PNG → JPG に変換してコピー"""
    suffix = src.suffix.lower()
    try:
        if suffix in (".pdf", ".eps"):
            # PyMuPDF で先頭ページをラスタライズ（ghostscript不要）
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(str(src))
                page = doc[0]
                mat = fitz.Matrix(150 / 72, 150 / 72)  # 150 dpi
                pix = page.get_pixmap(matrix=mat, alpha=False)
                pix.save(str(dst))
                doc.close()
                if dst.exists():
                    return True
            except Exception as e:
                print(f"    PyMuPDF 失敗 ({e}), pdftoppm を試みます", file=sys.stderr)

            # pdftoppm フォールバック
            import tempfile
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_prefix = Path(tmpdir) / "page"
                r = subprocess.run(
                    ["pdftoppm", "-jpeg", "-r", "150", "-f", "1", "-l", "1",
                     str(src), str(tmp_prefix)],
                    capture_output=True, timeout=60,
                )
                tmp_files = list(Path(tmpdir).glob("*.jpg")) + list(Path(tmpdir).glob("*.jpeg"))
                if r.returncode == 0 and tmp_files:
                    import shutil as _shutil
                    _shutil.copy2(tmp_files[0], dst)
                    return dst.exists()
            return False
        elif suffix in (".png", ".PNG"):
            # PNG はそのままコピー（JPGより高品質）
            dst_png = dst.with_suffix(".png")
            shutil.copy2(src, dst_png)
            return True
        elif suffix in (".jpg", ".jpeg", ".JPG", ".JPEG"):
            shutil.copy2(src, dst)
            return True
        else:
            shutil.copy2(src, dst)
            return True
    except Exception as e:
        print(f"    変換失敗 {src.name}: {e}", file=sys.stderr)
        return False


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 fetch_latex_source.py ARXIV_ID PAPER_DIR", file=sys.stderr)
        sys.exit(1)

    arxiv_id = sys.argv[1]
    paper_dir = Path(sys.argv[2])
    images_dir = paper_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    # 1. ソースダウンロード
    tar_path = paper_dir / "source.tar.gz"
    if not download_source(arxiv_id, tar_path):
        sys.exit(1)

    # 2. 展開
    source_dir = paper_dir / "source"
    if not extract_source(tar_path, source_dir):
        sys.exit(1)

    # 3. メイン .tex を特定
    main_tex = find_main_tex(source_dir)
    if not main_tex:
        print("  .tex ファイルが見つかりません", file=sys.stderr)
        sys.exit(1)
    print(f"  メイン TeX: {main_tex.relative_to(source_dir)}", file=sys.stderr)

    # 4. テキスト収集 → paper_text.txt（参考文献・謝辞・付録は除外）
    tex_content = collect_tex_content(main_tex, source_dir)
    # \biblio / \begin{thebibliography} / \acknowledgments / \appendix 以降を除去
    for marker in [r'\bibliography{', r'\begin{thebibliography}', r'\begin{acknowledgments}',
                   r'\begin{acknowledgements}', r'\section*{Acknowledgments}',
                   r'\section*{Acknowledgements}', r'\appendix', r'\begin{appendix}',
                   r'\section*{Appendix}', r'\section{Appendix}']:
        idx = tex_content.find(marker)
        if idx != -1:
            tex_content = tex_content[:idx]
            break
    (paper_dir / "paper_text.txt").write_text(tex_content, encoding="utf-8")
    print(f"  テキスト: {len(tex_content)} 文字 → paper_text.txt", file=sys.stderr)

    # 5. figure 環境から図とキャプションを抽出
    figures = find_figures(tex_content)
    print(f"  figure 環境: {len(figures)} 件検出", file=sys.stderr)

    # 6. 図ファイルをコピー/変換
    captions = []
    fig_idx = 1

    for fig_num, fig_info in enumerate(figures, 1):
        saved_files = []

        for img_name in fig_info["img_names"]:
            src = resolve_image_path(img_name, source_dir)
            if src is None:
                print(f"    [skip] {img_name} が見つかりません", file=sys.stderr)
                continue

            # 出力拡張子の決定
            src_suf = src.suffix.lower()
            if src_suf in (".png", ".PNG"):
                dst_name = f"fig-{fig_idx:02d}.png"
            else:
                dst_name = f"fig-{fig_idx:02d}.jpg"

            dst = images_dir / dst_name
            if to_jpg(src, dst):
                # PNG コピー時は実ファイル名に合わせる
                actual = dst if dst.exists() else dst.with_suffix(".png")
                actual_name = actual.name
                print(f"  [LaTeX] fig-{fig_idx:02d}: {img_name} → {actual_name}", file=sys.stderr)
                saved_files.append(actual_name)
                fig_idx += 1
            else:
                print(f"    [skip] {img_name} 変換失敗", file=sys.stderr)

        if saved_files:
            captions.append({
                "num": fig_num,
                "paper_fig_num": str(fig_num),
                "files": saved_files,
                "caption": f"Figure {fig_num}: {fig_info['caption']}",
            })

    # 7. captions.json 保存
    (images_dir / "captions.json").write_text(
        json.dumps(captions, ensure_ascii=False, indent=2)
    )

    print(f"\n完了: {fig_idx - 1} 件の図を取得 (LaTeX源)", file=sys.stderr)
    if fig_idx == 1:
        print("  警告: 図が1枚も取得できませんでした", file=sys.stderr)
        # テキストは取れているので成功扱い


if __name__ == "__main__":
    main()
