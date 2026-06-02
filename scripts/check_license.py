#!/usr/bin/env python3
"""
check_license.py — arXiv 論文のライセンスを確認するスクリプト

使用方法:
    python3 check_license.py ARXIV_ID [PAPER_DIR]

出力 (stdout):
    LICENSE_URL: <url>
    LICENSE_TYPE: <readable name>
    LICENSE_STATUS: free|restricted

    free       = CC BY / BY-SA / BY-NC / BY-NC-SA / CC0 → 転載・再配布OK
    restricted = arXiv非独占 / CC BY-ND / CC BY-NC-ND / 不明 → 図の転載制限あり

終了コード:
    0 = 成功（license.json も PAPER_DIR に保存）
    1 = 取得失敗
"""

import sys
import re
import json
import urllib.request
import urllib.error
from pathlib import Path

# ---- 転載OK ライセンス ------------------------------------------------
FREE_LICENSES = {
    'creativecommons.org/licenses/by/4':       'CC BY 4.0',
    'creativecommons.org/licenses/by-sa/4':    'CC BY-SA 4.0',
    'creativecommons.org/licenses/by-nc/4':    'CC BY-NC 4.0',
    'creativecommons.org/licenses/by-nc-sa/4': 'CC BY-NC-SA 4.0',
    'creativecommons.org/publicdomain/zero/':  'CC0 (Public Domain)',
    # バージョン表記なし（古いエントリ用）
    'creativecommons.org/licenses/by/':        'CC BY',
    'creativecommons.org/licenses/by-sa/':     'CC BY-SA',
    'creativecommons.org/licenses/by-nc/':     'CC BY-NC',
    'creativecommons.org/licenses/by-nc-sa/':  'CC BY-NC-SA',
}

# ---- 転載制限ライセンス -----------------------------------------------
RESTRICTED_LICENSES = {
    'arxiv.org/licenses/nonexclusive-distrib/': 'arXiv Non-Exclusive',
    'creativecommons.org/licenses/by-nd/':       'CC BY-ND',
    'creativecommons.org/licenses/by-nc-nd/':    'CC BY-NC-ND',
}

LICENSE_DISPLAY = {
    'CC BY 4.0':           '本論文は CC BY 4.0 ライセンスのもとで公開されています（商用・改変・再配布可）。',
    'CC BY-SA 4.0':        '本論文は CC BY-SA 4.0 ライセンスのもとで公開されています（同一ライセンスでの再配布可）。',
    'CC BY-NC 4.0':        '本論文は CC BY-NC 4.0 ライセンスのもとで公開されています（非商用の再配布可）。',
    'CC BY-NC-SA 4.0':     '本論文は CC BY-NC-SA 4.0 ライセンスのもとで公開されています（非商用・同一ライセンスでの再配布可）。',
    'CC0 (Public Domain)': '本論文はパブリックドメイン（CC0）として公開されています。',
    'CC BY':               '本論文は CC BY ライセンスのもとで公開されています。',
    'CC BY-SA':            '本論文は CC BY-SA ライセンスのもとで公開されています。',
    'CC BY-NC':            '本論文は CC BY-NC ライセンスのもとで公開されています（非商用の再配布可）。',
    'CC BY-NC-SA':         '本論文は CC BY-NC-SA ライセンスのもとで公開されています。',
    'arXiv Non-Exclusive': '本論文は arXiv 非独占配布ライセンスのもとで公開されています。図の転載には著者の許諾が必要です。',
    'CC BY-ND':            '本論文は CC BY-ND ライセンスのもとで公開されています（改変物の配布不可）。',
    'CC BY-NC-ND':         '本論文は CC BY-NC-ND ライセンスのもとで公開されています（非商用・改変物の配布不可）。',
}


def get_license(arxiv_id: str) -> dict:
    """arXiv 概要ページから abs-license div のリンクを取得する。"""
    url = f'https://arxiv.org/abs/{arxiv_id}'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'TansaArxivBot/1.0'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            html = resp.read().decode('utf-8', errors='replace')
    except Exception as e:
        return {'error': str(e)}

    # <div class="abs-license"><a href="LICENSE_URL" ...>
    m = re.search(r'class="abs-license"[^>]*>.*?href="([^"]+)"', html, re.DOTALL)
    if not m:
        return {'url': '', 'type': 'Unknown', 'status': 'restricted',
                'display': 'ライセンス情報が見つかりませんでした。図の転載には著者許諾が必要です。'}

    license_url = m.group(1)

    # free の判定（より具体的なパターンを先にチェック）
    for pattern, name in FREE_LICENSES.items():
        if pattern in license_url:
            return {'url': license_url, 'type': name, 'status': 'free',
                    'display': LICENSE_DISPLAY.get(name, f'{name} ライセンスのもとで公開されています。')}

    # restricted の判定
    for pattern, name in RESTRICTED_LICENSES.items():
        if pattern in license_url:
            return {'url': license_url, 'type': name, 'status': 'restricted',
                    'display': LICENSE_DISPLAY.get(name, f'{name} — 図の転載には著者許諾が必要です。')}

    # 未知のライセンスは安全側に
    return {'url': license_url, 'type': 'Unknown', 'status': 'restricted',
            'display': f'ライセンス: {license_url} — 転載には著者許諾が必要です。'}


def main():
    if len(sys.argv) < 2:
        print('Usage: check_license.py ARXIV_ID [PAPER_DIR]', file=sys.stderr)
        sys.exit(1)

    arxiv_id = sys.argv[1]
    paper_dir = Path(sys.argv[2]) if len(sys.argv) >= 3 else None

    result = get_license(arxiv_id)

    if 'error' in result:
        print(f'警告: ライセンス取得エラー ({result["error"]})', file=sys.stderr)
        result = {'url': '', 'type': 'Unknown', 'status': 'restricted',
                  'display': 'ライセンス取得失敗。図の転載には著者許諾が必要です。'}

    print(f'LICENSE_URL: {result["url"]}')
    print(f'LICENSE_TYPE: {result["type"]}')
    print(f'LICENSE_STATUS: {result["status"]}')

    if paper_dir:
        paper_dir.mkdir(parents=True, exist_ok=True)
        out = paper_dir / 'license.json'
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f'保存: {out}', file=sys.stderr)

    sys.exit(0)


if __name__ == '__main__':
    main()
