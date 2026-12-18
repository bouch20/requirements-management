---
okf_version: "0.3"
title: 要求管理の知識ベース
description: 要望から検証までの記録と変更の索引
---

# 要求管理の知識ベース

この索引は自動生成です。各 ID から元の記録を開けます。更新方法は[運用規約](../docs/conventions.md)を参照してください。

全 114 件。状態には候補と取り下げも含みます。

| 種別 | ディレクトリ | 件数 | 新規作成 |
|---|---|---:|---|
| 要望記録 | [wishes](#wish) | 1 | [テンプレート](../templates/wish.md) |
| 目的 | [goals](#goal) | 1 | [テンプレート](../templates/goal.md) |
| 要求 | [requirements](#req) | 7 | [テンプレート](../templates/requirement.md) |
| 要件 | [specifications](#spec) | 18 | [テンプレート](../templates/specification.md) |
| 基本設計 | [basic-designs](#bd) | 7 | [テンプレート](../templates/basic-design.md) |
| 詳細設計 | [detailed-designs](#dd) | 13 | [テンプレート](../templates/detailed-design.md) |
| コード | [code](#code) | 13 | [テンプレート](../templates/code.md) |
| コードレビュー | [code-reviews](#cr) | 12 | [テンプレート](../templates/code-review.md) |
| 単体テスト | [unit-tests](#ut) | 10 | [テンプレート](../templates/unit-test.md) |
| 結合テスト | [integration-tests](#it) | 7 | [テンプレート](../templates/integration-test.md) |
| システムテスト | [system-tests](#st) | 18 | [テンプレート](../templates/system-test.md) |
| 受入テスト | [acceptance-tests](#at) | 7 | [テンプレート](../templates/acceptance-test.md) |
| 変更 | [changes](#chg) | 0 | [テンプレート](../templates/change.md) |

## WISH

**要望記録** · [記録フォルダ](wishes/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [WISH-001](wishes/WISH-001.md) | 要求管理ツールに対する要望 | 未分類 | — | 整理済 |

## GOAL

**目的** · [記録フォルダ](goals/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [GOAL-001](goals/GOAL-001.md) | 要求の現状と抜け漏れを関係者がいつでも確認できる | 未分類 | — | 候補 |

## REQ

**要求** · [記録フォルダ](requirements/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [REQ-001](requirements/REQ-001.md) | 関係者が専門ツールなしに要求を確認できる | 未分類 | Must | 候補 |
| [REQ-002](requirements/REQ-002.md) | 要求の状態と関係性を一覧でき、漏れを確認できる | 未分類 | Must | 候補 |
| [REQ-003](requirements/REQ-003.md) | 人間にもAIにも読みやすい形式で管理する | 未分類 | Must | 候補 |
| [REQ-004](requirements/REQ-004.md) | 要求の変更履歴をバージョン管理できる | 未分類 | Must | 候補 |
| [REQ-005](requirements/REQ-005.md) | 図を用いて要求を端的に見直せる | 未分類 | Must | 候補 |
| [REQ-006](requirements/REQ-006.md) | ビューア上で状態と本文を変更できる | 未分類 | Should | 候補 |
| [REQ-007](requirements/REQ-007.md) | 要求から各テストまで V 字の前後の段で追跡でき、実装と検証の進捗を確認できる | 未分類 | Must | 候補 |

## SPEC

**要件** · [記録フォルダ](specifications/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [SPEC-001](specifications/SPEC-001.md) | 自己完結の HTML ビューアを生成する | 未分類 | Must | 候補 |
| [SPEC-002](specifications/SPEC-002.md) | ビューアをオフラインで表示できる | 未分類 | Should | 候補 |
| [SPEC-003](specifications/SPEC-003.md) | トレース表を表示し、未対応を強調する | 未分類 | Must | 候補 |
| [SPEC-004](specifications/SPEC-004.md) | 関係性をグラフで表示し、影響範囲を強調する | 未分類 | Must | 候補 |
| [SPEC-005](specifications/SPEC-005.md) | 検索と状態による絞り込みができる | 未分類 | Should | 候補 |
| [SPEC-006](specifications/SPEC-006.md) | 記録の不整合を検出して報告する | 未分類 | Must | 候補 |
| [SPEC-007](specifications/SPEC-007.md) | OKF v0.3 準拠の Markdown で管理する | 未分類 | Must | 候補 |
| [SPEC-008](specifications/SPEC-008.md) | frontmatter のリンクと本文のリンクを一致させる | 未分類 | Should | 候補 |
| [SPEC-009](specifications/SPEC-009.md) | 項目を Git で管理し、変更の理由を記録する | 未分類 | Must | 候補 |
| [SPEC-010](specifications/SPEC-010.md) | ベースラインを固定し、差分を確認できる | 未分類 | Should | 候補 |
| [SPEC-011](specifications/SPEC-011.md) | 本文に Mermaid で図を記述できる | 未分類 | Must | 候補 |
| [SPEC-012](specifications/SPEC-012.md) | ビューアで Mermaid の図を描画する | 未分類 | Must | 候補 |
| [SPEC-013](specifications/SPEC-013.md) | ローカルサーバでビューアを編集モードで提供する | 未分類 | Should | 候補 |
| [SPEC-014](specifications/SPEC-014.md) | 画面から状態を変更できる | 未分類 | Should | 候補 |
| [SPEC-015](specifications/SPEC-015.md) | 画面から本文を編集できる | 未分類 | Should | 候補 |
| [SPEC-016](specifications/SPEC-016.md) | 保存時に検証し、不整合なら保存を拒否する | 未分類 | Must | 候補 |
| [SPEC-017](specifications/SPEC-017.md) | V 字モデルの各段を記録の種別として管理し、前後の段にだけつなげる | 未分類 | Must | 候補 |
| [SPEC-018](specifications/SPEC-018.md) | ビューアで V 字の各段のトレースと、実装・検証の状況を表示する | 未分類 | Must | 候補 |

## BD

**基本設計** · [記録フォルダ](basic-designs/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [BD-001](basic-designs/BD-001.md) | ビューアの構成（静的 HTML の生成） | 未分類 | — | 候補 |
| [BD-002](basic-designs/BD-002.md) | 記録の検証と同期 | 未分類 | — | 候補 |
| [BD-003](basic-designs/BD-003.md) | 編集用ローカルサーバと保存フロー | 未分類 | — | 候補 |
| [BD-004](basic-designs/BD-004.md) | Git による版管理と変更理由の記録 | 未分類 | — | 候補 |
| [BD-005](basic-designs/BD-005.md) | ベースラインの固定と差分確認 | 未分類 | — | 候補 |
| [BD-006](basic-designs/BD-006.md) | Mermaid 図の記述と描画 | 未分類 | — | 候補 |
| [BD-007](basic-designs/BD-007.md) | V 字モデルの記録と、実装・検証状況の算出 | 未分類 | — | 候補 |

## DD

**詳細設計** · [記録フォルダ](detailed-designs/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [DD-001](detailed-designs/DD-001.md) | 記録の読み込みと解析 | 未分類 | — | 候補 |
| [DD-002](detailed-designs/DD-002.md) | 検証規則 | 未分類 | — | 候補 |
| [DD-003](detailed-designs/DD-003.md) | 関連リンクの同期 | 未分類 | — | 候補 |
| [DD-004](detailed-designs/DD-004.md) | トレース行・実装状況・V 字の充足の算出 | 未分類 | — | 候補 |
| [DD-005](detailed-designs/DD-005.md) | ビューアのデータ形式と HTML の出力 | 未分類 | — | 候補 |
| [DD-006](detailed-designs/DD-006.md) | ビューアの画面（トレース表・グラフ・詳細・検索） | 未分類 | — | 候補 |
| [DD-007](detailed-designs/DD-007.md) | 保存処理 | 未分類 | — | 候補 |
| [DD-008](detailed-designs/DD-008.md) | ローカルサーバ | 未分類 | — | 候補 |
| [DD-009](detailed-designs/DD-009.md) | ビューアの編集 UI | 未分類 | — | 候補 |
| [DD-010](detailed-designs/DD-010.md) | 版管理と変更理由の運用規約 | 未分類 | — | 候補 |
| [DD-011](detailed-designs/DD-011.md) | ベースラインの運用規約 | 未分類 | — | 候補 |
| [DD-012](detailed-designs/DD-012.md) | 実装状況の画面 | 未分類 | — | 候補 |
| [DD-013](detailed-designs/DD-013.md) | Mermaid 図の描画（ビューア） | 未分類 | — | 候補 |

## CODE

**コード** · [記録フォルダ](code/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [CODE-001](code/CODE-001.md) | 記録の読み込みと解析 | 未分類 | — | 実装済 |
| [CODE-002](code/CODE-002.md) | 記録の検証 | 未分類 | — | 実装済 |
| [CODE-003](code/CODE-003.md) | 関連リンクの同期 | 未分類 | — | 実装済 |
| [CODE-004](code/CODE-004.md) | トレース行・実装状況の算出と表の出力 | 未分類 | — | 実装済 |
| [CODE-005](code/CODE-005.md) | ビューアのデータ生成と HTML 出力 | 未分類 | — | 実装済 |
| [CODE-006](code/CODE-006.md) | ビューアの画面（トレース表・グラフ・詳細・検索） | 未分類 | — | 実装済 |
| [CODE-007](code/CODE-007.md) | 保存処理 | 未分類 | — | 実装済 |
| [CODE-008](code/CODE-008.md) | ローカルサーバ | 未分類 | — | 実装済 |
| [CODE-009](code/CODE-009.md) | ビューアの編集 UI | 未分類 | — | 実装済 |
| [CODE-010](code/CODE-010.md) | 版管理と変更理由の運用規約 | 未分類 | — | 実装済 |
| [CODE-011](code/CODE-011.md) | ベースラインの運用規約 | 未分類 | — | 一部 |
| [CODE-012](code/CODE-012.md) | 実装状況の画面 | 未分類 | — | 実装済 |
| [CODE-013](code/CODE-013.md) | Mermaid 図の描画（ビューア） | 未分類 | — | 実装済 |

## CR

**コードレビュー** · [記録フォルダ](code-reviews/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [CR-001](code-reviews/CR-001.md) | CODE-001 のコードレビュー | 未分類 | — | 検証済 |
| [CR-002](code-reviews/CR-002.md) | CODE-002 のコードレビュー | 未分類 | — | 検証済 |
| [CR-003](code-reviews/CR-003.md) | CODE-003 のコードレビュー | 未分類 | — | 検証済 |
| [CR-004](code-reviews/CR-004.md) | CODE-004 のコードレビュー | 未分類 | — | 検証済 |
| [CR-005](code-reviews/CR-005.md) | CODE-005 のコードレビュー | 未分類 | — | 検証済 |
| [CR-006](code-reviews/CR-006.md) | CODE-006 のコードレビュー | 未分類 | — | 検証済 |
| [CR-007](code-reviews/CR-007.md) | CODE-007 のコードレビュー | 未分類 | — | 検証済 |
| [CR-008](code-reviews/CR-008.md) | CODE-008 のコードレビュー | 未分類 | — | 検証済 |
| [CR-009](code-reviews/CR-009.md) | CODE-009 のコードレビュー | 未分類 | — | 検証済 |
| [CR-010](code-reviews/CR-010.md) | CODE-010 のコードレビュー | 未分類 | — | 検証済 |
| [CR-011](code-reviews/CR-011.md) | CODE-011 のコードレビュー | 未分類 | — | 検証済 |
| [CR-012](code-reviews/CR-012.md) | CODE-012 のコードレビュー | 未分類 | — | 検証済 |

## UT

**単体テスト** · [記録フォルダ](unit-tests/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [UT-001](unit-tests/UT-001.md) | 記録の読み込みと解析の単体テスト | 未分類 | — | 検証済 |
| [UT-002](unit-tests/UT-002.md) | 検証規則の単体テスト | 未分類 | — | 検証済 |
| [UT-003](unit-tests/UT-003.md) | 関連リンクの同期の単体テスト | 未分類 | — | 検証済 |
| [UT-004](unit-tests/UT-004.md) | トレース行・実装状況・V 字の充足の算出の単体テスト | 未分類 | — | 検証済 |
| [UT-005](unit-tests/UT-005.md) | ビューアのデータ形式と HTML の出力の単体テスト | 未分類 | — | 検証済 |
| [UT-006](unit-tests/UT-006.md) | 保存処理の単体テスト | 未分類 | — | 検証済 |
| [UT-007](unit-tests/UT-007.md) | ローカルサーバの単体テスト | 未分類 | — | 検証済 |
| [UT-008](unit-tests/UT-008.md) | ビューア画面の出力のエスケープの単体テスト（回帰テスト） | 未分類 | — | 実装中 |
| [UT-009](unit-tests/UT-009.md) | ビューアの編集 UI の単体テスト（下書きの保持） | 未分類 | — | 実装中 |
| [UT-010](unit-tests/UT-010.md) | Mermaid 図の描画の単体テスト | 未分類 | — | 検証済 |

## IT

**結合テスト** · [記録フォルダ](integration-tests/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [IT-001](integration-tests/IT-001.md) | ビューアの生成（記録 → データ → HTML）の結合テスト | 未分類 | — | 検証済 |
| [IT-002](integration-tests/IT-002.md) | 記録の検証と同期（check と sync の連携）の結合テスト | 未分類 | — | 検証済 |
| [IT-003](integration-tests/IT-003.md) | 編集用サーバと保存フロー（実サーバ → 保存 → 検証 → ファイル → 再生成）の結合テスト | 未分類 | — | 検証済 |
| [IT-004](integration-tests/IT-004.md) | 画面からの保存が Git の差分・履歴で追えることの結合テスト（変更理由の書式は対象外） | 未分類 | — | 検証済 |
| [IT-005](integration-tests/IT-005.md) | ベースラインの固定と差分確認の結合テスト | 未分類 | — | 候補 |
| [IT-006](integration-tests/IT-006.md) | Mermaid 図の記述と描画の結合テスト | 未分類 | — | 実装中 |
| [IT-007](integration-tests/IT-007.md) | V 字モデルの記録と実装・検証状況の算出（全段をつないだ記録のコマンド実行）の結合テスト | 未分類 | — | 検証済 |

## ST

**システムテスト** · [記録フォルダ](system-tests/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [ST-001](system-tests/ST-001.md) | HTML の生成と単体での表示 | 未分類 | — | 候補 |
| [ST-002](system-tests/ST-002.md) | ネットワークなしでの表示 | 未分類 | — | 候補 |
| [ST-003](system-tests/ST-003.md) | トレース表と未対応の強調 | 未分類 | — | 候補 |
| [ST-004](system-tests/ST-004.md) | グラフの影響範囲の強調 | 未分類 | — | 候補 |
| [ST-005](system-tests/ST-005.md) | 検索と状態の絞り込み | 未分類 | — | 候補 |
| [ST-006](system-tests/ST-006.md) | 不整合の検出 | 未分類 | — | 候補 |
| [ST-007](system-tests/ST-007.md) | OKF 準拠の検査 | 未分類 | — | 候補 |
| [ST-008](system-tests/ST-008.md) | リンクの同期と不一致の検出 | 未分類 | — | 候補 |
| [ST-009](system-tests/ST-009.md) | Git 管理と変更記録の運用確認 | 未分類 | — | 候補 |
| [ST-010](system-tests/ST-010.md) | ベースラインの固定と差分確認 | 未分類 | — | 候補 |
| [ST-011](system-tests/ST-011.md) | Mermaid の記述と差分 | 未分類 | — | 候補 |
| [ST-012](system-tests/ST-012.md) | Mermaid の描画とエラー表示 | 未分類 | — | 候補 |
| [ST-013](system-tests/ST-013.md) | 編集モードの起動とローカル限定 | 未分類 | — | 候補 |
| [ST-014](system-tests/ST-014.md) | 状態の変更 | 未分類 | — | 候補 |
| [ST-015](system-tests/ST-015.md) | 本文の編集 | 未分類 | — | 候補 |
| [ST-016](system-tests/ST-016.md) | 不整合の保存拒否 | 未分類 | — | 候補 |
| [ST-017](system-tests/ST-017.md) | 設計とコードの記録の検証 | 未分類 | — | 候補 |
| [ST-018](system-tests/ST-018.md) | 実装状況の表示と集計 | 未分類 | — | 候補 |

## AT

**受入テスト** · [記録フォルダ](acceptance-tests/)

| ID | タイトル | 業務領域 | 優先度 | 状態 |
|---|---|---|---|---|
| [AT-001](acceptance-tests/AT-001.md) | 関係者が専門ツールなしに要求を確認できる | 未分類 | — | 候補 |
| [AT-002](acceptance-tests/AT-002.md) | 要求の状態と関係性を一覧でき、漏れを確認できる | 未分類 | — | 候補 |
| [AT-003](acceptance-tests/AT-003.md) | 人間にもAIにも読みやすい形式で管理する | 未分類 | — | 候補 |
| [AT-004](acceptance-tests/AT-004.md) | 要求の変更履歴をバージョン管理できる | 未分類 | — | 候補 |
| [AT-005](acceptance-tests/AT-005.md) | 図を用いて要求を端的に見直せる | 未分類 | — | 候補 |
| [AT-006](acceptance-tests/AT-006.md) | ビューア上で状態と本文を変更できる | 未分類 | — | 候補 |
| [AT-007](acceptance-tests/AT-007.md) | 要求から各テストまで V 字の前後の段で追跡でき、実装と検証の進捗を確認できる | 未分類 | — | 候補 |

## CHG

**変更** · [記録フォルダ](changes/)

登録なし
