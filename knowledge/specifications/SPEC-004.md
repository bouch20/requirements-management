---
type: 要件
title: 関係性をグラフで表示し、影響範囲を強調する
status: draft
x-rm-kind: システム
x-rm-rationale: ある項目を変えたときの上流・下流への影響を確認できるようにする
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

項目をノード、リンクを辺としたグラフを表示すること。項目を選ぶと、その上流（要望・目的）と下流（要件・テスト）を強調すること。変更記録を選ぶと、影響を受ける項目を示すこと。

## 補足

現状: 実装済み。未検証。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-002 要求の状態と関係性を一覧でき、漏れを確認できる](../requirements/REQ-002.md)
<!-- trace:end -->
