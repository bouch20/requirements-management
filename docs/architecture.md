# 要求管理の構造

| 目的 | 編集対象 | 利用方法 |
|---|---|---|
| 要求・要件を管理する | `knowledge/<種別>/<ID>.md` | 本文を読み、frontmatter で状態・関連先をたどる |
| 管理の型を定義する | [メタモデル](../schemas/metamodel.json)・[テンプレート](../templates/) | 種別の接頭辞からディレクトリ、親、必須属性を引く |
| ツールを変更する | [scripts](../scripts/)・[tests](../tests/) | Python の実装と実行可能なテストを更新する |
| 共有・連携する | 元記録を直して再生成する | `site/` の HTML、Markdown、JSON を利用する |

例えば `knowledge/code/` に置くのは実装の説明とファイル・シンボルへの参照。実際の処理は `scripts/` にある。同様に `knowledge/unit-tests/` と `knowledge/integration-tests/` はテストの管理記録で、実行コードは `tests/` にある。

## 機械から利用する

[メタモデル](../schemas/metamodel.json) の版は `version` で識別する。各 `kinds` のキーが ID 接頭辞。共通の `common_required` と各種別の `required` を合わせ、各キーに `x-rm-` を付ける。親の参照には `link` と `parent` を使う。構造化条件や承認・参照の業務ルールは [trace.py](../scripts/trace.py) にある。新しい種別では、出力スキーマや画面・集計の対応も確認する。

- [入力スキーマ](../schemas/frontmatter.schema.json) は Markdown を `trace.parse` で解析した先頭の辞書に適用する。版番号や閾値は文字列。ファイルの場所や参照先の存在は `trace.py check` が検査する。
- [出力スキーマ](../schemas/trace-v1.schema.json) は `trace.py export json` の出力に適用する。本文とリンクの集合を含む。
- [catalog.py](../scripts/catalog.py) はこのリポジトリの入力スキーマと [索引](../knowledge/index.md) を生成する。これらは Git で共有する。`--check` は書き込まずに差分を調べる。
- `trace.py --root` で別バンドルを読む場合も、CLI に同梱したメタモデルを使う。別バンドルの索引は自動更新しない。
