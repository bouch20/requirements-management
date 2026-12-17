---
type: 要件
title: ビューアをオフラインで表示できる
status: draft
x-rm-kind: 非機能
x-rm-rationale: ネットワークのない環境や、ファイル共有で渡した場合でも見られるようにする
x-rm-priority: Should
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 2
x-rm-verification: テスト
x-rm-satisfies: [REQ-001]
x-rm-related: []
---

## 要件文

生成した HTML は、外部の CDN やネットワークに依存せず、すべての機能（図の描画を含む）が動作すること。

## 補足

現状: Mermaid のライブラリ（`vendor/mermaid/`）を HTML に埋め込み、ネットワークに接続せずに図まで描画できる（2026-12-17、実ブラウザで通信が本体の取得 1 回だけであることを確認）。ただし、図の入った HTML は約 3.8MB になる。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-001 関係者が専門ツールなしに要求を確認できる](../requirements/REQ-001.md)
<!-- trace:end -->
