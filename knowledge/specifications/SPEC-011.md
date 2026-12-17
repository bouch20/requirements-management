---
type: 要件
title: 本文に Mermaid で図を記述できる
status: draft
x-rm-kind: システム
x-rm-rationale: アーキテクチャ図やシーケンス図を、文章と同じくテキストで管理し、差分を追えるようにするため
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 2
x-rm-verification: テスト
x-rm-satisfies: [REQ-005]
x-rm-related: []
---

## 要件文

項目の本文に、Mermaid 記法（fenced code block `mermaid`）でアーキテクチャ図・シーケンス図などを記述できること。記述した図は、Git の差分としてテキストで確認できること。

## 補足

現状: 記述は可能で、書き方を規約（5 章「図（Mermaid）」）に記載した（2026-12-17）。本リポジトリの基本設計の図（7 件）が、この形式で書かれている。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-005 図を用いて要求を端的に見直せる](../requirements/REQ-005.md)
<!-- trace:end -->
