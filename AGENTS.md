# 要求管理リポジトリの作業案内

- [索引](knowledge/index.md) で対象 ID を探し、[運用規約](docs/conventions.md) と [メタモデル](schemas/metamodel.json) を確認する。要求は実現したいこと、要件は実装・検証できる条件を記す。
- 正本は `knowledge/<種別>/<ID>.md`。新規 ID は種別の接頭辞と未使用の3桁以上の番号で、既存の最大番号の次を基本とする。関連先は下位の frontmatter から上位を参照する。業務領域は任意の `x-rm-domain` に記す。
- 記録の変更後は `python3 scripts/trace.py sync`、`python3 scripts/trace.py lint`、`python3 scripts/catalog.py` の順で確認する。生成対象は `knowledge/index.md` と `schemas/frontmatter.schema.json`。生成後は `python3 scripts/catalog.py --check` で確認する。
- 実装は `scripts/`、実行可能なテストは `tests/`。Schema 試験を含む検証は `uv run --with jsonschema==4.25.1 python -m unittest discover -s tests`。必要に応じて `python3 scripts/trace.py build` で閲覧用 HTML を更新する。
- 自動判定と関係者による承認は別に扱う。証跡のない検証済み記録や承認・免除を作らない。変更影響の候補と実施したテストを区別して報告する。
