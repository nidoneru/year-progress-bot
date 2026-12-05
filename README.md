## この bot について

- 投稿先: [@yearprogress_jp](https://x.com/yearprogress_jp)
- 投稿内容: 「○年は ○% 経過」「残り○日です」の2行（画像付き）
- 実行: GitHub Actions（6時間ごと）。% が増えたときだけ投稿します。1% は約3.65日なので、年100回ほどの投稿になります。
- % は日数ベースです。その日が年の何日目かで計算し、日付が変わると切り替わります（12月31日は 100%）。
- 投稿は [Buffer](https://buffer.com) の API 経由です。API キーは GitHub Secrets に登録します（リポジトリには入れません）。
- バーの画像は `images/` に生成し、先に commit してから、その commit の raw URL を Buffer に渡します（Buffer の API は画像アップロードを受け付けず、公開 URL を参照する方式のため）。
- 投稿済みの % は `state.json` に記録します。年が変わると自動でリセットされます。

バー画像の文字はすべて、しっぽり明朝 Bold で描いています（`ShipporiMincho-Bold.ttf`、[SIL Open Font License 1.1](https://spdx.org/licenses/OFL-1.1.html)）。アカウントのプロフィールアイコンとヘッダーの「年」も、同じフォントです。
