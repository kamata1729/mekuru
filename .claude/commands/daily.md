# arXiv 日次論文 一括 HTML 生成

`$ARGUMENTS` を trim した値が空の場合は Agent ツールを呼び出さず、「使い方: /daily YYYY-MM-DD [--parallel N] [--recommend N]（例: /daily 2025-04-01）」とユーザーに返すこと。

`subagent_type: "daily-processor"` を指定して Agent ツールを呼び出すこと。
このスキル自体では何も実行しないこと。

以下の内容を prompt として渡す：

ARGUMENTS: $ARGUMENTS
BASE_DIR: このリポジトリのルートディレクトリ（Bash で `git rev-parse --show-toplevel` を実行して取得すること）
SCRIPT_DIR: BASE_DIR/scripts
