# require_management

GitHub リポジトリ上で要求管理を行うためのリポジトリ。

## 目的

- 要求のバージョン管理（Git の履歴で変更を追跡する）
- 要求のトレーサビリティ確保（要求 → 要件 → 設計 → テストなどの紐付け）
- 既存の要求管理ツールは使わず、本リポジトリ上で仕組みを構築する

## 参考資料

- IPA「要求管理ハンドブック」
  https://www.ipa.go.jp/digital/kaihatsu/rqr7mi000000f5up-att/req-mgmt-hb.pdf

## 構成

知識ベースは [OKF（Open Knowledge Format）v0.3](https://github.com/open-knowledge-format/open-knowledge-format/blob/main/SPEC.md) のバンドルとして `knowledge/` に置く。

| パス | 内容 |
|------|------|
| `knowledge/` | OKF バンドルのルート（`index.md` で `okf_version` を宣言） |
| `knowledge/` 配下の各ディレクトリ | 要望記録 / 目的 / 要求 / 要件 / 基本設計 / 詳細設計 / コード / コードレビュー / 単体・結合・システム・受入テスト / 変更記録（1 件 1 ファイルの Markdown + frontmatter） |
| `templates/` | 各種別のテンプレート |
| `docs/conventions.md` | OKF との対応、ID 体系、frontmatter、状態、リンク、変更管理、ベースラインの規約 |
| `scripts/trace.py` | 検証（`check`）、リンク同期（`sync`）、トレーサビリティ表（`matrix`）、ビューアの生成（`build`、読み取り専用）と編集つきビューアの起動（`serve`） |
| `vendor/mermaid/` | ビューアが図を描画するために HTML へ埋め込む Mermaid のライブラリ（改変しない。版・出所・SHA-256 は README） |
| `tests/` | `scripts/trace.py` の単体テスト（`test_trace.py`）と結合テスト（`test_integration.py`。別プロセスで実コマンドを実行）。標準ライブラリの unittest のみ。結果は `knowledge/unit-tests/`・`integration-tests/` に記録 |
| `examples/` | 動作確認用のサンプルバンドル（`examples/feedback-tool`＝社内フィードバックツールのダミー、`examples/inquiry`。`--root examples/feedback-tool` のように指定して実行） |

```bash
python3 scripts/trace.py check
python3 scripts/trace.py sync
python3 scripts/trace.py matrix
python3 scripts/trace.py progress # 要件ごとの実装状況・検証状況と、V 字の各段の充足
python3 scripts/trace.py build   # site/index.html を生成してブラウザで開く（読み取り専用・共有用）。検証エラーがあると何も出さずに終了する（警告だけにするなら --allow-errors）
python3 scripts/trace.py serve   # 編集機能つきビューアを http://127.0.0.1:8765/ で起動
python3 -m unittest discover -s tests -v   # 単体テストと結合テストを実行
```

## 方針

- 正本は Markdown の frontmatter。版管理は Git、ベースラインは Git タグで表す
- OKF の標準キー（`type` `title` `status`）以外の独自キーは `x-rm-` 接頭辞を付ける
- V 字モデル（要求↔受入テスト、要件↔システムテスト、基本設計↔結合テスト、詳細設計↔単体テスト、コード↔コードレビュー）で管理し、リンクは前後の段にだけ張る
- frontmatter のリンクは下位から上位への 1 方向のみ記述し、本文の OKF リンクは `sync` が自動生成する
- ReqIF への書き出しは、交換が必要になった時点で追加する
