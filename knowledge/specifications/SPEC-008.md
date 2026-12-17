---
type: 要件
title: frontmatter のリンクと本文のリンクを一致させる
status: draft
x-rm-kind: システム
x-rm-rationale: AI も人間も、本文のリンクから関連項目を辿れるようにするため
x-rm-priority: Should
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: テスト
x-rm-satisfies: [REQ-003]
x-rm-related: []
---

## 要件文

frontmatter のリンクから、本文に標準 Markdown リンクを自動生成すること。本文のリンクが frontmatter と食い違っている場合は、検証でエラーにすること。

## 補足

現状: `trace.py sync` と `check` で実装済み。未検証。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-003 人間にもAIにも読みやすい形式で管理する](../requirements/REQ-003.md)
<!-- trace:end -->
