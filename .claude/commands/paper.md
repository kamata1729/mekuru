# arXiv 論文 HTML 生成

`$ARGUMENTS` を trim した値が空の場合は Agent ツールを呼び出さず、「使い方: /paper <arXiv ID>（例: /paper 2504.01234）」とユーザーに返すこと。

`subagent_type: "paper-writer"` を指定して Agent ツールを呼び出すこと。
このスキル自体では何も実行しないこと。

以下の内容を prompt として渡す：

ARXIV_ID: $ARGUMENTS
BASE_DIR: このリポジトリのルートディレクトリ（Bash で `git rev-parse --show-toplevel` を実行して取得すること）
SCRIPT_DIR: BASE_DIR/scripts
