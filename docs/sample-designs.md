# サンプルの設計概要

このリポジトリのサンプルは、社内フィードバックツールと問い合わせ対応の2種類。各サンプルでIDを独立して採番している。各工程の記録は Markdown で管理し、実装例は Python 3.10 以上の標準ライブラリで動く。データはプロセス内に保持し、操作は順番に行う。

| サンプル | 要望 | 目的 | 要求 | 要件 | 基本設計・詳細設計・コード・レビュー・単体・結合 | システムテスト | 受入 | 変更 | 計 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [社内フィードバックツール](../examples/feedback-tool/index.md) | 2 | 2 | 8 | 10 | 各6 | 10 | 8 | 2 | 78 |
| [問い合わせ対応](../examples/inquiry/index.md) | 1 | 1 | 2 | 2 | 各2 | 2 | 2 | 1 | 23 |

基本設計と詳細設計は候補。コードは業務規則の一部を実装し、単体テストとコードレビューは実施済み。結合・受入テストは手順と合格基準を登録し、実施待ち。既存のシステムテストの状態はサンプル内の想定を示す。

| サンプル | 基本設計 | 要件 | 詳細設計 |
|---|---|---|---|
| フィードバック | [BD-001 社内認証の入口](../examples/feedback-tool/basic-designs/BD-001.md) | SPEC-010 | [DD-001](../examples/feedback-tool/detailed-designs/DD-001.md) |
| フィードバック | [BD-002 投稿受付と受付番号の発行](../examples/feedback-tool/basic-designs/BD-002.md) | SPEC-001, SPEC-002 | [DD-002](../examples/feedback-tool/detailed-designs/DD-002.md) |
| フィードバック | [BD-003 匿名化と受付番号による照会](../examples/feedback-tool/basic-designs/BD-003.md) | SPEC-003, SPEC-004 | [DD-003](../examples/feedback-tool/detailed-designs/DD-003.md) |
| フィードバック | [BD-004 公開判定と類似投稿の検索](../examples/feedback-tool/basic-designs/BD-004.md) | SPEC-005, SPEC-009 | [DD-004](../examples/feedback-tool/detailed-designs/DD-004.md) |
| フィードバック | [BD-005 担当部署の決定と移管](../examples/feedback-tool/basic-designs/BD-005.md) | SPEC-006, SPEC-007 | [DD-005](../examples/feedback-tool/detailed-designs/DD-005.md) |
| フィードバック | [BD-006 月次集計とCSV出力](../examples/feedback-tool/basic-designs/BD-006.md) | SPEC-008 | [DD-006](../examples/feedback-tool/detailed-designs/DD-006.md) |
| 問い合わせ対応 | [BD-001 回答案の改版・承認・送信](../examples/inquiry/basic-designs/BD-001.md) | SPEC-001 | [DD-001](../examples/inquiry/detailed-designs/DD-001.md) |
| 問い合わせ対応 | [BD-002 送信履歴の照会](../examples/inquiry/basic-designs/BD-002.md) | SPEC-002 | [DD-002](../examples/inquiry/detailed-designs/DD-002.md) |

各サンプル内の詳細設計、コード、レビュー、単体・結合テストは基本設計と同じ番号。受入テストは要求と同じ番号。リポジトリ直下で次のコマンドを実行すると、サンプルの動作を確認できる。

```sh
python3 -B examples/feedback-tool/test_feedback.py -v
python3 -B examples/inquiry/test_replies.py -v
```

## 問い合わせ対応

AIが作成した回答案を担当者が確認し、顧客への誤送信を防ぎながら問い合わせ対応の負担を減らす。

| 要求 | 現在の仕様 | 確認方法 |
|---|---|---|
| [REQ-001 回答案の確認](../examples/inquiry/requirements/REQ-001.md) | [SPEC-001](../examples/inquiry/specifications/SPEC-001.md) 担当者の承認まで送信を保留する | [ST-001](../examples/inquiry/system-tests/ST-001.md) 承認前は送信できず、承認後は送信できることを確認する。状態は候補 |
| [REQ-002 回答履歴の追跡](../examples/inquiry/requirements/REQ-002.md) | 誰がどの回答を確認したか追跡したいという要求が候補にある | [SPEC-002](../examples/inquiry/specifications/SPEC-002.md) と [ST-002](../examples/inquiry/system-tests/ST-002.md) で送信した版と承認者を照合する。状態は候補 |

### 基本設計

回答案を作成する画面、内容を確認して承認する画面、送信処理、履歴照会に分ける。承認後に本文が変わった場合も、担当者が確認した内容だけを送信できるようにする。

### 詳細設計

| 処理 | 判定・記録 | 確認観点 |
|---|---|---|
| 承認 | 回答案ID、版、承認者、承認日時を記録する | 承認後に本文を修正すると、新しい版は承認待ちに戻る |
| 送信 | 送信対象の版と承認済みの版を照合する。送信済みの版への再送要求は重複処理しない | 未承認版・旧版の送信と二重送信を防げる |
| 履歴照会 | 問い合わせIDから送信した版、承認者、送信日時、送信結果をたどる | 同じ問い合わせに複数の回答案があっても、送信した版の承認者を特定できる |

[CHG-001](../examples/inquiry/changes/CHG-001.md) で確認の必須化が承認済み。影響先は REQ-001、SPEC-001、ST-001。

## 社内フィードバックツール

社員の提案を受け付け、担当部署からの回答と月次集計を通じて現場の声を意思決定に反映する。受付番号は投稿完了時に発行し、匿名で投稿した社員も状況照会に使える。

### 基本設計と現在の対応関係

| 機能 | 要求 | 現在の要件 | システムテスト |
|---|---|---|---|
| 社内認証 | REQ-008 | SPEC-010 社内SSOを利用し、未認証アクセスを拒否 | ST-010 検証済 |
| 投稿・受付 | REQ-001、003 | SPEC-001、002 件名100文字、本文2,000文字、カテゴリを入力し、一意の受付番号を発行 | ST-001、002 検証済 |
| 匿名投稿・照会 | REQ-002、003 | SPEC-003、004 投稿者の識別情報を表示せず、受付番号で状態と回答を照会 | ST-003、004 候補 |
| 類似投稿の提示 | REQ-004 | SPEC-005 件名の入力中に公開済み投稿の上位5件を提示 | ST-005 候補 |
| 部署への振り分け | REQ-005 | SPEC-006、007 カテゴリに応じて部署へ通知し、振り分け先の変更履歴を記録 | ST-006、007 候補 |
| 月次集計 | REQ-006 | SPEC-008 カテゴリ別・状態別の件数をCSV出力し、匿名投稿者の情報を除外 | ST-008 候補 |
| 公開前確認 | REQ-007 | SPEC-009 NGワードを含む投稿は承認まで公開を保留し、承認・却下を記録 | ST-009 候補 |

### 詳細設計

- **受付と照会**　推測しにくい受付番号を発行する。番号の重複時は再発行し、照会結果には対応状態と担当部署の回答を表示する。匿名・記名の双方で確認する。
- **匿名性**　認証と投稿者情報の保存を分ける。匿名時は識別情報を投稿に保存せず、画面・管理画面・CSVの全経路で確認する。[CHG-001](../examples/feedback-tool/changes/CHG-001.md) は保存にも言及しており、[SPEC-003](../examples/feedback-tool/specifications/SPEC-003.md) と [ST-003](../examples/feedback-tool/system-tests/ST-003.md) は表示・出力を対象としている。[UT-003](../examples/feedback-tool/unit-tests/UT-003.md) でメモリ内の投稿者欄を検査し、永続化後の確認は [IT-003](../examples/feedback-tool/integration-tests/IT-003.md) に記録した。
- **公開と対応**　公開可否と業務上の対応状態（受付・対応中・完了・見送り）を別々に管理する。公開前の投稿を類似検索から除外し、却下後にも公開されないことを確認する。
- **振り分けと集計**　部署変更ごとに変更前後の部署と日時を記録する。月次集計では投稿ID単位で数え、部署変更による二重計上を防ぐ。

本文上限を4,000文字に増やす [CHG-002](../examples/feedback-tool/changes/CHG-002.md) は候補。現行の [SPEC-001](../examples/feedback-tool/specifications/SPEC-001.md) と [ST-001](../examples/feedback-tool/system-tests/ST-001.md) は2,000文字を上限としている。

## V字モデルで記録をたどる例

基本設計から実装・テストまで記録した例は、要求管理ツール自身の [knowledge](../knowledge/index.md) にある。編集機能では次の経路をたどれる。

| 設計・実装 | 対応する確認 |
|---|---|
| [REQ-006 画面からの変更](../knowledge/requirements/REQ-006.md) | [AT-006 受入テスト](../knowledge/acceptance-tests/AT-006.md) |
| [SPEC-015 本文編集](../knowledge/specifications/SPEC-015.md) | [ST-015 システムテスト](../knowledge/system-tests/ST-015.md) |
| [BD-003 編集用ローカルサーバ](../knowledge/basic-designs/BD-003.md) | [IT-003 結合テスト](../knowledge/integration-tests/IT-003.md) |
| [DD-007 保存処理](../knowledge/detailed-designs/DD-007.md) | [UT-006 単体テスト](../knowledge/unit-tests/UT-006.md) |
| [CODE-007 保存処理](../knowledge/code/CODE-007.md) | [CR-007 コードレビュー](../knowledge/code-reviews/CR-007.md) |
