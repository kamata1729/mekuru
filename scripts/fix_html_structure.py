#!/usr/bin/env python3
"""
fix_html_structure.py — エージェント生成 HTML の構造・クラス名を修正する

修正内容:
  1. stats セクションのクラス名を正規化:
     - 外枠 → class="stats-bar"
     - 各カード → class="stat-card"
     - 数値 → class="stat-num"
  2. <section class="hero"> → <div class="hero">
  3. <section class="section"> を <div class="container"> でラッピング

使い方:
  python3 scripts/fix_html_structure.py                    # 全論文に適用
  python3 scripts/fix_html_structure.py 2026-03-15/2603.14647  # 指定フォルダのみ
"""

import re
import sys
from pathlib import Path

try:
    from bs4 import BeautifulSoup, Tag
    USE_BS4 = True
except ImportError:
    USE_BS4 = False

BASE_DIR = Path(__file__).parent.parent
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
ARXIV_ID_RE = re.compile(r'^\d{4}\.\d+$')

# stats セクションとして認識するクラス名パターン
STATS_OUTER_CLASSES = {'stat-bar', 'stats-bar', 'stat-bar-grid', 'stats-grid', 'stat-grid'}
# stat カードとして認識するクラス名パターン
STATS_CARD_CLASSES = {'stat-item', 'stat-card', 'stats-bar', 'stat-box', 'stat-block'}
# 数値として認識するクラス名パターン
STATS_NUM_CLASSES = {'stat-value', 'stat-num', 'stat-number'}


def has_class(tag, class_set):
    classes = tag.get('class', [])
    if isinstance(classes, str):
        classes = classes.split()
    return bool(set(classes) & class_set)


def fix_html_bs4(html: str) -> tuple[str, list[str]]:
    """BeautifulSoup を使って HTML を修正"""
    changes = []
    soup = BeautifulSoup(html, 'html.parser')

    # 1. <section class="hero"> または <div class="hero-*"> → <div class="hero">
    for tag in soup.find_all(['section', 'div']):
        classes = tag.get('class', [])
        if 'hero' in classes and tag.name == 'section':
            tag.name = 'div'
            changes.append('<section class="hero"> → <div class="hero">')

    # 2. stats セクションの正規化
    for outer in soup.find_all(['section', 'div']):
        if not has_class(outer, STATS_OUTER_CLASSES):
            continue

        outer_classes = outer.get('class', [])
        if isinstance(outer_classes, str):
            outer_classes = outer_classes.split()

        # すでに正しい構造の場合はスキップ
        if outer_classes == ['stats-bar']:
            # 子カードのクラスを確認
            children_ok = True
            for child in outer.find_all(recursive=False):
                if isinstance(child, Tag) and not has_class(child, {'stat-card'}):
                    children_ok = False
                    break
            if children_ok:
                continue

        changes.append(f'stats セクション正規化: class={outer_classes}')

        # 外枠を stats-bar に
        outer['class'] = ['stats-bar']

        # 子カードの処理
        card_children = [c for c in outer.find_all(recursive=False) if isinstance(c, Tag)]

        if card_children and has_class(card_children[0], STATS_CARD_CLASSES):
            # 子が stat-card 候補 → 各子を stat-card に
            for card in card_children:
                if has_class(card, STATS_CARD_CLASSES):
                    card['class'] = ['stat-card']
                    # stat-num の正規化
                    for num_tag in card.find_all(class_=lambda c: c and set(c) & STATS_NUM_CLASSES):
                        num_tag['class'] = ['stat-num']
        else:
            # 子が直接 stat-num/stat-label → カードでラッピングされていない
            # stat-num と stat-label をペアにして stat-card でラッピング
            num_tags = outer.find_all(class_=lambda c: c and set(c if isinstance(c, list) else c.split()) & STATS_NUM_CLASSES)
            for num_tag in num_tags:
                num_tag['class'] = ['stat-num']

    # 3. stat-value → stat-num （上記で漏れたもの）
    for tag in soup.find_all(class_=lambda c: c and ('stat-value' in (c if isinstance(c, list) else c.split()))):
        classes = tag.get('class', [])
        if isinstance(classes, str):
            classes = classes.split()
        new_classes = ['stat-num' if c == 'stat-value' else c for c in classes]
        tag['class'] = new_classes
        changes.append('stat-value → stat-num')

    # 4. stat-item → stat-card （上記で漏れたもの）
    for tag in soup.find_all(class_=lambda c: c and ('stat-item' in (c if isinstance(c, list) else c.split()))):
        classes = tag.get('class', [])
        if isinstance(classes, str):
            classes = classes.split()
        new_classes = ['stat-card' if c == 'stat-item' else c for c in classes]
        tag['class'] = new_classes
        changes.append('stat-item → stat-card')

    # 5. stat-bar → stats-bar （上記で漏れたもの）
    for tag in soup.find_all(class_=lambda c: c and ('stat-bar' in (c if isinstance(c, list) else c.split()))):
        classes = tag.get('class', [])
        if isinstance(classes, str):
            classes = classes.split()
        new_classes = ['stats-bar' if c == 'stat-bar' else c for c in classes]
        tag['class'] = new_classes
        changes.append('stat-bar → stats-bar')

    # 6. section要素を <div class="container"> でラッピング
    # 対象: class="section", "paper-section", "content-section" など
    SECTION_CLASSES = {'section', 'paper-section', 'content-section', 'article-section'}
    for section in soup.find_all('section'):
        classes = set(section.get('class', []))
        if not (classes & SECTION_CLASSES):
            continue
        parent = section.parent
        if parent and parent.name == 'div' and 'container' in parent.get('class', []):
            continue  # すでに container に入っている
        # paper-section → section に正規化
        if 'paper-section' in classes:
            section['class'] = ['section'] + [c for c in section.get('class', []) if c != 'paper-section']
        container = soup.new_tag('div', **{'class': 'container'})
        section.replace_with(container)
        container.append(section)
        changes.append(f'<div class="container"> でラッピング: #{section.get("id", "?")}')

    result = str(soup)
    # BeautifulSoup が追加する <html><body> 等を除去（元が断片の場合）
    # もとの HTML が <!DOCTYPE で始まる完全な HTML なら問題なし
    return result, changes


def fix_html_regex(html: str) -> tuple[str, list[str]]:
    """BeautifulSoup がない場合の regex フォールバック"""
    changes = []
    replacements = [
        (r'class="stat-bar"',   'class="stats-bar"'),
        (r"class='stat-bar'",   "class='stats-bar'"),
        (r'class="stat-item"',  'class="stat-card"'),
        (r"class='stat-item'",  "class='stat-card'"),
        (r'class="stat-value"', 'class="stat-num"'),
        (r"class='stat-value'", "class='stat-num'"),
        (r'class="stat-bar-grid"', 'class="stats-bar"'),
    ]
    for pattern, repl in replacements:
        new_html = re.sub(pattern, repl, html)
        if new_html != html:
            changes.append(f'  {pattern} → {repl}')
            html = new_html
    return html, changes


def process_file(html_path: Path) -> bool:
    try:
        html = html_path.read_text(encoding='utf-8')
    except Exception as e:
        print(f'  読み込みエラー: {e}')
        return False

    if USE_BS4:
        fixed, changes = fix_html_bs4(html)
    else:
        fixed, changes = fix_html_regex(html)

    if not changes:
        print(f'  変更なし: {html_path.name}')
        return False

    html_path.write_text(fixed, encoding='utf-8')
    print(f'  修正: {html_path.name} ({len(changes)} 件)')
    for c in changes[:10]:
        print(f'    {c}')
    if len(changes) > 10:
        print(f'    ... 他 {len(changes)-10} 件')
    return True


def main():
    if len(sys.argv) > 1:
        target = BASE_DIR / sys.argv[1]
        arxiv_id = target.name
        html_path = target / f'{arxiv_id}.html'
        if html_path.exists():
            process_file(html_path)
        else:
            print(f'HTML が見つかりません: {html_path}')
        return

    changed = 0
    for date_dir in sorted(BASE_DIR.iterdir()):
        if not date_dir.is_dir() or not DATE_RE.match(date_dir.name):
            continue
        for paper_dir in sorted(date_dir.iterdir()):
            if not paper_dir.is_dir() or not ARXIV_ID_RE.match(paper_dir.name):
                continue
            html_path = paper_dir / f'{paper_dir.name}.html'
            if not html_path.exists():
                continue
            print(f'{date_dir.name}/{paper_dir.name}:')
            if process_file(html_path):
                changed += 1

    print(f'\n完了: {changed} ファイルを修正しました。')


if __name__ == '__main__':
    main()
