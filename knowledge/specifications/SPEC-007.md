---
type: 要件
title: OKF v0.3 準拠の Markdown で管理する
status: draft
x-rm-kind: 非機能
x-rm-rationale: 人間にも AI にも読める形式、かつ公開仕様に沿った形式で管理するため
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: テスト
x-rm-satisfies: [REQ-003]
x-rm-related: []
---

## 要件文

すべての項目は、1 項目 1 ファイルの Markdown と YAML frontmatter で記述し、OKF v0.3 に準拠すること（`type` の指定、予約ファイル `index.md`、独自キーの `x-rm-` 接頭辞）。

## 補足

現状: 実装済み。`check` が OKF の必須事項を検査している。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-003 人間にもAIにも読みやすい形式で管理する](../requirements/REQ-003.md)
<!-- trace:end -->
