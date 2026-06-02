# Tansa – arXiv 論文探索

arXiv 論文を日本語・英語の二言語 HTML にまとめて閲覧するサイト。

---

## サイトの起動

`index.html` は `fetch` でデータを読み込むため、**ローカルサーバーが必要**です。

```bash
cd /Users/Hiromichi.Kamata/arxiv_claude
python3 -m http.server 8000
```

ブラウザで `http://localhost:8000` を開く。

> `file://` で直接開いてもデータが表示されません（ブラウザのセキュリティ制限）。

---

## ディレクトリ構成

```
arxiv_claude/
├── index.html          # トップページ（論文一覧）
├── papers.json         # 全論文メタデータ（build_index.py が生成）
├── assets/
│   ├── style.css       # 共通スタイル
│   ├── layout.js       # ナビゲーション・ダークモード・言語切替
│   └── lang.js         # index.html 用言語切替
├── scripts/            # 各種スクリプト
├── YYYY-MM-DD/         # 日付ごとのディレクトリ
│   └── ARXIV_ID/
│       ├── ARXIV_ID.html   # 論文解説ページ
│       ├── meta.json       # カード表示用メタデータ
│       └── images/         # 図版
└── README.md
```

---

## 論文を追加する

### 1本だけ追加する — `/paper`

Claude Code 上で：

```
/paper 2603.16871
```

arXiv ID を渡すと、以下を自動実行します：

1. arXiv HTML / LaTeX ソース / PDF のいずれかを取得
2. 図を抽出
3. 日本語・英語の解説 HTML を生成（`YYYY-MM-DD/ARXIV_ID/ARXIV_ID.html`）
4. `meta.json` を生成
5. `build_index.py` を実行して `papers.json` を更新

### 1日分まとめて追加する — `/daily`

```
/daily 2026-03-17
```

cs.CV カテゴリから指定日の論文を5本取得して処理します。

**オプション：**

| 書き方 | 内容 |
|---|---|
| `/daily 2026-03-17` | 5本、逐次処理 |
| `/daily 2026-03-17 3` | 3本、逐次処理 |
| `/daily 2026-03-17 5 --parallel 3` | 5本を3並列で処理（速い） |

> `--parallel` は 2〜3 が推奨（arXiv のレートリミット対策）。
> 週末・祝日は arXiv に投稿がなく、終了コード 2 が返ります。

---

## インデックスだけ再生成する

論文ディレクトリの `meta.json` を手動編集した後などに実行します。

```bash
python3 scripts/build_index.py
```

`papers.json` が更新され、次回ページロード時に反映されます。

---

## その他のスクリプト

| スクリプト | 用途 |
|---|---|
| `scripts/fetch_daily_papers.py` | 指定日の arXiv 論文 ID を取得 |
| `scripts/fetch_arxiv_html.py` | arXiv HTML 版を取得 |
| `scripts/fetch_latex_source.py` | arXiv LaTeX ソースを取得 |
| `scripts/fetch_paper_date.py` | arXiv ID から投稿日を取得 |
| `scripts/extract_figures.py` | PDF から図を抽出 |
| `scripts/check_license.py` | ライセンスを確認して記録 |
| `scripts/build_index.py` | `meta.json` を集約して `papers.json` を生成 |
