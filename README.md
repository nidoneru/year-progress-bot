# year-progress-bot

年の経過を「🗓️ ○年は ○% 経過 ⏳」とプログレスバーの画像で X に自動投稿する bot です。

- 投稿先: [@yearprogress_jp](https://x.com/yearprogress_jp)
- 実行: GitHub Actions（6時間ごと）。% が増えたときだけ投稿します。1% は約3.65日なので、年100回ほどの投稿になります。
- % は日数ベースです。その日が年の何日目かで計算し、日付が変わると切り替わります（12月31日は 100%）。
- 投稿は [Buffer](https://buffer.com) の API 経由です。API キーは GitHub Secrets の `BUFFER_API_KEY` に登録します（リポジトリには入れません）。
- バーの画像は `images/` に生成し、先に commit してから、その commit の raw URL を Buffer に渡します（Buffer の API は画像アップロードを受け付けず、公開 URL を参照する方式のため）。
- 投稿済みの % は `state.json` に記録します。年が変わると自動でリセットされます。

手動実行（Actions の workflow_dispatch）には2つのモードがあります。

- `check`: API キーとチャンネルの確認だけ。投稿しません。
- `run`: 通常の投稿処理。

画像の「年」と数字は、しっぽり明朝 Bold で描いています（`ShipporiMincho-Bold.ttf`、[SIL Open Font License 1.1](https://spdx.org/licenses/OFL-1.1.html)）。
