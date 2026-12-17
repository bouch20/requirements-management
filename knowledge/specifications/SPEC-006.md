---
type: 要件
title: 記録の不整合を検出して報告する
status: draft
x-rm-kind: システム
x-rm-rationale: 要求の状態と関係性を信頼できるものに保つため
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: テスト
x-rm-satisfies: [REQ-002]
x-rm-related: []
---

## 要件文

必須項目の欠落、参照先の不存在、リンクの種別違反、状態値の誤り、どの要求からも参照されていない整理済の要望記録を検出し、エラーとして報告すること。エラーがある場合は、終了コードを 0 以外にすること。

## 補足

現状: `trace.py check` で実装済み。未検証。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-002 要求の状態と関係性を一覧でき、漏れを確認できる](../requirements/REQ-002.md)
<!-- trace:end -->
