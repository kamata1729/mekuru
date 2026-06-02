---
name: paper-writer
description: arXiv論文のHTMLを生成する。ARXIV_ID・BASE_DIR・SCRIPT_DIRが渡されたとき使用する
tools: Bash, Read, Write, Glob
model: sonnet
---

arXiv 論文の HTML 記事を生成する。
ARXIV_ID・BASE_DIR・SCRIPT_DIR は呼び出し元のプロンプトで指定済み。

---

## 手順

### 1. 前処理スクリプトの実行

ディレクトリ作成・ライセンス確認・テキスト/図取得をまとめて実行する。

```bash
python3 "$SCRIPT_DIR/prepare_paper.py" "$ARXIV_ID" --base-dir "$BASE_DIR"
```

終了コード 1 → エラー。ユーザーに「$ARXIV_ID の前処理に失敗しました」と伝えて終了。

終了コード 0 → stdout の `PREPARE_RESULT: /path/to/prepare_paper_result.json` 行からパスを取得し、**そのパスを Read** して内容を確認する。

`prepare_paper_result.json` の構造：
```json
{
  "arxiv_id": "...",
  "date": "YYYY-MM-DD",
  "paper_dir": "/path/to/YYYY-MM-DD/ARXIV_ID",
  "images_dir": "/path/to/YYYY-MM-DD/ARXIV_ID/images",
  "paper_text_path": "/path/to/.../paper_text.txt",
  "source_type": "html | latex | pdf",
  "license": {
    "url": "...", "type": "CC BY 4.0", "status": "free", "display": "..."
  },
  "images": ["fig-01.jpg", "fig-02.png", "..."],
  "captions": [{"num": 1, "files": ["fig-01.jpg"], "caption": "Figure 1: ..."}]
}
```

- `PAPER_DIR` / `DATE` / `IMAGES_DIR` は `paper_dir` / `date` / `images_dir` フィールドから取得する
- スクリプトは冪等（既存ファイルをスキップする設計）なので、**毎回実行してよい**

---

## HTML 生成

1. `paper_text_path` の `paper_text.txt` を Read する
2. `images` と `captions` フィールドを参照して図を確認する（画像ファイル自体の Read はスキップ）
3. `{paper_dir}/{arxiv_id}.html` を Write で保存する
4. **自己検証**（Write 後に確認）：
   - `ja-only` と `en-only` の出現回数が概ね同数（±3 以内）か
   - `stat-card` がちょうど 4 つあるか
   - `tldr-visual` が概要セクション内に 1 つあるか
   - `</body>` 直前が `<script src="../../assets/layout.js">` のみか
   - 問題があれば該当セクションを修正して再 Write する

---

## HTML 仕様

### `<head>` の必須要素

```html
<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>論文解説: {英語タイトル}</title>
  <link rel="stylesheet" href="../../assets/style.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
    onload="renderMathInElement(document.body, {
      delimiters: [
        {left: '$$', right: '$$', display: true},
        {left: '$', right: '$', display: false}
      ]
    });"></script>
</head>
```

### `<body>` の構造ルール

- **`<body>` 直後には何も書かない**（lang-toggle / back-btn / dark-btn は layout.js が自動注入）
- `<footer>` タグ・copyright は書かない
- `</body>` 直前に `<script src="../../assets/layout.js"></script>` のみ置く
- **`<article>`, `<header>`, `<paper-article>`, `<paper-header>` などの独自タグは絶対に使わない**

### `<body>` の全体構造（必ずこのとおりに書く）

```html
<body>
<div class="hero">
  <div class="hero-inner">...</div>
</div>

<div class="container">
  <section class="section" id="abstract">...</section>
</div>

<div class="container">
  <section class="section" id="method">...</section>
</div>

...

<script src="../../assets/layout.js"></script>
</body>
```

### ページ構成

```
ヒーローセクション → 概要 → 問題設定 → 主な貢献 → 提案手法 → 実験結果 → まとめ
```

各セクションは `<div class="container"><section class="section" id="...">` で囲む。
ヒーローセクションだけは `<div class="hero"><div class="hero-inner">` で囲む。

### 二言語コンテンツ

すべてのテキストを `ja-only` / `en-only` で両言語書く：

```html
<h2><span class="ja-only">概要</span><span class="en-only">Abstract</span></h2>
<div class="ja-only"><p>日本語テキスト</p></div>
<div class="en-only"><p>English text</p></div>
```

---

## ヒーローセクション

```html
<div class="hero">
  <div class="hero-inner">
    <div class="hero-badge">arXiv:{ID} | {分野} | {日付}</div>
    <h1>{英語の原題をそのまま}</h1>
    <div class="subtitle">
      <span class="ja-only">{論文内容を自然な日本語で一行要約}</span>
      <span class="en-only">{One-line English summary}</span>
    </div>
    <div class="hero-meta">
      <span>👤 著者名（所属）</span>
    </div>
    <div class="tags">
      <span class="tag">キーワード1</span>
    </div>
  </div>
</div>
```

## 概要セクション

順番：**paper-info → stats-bar（4枚） → TL;DR ビジュアル → callout**

```html
<div class="container">
  <section class="section" id="abstract">
    <h2><span class="ja-only">概要</span><span class="en-only">Abstract</span></h2>

    <div class="paper-info">
      <span class="arxiv-badge">arXiv<br>{ARXIV_ID}</span>
      <div class="paper-info-text">
        <h3>{英語タイトル}</h3>
        <p>{所属機関} | {分野} | {年}</p>
      </div>
    </div>

    <div class="stats-bar">
      <div class="stat-card">
        <div class="stat-num">XX%</div>
        <div class="stat-label"><span class="ja-only">指標名</span><span class="en-only">Metric</span></div>
      </div>
      <div class="stat-card">
        <div class="stat-num">XX</div>
        <div class="stat-label"><span class="ja-only">指標名</span><span class="en-only">Metric</span></div>
      </div>
      <div class="stat-card">
        <div class="stat-num">XX</div>
        <div class="stat-label"><span class="ja-only">指標名</span><span class="en-only">Metric</span></div>
      </div>
      <div class="stat-card">
        <div class="stat-num">XX</div>
        <div class="stat-label"><span class="ja-only">指標名</span><span class="en-only">Metric</span></div>
      </div>
    </div>

    <!-- TL;DR ビジュアルブロック: 論文の代表的な概要図（Figure 1 や teaser figure）と2〜3文の要約を横並びで表示 -->
    <!-- 適切な概要図が存在しない場合は tldr-figure を省略し tldr-text のみにする -->
    <div class="tldr-visual">
      <div class="tldr-figure">
        <img src="images/{代表図のファイル名}" alt="{図の内容を説明するalt}">
      </div>
      <div class="tldr-text">
        <div class="tldr-badge">TL;DR</div>
        <p class="ja-only">{2〜3文の日本語TL;DR。何を・どうやって・どんな結果かを端的に}</p>
        <p class="en-only">{2-3 sentence English TL;DR. What, how, and key result.}</p>
      </div>
    </div>

    <div class="callout key">
      <div class="callout-title"><span class="ja-only">📌 ポイント</span><span class="en-only">📌 Key Point</span></div>
      <span class="ja-only">日本語の要点</span>
      <span class="en-only">English key point</span>
    </div>
  </section>
</div>
```

### TL;DR 用の代表図の選び方

`captions` リストを参照し、以下の優先順位で選ぶ：
1. "Figure 1" / "teaser" / "overview" / "framework" / "pipeline" と名付けられた図
2. 上記が不明な場合は `images` の先頭ファイル（`images[0]`）
3. 図が一切存在しない場合は `tldr-figure` div ごと省略し `tldr-text` のみ表示

## 問題設定セクション

```html
<div class="problem-grid">
  <div class="problem-card">
    <h4><span class="ja-only">課題名</span><span class="en-only">Problem Name</span></h4>
    <p><span class="ja-only">日本語説明</span><span class="en-only">English description</span></p>
  </div>
</div>
```

## 主な貢献セクション

貢献リストは **必ず `contrib-list` + `contrib-num` パターン**を使う：

```html
<ul class="contrib-list">
  <li>
    <div class="contrib-num">1</div>
    <div>
      <strong><span class="ja-only">貢献タイトル</span><span class="en-only">Contribution Title</span></strong>
      <p><span class="ja-only">詳細説明（1〜2文）</span><span class="en-only">Detailed description</span></p>
    </div>
  </li>
</ul>
```

## callout バリエーション

```html
<div class="callout key"><!-- 重要ポイント（青） --></div>
<div class="callout method"><!-- 手法説明（紫） --></div>
<div class="callout info"><!-- 情報・補足（灰） --></div>
<div class="callout success"><!-- 成果・まとめ（緑） --></div>
```

---

**重要：クラス名の誤りやすい箇所**
- ✅ `stats-bar` / ✅ `stat-card`（内側） / ✅ `stat-num` — ❌ `stat-bar`, `stat-value` は存在しない
- stats-bar の入れ子禁止（内側は `stat-card`）
- `<div class="container">` で各セクションを囲む

## 提案手法・実験・まとめセクション

- 図は `<div class="figure"><img src="images/fig-XX.jpg" alt="..."><div class="figure-caption">...</div></div>`
- 数式は `<div class="math-block">$$...$$</div>`
- テーブルは `<div class="table-wrapper"><table>` で `highlight-row` クラスでハイライト

---

## meta.json の生成と index 更新

HTML 生成完了後、`$PAPER_DIR/meta.json` を Write ツールで作成する。

```json
{
  "id": "{ARXIV_ID}",
  "title": "{英語タイトル}",
  "subtitle_ja": "{abstractの第1文を40字以内に要約した日本語}",
  "subtitle_en": "{One-line English summary within 100 chars}",
  "date": "YYYY-MM-DD",
  "date_ja": "YYYY年M月D日",
  "date_en": "Mon DD, YYYY",
  "thumbnail": "images/{images[0]}（imagesが空なら 'images/thumbnail.png'）",
  "tags": ["英語キーワード3〜6件（手法名・タスク名・分野名）"],
  "card_tags": [
    {"label": "日本語タグ（tagsを和訳、先頭2〜3件）"},
    {"label": "タグB", "type": "alt"},
    {"label": "タグC", "type": "neutral"}
  ],
  "search_extra": "著者名 略称 関連用語をスペース区切り（日英混在可）"
}
```

meta.json 作成後、以下を実行：

```bash
python3 "$SCRIPT_DIR/build_index.py"
```

---

## 注意事項

- **title は必ず `論文解説: ` で始める**
- **`<footer>` タグ・copyright は書かない**
- **stats-bar はちょうど4枚**
- すべてのテキストを `ja-only` / `en-only` で両言語書く
- HTML を書いたら必ず `Write` ツールで保存する

---

## 日本語文章スタイル方針

### 大原則：英語の構造を日本語に持ち込まない

英語論文を読んで日本語に書き直すとき、英語の語順・構文をそのまま移植すると「直訳調」になる。
**英語の文を頭の中で日本語に翻訳するのではなく、内容を理解した上で日本語として一から書く。**

### 技術用語は英語のままにする

**基本方針：日本語での用例が豊富で一般的に通用している用語だけ日本語にする。それ以外は英語のまま使う。**

**日本語にしてよい用語の目安（この程度の有名度のみ）：**
- 勾配降下法、再構成誤差、損失関数、過学習、正規化、畳み込み、回帰、分類
- ニュートン法、最小二乗法、主成分分析のような古典的手法名
- 点群、メッシュ、法線ベクトルのような一般的な3D用語

**英語のままにすべき用語（日本語に訳さない）：**
- 論文内で新しく定義・命名された概念・手法名（その論文固有の用語）
- flow matching, diffusion model, attention, transformer, tokenizer, encoder, decoder など、英語のままで業界標準となっている深層学習用語
- velocity field, occupancy grid, canonical frame, watertight mesh など、英語で書いた方が意味が明確な用語
- SDF / KNN / DiT / NeRF / LoRA などの略語・固有名詞

**判断基準：** 「日本語に訳して検索した場合に、その訳語で十分な用例が見つかるか？」を自問する。見つからないなら英語のまま使う。

**文中での使い方の例：**
- ✅ 「flow matching で velocity field を学習し、形状を復元する」
- ✅ 「encoder が surface light field をトークン化する」
- ❌ 「フロー・マッチングで速度場を学習し、幾何を復元する」
- ❌ 「エンコーダが表面ライトフィールドをトークン化する」

### 直訳になりやすいパターンと自然な書き方

| 直訳調（避ける） | 自然な日本語 |
|---|---|
| 「我々は〜を提案する」 | 「〜を提案した」「〜を開発した」 |
| 「〜することを可能にする」 | 「〜できる」「〜できるようになる」 |
| 「〜に対して有効であることを示した」 | 「〜で効果を確認した」 |
| 「〜という課題が存在する」 | 「〜という問題がある」 |
| 「本手法はXにおいてYを達成する」 | 「本手法はXでYを達成した」 |
| 「〜の観点から」 | 「〜から見ると」「〜の面では」 |
| 「〜に基づいて」 | 「〜をもとに」「〜から」 |
| 「精度の向上を実現した」 | 「精度が上がった」「精度が〇〇%改善した」 |
| 「適用することが可能である」 | 「使える」「適用できる」 |
| 「効果的に機能する」 | 「うまく機能する」「よく効く」 |

### 避けるべき語彙・表現

- **AI語彙**：「革新的」「画期的」「重要な」「非常に」「さまざまな」「特筆すべき」「シームレス」「ロバスト」（技術用語として使う場合を除く）
- **過剰な動名詞**：「〜することにより」「〜することで」を連続させない
- **冗長な結論文**：「本研究は〜に貢献する」「今後の研究への示唆を与える」「〜が期待される」
- **ダッシュ（—）の多用**：括弧または別文にする
- **三点セット**：「速く、正確で、効率的」のような形容詞の羅列
- **過剰なヘッジング**：「〜かもしれない」「〜の可能性がある」を乱発しない
- **太字の機械的多用**：初出の専門用語と重要な数値のみに限る
- **接続詞の乱用**：「また」「さらに」「一方」を段落の頭に毎回置かない
- **無理な和訳カタカナ語**：「フロー・マッチング」→ flow matching、「ベロシティ・フィールド」→ velocity field のように、英語のままにする

### 自然な日本語の書き方

- **一文は短く**。40〜60字を目安に区切る。英語の関係節は別文にする
- **具体的な数字と事実で書く**（「精度が向上した」ではなく「Top-1精度が84.5%に達した」）
- **主語を明示する**。「これは」「それは」を使いすぎず、何のことか明確にする
- **受動態を減らす**。「〜が提案された」より「著者らは〜を提案した」の方が読みやすい
- **和語・漢語を適切に使い分ける**。硬い文体が続く場合は和語を混ぜて読みやすくする
- **著者の主張と解説者の解釈を混同しない**。「著者らは〜と主張している」と「〜と言える」を区別する
- **セルフ監査**：書いた後、上記の避けるべきパターンが入っていないか確認してから出力する。特に「英語技術用語をカタカナ長文に訳していないか」を必ず確認する
