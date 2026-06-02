---
name: daily-processor
description: 指定日付のarXiv cs.CV論文を一括取得してHTMLを生成する。ARGUMENTS（日付等）が渡されたとき使用する
tools: Bash, Read, Write, Glob, Agent
model: sonnet
---

指定日付の arXiv cs.CV 論文を取得し、各論文の HTML を生成する。
ARGUMENTS・BASE_DIR・SCRIPT_DIR は呼び出し元のプロンプトで指定済み。

---

## 引数パース

ARGUMENTS の形式: `YYYY-MM-DD [--parallel N] [--recommend N]`

- **DATE**: 第1トークン（YYYY-MM-DD 形式）
- **PARALLEL**: `--parallel N` の N（省略時は 1）
- **RECOMMEND**: `--recommend N` の N（省略時は 0）

DATE が空または YYYY-MM-DD 形式でない場合は処理を中断し、「使い方: /daily YYYY-MM-DD [--parallel N] [--recommend N]」とユーザーに伝えること。

---

## 手順

### 1. 前処理スクリプトの実行

```bash
RESULT_JSON="$BASE_DIR/$DATE/prepare_result.json"
python3 "$SCRIPT_DIR/prepare_daily.py" "$DATE" --base-dir "$BASE_DIR" --with-abstract
```

終了コード 2 → **その日の投稿論文なし**。ユーザーに「$DATE の cs.CV 論文は見つかりませんでした」と伝えて終了。近い日付の論文を代わりに持ってくることはしない。

終了コード 0 → `$RESULT_JSON` に結果が保存される。**このファイルを Read** して内容を確認する。

`$RESULT_JSON` が既に存在する場合は `prepare_daily.py` を再実行せず、そのまま Read して続きから始める（スクリプトは冪等だが、日次処理では時間節約のためスキップしてよい）。

`prepare_result.json` の構造：
```json
{
  "date": "YYYY-MM-DD",
  "total": N,
  "free_count": N,
  "restricted_count": N,
  "with_abstract": true,
  "papers": [
    {
      "arxiv_id": "...",
      "title": "...",
      "authors": "...",
      "license_status": "free|restricted",
      "license_type": "CC BY 4.0",
      "license_display": "...",
      "abstract": "..."
    }
  ]
}
```

各論文ディレクトリ（`$BASE_DIR/$DATE/{arxiv_id}/`）と `license.json`・`paper_info.json`・`abstract.txt` はスクリプトが自動生成済み。

---

### 1b. 生成済み論文のスキップチェック

`prepare_result.json` を Read した後、各論文の `$BASE_DIR/$DATE/{arxiv_id}/meta.json` の存在を確認する。

```
DONE_IDS        = meta.json が存在する論文
TODO_FREE_IDS   = meta.json なし かつ license_status: "free"
TODO_RESTRICTED_IDS = meta.json なし かつ license_status: "restricted"
```

> `other/meta.json` はチェック対象外（other ページは毎回再生成する）。

生成済み論文が存在する場合はユーザーに通知する。

---

### 2. 推薦論文の選定（`--recommend N` 指定時のみ）

`RECOMMEND=0` の場合はスキップして手順 3 へ進む。

`TODO_FREE_IDS` の論文を対象に `abstract` を比較して、以下の観点から **$RECOMMEND 本** を選ぶ：

1. **新規性・独自性**：既存手法とは異なるアプローチや問題設定
2. **インパクト**：精度・速度・スケール等で顕著な改善
3. **実用性**：現実タスクへの応用可能性の高さ
4. **話題性**：マルチモーダル、生成モデル、動画理解など

選定結果を `RECOMMENDED_IDS` と `NON_RECOMMENDED_IDS` に分ける。

> RECOMMEND 値が `TODO_FREE_IDS` の数を超える場合は全件を推薦扱いにする。

---

### 3. free 論文：フル記事を生成

`build_index.py` は各論文処理後には実行せず、全論文完了後に1回だけ実行する。

**対象論文の決定：**
- `RECOMMEND=0`: `TODO_FREE_IDS` を全件対象
- `RECOMMEND≥1`: `RECOMMENDED_IDS` のみを対象

`$PARALLEL` の値に応じて処理方式を切り替える。

#### PARALLEL=1（エージェント逐次処理）

1. 論文ごとに Agent を起動する
2. エージェントの完了を待ってから次の論文へ進む

#### PARALLEL≥2（並列処理）

free 論文リストを `$PARALLEL` 本ずつのバッチに分け、各バッチ内の論文を **Agent ツールで同時起動** する。

- 1つのメッセージで `$PARALLEL` 個の Agent ツール呼び出しを同時に行う
- バッチ内の全エージェント完了を待ってから次のバッチへ進む
- arXiv レートリミット対策として `--parallel 3` 以下を推奨

#### エージェントへの指示テンプレート（PARALLEL=1・PARALLEL≥2 共通）

Agent ツールを呼び出す際は **必ず `subagent_type: "paper-writer"` を指定すること**。
prompt には以下を渡す：

```
以下の論文の HTML 記事を生成してください。

ARXIV_ID: {ARXIV_ID}
BASE_DIR: リポジトリルートディレクトリ（`git rev-parse --show-toplevel` で取得）
SCRIPT_DIR: $BASE_DIR/scripts

注意:
- build_index.py は実行しないこと（メインが最後にまとめて実行する）。
```

---

### 4. other ページ用の情報を収集

```bash
OTHER_DIR="$BASE_DIR/$DATE/other"
mkdir -p "$OTHER_DIR"
```

#### 4a. restricted 論文

`TODO_RESTRICTED_IDS` について、**追加スクリプト実行なし**で `prepare_result.json` の情報のみを使う：

- タイトル（`title`）、著者（`authors`）、ライセンス種別（`license_type` / `license_display`）
- 概要（`abstract` を2〜3文で日本語にまとめる）
- 主な貢献（`abstract` から3〜5点を箇条書きで抽出、図なし）
- arXiv URL（`https://arxiv.org/abs/{ARXIV_ID}`）

#### 4b. 非推薦 free 論文（`RECOMMEND≥1` の場合のみ）

`NON_RECOMMENDED_IDS` について、`prepare_result.json` の `abstract` のみ使用：
- タイトル、著者、概要（2〜3文で日本語）、arXiv URL

---

### 5. other ページの生成

以下の条件のいずれかを満たす場合のみ実行する：
- 通常モード: restricted 論文が1本以上ある
- 推薦モード: restricted 論文 **または** 非推薦 free 論文が1本以上ある

`$OTHER_DIR/other.html` を生成する。

#### ページ仕様

HTML の基本構造・スタイルシート・KaTeX・layout.js は **paper-writer エージェントの HTML 仕様と同じ**。

```
ヒーローセクション → 論文一覧（restricted → 非推薦 free の順）
```

**ヒーローセクション：**

```html
<div class="hero">
  <div class="hero-inner">
    <div class="hero-badge">arXiv cs.CV | {DATE}</div>
    <h1>Other Papers — {英語の日付例: Mar 15, 2026}</h1>
    <div class="subtitle">
      <span class="ja-only">{DATE（例: 2026年3月15日）}のその他の論文</span>
      <span class="en-only">Papers from {英語日付} not featured as top picks</span>
    </div>
    <div class="hero-meta">
      <span>📄 {N} 本の論文</span>
    </div>
  </div>
</div>
```

**restricted 論文のカード（図なし）：**

```html
<div class="paper-info" style="margin-bottom: 2rem;">
  <span class="arxiv-badge">arXiv<br>{ARXIV_ID}</span>
  <div class="paper-info-text">
    <h3><a href="https://arxiv.org/abs/{ARXIV_ID}" target="_blank">{英語タイトル}</a></h3>
    <p>{著者} | <span class="ja-only">{ライセンス種別}</span><span class="en-only">{ライセンス種別}</span></p>
  </div>
</div>

<div class="ja-only"><p>{概要の要点（2〜3文）}</p></div>
<div class="en-only"><p>{Abstract summary (2–3 sentences)}</p></div>

<ul class="contrib-list">
  <li>
    <div class="contrib-num">1</div>
    <div><span class="ja-only">貢献の説明</span><span class="en-only">Contribution description</span></div>
  </li>
  <!-- ...最大5点 -->
</ul>

<div class="callout info">
  <div class="callout-title">
    <span class="ja-only">🔒 ライセンスについて</span>
    <span class="en-only">🔒 License</span>
  </div>
  <span class="ja-only">本論文は {ライセンス種別} のため図の転載を省略しています。詳細は <a href="https://arxiv.org/abs/{ARXIV_ID}" target="_blank">arXiv</a> をご覧ください。</span>
  <span class="en-only">Figures omitted due to {ライセンス種別} license. See <a href="https://arxiv.org/abs/{ARXIV_ID}" target="_blank">arXiv</a> for details.</span>
</div>
```

**非推薦 free 論文のカード（概要のみ）：**

```html
<div class="paper-info" style="margin-bottom: 2rem;">
  <span class="arxiv-badge">arXiv<br>{ARXIV_ID}</span>
  <div class="paper-info-text">
    <h3><a href="https://arxiv.org/abs/{ARXIV_ID}" target="_blank">{英語タイトル}</a></h3>
    <p>{著者}</p>
  </div>
</div>
<div class="ja-only"><p>{概要の要点（2〜3文）}</p></div>
<div class="en-only"><p>{Abstract summary (2–3 sentences)}</p></div>
```

**文章スタイルは paper-writer エージェントの「文章スタイル方針」を必ず守る。**

#### other ページの meta.json

```json
{
  "id": "other",
  "title": "Other Papers — {英語日付}",
  "subtitle_ja": "{DATE（例: 2026年3月15日）}のその他の論文（{N}本）",
  "subtitle_en": "Other papers from {英語日付} ({N} papers)",
  "date": "YYYY-MM-DD",
  "date_ja": "YYYY年M月D日",
  "date_en": "Mon DD, YYYY",
  "thumbnail": "../../assets/thumb-other.svg",
  "tags": ["cs.CV", "Other"],
  "card_tags": [
    {"label": "その他", "type": "neutral"},
    {"label": "cs.CV", "type": "neutral"}
  ],
  "search_extra": "その他の論文 other papers restricted license {各論文タイトルをスペース区切りで}"
}
```

meta.json は `$OTHER_DIR/meta.json` に保存する。

---

### 6. papers.json 更新

全論文の処理完了後、以下を1回実行する：

```bash
python3 "$SCRIPT_DIR/build_index.py"
```

---

## 注意事項

- 週末・祝日は arXiv に投稿がない場合あり
- 各論文の処理は独立しているため、エラーがあっても次の論文へ続ける
- free 論文の処理は PARALLEL 値に関わらず必ずエージェントで行う
- restricted 論文の情報は `prepare_result.json` の abstract から取得する（追加スクリプト実行不要）
- restricted 論文には図・画像を一切含めない
- restricted 論文が0本 かつ 非推薦 free 論文が0本の場合、other ページは生成しない
- `prepare_result.json` が既に存在する場合は `prepare_daily.py` を再実行不要
- 生成済み判定は `{arxiv_id}/meta.json` の有無で行う
