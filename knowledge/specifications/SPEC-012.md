---
type: 要件
title: ビューアで Mermaid の図を描画する
status: draft
x-rm-kind: システム
x-rm-rationale: 関係者が図で要求を見直せるようにするため
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 2
x-rm-verification: テスト
x-rm-satisfies: [REQ-005, REQ-001]
x-rm-related: []
---

## 要件文

ビューアの詳細パネルで、本文の Mermaid の記述を図として描画すること。構文に誤りがある図は、エラーを表示し、他の部分の表示は妨げないこと。

## 補足

現状: 実装済（2026-12-17）。詳細設計 DD-013、コード CODE-013。構文エラーの図は、エラー文とソースを表示し、他の表示は妨げない。実ブラウザでの確認は IT-006（手動）。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-005 図を用いて要求を端的に見直せる](../requirements/REQ-005.md)、[REQ-001 関係者が専門ツールなしに要求を確認できる](../requirements/REQ-001.md)
<!-- trace:end -->
