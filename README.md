# require_management

GitHub リポジトリ上で要求管理を行うためのリポジトリ。

## 目的別の入口

| やりたいこと | 最初に開くもの |
|---|---|
| 要求やテストを探す | [全記録の索引](knowledge/index.md) ・ [最初の要求をたどる](docs/getting-started.md) |
| 記録を作成・変更する | [運用規約](docs/conventions.md) ・ [テンプレート](templates/) |
| ツールを開発する | [構造の解説](docs/architecture.md) ・ [ロードマップ](docs/roadmap.md) |
| AI と共同作業する | [作業案内](AGENTS.md) |
| 機械から処理する | [メタモデル](schemas/metamodel.json) ・ [入力スキーマ](schemas/frontmatter.schema.json) ・ [出力スキーマ](schemas/trace-v1.schema.json) |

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
| `scripts/catalog.py` | テンプレートの検査、索引と入力スキーマの生成（`--check` で差分検査） |
| `templates/` | 各種別のテンプレート |
| `docs/conventions.md` | OKF との対応、ID 体系、frontmatter、状態、リンク、変更管理、ベースラインの規約 |
| `scripts/trace.py` | 検証（`check`）、リンク同期（`sync`）、トレーサビリティ表（`matrix`）、ビューアの生成（`build`、読み取り専用）と編集つきビューアの起動（`serve`） |
| `vendor/mermaid/` | ビューアが図を描画するために HTML へ埋め込む Mermaid のライブラリ（改変しない。版・出所・SHA-256 は README） |
| `tests/` | `scripts/trace.py` の単体テスト（`test_trace.py`）と結合テスト（`test_integration.py`。別プロセスで実コマンドを実行）。Schema 試験には jsonschema を使用。結果は `knowledge/unit-tests/`・`integration-tests/` に記録 |

```bash
python3 scripts/trace.py check
python3 scripts/trace.py lint      # 構造検査、Must のテスト漏れ、曖昧語の確認
python3 scripts/trace.py lint json # 指摘を JSON 配列で取得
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

## レビュー資料とJSONの出力

[ロードマップ](docs/roadmap.md) に実装状況と次の完了条件をまとめています。

```bash
mkdir -p site
python3 scripts/trace.py export markdown > site/review.md
python3 scripts/trace.py export json > site/trace.json
```

- Markdown は目的・要求・要件・受入テスト・システムテストを種別ごとにまとめます。「記録なし」は対応する ID がないことを示します。テストの合否は各記録の状態と本文で確認してください。
- JSON は `schema_version` が 1 の形式です。`items` に全記録の ID・種別・題名・業務状態・本文・バンドル内の相対パスを収録します。`fields` は `x-rm-` を除いた属性です。本文から自動生成の関連リンク欄を除きます。
- `edges` の `s` は始点、`t` は終点です。`kind` が `trace` なら上位から下位を指し、元の参照値を `ref` に残します。`related` と `affects` は記述元から参照先を指します。
- 両形式とも `--root knowledge` などで対象を変更できます。検査エラー時は標準エラーに報告し、標準出力は空で終了コードは 1 です。シェルの `>` は既存ファイルを先に空にするため、保存済みの出力を残す場合は別名を指定してください。共有前に本文・担当者・証跡などの公開範囲を確認してください。

## JSON Schema と受入条件

[JSON Schema v1](schemas/trace-v1.schema.json)（Draft 2020-12）で出力の構造を検証できます。ID の重複や参照先の存在は `trace.py check` で検査します。[受入条件と数値要件の書き方](docs/conventions.md#受入条件と数値要件) に沿って記入すると、Markdown と HTML にも表示されます。

```bash
# 数値要件の判定方法を確認
python3 scripts/trace.py evaluate --help

# Schema 試験を含む全テスト
uv run --with jsonschema==4.25.1 python -m unittest discover -s tests
```

`evaluate` の終了コードは合格が 0、不合格が 1、測定値不足や単位違いなどの判定不能が 2 です。検証結果の登録や受入承認は行いません。通常の CLI は標準ライブラリのみで動作します。テスト環境に jsonschema がない場合、Schema 試験だけスキップします。


## Requirements Lint

[要求品質の静的解析](docs/conventions.md#要求品質の静的解析) では、Must の要求に受入テスト、Must の要件にシステムテストがあるかを検査します。曖昧語はレビュー用の警告です。GitHub Actions は正本を検査し、指摘をファイルの該当行に注釈として出力します。警告だけならジョブは成功します。

## Git の変更影響分析

```bash
# 直近のコミットで変わった記録、影響を受ける要求、再検証候補
python3 scripts/trace.py impact HEAD~1 HEAD

# main との分岐点からの全件を JSON で取得
python3 scripts/trace.py impact "$(git merge-base main HEAD)" HEAD --format json
```

[変更影響の判定方法](docs/conventions.md#git-の変更影響分析) に従い、削除された関係は旧版から追跡します。未コミットの変更は含みません。PR では GitHub Actions の Summary で確認できます。

## テストを実行して証跡を確認する

```bash
uv run --with jsonschema==4.25.1 python -B scripts/verify.py
python3 scripts/trace.py progress --evidence artifacts/evidence.json
python3 scripts/trace.py build --evidence artifacts/evidence.json
```

[自動検証証跡](docs/conventions.md#自動検証証跡) を付けてビルドすると、HTML の「実装状況」と各 UT・IT の詳細で、実行結果と現在の判定を確認できます。既定の出力先は `site/index.html` です。受入の承認や管理記録の状態は変わりません。
