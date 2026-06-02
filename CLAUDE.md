# mekuru — arXiv cs.CV 論文ビューワー

## プロジェクト概要

arXiv cs.CV の論文を毎日取得し、日本語・英語の解説 HTML を自動生成して GitHub Pages で公開するサイト。

## ディレクトリ構造

```
mekuru/
├── scripts/          # 前処理・インデックス構築 Python スクリプト
├── assets/           # 共通 CSS / JS
├── YYYY-MM-DD/       # 日付ごとの論文ディレクトリ
│   └── ARXIV_ID/
│       ├── ARXIV_ID.html
│       ├── meta.json
│       └── images/
├── index.html        # トップページ
└── papers.json       # 全論文メタデータ
```

## BASE_DIR / SCRIPT_DIR

- `BASE_DIR` = このリポジトリのルート（`git rev-parse --show-toplevel`）
- `SCRIPT_DIR` = `$BASE_DIR/scripts`

## 日次処理

`.claude/commands/daily.md` と `.claude/agents/daily-processor.md` に定義済み。
毎日の自動実行は GitHub リモートトリガーで行う。

## GitHub Pages

- リポジトリ: kamata1729/mekuru
- 公開 URL: https://kamata1729.github.io/mekuru/
- ブランチ: main のルート
