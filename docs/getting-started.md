# 最初の要求をたどる

1. [要求一覧](../knowledge/index.md#req) で「関係者が専門ツールなしに要求を確認できる」を選ぶ。
2. [REQ-001](../knowledge/requirements/REQ-001.md) の「関連」から、上位の目的と元の要望を確認する。
3. [SPEC-001](../knowledge/specifications/SPEC-001.md) で HTML 生成の要件を読み、[ST-001](../knowledge/system-tests/ST-001.md) でシステムの確認方法を、[AT-001](../knowledge/acceptance-tests/AT-001.md) で利用者による受入条件を確認する。

## 画面で確認する

リポジトリのルートで次を実行し、生成した `site/index.html` をブラウザで開く。検索欄に ID、タイトルの一部、業務領域などを入力して対象を絞る。

```bash
python3 scripts/trace.py build
```

## 新しい記録を追加する

[索引](../knowledge/index.md) のテンプレートをコピーし、対象フォルダの直下に未使用の ID で保存する。例えば要求は `knowledge/requirements/REQ-NNN.md`。ファイル名と親リンクの例示番号を実際の番号に直す。本文、担当者、日付、根拠を記入し、状態は承認前なら候補にする。Must の要求には受入テスト、Must の要件にはシステムテストを対応付ける。

```bash
python3 scripts/trace.py sync
python3 scripts/trace.py lint
python3 scripts/catalog.py
python3 scripts/catalog.py --check
```

`sync` は本文末の関連リンクを更新する。索引は記録のタイトルや状態を変えた際にも再生成する。エラーの意味と版の更新方法は[運用規約](conventions.md)に従う。
