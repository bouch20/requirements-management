---
type: 要件
title: ベースラインを固定し、差分を確認できる
status: draft
x-rm-kind: システム
x-rm-rationale: 承認済みの要求の集合を固定し、後から比較できるようにするため
x-rm-priority: Should
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: テスト
x-rm-satisfies: [REQ-004]
x-rm-related: []
---

## 要件文

承認済みの要求・要件の集合を、Git の注釈付きタグで固定できること。2 つのベースライン間で、追加・変更・削除された項目を確認できること。

## 補足

現状: タグ付けの運用のみ規約化済み。差分の表示は未実装。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-004 要求の変更履歴をバージョン管理できる](../requirements/REQ-004.md)
<!-- trace:end -->
