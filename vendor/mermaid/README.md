# Mermaid（同梱ライブラリ）

ビューアが本文中の Mermaid の図を描画するために、HTML へ埋め込むライブラリ。

| 項目 | 内容 |
|------|------|
| 名前 | mermaid（`dist/mermaid.min.js`） |
| 版 | 11.17.2 |
| ライセンス | MIT（`LICENSE`） |
| 配布元 | npm の `mermaid` パッケージ |
| SHA-256 | `581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8` |
| 入手方法 | この PC の npx キャッシュ（`~/.npm/_npx/*/node_modules/mermaid`）にあった同名のファイルをコピーした。2 つの別のキャッシュで SHA-256 が一致していた。ネットワークからは取得していない |

## 扱い

- 改変しない。`SHA256` ファイルと一致することを、単体テストが検査する。
- 更新するときは、npm の公式パッケージから新しい版を入手して置き換え、版・SHA-256 をここと `SHA256` に書く。
- ビューアの HTML に埋め込み、Content-Security-Policy にそのハッシュを指定する（`scripts/trace.py` の `html_csp`）。外部のネットワークには接続しない。
