---
type: 要件
title: トレース表を表示し、未対応を強調する
status: draft
x-rm-kind: システム
x-rm-rationale: 要求に対応する要件・テストの漏れを一目で見つけるため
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

要望 → 目的 → 要求 → 要件 → テストを 1 行で表示すること。対応する項目がない段は「未対応」と強調表示すること。要件のない要求の件数と、テストのない要件の件数を画面上部に表示すること。

## 補足

現状: 実装済み。未検証。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-002 要求の状態と関係性を一覧でき、漏れを確認できる](../requirements/REQ-002.md)
<!-- trace:end -->
