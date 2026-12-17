---
type: 要件
title: 項目を Git で管理し、変更の理由を記録する
status: draft
x-rm-kind: 非機能
x-rm-rationale: いつ何がなぜ変わったかを追跡できるようにするため
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: レビュー
x-rm-satisfies: [REQ-004]
x-rm-related: []
---

## 要件文

すべての項目を Git で管理すること。変更は変更記録（`CHG-`）に理由と影響分析を残し、コミットメッセージに変更記録の ID を含めること。項目の内容が実質的に変わったときは `x-rm-version` を上げること。

## 補足

現状: 運用規約（docs/conventions.md の 7 章）として定義済み。実際の運用で確認する。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-004 要求の変更履歴をバージョン管理できる](../requirements/REQ-004.md)
<!-- trace:end -->
